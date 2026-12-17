
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints

MAX_MESSAGE_LENGTH = 2000

# Whitespace is stripped FIRST, then length is checked. So "   " becomes ""
# and fails min_length, and a 2000-char message with trailing spaces still passes.
MessageContent = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=MAX_MESSAGE_LENGTH,
    ),
]

class ConversationStatusUpdateRequest(BaseModel):
    status: Literal["open", "closed"]

class ConversationResponse(BaseModel):
    id: int
    user_id: int
    status: Literal["open", "closed"]
    last_message_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MessageCreateRequest(BaseModel):
    # Deliberately NO sender_id / sender_type / conversation_id:
    # the server derives them from the authenticated user and the URL.
    content: MessageContent


class MessageResponse(BaseModel):
    id: int
    conversation_id: int
    sender_id: int
    sender_type: Literal["user", "admin"]
    content: str
    read_at: datetime | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# History / catch-up responses (messages are oldest -> newest).
class MessageListResponse(BaseModel):
    messages: list[MessageResponse]
    has_more: bool


class MarkReadResponse(BaseModel):
    updated: int  # how many messages were newly marked as read


# Admin inbox schemas come later, when we build that endpoint.


class AdminConversationItem(BaseModel):
    conversation_id: int
    user_id: int
    user_name: str
    user_email: str
    status: Literal["open", "closed"]
    last_message: str | None
    last_message_id: int | None = None
    last_message_sender: Literal["user", "admin"] | None
    last_message_at: datetime | None
    unread_count: int


class AdminConversationListResponse(BaseModel):
    total: int
    skip: int
    limit: int
    conversations: list[AdminConversationItem]