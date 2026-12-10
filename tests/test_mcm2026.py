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
