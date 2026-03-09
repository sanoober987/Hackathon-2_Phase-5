"""Tag management endpoints."""

import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database import get_async_session
from app.models.user import User
from app.schemas.tag import TagCreate, TagListItem, TagListResponse, TagResponse
from app.services import tag_service, task_service

logger = logging.getLogger(__name__)

router = APIRouter(tags=["tags"])


@router.post(
    "/api/tasks/{task_id}/tags",
    response_model=TagResponse,
)
async def add_tags_to_task(
    task_id: UUID,
    body: TagCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> TagResponse:
    """Add tags to a task."""
    task = await task_service.get_task(db, str(current_user.id), task_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    try:
        tags = await tag_service.add_tags_to_task(db, str(current_user.id), task_id, body.tags)
        return TagResponse(task_id=task_id, tags=tags)
    except SQLAlchemyError as e:
        logger.error("DB error adding tags: %s", e)
        raise HTTPException(status_code=503, detail="Database error")


@router.delete(
    "/api/tasks/{task_id}/tags/{tag_name}",
    response_model=TagResponse,
)
async def remove_tag_from_task(
    task_id: UUID,
    tag_name: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> TagResponse:
    """Remove a tag from a task."""
    task = await task_service.get_task(db, str(current_user.id), task_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    removed = await tag_service.remove_tag_from_task(db, str(current_user.id), task_id, tag_name)
    if not removed:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tag not found on task")
    tags = await tag_service.get_task_tags(db, task_id)
    return TagResponse(task_id=task_id, tags=tags)


@router.get(
    "/api/tags",
    response_model=TagListResponse,
)
async def list_user_tags(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> TagListResponse:
    """List all tags for the authenticated user with task counts."""
    tag_data = await tag_service.get_user_tags(db, str(current_user.id))
    return TagListResponse(
        tags=[TagListItem(**t) for t in tag_data],
        total=len(tag_data),
    )
