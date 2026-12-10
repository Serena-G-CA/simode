import tempfile
import unittest
from pathlib import Path
from scripts.scientific_agent import run, contest_cases, statistics_cases, score
from scripts.sandbox import ExecutionError
import math

def fixture():
    rows=['season,celebrity_name,results,week1_judge1_score']
    for s in (1,2,3):
        rows.extend([f'{s},A,Eliminated Week 1,4',f'{s},B,1st Place,8',f'{s},C,2nd Place,7'])
    return ('\n'.join(rows)+'\n').encode()

class Runner:
    def __init__(self): self.calls=[]
    def solve(self,source,p):
        self.calls.append((source,p))
        if source=="bad": raise ExecutionError("candidate_execution_failed")
        if "capacity_wh" in p:
            out=[p["initial_soc"]]
            for row in p["segments"]:
                out.append(max(0,out[-1]-row["hours"]*row["power_w"]/(p["efficiency"]*p["capacity_wh"]*p["health"])))
            return out
        if "mass" in p:
            a,b=p["capacities"]; m=p["mass"]; d=p["deadline"]
            e=min(m,a*d) if p["costs"][0]<p["costs"][1] else max(0,m-b*d)
            return [e,m-e]
        if "n" in p:
            from scipy.stats import binom
            return float(binom.sf(p["required"]-1,p["n"],p["p"]))
        return [[1/len(e["x"])]*len(e["x"]) for e in p["query"]]

class ScientificTests(unittest.TestCase):
    def test_domains_and_frozen_repair(self):
        for kind in ("ode","optimization","simulation","statistics"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as d:
                val,test=statistics_cases(fixture(),1,2,False) if kind=="statistics" else contest_cases(kind)
                runner=Runner(); calls=[]
                def proposer(_,context):
                    calls.append(context)
                    self.assertNotIn("test",context)
                    self.assertNotIn("query",context)
                    return dict(code="bad" if len(calls)==1 else "good")
                r=run(kind,val,test,2,proposer,runner,Path(d)/"run")
                self.assertEqual(r["status"],"evaluated")
                self.assertEqual(r["selected"],2)
                self.assertEqual(r["attempts"][0]["status"],"failed")
                self.assertEqual(len(calls),2)
                self.assertTrue((Path(d)/"run"/"selection.json").exists())
                self.assertAlmostEqual(r["test_loss"],0 if kind!="statistics" else math.log(3),places=9)
                if kind=="statistics":
                    self.assertTrue(all("y" not in e for _,p in runner.calls for e in p["query"]))
    def test_reject_invalid_results(self):
        p,y=contest_cases("optimization")[0][0]
        with self.assertRaises(ExecutionError): score("optimization",p,y,[0,0])
        p,y=contest_cases("ode")[0][0]
        with self.assertRaises(ExecutionError): score("ode",p,y,[1,0,1,0])
        p,y=contest_cases("simulation")[0][0]
        with self.assertRaises(ExecutionError): score("simulation",p,y,1.5)
