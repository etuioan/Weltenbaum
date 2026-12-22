def _first_day_of_week(day: date) -> date:
    return day - timedelta(days=(day.weekday() + 2) % 7)


def in_same_week(first: Shift, second: Shift) -> bool:
    return _first_day_of_week(first.day) == _first_day_of_week(second.day)
