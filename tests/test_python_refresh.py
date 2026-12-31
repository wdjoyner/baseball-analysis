"""Synthetic regression tests for the Python refresh (no external tools)."""
import tempfile
import unittest
from pathlib import Path
from collections import Counter

import retrosheet_states as rs
from export_errors import decode, add, metrics, STATES


class StateTests(unittest.TestCase):
    def test_states(self):
        self.assertEqual(len(set(rs.baseball_states())), 24)
        self.assertEqual(set(rs.baseball_states()), set(STATES))

    def test_hit_and_out(self):
        self.assertEqual(rs.apply_retrosheet_event((1,0,0), "S9/L9.1-3;BX2(954)"),
                         ((0,0,1), 1, 0))
        self.assertEqual(rs.apply_retrosheet_event((1,0,1), "HR/F78.3-H;1-H"),
                         ((0,0,0), 0, 3))

    def test_extra_inning_and_no_play(self):
        start = (2,0,0,0,10,2,2,0)
        rs.home_team_bats_first = False
        end = rs.convert_to_state(start, "play,10,0,testa001,02,CCS,K")
        self.assertEqual(end, (0,0,0,0,10,2,2,1))
        placed = rs.convert_to_state(end, "radj,testb001,2")
        self.assertEqual(placed, (0,0,1,0,10,2,2,1))
        self.assertEqual(rs.convert_to_state(placed, "play,10,1,testa001,00,,NP"),
                         placed)

    def test_game_reader(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "game.txt"
            path.write_text("id,BAL202604010\ninfo,htbf,true\n"
                            "play,1,1,testa001,00,X,S9\n"
                            "play,1,1,testb001,00,,NP\n")
            result = rs.event_file_to_game_states(str(path))
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0][1], (0,1,0,0,1,0,0,1))


class ErrorTests(unittest.TestCase):
    def row(self):
        return ["BAL202604010", "NYA", "10", "1", "2", "3", "3",
                "", "runner", "", "E6.2-H;B-2(E9)", "0",
                "2", "6", "F", "9", "T", "0", "", "81",
                "BAL", "BAL", "NYA", "2", "1", "0"]

    def test_multiple_errors_and_fielding_side(self):
        play = decode(self.row())
        self.assertEqual(play["fielding_side"], "visitor")
        self.assertEqual(play["state"], (2,0,1,0))
        self.assertEqual(play["credits"], [(6,"F"), (9,"T")])
        c = Counter()
        add(c, play)
        self.assertEqual(metrics(c), [1,1,2,1,1.0])

    def test_mismatched_team(self):
        row = self.row()
        row[22] = "BAL"
        with self.assertRaises(ValueError):
            decode(row)

    def test_zero_denominator(self):
        self.assertEqual(metrics(Counter()), [0,0,0,0,""])


if __name__ == "__main__":
    unittest.main()
