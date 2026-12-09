import tempfile
import unittest
from pathlib import Path
from scripts.plan import propose, audit

class PlanTests(unittest.TestCase):
    def test_source_and_admin(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"brief.txt"
            p.write_text("Question 1. Forecast demand\n2. Submit a report\n3. Optimize allocation")
            plan = propose(p, [])
            self.assertEqual(len(plan["tasks"]), 2)
            self.assertEqual(len(plan["excluded"]), 1)
            self.assertEqual(plan["tasks"][0]["source"]["line"], 1)
            self.assertEqual(plan["tasks"][0]["candidates"][0]["family"], "forecast")
            self.assertFalse(audit(plan)["complete"])

    def test_dependency_cycle(self):
        with self.assertRaisesRegex(ValueError, "cycle"):
            audit({"attachments": [], "tasks": [{"id":"a","depends_on":["b"]},
                   {"id":"b","depends_on":["a"]}]})

    def test_missing_and_ready(self):
        t = dict(id="a", depends_on=[], required_fields=[dict(file="x.csv",sheet="CSV",column="y")],
                 assumptions=["Stationary sampling"], selected_method="OLS",
                 baseline="mean", validation="holdout")
        p = dict(tasks=[t], attachments=[])
        self.assertEqual(audit(p)["tasks"]["a"]["status"],"blocked")
        p["attachments"] = [dict(filename="x.csv",tables={"CSV":{"headers":["y"]}})]
        self.assertEqual(audit(p)["tasks"]["a"]["status"],"ready_to_execute")
        self.assertFalse(audit(p)["complete"])

    def test_duplicate_columns(self):
        t = dict(id="a",depends_on=[],required_fields=[dict(file="x.csv",sheet="CSV",column="y")])
        p = dict(tasks=[t],attachments=[dict(filename="x.csv",tables={"CSV":{"headers":["y","y"]}})])
        self.assertEqual(audit(p)["tasks"]["a"]["status"],"blocked")
