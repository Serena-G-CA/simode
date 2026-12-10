import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts import pipeline
from scripts.battery import simulate,analyze

class RecoveryBatteryTests(unittest.TestCase):
    def test_piecewise(self):
        r=simulate(10,[{"hours":2,"power_w":2},{"hours":4,"power_w":3}])
        self.assertAlmostEqual(r["time_to_empty_hours"],4)
        self.assertAlmostEqual(r["energy_used_wh"],10)
        self.assertEqual(r["remaining_soc"],0)
    def test_censored_and_health(self):
        r=simulate(10,[{"hours":1,"power_w":2}],health=.8)
        self.assertIsNone(r["time_to_empty_hours"])
        self.assertAlmostEqual(r["remaining_soc"],.75)
        self.assertEqual(len(analyze(10,[{"hours":1,"power_w":2}])["sensitivity"]),7)
    def test_resume(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); p=root/"plan.json"; out=root/"run"
            task=dict(kind="battery",spec=dict(capacity_wh=10,segments=[dict(hours=2,power_w=5)]))
            p.write_text(json.dumps({"tasks":[dict(task,id="a"),dict(task,id="b")]}))
            original=pipeline.battery_analyze
            count=[]
            def interrupt(**kwargs):
                count.append(1)
                if len(count)==2: raise KeyboardInterrupt()
                return original(**kwargs)
            with patch.object(pipeline,"battery_analyze",side_effect=interrupt):
                with self.assertRaises(KeyboardInterrupt): pipeline.run(p,out)
            with patch.object(pipeline,"battery_analyze",wraps=original) as mocked:
                m=pipeline.run(p,out,resume=True)
                self.assertEqual(mocked.call_count,1)
            self.assertEqual(m,pipeline.audit(out))
            self.assertEqual(m,pipeline.run(p,out,resume=True))
    def test_changed_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); p=root/"plan.json"; out=root/"run"
            csv=root/"data.csv"; csv.write_text("x,y\n"+"\n".join(f"{i},{i}" for i in range(30)))
            p.write_text(json.dumps({"tasks":[dict(id="a",kind="regression",csv="data.csv",target="y",features=["x"])]}))
            pipeline.run(p,out)
            csv.write_text("x,y\n1,2")
            with self.assertRaisesRegex(ValueError,"Inputs changed"): pipeline.run(p,out,resume=True)
    def test_path_escape(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); p=root/"plan.json"
            p.write_text(json.dumps({"tasks":[dict(id="a",kind="regression",csv="../data.csv")]}))
            with self.assertRaisesRegex(ValueError,"escapes"): pipeline.run(p,root/"run")
            self.assertFalse((root/"run").exists())
