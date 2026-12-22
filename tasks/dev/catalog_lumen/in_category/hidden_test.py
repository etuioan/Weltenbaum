import unittest

from catalog.products import Product, in_category


class InCategoryTest(unittest.TestCase):
    def test_filters_without_looking_at_case(self):
        lamp = Product("Desk Lamp", "Lamps", "small")
        shade = Product("Paper Shade", "Shades", "large")
        spot = Product("Spot", "LAMPS", "small")
        self.assertEqual(in_category([lamp, shade, spot], "lamps"), [lamp, spot])
