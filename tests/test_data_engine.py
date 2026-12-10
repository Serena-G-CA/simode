import unittest
import numpy as np
from scripts.data_engine import evaluate,fit,predict,read_checked
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import hashlib

class DataEngineTests(unittest.TestCase):
    def test_checked_csv(self):
        with TemporaryDirectory() as d:
            path=Path(d)/"data.csv"
            path.write_text("x,y\n1,2\n3,4\n")
            expected=hashlib.sha256(path.read_bytes()).hexdigest()
            x,y,h=read_checked(path,"y",["x"],expected)
            self.assertEqual(h,expected)
            np.testing.assert_array_equal(x,[[1],[3]])
            np.testing.assert_array_equal(y,[2,4])
            with self.assertRaisesRegex(ValueError,"since preflight"):
                read_checked(path,"y",["x"],"wrong")
            def mutate(*args):
                path.write_text("x,y\n1,9\n")
                return x,y
            with patch("scripts.data_engine.read_csv",side_effect=mutate):
                with self.assertRaisesRegex(ValueError,"during read"):
                    read_checked(path,"y",["x"],expected)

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
