import unittest
import numpy as np
from scripts.experiment import experiment

class ExperimentTests(unittest.TestCase):
    def setUp(self):
        rng=np.random.default_rng(12)
        self.X=rng.normal(size=(100,2))
        self.y=4*self.X[:,0]*self.X[:,1]
    def test_repair(self):
        calls=[]
        def proposer(instruction,payload):
            calls.append(payload)
            if len(calls)==1: return {"family":"invalid","parameter":1}
            if len(calls)==2: return {"family":"linear","parameter":0}
            return {"family":"interaction","parameter":.01}
        r=experiment(self.X,self.y,50,20,15,3,proposer=proposer)
        self.assertEqual(r["selected"],"interaction")
        self.assertEqual(r["attempts"][0]["status"],"rejected")
        self.assertEqual(len(calls),3)
        self.assertEqual(calls[1]["history"][0]["status"],"rejected")
        self.assertLess(r["test_mae"],r["baseline_mae"])
    def test_test_isolation(self):
        a=experiment(self.X,self.y,50,20,15)
        y=self.y.copy(); y[85:]+=1000
        b=experiment(self.X,y,50,20,15)
        for key in ("selected","attempts","predictions","interval_radius"):
            self.assertEqual(a[key],b[key])
    def test_failed_proposal(self):
        def proposer(*args): raise TimeoutError()
        r=experiment(self.X,self.y,50,20,15,2,proposer=proposer)
        self.assertEqual(r["selected"],"mean")
        self.assertEqual(r["evaluated_candidates"],0)
        self.assertEqual(len(r["attempts"]),2)
    def test_duplicate(self):
        r=experiment(self.X,self.y,50,20,15,2,proposer=lambda *_:{"family":"linear","parameter":0})
        self.assertEqual(r["attempts"][1]["status"],"rejected")
