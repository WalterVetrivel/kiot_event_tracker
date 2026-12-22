from datetime import UTC, datetime

from sqlalchemy.orm import DeclarativeBase


def utc_now() -> str:
    """The current time in the same form as the database's own defaults."""
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


class Base(DeclarativeBase):
    """The migrations create the tables. These classes describe them to Python."""
