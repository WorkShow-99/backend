from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.models.booking import Booking

HOLD_DURATION_HOURS = 24


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def booking_end(booking: Booking) -> datetime:
    return booking.requested_start_at + timedelta(
        minutes=booking.duration_minutes
    )


def expire_pending_holds(db: Session) -> None:
    now = utc_now()

    expired = db.scalars(
        select(Booking)
        .where(
            Booking.status == "pending",
            Booking.hold_expires_at.is_not(None),
            Booking.hold_expires_at <= now,
        )
        .with_for_update()
    ).all()

    for booking in expired:
        booking.status = "expired"
        booking.hold_expires_at = None

    if expired:
        db.flush()


def ensure_time_not_held(
    db: Session,
    start_at: datetime,
    end_at: datetime,
    exclude_booking_id: int | None = None,
) -> None:
    now = utc_now()

    active_booking = or_(
        Booking.status == "confirmed",
        and_(
            Booking.status == "pending",
            Booking.hold_expires_at.is_not(None),
            Booking.hold_expires_at > now,
        ),
    )

    statement = select(Booking).where(
        active_booking,
        Booking.requested_start_at < end_at,
        Booking.requested_start_at
        + timedelta(minutes=Booking.duration_minutes)
        > start_at,
    )

    if exclude_booking_id is not None:
        statement = statement.where(
            Booking.id != exclude_booking_id
        )

    if db.scalar(statement):
        raise HTTPException(
            status_code=409,
            detail="This time is held by another request or confirmed booking.",
        )