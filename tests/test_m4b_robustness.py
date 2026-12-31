import unittest
from robustness_stats import decode, validate_half, decomposition, series_blocks, re_model, clustered_contrast, TERMINAL


def row(o="0",b1="",b2="",b3="",code="18",pa="T",hit="0",sh="F",
        outs="0",ball="G",nerr="1",eid="1",end="1",runs="0",later="1"):
    return ["BAL202304010","NYA","1","0",o,b1,b2,b3,code,pa,hit,sh,outs,ball,
            "F",nerr,"6","0","0",eid,"BAL","BAL",end,runs,later]


class RobustnessTests(unittest.TestCase):
    def test_decode_and_terminal(self):
        p=decode(row())
        self.assertEqual(p[4:12],(0,1,0,1,1,"ground",True,True))
        p=decode(row(o="2",outs="1",code="2",nerr="0",end="7",later="0"))
        self.assertEqual(p[5],TERMINAL)
        self.assertEqual(p[12],"ground")

    def test_runner_only_and_unknown(self):
        p=decode(row(code="6",pa="F",ball="",nerr="0"))
        self.assertEqual(p[9],"runner_only")
        self.assertFalse(p[11])
        p=decode(row(code="18",ball=""))
        self.assertEqual(p[9],"contact_unknown")

    def test_suffix_and_state(self):
        a=decode(row(later="1"))
        b=decode(row(b1="runner",outs="3",code="2",nerr="0",eid="2",end="0",runs="1",later="0"))
        self.assertTrue(validate_half([a,b]))
        with self.assertRaisesRegex(ValueError,"Later-run"):
            validate_half([decode(row(later="0")),b])
        with self.assertRaisesRegex(ValueError,"state mismatch"):
            validate_half([a,decode(row(b2="runner",outs="3",eid="2",runs="1",later="0"))])

    def test_decomposition_and_exclusive_support(self):
        a={"x":(10,1),"y":(10,2)}
        b={"x":(20,4),"z":(20,6)}
        d,rs=decomposition(a,b)
        self.assertAlmostEqual(d,.10)
        self.assertAlmostEqual(sum(sum(r[-3:]) for r in rs),d)
        self.assertAlmostEqual(sum(r[-1] for r in rs),.05)
        self.assertAlmostEqual(sum(r[-2] for r in rs),.05)

    def test_series_doubleheader_and_gap(self):
        meta={g:("BAL","NYA","BAL12") for g in
              ("BAL202304011","BAL202304012","BAL202304020","BAL202304040")}
        b=series_blocks(meta)
        self.assertEqual(b["BAL202304011"],b["BAL202304012"])
        self.assertEqual(b["BAL202304012"],b["BAL202304020"])
        self.assertNotEqual(b["BAL202304020"],b["BAL202304040"])

    def test_re_bellman(self):
        es={(s,TERMINAL,0):(2,4,0) for s in range(24)}
        fs={s:(2,4) for s in range(24)}
        re,fitted,residual=re_model(es,fs)
        self.assertEqual(re[0],2)
        self.assertEqual(re[TERMINAL],0)
        self.assertEqual(fitted[0],2)
        self.assertEqual(residual[0],0)
        fs[0]=(2,5)
        with self.assertRaisesRegex(ValueError,"Suffix"):
            re_model(es,fs)

    def test_non_markov_observed_expectancy(self):
        es={(s,TERMINAL,0):(2,4,0) for s in range(1,24)}
        es[0,1,0]=(1,0,1)
        fs={s:(2,4) for s in range(1,24)}
        fs[0]=(1,1)
        re,fitted,residual=re_model(es,fs)
        self.assertEqual(re[0],1)
        self.assertEqual(fitted[0],2)
        self.assertEqual(residual[0],1)

    def test_cluster_contrast(self):
        counts={"BAL202304010":[10,1,10,2],"NYA202304020":[10,2,10,1],
                "BOS202304030":[10,1,10,3]}
        meta={"BAL202304010":("BAL","NYA","BAL12"),
              "NYA202304020":("NYA","BOS","NYC21"),
              "BOS202304030":("BOS","BAL","BOS07")}
        rs,leave=clustered_contrast(counts,meta)
        self.assertAlmostEqual(rs[0][2],2/30)
        self.assertAlmostEqual(rs[0][3],rs[1][3])
        self.assertEqual(len(leave),3)


if __name__=="__main__":
    unittest.main()
