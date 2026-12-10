"""Run actual containers on a trusted CI runner, without an external model."""
import tempfile
import unittest
from pathlib import Path
import numpy as np
from scripts.sandbox import DockerRunner,ExecutionError
from scripts.code_agent import run

GOOD="def predict(train_x, train_y, query_x):\n    slope=train_y[-1]/train_x[-1][0]\n    return [slope*x[0] for x in query_x]\n"

class DockerSmoke(unittest.TestCase):
    def test_real_repair(self):
        runner=DockerRunner("python:3.12-slim")
        proposals=iter([{"code":"def predict(*args): raise ValueError('bad')"},{"code":GOOD}])
        X=np.arange(1.,31.).reshape(-1,1)
        with tempfile.TemporaryDirectory() as tmp:
            result=run(X,3*X[:,0],15,5,2,lambda *a:next(proposals),runner,Path(tmp)/"run")
            self.assertEqual(result["test_mae"],0)
            self.assertEqual(result["attempts"][0]["status"],"failed")
    def test_scientific_execution(self):
        from scripts.scientific_agent import run as science, contest_cases
        runner=DockerRunner("python:3.12-slim")
        val,test=contest_cases("optimization")
        source="""def solve(p):
    a,b=p['capacities']; m=p['mass']; d=p['deadline']
    e=min(m,a*d) if p['costs'][0]<p['costs'][1] else max(0,m-b*d)
    return [e,m-e]
"""
        with tempfile.TemporaryDirectory() as tmp:
            r=science("optimization",val,test,1,lambda *a:{"code":source},runner,Path(tmp)/"run")
            self.assertEqual(r["status"],"evaluated")
            self.assertAlmostEqual(r["test_loss"],0)

    def test_readonly_and_network(self):
        runner=DockerRunner("python:3.12-slim")
        code="""import os,socket
def predict(*args):
    assert os.getuid()!=0
    try:
        open('/simode-write-test','w').close()
    except OSError:
        pass
    else:
        raise RuntimeError('root writable')
    with socket.socket() as s:
        s.settimeout(1)
        try:
            s.connect(('192.0.2.1',80))
        except OSError:
            return [1]
        raise RuntimeError('network unexpectedly reachable')
"""
        self.assertEqual(runner(code,[[1]],[1],[[2]]),[1])
    def test_timeout(self):
        runner=DockerRunner("python:3.12-slim",timeout=3)
        with self.assertRaisesRegex(ExecutionError,"timeout"):
            runner("def predict(*args):\n    while True: pass",[[1]],[1],[[2]])
