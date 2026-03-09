"""
Reminder worker — polls for due reminders and fires them as domain events.
"""

import asyncio
import logging

from app.config import get_settings
from app.database import AsyncSessionLocal
from app.services import event_service, reminder_service

logger = logging.getLogger(__name__)


async def reminder_worker_loop():
    """Background loop that polls for and fires due reminders."""
    settings = get_settings()
    interval = settings.reminder_poll_interval_seconds
    batch_size = settings.reminder_batch_size

    logger.info("Reminder worker started (poll=%ds, batch=%d)", interval, batch_size)

    while True:
        try:
            async with AsyncSessionLocal() as db:
                reminders = await reminder_service.get_due_reminders(db, batch_size)
                for r in reminders:
                    r.fired = True
                    db.add(r)
                    await event_service.create_event(
                        db,
                        event_type="reminder.triggered",
                        user_id=r.user_id,
                        entity_id=r.id,
                        payload={
                            "reminder_id": str(r.id),
                            "task_id": str(r.task_id),
                            "offset_minutes": r.offset_minutes,
                        },
                    )
                if reminders:
                    await db.commit()
                    logger.info("Fired %d reminders", len(reminders))
        except Exception:
            logger.exception("Reminder worker error")

        await asyncio.sleep(interval)
