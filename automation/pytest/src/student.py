from datetime import date

from src.age import calendar_age


class Student:

    def __init__(self, name, dob, branch, credits):
        self.name = name
        self.dob = dob
        self.branch = branch
        self.credits = credits

    def get_age(self, today: date | None = None) -> int:
        return calendar_age(self.dob, today)

    def get_credits(self):
        return self.credits


def get_topper(students):
    return max(students, key=lambda student: student.get_credits())
