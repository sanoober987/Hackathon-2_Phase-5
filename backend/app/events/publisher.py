"""Abstract event publisher interface."""

from abc import ABC, abstractmethod
from app.schemas.event import EventEnvelope


class EventPublisher(ABC):
    """Abstract base for event publishers."""

    @abstractmethod
    async def publish(self, topic: str, event: EventEnvelope) -> bool:
        """Publish an event to a topic. Returns True on success."""
        ...

    @abstractmethod
    async def close(self) -> None:
        """Close publisher resources."""
        ...
