import math
import unittest
from scripts.router import dispatch
from scripts.modeling_library import retrieve
from scripts.modeling_loop import execute
from scripts.scientific_models import robust_lp, polynomial_ode


def scenario(cost, bound):
    return {"objective": {"x": cost}, "constraints": [
        {"coefficients": {"x": 1}, "relation": "<=", "rhs": bound}]}


def robust():
    return {"variables": ["x"], "sense": "max", "bounds": {"x": [0, 10]},
            "scenarios": [scenario(3, 8), scenario(2, 5)]}


def ode():
    return {"states": ["x"], "initial": [1], "times": [0, .5, 1],
            "rhs": {"x": [{"coefficient": -1, "powers": {"x": 2}}]},
            "state_bounds": {"x": [0, 1]}}


class ScientificModelTests(unittest.TestCase):
    def test_robust_max(self):
        r = dispatch({"kind": "robust_lp", "spec": robust()})
        self.assertTrue(r["review"]["passed"])
        result = r["result"]
        self.assertAlmostEqual(result["solution"]["x"], 5)
        self.assertAlmostEqual(result["objective"], 10)
        self.assertAlmostEqual(result["price_of_robustness"], 9)
        self.assertTrue(result["certificate"]["certified"])

    def test_robust_min(self):
        s = robust()
        s["sense"] = "min"
        for i, row in enumerate(s["scenarios"]):
            row["constraints"][0].update(relation=">=", rhs=2+i)
        result = robust_lp(s)
        self.assertAlmostEqual(result["solution"]["x"], 3)
        self.assertAlmostEqual(result["objective"], 9)
        self.assertAlmostEqual(result["price_of_robustness"], 3)

    def test_infeasible_robust_model(self):
        s = robust()
        s["scenarios"][1]["constraints"][0]["rhs"] = -1
        with self.assertRaisesRegex(ValueError, "no certified"):
            robust_lp(s)

    def test_analytic_nonlinear_ode(self):
        r = dispatch({"kind": "polynomial_ode", "spec": ode()})
        self.assertTrue(r["review"]["passed"])
        self.assertAlmostEqual(r["result"]["final_state"]["x"], .5, places=7)

    def test_conservation(self):
        s = {"states": ["S", "I"], "initial": [1, 0], "times": [0, .5, 1],
             "rhs": {"S": [{"coefficient": -1, "powers": {"S": 1}}],
                     "I": [{"coefficient": 1, "powers": {"S": 1}}]},
             "invariants": [{"S": 1, "I": 1}], "state_bounds": {"S": [0, 1], "I": [0, 1]}}
        r = polynomial_ode(s)
        self.assertAlmostEqual(r["final_state"]["S"], math.exp(-1), places=7)
        self.assertLess(r["invariant_drift"][0], 1e-7)
        s["invariants"] = [{"S": 1}]
        with self.assertRaisesRegex(ValueError, "conservation"):
            polynomial_ode(s)

    def test_bounds_and_unknown_variable(self):
        s = ode()
        s["state_bounds"]["x"] = [.9, 1]
        with self.assertRaisesRegex(ValueError, "bound violated"):
            polynomial_ode(s)
        s = ode()
        s["rhs"]["x"][0]["powers"] = {"unknown": 2}
        with self.assertRaises(ValueError):
            polynomial_ode(s)

    def test_ode_to_robust_dataflow(self):
        problem = {"brief": "Estimate dynamics. Allocate resources.",
                   "requirements": {"dynamics": "Estimate dynamics.", "allocate": "Allocate resources."},
                   "inputs": ["capacity"]}
        s = robust()
        s["scenarios"][1]["objective"]["x"] = {"$ref": ["dynamics", "final_state", "x"]}
        s["scenarios"][1]["constraints"][0]["rhs"] = {"$input": "capacity"}
        graph = {"tasks": [
            {"id": "dynamics", "source": "Estimate dynamics.", "kind": "polynomial_ode",
             "spec": ode(), "rationale": "Quadratic decay", "assumptions": []},
            {"id": "allocate", "source": "Allocate resources.", "kind": "robust_lp",
             "spec": s, "rationale": "Worst-case utility", "assumptions": []}]}
        result = execute(problem, graph, {"capacity": 4})
        self.assertAlmostEqual(result["results"]["allocate"]["objective"], 2, places=7)

    def test_bilingual_retrieval(self):
        cards = retrieve("鲁棒优化与不确定性")
        self.assertIn("solver:robust_lp", [c["implementation"] for c in cards])
        cards = retrieve("非线性微分方程与传染病")
        self.assertIn("solver:polynomial_ode", [c["implementation"] for c in cards])


if __name__ == "__main__":
    unittest.main()
