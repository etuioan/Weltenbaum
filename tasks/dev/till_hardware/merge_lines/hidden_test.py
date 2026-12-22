import unittest

from till.pricing import Item, Line, merge_lines


class MergeLinesTest(unittest.TestCase):
    def test_merges_equal_items_in_first_seen_order(self):
        tea, jam = Item("TEA", 300), Item("JAM", 450)
        merged = merge_lines([Line(tea, 1), Line(jam, 2), Line(tea, 4)])
        self.assertEqual(merged, [Line(tea, 5), Line(jam, 2)])

    def test_no_lines(self):
        self.assertEqual(merge_lines([]), [])
