from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base


class AvailabilitySlot(Base):
    __tablename__ = "availability_slots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    start_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    end_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    is_available: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default="true",
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    __table_args__ = (
        CheckConstraint(
            "end_at > start_at",
            name="ck_availability_slot_valid_time",
        ),
        UniqueConstraint(
            "start_at",
            "end_at",
            name="uq_availability_slot_time_range",
        ),
    )



class Booking(Base):
    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    # Null for custom-time requests.
    slot_id: Mapped[int | None] = mapped_column(
        ForeignKey("availability_slots.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )

    booking_type: Mapped[str] = mapped_column(
        String(20), nullable=False
    )
    request_type: Mapped[str] = mapped_column(
        String(10), nullable=False
    )

    # Store the requested time in an aware datetime.
    requested_start_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    duration_minutes: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    location: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    message: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    hold_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        server_default="pending",
        nullable=False,
        index=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    __table_args__ = (
        CheckConstraint(
            "booking_type IN ('coffee', 'walk', 'movie', 'chess', 'other')",
            name="ck_booking_type",
        ),
        CheckConstraint(
            "request_type IN ('slot', 'custom')",
            name="ck_booking_request_type",
        ),
       CheckConstraint(
            "status IN ('pending', 'confirmed', 'rejected', 'cancelled', 'expired','over','done')",
            name="ck_booking_status",
        ),

        # CheckConstraint(
        # """
        # status IN (
        #     'pending',
        #     'confirmed',
        #     'rejected',
        #     'cancelled',
        #     'expired',
        #     'over',
        #     'done'
        # )
        # """,
        # name="ck_booking_status",
        # ),
        CheckConstraint(
            "duration_minutes BETWEEN 15 AND 480",
            name="ck_booking_duration",
        ),
        CheckConstraint(
            "(request_type = 'slot' AND slot_id IS NOT NULL) OR "
            "(request_type = 'custom' AND slot_id IS NULL)",
            name="ck_booking_slot_consistency",
        ),
    )