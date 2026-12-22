"""Dates as the college counts them."""

from datetime import UTC, date, datetime, timedelta, timezone

# India has no daylight saving time, so a fixed offset is exact and needs no time zone files.
INDIA = timezone(timedelta(hours=5, minutes=30))


def today() -> date:
    return datetime.now(UTC).astimezone(INDIA).date()


def academic_year(day: date) -> int:
    """The year it starts in: 1 July 2026 to 30 June 2027 is 2026."""
    return day.year if day.month >= 7 else day.year - 1


def academic_year_dates(year: int) -> tuple[date, date]:
    return date(year, 7, 1), date(year + 1, 6, 30)
