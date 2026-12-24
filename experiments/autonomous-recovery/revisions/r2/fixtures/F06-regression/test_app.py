import unittest
from app import display_label, find_label

class LabelTests(unittest.TestCase):
    def test_lookup_is_case_insensitive(self):
        self.assertEqual(find_label(["North Wing", "Lobby"], "north wing"), "North Wing")
    def test_lookup_trims_query(self):
        self.assertEqual(find_label(["Lobby"], "  LOBBY "), "Lobby")
    def test_display_preserves_case_and_trims_outer_space(self):
        self.assertEqual(display_label("  North Wing  "), "North Wing")

if __name__ == '__main__': unittest.main()
