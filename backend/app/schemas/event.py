"""Event envelope schema for Kafka/Dapr pub/sub."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel


class EventEnvelope(BaseModel):
    """Standard event envelope for domain events."""

    id: UUID
    type: str
    source: str = "todo-backend"
    time: datetime
    user_id: str
    data: dict[str, Any]
