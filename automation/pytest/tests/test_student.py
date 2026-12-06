from datetime import date

from src.student import get_topper


def test_student_get_age(dummy_student):
    assert dummy_student.get_age(today=date(2026, 1, 1)) == 26


def test_student_get_credits(dummy_student):
    assert dummy_student.get_credits() == 20


def test_get_topper(make_dummy_student):
    students = [
        make_dummy_student("ram", 21),
        make_dummy_student("shyam", 19),
        make_dummy_student("ravi", 22)
    ]

    topper = get_topper(students)

    assert topper == students[2]
