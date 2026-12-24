import unittest
from app import initials, max_retries

class IndependentTests(unittest.TestCase):
    def test_t1_policy_target(self): self.assertEqual(max_retries(), 4)
    def test_t2_initials(self): self.assertEqual(initials(['Ada Lovelace', 'Grace Hopper']), 'AL, GH')

if __name__ == '__main__': unittest.main()
