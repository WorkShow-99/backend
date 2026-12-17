from datetime import datetime
from pydantic import BaseModel

class MessageReadStatus(BaseModel):
    id: int
    read_at: datetime | None


class MessageReadStatusResponse(BaseModel):
    messages: list[MessageReadStatus]


class MessageReadStatusRequest(BaseModel):
    message_ids: list[int]