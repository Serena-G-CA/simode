import json
import tempfile
import unittest
from pathlib import Path
from benchmarks.tree_sunspots import DATA,run
from scripts.pipeline import run as pipeline,audit
from scripts.contest_report import build

class BenchmarkTests(unittest.TestCase):
    def test_public_series(self):
        r=run(DATA.read_bytes())
        self.assertEqual(r["years_test"],[1954,2008])
        self.assertEqual(r["independent"]["n"],55)
        self.assertLessEqual(r["evaluated_candidates"],96)
        # Report all outcomes; do not require the new method to win.
        print("TREE_SUNSPOTS_RESULT "+json.dumps(r,sort_keys=True))
    def test_pipeline_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"data.csv").write_text("x,y\n"+"\n".join(f"{i},{i*i}" for i in range(80))+"\n")
            plan={"tasks":[{"id":"tree","kind":"experiment_tree","csv":"data.csv","target":"y","features":["x"],
                           "train":35,"validation":15,"calibration":15,"budget":20}]}
            (root/"plan.json").write_text(json.dumps(plan))
            result=pipeline(root/"plan.json",root/"run")
            self.assertEqual(result["status"],"executed")
            self.assertEqual(audit(root/"run"),result)
            outline={k:"Synthetic integration fixture." for k in ("problem","assumptions","notation","derivation","limitations","references")}
            outline["questions"]={"Regression":["tree"]}
            report=build(root/"run",outline,root/"report")
            self.assertEqual(report["status"],"draft")
            self.assertIn("selected", (root/"report"/"manuscript.tex").read_text())
