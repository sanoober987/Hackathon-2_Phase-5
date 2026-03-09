"""DomainEvent SQLModel definition (outbox table)."""

from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import DateTime, JSON
from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class DomainEvent(SQLModel, table=True):
    __tablename__ = "domain_events"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    event_type: str = Field(max_length=50, nullable=False)
    user_id: str = Field(nullable=False)
    entity_id: UUID = Field(nullable=False)
    payload: dict = Field(sa_type=JSON, nullable=False)
    published: bool = Field(default=False)
    created_at: datetime = Field(
        default_factory=_utcnow,
        sa_type=DateTime(timezone=True),
    )
