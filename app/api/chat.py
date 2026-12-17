

import logging
import time


from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user,require_admin
from app.database.session import get_db
from app.models.user import User
from app.schemas.Schema_chat import ConversationResponse


from fastapi import APIRouter, Depends, HTTPException, Query, status


from app.schemas.chat import (
    MessageReadStatusRequest,
    MessageReadStatusResponse,
)

from app.services.chat_service import get_message_read_statuses 

from sqlalchemy import select

from typing import Literal
from app.models.chat import Conversation

from app.schemas.Schema_chat import MarkReadResponse

from app.services.chat_service import mark_messages_read
from app.services.chat_event_service import broadcast_message_created
from app.services.chat_event_service import (
    broadcast_message_created,
    broadcast_messages_read,
)
from app.schemas.Schema_chat import (
    ConversationStatusUpdateRequest,
    MessageCreateRequest,
    MessageListResponse,
    MessageResponse,
)


logger = logging.getLogger(__name__)


from app.schemas.Schema_chat import (
    AdminConversationListResponse,
    # Keep your existing schema imports.
)
from time import perf_counter

from app.services.chat_service import (
    list_admin_conversations,
    # Keep your existing service imports.
)

# from app.schemas.Schema_chat import (
#     MessageCreateRequest,
#     MessageListResponse,
#     MessageResponse,
# )
from app.services.chat_service import (
    create_message,
    get_messages,
    get_or_create_conversation,
)

client_router = APIRouter(
    prefix="/chat",
    tags=["Chat"],
)

admin_router = APIRouter(
    prefix="/admin/chat",
    tags=["Admin - Chat"],
    dependencies=[Depends(require_admin)],
)


@client_router.get(
    "/conversation",
    response_model=ConversationResponse,
)
def get_my_conversation(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_or_create_conversation(
        db=db,
        user_id=current_user.id,
    )




# @client_router.patch(
#     "/conversation/reopen",
#     response_model=ConversationResponse,
# )
# def reopen_my_conversation(
#     db: Session = Depends(get_db),
#     current_user: User = Depends(get_current_user),
# ):
#     conversation = db.scalar(
#         select(Conversation).where(
#             Conversation.user_id == current_user.id
#         )
#     )

#     if conversation is None:
#         raise HTTPException(
#             status_code=status.HTTP_404_NOT_FOUND,
#             detail="Conversation not found.",
#         )

#     if conversation.status == "open":
#         return conversation

#     conversation.status = "open"

#     db.commit()
#     db.refresh(conversation)

#     return conversation

@client_router.get(
    "/messages",
    response_model=MessageListResponse,
)

def read_messages(
    before_id: int | None = Query(default=None, ge=1),
    after_id: int | None = Query(default=None, ge=1),
    limit: int = Query(default=30, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if before_id is not None and after_id is not None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="before_id and after_id cannot be used together.",
        )

    conversation = get_or_create_conversation(
        db=db,
        user_id=current_user.id,
    )

    messages, has_more = get_messages(
        db=db,
        conversation_id=conversation.id,
        before_id=before_id,
        after_id=after_id,
        limit=limit,
    )

    return {
        "messages": messages,
        "has_more": has_more,
    }




@client_router.post(
    "/messages/read-status",
    response_model=MessageReadStatusResponse,
)
def read_message_statuses(
    payload: MessageReadStatusRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    conversation = get_or_create_conversation(
        db=db,
        user_id=current_user.id,
    )

    messages = get_message_read_statuses(
        db=db,
        conversation_id=conversation.id,
        message_ids=payload.message_ids,
    )

    return {"messages": messages}


# def read_messages(
#     before_id: int | None = Query(default=None, ge=1),
#     after_id: int | None = Query(default=None, ge=1),
#     limit: int = Query(default=30, ge=1, le=100),
#     db: Session = Depends(get_db),
#     current_user: User = Depends(get_current_user),
# ):
#     if before_id is not None and after_id is not None:
#         raise HTTPException(
#             status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
#             detail="before_id and after_id cannot be used together.",
#         )
#     if conversation.status == "closed":
#         raise HTTPException(
#             status_code=status.HTTP_409_CONFLICT,
#             detail="This conversation is closed. Start a new conversation to continue.",
#     )
#     conversation = get_or_create_conversation(
#         db=db,
#         user_id=current_user.id,
#     )
#     if conversation.status == "closed":
#         raise HTTPException(
#             status_code=status.HTTP_409_CONFLICT,
#             detail="This conversation is closed. Start a new conversation to continue.",
#     )

#     messages, has_more = get_messages(
#         db=db,
#         conversation_id=conversation.id,
#         before_id=before_id,
#         after_id=after_id,
#         limit=limit,
#     )

#     return {
#         "messages": messages,
#         "has_more": has_more,
#     }


# @client_router.post(
#     "/messages",
#     response_model=MessageResponse,
#     status_code=status.HTTP_201_CREATED,
# )
# def send_message(
#     payload: MessageCreateRequest,
#     db: Session = Depends(get_db),
#     current_user: User = Depends(get_current_user),
# ):
    
#     conversation = get_or_create_conversation(
#         db=db,
#         user_id=current_user.id,
#     )

#     message = create_message(
#         db=db,
#         conversation=conversation,
#         sender=current_user,
#         sender_type="user",
#         content=payload.content,
#     )

#     return message





# @client_router.post(
#     "/messages",
#     response_model=MessageResponse,
#     status_code=status.HTTP_201_CREATED,
# )
# def send_message(
#     payload: MessageCreateRequest,
#     db: Session = Depends(get_db),
#     current_user: User = Depends(get_current_user),
# ):
#     conversation = get_or_create_conversation(
#         db=db,
#         user_id=current_user.id,
#     )

#     # Reject messages when the conversation is closed.
#     if conversation.status == "closed":
#         raise HTTPException(
#             status_code=status.HTTP_409_CONFLICT,
#             detail="This conversation is closed. Start a new conversation to continue.",
#         )

#     message = create_message(
#         db=db,
#         conversation=conversation,
#         sender=current_user,
#         sender_type="user",
#         content=payload.content,
#     )

#     return message




@client_router.post(
    "/messages",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
)
async def send_message(
    payload: MessageCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    conversation = get_or_create_conversation(
        db=db,
        user_id=current_user.id,
    )

    if conversation.status == "closed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This conversation is closed. Start a new conversation to continue.",
        )

    # message = create_message(
    #     db=db,
    #     conversation=conversation,
    #     sender=current_user,
    #     sender_type="user",
    #     content=payload.content,
    # )

    # # The message has already been committed by create_message().
    # await broadcast_message_created(message)
    db_started_at = perf_counter()
    message = create_message(
        db=db,
        conversation=conversation,
        sender=current_user,
        sender_type="user",
        content=payload.content,
    )

    db_ms = (time.perf_counter() - db_started_at) * 1000

    logger.info(
        "Chat database operation | message_id=%s | duration=%.2fms",
        message.id,
        db_ms,
    )

    await broadcast_message_created(message)

    return message



@client_router.patch(
    "/messages/read",
    response_model=MarkReadResponse,
)
async def mark_my_messages_as_read(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    conversation = db.scalar(
        select(Conversation).where(
            Conversation.user_id == current_user.id
        )
    )

    # Reading must not create a conversation.
    if conversation is None:
        return {"updated": 0}

    updated = mark_messages_read(
        db=db,
        conversation_id=conversation.id,
        reader_type="user",
    )
    if updated > 0:
        await broadcast_messages_read(
            conversation_id=conversation.id,
            recipient_user_id=current_user.id,
            reader_type="user",
        )
    return {"updated": updated}






# @admin_router.patch(
#     "/conversations/{conversation_id}/messages/read",
#     response_model=MarkReadResponse,
# )
# def mark_admin_read_messages(
#     conversation_id: int,
#     db: Session = Depends(get_db),
# ):
#     conversation = db.scalar(
#         select(Conversation).where(
#             Conversation.id == conversation_id
#         )
#     )

#     # Do not create conversations when marking messages as read.
#     if conversation is None:
#         raise HTTPException(
#             status_code=status.HTTP_404_NOT_FOUND,
#             detail="Conversation not found.",
#         )

#     updated = mark_messages_read(
#         db=db,
#         conversation_id=conversation.id,
#         reader_type="admin",
#     )

#     return {"updated": updated}







@admin_router.patch(
    "/conversations/{conversation_id}/messages/read",
    response_model=MarkReadResponse,
)
async def mark_admin_read_messages(
    conversation_id: int,
    db: Session = Depends(get_db),
):
    conversation = db.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id
        )
    )

    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found.",
        )

    updated = mark_messages_read(
        db=db,
        conversation_id=conversation.id,
        reader_type="admin",
    )

    if updated > 0:
        await broadcast_messages_read(
            conversation_id=conversation.id,
            recipient_user_id=conversation.user_id,
            reader_type="admin",
        )

    return {"updated": updated}




# =======admin 


# @admin_router.get(
#     "/conversations",
#     response_model=AdminConversationListResponse,
# )
# def get_admin_conversations(
#     search: str | None = Query(default=None, max_length=100),
#     unread_only: bool = Query(default=False),
#     include_empty: bool = Query(default=False),
#     skip: int = Query(default=0, ge=0),
#     limit: int = Query(default=20, ge=1, le=100),
#     db: Session = Depends(get_db),
# ):
#     return list_admin_conversations(
#         db=db,
#         search=search,
#         unread_only=unread_only,
#         include_empty=include_empty,
#         skip=skip,
#         limit=limit,
#     )





@admin_router.get(
    "/conversations",
    response_model=AdminConversationListResponse,
)
def get_admin_conversations(
    search: str | None = Query(default=None, max_length=100),
    unread_only: bool = Query(default=False),
    include_empty: bool = Query(default=False),
    status: Literal["open", "closed"] | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return list_admin_conversations(
        db=db,
        search=search,
        unread_only=unread_only,
        include_empty=include_empty,
        status=status,
        skip=skip,
        limit=limit,
    )



@admin_router.get(
    "/conversations/{conversation_id}/messages",
    response_model=MessageListResponse,
)
def read_admin_conversation_messages(
    conversation_id: int,
    before_id: int | None = Query(default=None, ge=1),
    after_id: int | None = Query(default=None, ge=1),
    limit: int = Query(default=30, ge=1, le=100),
    db: Session = Depends(get_db),
):
    # A conversation must exist before its messages can be accessed.
    conversation = db.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id
        )
    )

    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found.",
        )

    # Only one cursor can be used at a time.
    if before_id is not None and after_id is not None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="before_id and after_id cannot be used together.",
        )

    messages, has_more = get_messages(
        db=db,
        conversation_id=conversation.id,
        before_id=before_id,
        after_id=after_id,
        limit=limit,
    )

    return {
        "messages": messages,
        "has_more": has_more,
    }







@admin_router.post(
    "/conversations/{conversation_id}/messages/read-status",
    response_model=MessageReadStatusResponse,
)
def read_admin_message_statuses(
    conversation_id: int,
    payload: MessageReadStatusRequest,
    db: Session = Depends(get_db),
):
    conversation = db.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id
        )
    )

    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found.",
        )

    messages = get_message_read_statuses(
        db=db,
        conversation_id=conversation.id,
        message_ids=payload.message_ids,
    )

    return {"messages": messages}
# @admin_router.post(
#     "/conversations/{conversation_id}/messages",
#     response_model=MessageResponse,
#     status_code=status.HTTP_201_CREATED,
# )
# def send_admin_message(
#     conversation_id: int,
#     payload: MessageCreateRequest,
#     db: Session = Depends(get_db),
#     current_admin: User = Depends(require_admin),
# ):
#     if conversation.status == "closed":
#         raise HTTPException(
#             status_code=status.HTTP_409_CONFLICT,
#             detail="This conversation is closed. Reopen it before sending a message.",
#     )
#     # Verify that the conversation exists.
#     conversation = db.scalar(
#         select(Conversation).where(
#             Conversation.id == conversation_id
#         )
#     )

#     if conversation is None:
#         raise HTTPException(
#             status_code=status.HTTP_404_NOT_FOUND,
#             detail="Conversation not found.",
#         )

#     # Create a message from the authenticated administrator.
#     message = create_message(
#         db=db,
#         conversation=conversation,
#         sender=current_admin,
#         sender_type="admin",
#         content=payload.content,
#     )

#     return message



# @admin_router.post(
#     "/conversations/{conversation_id}/messages",
#     response_model=MessageResponse,
#     status_code=status.HTTP_201_CREATED,
# )
# async def send_admin_message(
#     conversation_id: int,
#     payload: MessageCreateRequest,
#     db: Session = Depends(get_db),
#     current_admin: User = Depends(require_admin),
# ):
#     conversation = db.scalar(
#         select(Conversation).where(
#             Conversation.id == conversation_id
#         )
#     )

#     if conversation is None:
#         raise HTTPException(
#             status_code=status.HTTP_404_NOT_FOUND,
#             detail="Conversation not found.",
#         )

#     if conversation.status == "closed":
#         raise HTTPException(
#             status_code=status.HTTP_409_CONFLICT,
#             detail="This conversation is closed. Reopen it before sending a message.",
#         )

#     message = create_message(
#         db=db,
#         conversation=conversation,
#         sender=current_admin,
#         sender_type="admin",
#         content=payload.content,
#     )

#     return message




@admin_router.post(
    "/conversations/{conversation_id}/messages",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
)
async def send_admin_message(
    conversation_id: int,
    payload: MessageCreateRequest,
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    conversation = db.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id
        )
    )

    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found.",
        )

    if conversation.status == "closed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This conversation is closed. Reopen it before sending a message.",
        )

    message = create_message(
        db=db,
        conversation=conversation,
        sender=current_admin,
        sender_type="admin",
        content=payload.content,
    )

    # Notify every connected session belonging to this user.
    await broadcast_message_created(
        message=message,
        recipient_user_id=conversation.user_id,
    )

    return message



@admin_router.patch(
    "/conversations/{conversation_id}/status",
    response_model=ConversationResponse,
)
def update_conversation_status(
    conversation_id: int,
    payload: ConversationStatusUpdateRequest,
    db: Session = Depends(get_db),
):
    conversation = db.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id
        )
    )

    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found.",
        )

    conversation.status = payload.status

    db.commit()
    db.refresh(conversation)

    return conversation



