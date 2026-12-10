import unittest
import numpy as np
from scripts.experiment_tree import search,normalize
from scripts.modeling_library import retrieve,ROWS
from benchmarks.heldout import score

class TreeTests(unittest.TestCase):
    def setUp(self):
        rng=np.random.default_rng(16)
        self.X=rng.normal(size=(160,2))
        self.y=2*self.X[:,0]+3*self.X[:,1]**2
    def test_composition(self):
        r=search(self.X,self.y,70,30,30,budget=64)
        self.assertLess(r["test_mae"],r["baseline_mae"]*.15)
        self.assertGreaterEqual(len(r["selected_terms"]),2)
        self.assertTrue(any(n["parent"] not in (None,0) for n in r["nodes"]))
        self.assertLessEqual(r["evaluated_candidates"],64)
    def test_test_sealed(self):
        a=search(self.X,self.y,70,30,30,budget=30)
        y=self.y.copy(); y[100:]+=900
        b=search(self.X,y,70,30,30,budget=30)
        self.assertEqual(a["nodes"],b["nodes"])
        self.assertEqual(a["selected_terms"],b["selected_terms"])
        self.assertEqual(a["predictions"],b["predictions"])
    def test_proposal_rejection_and_mutation(self):
        proposals=iter([{"parent":0,"terms":[["exec",0]]},
                        {"parent":0,"terms":[["linear",0]]},
                        {"parent":1,"terms":[["linear",0],["square",1]]},
                        {"parent":2,"terms":[["linear",0],["square",1],["linear",1]]}])
        def propose(instruction,payload):
            self.assertNotIn("actual",payload)
            self.assertNotIn("test_mae",payload)
            return next(proposals)
        r=search(self.X,self.y,70,30,30,budget=4,proposer=propose)
        self.assertEqual(r["attempts"][0]["status"],"rejected")
        self.assertEqual(r["nodes"][2]["parent"],1)
        self.assertEqual(r["nodes"][3]["parent"],2)
        self.assertLess(r["test_mae"],.02)
    def test_invalid(self):
        for terms in [[["product",0,0]],[["linear",True]],[["linear",8]],[["square",0],["square",0]]]:
            with self.assertRaises(ValueError): normalize(terms,2)
    def test_retrieval(self):
        self.assertEqual(len(ROWS),30)
        self.assertEqual(retrieve("integer scheduling binary assignment")[0]["name"],"Mixed-integer programming")
        self.assertEqual(retrieve("zxqv"),[])
        self.assertIsNone(next(r for r in retrieve("survival censoring hazard") if r["name"]=="Survival analysis")["implementation"])
    def test_evaluator(self):
        key=b"id,actual\nA,2\nB,4\n"
        result=score(key,{"A":b"id,prediction\nB,5\nA,1\n"})
        self.assertEqual(result["scores"]["A"]["mae"],1)
        with self.assertRaises(ValueError): score(key,{"B":b"id,prediction\nA,1\nA,2\n"})
        with self.assertRaises(ValueError): score(key,{"B":b"id,prediction\nA,1\n"})

    def test_wide_linear_path_and_budget(self):
        rng=np.random.default_rng(502)
        X=rng.normal(size=(220,12))
        y=X@np.arange(1,13)
        r=search(X,y,100,40,40,budget=48)
        self.assertTrue(any(len(n["terms"])==12 and all(t[0]=="linear" for t in n["terms"]) for n in r["nodes"]))
        self.assertLess(r["test_mae"],.02)
        self.assertLessEqual(r["budget_used"],48)
        self.assertEqual(r["budget_used"],r["evaluated_candidates"]+r["failed_candidates"]+r["rejected_proposals"])
        self.assertEqual(r["policy"],"balanced_v2")

    def test_legacy_policy_and_new_policy(self):
        a=search(self.X,self.y,70,30,30,budget=16,policy="legacy_v1")
        self.assertEqual(a["policy"],"legacy_v1")
        with self.assertRaises(ValueError):
            search(self.X,self.y,70,30,30,policy="unknown")

    def test_failed_feature_is_audited(self):
        X=self.X.copy(); X[:,0]=np.nan
        r=search(X,self.y,70,30,30,budget=16)
        self.assertGreater(r["failed_candidates"],0)
        self.assertTrue(np.isfinite(r["test_mae"]))
        self.assertEqual(r["budget_used"],r["evaluated_candidates"]+r["failed_candidates"])
