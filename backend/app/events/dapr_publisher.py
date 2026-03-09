"""Dapr pub/sub event publisher."""

import logging

import httpx

from app.config import get_settings
from app.events.publisher import EventPublisher
from app.schemas.event import EventEnvelope

logger = logging.getLogger(__name__)


class DaprEventPublisher(EventPublisher):
    """Publishes events via Dapr sidecar HTTP API."""

    def __init__(self):
        self._client = httpx.AsyncClient(timeout=5.0)

    async def publish(self, topic: str, event: EventEnvelope) -> bool:
        settings = get_settings()
        url = (
            f"http://localhost:{settings.dapr_http_port}"
            f"/v1.0/publish/{settings.dapr_pubsub_name}/{topic}"
        )
        try:
            resp = await self._client.post(url, json=event.model_dump(mode="json"))
            if resp.status_code in (200, 204):
                logger.info("Published event %s via Dapr to topic %s", event.type, topic)
                return True
            logger.warning("Dapr publish returned %d for %s", resp.status_code, event.type)
            return False
        except (httpx.ConnectError, httpx.TimeoutException):
            logger.warning("Dapr sidecar unavailable, event %s not published", event.type)
            return False
        except Exception:
            logger.exception("Dapr publish error for event %s", event.type)
            return False

    async def close(self) -> None:
        await self._client.aclose()
