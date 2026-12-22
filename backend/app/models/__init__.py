"""Python classes for the tables in use. Each feature adds the classes it needs."""

from app.models.base import Base, utc_now, utc_text
from app.models.events import (
    Activity,
    Category,
    Club,
    Event,
    EventMember,
    event_clubs,
    event_departments,
)
from app.models.files import Document, DocumentPage, ResourcePerson, missing_documents
from app.models.people import Department, LoginSession, User

__all__ = [
    "Activity",
    "Base",
    "Category",
    "Club",
    "Department",
    "Document",
    "DocumentPage",
    "Event",
    "EventMember",
    "LoginSession",
    "ResourcePerson",
    "User",
    "event_clubs",
    "event_departments",
    "missing_documents",
    "utc_now",
    "utc_text",
]
