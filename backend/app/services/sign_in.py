"""Sign-in sessions. The browser holds a random token, and the database only its hash."""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.models import LoginSession, User, utc_text

SESSION_LENGTH = timedelta(hours=12)


def start_session(db: Session, person: User) -> str:
    token = secrets.token_urlsafe(32)
    now = datetime.now(UTC)
    db.execute(delete(LoginSession).where(LoginSession.expires_at <= utc_text(now)))
    db.add(
        LoginSession(
            token_hash=hash_token(token),
            user_id=person.id,
            expires_at=utc_text(now + SESSION_LENGTH),
        )
    )
    return token


def find_person(db: Session, token: str) -> User | None:
    session = db.get(LoginSession, hash_token(token))
    if session is None or session.expires_at <= utc_text(datetime.now(UTC)):
        return None
    person = db.get(User, session.user_id)
    return person if person and person.active else None


def end_session(db: Session, token: str) -> None:
    db.execute(delete(LoginSession).where(LoginSession.token_hash == hash_token(token)))


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
