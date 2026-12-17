from pydantic import BaseModel, ConfigDict, EmailStr, Field, computed_field
from datetime import datetime

from app.core.booking_rules import allowed_transitions_for, edit_lock_reason as _edit_lock_reason,can_edit_details as _can_edit_details

class AdminUserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    is_active: bool
    is_admin: bool

    model_config = ConfigDict(from_attributes=True)

class AdminBookingResponse(BaseModel):
    id: int
    user_id: int
    slot_id: int | None
    booking_type: str
    request_type: str
    requested_start_at: datetime
    duration_minutes: int
    location: str | None
    message: str | None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
    @computed_field  # type: ignore[prop-decorator]
    @property
    def allowed_transitions(self) -> list[str]:
        return allowed_transitions_for(self.status, self.requested_start_at)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def edit_lock_reason(self) -> str | None:
        return _edit_lock_reason(self.status, self.requested_start_at)


    @computed_field  # type: ignore[prop-decorator]
    @property
    def can_edit_details(self) -> bool:
        return _can_edit_details(self.status, self.requested_start_at)





class AdminUserStatusUpdate(BaseModel):
    is_active: bool

    
class AdminUserBookingsResponse(BaseModel):
    total: int
    skip: int
    limit: int
    bookings: list[AdminBookingResponse]
# class AdminOverviewResponse(BaseModel):
#     total_users: int
#     active_users: int
#     admin_users: int


class AdminUserListResponse(BaseModel):
    total: int
    skip: int
    limit: int
    users: list[AdminUserResponse]

class AdminOverviewResponse(BaseModel):
    # User statistics
    total_users: int
    active_users: int
    admin_users: int

    # Booking statistics
    total_bookings: int
    pending_bookings: int
    confirmed_bookings: int
    rejected_bookings: int
    cancelled_bookings: int
    expired_bookings: int
    over_bookings: int
    done_bookings: int

class AdminLoginRequest(BaseModel):
    email: EmailStr
    password: str

class AdminLoginResponse(BaseModel):
    admin_access_token: str
    token_type: str = "bearer"