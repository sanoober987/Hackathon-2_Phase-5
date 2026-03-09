"""Kafka event publisher using aiokafka."""

import json
import logging

from app.config import get_settings
from app.events.publisher import EventPublisher
from app.schemas.event import EventEnvelope

logger = logging.getLogger(__name__)


class KafkaEventPublisher(EventPublisher):
    """Publishes events directly to Kafka using aiokafka."""

    def __init__(self):
        self._producer = None

    async def _ensure_producer(self):
        if self._producer is None:
            try:
                from aiokafka import AIOKafkaProducer
                settings = get_settings()
                self._producer = AIOKafkaProducer(
                    bootstrap_servers=settings.kafka_bootstrap_servers,
                    value_serializer=lambda v: json.dumps(v).encode("utf-8"),
                )
                await self._producer.start()
                logger.info("Kafka producer started")
            except Exception:
                logger.exception("Failed to start Kafka producer")
                self._producer = None
                raise

    async def publish(self, topic: str, event: EventEnvelope) -> bool:
        try:
            await self._ensure_producer()
            await self._producer.send_and_wait(
                topic,
                value=event.model_dump(mode="json"),
            )
            logger.info("Published event %s to Kafka topic %s", event.type, topic)
            return True
        except Exception:
            logger.exception("Failed to publish to Kafka: topic=%s event=%s", topic, event.type)
            return False

    async def close(self) -> None:
        if self._producer:
            await self._producer.stop()
            self._producer = None
