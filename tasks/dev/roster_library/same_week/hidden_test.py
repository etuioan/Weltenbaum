import unittest
from datetime import date

from roster.shifts import Shift, in_same_week


class SameWeekTest(unittest.TestCase):
    def shift(self, day):
        return Shift("Ada", date(2026, 3, day), 5)

    def test_sunday_starts_a_new_week(self):
        self.assertFalse(in_same_week(self.shift(14), self.shift(15)))
        self.assertTrue(in_same_week(self.shift(15), self.shift(21)))

    def test_order_does_not_matter(self):
        self.assertTrue(in_same_week(self.shift(18), self.shift(16)))
