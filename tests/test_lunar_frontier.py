import unittest
from scripts.lunar import analyze
class FrontierTests(unittest.TestCase):
    def test_capacity_and_tradeoff(self):
        r=analyze(1000,100,100,10,10,2,4,8,1,10,.9,.5,.5)
        rows=r["deadline_frontier"]
        self.assertEqual(len(rows),14)
        for q in rows:
            self.assertAlmostEqual(q["elevator_tonnes"]+q["rocket_tonnes"],1000)
            self.assertLessEqual(q["elevator_tonnes"],50*q["deadline_years"]+1e-7)
            self.assertLessEqual(q["rocket_tonnes"],50*q["deadline_years"]+1e-7)
        self.assertLess(rows[-2]["cost"],rows[0]["cost"])
        self.assertLess(rows[-1]["emissions"],rows[1]["emissions"])
