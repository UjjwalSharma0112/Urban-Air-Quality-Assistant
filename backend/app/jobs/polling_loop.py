import asyncio
import logging

from app.core.database import SessionLocal
from app.services.maintenance_service import run_due_checks

logger = logging.getLogger(__name__)
POLL_INTERVAL_SECONDS = 120


async def maintenance_polling_loop() -> None:
    """Periodically update maintenance due/overdue states every 2 minutes."""
    while True:
        try:
            db = SessionLocal()
            try:
                run_due_checks(db)
            finally:
                db.close()
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.warning("Maintenance polling loop error: %s", exc)

        await asyncio.sleep(POLL_INTERVAL_SECONDS)
