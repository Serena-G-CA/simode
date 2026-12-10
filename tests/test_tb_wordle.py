import unittest
from datetime import date,timedelta
from types import SimpleNamespace
from tempfile import TemporaryDirectory
from pathlib import Path
import json
import numpy as np
from benchmarks.tb_wordle import run
from benchmarks.tb_rescore import score,summarize,feedback

class TestWordle(unittest.TestCase):
    def test_chronological_freeze(self):
        rows=[(date(2022,1,1)+timedelta(days=i),["eerie","crane","slate","array"][i%4],
               np.array([.01,.04,.15,.35,.30,.10,.05])) for i in range(100)]
        a,b,report=run(rows)
        modified=rows[:80]+[(d,w,np.roll(p,1)) for d,w,p in rows[80:]]
        aa,bb,rr=run(modified)
        self.assertEqual(a,aa)
        self.assertEqual(b,bb)
        self.assertEqual(report["selected"],rr["selected"])
        self.assertNotEqual(report["holdout"],rr["holdout"])
        self.assertAlmostEqual(sum(a["paper_targets"]["eerie_distribution_pct"]),100)

    def test_scoring_adapter(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name,value in [("selected",.8),("baseline",.3)]:
                (root/(name+".json")).write_text(json.dumps({"value":value}))
            def mock(data,config,method):
                v=data["value"]
                return {"raw_panel_score":v,"scoreable_count":1,"effective_metric_count":1,
                        "b_eval":{"reward":v-.2},"bo_eval":{"reward":v}}
            r=score(SimpleNamespace(score_artifact=mock),{},root)
            self.assertAlmostEqual(r["delta"]["b_eval"],.5)
            with self.assertRaisesRegex(ValueError,"Missing"):
                summarize({"raw_panel_score":0,"scoreable_count":0,"effective_metric_count":1,
                           "b_eval":{"reward":0},"bo_eval":{"reward":0}})

    def test_disagreeing_objectives(self):
        diag={"holdout":{"baseline":{"mean_total_variation":.14},
                         "selected":{"mean_total_variation":.11}}}
        out=feedback(diag,{"delta":{"raw_panel_score":-.25}})
        self.assertEqual(out["status"],"evaluation_disagreement")
        self.assertAlmostEqual(out["holdout_tv_gain"],.03)
        self.assertEqual(feedback(diag,{"delta":{"raw_panel_score":.2}})["status"],"both_improve")

if __name__=="__main__":
    unittest.main()
