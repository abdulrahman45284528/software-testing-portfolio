from datetime import date, datetime

import pytest

from src.age import calendar_age
from src.fixtures_ex import Student as FixtureStudent
from src.student import Student


@pytest.mark.parametrize(
    "dob,reference,expected",
    [
        (date(2000, 6, 15), date(2026, 6, 14), 25),
        (date(2000, 6, 15), date(2026, 6, 15), 26),
        (date(2000, 6, 15), date(2026, 6, 16), 26),
        (date(2000, 1, 1), date(2000, 1, 1), 0),
        (date(2000, 2, 29), date(2025, 2, 27), 24),
        (date(2000, 2, 29), date(2025, 2, 28), 25),
        (date(2000, 2, 29), date(2024, 2, 28), 23),
        (date(2000, 2, 29), date(2024, 2, 29), 24),
        (datetime(2000, 6, 15, 23, 59), date(2026, 6, 15), 26),
    ],
    ids=[
        "day-before-birthday", "birthday", "day-after-birthday", "newborn",
        "leap-birth-before-nonleap-anniversary", "leap-birth-nonleap-anniversary",
        "leap-birth-before-leap-anniversary", "leap-birth-leap-anniversary",
        "birth-time-does-not-change-calendar-age",
    ],
)
def test_calendar_age_boundaries(dob, reference, expected):
    assert calendar_age(dob, reference) == expected


def test_future_birth_date_is_rejected():
    with pytest.raises(ValueError, match="cannot precede"):
        calendar_age(date(2027, 1, 1), date(2026, 12, 31))


@pytest.mark.parametrize("student_class", [Student, FixtureStudent])
def test_student_examples_share_calendar_age_policy(student_class):
    args = ("Demo Student", date(2000, 2, 29), "ICT")
    student = Student(*args, 20) if student_class is Student else FixtureStudent(*args)
    assert student.get_age(today=date(2025, 2, 27)) == 24
    assert student.get_age(today=date(2025, 2, 28)) == 25
