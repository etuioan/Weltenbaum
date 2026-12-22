import unittest

from catalog.products import Product, shelf_key


class ShelfKeyTest(unittest.TestCase):
    def test_lower_case_with_dots(self):
        table = Product("Oak Table", "Tables", "large")
        self.assertEqual(shelf_key(table), "tables.oak.table")
