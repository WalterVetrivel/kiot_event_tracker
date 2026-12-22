"""Resource persons: the speakers at an event, confirmed by someone on its team."""

from typing import Any

from sqlalchemy.orm import Session

from app.errors import ApiError
from app.models import Event, ResourcePerson, User
from app.services import events as rules


def save_resource_persons(
    db: Session, person: User, event_id: int, people: list[dict[str, Any]]
) -> Event:
    event = rules.start_change(db, person, event_id, "files", None)
    files = {document.id for document in event.documents}
    for i, details in enumerate(people):
        if details["document_id"] not in (None, *files):
            message = "This file is not on the event any more."
            raise ApiError(422, "validation_failed", message, {f"people.{i}.document_id": message})

    before = [described(p) for p in event.resource_persons]
    after_rows = [ResourcePerson(**details, confirmed_by=person.id) for details in people]
    after = [described(p) for p in after_rows]
    all_confirmed = all(p.confirmed_by for p in event.resource_persons)
    event.resource_persons = after_rows
    if before != after or not all_confirmed:
        rules.log(
            db, event, person, "resource_persons_confirmed", {"people": before}, {"people": after}
        )
    db.commit()
    return event


def described(person: ResourcePerson) -> str:
    parts = [person.name, person.designation, person.organisation, person.type]
    return ", ".join(part for part in parts if part)
