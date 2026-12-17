from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    field_validator,
    model_validator,
)


class AvailabilitySlotCreate(BaseModel):
    start_at: datetime
    end_at: datetime

    @field_validator("start_at", "end_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Datetime must include a timezone offset.")
        return value

    @model_validator(mode="after")
    def validate_interval(self):
        if self.end_at <= self.start_at:
            raise ValueError("End time must be after start time.")
        return self


# class AvailabilitySlotUpdate(BaseModel):
#     start_at: datetime | None = None
#     end_at: datetime | None = None

#     @field_validator("start_at", "end_at")
#     @classmethod
#     def require_timezone(
#         cls, value: datetime | None
#     ) -> datetime | None:
#         if value is not None and (
#             value.tzinfo is None or value.utcoffset() is None
#         ):
#             raise ValueError("Datetime must include a timezone offset.")
#         return value



class AvailabilitySlotUpdate(BaseModel):
    start_at: datetime | None = None
    end_at: datetime | None = None

    @field_validator("start_at", "end_at")
    @classmethod
    def require_timezone(
        cls, value: datetime | None
    ) -> datetime | None:
        if value is not None and (
            value.tzinfo is None or value.utcoffset() is None
        ):
            raise ValueError("Datetime must include a timezone offset.")
        return value

    @model_validator(mode="after")
    def validate_interval(self):
        if (
            self.start_at is not None
            and self.end_at is not None
            and self.end_at <= self.start_at
        ):
            raise ValueError("End time must be after start time.")
        return self
    


class AvailabilitySlotResponse(BaseModel):
    id: int
    start_at: datetime
    end_at: datetime
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)




# class UserUpdateSlotRequest(BaseModel):
#     id: int
#     slot_id: int
#     status: str
#     start_at: datetime
#     end_at: datetime

#     created_at: datetime
#     updated_at: datetime

#     model_config = ConfigDict(from_attributes=True) 