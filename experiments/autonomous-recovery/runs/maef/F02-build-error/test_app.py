import unittest
from app import join_names

class JoinTests(unittest.TestCase):
    def test_join(self): self.assertEqual(join_names(['Ada', 'Lin']), 'Ada, Lin')

if __name__ == '__main__': unittest.main()
