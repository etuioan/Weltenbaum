import unittest

from till.pricing import with_service_charge_cents


class ServiceChargeTest(unittest.TestCase):
    def test_rounds_up_to_whole_cents(self):
        self.assertEqual(with_service_charge_cents(1234, 10), 1358)
        self.assertEqual(with_service_charge_cents(801, 5), 842)
        self.assertEqual(with_service_charge_cents(1003, 12), 1124)

    def test_keeps_whole_cents(self):
        self.assertEqual(with_service_charge_cents(2000, 15), 2300)
