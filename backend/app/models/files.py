from sqlalchemy import Column, ForeignKey, String, Table
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, utc_now
from app.models.people import User


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"))
    type: Mapped[str]
    original_name: Mapped[str]
    stored_name: Mapped[str]
    mime_type: Mapped[str]
    size_bytes: Mapped[int]
    sha256: Mapped[str]
    participant_count: Mapped[int | None]
    index_status: Mapped[str] = mapped_column(default="queued")
    index_error: Mapped[str | None]
    uploaded_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    uploaded_at: Mapped[str] = mapped_column(default=utc_now)

    uploader: Mapped[User] = relationship()
    pages: Mapped[list["DocumentPage"]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True, order_by="DocumentPage.page"
    )


class DocumentPage(Base):
    __tablename__ = "document_pages"

    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), primary_key=True
    )
    page: Mapped[int] = mapped_column(primary_key=True)
    text: Mapped[str]
    source: Mapped[str]
    ocr_confidence: Mapped[float | None]


class ResourcePerson(Base):
    __tablename__ = "resource_persons"

    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"))
    name: Mapped[str]
    designation: Mapped[str | None]
    organisation: Mapped[str | None]
    type: Mapped[str]
    document_id: Mapped[int | None] = mapped_column(ForeignKey("documents.id", ondelete="SET NULL"))
    # Empty while the details are only a suggestion.
    confirmed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))


# A view, so it is kept out of the metadata that describes the real tables.
missing_documents = Table(
    "missing_documents",
    type(Base.metadata)(),
    Column("event_id"),
    Column("type", String),
)
