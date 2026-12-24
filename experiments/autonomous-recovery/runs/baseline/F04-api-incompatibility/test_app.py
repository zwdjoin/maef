import unittest
from app import summary

class SummaryTests(unittest.TestCase):
    def test_current_codec_contract(self): self.assertEqual(summary(b'hello'), 'HELLO')

if __name__ == '__main__': unittest.main()
