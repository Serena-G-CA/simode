import unittest
import numpy as np
from scripts.symbolic_search import search
from scripts.pareto import biobjective,frontier

class TestDiscovery(unittest.TestCase):
    def test_symbolic_square_and_freeze(self):
        x=np.linspace(-2,2,90).reshape(-1,1)
        y=2+3*x[:,0]**2
        a=search(x,y,45,20,budget=96)
        self.assertLess(a["test_mae"],1e-9)
        changed=y.copy()
        changed[65:]+=5
        b=search(x,changed,45,20,budget=96)
        self.assertEqual(a["selected"],b["selected"])
        self.assertEqual(a["frontier"],b["frontier"])
        self.assertAlmostEqual(b["test_mae"],5)

    def test_nested_formula(self):
        x=np.linspace(.1,2,100).reshape(-1,1)
        y=1+2*np.sin(x[:,0]**2)
        a=search(x,y,50,25,budget=512,beam=12)
        self.assertLess(a["test_mae"],1e-8)

    def test_dominance(self):
        self.assertEqual(frontier([{"a":1,"b":2},{"a":2,"b":1},{"a":2,"b":3}],("a","b")),
                         [{"a":1,"b":2},{"a":2,"b":1}])

    def test_tradeoff(self):
        spec={"variables":["x","y"],"bounds":{"x":[0,10],"y":[0,10]},
              "constraints":[{"coefficients":{"x":1,"y":1},"relation":"=","rhs":10}],
              "objectives":[{"sense":"min","coefficients":{"x":1}},
                            {"sense":"min","coefficients":{"y":1}}],"steps":5}
        r=biobjective(spec)
        self.assertEqual(len(r["frontier"]),5)
        for p in r["frontier"]:
            self.assertAlmostEqual(sum(p["objectives"]),10)
            self.assertTrue(p["secondary_certificate"]["certified"])

    def test_mixed_objective_directions(self):
        spec={"variables":["x"],"bounds":{"x":[0,10]},
              "constraints":[{"coefficients":{"x":1},"relation":"<=","rhs":10}],
              "objectives":[{"sense":"min","coefficients":{"x":1}},
                            {"sense":"max","coefficients":{"x":1}}],"steps":3}
        r=biobjective(spec)
        self.assertEqual([p["objectives"] for p in r["frontier"]],[[0,0],[5,5],[10,10]])

if __name__=="__main__":
    unittest.main()
