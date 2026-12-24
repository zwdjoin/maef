import unittest
from app import inclusive_range

class RangeTests(unittest.TestCase):
    def test_ordered(self): self.assertEqual(inclusive_range(2, 4), [2, 3, 4])
    def test_reversed(self): self.assertEqual(inclusive_range(4, 2), [2, 3, 4])

if __name__ == '__main__': unittest.main()
