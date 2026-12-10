import unittest
import numpy as np
from scripts.model_search import search

class SearchTests(unittest.TestCase):
    def test_quadratic(self):
        x=np.linspace(-2,2,100)[:,None]; y=x[:,0]**2
        r=search(x,y,60,20)
        self.assertEqual(r["selected"],"quadratic")
        self.assertLess(r["test_mae"],r["baseline_mae"])
    def test_no_test_selection(self):
        x=np.arange(40.)[:,None]; y=x[:,0].copy()
        a=search(x,y,24,8); y[32:]+=1000
        b=search(x,y,24,8)
        self.assertEqual(a["validation"],b["validation"])
        self.assertEqual(a["predictions"],b["predictions"])
    def test_invalid(self):
        with self.assertRaises(ValueError): search([[1],[2]],[1,2],2,2)
