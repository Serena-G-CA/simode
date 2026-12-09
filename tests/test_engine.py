import json
import unittest
from pathlib import Path
from scripts.engine import run, review, compile_model
from benchmarks.engine import evaluate

CASES=json.loads((Path(__file__).resolve().parents[1]/"benchmarks/fixtures/lp.json").read_text())

class EngineTests(unittest.TestCase):
    def test_fixtures(self):
        report=evaluate(CASES)
        self.assertEqual(report["passed"],report["total"])
    def test_tampered_objective(self):
        spec=CASES[0]["spec"]
        result=run(spec)["result"]
        result["objective"]+=1
        self.assertFalse(review(spec,result)["passed"])
    def test_tampered_constraint(self):
        spec=CASES[0]["spec"]
        result=dict(success=True,x=[4,4],objective=20)
        self.assertFalse(review(spec,result)["passed"])
    def test_unknown_variable(self):
        spec=dict(CASES[0]["spec"],objective={"z":1})
        with self.assertRaises(ValueError):
            compile_model(spec)
