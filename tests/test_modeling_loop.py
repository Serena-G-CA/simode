import copy
import json
import tempfile
import unittest
from pathlib import Path

from scripts.modeling_loop import digest, run, execute, validate_cases


PROBLEM = {
    "brief": "Estimate a posterior probability. Allocate a resource using the estimated probability.",
    "requirements": {"estimate": "Estimate a posterior probability.",
                     "allocate": "Allocate a resource using the estimated probability."},
    "inputs": ["successes", "trials", "capacity"],
}


def graph(alpha=1, linked=True):
    return {"tasks": [
        {"id": "estimate", "source": PROBLEM["requirements"]["estimate"],
         "kind": "beta_binomial", "rationale": "Conjugate posterior", "assumptions": ["Exchangeable trials"],
         "spec": {"alpha": alpha, "beta": 1, "successes": {"$input": "successes"},
                  "trials": {"$input": "trials"}}},
        {"id": "allocate", "source": PROBLEM["requirements"]["allocate"], "kind": "lp",
         "rationale": "Expected utility", "assumptions": ["Divisible resource"],
         "spec": {"variables": ["x"], "sense": "max",
                  "objective": {"x": {"$ref": ["estimate", "mean"]} if linked else 0.5},
                  "constraints": [{"coefficients": {"x": 1}, "relation": "<=",
                                   "rhs": {"$input": "capacity"}}]}}
    ]}


def case(s, n, cap):
    p = (1+s)/(2+n)
    return {"inputs": {"successes": s, "trials": n, "capacity": cap}, "checks": [
        {"task": "estimate", "path": ["mean"], "expected": p, "atol": 1e-8, "rtol": 0},
        {"task": "allocate", "path": ["objective"], "expected": cap*p, "atol": 1e-8, "rtol": 0}
    ]}


class DiscoveryTests(unittest.TestCase):
    def test_cross_task_dataflow(self):
        actual = execute(PROBLEM, graph(), case(2, 3, 10)["inputs"])
        self.assertAlmostEqual(actual["results"]["allocate"]["objective"], 6)
        self.assertTrue(actual["reviews"]["allocate"]["review"]["passed"])

    def test_no_future_references_and_missing_tasks(self):
        broken = graph()
        broken["tasks"].reverse()
        with self.assertRaises(ValueError):
            execute(PROBLEM, broken, case(2, 3, 10)["inputs"])
        broken = graph()
        broken["tasks"].pop()
        with self.assertRaises(ValueError):
            execute(PROBLEM, broken, case(2, 3, 10)["inputs"])

    def test_frozen_selection_and_baseline_delta(self):
        baseline = graph(linked=False)
        invalid = graph()
        invalid["tasks"][0]["source"] = "Invented"
        candidates = iter([invalid, graph(), graph(2), graph()])
        payloads = []
        def propose(instruction, data):
            payloads.append(copy.deepcopy(data))
            return next(candidates)
        v = [case(2, 3, 10), case(1, 6, 8)]
        h = [case(7, 8, 13)]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "run"
            result = run(PROBLEM, v, h, baseline, propose, out, 4)
            self.assertEqual(result["selected"], 2)
            self.assertEqual(result["holdout_score"], 1)
            self.assertEqual(result["baseline_holdout_score"], .5)
            self.assertEqual(result["holdout_delta"], .5)
            self.assertTrue(result["all_checks_passed"])
            frozen = json.loads((out / "frozen.json").read_text())
            self.assertEqual(frozen["graph_sha256"], digest(graph()))
            repair = json.loads((out / "003.json").read_text())
            self.assertEqual(repair["action"], "repair")
            self.assertEqual(repair["parent"], 1)
            self.assertNotIn("checks", str(payloads))
            self.assertNotIn("expected", str(payloads).lower().replace("expected utility", ""))
            self.assertNotIn("holdout_sha256", str(payloads))

    def test_no_test_reuse(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "run"
            with self.assertRaisesRegex(ValueError, "overlap"):
                run(PROBLEM, [case(1, 2, 4)], [case(1, 2, 4)], graph(), lambda *_: graph(), out, 2)
            self.assertFalse(out.exists())

    def test_external_check_for_each_task(self):
        v = case(1, 2, 4)
        v["checks"].pop()
        with self.assertRaisesRegex(ValueError, "Every subtask"):
            validate_cases(PROBLEM, [v])

    def test_forward_reference_is_blocked(self):
        broken = graph()
        broken["tasks"][0]["spec"]["alpha"] = {"$ref": ["allocate", "objective"]}
        with self.assertRaisesRegex(ValueError, "earlier verified"):
            execute(PROBLEM, broken, case(2, 3, 10)["inputs"])

    def test_public_contract_rejects_extra_fields(self):
        problem = dict(PROBLEM, oracle={"answer": 123})
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "Public problem"):
                run(problem, [case(1, 2, 4)], [case(2, 3, 5)], graph(),
                    lambda *_: graph(), Path(tmp) / "run", 2)

    def test_structural_repair_feedback_and_callback_isolation(self):
        broken = graph()
        broken["tasks"][0]["spec"]["alpha"] = {"$ref": ["allocate", "objective"]}
        candidates = iter([broken, graph(2), graph()])
        seen = []
        def propose(instruction, data):
            seen.append(copy.deepcopy(data))
            data["problem"]["brief"] = "mutated"
            return next(candidates)
        with tempfile.TemporaryDirectory() as tmp:
            result = run(PROBLEM, [case(2, 3, 10)], [case(7, 8, 13)], graph(linked=False),
                         propose, Path(tmp) / "run", 3)
            self.assertEqual(result["selected"], 3)
            self.assertEqual(seen[2]["parent"]["diagnostic"],
                             [{"stage": "dataflow", "task": "estimate", "type": "TaskFailure"}])
            self.assertEqual(seen[2]["problem"]["brief"], PROBLEM["brief"])


if __name__ == "__main__":
    unittest.main()
