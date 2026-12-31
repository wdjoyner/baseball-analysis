"""M2b tests for scope, denominators, ranking inputs and failure gates."""
import csv
import json
from pathlib import Path
import tempfile
import unittest

from season_stats import accumulate, decode, der_parts, rates, combine
from export_errors import sha256


def row(gid="BAL202304010",away="NYA",bat="0",code="18",pa="T",
        ab="T",hit="0",nerr="2",p1="6",p2="9",eid="1",runs="1"):
    home=gid[:3]
    return [gid,away,bat,"1","runner","","",code,pa,ab,hit,"F","F",
            nerr,p1,p2,"0",eid,home,home if bat=="0" else away,runs]


class SeasonStatsTests(unittest.TestCase):
    def test_home_club_is_not_actual_visiting_club(self):
        a=row()
        b=row(bat="1",eid="2")
        totals,states,positions,games,_,_,_=accumulate([a,b])
        self.assertEqual(totals["home_club","BAL","all"]["errors"],4)
        self.assertEqual(totals["fielding_club","BAL","all"]["errors"],2)
        self.assertEqual(totals["fielding_club","NYA","visitor"]["errors"],2)
        self.assertEqual(totals["league","MLB","all"]["error_plays"],2)
        self.assertEqual(positions["fielding_club","NYA","visitor","RF"],1)
        self.assertEqual(states["fielding_club","BAL","home",1,1,0,0]["plays"],1)
        self.assertEqual(len(games["home_club","BAL","all"]),1)

    def test_roes_not_all_errors(self):
        _,_,_,_,_,_,_,c,_=decode(row(code="20",hit="1"))
        self.assertEqual((c["hits"],c["roe"],c["errors"]),(1,0,2))
        _,_,_,_,_,_,_,c,_=decode(row(code="13",pa="F",ab="F",nerr="1",runs="0"))
        self.assertEqual((c["pa"],c["roe"],c["error_plays"]),(0,0,1))

    def test_der_and_distinct_scoring_measures(self):
        from collections import Counter
        c=Counter(pa=100,bb=10,so=20,hbp=2,hr=5,hits=25,roe=3,
                  plays=110,error_plays=4,errors=5,runs_on_error_plays=6,
                  scoring_error_plays=3,scoring_plays=12)
        d,der=der_parts(c)
        self.assertEqual(d,63)
        self.assertAlmostEqual(der,40/63)
        result=rates(c,2)
        self.assertEqual(result[1:4],[2.5,1.5,.75])

    def test_duplicate_event_fails(self):
        with self.assertRaisesRegex(ValueError,"Duplicate event"):
            accumulate([row(),row()])

    def test_combine_checks_hashes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            paths=[]
            for year in (2024,2023):
                p=root/str(year)
                p.mkdir()
                f=p/"summary.csv"
                f.write_text(f"season,errors\n{year},3\n")
                (p/"manifest.json").write_text(json.dumps(
                    dict(season=year,output_sha256={"summary.csv":sha256(f)})))
                paths.append(p)
            combine(root/"db",paths)
            self.assertEqual((root/"db"/"summary.csv").read_text(),
                             "season,errors\n2023,3\n2024,3\n")
            (paths[0]/"summary.csv").write_text("tampered")
            with self.assertRaisesRegex(ValueError,"hash mismatch"):
                combine(root/"bad",paths)


if __name__=="__main__":
    unittest.main()
