import tempfile
import unittest
from pathlib import Path
from scripts.runtime import arena
from scripts.extended import solve_extended
from benchmarks.suite import prepare_suite

SPEC={"variables":["x"],"objective":{"x":1},"sense":"max","constraints":[{"coefficients":{"x":1},"relation":"<=","rhs":2.5}]}

class RuntimeTests(unittest.TestCase):
    def test_repair(self):
        calls=[]
        def builder(*args):
            calls.append(1)
            self.assertIn("method_cards",args[1])
            self.assertTrue(any(c["implementation"]=="lp_certificate" for c in args[1]["method_cards"]))
            return {"spec":SPEC if len(calls)>1 else dict(SPEC,objective={"bad":1})}
        def reviewer(instruction,data):
            return {"approved":data["numerical"]["review"]["passed"],"findings":[]}
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"run"
            r=arena("linear programming: maximize x subject to x <= 2.5",{"builder":builder,"math":reviewer,"stats":reviewer},out)
            self.assertEqual(r["attempts"],2)
            self.assertEqual(r["status"],"candidate_reviewed")
            self.assertTrue((out/"01-numerical.json").exists())
    def test_milp(self):
        r=solve_extended({"kind":"milp","spec":SPEC,"integrality":[1]})
        self.assertTrue(r["verified"])
        self.assertAlmostEqual(r["objective"],2)
    def test_other_solvers(self):
        self.assertAlmostEqual(solve_extended(dict(kind="beta_binomial",alpha=1,beta=1,successes=3,trials=4))["mean"],2/3)
        self.assertAlmostEqual(solve_extended(dict(kind="quadratic",Q=[[2]],c=[-4]))["x"][0],2)
        self.assertAlmostEqual(solve_extended(dict(kind="linear_ode",matrix=[[-1]],initial=[1],times=[0,1]))["solution"][-1][0],0.36787944,places=6)
        p=dict(kind="monte_carlo_pi",samples=1000,seed=1)
        self.assertEqual(solve_extended(p),solve_extended(p))
    def test_missing_benchmark(self):
        with tempfile.TemporaryDirectory() as d:
            r=prepare_suite({"cases":[{"id":"C","brief":"missing.pdf"}]},Path(d))
            self.assertEqual(r["cases"][0]["status"],"missing_inputs")
