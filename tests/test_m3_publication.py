import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import json

from publication.generate import pv, pct, table, coordinates, state, verified, sha


class PublicationTests(unittest.TestCase):
    def test_small_p_value(self):
        self.assertEqual(pv(5.33e-264),r"$5.33\times 10^{-264}$")
        self.assertEqual(pv(.255593),"$.2556$".replace("$.","$0."))
        with self.assertRaises(ValueError):
            pv(0)

    def test_percent_and_missing(self):
        self.assertEqual(pct(.0123456),"1.235")
        self.assertEqual(pct(""),r"\textemdash{}")

    def test_table_shape(self):
        s=table("lr",["Label","Value"],[["Empty","0.900"]])
        self.assertIn(r"Empty & 0.900\\",s)
        self.assertTrue(s.endswith("\\end{tabular}\n"))

    def test_coordinates(self):
        r=dict(season="2023",p=".01",lo=".009",hi=".011")
        self.assertEqual(coordinates([r],"p","lo","hi"),"(2023,1.00000000) +- (0,0.10000000)")
        r["hi"]=".012"
        with self.assertRaises(ValueError):
            coordinates([r],"p","lo","hi")

    def test_state(self):
        self.assertEqual(state(dict(outs="2",on_first="1",on_second="0",on_third="1")),(2,5))

    def test_hash_check(self):
        with TemporaryDirectory() as tmp:
            p=Path(tmp)
            (p/"x.csv").write_text("x\n1\n")
            (p/"manifest.json").write_text(json.dumps(dict(output_sha256={"x.csv":sha(p/"x.csv")})))
            verified(p)
            (p/"x.csv").write_text("x\n2\n")
            with self.assertRaisesRegex(ValueError,"hash mismatch"):
                verified(p)


if __name__=="__main__":
    unittest.main()
