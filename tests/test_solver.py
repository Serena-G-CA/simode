import unittest
from scripts.solve import solve
class TestSolver(unittest.TestCase):
    def test_lp(self):
        r=solve({'kind':'lp','c':[-3,-2],'A_ub':[[1,1],[1,0]],'b_ub':[4,2]}); self.assertTrue(r['verified']); self.assertAlmostEqual(r['objective'],-10)
    def test_maximization(self):
        result = solve({'kind': 'lp', 'sense': 'max', 'c': [3, 2],
                        'A_ub': [[1, 1], [1, 0]], 'b_ub': [4, 2]})
        self.assertEqual(result['x'], [2, 2])
        self.assertAlmostEqual(result['objective'], 10)

    def test_infeasible(self):
        r=solve({'kind':'lp','c':[1],'A_ub':[[1]],'b_ub':[-1]}); self.assertFalse(r['success'])
    def test_ols(self):
        r=solve({'kind':'ols','X':[[0],[1],[2]],'y':[1,3,5],'X_test':[[3]],'y_test':[7]}); self.assertAlmostEqual(r['test_rmse'],0)
    def test_topsis(self):
        r=solve({'kind':'topsis','matrix':[[10,1],[1,10]],'weights':[1,1],'directions':['benefit','cost']}); self.assertEqual(r['order_zero_based'],[0,1])
    def test_invalid(self):
        with self.assertRaises(ValueError): solve({'kind':'bad'})
