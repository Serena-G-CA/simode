import unittest
import numpy as np
from scripts.adaptive import search,calibrated_results

class AdaptiveTests(unittest.TestCase):
    def setUp(self):
        rng=np.random.default_rng(7)
        self.x=rng.normal(size=(200,2))
        self.y=3*self.x[:,0]*self.x[:,1]+.1*rng.normal(size=200)
    def test_shared_interval(self):
        r=calibrated_results(np.array([0.,0.,0.]),np.array([1.,2.,3.]),
                             np.array([5.,6.]),np.array([4.,8.]),np.array([4.,4.]),.5)
        self.assertEqual(r["interval_radius"],2.)
        self.assertEqual(r["test_mae"],1.5)
        self.assertEqual(r["baseline_mae"],2.)
        self.assertEqual(r["observed_coverage"],1.)
        self.assertEqual(r["lower"],[3.,4.])
        self.assertEqual(r["upper"],[7.,8.])

    def test_interaction_and_interval(self):
        r=search(self.x,self.y,100,30,30)
        self.assertEqual(r["selected"],"interaction")
        self.assertLess(r["test_mae"],r["baseline_mae"])
        self.assertEqual(len(r["lower"]),40)
        self.assertTrue(np.all(np.array(r["lower"])<=r["upper"]))
    def test_test_isolation(self):
        a=search(self.x,self.y,100,30,30)
        y=self.y.copy(); y[160:]+=1000
        b=search(self.x,y,100,30,30)
        for key in ("selected","validation","predictions","interval_radius"):
            self.assertEqual(a[key],b[key])
    def test_calibration_isolation(self):
        a=search(self.x,self.y,100,30,30)
        y=self.y.copy(); y[130:160]+=100
        b=search(self.x,y,100,30,30)
        self.assertEqual(a["predictions"],b["predictions"])
        self.assertEqual(a["validation"],b["validation"])
        self.assertGreater(b["interval_radius"],a["interval_radius"])
    def test_missing_and_iid(self):
        self.x[::8,0]=np.nan
        r=search(self.x,self.y,100,30,30,mode="iid")
        indices=sum(r["split_indices"].values(),[])
        self.assertEqual(len(set(indices)),200)
        self.assertTrue(np.isfinite(r["test_mae"]))
    def test_insufficient_calibration(self):
        with self.assertRaises(ValueError):
            search(self.x,self.y,100,30,2)
