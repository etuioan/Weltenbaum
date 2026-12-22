import unittest
from datetime import date

from roster.shifts import Shift, hours_per_person


class HoursPerPersonTest(unittest.TestCase):
    def test_adds_hours_of_each_person(self):
        day = date(2026, 3, 16)
        shifts = [Shift("Ada", day, 4), Shift("Paul", day, 8), Shift("Ada", day, 2)]
        self.assertEqual(hours_per_person(shifts), {"Ada": 6, "Paul": 8})

    def test_no_shifts(self):
        self.assertEqual(hours_per_person([]), {})
