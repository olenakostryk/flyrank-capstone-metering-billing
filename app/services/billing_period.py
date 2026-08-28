from datetime import datetime, timedelta, timezone


def current_month_period() -> tuple[datetime, datetime]:
    """
    Return the start and end of the current UTC calendar month.

    The start is inclusive.
    The end is exclusive.
    """

    now = datetime.now(timezone.utc)

    start = now.replace(
        day=1,
        hour=0,
        minute=0,
        second=0,
        microsecond=0,
    )

    if start.month == 12:
        next_month = start.replace(
            year=start.year + 1,
            month=1,
        )
    else:
        next_month = start.replace(
            month=start.month + 1,
        )

    return start, next_month