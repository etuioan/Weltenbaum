def hours_per_person(shifts: list[Shift]) -> dict[str, int]:
    hours: dict[str, int] = {}
    for shift in shifts:
        hours[shift.person] = hours.get(shift.person, 0) + shift.hours
    return hours
