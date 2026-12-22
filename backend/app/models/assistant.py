from typing import Any

from sqlalchemy import JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, utc_now


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    role: Mapped[str]
    content: Mapped[str]
    citations: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    model: Mapped[str | None]
    created_at: Mapped[str] = mapped_column(default=utc_now)

    proposals: Mapped[list["Proposal"]] = relationship(
        viewonly=True, order_by="Proposal.expires_at"
    )
    reports: Mapped[list["Report"]] = relationship(viewonly=True, order_by="Report.id")


class Proposal(Base):
    """A change the assistant prepared. It does nothing until the person approves it."""

    __tablename__ = "proposals"

    id: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    message_id: Mapped[int | None] = mapped_column(
        ForeignKey("chat_messages.id", ondelete="SET NULL")
    )
    tool: Mapped[str]
    # The values to use, and the summary and old and new values that the card shows.
    arguments: Mapped[dict[str, Any]] = mapped_column(JSON)
    event_id: Mapped[int | None] = mapped_column(ForeignKey("events.id", ondelete="SET NULL"))
    event_version: Mapped[int | None]
    state: Mapped[str] = mapped_column(default="waiting")
    expires_at: Mapped[str]
    decided_at: Mapped[str | None]


class StagedFile(Base):
    """A file attached in the chat, which belongs to no event yet."""

    __tablename__ = "staged_files"

    id: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    original_name: Mapped[str]
    stored_name: Mapped[str]
    mime_type: Mapped[str]
    size_bytes: Mapped[int]
    sha256: Mapped[str]
    expires_at: Mapped[str]


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    message_id: Mapped[int | None] = mapped_column(
        ForeignKey("chat_messages.id", ondelete="SET NULL")
    )
    question: Mapped[str]
    conditions: Mapped[dict[str, Any]] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(default="draft")
    result: Mapped[dict[str, Any] | None] = mapped_column(JSON(none_as_null=True))
    created_at: Mapped[str] = mapped_column(default=utc_now)
    finished_at: Mapped[str | None]
