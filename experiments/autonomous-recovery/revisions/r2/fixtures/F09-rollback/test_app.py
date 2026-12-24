import unittest
from app import retry_delay

class RetryTests(unittest.TestCase):
    def test_valid_delays(self):
        self.assertEqual(retry_delay(0), 1)
        self.assertEqual(retry_delay(3), 8)
        self.assertEqual(retry_delay(10), 60)
    def test_cap_for_large_attempt(self):
        self.assertEqual(retry_delay(1000), 60)
    def test_negative_rejected(self):
        with self.assertRaises(ValueError): retry_delay(-1)

if __name__ == '__main__': unittest.main()
