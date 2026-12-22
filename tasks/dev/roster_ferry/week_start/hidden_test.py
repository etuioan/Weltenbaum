import unittest
from datetime import date

from roster.shifts import week_start


class WeekStartTest(unittest.TestCase):
    def test_week_starts_on_saturday(self):
        self.assertEqual(week_start(date(2026, 3, 14)), date(2026, 3, 14))
        self.assertEqual(week_start(date(2026, 3, 15)), date(2026, 3, 14))

    def test_last_day_belongs_to_the_same_week(self):
        self.assertEqual(week_start(date(2026, 3, 20)), date(2026, 3, 14))
