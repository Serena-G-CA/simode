import unittest
import numpy as np
from scripts.data_engine import evaluate,fit,predict

class DataEngineTests(unittest.TestCase):
    def test_signal(self):
        rng=np.random.default_rng(8)
        X=rng.normal(size=(100,3))
        y=3*X[:,0]-2*X[:,1]
        r=evaluate(X,y)
        self.assertLess(r["test"]["mae"],1e-9)
        self.assertEqual(r["selected"],"ols")
        self.assertIsNone(r["iid_bootstrap_ci"])
        self.assertEqual(r["test_indices"],list(range(80,100)))
    def test_no_test_selection(self):
        X=np.arange(100,dtype=float).reshape(-1,1)
        y=X[:,0].copy()
        a=evaluate(X,y)
        y[80:]+=10000
        b=evaluate(X,y)
        self.assertEqual(a["validation"],b["validation"])
        self.assertEqual(a["predictions"],b["predictions"])
    def test_missing(self):
        X=np.array([[1.],[np.nan],[3.]])
        m=fit(X,np.array([1.,2.,3.]),0.)
        self.assertAlmostEqual(predict(m,np.array([[np.nan]]))[0],2.)
    def test_iid(self):
        X=np.arange(100,dtype=float).reshape(-1,1)
        y=X[:,0].copy()
        a=evaluate(X,y,"iid",bootstrap=50)
        self.assertEqual(a,evaluate(X,y,"iid",bootstrap=50))
        self.assertEqual(len(set(a["train_indices"]+a["validation_indices"]+a["test_indices"])),100)
    def test_invalid(self):
        with self.assertRaises(ValueError):
            evaluate(np.full((40,1),np.nan),np.ones(40))
