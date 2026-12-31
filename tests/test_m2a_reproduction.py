"""Tests for the PDF comparison, not tests that force agreement."""
import unittest
from collections import Counter, defaultdict

from reproduce_2023 import extract_published, base_group, compare


def sample_book():
    chapters = []
    for n in range(4,34):
        team = "T" + chr(65+(n-4)//26) + chr(65+(n-4)%26)
        chapters.append(f"""
Chapter {n}

Example Club ({team})

{n}.1 Season totals
Errors by vt: 36
Runs by ht because of errors by vt: 12
Errors by ht: 23
Runs by vt because of errors by ht: 5

Errors by position vt ht
errors due to pitcher: 4 2
to catcher: 8 3

Errors by state ht vt totals
bases empty 7 13 20
(lone) runner on 1st 9 10 19

A table of frequencies of most common errors by the Example Club:
state frequency percentage
(0, 0, 0, 0) 5 21.7%

A table of frequencies of errors by a visiting team:
state frequency percentage
(0, 0, 0, 0) 7 19.4%

For comparison:
state Other percentages
(0, 0, 0, 0) 23.8%

{n}.2 Game-by-game totals
Errors by vt: 999
""")
    return "\f".join(chapters)


class ReproductionTests(unittest.TestCase):
    def test_published_column_order_and_missing(self):
        cells, issues = extract_published(sample_book())
        self.assertEqual(cells[(4,"TAA","visitor","error_count","")],36)
        self.assertEqual(cells[(4,"TAA","home","runs","")],5)
        self.assertEqual(cells[(4,"TAA","visitor","base_group","bases empty")],13)
        self.assertEqual(cells[(4,"TAA","home","base_group","bases empty")],7)
        self.assertEqual(cells[(4,"TAA","home","state","0,0,0,0")],5)
        self.assertEqual(cells[(4,"TAA","visitor","state","0,0,0,0")],7)
        self.assertNotIn((4,"TAA","home","position","SS"),cells)
        self.assertTrue(issues)

    def test_incomplete_source(self):
        with self.assertRaisesRegex(ValueError, "30 team chapters"):
            extract_published("Chapter 4\nExample (ARI)\n")

    def test_groups(self):
        self.assertEqual(base_group((2,0,0,0)),"bases empty")
        self.assertEqual(base_group((0,0,1,0)),"(lone) runner on 2nd")
        self.assertEqual(base_group((1,1,0,1)),"two runners on base")
        self.assertEqual(base_group((1,1,1,1)),"bases loaded")

    def test_mismatch_not_overwritten(self):
        cells = {(4,"ARI","home","error_count",""):3}
        team = defaultdict(Counter)
        team["ARI","home"].update(error_plays=2,errors=3)
        result = compare(cells,team,None,None,None)
        self.assertEqual(result[0][5:], [3,2,3,-1,"different"])


if __name__ == "__main__":
    unittest.main()
