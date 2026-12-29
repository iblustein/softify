import os
from pathlib import Path
import select
import subprocess
import sys
import time

class Pool:
    def __init__(self,q,root,timeout=5):
        self.q=q
        self.root=Path(root)
        self.timeout=timeout
        self.active={}

    def close(self):
        for c,(p,_,_) in list(self.active.items()):
            self.end(c,p,"uncertain")

    def end(self,c,p,result):
        if p.poll() is None:p.kill()
        p.wait()
        p.stdin.close()
        p.stdout.close()
        self.active.pop(c)
        if result:self.q.finish(c,result)

    def step(self):
        for c,(p,start,path) in list(self.active.items()):
            if time.monotonic()-start>self.timeout:
                self.end(c,p,"uncertain")
                continue
            if not select.select([p.stdout],[],[],0)[0]:continue
            line=p.stdout.readline(16)
            if line==b"checkpoint\n":
                if self.q.tick(c)!="running":
                    self.end(c,p,None)
                else:
                    try:p.stdin.write(b"go\n")
                    except BrokenPipeError:self.end(c,p,"uncertain")
            elif line==b"done\n":
                try:
                    good=p.wait(timeout=.25)==0 and (path/"proof").read_bytes()==b"fixture complete\n"
                except (OSError,subprocess.TimeoutExpired):
                    good=False
                self.end(c,p,"succeeded" if good else "uncertain")
            else:self.end(c,p,"uncertain")
        while len(self.active)<self.q.slots:
            c=self.q.claim()
            if not c:break
            path=self.root/c.fence
            try:
                path.mkdir(mode=0o700)
                proc=subprocess.Popen([sys.executable,"-IB",str(Path(__file__).resolve().with_name("worker.py"))],
                    env={},cwd=path,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,close_fds=True,bufsize=0)
            except OSError:
                self.q.finish(c,"failed")
                break
            self.active[c]=(proc,time.monotonic(),path)
