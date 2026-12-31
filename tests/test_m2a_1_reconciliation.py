"""Regression tests for conservative printed-ledger reconciliation."""
import unittest

from reconcile_2023 import ledger, match_events, old_contrib, new_contrib
from reproduce_2023 import extract_published
from test_m2a_reproduction import sample_book


class ReconciliationTests(unittest.TestCase):
    def test_rbi_columns(self):
        text = sample_book().replace("Errors by vt: 36","Errors by vt: 36 - -").replace(
            "Runs by ht because of errors by vt: 12","Runs by ht while an error by vt: 12 3 9").replace(
            "Runs by vt because of errors by ht: 5","Runs by vt while error by ht: 5 2 3")
        cells, _ = extract_published(text)
        self.assertEqual(cells[(4,"TAA","visitor","error_count","")],36)
        self.assertEqual(cells[(4,"TAA","visitor","runs","")],12)
        self.assertEqual(cells[(4,"TAA","home","runs","")],5)

    def fixture(self):
        text = """Chapter 4
Arizona (ARI)
4.2 Game-by-game totals
game LAN vs ARI on 20230406
state before (1, 1, 1, 0, 3, 1, 0, 0)
1. error play,3,0,muncm001,22,CCBBX,36(1)/FO/G34.2-H(NR)(UR);BX1(6E1)
state after (2, 1, 0, 0, 3, 2, 0, 1)
fielder 1 (pitcher on the home team)
"""
        old,warnings = ledger(text)
        self.assertFalse(warnings)
        self.assertEqual(len(old),1)
        new = dict(home_team="ARI",away_team="LAN",game_id="ARI202304060",
                   inning="3",fielding_side="home",event=old[0]["event"],
                   outs="1",on_first="1",on_second="1",on_third="0",
                   runs_on_play="2",positions="P;SS")
        return old[0],new

    def test_match_and_run_delta(self):
        a,b = self.fixture()
        pairs,only_old,only_new,ambiguous = match_events([a],[b])
        self.assertEqual(len(pairs),1)
        self.assertFalse(only_old or only_new or ambiguous)
        k=("ARI","home","runs","")
        self.assertEqual(new_contrib(b)[k]-old_contrib(a)[k],1)
        self.assertEqual(new_contrib(b)[("ARI","home","position","SS")],1)

    def test_ambiguous_not_guessed(self):
        a,b = self.fixture()
        pairs,_,_,ambiguous = match_events([a],[b,b.copy()])
        self.assertFalse(pairs)
        self.assertEqual(len(ambiguous),1)

    def test_doubleheader_numbers_and_multiple_credits(self):
        text = """Chapter 4
Arizona (ARI)
4.2 Game-by-game totals
game LAN vs ARI on 20230406 (2/2)
state before (1, 1, 0, 0, 3, 1, 0, 0)
1. error play,3,0,muncm001,22,CCBBX,E5.B-2(E5)
state after (1, 0, 1, 0, 3, 1, 0, 0)
fielder 5, 5 (3rd baseman on the home team)
"""
        old,warnings=ledger(text)
        self.assertFalse(warnings)
        self.assertEqual(old[0]["positions"],["3B","3B"])
        self.assertEqual(old_contrib(old[0])[("ARI","home","position","3B")],2)
        _,new=self.fixture()
        new["event"]=old[0]["event"]
        new["game_id"]="ARI202304062"
        other=dict(new,game_id="ARI202304061")
        pairs,only_old,only_new,ambiguous=match_events(old,[other,new])
        self.assertEqual(len(pairs),1)
        self.assertEqual(pairs[0][1]["game_id"],"ARI202304062")
        self.assertEqual(only_new,[other])
        self.assertFalse(only_old or ambiguous)

    def test_changed_event_not_assumed_same(self):
        a,b = self.fixture()
        b["event"]="E6"
        pairs,x,y,ambiguous=match_events([a],[b])
        self.assertFalse(pairs or ambiguous)
        self.assertEqual((len(x),len(y)),(1,1))


if __name__=="__main__":
    unittest.main()
