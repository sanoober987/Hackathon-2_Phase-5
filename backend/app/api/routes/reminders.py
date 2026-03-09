"""Reminder management endpoints."""

import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database import get_async_session
from app.models.user import User
from app.schemas.reminder import ReminderCreate, ReminderListResponse, ReminderResponse
from app.services import reminder_service

logger = logging.getLogger(__name__)

router = APIRouter(tags=["reminders"])


@router.post(
    "/api/tasks/{task_id}/reminders",
    response_model=ReminderResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_reminder(
    task_id: UUID,
    body: ReminderCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> ReminderResponse:
    """Create a reminder for a task."""
    try:
        reminder = await reminder_service.create_reminder(
            db, str(current_user.id), task_id, body.offset_minutes,
        )
        return ReminderResponse.model_validate(reminder)
    except ValueError as e:
        error_msg = str(e)
        if "not found" in error_msg:
            raise HTTPException(status_code=404, detail="Task not found")
        raise HTTPException(status_code=400, detail=error_msg)


@router.get(
    "/api/tasks/{task_id}/reminders",
    response_model=ReminderListResponse,
)
async def list_reminders(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> ReminderListResponse:
    """List reminders for a task."""
    reminders = await reminder_service.list_reminders(db, str(current_user.id), task_id)
    return ReminderListResponse(
        reminders=[ReminderResponse.model_validate(r) for r in reminders],
    )


@router.delete(
    "/api/tasks/{task_id}/reminders/{reminder_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_reminder(
    task_id: UUID,
    reminder_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> None:
    """Delete a reminder."""
    deleted = await reminder_service.delete_reminder(db, str(current_user.id), reminder_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Reminder not found")
