"""
Task CRUD endpoints.

RESTful API endpoints for task management with search, filter, sort, pagination.
"""

import logging
from datetime import datetime
from typing import Optional
from uuid import UUID
from app.database import get_async_session
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.task import (
    TaskCreate,
    TaskListResponse,
    TaskResponse,
    TaskUpdate,
)
from app.services import task_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


def _db_error(operation: str, user_id, exc: Exception) -> HTTPException:
    """Log a database error and return a safe 503 HTTPException."""
    logger.error("Database error during %s for user %s: %s", operation, user_id, exc)
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail=f"Database error during {operation}. Please try again.",
    )


@router.post(
    "",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_task(
    task_data: TaskCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> TaskResponse:
    """Create a new task for the authenticated user."""
    logger.info("Creating task for user %s", current_user.id)
    try:
        result = await task_service.create_task(db, str(current_user.id), task_data)
        return TaskResponse(**result)
    except SQLAlchemyError as e:
        raise _db_error("create_task", current_user.id, e)


@router.get(
    "",
    response_model=TaskListResponse,
)
async def list_tasks(
    q: Optional[str] = Query(default=None, description="Full-text search"),
    status_filter: Optional[str] = Query(default=None, alias="status", description="Filter: completed or incomplete"),
    priority: Optional[str] = Query(default=None, description="Filter by priority"),
    tag: Optional[str] = Query(default=None, description="Filter by tag name"),
    overdue: Optional[bool] = Query(default=None, description="Filter overdue tasks"),
    due_from: Optional[datetime] = Query(default=None, description="Due date from"),
    due_to: Optional[datetime] = Query(default=None, description="Due date to"),
    sort_by: str = Query(default="created_at", description="Sort field"),
    sort_order: str = Query(default="desc", description="Sort direction: asc or desc"),
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> TaskListResponse:
    """List tasks with search, filter, sort, and pagination."""
    logger.info("Listing tasks for user %s", current_user.id)
    try:
        result = await task_service.get_tasks(
            db, str(current_user.id),
            q=q, status=status_filter, priority=priority, tag=tag,
            overdue=overdue, due_from=due_from, due_to=due_to,
            sort_by=sort_by, sort_order=sort_order,
            page=page, page_size=page_size,
        )
        return TaskListResponse(
            tasks=[TaskResponse(**t) for t in result["tasks"]],
            total=result["total"],
            page=result["page"],
            page_size=result["page_size"],
            total_pages=result["total_pages"],
        )
    except SQLAlchemyError as e:
        raise _db_error("list_tasks", current_user.id, e)


@router.get(
    "/{task_id}",
    response_model=TaskResponse,
)
async def get_task(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> TaskResponse:
    """Get a specific task by ID."""
    logger.info("Getting task %s for user %s", task_id, current_user.id)
    try:
        result = await task_service.get_task_response(db, str(current_user.id), task_id)
    except SQLAlchemyError as e:
        raise _db_error("get_task", current_user.id, e)
    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return TaskResponse(**result)


@router.patch(
    "/{task_id}",
    response_model=TaskResponse,
)
async def patch_task(
    task_id: UUID,
    task_data: TaskUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> TaskResponse:
    """Partially update a task."""
    logger.info("Patching task %s for user %s", task_id, current_user.id)
    try:
        result = await task_service.update_task(db, str(current_user.id), task_id, task_data)
    except SQLAlchemyError as e:
        raise _db_error("patch_task", current_user.id, e)
    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return TaskResponse(**result)


@router.put(
    "/{task_id}",
    response_model=TaskResponse,
)
async def update_task(
    task_id: UUID,
    task_data: TaskUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> TaskResponse:
    """Update a task (PUT alias for PATCH)."""
    return await patch_task(task_id, task_data, current_user, db)


@router.delete(
    "/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_task(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> None:
    """Delete a task."""
    logger.info("Deleting task %s for user %s", task_id, current_user.id)
    try:
        deleted = await task_service.delete_task(db, str(current_user.id), task_id)
    except SQLAlchemyError as e:
        raise _db_error("delete_task", current_user.id, e)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")


@router.patch(
    "/{task_id}/complete",
    response_model=TaskResponse,
)
async def toggle_task_completion(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> TaskResponse:
    """Toggle task completion status."""
    logger.info("Toggling completion for task %s for user %s", task_id, current_user.id)
    try:
        result = await task_service.toggle_task_completion(db, str(current_user.id), task_id)
    except SQLAlchemyError as e:
        raise _db_error("toggle_task_completion", current_user.id, e)
    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return TaskResponse(**result)
