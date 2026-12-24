import unittest
from app import render_report

class ReportTests(unittest.TestCase):
    def test_colon_is_escaped_and_rows_are_counted(self):
        self.assertEqual(render_report([('a:b', 1), ('c', 2)]), 'a\\:b:1\nc:2\nTOTAL:2')
    def test_empty_report(self): self.assertEqual(render_report([]), 'TOTAL:0')

if __name__ == '__main__': unittest.main()
