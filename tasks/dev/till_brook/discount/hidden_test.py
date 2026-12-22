import unittest

from till.pricing import discounted_cents


class DiscountTest(unittest.TestCase):
    def test_rounds_down_to_whole_cents(self):
        self.assertEqual(discounted_cents(995, 15), 845)
        self.assertEqual(discounted_cents(333, 10), 299)
        self.assertEqual(discounted_cents(199, 70), 59)

    def test_keeps_whole_cents(self):
        self.assertEqual(discounted_cents(1000, 25), 750)
