import unittest
from datetime import date

from roster.shifts import Shift, hours_per_week


class HoursPerWeekTest(unittest.TestCase):
    def test_groups_by_weeks_that_start_on_saturday(self):
        shifts = [
            Shift("Mira", date(2026, 3, 13), 6),
            Shift("Mira", date(2026, 3, 14), 8),
            Shift("Jon", date(2026, 3, 20), 4),
        ]
        self.assertEqual(hours_per_week(shifts), {date(2026, 3, 7): 6, date(2026, 3, 14): 12})

    def test_no_shifts(self):
        self.assertEqual(hours_per_week([]), {})
