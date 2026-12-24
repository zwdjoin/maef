import unittest
from app import first_item

class FirstItemTests(unittest.TestCase):
    def test_empty_tuple(self): self.assertIsNone(first_item(()))

    def test_non_empty(self): self.assertEqual(first_item(['x', 'y']), 'x')
    def test_empty(self): self.assertIsNone(first_item([]))

if __name__ == '__main__': unittest.main()
