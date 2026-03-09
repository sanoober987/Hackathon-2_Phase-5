"""
Task service - Business logic layer for task operations.

Handles all CRUD operations with user isolation.
Extended with priority, due_date, recurrence, search/filter/sort/pagination.
"""

import math
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy import select, func, case, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task import Task
from app.models.tag import Tag
from app.models.task_tag import TaskTag
from app.schemas.task import TaskCreate, TaskUpdate
from app.services import event_service

PRIORITY_ORDER = {"urgent": 1, "high": 2, "medium": 3, "low": 4}


def _compute_is_overdue(task: Task) -> bool:
    """Check if a task is overdue."""
    if task.completed or task.due_date is None:
        return False
    return task.due_date < datetime.now(timezone.utc)


async def _get_task_tags(db: AsyncSession, task_id: UUID) -> list[str]:
    """Get tag names for a task."""
    result = await db.execute(
        select(Tag.name)
        .join(TaskTag, Tag.id == TaskTag.tag_id)
        .where(TaskTag.task_id == task_id)
    )
    return list(result.scalars().all())


async def _build_task_response_dict(db: AsyncSession, task: Task) -> dict:
    """Build a dict for TaskResponse including computed fields."""
    tags = await _get_task_tags(db, task.id)
    return {
        "id": task.id,
        "user_id": task.user_id,
        "title": task.title,
        "description": task.description,
        "completed": task.completed,
        "priority": task.priority,
        "due_date": task.due_date,
        "is_overdue": _compute_is_overdue(task),
        "tags": tags,
        "recurrence_rule": task.recurrence_rule,
        "parent_task_id": task.parent_task_id,
        "created_at": task.created_at,
        "updated_at": task.updated_at,
    }


async def create_task(
    db: AsyncSession,
    user_id: str,
    task_data: TaskCreate,
) -> dict:
    """Create a new task for a user."""
    task = Task(
        user_id=user_id,
        title=task_data.title,
        description=task_data.description,
        priority=task_data.priority,
        due_date=task_data.due_date,
        recurrence_rule=task_data.recurrence_rule.model_dump() if task_data.recurrence_rule else None,
    )
    db.add(task)
    await db.flush()

    # Handle tags
    if task_data.tags:
        for tag_name in task_data.tags:
            tag = await _get_or_create_tag(db, user_id, tag_name)
            db.add(TaskTag(task_id=task.id, tag_id=tag.id))

    # Create domain event
    await event_service.create_event(
        db,
        event_type="task.created",
        user_id=user_id,
        entity_id=task.id,
        payload={
            "task_id": str(task.id),
            "title": task.title,
            "priority": task.priority,
            "due_date": task.due_date.isoformat() if task.due_date else None,
            "completed": task.completed,
            "tags": task_data.tags or [],
        },
    )

    await db.commit()
    await db.refresh(task)
    return await _build_task_response_dict(db, task)


async def _get_or_create_tag(db: AsyncSession, user_id: str, tag_name: str) -> Tag:
    """Get existing tag or create new one."""
    result = await db.execute(
        select(Tag).where(Tag.user_id == user_id, Tag.name == tag_name)
    )
    tag = result.scalar_one_or_none()
    if not tag:
        tag = Tag(user_id=user_id, name=tag_name)
        db.add(tag)
        await db.flush()
    return tag


async def get_tasks(
    db: AsyncSession,
    user_id: str,
    q: Optional[str] = None,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    tag: Optional[str] = None,
    overdue: Optional[bool] = None,
    due_from: Optional[datetime] = None,
    due_to: Optional[datetime] = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    page: int = 1,
    page_size: int = 20,
) -> dict:
    """List tasks with search, filter, sort, and pagination."""
    base_query = select(Task).where(Task.user_id == user_id)

    # Full-text search (ILIKE fallback — no search_vector column)
    if q:
        pattern = f"%{q}%"
        base_query = base_query.where(
            or_(
                Task.title.ilike(pattern),
                Task.description.ilike(pattern),
            )
        )

    # Status filter
    if status == "completed":
        base_query = base_query.where(Task.completed == True)
    elif status == "incomplete":
        base_query = base_query.where(Task.completed == False)

    # Priority filter
    if priority:
        base_query = base_query.where(Task.priority == priority.lower())

    # Tag filter
    if tag:
        base_query = base_query.where(
            Task.id.in_(
                select(TaskTag.task_id)
                .join(Tag, TaskTag.tag_id == Tag.id)
                .where(Tag.name == tag, Tag.user_id == user_id)
            )
        )

    # Overdue filter
    if overdue is True:
        now = datetime.now(timezone.utc)
        base_query = base_query.where(
            Task.due_date < now,
            Task.completed == False,
        )

    # Date range filters
    if due_from:
        base_query = base_query.where(Task.due_date >= due_from)
    if due_to:
        base_query = base_query.where(Task.due_date <= due_to)

    # Count total
    count_query = select(func.count()).select_from(base_query.subquery())
    total = (await db.execute(count_query)).scalar_one()

    # Sorting
    if sort_by == "priority":
        sort_col = case(
            (Task.priority == "urgent", 1),
            (Task.priority == "high", 2),
            (Task.priority == "medium", 3),
            (Task.priority == "low", 4),
        )
    elif sort_by == "due_date":
        sort_col = Task.due_date
    elif sort_by == "title":
        sort_col = Task.title
    elif sort_by == "updated_at":
        sort_col = Task.updated_at
    else:
        sort_col = Task.created_at

    if sort_order == "asc":
        base_query = base_query.order_by(sort_col.asc())
    else:
        base_query = base_query.order_by(sort_col.desc())

    # Pagination
    offset = (page - 1) * page_size
    base_query = base_query.limit(page_size).offset(offset)

    result = await db.execute(base_query)
    tasks = list(result.scalars().all())

    task_dicts = []
    for t in tasks:
        task_dicts.append(await _build_task_response_dict(db, t))

    total_pages = math.ceil(total / page_size) if page_size > 0 else 0

    return {
        "tasks": task_dicts,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }


async def get_task(
    db: AsyncSession,
    user_id: str,
    task_id: UUID,
) -> Optional[Task]:
    """Get a specific task by ID for a user."""
    result = await db.execute(
        select(Task).where(Task.id == task_id, Task.user_id == user_id)
    )
    return result.scalar_one_or_none()


async def get_task_response(
    db: AsyncSession,
    user_id: str,
    task_id: UUID,
) -> Optional[dict]:
    """Get a task as a response dict with computed fields."""
    task = await get_task(db, user_id, task_id)
    if not task:
        return None
    return await _build_task_response_dict(db, task)


async def update_task(
    db: AsyncSession,
    user_id: str,
    task_id: UUID,
    task_data: TaskUpdate,
) -> Optional[dict]:
    """Update a task for a user."""
    task = await get_task(db, user_id, task_id)
    if not task:
        return None

    was_completed = task.completed

    if task_data.title is not None:
        task.title = task_data.title
    if task_data.description is not None:
        task.description = task_data.description
    if task_data.completed is not None:
        task.completed = task_data.completed
    if task_data.priority is not None:
        task.priority = task_data.priority
    if task_data.due_date is not None:
        task.due_date = task_data.due_date
    if task_data.recurrence_rule is not None:
        task.recurrence_rule = task_data.recurrence_rule.model_dump()

    task.updated_at = datetime.now(timezone.utc)
    db.add(task)

    # Determine event type
    if task_data.completed is True and not was_completed:
        event_type = "task.completed"
        payload = {
            "task_id": str(task.id),
            "title": task.title,
            "completed_at": task.updated_at.isoformat(),
        }
    else:
        event_type = "task.updated"
        payload = {
            "task_id": str(task.id),
            "title": task.title,
            "priority": task.priority,
            "due_date": task.due_date.isoformat() if task.due_date else None,
            "completed": task.completed,
        }

    await event_service.create_event(
        db, event_type=event_type, user_id=user_id,
        entity_id=task.id, payload=payload,
    )

    # Handle recurring task generation on completion
    if task_data.completed is True and not was_completed and task.recurrence_rule:
        rule = task.recurrence_rule
        if rule.get("active", False):
            from app.services.recurrence_service import generate_next_instance
            new_task = await generate_next_instance(db, task)
            if new_task:
                await event_service.create_event(
                    db, event_type="task.recurring.generated",
                    user_id=user_id, entity_id=new_task.id,
                    payload={"task_id": str(new_task.id), "parent_task_id": str(task.id), "title": new_task.title},
                )

    # Cancel reminders on completion
    if task_data.completed is True and not was_completed:
        from app.services.reminder_service import cancel_task_reminders
        await cancel_task_reminders(db, task.id)

    await db.commit()
    await db.refresh(task)
    return await _build_task_response_dict(db, task)


async def delete_task(
    db: AsyncSession,
    user_id: str,
    task_id: UUID,
) -> bool:
    """Delete a task for a user."""
    task = await get_task(db, user_id, task_id)
    if not task:
        return False

    await event_service.create_event(
        db, event_type="task.deleted", user_id=user_id,
        entity_id=task.id, payload={"task_id": str(task.id), "title": task.title},
    )

    # Cancel reminders before deleting
    from app.services.reminder_service import cancel_task_reminders
    await cancel_task_reminders(db, task.id)

    await db.delete(task)
    await db.commit()
    return True


async def toggle_task_completion(
    db: AsyncSession,
    user_id: str,
    task_id: UUID,
) -> Optional[dict]:
    """Toggle the completion status of a task."""
    task = await get_task(db, user_id, task_id)
    if not task:
        return None

    new_completed = not task.completed
    update_data = TaskUpdate(completed=new_completed)
    return await update_task(db, user_id, task_id, update_data)


# Legacy compat for list_tasks/count_tasks used by existing routes
async def list_tasks(
    db: AsyncSession,
    user_id: str,
    completed: Optional[bool] = None,
    limit: int = 100,
    offset: int = 0,
) -> list[Task]:
    """List tasks for a user (legacy interface)."""
    query = select(Task).where(Task.user_id == user_id)
    if completed is not None:
        query = query.where(Task.completed == completed)
    query = query.order_by(Task.created_at.desc()).limit(limit).offset(offset)
    result = await db.execute(query)
    return list(result.scalars().all())


async def count_tasks(
    db: AsyncSession,
    user_id: str,
    completed: Optional[bool] = None,
) -> int:
    """Count tasks for a user."""
    query = select(func.count()).select_from(Task).where(Task.user_id == user_id)
    if completed is not None:
        query = query.where(Task.completed == completed)
    result = await db.execute(query)
    return result.scalar_one()
