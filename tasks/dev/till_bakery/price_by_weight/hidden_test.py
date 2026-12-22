import unittest

from till.pricing import price_by_weight_cents


class PriceByWeightTest(unittest.TestCase):
    def test_rounds_down_to_whole_cents(self):
        self.assertEqual(price_by_weight_cents(1299, 350), 454)
        self.assertEqual(price_by_weight_cents(899, 210), 188)
        self.assertEqual(price_by_weight_cents(1599, 125), 199)

    def test_keeps_whole_cents(self):
        self.assertEqual(price_by_weight_cents(1200, 250), 300)
