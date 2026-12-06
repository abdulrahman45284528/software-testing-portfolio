"""Calendar-age exercise using an explicit 28 February non-leap-year policy."""

from datetime import date, datetime


def calendar_age(dob: date | datetime, today: date | None = None) -> int:
    """Return full calendar years; a 29 February birthday falls on 28 February.

    Callers can inject a reference date for deterministic tests. This is a demo
    policy, not a statement about legal or clinical age requirements.
    """
    birth_date = dob.date() if isinstance(dob, datetime) else dob
    reference = date.today() if today is None else today
    if reference < birth_date:
        raise ValueError("reference date cannot precede date of birth")
    try:
        birthday = birth_date.replace(year=reference.year)
    except ValueError:
        # A valid date can only fail year replacement for 29 February.
        birthday = date(reference.year, 2, 28)
    return reference.year - birth_date.year - (reference < birthday)
