
import logging
import time

from app.models.chat import Message
from app.schemas.Schema_chat import MessageResponse
from app.websocket.manager import manager

logger = logging.getLogger(__name__)


async def broadcast_message_created(
    message: Message,
    recipient_user_id: int | None = None,
) -> None:
    started_at = time.perf_counter()

    message_data = MessageResponse.model_validate(
        message
    ).model_dump(mode="json")

    serialization_ms = (
        time.perf_counter() - started_at
    ) * 1000

    event = {
        "event": "message:created",
        "data": message_data,
    }

    delivery_started_at = time.perf_counter()

    if message.sender_type == "user":
        await manager.send_admins(event)

    elif message.sender_type == "admin":
        if recipient_user_id is None:
            raise ValueError(
                "recipient_user_id is required for admin messages."
            )

        await manager.send_user(
            user_id=recipient_user_id,
            message=event,
        )

    delivery_ms = (
        time.perf_counter() - delivery_started_at
    ) * 1000

    total_ms = (
        time.perf_counter() - started_at
    ) * 1000

    logger.info(
        "Chat broadcast | message_id=%s | serialization=%.2fms | "
        "delivery=%.2fms | total=%.2fms",
        message.id,
        serialization_ms,
        delivery_ms,
        total_ms,
    )




async def broadcast_messages_read(
    conversation_id: int,
    recipient_user_id: int,
    reader_type: str,
) -> None:
    event = {
        "event": "message:read",
        "data": {
            "conversation_id": conversation_id,
            "reader_type": reader_type,
        },
    }

    if reader_type == "admin":
        # Admin read the user's messages.
        await manager.send_user(
            user_id=recipient_user_id,
            message=event,
        )

    elif reader_type == "user":
        # User read the admin's messages.
        await manager.send_admins(event)