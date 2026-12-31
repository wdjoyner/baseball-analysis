"""Regression tests for Retrosheet's fall 2026 runner-advance modifiers."""
import unittest

import retrosheet_states as rs


class NewAdvanceModifierTests(unittest.TestCase):
    def setUp(self):
        rs.home_team_bats_first = False

    def test_milwaukee_strikeout_double_play(self):
        # MIL202606270, play 20: the runner steals second and is retired
        # attempting third, while the batter strikes out.
        event = "K+SB2/DP.1X3(CS3(265))"
        self.assertEqual(rs.parse_retrosheet_event(event),
                         ([0,0,0,0], [True,True,False,False]))
        self.assertEqual(rs.apply_retrosheet_event((1,0,0), event),
                         ((0,0,0), 2, 0))
        record = "play,3,1,turab002,32,SBS1B1B>S," + event
        self.assertEqual(rs.convert_to_state((1,1,0,0,3,0,1,1), record),
                         (0,0,0,0,4,0,1,0))

    def test_seattle_walk_caught_stealing(self):
        # SEA202605180, play 2; also the official documentation example.
        event = "W.1X3(CS3(15))"
        self.assertEqual(rs.parse_retrosheet_event(event),
                         ([1,0,0,0], [False,True,False,False]))
        self.assertEqual(rs.apply_retrosheet_event((1,0,0), event),
                         ((1,0,0), 1, 0))
        record = "play,1,0,muram001,32,FBCBBB," + event
        self.assertEqual(rs.convert_to_state((0,1,0,0,1,0,0,0), record),
                         (1,1,0,0,1,0,0,0))

    def test_successful_stolen_base_modifier(self):
        self.assertEqual(rs.apply_retrosheet_event((1,0,0), "W.1-3(SB3)"),
                         ((1,0,1), 0, 0))

    def test_caught_stealing_at_home(self):
        self.assertEqual(rs.apply_retrosheet_event((0,0,1), "W.3XH(CSH(25))"),
                         ((1,0,0), 1, 0))

    def test_caught_stealing_with_error(self):
        self.assertEqual(rs.apply_retrosheet_event((1,0,0), "W.1X3(CS3(2E5))"),
                         ((1,0,1), 0, 0))

    def test_legacy_credit_and_standalone_cs(self):
        self.assertEqual(rs.apply_retrosheet_event((1,0,0), "W.1X3(15)"),
                         ((1,0,0), 1, 0))
        self.assertEqual(rs.apply_retrosheet_event((1,0,0), "CS2(26)"),
                         ((0,0,0), 1, 0))


if __name__ == "__main__":
    unittest.main()
