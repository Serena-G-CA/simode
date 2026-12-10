import copy
import tempfile
import unittest
from pathlib import Path

from scripts.formulation import compile_model, review_candidate, run

BRIEF = "Minimize squared distance. Distance is bounded between 0 and 4 meters."
SOURCE = dict(kind="source", text="Minimize squared distance.")
ASSUME = dict(kind="assumption", text="Target position is 2 meters.")

def term(c, powers, dimension, evidence=SOURCE):
    return dict(coefficient=c, powers=powers, coefficient_dimension=dimension, evidence=evidence)

def model():
    return dict(variables={"x": dict(dimension={"L":1}, bounds=[0,4],
                                    evidence=dict(kind="source", text="Distance is bounded between 0 and 4 meters."))},
                objective=dict(sense="min", dimension={"L":2}, evidence=SOURCE,
                               terms=[term("1", {"x":2}, {}), term("-4", {"x":1}, {"L":1}, ASSUME),
                                      term("4", {}, {"L":2}, ASSUME)]),
                constraints=[])

class FormulationTests(unittest.TestCase):
    def test_exact_derivatives_and_solution(self):
        c = compile_model(BRIEF, model())
        self.assertEqual(c["exact_hessian"]["x"]["x"], [dict(coefficient="2", powers={})])
        self.assertEqual(c["gradient_dimensions"]["x"], {"L":1})
        self.assertEqual(c["assumptions"], 2)
        self.assertAlmostEqual(review_candidate(BRIEF, model())["numerical"]["variables"]["x"], 2, places=5)

    def test_reject_units_and_fake_quotes(self):
        m = model()
        m["objective"]["terms"][1]["coefficient_dimension"] = {}
        with self.assertRaisesRegex(ValueError, "Dimension mismatch"):
            compile_model(BRIEF, m)
        m = model()
        m["objective"]["evidence"] = dict(kind="source", text="not present")
        with self.assertRaisesRegex(ValueError, "Source quote"):
            compile_model(BRIEF, m)

    def test_structural_repair(self):
        bad = model()
        bad["objective"]["terms"][1]["coefficient_dimension"] = {}
        calls = []
        def proposer(instruction, payload):
            calls.append(copy.deepcopy(payload))
            return bad if len(calls)==1 else model()
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)/"trace"
            result = run(BRIEF, proposer, out, attempts=2)
            self.assertEqual(result["status"], "checked_local_candidate")
            self.assertIn("Dimension mismatch", calls[1]["previous"]["diagnostic"])
            self.assertTrue((out/"01.json").is_file())
            self.assertTrue((out/"02.json").is_file())

    def test_unsupported(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(run(BRIEF, lambda *args: {"unsupported":True}, Path(d)/"trace")["status"], "unsupported")
