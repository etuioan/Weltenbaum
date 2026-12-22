import unittest

from catalog.products import Product, count_by_category


class CountByCategoryTest(unittest.TestCase):
    def test_counts_products(self):
        products = [
            Product("Oak Table", "Tables", "large"),
            Product("Pine Stool", "Seats", "small"),
            Product("Side Table", "Tables", "small"),
        ]
        self.assertEqual(count_by_category(products), {"Tables": 2, "Seats": 1})

    def test_no_products(self):
        self.assertEqual(count_by_category([]), {})
