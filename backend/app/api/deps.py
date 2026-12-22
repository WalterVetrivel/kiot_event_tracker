"""What routes ask for: a database session and the signed-in person."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Cookie, Depends, Request
from sqlalchemy.orm import Session

from app.errors import ApiError
from app.models import User
from app.services import sign_in

SESSION_COOKIE = "kiot_session"


def get_db(request: Request) -> Iterator[Session]:
    with Session(request.app.state.engine) as session:
        yield session


Database = Annotated[Session, Depends(get_db)]


def get_person(
    db: Database, token: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None
) -> User:
    person = sign_in.find_person(db, token) if token else None
    if person is None:
        raise ApiError(401, "not_signed_in", "Choose who to sign in as.")
    return person


SignedIn = Annotated[User, Depends(get_person)]
