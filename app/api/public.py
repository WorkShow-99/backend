

from datetime import datetime, timedelta, timezone
from email.policy import strict
from operator import or_
import re
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query,status
from fastapi.responses import JSONResponse
from sqlalchemy import and_, select, text

from typing import Annotated, Optional
from sqlalchemy.orm import Session
from app.core.dependencies import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.models.booking import AvailabilitySlot, Booking 


from  sqlalchemy.exc import SQLAlchemyError
from app.schemas.availability import AvailabilitySlotResponse,AvailabilitySlotUpdate
from app.schemas.booking import BookingCreateRequest, BookingResponse, BookingUpdateRequest

from app.models.database_transection import process_expired_bookings
CALENDAR_TZ = ZoneInfo("Asia/Kolkata")
HOLD_DURATION_HOURS = 24

public_route_viewer = APIRouter(
    prefix="/availability",
    tags=["Availability"],
)


client_router = APIRouter(
    prefix="/bookings",
    tags=["Bookings"],
    dependencies=[Depends(get_current_user)],
)


@public_route_viewer.patch("/slots/{id}", response_model=AvailabilitySlotResponse)
def update_availability_slot(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    id: int,
    payload: BookingUpdateRequest,
):
    """Update an availability slot. for public route, only the user who created the slot can update it. Admins can update any slot."""

      # Ensure expired bookings are processed before any updates

    if not user.is_active:
        raise HTTPException(status_code=403, detail="Inactive user.")
    
    slot = db.scalar(select(BookingUpdateRequest).where(BookingUpdateRequest.id == id and BookingUpdateRequest.user_id == user.id))

    if not slot:
        raise HTTPException(status_code=404, detail="Slot not found.")
    

    if slot.user_id != user.id and not user.is_admin:
        raise HTTPException(status_code=403, detail="You do not have permission to update this slot.")

   
  
    if slot.status == "cancelled" and payload.status is not None and payload.status != "cancelled":
        raise HTTPException(status_code=400, detail="Cannot change status of a cancelled slot.")

    # Determine the final values that will exist after the patch
    new_start = payload.start_at if payload.start_at is not None else slot.start_at
    new_end = payload.end_at if payload.end_at is not None else slot.end_at

    # Bulletproof integrity check for start vs end time
    
    try:
        if payload.start_at is not None:
            slot.start_at = payload.start_at
        if payload.end_at is not None:
            slot.end_at = payload.end_at
        if payload.is_available is not None:
            slot.is_available = payload.is_available
            
        if payload.status is not None:
            if str(payload.status).lower() != "cancelled":
                # If the slot is being cancelled, we should also mark it as unavailable
                raise HTTPException(status_code=400, detail="Only 'cancelled' status is allowed for updates.")

            slot.status = payload.status  # Don't forget to update status if your payload allows it!

        db.commit()
        db.refresh(slot)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    
    return slot



# @public_route_viewer.get(
#     "booking/slots",
#     response_model=list[AvailabilitySlotResponse],












@public_route_viewer.get(
    "/slots",
    response_model=list[AvailabilitySlotResponse],
)
def get_Admin_availability_slots(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    month: str | None = Query(
        default=None,
        description="Month in YYYY-MM format. If omitted, returns future slots.",
    ),
) -> list[AvailabilitySlot]:
    """Return available future slots, optionally limited to a calendar month."""
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Inactive user.")

    statement = select(AvailabilitySlot).where(
        AvailabilitySlot.is_available.is_(True),
        AvailabilitySlot.end_at > datetime.now(timezone.utc),
    )

    if month is not None:
        if not re.fullmatch(r"\d{4}-\d{2}", month):
            raise HTTPException(
                status_code=422,
                detail="Month must use YYYY-MM format.",
            )

        try:
            year, month_number = map(int, month.split("-"))
            start = datetime(
                year,
                month_number,
                1,
                tzinfo=CALENDAR_TZ,
            )
            end = (
                datetime(year + 1, 1, 1, tzinfo=CALENDAR_TZ)
                if month_number == 12
                else datetime(
                    year,
                    month_number + 1,
                    1,
                    tzinfo=CALENDAR_TZ,
                )
            )
        except ValueError as error:
            raise HTTPException(
                status_code=422,
                detail="Invalid month.",
            ) from error

        statement = statement.where(
            AvailabilitySlot.start_at < end,
            AvailabilitySlot.end_at > start,
        )

    return list(
        db.scalars(
            statement.order_by(AvailabilitySlot.start_at)
        ).all()
    )



def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def booking_end(booking: Booking) -> datetime:
    return booking.requested_start_at + timedelta(
        minutes=booking.duration_minutes
    )


def acquire_booking_lock(db: Session) -> None:
    """
    Serialize booking writes across requests in PostgreSQL.
    All booking create/confirm/cancel operations must use this lock.
    """
    db.execute(
        text("SELECT pg_advisory_xact_lock(:lock_key)"),
        {"lock_key": 721904261},
    )


def expire_pending_holds(db: Session) -> None:
    """Mark expired pending requests so their holds are released."""
    now = utc_now()

    expired_bookings = db.scalars(
        select(Booking)
        .where(
            Booking.status == "pending",
            Booking.hold_expires_at.is_not(None),
            Booking.hold_expires_at <= now,
        )
        .with_for_update()
    ).all()

    for booking in expired_bookings:
        booking.status = "expired"
        booking.hold_expires_at = None

    if expired_bookings:
        db.flush()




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



def ensure_time_is_free(
    db: Session,
    start_at: datetime,
    end_at: datetime,
    exclude_booking_id: int | None = None,
) -> None:
    """Reject conflicts with busy periods and active bookings."""

    now = utc_now()

    # 1. Check admin-defined busy periods.
    busy_period = db.scalar(
        select(AvailabilitySlot.id)
        .where(
            AvailabilitySlot.is_available.is_(False),
            AvailabilitySlot.start_at < end_at,
            AvailabilitySlot.end_at > start_at,
        )
        .limit(1)
    )

    if busy_period is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You are busy during the requested time.",
        )

    # 2. Calculate existing booking end time inside PostgreSQL.
    existing_end = (
        Booking.requested_start_at
        + Booking.duration_minutes * text("INTERVAL '1 minute'")
    )

    active_booking_conditions = or_(
        Booking.status == "confirmed",
        and_(
            Booking.status == "pending",
            Booking.hold_expires_at.is_not(None),
            Booking.hold_expires_at > now,
        ),
    )

    statement = select(Booking.id).where(
        active_booking_conditions,
        Booking.requested_start_at < end_at,
        existing_end > start_at,
    )

    if exclude_booking_id is not None:
        statement = statement.where(
            Booking.id != exclude_booking_id
        )

    conflicting_booking = db.scalar(statement.limit(1))

    if conflicting_booking is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "This time overlaps an active pending hold "
                "or a confirmed booking."
            ),
        )



# ---------- Client endpoints ----------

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
        acquire_booking_lock(db)
        expire_pending_holds(db)

        start_at = payload.requested_start_at.astimezone(timezone.utc)

        if start_at <= utc_now():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="The requested time must be in the future.",
            )

        end_at = start_at + timedelta(
            minutes=payload.duration_minutes
        )

        ensure_time_is_free(db, start_at, end_at)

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
            hold_expires_at=utc_now()
            + timedelta(hours=HOLD_DURATION_HOURS),
        )

        db.add(booking)
        db.commit()
        db.refresh(booking)
        return booking

    except Exception:
        db.rollback()
        raise


@client_router.get(
    "/mine",
    response_model=list[BookingResponse],
)
def list_my_bookings(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],

):
    try:

        
        # acquire_booking_lock(db)
        # expire_pending_holds(db)

        bookings = db.scalars(
            select(Booking)
            .where(Booking.user_id == current_user.id)
            .order_by(Booking.created_at.desc())
        ).all()

        db.commit()
        return bookings

    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Database error: {str(e)}",
        )
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to retrieve bookings.",
        )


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
        expire_pending_holds(db)

        booking = db.get(Booking, booking_id)

        if booking is None or booking.user_id != current_user.id:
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



# @client_router.patch(
#     "/update/{slot_id}",
#     response_model=BookingResponse,
# )
# def Update_my_booking(
#     slot_id: int,
#     current_user: Annotated[User, Depends(get_current_user)],
#     db: Annotated[Session, Depends(get_db)],
#     payload: BookingUpdateRequest,
# ):
#     try:

            
#             try:
#                 slot  = db.scalar(select(Booking).where(Booking.id == slot_id and Booking.user_id == current_user.id)).first()
#             except Exception as e:
#                 print("this sis error")
#                 raise HTTPException(
#                     status_code=status.HTTP_401_UNAUTHORIZED,
#                     detail=f"Error fetching booking: {str(e)}",
#                 )

#             if not slot:
#                 raise HTTPException(
#                     status_code=status.HTTP_404_NOT_FOUND,
#                     detail="Booking not found.",
#                 )

#             if slot.status == "cancelled":
#                 raise HTTPException(
#                     status_code=status.HTTP_409_CONFLICT,
#                     detail="This booking is cancelled and cannot be updated.",
#                 )

            
#             # if slot.status == "cancelled":
#             #     raise HTTPException(
#             #         status_code=status.HTTP_409_CONFLICT,
#             #         detail="This booking is cancelled and cannot be updated.",
#             #     )


           
           
#             if payload.requested_start_at is not None:
#                 slot.requested_start_at = payload.requested_start_at
#             if payload.duration_minutes is not None:
#                 slot.duration_minutes = payload.duration_minutes
#             if payload.location is not None:
#                 slot.location = payload.location
#             if payload.message is not None and len(payload.message.strip()) > 5:
#                 slot.message = payload.message  

#             db.commit()
#             db.refresh(slot)
#             return slot
#     except Exception:
#         db.rollback()
#         raise HTTPException(
#             status_code=status.HTTP_400_BAD_REQUEST,
#             detail="Invalid update request.",
#         )   


#     except Exception:
#         db.rollback()
#         raise






@client_router.patch(
    "/update/{slot_id}",
    response_model=BookingResponse,
)
def Update_my_booking(
    slot_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    payload: BookingUpdateRequest,
):
    """Update an existing booking for the currently authenticated user."""

    try:
        # 1. Fetch the booking securely ensuring it belongs to the current user

        try:
            BookingUpdateRequest.model_validate(payload)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"invalid payload date can't be processed: {str(e)}",
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid update request: {str(e)}",
            )

        slot = db.scalar(
            select(Booking).where(
                Booking.id == slot_id, 
                Booking.user_id == current_user.id
            )
        )

        if not slot:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Booking not found.",
            )

        # 2. Check if the booking is already cancelled
        if slot.status == "cancelled":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This booking is cancelled and cannot be updated.",
            )

        # 3. Apply updates conditionally if fields are provided in the payload
        if payload.start_at is not None:
            slot.start_at = payload.start_at
            
        if payload.duration_minutes is not None:
            slot.duration_minutes = payload.duration_minutes
            
        if payload.location is not None:
            slot.location = payload.location
            
        if payload.message is not None:
            # Optional: check length only if a non-empty message is provided
            if len(payload.message.strip()) > 5:
                slot.message = payload.message  

        # 4. Commit changes to the database
        try:
            db.commit()
            db.refresh(slot)
        except Exception as e:
            db.rollback()
            # This will catch database integrity errors (like check constraints failing)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Database update failed: {str(e)}",
            )

        return slot
    except HTTPException as http_exc:
        # Preserve the intended status code and response while resetting the
        # session in case an update was staged before the exception occurred.
        db.rollback()
        raise HTTPException(
            status_code=http_exc.status_code,
            detail=f"Error processing update request: {http_exc.detail}",
        )

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid update request: {str(e)}",
        )






