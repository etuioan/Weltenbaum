import unittest

from till.pricing import Item, Line, total_quantity


class TotalQuantityTest(unittest.TestCase):
    def test_adds_the_quantities(self):
        item = Item("X1", 100)
        self.assertEqual(total_quantity([Line(item, 2), Line(item, 5)]), 7)

    def test_no_lines(self):
        self.assertEqual(total_quantity([]), 0)
