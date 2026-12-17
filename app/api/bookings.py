
# from datetime import datetime, timedelta, timezone
# from typing import Annotated

# from fastapi import APIRouter, Depends, HTTPException, Query, status
# from app.schemas.booking import (
#     BookingCreateRequest,
#     BookingDecisionRequest,
#     BookingResponse,
#     BookingUpdateRequest,
# )

# from sqlalchemy.exc import IntegrityError


# from sqlalchemy import and_, or_, select, text
# from sqlalchemy import func
# from sqlalchemy.orm import Session

# from app.core.dependencies import get_current_user, require_admin
# from app.database.session import get_db
# from app.models.booking import AvailabilitySlot, Booking
# from app.models.user import User
# HOLD_DURATION_HOURS = 24





# client_router = APIRouter(
#     prefix="/bookings",
#     tags=["Bookings"],
#     dependencies=[Depends(get_current_user)],
# )

# admin_router = APIRouter(
#     prefix="/admin/bookings",
#     tags=["Admin - Bookings"],
#     dependencies=[Depends(require_admin)],
# )


# # ---------- Shared helpers ----------

# def utc_now() -> datetime:
#     return datetime.now(timezone.utc)


# def booking_end(booking: Booking) -> datetime:
#     return booking.requested_start_at + timedelta(
#         minutes=booking.duration_minutes
#     )


# def acquire_booking_lock(db: Session) -> None:
#     """
#     Serialize booking writes across requests in PostgreSQL.
#     All booking create/confirm/cancel operations must use this lock.
#     """
#     db.execute(
#         text("SELECT pg_advisory_xact_lock(:lock_key)"),
#         {"lock_key": 721904261},
#     )




# def expire_pending_holds(
#     db: Session,
#     user_id: int | None = None,
# ) -> bool:
#     """Expire pending bookings after their scheduled start time."""

#     now = utc_now()

#     conditions = [
#         Booking.status == "pending",
#         Booking.requested_start_at <= now,
#     ]

#     if user_id is not None:
#         conditions.append(Booking.user_id == user_id)

#     expired_bookings = db.scalars(
#         select(Booking)
#         .where(*conditions)
#         .with_for_update()
#     ).all()

#     for booking in expired_bookings:
#         booking.status = "expired"
#         booking.hold_expires_at = None

#     if expired_bookings:
#         db.flush()
#         return True

#     return False

# # def expire_pending_holds(db: Session) -> None:
# #     """Mark expired pending requests so their holds are released."""
# #     now = utc_now()

# #     expired_bookings = db.scalars(
# #         select(Booking)
# #         .where(
# #             Booking.status == "pending",
# #             Booking.hold_expires_at.is_not(None),
# #             Booking.hold_expires_at <= now,
# #         )
# #         .with_for_update()
# #     ).all()

# #     for booking in expired_bookings:
# #         booking.status = "expired"
# #         booking.hold_expires_at = None

# #     if expired_bookings:
# #         db.flush()


# # def ensure_time_is_free(
# #     db: Session,
# #     start_at: datetime,
# #     end_at: datetime,
# #     exclude_booking_id: int | None = None,
# # ) -> None:
# #     """
# #     Reject overlap with:
# #     - An admin-defined busy period (is_available=False).
# #     - A confirmed booking.
# #     - A pending booking whose hold has not expired.

# #     Intervals overlap when existing_start < requested_end
# #     and existing_end > requested_start.
# #     """
# #     now = utc_now()

# #     busy_periods = db.scalars(
# #         select(AvailabilitySlot).where(
# #             AvailabilitySlot.is_available.is_(False),
# #             AvailabilitySlot.start_at < end_at,
# #             AvailabilitySlot.end_at > start_at,
# #         )
# #     ).all()

# #     if busy_periods:
# #         raise HTTPException(
# #             status_code=status.HTTP_409_CONFLICT,
# #             detail="You are busy during the requested time.",
# #         )

# #     # statement = select(Booking).where(
# #     #     Booking.status == "confirmed"
# #     #     | (Booking.status == "pending")
# #     # )
# #     # statement = select(Booking)

# #     statement = select(Booking).where(
# #     Booking.status == "confirmed"
# #     | (Booking.status == "pending")
# # )
    
# #     # Explicitly construct the condition to avoid SQL operator-precedence issues.
# #     from sqlalchemy import and_, or_

# #     statement = select(Booking).where(
# #         or_(
# #             Booking.status == "confirmed",
# #             and_(
# #                 Booking.status == "pending",
# #                 Booking.hold_expires_at.is_not(None),
# #                 Booking.hold_expires_at > now,
# #             ),
# #         )
# #     )

# #     if exclude_booking_id is not None:
# #         statement = statement.where(Booking.id != exclude_booking_id)

# #     existing_bookings = db.scalars(statement).all()

# #     for existing in existing_bookings:
# #         existing_end = booking_end(existing)

# #         if (
# #             existing.requested_start_at < end_at
# #             and existing_end > start_at
# #         ):
# #             raise HTTPException(
# #                 status_code=status.HTTP_409_CONFLICT,
# #                 detail=(
# #                     "This time overlaps an active pending hold "
# #                     "or a confirmed booking."
# #                 ),
# #             )


# def expire_pending_holds_and_commit(
#     db: Session,
# ) -> None:
#     """Persist expired booking statuses before continuing."""
#     expire_pending_holds(db)
#     db.commit()


# def ensure_time_is_free(
#     db: Session,
#     start_at: datetime,
#     end_at: datetime,
#     exclude_booking_id: int | None = None,
# ) -> None:
#     """Reject conflicts with busy periods and active bookings."""
#     now = utc_now()

#     # 1. Check admin-defined busy periods.
#     busy_periods = db.scalars(
#         select(AvailabilitySlot).where(
#             AvailabilitySlot.is_available.is_(False),
#             AvailabilitySlot.start_at < end_at,
#             AvailabilitySlot.end_at > start_at,
#         )
#     ).first()

#     if busy_periods:
#         raise HTTPException(
#             status_code=status.HTTP_409_CONFLICT,
#             detail="You are busy during the requested time.",
#         )

#     # 2. Check confirmed bookings and unexpired pending holds.
#     statement = select(Booking).where(
#         or_(
#             Booking.status == "confirmed",
#             and_(
#                 Booking.status == "pending",
#                 Booking.hold_expires_at.is_not(None),
#                 Booking.hold_expires_at > now,
#             ),
#         )
#     )

#     if exclude_booking_id is not None:
#         statement = statement.where(Booking.id != exclude_booking_id)

#     existing_bookings = db.scalars(statement).all()

#     for existing in existing_bookings:
#         existing_end = booking_end(existing)

#         if (
#             existing.requested_start_at < end_at
#             and existing_end > start_at
#         ):
#             raise HTTPException(
#                 status_code=status.HTTP_409_CONFLICT,
#                 detail=(
#                     "This time overlaps an active pending hold "
#                     "or a confirmed booking."
#                 ),
#             )

# # ---------- Client endpoints ----------

# @client_router.post(
#     "",
#     response_model=BookingResponse,
#     status_code=status.HTTP_201_CREATED,
# )
# def create_booking(
#     payload: BookingCreateRequest,
#     current_user: Annotated[User, Depends(get_current_user)],
#     db: Annotated[Session, Depends(get_db)],
# ):
#     try:
#         acquire_booking_lock(db)
#         # expire_pending_holds(db)
#         has_expired_bookings = expire_pending_holds(db,user_id=current_user.id,)

#         if has_expired_bookings:
#             db.commit()

#         user_total_db = db.scalar(
#             select(func.count(Booking.id)).where(
#                 Booking.user_id == current_user.id,
#                 Booking.status == "pending",
#             )
#         )
#         if user_total_db >= 3:
#             raise HTTPException(
#                 status_code=status.HTTP_409_CONFLICT,
#                 detail="You have reached the maximum number of pending bookings (3).",
#             )
#         start_at = payload.requested_start_at.astimezone(timezone.utc)

#         if start_at <= utc_now():
#             raise HTTPException(
#                 status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
#                 detail="The requested time must be in the future.",
#             )

#         end_at = start_at + timedelta(
#             minutes=payload.duration_minutes
#         )

#         ensure_time_is_free(db, start_at, end_at)

#         booking = Booking(
#             user_id=current_user.id,
#             slot_id=None,
#             booking_type=payload.booking_type,
#             request_type="custom",
#             requested_start_at=start_at,
#             duration_minutes=payload.duration_minutes,
#             location=payload.location,
#             message=payload.message,
#             status="pending",
#             hold_expires_at=None
#             + timedelta(hours=HOLD_DURATION_HOURS),
#         )

#         db.add(booking)
#         db.commit()
#         db.refresh(booking)

#         print("Booking created successfully.")
#         return booking

#     except Exception:
#         db.rollback()
#         raise

# @client_router.get(
#     "/mine",
#     response_model=list[BookingResponse],
# )
# def list_my_bookings(
#     current_user: Annotated[User, Depends(get_current_user)],
#     db: Annotated[Session, Depends(get_db)],
# ):
#     bookings = db.scalars(
#         select(Booking)
#         .where(Booking.user_id == current_user.id)
#         .order_by(Booking.created_at.desc())
#     ).all()

#     return bookings

# @client_router.patch(
#     "/{booking_id}/cancel",
#     response_model=BookingResponse,
# )
# def cancel_my_booking(
#     booking_id: int,
#     current_user: Annotated[User, Depends(get_current_user)],
#     db: Annotated[Session, Depends(get_db)],
# ):
#     try:
#         acquire_booking_lock(db)
#         # expire_pending_holds(db)

#         has_expired_bookings = expire_pending_holds(db,user_id=current_user.id,)
    
#         if has_expired_bookings:
#             db.commit()

#         booking = db.get(Booking, booking_id)

#         if booking is None or booking.user_id != current_user.id:
#             raise HTTPException(
#                 status_code=status.HTTP_404_NOT_FOUND,
#                 detail="Booking not found.",
#             )

#         if booking.status not in ("pending", "confirmed"):
#             raise HTTPException(
#                 status_code=status.HTTP_409_CONFLICT,
#                 detail="This booking cannot be cancelled.",
#             )

#         booking.status = "cancelled"
#         booking.hold_expires_at = None

#         db.commit()
#         db.refresh(booking)
#         return booking

#     except Exception:
#         db.rollback()
#         raise






# @client_router.patch(
#     "/update/{booking_id}",
#     response_model=BookingResponse,
# )
# def update_my_booking(
#     booking_id: int,
#     current_user: Annotated[User, Depends(get_current_user)],
#     db: Annotated[Session, Depends(get_db)],
#     payload: BookingUpdateRequest,
# ):
#     try:
#         acquire_booking_lock(db)
#         # expire_pending_holds(db)

#         has_expired_bookings = expire_pending_holds(db,user_id=current_user.id,)
    
#         if has_expired_bookings:
#             db.commit()

#         booking = db.scalar(
#             select(Booking).where(
#                 Booking.id == booking_id,
#                 Booking.user_id == current_user.id,
#             )
#         )

#         if booking is None:
#             raise HTTPException(
#                 status_code=status.HTTP_404_NOT_FOUND,
#                 detail="Booking not found.",
#             )

#         if booking.status not in ("pending", "confirmed"):
#             raise HTTPException(
#                 status_code=status.HTTP_409_CONFLICT,
#                 detail="This booking cannot be updated.",
#             )

#         start_at = payload.start_at.astimezone(timezone.utc)
#         end_at = payload.end_at.astimezone(timezone.utc)

#         if start_at <= utc_now():
#             raise HTTPException(
#                 status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
#                 detail="The requested time must be in the future.",
#             )

#         if end_at <= start_at:
#             raise HTTPException(
#                 status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
#                 detail="The requested end time must be after the start time.",
#             )

#         ensure_time_is_free(
#             db,
#             start_at,
#             end_at,
#             exclude_booking_id=booking.id,
#         )

#         booking.booking_type = payload.booking_type
#         booking.requested_start_at = start_at
#         booking.duration_minutes = payload.duration_minutes
#         booking.location = payload.location
#         booking.message = payload.message
#         booking.status = "pending"
#         booking.hold_expires_at = None
#         # utc_now() + timedelta(
#         #     hours=HOLD_DURATION_HOURS
#         # )

#         db.commit()
#         db.refresh(booking)
#         return booking

#     except Exception:
#         db.rollback()
#         raise

# # ---------- Admin endpoints ----------

# @admin_router.get(
#     "",
#     response_model=list[BookingResponse],
# )
# def list_all_bookings(
#     db: Annotated[Session, Depends(get_db)],
#     booking_status: str | None = Query(
#         default=None,
#         alias="status",
#         pattern="^(pending|confirmed|rejected|cancelled|expired)$",
#     ),
#     skip: int = Query(default=0, ge=0),
#     limit: int = Query(default=20, ge=1, le=100),
# ):
#     try:
#         acquire_booking_lock(db)
#         # expire_pending_holds(db)
#         expire_pending_holds_and_commit(db)
#         # has_expired_bookings = expire_pending_holds(db,user_id=current_user.id,)
                
#         # if has_expired_bookings:
#         #     db.commit()

#         statement = select(Booking)

#         if booking_status:
#             statement = statement.where(
#                 Booking.status == booking_status
#             )

#         bookings = db.scalars(
#             statement
#             .order_by(Booking.created_at.desc())
#             .offset(skip)
#             .limit(limit)
#         ).all()

#         db.commit()
#         return bookings

#     except Exception:
#         db.rollback()
#         raise




# @admin_router.patch(
#     "/{booking_id}/status",
#     response_model=BookingResponse,
# )
# def update_booking_status(
#     booking_id: int,
#     payload: BookingDecisionRequest,
#     db: Annotated[Session, Depends(get_db)],
# ):
#     try:
#         acquire_booking_lock(db)
#         # expire_pending_holds(db)
#         expire_pending_holds_and_commit(db)
#         # has_expired_bookings = expire_pending_holds(db,user_id=current_user.id,)
        
#         # if has_expired_bookings:
#         #     db.commit()

#         booking = db.get(Booking, booking_id)

#         if booking is None:
#             raise HTTPException(
#                 status_code=status.HTTP_404_NOT_FOUND,
#                 detail="Booking not found.",
#             )

#         if payload.status == "confirmed":
#             if booking.status != "pending":
#                 raise HTTPException(
#                     status_code=status.HTTP_409_CONFLICT,
#                     detail="Only pending bookings can be confirmed.",
#                 )

#             if (
#                 booking.hold_expires_at is None
#                 or booking.hold_expires_at <= utc_now()
#             ):
#                 raise HTTPException(
#                     status_code=status.HTTP_409_CONFLICT,
#                     detail="This booking hold has expired.",
#                 )

#             ensure_time_is_free(
#                 db,
#                 booking.requested_start_at,
#                 booking_end(booking),
#                 exclude_booking_id=booking.id,
#             )

#         elif payload.status == "rejected":
#                 if booking.status != "pending":
#                     raise HTTPException(
#                         status_code=status.HTTP_409_CONFLICT,
#                         detail="Only pending bookings can be rejected.",
#                     )

#         elif payload.status == "cancelled":
#             if booking.status not in ("pending", "confirmed"):
#                 raise HTTPException(
#                     status_code=status.HTTP_409_CONFLICT,
#                     detail="Only pending or confirmed bookings can be cancelled.",
#                 )

#         booking.status = payload.status
#         booking.hold_expires_at = None

#         db.commit()
#         db.refresh(booking)
#         return booking

#     except Exception:
#         db.rollback()
#         raise



from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import  func, or_, select, text
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_admin
from app.database.session import get_db
from app.models.booking import Booking,AvailabilitySlot
# from app.core.booking_rules import allowed_transitions_for, edit_lock_reason
from app.models.user import User
# from app.schemas.booking import (
#     AdminBookingListResponse,
#     AdminBookingResponse,
#     AdminBookingUserResponse,
#     BookingCreateRequest,
#     BookingDecisionRequest,
#     BookingResponse,
#     BookingUpdateRequest,
# )

from zoneinfo import ZoneInfo



from app.core.booking_rules import (
    allowed_transitions_for,
    can_edit_details,
    edit_lock_reason,
)
from app.schemas.booking import (
    AdminBookingListResponse,
    AdminBookingResponse,
    AdminBookingUpdateRequest,   # new
    AdminBookingUserResponse,
    BookingCreateRequest,
    BookingDecisionRequest,
    BookingResponse,
    BookingUpdateRequest,
)

# ============================================================
# ROUTERS
# ============================================================

client_router = APIRouter(
    prefix="/bookings",
    tags=["Bookings"],
    dependencies=[Depends(get_current_user)],
)

admin_router = APIRouter(
    prefix="/admin/bookings",
    tags=["Admin - Bookings"],
    dependencies=[Depends(require_admin)],
)

INDIA_TZ = ZoneInfo("Asia/Kolkata")
DETAIL_FIELDS = {"booking_type", "requested_start_at", "duration_minutes", "location", "message"}




def validate_booking_date(requested_at: datetime) -> datetime:
    """
    Allow booking requests only from tomorrow onwards
    according to India Standard Time.
    """

    requested_ist = requested_at.astimezone(INDIA_TZ)
    today_ist = datetime.now(INDIA_TZ).date()

    if requested_ist.date() <= today_ist:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Bookings can only be requested from tomorrow onwards.",
        )

    return requested_ist.astimezone(timezone.utc)
# ============================================================
# CONSTANTS
# ============================================================

BOOKING_LOCK_KEY = 721904261
MAX_PENDING_BOOKINGS_PER_USER = 3

BOOKING_STATUSES = {
    "pending",
    "confirmed",
    "rejected",
    "cancelled",
    "expired",
    "over",
    "done",
}


# ============================================================
# SHARED HELPERS
# ============================================================

def utc_now() -> datetime:
    return datetime.now(timezone.utc)



def build_admin_booking(db: Session, booking: Booking) -> AdminBookingResponse:
    user = db.get(User, booking.user_id)
    return AdminBookingResponse(
        **BookingResponse.model_validate(booking).model_dump(),
        user=AdminBookingUserResponse.model_validate(user),
    )

def booking_end(booking: Booking) -> datetime:
    return booking.requested_start_at + timedelta(
        minutes=booking.duration_minutes
    )


def acquire_booking_lock(db: Session) -> None:
    """
    Serialize booking write operations.

    This PostgreSQL transaction-level advisory lock must remain
    held until the current transaction commits or rolls back.
    """
    db.execute(
        text("SELECT pg_advisory_xact_lock(:lock_key)"),
        {"lock_key": BOOKING_LOCK_KEY},
    )


def expire_pending_bookings(
    db: Session,
    user_id: int | None = None,
) -> bool:
    """
    Expire pending requests once their scheduled start time passes.

    There is no 24-hour expiry policy.
    This function does not commit; the caller owns the transaction.
    """

    print("this is running")
    conditions = [
        Booking.status == "pending",
        Booking.requested_start_at <= utc_now(),
    ]

    if user_id is not None:
        conditions.append(Booking.user_id == user_id)

    expired_bookings = db.scalars(
        select(Booking)
        .where(*conditions)
        .with_for_update()
    ).all()

    for booking in expired_bookings:
        booking.status = "expired"
        booking.hold_expires_at = None

    if expired_bookings:
        db.flush()
        return True

    return False

def expire_overdue_and_commit(db: Session) -> None:
    """Mark pending requests whose time has passed as expired, then release the lock."""
    acquire_booking_lock(db)
    expire_pending_bookings(db)
    db.commit()

def ensure_time_is_free(
    db: Session,
    start_at: datetime,
    end_at: datetime,
    exclude_booking_id: int | None = None,
) -> None:
    """
    Check whether a requested time conflicts with:

    1. Admin-defined busy periods.
    2. Confirmed bookings.

    Pending requests do not block the calendar.
    """

    busy_period = db.scalars(
        select(AvailabilitySlot).where(
            AvailabilitySlot.is_available.is_(False),
            AvailabilitySlot.start_at < end_at,
            AvailabilitySlot.end_at > start_at,
        )
    ).first()

    if busy_period:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You are busy during the requested time.",
        )

    statement = select(Booking).where(
        Booking.status == "confirmed",
        Booking.requested_start_at < end_at,
    )

    if exclude_booking_id is not None:
        statement = statement.where(
            Booking.id != exclude_booking_id
        )

    existing_bookings = db.scalars(statement).all()

    for existing in existing_bookings:
        if booking_end(existing) > start_at:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This time overlaps a confirmed booking.",
            )


def get_booking_or_404(
    db: Session,
    booking_id: int,
) -> Booking:
    booking = db.get(Booking, booking_id)

    if booking is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booking not found.",
        )

    return booking


# ============================================================
# CLIENT ENDPOINTS
# ============================================================

@client_router.post(
    "",
    response_model=BookingResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_booking(
    payload: BookingCreateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    try:
        start_at = validate_booking_date(
            payload.requested_start_at
        )

        booking = Booking(
            user_id=current_user.id,
            slot_id=None,
            booking_type=payload.booking_type,
            request_type="custom",
            requested_start_at=start_at,
            duration_minutes=payload.duration_minutes,
            location=payload.location,
            message=payload.message,
            status="pending",
            hold_expires_at=None,
        )

        db.add(booking)
        db.commit()
        db.refresh(booking)

        return booking

    except Exception:
        db.rollback()
        raise
# def create_booking(
#     payload: BookingCreateRequest,
#     current_user: Annotated[User, Depends(get_current_user)],
#     db: Annotated[Session, Depends(get_db)],
# ):
#     try:
#         acquire_booking_lock(db)

#         expire_pending_bookings(
#             db,
#             user_id=current_user.id,
#         )

#         pending_count = db.scalar(
#             select(func.count(Booking.id)).where(
#                 Booking.user_id == current_user.id,
#                 Booking.status == "pending",
#             )
#         ) or 0

#         if pending_count >= MAX_PENDING_BOOKINGS_PER_USER:
#             raise HTTPException(
#                 status_code=status.HTTP_409_CONFLICT,
#                 detail="You have reached the maximum number of pending bookings (3).",
#             )

#         start_at = payload.requested_start_at.astimezone(timezone.utc)

#         if start_at <= utc_now():
#             raise HTTPException(
#                 status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
#                 detail="The requested time must be in the future.",
#             )

#         end_at = start_at + timedelta(
#             minutes=payload.duration_minutes
#         )

#         ensure_time_is_free(db, start_at, end_at)

#         booking = Booking(
#             user_id=current_user.id,
#             slot_id=None,
#             booking_type=payload.booking_type,
#             request_type="custom",
#             requested_start_at=start_at,
#             duration_minutes=payload.duration_minutes,
#             location=payload.location,
#             message=payload.message,
#             status="pending",
#             hold_expires_at=None,
#         )

#         db.add(booking)
#         db.commit()
#         db.refresh(booking)

#         return booking

#     except Exception:
#         db.rollback()
#         raise

    
@client_router.get(
    "/mine",
    response_model=list[BookingResponse],
)
def list_my_bookings(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    return db.scalars(
        select(Booking)
        .where(Booking.user_id == current_user.id)
        .order_by(Booking.created_at.desc(), Booking.id.desc())
    ).all()


@client_router.patch(
    "/{booking_id}/cancel",
    response_model=BookingResponse,
)
def cancel_my_booking(
    booking_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    try:
        acquire_booking_lock(db)

        # expire_pending_bookings(
        #     db,
        #     user_id=current_user.id,
        # )

        booking = db.scalar(
            select(Booking).where(
                Booking.id == booking_id,
                Booking.user_id == current_user.id,
            )
        )

        if booking is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Booking not found.",
            )

        if booking.status not in ("pending", "confirmed"):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This booking cannot be cancelled.",
            )

        booking.status = "cancelled"
        booking.hold_expires_at = None

        db.commit()
        db.refresh(booking)

        return booking

    except Exception:
        db.rollback()
        raise


@client_router.patch(
    "/update/{booking_id}",
    response_model=BookingResponse,
)
def update_my_booking(
    booking_id: int,
    payload: BookingUpdateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    try:
        acquire_booking_lock(db)

        expire_pending_bookings(
            db,
            user_id=current_user.id,
        )

        booking = db.scalar(
            select(Booking).where(
                Booking.id == booking_id,
                Booking.user_id == current_user.id,
            )
        )

        if booking is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Booking not found.",
            )

        if booking.status not in ("pending", "confirmed"):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This booking cannot be updated.",
            )

        start_at = validate_booking_date(payload.start_at)

        end_at = payload.end_at.astimezone(timezone.utc)

        # if start_at <= utc_now():
        #     raise HTTPException(
        #         status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        #         detail="The requested time must be in the future.",
        #     )

        if end_at <= start_at:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="The requested end time must be after the start time.",
            )

        expected_end = start_at + timedelta(
            minutes=payload.duration_minutes
        )

        if expected_end != end_at:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="End time must match the selected duration.",
            )

        # ensure_time_is_free(
        #     db,
        #     start_at,
        #     end_at,
        #     exclude_booking_id=booking.id,
        # )

        booking.booking_type = payload.booking_type
        booking.requested_start_at = start_at
        booking.duration_minutes = payload.duration_minutes
        booking.location = payload.location
        booking.message = payload.message

        # Changes require admin review again.
        booking.status = "pending"
        booking.hold_expires_at = None

        db.commit()
        db.refresh(booking)

        return booking

    except Exception:
        db.rollback()
        raise


# ============================================================
# ADMIN ENDPOINTS
# ============================================================

# @admin_router.get(
#     "",
#     response_model=AdminBookingListResponse,
# )
# def list_all_bookings(
#     db: Annotated[Session, Depends(get_db)],
#     booking_status: str | None = Query(
#         default=None,
#         alias="status",
#         pattern="^(pending|confirmed|rejected|cancelled|expired|over|done)$",
#     ),
#     booking_type: str | None = Query(
#         default=None,
#         pattern="^(coffee|walk|movie|chess|other)$",
#     ),
#     search: str | None = Query(default=None, max_length=100),
#     start_date: datetime | None = Query(default=None),
#     end_date: datetime | None = Query(default=None),
#     skip: int = Query(default=0, ge=0),
#     limit: int = Query(default=20, ge=1, le=100),
# ):
#     query = select(Booking).join(
#         User,
#         User.id == Booking.user_id,
#     )

#     # Filter by booking status
#     if booking_status:
#         query = query.where(Booking.status == booking_status)

#     # Filter by booking type
#     if booking_type:
#         query = query.where(Booking.booking_type == booking_type)

#     # Search by user name or email
#     if search and search.strip():
#         term = f"%{search.strip()}%"
#         query = query.where(
#             or_(
#                 User.name.ilike(term),
#                 User.email.ilike(term),
#             )
#         )

#     # Filter by requested booking date
#     if start_date:
#         query = query.where(
#             Booking.requested_start_at >= start_date
#         )

#     if end_date:
#         query = query.where(
#             Booking.requested_start_at <= end_date
#         )

#     if start_date and end_date and start_date > end_date:
#         raise HTTPException(
#             status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
#             detail="start_date must be before or equal to end_date.",
#         )

#     # Count all matching records before pagination
#     total = db.scalar(
#         select(func.count()).select_from(query.subquery())
#     ) or 0

#     # Fetch current page
#     bookings = db.scalars(
#         query
#         .order_by(Booking.created_at.desc(), Booking.id.desc())
#         .offset(skip)
#         .limit(limit)
#     ).all()

#     return AdminBookingListResponse(
#         total=total,
#         skip=skip,
#         limit=limit,
#         bookings=bookings,
#     )


@admin_router.get(
    "",
    response_model=AdminBookingListResponse,
)
def list_all_bookings(
    db: Annotated[Session, Depends(get_db)],
    booking_status: str | None = Query(
        default=None,
        alias="status",
        pattern="^(pending|confirmed|rejected|cancelled|expired|over|done)$",
    ),
    booking_type: str | None = Query(
        default=None,
        pattern="^(coffee|walk|movie|chess|other)$",
    ),
    search: str | None = Query(default=None, max_length=100),
    start_date: datetime | None = Query(default=None),
    end_date: datetime | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
):
    query = select(Booking, User).join(
        User,
        User.id == Booking.user_id,
    )

    if booking_status:
        query = query.where(Booking.status == booking_status)

    if booking_type:
        query = query.where(Booking.booking_type == booking_type)

    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.where(
            or_(
                User.name.ilike(term),
                User.email.ilike(term),
            )
        )

    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=422,
            detail="start_date must be before or equal to end_date.",
        )

    if start_date:
        query = query.where(
            Booking.requested_start_at >= start_date
        )

    if end_date:
        query = query.where(
            Booking.requested_start_at <= end_date
        )

    total = db.scalar(
        select(func.count()).select_from(
            query.with_only_columns(Booking.id).subquery()
        )
    ) or 0

    rows = db.execute(
        query
        .order_by(Booking.created_at.desc(), Booking.id.desc())
        .offset(skip)
        .limit(limit)
    ).all()

    bookings = [
        AdminBookingResponse(
            **BookingResponse.model_validate(booking).model_dump(),
            user=AdminBookingUserResponse.model_validate(user),
        )
        for booking, user in rows
    ]

    return AdminBookingListResponse(
        total=total,
        skip=skip,
        limit=limit,
        bookings=bookings,
    )

@admin_router.get(
    "/{booking_id}",
    response_model=AdminBookingResponse,
)
def get_booking_details(
    booking_id: int,
    db: Annotated[Session, Depends(get_db)],
):
    result = db.execute(
        select(Booking, User)
        .join(User, User.id == Booking.user_id)
        .where(Booking.id == booking_id)
    ).first()

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booking not found.",
        )

    booking, user = result

    return AdminBookingResponse(
        **BookingResponse.model_validate(booking).model_dump(),
        user=AdminBookingUserResponse.model_validate(user),
    )

@admin_router.patch(
    "/{booking_id}/statuss",
    response_model=BookingResponse,
)
def update_booking_status(
    booking_id: int,
    payload: BookingDecisionRequest,
    db: Annotated[Session, Depends(get_db)],
):
    try:
        acquire_booking_lock(db)

        # expire_pending_bookings(db)

        booking = get_booking_or_404(db, booking_id)

        # The expiry helper may have expired this booking.
        if booking.status == "expired":
            db.commit()

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This booking has expired and cannot be updated.",
            )

        if booking.requested_start_at <= utc_now():
            booking.status = "expired"
            booking.hold_expires_at = None
            db.commit()

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This booking has expired because its scheduled time has passed.",
            )
        # if payload.status == "confirmed":
        #     if booking.status != "pending":
        #         raise HTTPException(
        #             status_code=status.HTTP_409_CONFLICT,
        #             detail="Only pending bookings can be confirmed.",
        #         )

        #     if booking.requested_start_at <= utc_now():
        #         booking.status = "expired"
        #         booking.hold_expires_at = None
        #         db.commit()

        #         raise HTTPException(
        #             status_code=status.HTTP_409_CONFLICT,
        #             detail="This booking has already passed its scheduled start time.",
        #         )

        #     # ensure_time_is_free(
        #     #     db,
        #     #     booking.requested_start_at,
        #     #     booking_end(booking),
        #     #     exclude_booking_id=booking.id,
        #     # )

        if payload.status == "confirmed":
            if booking.status != "pending":
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Only pending bookings can be confirmed.",
                )

            if booking.requested_start_at <= utc_now():
                booking.status = "expired"
                booking.hold_expires_at = None
                db.commit()

                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="This booking has expired because its scheduled time has passed.",
                )

            booking.status = "confirmed"
        elif payload.status == "rejected":
            if booking.status != "pending":
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Only pending bookings can be rejected.",
                )

        elif payload.status == "cancelled":
            if booking.status not in ("pending", "confirmed"):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Only pending or confirmed bookings can be cancelled.",
                )

        else:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Unsupported booking decision.",
            )

        booking.status = payload.status
        booking.hold_expires_at = None

        db.commit()
        db.refresh(booking)

        return booking

    except Exception:
        db.rollback()
        raise




# app/api/admin.py -- ADD this endpoint (e.g. just above get_user_bookings).
# Your backend only had per-user bookings (/admin/users/{id}/bookings), so the
# dashboard's "all bookings" list needs this one. It reuses the same response
# schema, so nothing new to define.




@admin_router.patch(
    "/{booking_id}/status",
    response_model=AdminBookingResponse,  # was BookingResponse: now returns user + allowed_transitions
)
def update_booking_status(
    booking_id: int,
    payload: BookingDecisionRequest,
    db: Annotated[Session, Depends(get_db)],
):
    try:
        acquire_booking_lock(db)

        booking = get_booking_or_404(db, booking_id)

        # A pending request whose time has passed is expired, not editable.
        if booking.status == "pending" and booking.requested_start_at <= utc_now():
            booking.status = "expired"
            booking.hold_expires_at = None
            db.commit()

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This booking has expired because its scheduled time has passed.",
            )

        allowed = allowed_transitions_for(
            booking.status, booking.requested_start_at
        )

        if payload.status not in allowed:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    edit_lock_reason(booking.status, booking.requested_start_at)
                    or f"A {booking.status} booking cannot be changed to {payload.status}."
                ),
            )

        # Don't double-book: confirming must not overlap a confirmed booking
        # or one of your busy periods.
        if payload.status == "confirmed":
            ensure_time_is_free(
                db,
                booking.requested_start_at,
                booking_end(booking),
                exclude_booking_id=booking.id,
            )

        booking.status = payload.status
        booking.hold_expires_at = None

        db.commit()
        db.refresh(booking)

        return build_admin_booking(db, booking)

    except Exception:
        db.rollback()
        raise










@admin_router.patch("/{booking_id}", response_model=AdminBookingResponse)
def update_booking(
    booking_id: int,
    payload: AdminBookingUpdateRequest,
    db: Annotated[Session, Depends(get_db)],
):
    try:
        acquire_booking_lock(db)
        booking = get_booking_or_404(db, booking_id)
        now = utc_now()

        # Only the fields the frontend actually sent
        changes = payload.model_dump(exclude_unset=True)
        if not changes:
            raise HTTPException(status_code=422, detail="No changes provided.")

        # A pending booking whose time has passed is expired, not editable
        if booking.status == "pending" and booking.requested_start_at <= now:
            booking.status = "expired"
            booking.hold_expires_at = None
            db.commit()
            raise HTTPException(
                status_code=409,
                detail="This booking has expired because its scheduled time has passed.",
            )

        # Rules come from booking_rules.py (one place for all rules)
        allowed = allowed_transitions_for(booking.status, booking.requested_start_at, now)
        if not allowed:
            raise HTTPException(
                status_code=409,
                detail=edit_lock_reason(booking.status, booking.requested_start_at, now)
                or "This booking cannot be edited.",
            )

        # 1) Status change (if any)
        new_status = changes.get("status")
        if new_status == booking.status:
            new_status = None
        if new_status is not None and new_status not in allowed:
            raise HTTPException(
                status_code=409,
                detail=f"A {booking.status} booking cannot be changed to {new_status}.",
            )

        # 2) Detail changes (type, time, duration, location, message)
        detail_changes = {k: v for k, v in changes.items() if k in DETAIL_FIELDS}
        if detail_changes and not can_edit_details(booking.status, booking.requested_start_at, now):
            raise HTTPException(
                status_code=409,
                detail="The session has already started, so only the status can be changed.",
            )

        start_at = booking.requested_start_at
        duration = booking.duration_minutes

        if changes.get("requested_start_at") is not None:
            value = changes["requested_start_at"]
            if value.tzinfo is None or value.utcoffset() is None:
                raise HTTPException(status_code=422, detail="requested_start_at must include a timezone offset.")
            start_at = value.astimezone(timezone.utc)
            if start_at <= now:
                raise HTTPException(status_code=422, detail="The new time must be in the future.")

        if changes.get("duration_minutes") is not None:
            duration = changes["duration_minutes"]

        final_status = new_status or booking.status
        time_changed = start_at != booking.requested_start_at or duration != booking.duration_minutes

        # 3) No double booking when the result is "confirmed"
        if final_status == "confirmed" and (new_status == "confirmed" or time_changed):
            ensure_time_is_free(
                db, start_at, start_at + timedelta(minutes=duration),
                exclude_booking_id=booking.id,
            )

        # 4) Apply everything together, then save once
        booking.requested_start_at = start_at
        booking.duration_minutes = duration
        if changes.get("booking_type") is not None:
            booking.booking_type = changes["booking_type"]
        if "location" in changes:
            booking.location = changes["location"]
        if "message" in changes:
            booking.message = changes["message"]
        booking.status = final_status
        booking.hold_expires_at = None

        db.commit()
        db.refresh(booking)
        return build_admin_booking(db, booking)

    except Exception:
        db.rollback()
        raise