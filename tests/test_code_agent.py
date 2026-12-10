import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import subprocess
import numpy as np
from scripts.code_agent import run,checked
from scripts.sandbox import DockerRunner,ExecutionError

class CodeAgentTests(unittest.TestCase):
    def test_repair_and_sealed_test(self):
        X=np.arange(30.).reshape(-1,1); y=2*X[:,0]
        calls=[]
        proposals=iter([{"code":"bad"},{"code":"good"},{"code":"good"}])
        def proposer(instruction,payload):
            self.assertNotIn("test",payload)
            self.assertNotIn("train_x",payload)
            self.assertNotIn("actual",payload)
            if payload["history"]:
                self.assertEqual(payload["history"][0]["status"],"failed")
            return next(proposals)
        def runner(code,train_x,train_y,query_x):
            calls.append((code,len(train_y),len(query_x)))
            if code=="bad": raise ExecutionError("candidate_execution_failed")
            return [2*x[0] for x in query_x]
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"run"
            r=run(X,y,15,5,3,proposer,runner,out)
            self.assertEqual(r["test_mae"],0)
            self.assertEqual(r["selected"],2)
            self.assertEqual([n["status"] for n in r["attempts"]],["failed","evaluated","rejected"])
            self.assertEqual(calls,[("bad",15,5),("good",15,5),("good",20,10)])
            self.assertTrue((out/"selection.json").is_file())
    def test_no_valid_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            X=np.arange(20.).reshape(-1,1)
            def runner(*args): raise ExecutionError("timeout")
            r=run(X,X[:,0],10,5,1,lambda *a:{"code":"bad"},runner,Path(tmp)/"run")
            self.assertEqual(r["status"],"blocked")
    def test_prediction_contract(self):
        x=np.ones((2,1)); y=np.ones(2)
        for output in ([True,False],[1],[1,float("inf")],{"a":1}):
            with self.assertRaises(ExecutionError): checked(lambda *a:output,"x",x,y,x)
    def test_docker_configuration(self):
        with patch("scripts.sandbox.shutil.which",return_value="/usr/bin/docker"), patch("scripts.sandbox.subprocess.run",return_value=subprocess.CompletedProcess([],0,stdout="sha256:"+"a"*64+"\n")):
            runner=DockerRunner("python:3.12-slim")
            args=runner.command("simode-test")
            for flag in ("--network=none","--read-only","--cap-drop=ALL","--user=65534:65534","--pull=never","--log-driver=none"):
                self.assertIn(flag,args)
            self.assertNotIn("--privileged",args)
    def test_unavailable_no_fallback(self):
        with patch("scripts.sandbox.shutil.which",return_value=None):
            with self.assertRaises(ExecutionError): DockerRunner("python:3.12-slim")
