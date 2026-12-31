import unittest

from nq_sentence.bounds import spans


class SentenceBoundsTests(unittest.TestCase):
    def check_parts(self, *parts):
        body = "  " + "\n\t ".join(parts) + "  "
        self.assertEqual([body[a:b] for a, b in spans(body)], list(parts))

    def test_offsets_are_half_open_unicode_indices(self):
        self.assertEqual(spans(" \n"), [])
        self.assertEqual(spans("  É♆ .  B"), [[2, 6], [8, 9]])
        self.check_parts("A  sentence .", "Repeat .", "Repeat .", "No full stop")

    def test_abbreviations_and_initials(self):
        self.check_parts("Dr. J. R. Doe visited the U.S. Navy .", "She left .")
        self.check_parts("See Vol. 2 , No. 1 .", "Mr . Smith arrived .")
        self.check_parts("A title ( lit . `` A word '' ) .", "Next .")

    def test_closing_punctuation(self):
        self.check_parts("`` A quote . ' ''", "Next .")
        self.check_parts("A title ! '' .", "After .")
        self.check_parts("He said “Go!”", "( Did he ? )", "Yes !")
        self.check_parts("A film ? and another .", "A pause ...", "Next .")

    def test_numbers_and_nonterminal_periods(self):
        self.check_parts("From . 15 -. 25 mm at 1.2 degrees .", "Later .")
        self.check_parts("The filename. exe program .", "An award. , in Tokyo .")
