import unittest

from catalog.products import Product, variant_key


class VariantKeyTest(unittest.TestCase):
    def test_upper_case_with_underscores(self):
        lamp = Product("Desk Lamp", "Lamps", "small")
        self.assertEqual(variant_key(lamp), "DESK_LAMP_SMALL")
