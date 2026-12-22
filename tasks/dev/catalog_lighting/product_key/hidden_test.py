import unittest

from catalog.products import product_key


class ProductKeyTest(unittest.TestCase):
    def test_upper_case_with_underscores(self):
        self.assertEqual(product_key("Garden Chair"), "GARDEN_CHAIR")

    def test_extra_spaces_are_ignored(self):
        self.assertEqual(product_key("  Long  Wall Shelf "), "LONG_WALL_SHELF")
