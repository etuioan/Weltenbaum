def double_booked(shifts: list[Shift]) -> set[str]:
    seen: set[tuple[str, date]] = set()
    result: set[str] = set()
    for shift in shifts:
        if (shift.person, shift.day) in seen:
            result.add(shift.person)
        seen.add((shift.person, shift.day))
    return result
