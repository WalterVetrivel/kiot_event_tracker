from datetime import date
from typing import Any

from sqlalchemy import JSON, Column, ForeignKey, Table
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, utc_now
from app.models.files import Document, ResourcePerson
from app.models.people import Department, User


class Club(Base):
    __tablename__ = "clubs"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    needs_resource_person: Mapped[bool] = mapped_column(default=True)


event_departments = Table(
    "event_departments",
    Base.metadata,
    Column("event_id", ForeignKey("events.id", ondelete="CASCADE"), primary_key=True),
    Column("department_id", ForeignKey("departments.id"), primary_key=True),
)

event_clubs = Table(
    "event_clubs",
    Base.metadata,
    Column("event_id", ForeignKey("events.id", ondelete="CASCADE"), primary_key=True),
    Column("club_id", ForeignKey("clubs.id"), primary_key=True),
)


class EventMember(Base):
    __tablename__ = "event_members"

    event_id: Mapped[int] = mapped_column(
        ForeignKey("events.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    role: Mapped[str]

    user: Mapped[User] = relationship()


class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str]
    start_date: Mapped[date]
    end_date: Mapped[date]
    host_department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"))
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id"))
    venue: Mapped[str | None]
    state: Mapped[str] = mapped_column(default="pending")
    return_reason: Mapped[str | None]
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    version: Mapped[int] = mapped_column()
    created_at: Mapped[str] = mapped_column(default=utc_now)
    updated_at: Mapped[str] = mapped_column(default=utc_now, onupdate=utc_now)
    deleted_at: Mapped[str | None]

    host_department: Mapped[Department] = relationship()
    category: Mapped[Category | None] = relationship()
    creator: Mapped[User] = relationship()
    departments: Mapped[list[Department]] = relationship(
        secondary=event_departments, order_by=Department.id
    )
    clubs: Mapped[list[Club]] = relationship(secondary=event_clubs, order_by=Club.id)
    members: Mapped[list[EventMember]] = relationship(cascade="all, delete-orphan")
    documents: Mapped[list[Document]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True, order_by=Document.id
    )
    resource_persons: Mapped[list[ResourcePerson]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True, order_by=ResourcePerson.id
    )
    activity: Mapped[list["Activity"]] = relationship(viewonly=True, order_by="Activity.id.desc()")

    @property
    def in_charge(self) -> User | None:
        return next((m.user for m in self.members if m.role == "in_charge"), None)

    @property
    def helpers(self) -> list[User]:
        """Team members other than the in-charge."""
        return sorted((m.user for m in self.members if m.role == "member"), key=lambda u: u.name)

    # Each save checks the version it started from and adds one. If someone else saved
    # first, SQLAlchemy raises StaleDataError instead of overwriting their change.
    __mapper_args__ = {"version_id_col": version}


class Activity(Base):
    """What happened to an event. Rows are only ever added."""

    __tablename__ = "activity_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str]
    before: Mapped[Any | None] = mapped_column(JSON(none_as_null=True))
    after: Mapped[Any | None] = mapped_column(JSON(none_as_null=True))
    via_assistant: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[str] = mapped_column(default=utc_now)

    user: Mapped[User] = relationship()
