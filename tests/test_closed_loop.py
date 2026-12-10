import json
import tempfile
import unittest
from pathlib import Path
from scripts.certificate import certify
from scripts.pipeline import run,audit
from scripts.contest_report import build

ROOT=Path(__file__).resolve().parents[1]
class ClosedLoopTests(unittest.TestCase):
    def test_certificate(self):
        spec=json.loads((ROOT/"examples/closed_loop.json").read_text())["tasks"][1]["spec"]
        result=certify(spec)
        self.assertTrue(result["certified"])
        self.assertAlmostEqual(result["objective"],10)
        spec["constraints"].append(dict(coefficients={"x":1},relation=">=",rhs=5))
        self.assertFalse(certify(spec)["certified"])
    def test_delivery(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            m=run(ROOT/"examples/closed_loop.json",root/"run")
            self.assertEqual(m["status"],"executed")
            self.assertEqual(audit(root/"run"),m)
            outline=json.loads((ROOT/"examples/closed_loop_outline.json").read_text())
            result=build(root/"run",outline,root/"paper")
            self.assertEqual(result["status"],"draft")
            self.assertIn("duality", (root/"paper/manuscript.tex").read_text())
