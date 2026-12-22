import unittest

from till.pricing import price_per_piece_cents


class PricePerPieceTest(unittest.TestCase):
    def test_rounds_up_to_whole_cents(self):
        self.assertEqual(price_per_piece_cents(1000, 3), 334)
        self.assertEqual(price_per_piece_cents(499, 6), 84)
        self.assertEqual(price_per_piece_cents(750, 7), 108)

    def test_keeps_whole_cents(self):
        self.assertEqual(price_per_piece_cents(900, 6), 150)
