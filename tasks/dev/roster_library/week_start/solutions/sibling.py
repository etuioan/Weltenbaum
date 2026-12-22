def week_start(day: date) -> date:
    return day - timedelta(days=(day.weekday() + 2) % 7)
