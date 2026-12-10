import unittest
from scripts.nonlinear import solve
from scripts.reasoning import check
from scripts.lunar import analyze
from scripts.fan_votes import infer

def term(c,**powers): return dict(coefficient=c,powers=powers)

class ExpansionTests(unittest.TestCase):
    def test_nonlinear(self):
        r=solve(dict(bounds={"x":[0,3],"y":[0,3]},objective=[term(1,x=2),term(1,y=2)],
                     constraints=[dict(terms=[term(1,x=1),term(1,y=1)],relation=">=",rhs=2)]))
        self.assertAlmostEqual(r["objective"],2,places=5)
        self.assertLessEqual(r["max_violation"],1e-6)
    def test_infeasible(self):
        with self.assertRaises(ValueError):
            solve(dict(bounds={"x":[0,1]},objective=[term(1,x=1)],constraints=[dict(terms=[term(1,x=1)],relation=">=",rhs=2)],starts=2))
    def test_identity_and_witness(self):
        spec=dict(variables=["x"],left=[term("1/3",x=2),term("2/3",x=2)],right=[term(1,x=2)],grid={"x":[0,1]})
        self.assertEqual(check(spec)["verdict"],"proved_identity")
        spec["right"]=[term(2,x=2)]
        self.assertEqual(check(spec)["witness"],{"x":"1"})
        spec["grid"]={"x":[0]}
        self.assertEqual(check(spec)["verdict"],"inconclusive")
    def test_lunar(self):
        r=analyze(1000,100,100,10,10,2,4,1,5,10,.9,.5,.5)
        self.assertAlmostEqual(r["nominal"]["hybrid"]["years"],5)
        self.assertAlmostEqual(r["disrupted"]["hybrid"]["years"],10)
        self.assertAlmostEqual(r["nominal"]["hybrid"]["cost"],3000)
    def test_votes(self):
        r=infer([29,28,30,30],0)
        self.assertAlmostEqual(sum(r["fan_share"]),1)
        self.assertIn(0,r["percentage_bottom"])
        self.assertTrue(any(hi-lo>.1 for lo,hi in r["identification_bounds"]))
