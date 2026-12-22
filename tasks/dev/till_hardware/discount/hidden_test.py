import unittest

from till.pricing import discounted_cents


class DiscountTest(unittest.TestCase):
    def test_rounds_up_to_whole_cents(self):
        self.assertEqual(discounted_cents(199, 30), 140)
        self.assertEqual(discounted_cents(999, 25), 750)
        self.assertEqual(discounted_cents(333, 10), 300)

    def test_keeps_whole_cents(self):
        self.assertEqual(discounted_cents(1000, 25), 750)
