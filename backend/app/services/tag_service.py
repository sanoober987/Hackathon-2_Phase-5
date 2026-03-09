"""
Tag service — business logic for tag management.
"""

import logging
from uuid import UUID

from sqlalchemy import select, func, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tag import Tag
from app.models.task_tag import TaskTag

logger = logging.getLogger(__name__)


async def add_tags_to_task(
    db: AsyncSession,
    user_id: str,
    task_id: UUID,
    tag_names: list[str],
) -> list[str]:
    """Add tags to a task. Creates tags if they don't exist. Returns all tags on the task."""
    for name in tag_names:
        tag = await _get_or_create_tag(db, user_id, name)
        # Check if already linked
        existing = await db.execute(
            select(TaskTag).where(TaskTag.task_id == task_id, TaskTag.tag_id == tag.id)
        )
        if not existing.scalar_one_or_none():
            db.add(TaskTag(task_id=task_id, tag_id=tag.id))

    await db.commit()
    return await get_task_tags(db, task_id)


async def remove_tag_from_task(
    db: AsyncSession,
    user_id: str,
    task_id: UUID,
    tag_name: str,
) -> bool:
    """Remove a tag from a task. Returns False if tag not found on task."""
    result = await db.execute(
        select(Tag).where(Tag.user_id == user_id, Tag.name == tag_name)
    )
    tag = result.scalar_one_or_none()
    if not tag:
        return False

    result = await db.execute(
        select(TaskTag).where(TaskTag.task_id == task_id, TaskTag.tag_id == tag.id)
    )
    task_tag = result.scalar_one_or_none()
    if not task_tag:
        return False

    await db.delete(task_tag)
    await db.commit()
    return True


async def get_task_tags(db: AsyncSession, task_id: UUID) -> list[str]:
    """Get all tag names for a task."""
    result = await db.execute(
        select(Tag.name)
        .join(TaskTag, Tag.id == TaskTag.tag_id)
        .where(TaskTag.task_id == task_id)
    )
    return list(result.scalars().all())


async def get_user_tags(
    db: AsyncSession,
    user_id: str,
) -> list[dict]:
    """Get all tags for a user with task counts."""
    result = await db.execute(
        select(Tag.name, func.count(TaskTag.task_id).label("task_count"))
        .outerjoin(TaskTag, Tag.id == TaskTag.tag_id)
        .where(Tag.user_id == user_id)
        .group_by(Tag.id, Tag.name)
        .order_by(Tag.name)
    )
    return [{"name": row.name, "task_count": row.task_count} for row in result.all()]


async def _get_or_create_tag(db: AsyncSession, user_id: str, name: str) -> Tag:
    """Get existing tag or create new one."""
    result = await db.execute(
        select(Tag).where(Tag.user_id == user_id, Tag.name == name)
    )
    tag = result.scalar_one_or_none()
    if not tag:
        tag = Tag(user_id=user_id, name=name)
        db.add(tag)
        await db.flush()
    return tag
