"""Opt-in Docker execution for generated scientific code.

Requires a trusted local image and Docker daemon. Never falls back to host
execution. Docker is defense in depth, not an absolute security boundary.
"""
import json
import os
import re
import selectors
import shutil
import subprocess
import tempfile
import time
import uuid

MAX_OUTPUT=256*1024
MAX_INPUT=4*1024*1024
MAX_CODE=24000
WRAPPER="""import json,sys
payload=json.load(sys.stdin)
scope={}
exec(compile(payload["code"],"<candidate>","exec"),scope)
if "problem" in payload:
    result=scope["solve"](payload["problem"])
else:
    result=list(scope["predict"](payload["train_x"],payload["train_y"],payload["query_x"]))
print(json.dumps(result,allow_nan=False))
"""

class ExecutionError(RuntimeError):
    pass

class DockerRunner:
    def __init__(self,image,timeout=20):
        if type(timeout) is not int or not 1<=timeout<=120:
            raise ValueError("Timeout must be 1–120 seconds")
        if not isinstance(image,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_./:@-]{0,255}",image):
            raise ValueError("Invalid image reference")
        self.docker=shutil.which("docker")
        if self.docker is None: raise ExecutionError("docker_unavailable")
        try:
            p=subprocess.run([self.docker,"image","inspect","--format","{{.Id}}",image],
                             capture_output=True,text=True,timeout=10,check=True)
        except (OSError,subprocess.SubprocessError) as exc:
            raise ExecutionError("local_image_unavailable") from exc
        self.image_id=p.stdout.strip()
        if not re.fullmatch(r"sha256:[0-9a-f]{64}",self.image_id):
            raise ExecutionError("unexpected_image_id")
        self.timeout=timeout

    def command(self,name):
        return [self.docker,"run","--rm","--interactive","--name",name,
                "--pull=never","--network=none","--read-only","--cap-drop=ALL",
                "--security-opt=no-new-privileges","--user=65534:65534",
                "--pids-limit=64","--memory=512m","--memory-swap=512m","--cpus=1",
                "--ulimit","nofile=128:128","--ulimit","core=0:0",
                "--log-driver=none","--tmpfs","/tmp:rw,noexec,nosuid,nodev,size=32m",
                "--env","OPENBLAS_NUM_THREADS=1","--env","OMP_NUM_THREADS=1",
                "--workdir=/tmp","--entrypoint=python",self.image_id,"-I","-B","-c",WRAPPER]

    def __call__(self,code,train_x,train_y,query_x):
        return self.execute(code, dict(train_x=train_x,train_y=train_y,query_x=query_x))

    def solve(self,code,problem):
        return self.execute(code, dict(problem=problem))

    def execute(self,code,inputs):
        if not isinstance(code,str) or not code.strip() or len(code)>MAX_CODE:
            raise ExecutionError("invalid_source")
        try:
            payload=json.dumps(dict(code=code,**inputs),
                               allow_nan=False).encode()
        except (ValueError,TypeError) as exc:
            raise ExecutionError("invalid_input") from exc
        if len(payload)>MAX_INPUT: raise ExecutionError("input_limit")
        name="simode-"+uuid.uuid4().hex
        proc=None
        with tempfile.TemporaryFile() as stdin:
            stdin.write(payload); stdin.seek(0)
            try:
                proc=subprocess.Popen(self.command(name),stdin=stdin,stdout=subprocess.PIPE,
                                      stderr=subprocess.STDOUT,start_new_session=True)
                data=bytearray()
                deadline=time.monotonic()+self.timeout
                with selectors.DefaultSelector() as sel:
                    sel.register(proc.stdout,selectors.EVENT_READ)
                    while True:
                        remaining=deadline-time.monotonic()
                        if remaining<=0 or not sel.select(remaining):
                            raise ExecutionError("timeout")
                        chunk=os.read(proc.stdout.fileno(),8192)
                        if not chunk: break
                        data.extend(chunk)
                        if len(data)>MAX_OUTPUT: raise ExecutionError("output_limit")
                remaining=max(.1,deadline-time.monotonic())
                if proc.wait(timeout=remaining)!=0:
                    # Do not send untrusted stdout/stderr or private data to the model.
                    raise ExecutionError("candidate_execution_failed")
                try: return json.loads(data)
                except (ValueError,UnicodeError) as exc:
                    raise ExecutionError("invalid_json_output") from exc
            except subprocess.TimeoutExpired as exc:
                raise ExecutionError("timeout") from exc
            except OSError as exc:
                raise ExecutionError("docker_execution_failed") from exc
            finally:
                if proc is not None:
                    if proc.poll() is None:
                        proc.kill(); proc.wait()
                    proc.stdout.close()
                    # The Docker CLI can terminate before its container does.
                    # Cleanup is best-effort; report an uncertain daemon state.
                    try:
                        cleanup=subprocess.run([self.docker,"rm","-f",name],capture_output=True,timeout=10)
                    except (OSError,subprocess.TimeoutExpired) as exc:
                        raise ExecutionError("container_cleanup_unconfirmed") from exc
                    if cleanup.returncode!=0 and b"No such container" not in cleanup.stderr:
                        raise ExecutionError("container_cleanup_unconfirmed")
