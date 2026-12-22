from datetime import UTC, datetime

from sqlalchemy.orm import DeclarativeBase


def utc_text(moment: datetime) -> str:
    """The same form as the database's own defaults, which sorts in time order."""
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def utc_now() -> str:
    return utc_text(datetime.now(UTC))


class Base(DeclarativeBase):
    """The migrations create the tables. These classes describe them to Python."""
