"""M1 tests for completeness, per-play validation and export aggregation."""
import csv
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import export_errors as ee
from check_against_chadwick import compare_game, read_games


class ParityTests(unittest.TestCase):
    def test_final_play_delta(self):
        pre = (0,0,0,0,1,0,0,0)
        after = (0,0,0,0,1,1,0,0)
        rec = "play,1,0,testa001,00,X,HR"
        expected = [(pre, "HR", 0, 1, 0)]
        self.assertIsNone(compare_game([], [(rec, after)], expected, (1,0)))
        self.assertIsNotNone(compare_game([], [(rec, pre)], expected, (0,0)))
        self.assertIsNotNone(compare_game([], [(rec, after)], expected, (0,0)))
        self.assertIsNotNone(compare_game([], [], expected, (0,0)))

    def test_duplicate_source_game(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "test.EVA"
            p.write_text("id,BAL202304010\nid,BAL202304010\n")
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                read_games([p])

    def test_gamelog_fields_and_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "GL2026.TXT"
            row = [""] * 161
            for i, v in {0:"20260401",1:"2",6:"BAL",9:"3",10:"4",
                         45:"1",73:"2"}.items():
                row[i] = v
            with p.open("w", newline="") as f:
                csv.writer(f).writerow(row)
            reference = ee.read_gamelog(p)
            self.assertEqual(reference, {"BAL202604012": (3,4,1,2)})
            ee.compare_game_totals(reference, reference, "test")
            with self.assertRaisesRegex(ValueError, "coverage mismatch"):
                ee.compare_game_totals({}, reference, "test")
            with self.assertRaisesRegex(ValueError, "BAL202604012"):
                ee.compare_game_totals({"BAL202604012": (3,4,2,1)}, reference, "test")


def csvrows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


class ExportTests(unittest.TestCase):
    def test_complete_export_and_bad_reference(self):
        # Synthetic season: one game per home club, one event per side.
        # Not a real MLB season; tests table structure and fail-closed behavior.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            directory = root / "events"
            directory.mkdir()
            teams = [f"T{i:02}" for i in range(30)]
            games, plays = [], []
            for home in teams:
                away = "T01" if home == "T00" else "T00"
                gid = home + "202604010"
                (directory / f"2026{home}.EVA").write_text(f"id,{gid}\n")
                games.append([gid, "0", "1", "2", "0"])
                # Away bats, no errors; home bats, two visiting errors, one run.
                plays.append([gid,away,"1","0","0","0","0","","","","63","1",
                              "0","0","","0","","0","","1",home,away,home,"0","0","0"])
                plays.append([gid,away,"1","1","0","0","0","","","","E6",
                              "0","2","6","F","9","T","0","","2",home,home,away,"1","1","0"])
            (directory / "TEAM2026").touch()
            (directory / "T002026.ROS").touch()
            def fake(program, args, directory):
                return iter(games if program == "cwgame" else plays)
            out = root / "results"
            with patch.object(ee, "chadwick", side_effect=fake):
                ee.export(2026, directory, out)
                with self.assertRaises(FileExistsError):
                    ee.export(2026, directory, out)
                games[0][3] = "1"
                with self.assertRaisesRegex(ValueError, "event totals"):
                    ee.export(2026, directory, root / "bad")
            self.assertFalse((root / "bad").exists())
            manifest = json.loads((out / "manifest.json").read_text())
            self.assertEqual((manifest["games"], manifest["plays"],
                              manifest["error_plays"], manifest["errors"]),
                             (30,60,30,60))
            team = csvrows(out / "team_summary.csv")
            state = csvrows(out / "state_summary.csv")
            pos = csvrows(out / "position_summary.csv")
            detail = csvrows(out / "error_plays.csv")
            self.assertEqual((len(team),len(state),len(pos),len(detail)),
                             (60,1440,600,30))
            self.assertEqual(sum(int(r["errors"]) for r in pos), 60)
            self.assertEqual(sum(int(r["errors"]) for r in state), 60)
            self.assertEqual(sum(int(r["errors"]) for r in team), 60)
            self.assertTrue(all(r["fielding_side"] == "visitor" for r in detail))
            self.assertTrue(all(r["positions"] == "SS;RF" for r in detail))
            self.assertTrue(all(r["error_play_rate"] == "" for r in state
                                if r["plays"] == "0"))


if __name__ == "__main__":
    unittest.main()
