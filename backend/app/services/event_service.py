"""
Event service — creates domain events in the outbox table.

Events are stored in the domain_events table and published asynchronously
by the event_publisher worker. This ensures user operations are never
blocked by event publishing failures.
"""

import logging
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.domain_event import DomainEvent

logger = logging.getLogger(__name__)


async def create_event(
    db: AsyncSession,
    event_type: str,
    user_id: str,
    entity_id: UUID,
    payload: dict[str, Any],
) -> DomainEvent:
    """Insert a domain event into the outbox table."""
    event = DomainEvent(
        event_type=event_type,
        user_id=user_id,
        entity_id=entity_id,
        payload=payload,
    )
    db.add(event)
    # Event is committed as part of the caller's transaction
    logger.info("Domain event queued: type=%s entity=%s", event_type, entity_id)
    return event
