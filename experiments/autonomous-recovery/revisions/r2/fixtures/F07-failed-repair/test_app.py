import unittest
from app import render_report

class ReportTests(unittest.TestCase):
    def test_escape_labels_and_append_total(self):
        self.assertEqual(render_report([('a:b', 1), ('c', 2)]), 'a\\:b:1\nc:2\nTOTAL:2')
    def test_empty_report(self):
        self.assertEqual(render_report([]), 'TOTAL:0')
    def test_values_are_not_escaped(self):
        self.assertEqual(render_report([('x', 'a:b')]), 'x:a:b\nTOTAL:1')

if __name__ == '__main__': unittest.main()
