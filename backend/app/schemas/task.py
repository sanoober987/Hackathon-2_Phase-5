"""
Pydantic request/response schemas for Task API.

Extended with priority, due_date, tags, recurrence_rule, search/filter/sort/pagination.
"""

from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


VALID_PRIORITIES = {"urgent", "high", "medium", "low"}
VALID_SORT_FIELDS = {"created_at", "due_date", "priority", "title", "updated_at"}
VALID_SORT_ORDERS = {"asc", "desc"}


class RecurrenceRuleSchema(BaseModel):
    """Schema for recurrence rule validation."""

    type: str = Field(..., description="daily, weekly, monthly, or custom")
    interval: int = Field(default=1, ge=1)
    days_of_week: Optional[list[int]] = Field(default=None, description="ISO weekdays 1-7")
    day_of_month: Optional[int] = Field(default=None, ge=1, le=31)
    active: bool = True

    @field_validator("type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        allowed = {"daily", "weekly", "monthly", "custom"}
        if v not in allowed:
            raise ValueError(f"Recurrence type must be one of: {allowed}")
        return v

    @field_validator("days_of_week")
    @classmethod
    def validate_days_of_week(cls, v: Optional[list[int]]) -> Optional[list[int]]:
        if v is not None:
            for d in v:
                if d < 1 or d > 7:
                    raise ValueError("days_of_week values must be 1-7 (ISO weekday)")
        return v


class TaskCreate(BaseModel):
    """Schema for creating a new task."""

    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = Field(default=None, max_length=2000)
    priority: str = Field(default="medium")
    due_date: Optional[datetime] = None
    tags: Optional[list[str]] = None
    recurrence_rule: Optional[RecurrenceRuleSchema] = None

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, v: str) -> str:
        v = v.lower()
        if v not in VALID_PRIORITIES:
            raise ValueError(f"Priority must be one of: {VALID_PRIORITIES}")
        return v


class TaskUpdate(BaseModel):
    """Schema for updating an existing task."""

    title: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = Field(default=None, max_length=2000)
    completed: Optional[bool] = Field(default=None)
    priority: Optional[str] = None
    due_date: Optional[datetime] = None
    recurrence_rule: Optional[RecurrenceRuleSchema] = None

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.lower()
            if v not in VALID_PRIORITIES:
                raise ValueError(f"Priority must be one of: {VALID_PRIORITIES}")
        return v


class TaskResponse(BaseModel):
    """Schema for task response."""

    id: UUID
    user_id: str
    title: str
    description: Optional[str]
    completed: bool
    priority: str
    due_date: Optional[datetime]
    is_overdue: bool = False
    tags: list[str] = []
    recurrence_rule: Optional[dict] = None
    parent_task_id: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TaskListResponse(BaseModel):
    """Schema for paginated list of tasks response."""

    tasks: list[TaskResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
