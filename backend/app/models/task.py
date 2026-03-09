"""
Task SQLModel definition.

Represents a work item to be tracked by a user.
Extended with priority, due_date, recurrence_rule, parent_task_id.
"""

from datetime import datetime, timezone
from typing import Optional
from uuid import UUID, uuid4

from sqlalchemy import DateTime, JSON
from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    """Return current UTC time as a timezone-aware datetime."""
    return datetime.now(timezone.utc)


class Task(SQLModel, table=True):
    """Task database model."""

    __tablename__ = "tasks"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: str = Field(index=True, nullable=False)
    title: str = Field(max_length=255, nullable=False)
    description: Optional[str] = Field(default=None, max_length=2000)
    completed: bool = Field(default=False)
    priority: str = Field(default="medium", max_length=10, nullable=False)
    due_date: Optional[datetime] = Field(
        default=None,
        sa_type=DateTime(timezone=True),
    )
    recurrence_rule: Optional[dict] = Field(default=None, sa_type=JSON)
    parent_task_id: Optional[UUID] = Field(
        default=None,
        foreign_key="tasks.id",
    )

    created_at: datetime = Field(
        default_factory=_utcnow,
        sa_type=DateTime(timezone=True),
    )
    updated_at: datetime = Field(
        default_factory=_utcnow,
        sa_type=DateTime(timezone=True),
    )
