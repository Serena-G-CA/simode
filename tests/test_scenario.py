import unittest
from scripts.scenario import analyze

class ScenarioTests(unittest.TestCase):
    def test_dominance(self):
        r=analyze([[2,1],[1,2]],[1,1],["benefit","cost"],draws=50)
        self.assertEqual(r["order_zero_based"],[0,1])
        self.assertEqual(r["first_place_share"],[1.,0.])
    def test_ties(self):
        r=analyze([[1,1],[1,1]],[1,1],["benefit","cost"],draws=50)
        self.assertEqual(r["first_place_share"],[.5,.5])
    def test_reproducible(self):
        args=([[2,3],[3,2]],[1,2],["benefit","benefit"])
        self.assertEqual(analyze(*args,draws=50),analyze(*args,draws=50))
