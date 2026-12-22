import unittest
from datetime import date

from roster.shifts import week_start


class WeekStartTest(unittest.TestCase):
    def test_week_starts_on_sunday(self):
        self.assertEqual(week_start(date(2026, 3, 15)), date(2026, 3, 15))
        self.assertEqual(week_start(date(2026, 3, 16)), date(2026, 3, 15))

    def test_last_day_belongs_to_the_same_week(self):
        self.assertEqual(week_start(date(2026, 3, 21)), date(2026, 3, 15))
