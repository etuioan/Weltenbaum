import unittest

from catalog.products import product_key


class ProductKeyTest(unittest.TestCase):
    def test_lower_case_with_dots(self):
        self.assertEqual(product_key("Garden Chair"), "garden.chair")

    def test_extra_spaces_are_ignored(self):
        self.assertEqual(product_key("  Long  Wall Shelf "), "long.wall.shelf")
