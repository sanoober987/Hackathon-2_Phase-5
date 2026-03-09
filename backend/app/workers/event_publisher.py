"""
Event publisher worker — polls outbox and publishes events via Dapr or Kafka.
"""

import asyncio
import logging
from typing import Optional

from sqlalchemy import select, update

from app.config import get_settings
from app.database import AsyncSessionLocal
from app.events.publisher import EventPublisher
from app.models.domain_event import DomainEvent
from app.schemas.event import EventEnvelope

logger = logging.getLogger(__name__)

# Topic routing by event type prefix
TOPIC_MAP = {
    "task.": "task-events",
    "reminder.": "reminder-events",
}


def _get_topic(event_type: str) -> str:
    for prefix, topic in TOPIC_MAP.items():
        if event_type.startswith(prefix):
            return topic
    return "task-events"


def _create_publisher() -> Optional[EventPublisher]:
    """Create the appropriate publisher based on config."""
    settings = get_settings()
    if settings.dapr_enabled:
        from app.events.dapr_publisher import DaprEventPublisher
        logger.info("Using Dapr event publisher")
        return DaprEventPublisher()
    elif settings.kafka_enabled:
        from app.events.kafka_publisher import KafkaEventPublisher
        logger.info("Using Kafka event publisher")
        return KafkaEventPublisher()
    else:
        logger.info("No event publisher configured (KAFKA_ENABLED=false, DAPR_ENABLED=false)")
        return None


async def event_publisher_loop():
    """Background loop that polls outbox and publishes events."""
    publisher = _create_publisher()
    if not publisher:
        logger.info("Event publisher worker idle — no publisher configured")
        while True:
            await asyncio.sleep(60)

    logger.info("Event publisher worker started")

    while True:
        try:
            async with AsyncSessionLocal() as db:
                result = await db.execute(
                    select(DomainEvent)
                    .where(DomainEvent.published == False)
                    .order_by(DomainEvent.created_at.asc())
                    .limit(50)
                )
                events = list(result.scalars().all())

                for ev in events:
                    envelope = EventEnvelope(
                        id=ev.id,
                        type=ev.event_type,
                        time=ev.created_at,
                        user_id=ev.user_id,
                        data=ev.payload,
                    )
                    topic = _get_topic(ev.event_type)
                    success = await publisher.publish(topic, envelope)
                    if success:
                        ev.published = True
                        db.add(ev)

                if events:
                    await db.commit()
                    published_count = sum(1 for e in events if e.published)
                    if published_count:
                        logger.info("Published %d/%d events", published_count, len(events))

        except Exception:
            logger.exception("Event publisher worker error")

        await asyncio.sleep(5)
