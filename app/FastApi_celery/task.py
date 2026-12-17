
import os
import logging

from celery import Celery
from app.database.session import SessionLocal
from app.api.bookings import expire_pending_bookings

logger = logging.getLogger(__name__)

redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")

app = Celery(
    "meet_pritam",
    broker=redis_url,
    backend=os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/1"),
)

app.conf.timezone = "UTC"

app.conf.beat_schedule = {
    "expire-pending-bookings-every-60-seconds": {
        "task": "app.FastApi_celery.task.dataBase_cleanup_task",
        "schedule": 60.0,
    },
}


@app.task(name="app.FastApi_celery.task.dataBase_cleanup_task")
def dataBase_cleanup_task():
    db = SessionLocal()

    try:
        has_expired = expire_pending_bookings(db)

        if has_expired:
            db.commit()
            logger.info("Expired pending bookings were updated.")
        else:
            db.rollback()
            logger.info("No pending bookings needed expiry.")

    except Exception:
        db.rollback()
        logger.exception("Booking expiry task failed.")
        raise

    finally:
        db.close()
