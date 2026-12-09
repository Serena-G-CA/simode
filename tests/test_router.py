import unittest
from scripts.router import dispatch

class RouterTests(unittest.TestCase):
    def test_methods(self):
        cases=[
            ("quadratic",{"Q":[[2]],"c":[-4]}),
            ("beta_binomial",{"alpha":1,"beta":1,"successes":3,"trials":4}),
            ("monte_carlo_pi",{"samples":1000,"seed":1}),
            ("linear_ode",{"matrix":[[-1]],"initial":[1],"times":[0,1]}),
            ("ols",{"X":[[0],[1],[2]],"y":[1,3,5],"X_test":[[3]],"y_test":[7]}),
            ("topsis",{"matrix":[[1],[2]],"weights":[1],"directions":["benefit"]}),
            ("milp",{"spec":{"variables":["x"],"objective":{"x":1},"sense":"max","constraints":[{"coefficients":{"x":1},"relation":"<=","rhs":2.5}]},"integrality":[1]})
        ]
        for kind,spec in cases:
            with self.subTest(kind=kind):
                self.assertTrue(dispatch(dict(kind=kind,spec=spec))["review"]["passed"])
    def test_unknown(self):
        with self.assertRaises(ValueError):
            dispatch({"kind":"arbitrary_code","spec":{}})
