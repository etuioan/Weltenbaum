from dataclasses import dataclass
from datetime import date, timedelta


@dataclass(frozen=True)
class Shift:
    person: str
    day: date
    hours: int


def total_hours(shifts: list[Shift]) -> int:
    return sum(shift.hours for shift in shifts)


def next_day(shift: Shift) -> date:
    return shift.day + timedelta(days=1)
