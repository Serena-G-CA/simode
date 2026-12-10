import json
import tempfile
import unittest
from pathlib import Path
from scripts.pipeline import run,audit
from scripts.paper import report,tex

class PipelineTests(unittest.TestCase):
    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"data.csv").write_text("x,y\n"+"\n".join(f"{i},{2*i+1}" for i in range(60)))
            p=root/"plan.json"
            p.write_text(json.dumps({"tasks":[
                {"id":"fit","kind":"regression","csv":"data.csv","target":"y","features":["x"]},
                {"id":"rank","kind":"decision","depends_on":["fit"],"spec":{"matrix":[[2,1],[1,2]],"weights":[1,1],"directions":["benefit","cost"],"draws":50}}
            ]}))
            m=run(p,root/"run")
            self.assertEqual(m["status"],"executed")
            self.assertEqual(audit(root/"run"),m)
            r=report(root/"run",root/"paper")
            self.assertEqual(r["pdf_status"],"not_requested")
            self.assertIn("Held-out MAE",(root/"paper/report.tex").read_text())
            (root/"run/fit.json").write_text("{}")
            with self.assertRaises(ValueError):
                audit(root/"run")
    def test_blocked_dependency(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); p=root/"plan.json"
            p.write_text(json.dumps({"tasks":[{"id":"a","kind":"invalid"},{"id":"b","kind":"decision","depends_on":["a"]}]}))
            self.assertEqual(run(p,root/"run")["status"],"blocked")
            self.assertEqual(audit(root/"run")["tasks"]["b"]["status"],"blocked")
    def test_escape(self):
        self.assertEqual(tex("a_b & c"),r"a\_b \& c")
