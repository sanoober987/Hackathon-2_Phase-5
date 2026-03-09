"""
Reminder service — CRUD and scheduling for task reminders.
"""

import logging
from datetime import timedelta
from typing import Optional
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.reminder import Reminder
from app.models.task import Task

logger = logging.getLogger(__name__)


async def create_reminder(
    db: AsyncSession,
    user_id: str,
    task_id: UUID,
    offset_minutes: int,
) -> Reminder:
    """Create a reminder for a task. Task must have a due_date."""
    result = await db.execute(
        select(Task).where(Task.id == task_id, Task.user_id == user_id)
    )
    task = result.scalar_one_or_none()
    if not task:
        raise ValueError("Task not found")
    if not task.due_date:
        raise ValueError("Cannot set reminder on task without due date")

    trigger_at = task.due_date - timedelta(minutes=offset_minutes)

    reminder = Reminder(
        task_id=task_id,
        user_id=user_id,
        offset_minutes=offset_minutes,
        trigger_at=trigger_at,
    )
    db.add(reminder)
    await db.commit()
    await db.refresh(reminder)
    return reminder


async def list_reminders(
    db: AsyncSession,
    user_id: str,
    task_id: UUID,
) -> list[Reminder]:
    """List all reminders for a task."""
    result = await db.execute(
        select(Reminder).where(
            Reminder.task_id == task_id,
            Reminder.user_id == user_id,
        ).order_by(Reminder.trigger_at)
    )
    return list(result.scalars().all())


async def delete_reminder(
    db: AsyncSession,
    user_id: str,
    reminder_id: UUID,
) -> bool:
    """Delete a specific reminder."""
    result = await db.execute(
        select(Reminder).where(Reminder.id == reminder_id, Reminder.user_id == user_id)
    )
    reminder = result.scalar_one_or_none()
    if not reminder:
        return False
    await db.delete(reminder)
    await db.commit()
    return True


async def cancel_task_reminders(
    db: AsyncSession,
    task_id: UUID,
) -> int:
    """Cancel all unfired reminders for a task (mark as fired)."""
    result = await db.execute(
        update(Reminder)
        .where(Reminder.task_id == task_id, Reminder.fired == False)
        .values(fired=True)
    )
    return result.rowcount


async def get_due_reminders(
    db: AsyncSession,
    batch_size: int = 100,
) -> list[Reminder]:
    """Get reminders that are due to fire."""
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    result = await db.execute(
        select(Reminder)
        .where(Reminder.trigger_at <= now, Reminder.fired == False)
        .order_by(Reminder.trigger_at.asc())
        .limit(batch_size)
    )
    return list(result.scalars().all())
