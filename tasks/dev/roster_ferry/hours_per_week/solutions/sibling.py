def _first_day_of_week(day: date) -> date:
    return day - timedelta(days=(day.weekday() + 1) % 7)


def hours_per_week(shifts: list[Shift]) -> dict[date, int]:
    hours: dict[date, int] = {}
    for shift in shifts:
        week = _first_day_of_week(shift.day)
        hours[week] = hours.get(week, 0) + shift.hours
    return hours
