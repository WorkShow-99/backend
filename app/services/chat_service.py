
# from sqlalchemy import select
# from sqlalchemy.dialects.postgresql import insert
# from sqlalchemy.orm import Session

# from app.models.chat import Conversation


# def get_or_create_conversation(db: Session, user_id: int) -> Conversation:
#     statement = (
#         insert(Conversation)
#         .values(user_id=user_id)
#         .on_conflict_do_nothing(
#             index_elements=[Conversation.user_id]
#         )
#     )

#     try:
#         db.execute(statement)
#         db.commit()

#     except Exception:
#         db.rollback()
#         raise

#     conversation = db.scalar(
#         select(Conversation).where(
#             Conversation.user_id == user_id
#         )
#     )

#     if conversation is None:
#         raise RuntimeError("Failed to retrieve or create conversation.")

#     return conversation







# app/services/chat_service.py
# from sqlalchemy import select, update, func
from sqlalchemy.dialects.postgresql import insert

from sqlalchemy import (
    func,
    select,
    update,
    literal,
)






from sqlalchemy.orm import Session

from app.models.chat import Conversation, Message
from app.models.user import User
from fastapi import HTTPException, status
def get_or_create_conversation(db: Session, user_id: int) -> Conversation:
    
    statement = select(Conversation).where(Conversation.user_id == user_id)

    # Common path: the conversation already exists. One read, no write, no commit.
    conversation = db.scalar(statement)
    if conversation is not None:
        return conversation

    # First visit: insert. ON CONFLICT DO NOTHING makes simultaneous first
    # requests safe: the loser of the race inserts nothing instead of failing.
    try:
        db.execute(
            insert(Conversation)
            .values(user_id=user_id)
            .on_conflict_do_nothing(index_elements=[Conversation.user_id])
        )
        db.commit()
    except Exception:
        db.rollback()
        raise

    # Re-select: it's either our row or the one the other request created.
    conversation = db.scalar(statement)
    if conversation is None:
        raise RuntimeError("Failed to retrieve or create conversation.")

    return conversation







def create_message(
    db: Session,
    conversation: Conversation,
    sender: User,
    sender_type: str,
    content: str,
) -> Message:
    try:
        message = Message(
            conversation_id=conversation.id,
            sender_id=sender.id,
            sender_type=sender_type,
            content=content,
        )

        db.add(message)

        # Execute INSERT without committing.
        # This also retrieves database-generated values such as created_at.
        db.flush()

        # Update the conversation's latest message timestamp.
        conversation.last_message_at = message.created_at

        # # A new user message reopens a closed conversation.
        # if sender_type == "user" and conversation.status == "closed":
        #     conversation.status = "open"

        # One transaction commit for both the message and conversation update.
        db.commit()

        # Retrieve the committed database state.
        db.refresh(message)

        return message

    except Exception:
        db.rollback()
        raise



def get_messages(
    db: Session,
    conversation_id: int,
    before_id: int | None = None,
    after_id: int | None = None,
    limit: int = 30,
) -> tuple[list[Message], bool]:

    statement = select(Message).where(
        Message.conversation_id == conversation_id
    )

    if before_id is not None:
        statement = (
            statement
            .where(Message.id < before_id)
            .order_by(Message.id.desc())
        )

    elif after_id is not None:
        statement = (
            statement
            .where(Message.id > after_id)
            .order_by(Message.id.asc())
        )

    else:
        # No cursor: retrieve the latest messages.
        statement = statement.order_by(Message.id.desc())

    rows = list(
        db.scalars(statement.limit(limit + 1)).all()
    )

    has_more = len(rows) > limit

    # Remove the extra row used to detect more results.
    rows = rows[:limit]

    # Older-history and initial-history queries run newest-first.
    # Return them oldest-first to the client.
    if before_id is not None or (
        before_id is None and after_id is None
    ):
        rows.reverse()

    return rows, has_more



def get_message_read_statuses(
    db: Session,
    conversation_id: int,
    message_ids: list[int],
) -> list[Message]:
    if not message_ids:
        return []

    statement = (
        select(Message)
        .where(
            Message.conversation_id == conversation_id,
            Message.id.in_(message_ids),
        )
        .order_by(Message.id.asc())
    )

    return list(db.scalars(statement).all())

def mark_messages_read(
    db: Session,
    conversation_id: int,
    reader_type: str,
) -> int:
    if reader_type == "user":
        other_sender_type = "admin"
    elif reader_type == "admin":
        other_sender_type = "user"
    else:
        raise ValueError("reader_type must be 'user' or 'admin'.")

    try:
        statement = (
            update(Message)
            .where(
                Message.conversation_id == conversation_id,
                Message.sender_type == other_sender_type,
                Message.read_at.is_(None),
            )
            .values(read_at=func.now())
            .execution_options(synchronize_session=False)
        )

        result = db.execute(statement)

        db.commit()

        return result.rowcount or 0

    except Exception:
        db.rollback()
        raise



def list_admin_conversations(
    db: Session,
    search: str | None = None,
    unread_only: bool = False,
    include_empty: bool = False,
    status: str | None = None,
    skip: int = 0,
    limit: int = 20,
) -> dict:
    # Escape SQL LIKE wildcard characters so user input is literal.
    search_pattern = None

    if search:
        escaped_search = (
            search
            .replace("!", "!!")
            .replace("%", "!%")
            .replace("_", "!_")
        )
        search_pattern = f"%{escaped_search}%"

    # One row per conversation with unread user-message count.
    unread_counts = (
        select(
            Message.conversation_id.label("conversation_id"),
            func.count(Message.id).label("unread_count"),
        )
        .where(
            Message.sender_type == "user",
            Message.read_at.is_(None),
        )
        .group_by(Message.conversation_id)
        .subquery("unread_counts")
    )

    unread_count = func.coalesce(
        unread_counts.c.unread_count,
        0,
    )

    filters = []

    if not include_empty:
        filters.append(Conversation.last_message_at.is_not(None))



    if unread_only:
        filters.append(unread_count > 0)
        
    if status is not None:
        filters.append(Conversation.status == status)
    if search_pattern is not None:
        filters.append(
            User.name.ilike(search_pattern, escape="!")
            | User.email.ilike(search_pattern, escape="!")
        )

    # Count after filters, before pagination.
    count_statement = (
        select(func.count(Conversation.id))
        .select_from(Conversation)
        .join(User, User.id == Conversation.user_id)
        .outerjoin(
            unread_counts,
            unread_counts.c.conversation_id == Conversation.id,
        )
        .where(*filters)
    )

    total = db.scalar(count_statement) or 0

    # Find the latest message for each conversation.
    # LATERAL allows an indexed lookup for each conversation.
    # latest_message = (
    #     select(
    #         Message.content.label("content"),
    #         Message.sender_type.label("sender_type"),
    #     )
    #     .where(Message.conversation_id == Conversation.id)
    #     .order_by(Message.id.desc())
    #     .limit(1)
    #     .lateral("latest_message")
    # )


    latest_message = (
        select(
            Message.id.label("message_id"),
            Message.content.label("content"),
            Message.sender_type.label("sender_type"),
        )
        .where(Message.conversation_id == Conversation.id)
        .order_by(Message.id.desc())
        .limit(1)
        .lateral("latest_message")
    )
    # Keep the preview at a maximum of 100 characters in SQL.
    preview = func.left(latest_message.c.content, 100)

    list_statement = (
        select(
            Conversation.id.label("conversation_id"),
            User.id.label("user_id"),
            User.name.label("user_name"),
            User.email.label("user_email"),
            Conversation.status.label("status"),
            preview.label("last_message"),
            latest_message.c.sender_type.label(
                "last_message_sender"
            ),

            latest_message.c.message_id.label("last_message_id"),
            preview.label("last_message"),
            latest_message.c.sender_type.label(
                "last_message_sender"
            ),
            Conversation.last_message_at.label("last_message_at"),
            unread_count.label("unread_count"),
        )
        .select_from(Conversation)
        .join(User, User.id == Conversation.user_id)
        .outerjoin(
            unread_counts,
            unread_counts.c.conversation_id == Conversation.id,
        )
        .outerjoin(latest_message, literal(True))
        .where(*filters)
        .order_by(
            Conversation.last_message_at.desc().nulls_last(),
            Conversation.id.desc(),
        )
        .offset(skip)
        .limit(limit)
    )

    rows = db.execute(list_statement).mappings().all()

    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "conversations": [dict(row) for row in rows],
    }
