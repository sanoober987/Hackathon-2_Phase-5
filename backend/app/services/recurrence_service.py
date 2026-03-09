"""
Recurrence service — calculates next due dates and generates recurring task instances.
"""

import calendar
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task import Task
from app.models.task_tag import TaskTag
from sqlalchemy import select

logger = logging.getLogger(__name__)


def calculate_next_due_date(rule: dict, current_due: datetime) -> Optional[datetime]:
    """Calculate the next due date based on a recurrence rule."""
    rec_type = rule.get("type")
    interval = rule.get("interval", 1)

    if rec_type == "daily":
        return current_due + timedelta(days=interval)

    elif rec_type == "weekly":
        days_of_week = rule.get("days_of_week")
        if days_of_week:
            # Find next matching day
            current_iso = current_due.isoweekday()
            sorted_days = sorted(days_of_week)
            # Find next day in this week or next
            for d in sorted_days:
                if d > current_iso:
                    delta = d - current_iso
                    return current_due + timedelta(days=delta)
            # Wrap to next week's first day
            delta = 7 - current_iso + sorted_days[0] + (interval - 1) * 7
            return current_due + timedelta(days=delta)
        else:
            return current_due + timedelta(weeks=interval)

    elif rec_type == "monthly":
        day_of_month = rule.get("day_of_month", current_due.day)
        # Move to next month
        year = current_due.year
        month = current_due.month + interval
        while month > 12:
            month -= 12
            year += 1
        # Handle edge case: day doesn't exist in target month
        max_day = calendar.monthrange(year, month)[1]
        actual_day = min(day_of_month, max_day)
        return current_due.replace(year=year, month=month, day=actual_day)

    elif rec_type == "custom":
        # Custom = every N days
        return current_due + timedelta(days=interval)

    return None


async def generate_next_instance(
    db: AsyncSession,
    parent_task: Task,
) -> Optional[Task]:
    """Generate the next recurring task instance from a completed parent."""
    rule = parent_task.recurrence_rule
    if not rule or not rule.get("active", False):
        return None

    current_due = parent_task.due_date or datetime.now(timezone.utc)
    next_due = calculate_next_due_date(rule, current_due)
    if not next_due:
        return None

    new_task = Task(
        user_id=parent_task.user_id,
        title=parent_task.title,
        description=parent_task.description,
        priority=parent_task.priority,
        due_date=next_due,
        recurrence_rule=rule,
        parent_task_id=parent_task.id,
        completed=False,
    )
    db.add(new_task)
    await db.flush()

    # Copy tags from parent task
    result = await db.execute(
        select(TaskTag).where(TaskTag.task_id == parent_task.id)
    )
    for tt in result.scalars().all():
        db.add(TaskTag(task_id=new_task.id, tag_id=tt.tag_id))

    logger.info(
        "Generated recurring instance: parent=%s new=%s next_due=%s",
        parent_task.id, new_task.id, next_due,
    )
    return new_task
