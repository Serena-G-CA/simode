import unittest
from benchmarks.stars import evaluate
from examples.mcm2026_a import simulate

class Contest2026Tests(unittest.TestCase):
    def test_battery(self):
        self.assertAlmostEqual(simulate(15,3),5)
        self.assertAlmostEqual(simulate(15,6),2.5)
    def test_stars(self):
        raw=b"season,celebrity_name,results,week1_judge1_score\n1,A,Eliminated Week 1,3\n1,B,1st Place,9\n30,C,Eliminated Week 1,4\n30,D,1st Place,8\n"
        r=evaluate(raw,(30,))
        self.assertEqual(r["eligible_weeks"],1)
        self.assertEqual(r["expected_top1_accuracy"],1)
        self.assertEqual(r["uniform_baseline"],.5)

    def test_nonfinite_battery(self):
        for value in (float("inf"),float("nan"),0,-1):
            with self.assertRaises(ValueError): simulate(value,3)

    def test_malformed_csv(self):
        raw=b"season,celebrity_name,results,week1_judge1_score\n30,A,Eliminated Week 1\n"
        with self.assertRaises(ValueError): evaluate(raw,(30,))

    def test_missing_season(self):
        raw=b"season,celebrity_name,results,week1_judge1_score\n1,A,Eliminated Week 1,3\n30,B,1st Place,9\n"
        with self.assertRaises(ValueError): evaluate(raw,(30,31))

    def test_catalog_paths(self):
        import json
        import tempfile
        from pathlib import Path
        from benchmarks.suite import prepare_suite
        catalog=json.loads((Path(__file__).resolve().parents[1]/"benchmarks/contest_manifest.json").read_text())
        with tempfile.TemporaryDirectory() as tmp:
            result=prepare_suite(catalog,Path(tmp))
            self.assertEqual(len(result["cases"]),6)
            self.assertTrue(all(c["status"]=="missing_inputs" for c in result["cases"]))
            with self.assertRaises(ValueError):
                prepare_suite({"cases":[{"id":"bad","brief":"../outside.pdf"}]},Path(tmp))
