"""M2c tests: independently check elementary statistical calculations."""
import math
import unittest

from comparative_stats import (chisq_sf, wald, differences, independent_equal,
                               covariance, contrast, scalar_ratio, components, holm)


class ComparativeTests(unittest.TestCase):
    def test_chisquare(self):
        self.assertAlmostEqual(chisq_sf(3.841458820694124,1),.05,places=12)
        self.assertAlmostEqual(chisq_sf(5.991464547107979,2),.05,places=12)
        self.assertAlmostEqual(chisq_sf(7.814727903251179,3),.05,places=12)
        self.assertAlmostEqual(chisq_sf(88.379418901449,69),.0578,delta=.015)
        self.assertEqual(chisq_sf(0,23),1)

    def test_wald_correlated(self):
        # inverse of [[2,1],[1,2]] is [[2,-1],[-1,2]]/3
        stat,df,p=wald([1.,2.],[[2.,1.],[1.,2.]])
        self.assertAlmostEqual(stat,2.)
        self.assertEqual(df,2)
        self.assertAlmostEqual(p,math.exp(-1))
        with self.assertRaisesRegex(ValueError,"Singular"):
            wald([1.,2.],[[1.,1.],[1.,1.]])

    def test_ratio_clustered_not_binomial(self):
        # Four events in two games; all successes in game one.
        result=scalar_ratio([(2,2),(0,2)],lambda g:g[0],lambda g:g[1])
        self.assertAlmostEqual(result[0],.5)
        self.assertAlmostEqual(result[1],.5)

    def test_components_and_weights(self):
        # 24 identical states; perfect correlation across each game's states.
        games=[[[2,2] for _ in range(24)],[[2,0] for _ in range(24)]]
        p,u,_,_=components(games,1,0)
        cov=covariance(u)
        self.assertEqual(p,[.5]*24)
        self.assertAlmostEqual(cov[0][1],.25)
        est,se,_,_=contrast(p,cov,[1/24]*24)
        self.assertAlmostEqual(est,.5)
        self.assertAlmostEqual(se,.5)

    def test_difference_covariance(self):
        v,c=differences([.1,.2,.3],[[1.,0.,0.],[0.,2.,0.],[0.,0.,3.]])
        self.assertAlmostEqual(v[0],.1)
        self.assertAlmostEqual(v[1],.2)
        self.assertEqual(c,[[3.,1.],[1.,4.]])

    def test_independent_season_equality(self):
        stat,df,p=independent_equal([[0.],[1.],[2.]],[[[1.]],[[1.]],[[1.]]])
        self.assertAlmostEqual(stat,2.)
        self.assertEqual(df,2)
        self.assertAlmostEqual(p,math.exp(-1))

    def test_holm(self):
        self.assertEqual(holm([.03,.01,.04]),[.06,.03,.06])
        self.assertEqual(holm([.7,.8,1.]),[1.,1.,1.])


if __name__=="__main__":
    unittest.main()
