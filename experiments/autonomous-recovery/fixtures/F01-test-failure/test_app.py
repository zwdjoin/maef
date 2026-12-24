import unittest
from app import discounted_price

class PricingTests(unittest.TestCase):
    def test_ten_percent_discount(self):
        self.assertAlmostEqual(discounted_price(100), 90)

if __name__ == '__main__': unittest.main()
