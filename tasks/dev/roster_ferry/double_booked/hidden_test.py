import unittest
from datetime import date

from roster.shifts import Shift, double_booked


class DoubleBookedTest(unittest.TestCase):
    def test_finds_two_shifts_on_one_day(self):
        monday, tuesday = date(2026, 3, 16), date(2026, 3, 17)
        shifts = [
            Shift("Mira", monday, 4),
            Shift("Jon", monday, 4),
            Shift("Mira", monday, 3),
            Shift("Jon", tuesday, 4),
        ]
        self.assertEqual(double_booked(shifts), {"Mira"})

    def test_no_shifts(self):
        self.assertEqual(double_booked([]), set())
