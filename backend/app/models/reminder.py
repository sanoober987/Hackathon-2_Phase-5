"""Reminder SQLModel definition."""

from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import DateTime
from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Reminder(SQLModel, table=True):
    __tablename__ = "reminders"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    task_id: UUID = Field(foreign_key="tasks.id", nullable=False, index=True)
    user_id: str = Field(index=True, nullable=False)
    offset_minutes: int = Field(nullable=False)
    trigger_at: datetime = Field(
        nullable=False,
        sa_type=DateTime(timezone=True),
        index=True,
    )
    fired: bool = Field(default=False)
    created_at: datetime = Field(
        default_factory=_utcnow,
        sa_type=DateTime(timezone=True),
    )
