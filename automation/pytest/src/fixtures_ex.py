from datetime import date

from src.age import calendar_age


class Student:

    def __init__(self, name, dob, branch):
        self.name = name
        self.dob = dob
        self.branch = branch
        self.credits = 0

    def get_age(self, today: date | None = None) -> int:
        return calendar_age(self.dob, today)

    def add_credits(self, value):
        self.credits += value

    def get_credits(self):
        return self.credits
