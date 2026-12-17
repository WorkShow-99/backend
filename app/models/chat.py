
# from datetime import datetime
# from sqlalchemy import Index, text
# from sqlalchemy import (
#     CheckConstraint,
#     DateTime,
#     ForeignKey,
#     Index,
#     Integer,
#     String,
#     Text,
#     UniqueConstraint,
#     func,
# )
# from sqlalchemy.orm import Mapped, mapped_column, relationship

# from app.database.session import Base


# class Conversation(Base):
#     __tablename__ = "conversations"

#     __table_args__ = (
#         UniqueConstraint(
#             "user_id",
#             name="uq_conversations_user_id",
#         ),
#         CheckConstraint(
#             "status IN ('open', 'closed')",
#             name="ck_conversations_status",
#         ),
#         Index("ix_conversations_last_message_at", "last_message_at"),
#     )

#     id: Mapped[int] = mapped_column(
#         Integer,
#         primary_key=True,
#         index=True,
#     )

#     user_id: Mapped[int] = mapped_column(
#         ForeignKey("users.id", ondelete="CASCADE"),
#         nullable=False,
#     )

#     status: Mapped[str] = mapped_column(
#         String(20),
#         default="open",
#         server_default="open",
#         nullable=False,
#     )

#     last_message_at: Mapped[datetime | None] = mapped_column(
#         DateTime(timezone=True),
#         nullable=True,
#     )

#     created_at: Mapped[datetime] = mapped_column(
#         DateTime(timezone=True),
#         server_default=func.now(),
#         nullable=False,
#     )

#     updated_at: Mapped[datetime] = mapped_column(
#         DateTime(timezone=True),
#         server_default=func.now(),
#         onupdate=func.now(),
#         nullable=False,
#     )

#     user = relationship(
#         "User",
#         back_populates="conversation",
#     )

#     messages = relationship(
#         "Message",
#         back_populates="conversation",
#         cascade="all, delete-orphan",
#         order_by="Message.created_at",
#     )


# class Message(Base):
#     __tablename__ = "messages"

#     __table_args__ = (
#         CheckConstraint(
#             "sender_type IN ('user', 'admin')",
#             name="ck_messages_sender_type",
#         ),
#         # Index(
#         #     "ix_messages_conversation_created",
#         #     "conversation_id",
#         #     "created_at",
#         # ),

#         Index("ix_messages_conversation_id_id", "conversation_id", "id"),
#         Index(
#             "ix_messages_unread",
#             "conversation_id",
#             postgresql_where=text("read_at IS NULL"),
#         ),
#     )

#     id: Mapped[int] = mapped_column(
#         Integer,
#         primary_key=True,
#         index=True,
#     )

#     conversation_id: Mapped[int] = mapped_column(
#         ForeignKey("conversations.id", ondelete="CASCADE"),
#         nullable=False,
#     )

#     sender_id: Mapped[int] = mapped_column(
#         ForeignKey("users.id", ondelete="RESTRICT"),
#         nullable=False,
#     )

#     sender_type: Mapped[str] = mapped_column(
#         String(20),
#         nullable=False,
#     )

#     content: Mapped[str] = mapped_column(
#         Text,
#         nullable=False,
#     )

#     read_at: Mapped[datetime | None] = mapped_column(
#         DateTime(timezone=True),
#         nullable=True,
#     )

#     created_at: Mapped[datetime] = mapped_column(
#         DateTime(timezone=True),
#         server_default=func.now(),
#         nullable=False,
#     )

#     conversation = relationship(
#         "Conversation",
#         back_populates="messages",
#     )

#     sender = relationship(
#         "User",
#         foreign_keys=[sender_id],
#     )










# app/models/chat.py
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


class Conversation(Base):
    __tablename__ = "conversations"

    __table_args__ = (
        UniqueConstraint("user_id", name="uq_conversations_user_id"),
        CheckConstraint(
            "status IN ('open', 'closed')",
            name="ck_conversations_status",
        ),
        # Admin inbox ordering.
        Index("ix_conversations_last_message_at", "last_message_at"),
    )

    # No index=True: the primary key already has its own index.
    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="open",
        server_default="open",
        nullable=False,
    )

    last_message_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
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

    user = relationship("User", back_populates="conversation")

    messages = relationship(
        "Message",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.id",  # id order == send order, and matches cursor pagination
    )


class Message(Base):
    __tablename__ = "messages"

    __table_args__ = (
        CheckConstraint(
            "sender_type IN ('user', 'admin')",
            name="ck_messages_sender_type",
        ),
        CheckConstraint(
            "length(btrim(content)) > 0",
            name="ck_messages_content_not_empty",
        ),
        # History + cursor pagination: WHERE conversation_id = ? AND id < ? ORDER BY id DESC
        Index("ix_messages_conversation_id_id", "conversation_id", "id"),
        # Fast unread counts: only rows that are still unread are indexed.
        Index(
            "ix_messages_unread",
            "conversation_id",
            postgresql_where=text("read_at IS NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    conversation_id: Mapped[int] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Default ON DELETE (NO ACTION): a user who still has sent messages can't be
    # hard-deleted by accident, but deleting a user still works, because their
    # conversation (and its messages) is cascade-deleted first.
    sender_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )

    sender_type: Mapped[str] = mapped_column(String(20), nullable=False)

    content: Mapped[str] = mapped_column(Text, nullable=False)

    read_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    conversation = relationship("Conversation", back_populates="messages")

    sender = relationship("User", foreign_keys=[sender_id])