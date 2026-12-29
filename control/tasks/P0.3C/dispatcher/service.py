"""Foreground singleton for a supervisor. Requires a protected local activation."""
import fcntl
import json
import logging
import os
from pathlib import Path
import signal
import sys
import threading
import time

base=Path(__file__).resolve().parent
sys.path[:0]=[str(base),str(base/"sdk.whl")]
from queue_core import Pin,Queue,parse,unique
from engine import Pool
from transport import Adapter,Poll,canonical,deliver

def main():
    os.umask(0o077)
    logging.disable(logging.CRITICAL)
    if os.getuid()==0:raise PermissionError()
    creds=Path(os.environ["CREDENTIALS_DIRECTORY"])
    local=json.loads((creds/"policy").read_text(),object_pairs_hook=unique)
    pin=Pin(**local["pin"])
    if (pin.branch!="softify-control" or pin.path!="control/tasks/P0.3C/fixture.json"
        or pin.expires<=time.time() or not local["once"] is True):
        raise ValueError()
    lock=open("controller.lock","a")
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    q=Queue("queue.db",slots=1,limit=1,resource_cap=1)
    q.recover()
    def verify_local():
        for key,raw,saved in q.sql("SELECT k,manifest,pin FROM jobs WHERE state='queued'"):
            m=parse(pin,pin,raw)
            if not m or saved!=json.dumps(pin) or key!=m["task"]+":"+str(m["revision"]):
                raise PermissionError()
    verify_local()
    pool=Pool(q,Path.cwd())
    stop=threading.Event()
    for sig in [signal.SIGTERM,signal.SIGINT]:
        signal.signal(sig,lambda *_:stop.set())
    adapter=None
    if (creds/"socket").exists():
        config=json.loads((creds/"socket").read_text(),object_pairs_hook=unique)
        adapter=Adapter("queue.db",config,pin.repo,"control/tasks/P0.3C/reports/verifier/001.md")
        threading.Thread(target=adapter.loop,daemon=True).start()
    poll=Poll(local.get("interval",300))
    try:
        while not stop.is_set() and time.time()<pin.expires:
            if not pool.active:
                poll.run(q,pin,lambda tag:canonical(pin,tag),time.monotonic())
                verify_local()
                if adapter and adapter.ready.is_set():deliver(q,adapter.send)
            pool.step()
            if adapter:
                adapter.wake.wait(.1)
                adapter.wake.clear()
            else:stop.wait(.1)
    finally:
        if adapter:adapter.stop.set()
        pool.close()
        q.db.close()
        lock.close()

if __name__=="__main__":main()
