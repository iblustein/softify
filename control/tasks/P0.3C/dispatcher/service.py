"""Attempt 002. Only a verified readiness notice can start the wake gate."""
import fcntl
import http.client
import json
import logging
import os
from pathlib import Path
import signal
import sys
import threading
import time

sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path(__file__).resolve().with_name("sdk.whl"))]
from gate import Gate,KEY,MANIFEST,Pin,checked,confirmed,hello,intake,report_path,sync,verify
from queue_core import unique
from engine import Pool
from transport import Adapter,canonical

def credentials(name):
    return json.loads((Path(os.environ["CREDENTIALS_DIRECTORY"])/name).read_text(),object_pairs_hook=unique)

def identity(web,s):
    me=web.auth_test()
    h={k.lower():v for k,v in me.headers.items()}
    scopes=set(h.get("x-oauth-scopes","").replace(" ","").split(","))
    room=web.conversations_info(channel=s["channel"])["channel"]
    page=web.users_conversations(types="private_channel",exclude_archived=False,limit=100)
    if page.get("response_metadata",{}).get("next_cursor"):raise ValueError()
    verify(s,me,room,[c["id"] for c in page["channels"]],scopes)

class Listener(Adapter):
    armed=None
    queue_type=Gate
    receive=staticmethod(intake)

    def connect(self):
        from slack_sdk import WebClient
        from slack_sdk.socket_mode import SocketModeClient
        from slack_sdk.socket_mode.response import SocketModeResponse
        s=self.settings
        web=WebClient(token=s["bot"],timeout=6,retry_handlers=[])
        identity(web,s)
        valid=threading.Event()
        def handshake(raw):
            msg=json.loads(raw)
            if msg.get("type") in ("disconnect","hello"):
                valid.clear()
                if hello(s,msg):valid.set()
                else:self.ready.clear()
        c=SocketModeClient(app_token=s["app"],web_client=web,concurrency=1,
                           auto_reconnect_enabled=False,on_message_listeners=[handshake])
        def event(client,req):
            def ack():
                client.send_socket_mode_response(SocketModeResponse(envelope_id=req.envelope_id))
            if not (req.type=="events_api" and self.armed and self.ready.is_set()
                    and valid.is_set() and client is self.client):
                ack()
                return
            db=self.queue_type(self.db)
            try:
                if self.receive(db,s,req.payload,self.armed,ack):self.wake.set()
            finally:db.db.close()
        c.socket_mode_request_listeners.append(event)
        self.client=c
        c.connect()
        if not valid.wait(10) or not c.is_connected():raise ValueError()
        self.web=web

def published(repo,ref,path):
    c=http.client.HTTPSConnection("raw.githubusercontent.com",timeout=8)
    try:
        c.request("GET",f"/{repo}/{ref}/{path}")
        r=c.getresponse()
        if r.status!=200:raise ValueError()
        return r.read(65537)
    finally:c.close()

def notice(q,pin,listener,kind,receipt,get=published):
    ref=receipt["ref"]
    if not confirmed(ref,receipt["sha"],kind,lambda rev,path:get(pin.repo,rev,path)):
        raise ValueError()
    if kind=="complete" and q.status(KEY)!="succeeded":raise ValueError()
    q.sql("CREATE TABLE IF NOT EXISTS notices(kind TEXT PRIMARY KEY,ref TEXT,state TEXT,ts REAL)")
    with q.tx():
        old=q.sql("SELECT ref,state,ts FROM notices WHERE kind=?",(kind,)).fetchone()
        if old:
            if old[:2]==(ref,"sent"):return old[2]
            raise ValueError("manual reconciliation required")
        q.sql("INSERT INTO notices VALUES(?,?,'ambiguous',0)",(kind,ref))
        if kind=="complete":
            if not q.sql("UPDATE outbox SET ref=?,state='sending',tries=tries+1 WHERE k=? AND state='awaiting_git'",(ref,KEY)).rowcount:
                raise ValueError()
    channel=listener.settings["channel"]
    status="READY" if kind=="ready" else "PASS"
    link=f"https://github.com/{pin.repo}/blob/{ref}/{report_path(kind)}"
    result=listener.web.chat_postMessage(channel=channel,text=f"P0.3C | verifier | 002 | {status} | {ref} | {link}",
                                        unfurl_links=False,unfurl_media=False)
    if not (result.get("ok") and result.get("channel")==channel and result.get("ts")):raise ValueError()
    ts=float(result["ts"])
    with q.tx():
        q.sql("UPDATE notices SET state='sent',ts=? WHERE kind=?",(ts,kind))
        if kind=="complete":q.sql("UPDATE outbox SET state='sent' WHERE k=?",(KEY,))
    return ts

def reconcile_loop(db,pin,adapter,stop,interval):
    q=Gate(db)
    due=0
    floor=0
    backoff=10
    try:
        while not stop.is_set() and time.time()<pin.expires:
            now=time.monotonic()
            if now>=floor and (now>=due or q.pending()):
                try:
                    sync(q,pin,canonical)
                    due=now+interval
                    floor=now+10
                    backoff=10
                except Exception as exc:
                    floor=now+max(backoff,getattr(exc,"delay",0))
                    backoff=min(backoff*2,300)
                    q.log(None,"deferred")
            adapter.wake.wait(.25)
            adapter.wake.clear()
    finally:q.db.close()

def main():
    os.umask(0o077)
    logging.disable(logging.CRITICAL)
    if os.getuid()==0:raise PermissionError()
    mode=sys.argv[1]
    if mode not in ("check","ready","complete"):raise ValueError()
    s=credentials("socket")
    local=credentials("policy")
    pin=Pin(**local["pin"])
    if not (pin.path==MANIFEST and local["once"] is True and pin.expires>time.time()
            and local["interval"]==300):raise ValueError()
    lock=open("controller.lock","a")
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    db="queue.db"
    q=Gate(db)
    adapter=Listener(db,s,pin.repo,None)
    stop=threading.Event()
    for sig in (signal.SIGTERM,signal.SIGINT):
        signal.signal(sig,lambda *_:stop.set())
    pool=Pool(q,Path.cwd())
    try:
        if mode=="check":
            try:
                adapter.connect()
                q.log(None,"handshake-ok")
            finally:
                if adapter.client:adapter.client.close()
            return
        q.recover()
        socket_thread=threading.Thread(target=adapter.loop,daemon=True)
        socket_thread.start()
        if not adapter.ready.wait(25) or stop.is_set():raise ValueError()
        if mode=="ready" and q.status(KEY) not in (None,"queued"):raise ValueError()
        start=notice(q,pin,adapter,mode,credentials("receipt"))
        if mode=="complete":return
        adapter.armed=start
        thread=threading.Thread(target=reconcile_loop,args=(db,pin,adapter,stop,local["interval"]),daemon=True)
        thread.start()
        while not stop.wait(.05) and time.time()<pin.expires:
            if not thread.is_alive():raise RuntimeError()
            if q.status(KEY)=="queued":
                raw,saved,eid=q.sql("SELECT manifest,pin,event FROM jobs WHERE k=?",(KEY,)).fetchone()
                checked(pin,raw)
                if saved!=json.dumps(pin) or not q.one("SELECT 1 FROM receipts WHERE id=?",(eid,)):
                    raise PermissionError()
            if pool.active or (q.status(KEY)=="queued" and adapter.ready.is_set()):pool.step()
            if q.status(KEY) not in (None,"queued","running"):break
    finally:
        stop.set()
        adapter.stop.set()
        pool.close()
        q.db.close()
        lock.close()

if __name__=="__main__":main()
