import unittest
from benchmarks.fan_share_replay import evaluate
from scripts.router import dispatch

class FanReplayTests(unittest.TestCase):
    def test_synthetic_schema(self):
        raw=b"season,celebrity_name,results,week1_judge1_score,week1_judge2_score\n3,A,Eliminated Week 1,7,8\n3,B,1st Place,9,9\n3,C,2nd Place,8,8\n28,D,Eliminated Week 1,9,9\n28,E,1st Place,8,8\n"
        r=evaluate(raw)
        self.assertEqual(r["feasible_weeks"],1)
        self.assertFalse(r["full_season_inventory"])
        self.assertEqual(r["weeks"][0]["season"],3)
        self.assertIn("A",r["weeks"][0]["percentage_bottom"])
    def test_bad_schema(self):
        with self.assertRaises(ValueError): evaluate(b"a,b\n1,2\n")
    def test_agent_router_nonlinear(self):
        r=dispatch(dict(kind="nonlinear",spec=dict(bounds={"x":[-2,2]},objective=[dict(coefficient=1,powers={"x":2})])))
        self.assertTrue(r["review"]["passed"])
        self.assertAlmostEqual(r["result"]["objective"],0,places=6)
