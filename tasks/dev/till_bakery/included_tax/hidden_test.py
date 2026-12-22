import unittest

from till.pricing import included_tax_cents


class IncludedTaxTest(unittest.TestCase):
    def test_rounds_down_to_whole_cents(self):
        self.assertEqual(included_tax_cents(1000, 19), 159)
        self.assertEqual(included_tax_cents(500, 7), 32)
        self.assertEqual(included_tax_cents(2499, 19), 399)

    def test_keeps_whole_cents(self):
        self.assertEqual(included_tax_cents(1190, 19), 190)
