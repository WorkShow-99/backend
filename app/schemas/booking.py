
from datetime import datetime
from typing import Literal





from app.core.booking_rules import (
    allowed_transitions_for,
    can_edit_details as _can_edit_details,
    edit_lock_reason as _edit_lock_reason,
)




from pydantic import (
    BaseModel,
    ConfigDict,
    computed_field,
    Field,
    field_validator,
    model_validator,
)


BookingType = Literal["coffee", "walk", "movie", "chess", "other"]
BookingStatus = Literal[
    "pending",
    "confirmed",
    "rejected",
    "cancelled",
    "expired",
    "over",
    "done",
]



class AdminBookingListResponse(BaseModel):
    total: int
    skip: int
    limit: int
    bookings: list[BookingResponse]



class BookingCreateRequest(BaseModel):
    booking_type: BookingType
    requested_start_at: datetime
    duration_minutes: int = Field(ge=15, le=480)
    location: str | None = Field(default=None, max_length=255)
    message: str | None = Field(default=None, max_length=2000)

    @field_validator("requested_start_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError(
                "requested_start_at must include a timezone offset."
            )
        return value

    @field_validator("message")
    @classmethod
    def validate_message_length(cls, value: str | None) -> str | None:
        return value


class BookingUpdateRequest(BaseModel):
    booking_type: BookingType
    start_at: datetime
    end_at: datetime
    location: str | None = Field(default=None, max_length=255)
    message: str | None = Field(default=None, max_length=2000)
    duration_minutes: int = Field(ge=15, le=480)

    @field_validator("start_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError(
                "start_at must include a timezone offset."
            )
        return value

    @field_validator("end_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError(
                "end_at must include a timezone offset."
            )
        return value


    @model_validator(mode="after")
    def validate_duration_matches_interval(self):
        actual_seconds = (
            self.end_at - self.start_at
        ).total_seconds()

        expected_seconds = self.duration_minutes * 60

        if actual_seconds != expected_seconds:
            raise ValueError(
                "Duration must match the difference between start_at and end_at."
            )

        return self


    @model_validator(mode="after")
    def validate_end_after_start(self):
        if self.end_at <= self.start_at:
            raise ValueError("end_at must be strictly after start_at.")
        # if self.duration_minutes != int(
        #     (self.end_at - self.start_at).total_seconds() // 60
        # ):
        #     raise ValueError(
        #         "duration_minutes must match the start_at and end_at interval."
        #     )
        return self




# class BookingDecisionRequest(BaseModel):
#     status: Literal["confirmed", "rejected", "cancelled"]


class BookingDecisionRequest(BaseModel):
      status: Literal["pending", "confirmed", "rejected", "cancelled", "done"]

class BookingResponse(BaseModel):
    id: int
    user_id: int
    slot_id: int | None
    booking_type: BookingType | str
    request_type: Literal["slot", "custom"]
    requested_start_at: datetime
    duration_minutes: int
    location: str | None
    message: str | None
    hold_expires_at: datetime | None
    status: BookingStatus
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)




class AdminBookingUserResponse(BaseModel):
    id: int
    name: str
    email: str

    model_config = ConfigDict(from_attributes=True)


class AdminBookingResponse(BookingResponse):
    user: AdminBookingUserResponse


class AdminBookingListResponse(BaseModel):
    total: int
    skip: int
    limit: int
    bookings: list[AdminBookingResponse]


class AdminBookingUpdateRequest(BaseModel):
    """Every field optional: send only what changed."""

    status: Literal["pending", "confirmed", "rejected", "cancelled", "done"] | None = None
    booking_type: Literal["coffee", "walk", "movie", "chess", "other"] | None = None
    requested_start_at: datetime | None = None
    # ADAPT the limits to match your BookingCreateRequest.
    duration_minutes: int | None = Field(default=None, ge=15, le=480)
    location: str | None = Field(default=None, max_length=255)
    message: str | None = Field(default=None, max_length=1000)
