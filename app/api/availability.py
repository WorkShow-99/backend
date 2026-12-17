# from datetime import datetime, timezone
# import re

# from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
# from sqlalchemy import select
# from sqlalchemy.orm import Session

# from app.database.session import get_db
# from app.core.dependencies import require_admin
# from app.models.booking import AvailabilitySlot
# from app.schemas.availability import (
#     AvailabilitySlotCreate,
#     AvailabilitySlotResponse,
#     AvailabilitySlotUpdate,
# )


# from zoneinfo import ZoneInfo

# CALENDAR_TZ = ZoneInfo("Asia/Kolkata")

# public_router = APIRouter(
#     prefix="/availability",
#     tags=["Availability"],
# )

# admin_availability_router = APIRouter(
#     prefix="/availability",
#     tags=["Admin - Availability"],
# )

# # def month_bounds(month: str) -> tuple[datetime, datetime]:
# #     """Return the UTC interval covering a YYYY-MM month."""
# #     if not re.fullmatch(r"\d{4}-\d{2}", month):
# #         raise HTTPException(
# #             status_code=422,
# #             detail="Month must use YYYY-MM format.",
# #         )

# #     try:
# #         year, month_number = map(int, month.split("-"))
# #         start = datetime(year, month_number, 1, tzinfo=timezone.utc)
# #     except ValueError:
# #         raise HTTPException(
# #             status_code=422,
# #             detail="Invalid month.",
# #         )

# #     if month_number == 12:
# #         end = datetime(year + 1, 1, 1, tzinfo=timezone.utc)
# #     else:
# #         end = datetime(year, month_number + 1, 1, tzinfo=timezone.utc)

# #     return start, end


# def month_bounds(month: str) -> tuple[datetime, datetime]:
#     if not re.fullmatch(r"\d{4}-\d{2}", month):
#         raise HTTPException(
#             status_code=422,
#             detail="Month must use YYYY-MM format.",
#         )

#     try:
#         year, month_number = map(int, month.split("-"))
#         start = datetime(year, month_number, 1, tzinfo=CALENDAR_TZ)
#     except ValueError:
#         raise HTTPException(status_code=422, detail="Invalid month.")

#     if month_number == 12:
#         end = datetime(year + 1, 1, 1, tzinfo=CALENDAR_TZ)
#     else:
#         end = datetime(year, month_number + 1, 1, tzinfo=CALENDAR_TZ)

#     return start, end


# def ensure_no_overlap(
#     db: Session,
#     start_at: datetime,
#     end_at: datetime,
#     exclude_id: int | None = None,
# ) -> None:
#     statement = select(AvailabilitySlot).where(
#         AvailabilitySlot.start_at < end_at,
#         AvailabilitySlot.end_at > start_at,
#     )

#     if exclude_id is not None:
#         statement = statement.where(AvailabilitySlot.id != exclude_id)

#     if db.scalar(statement):
#         raise HTTPException(
#             status_code=409,
#             detail="This time overlaps an existing availability slot.",
#         )


# # @public_router.get(
# #     "",
# #     response_model=list[AvailabilitySlotResponse],
# # )
# # def list_public_availability(
# #     month: str = Query(..., description="Month in YYYY-MM format"),
# #     db: Session = Depends(get_db),
# # ):
# #     start, end = month_bounds(month)
# #     now = datetime.now(timezone.utc)

# #     statement = (
# #         select(AvailabilitySlot)
# #         .where(
# #             AvailabilitySlot.is_available.is_(True),
# #             AvailabilitySlot.start_at >= max(start, now),
# #             AvailabilitySlot.start_at < end,
# #         )
# #         .order_by(AvailabilitySlot.start_at)
# #     )
# #     return db.scalars(statement).all()


# @public_router.get(
#     "",
#     response_model=list[AvailabilitySlotResponse],
# )
# def list_public_availability(
#     month: str = Query(..., description="Month in YYYY-MM format"),
#     db: Session = Depends(get_db),
# ):
#     start, end = month_bounds(month)

#     statement = (
#         select(AvailabilitySlot)
#         .where(
#             AvailabilitySlot.is_available.is_(False),
#             AvailabilitySlot.start_at < end,
#             AvailabilitySlot.end_at > start,
#         )
#         .order_by(AvailabilitySlot.start_at)
#     )

#     return db.scalars(statement).all()

# @admin_availability_router.get(
#     "/slots",
#     response_model=list[AvailabilitySlotResponse],
# )
# def list_admin_availability(
#     month: str = Query(..., description="Month in YYYY-MM format"),
#     db: Session = Depends(get_db),
# ):
#     start, end = month_bounds(month)

#     statement = (
#         select(AvailabilitySlot)
#         .where(
#             AvailabilitySlot.start_at < end,
#             AvailabilitySlot.end_at > start,
#         )
#         .order_by(AvailabilitySlot.start_at)
#     )
#     return db.scalars(statement).all()


# @admin_availability_router.post(
#     "/slots",
#     response_model=AvailabilitySlotResponse,
#     status_code=status.HTTP_201_CREATED,
# )
# def create_availability_slot(
#     payload: AvailabilitySlotCreate,
#     db: Session = Depends(get_db),
# ):
#     ensure_no_overlap(db, payload.start_at, payload.end_at)

#     slot = AvailabilitySlot(
#         start_at=payload.start_at,
#         end_at=payload.end_at,
#         is_available=False,
#     )
#     db.add(slot)

#     try:
#         db.commit()
#         db.refresh(slot)
#     except Exception:
#         db.rollback()
#         raise

#     return slot



# @admin_availability_router.patch(
#     "/slots/{slot_id}",
#     response_model=AvailabilitySlotResponse,
# )
# def update_availability_slot(
#     slot_id: int,
#     payload: AvailabilitySlotUpdate,
#     db: Session = Depends(get_db),
# ):
#     slot = db.get(AvailabilitySlot, slot_id)
#     if slot is None:
#         raise HTTPException(status_code=404, detail="Slot not found.")

#     changes = payload.model_dump(exclude_unset=True)
#     new_start = changes.get("start_at", slot.start_at)
#     new_end = changes.get("end_at", slot.end_at)

#     if new_start is None or new_end is None or new_end <= new_start:
#         raise HTTPException(
#             status_code=422,
#             detail="End time must be after start time.",
#         )

#     if "start_at" in changes or "end_at" in changes:
#         ensure_no_overlap(db, new_start, new_end, exclude_id=slot.id)

#     for field, value in changes.items():
#         setattr(slot, field, value)

#     try:
#         db.commit()
#         db.refresh(slot)
#     except Exception:
#         db.rollback()
#         raise

#     return slot



# @admin_availability_router.delete(
#     "/slots/{slot_id}",
#     status_code=status.HTTP_204_NO_CONTENT,
# )
# def delete_availability_slot(
#     slot_id: int,
#     db: Session = Depends(get_db),
# ):
#     slot = db.get(AvailabilitySlot, slot_id)
#     if slot is None:
#         raise HTTPException(status_code=404, detail="Slot not found.")

#     db.delete(slot)
#     db.commit()
#     return Response(status_code=status.HTTP_204_NO_CONTENT)




from datetime import datetime, timezone
import re
from zoneinfo import ZoneInfo

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Response,
    status,
)
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.dependencies import require_admin
from app.database.session import get_db
from app.models.booking import AvailabilitySlot, Booking
from app.schemas.availability import (
    AvailabilitySlotCreate,
    AvailabilitySlotResponse,
    AvailabilitySlotUpdate,
)


CALENDAR_TZ = ZoneInfo("Asia/Kolkata")


# Public calendar: visitors can only see unavailable blocks.
public_router = APIRouter(
    prefix="/availability",
    tags=["Availability"],
)


# Every route in this router requires admin authentication.
admin_availability_router = APIRouter(
    prefix="/availability",
    tags=["Admin - Availability"],
    dependencies=[Depends(require_admin)],
)


def month_bounds(month: str) -> tuple[datetime, datetime]:
    """Return the start and end of a calendar month in IST."""

    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month):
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

        if month_number == 12:
            end = datetime(
                year + 1,
                1,
                1,
                tzinfo=CALENDAR_TZ,
            )
        else:
            end = datetime(
                year,
                month_number + 1,
                1,
                tzinfo=CALENDAR_TZ,
            )

    except ValueError:
        raise HTTPException(
            status_code=422,
            detail="Invalid month.",
        )

    return start, end


def ensure_no_overlap(
    db: Session,
    start_at: datetime,
    end_at: datetime,
    exclude_id: int | None = None,
) -> None:
    """Prevent overlapping availability blocks."""

    statement = select(AvailabilitySlot.id).where(
        AvailabilitySlot.start_at < end_at,
        AvailabilitySlot.end_at > start_at,
    )

    if exclude_id is not None:
        statement = statement.where(
            AvailabilitySlot.id != exclude_id
        )

    existing_slot_id = db.scalar(statement)

    if existing_slot_id is not None:
        raise HTTPException(
            status_code=409,
            detail="This time overlaps an existing availability slot.",
        )


# --------------------------------------------------
# PUBLIC AVAILABILITY
# --------------------------------------------------

@public_router.get(
    "",
    response_model=list[AvailabilitySlotResponse],
)
def list_public_availability(
    month: str = Query(
        ...,
        description="Month in YYYY-MM format, e.g. 2026-12",
    ),
    db: Session = Depends(get_db),
):
    start, end = month_bounds(month)
    now = datetime.now(timezone.utc)

    statement = (
        select(AvailabilitySlot)
        .where(
            AvailabilitySlot.is_available.is_(False),
            AvailabilitySlot.start_at < end,
            AvailabilitySlot.end_at > start,
            AvailabilitySlot.end_at > now,
        )
        .order_by(AvailabilitySlot.start_at.asc())
    )

    return db.scalars(statement).all()


# --------------------------------------------------
# ADMIN AVAILABILITY
# --------------------------------------------------

@admin_availability_router.get(
    "/slots",
    response_model=list[AvailabilitySlotResponse],
)
def list_admin_availability(
    month: str = Query(
        ...,
        description="Month in YYYY-MM format, e.g. 2026-12",
    ),
    db: Session = Depends(get_db),
):
    start, end = month_bounds(month)

    statement = (
        select(AvailabilitySlot)
        .where(
            AvailabilitySlot.start_at < end,
            AvailabilitySlot.end_at > start,
        )
        .order_by(AvailabilitySlot.start_at.asc())
    )

    return db.scalars(statement).all()


@admin_availability_router.post(
    "/slots",
    response_model=AvailabilitySlotResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_availability_slot(
    payload: AvailabilitySlotCreate,
    db: Session = Depends(get_db),
):
    ensure_no_overlap(
        db,
        payload.start_at,
        payload.end_at,
    )

    slot = AvailabilitySlot(
        start_at=payload.start_at,
        end_at=payload.end_at,
        is_available=False,
    )

    db.add(slot)

    try:
        db.commit()
        db.refresh(slot)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="A conflicting availability block already exists.",
        )

    except Exception:
        db.rollback()
        raise

    return slot


@admin_availability_router.patch(
    "/slots/{slot_id}",
    response_model=AvailabilitySlotResponse,
)
def update_availability_slot(
    slot_id: int,
    payload: AvailabilitySlotUpdate,
    db: Session = Depends(get_db),
):
    slot = db.get(AvailabilitySlot, slot_id)

    if slot is None:
        raise HTTPException(
            status_code=404,
            detail="Availability slot not found.",
        )

    changes = payload.model_dump(exclude_unset=True)

    if not changes:
        raise HTTPException(
            status_code=400,
            detail="No changes provided.",
        )

    new_start = changes.get("start_at", slot.start_at)
    new_end = changes.get("end_at", slot.end_at)

    if new_end <= new_start:
        raise HTTPException(
            status_code=422,
            detail="End time must be after start time.",
        )

    if "start_at" in changes or "end_at" in changes:
        ensure_no_overlap(
            db,
            new_start,
            new_end,
            exclude_id=slot.id,
        )

    for field, value in changes.items():
        setattr(slot, field, value)

    try:
        db.commit()
        db.refresh(slot)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="A conflicting availability block already exists.",
        )

    except Exception:
        db.rollback()
        raise

    return slot


@admin_availability_router.delete(
    "/slots/{slot_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_availability_slot(
    slot_id: int,
    db: Session = Depends(get_db),
):
    slot = db.get(AvailabilitySlot, slot_id)

    if slot is None:
        raise HTTPException(
            status_code=404,
            detail="Availability slot not found.",
        )

    # Do not delete a slot referenced by a booking.
    existing_booking = db.scalar(
        select(Booking.id)
        .where(Booking.slot_id == slot_id)
        .limit(1)
    )

    if existing_booking is not None:
        raise HTTPException(
            status_code=409,
            detail="This slot is referenced by a booking and cannot be deleted.",
        )

    db.delete(slot)

    try:
        db.commit()

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="This slot cannot be deleted because it is referenced by another record.",
        )

    except Exception:
        db.rollback()
        raise

    return Response(status_code=status.HTTP_204_NO_CONTENT)
