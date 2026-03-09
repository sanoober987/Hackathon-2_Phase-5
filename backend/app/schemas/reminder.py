"""Pydantic schemas for Reminder API."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class ReminderCreate(BaseModel):
    """Schema for creating a reminder."""
    offset_minutes: int = Field(..., gt=0, description="Minutes before due date")


class ReminderResponse(BaseModel):
    """Schema for reminder response."""
    id: UUID
    task_id: UUID
    offset_minutes: int
    trigger_at: datetime
    fired: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class ReminderListResponse(BaseModel):
    """Schema for list of reminders."""
    reminders: list[ReminderResponse]
