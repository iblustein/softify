"""Attempt 003 only. No command parser or general job interface."""
import fcntl
import json
import logging
import os
from pathlib import Path
import re
import signal
import sys
import threading
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
from engine import Pool
from queue_core import Queue, Pin, ident, digest, parse
from service import Listener, credentials, published
from publisher3 import Report, REPO, PATH, Conflict, submit, sha, require

MANIFEST="control/tasks/P0.3C/fixture-003.json"
KEY="P0.3C-003:3"
READY="control/tasks/P0.3C/reports/implementer/003-readiness.md"
STAMP=r"[0-9]{10}\.[0-9]{6}"

def validate(pin,raw,completed=False):
    m=json.loads(raw)
    if not (digest(raw)==pin.sha and len(raw)<=4096 and
            (completed or parse(pin,pin,raw)) and
            m==dict(task="P0.3C-003",revision=3,action="proof",scope="fixture",
                    resources=["third-proof"],priority=0,dependencies=[],expires=pin.expires)):
        raise ValueError()

def status(root):
    info=json.loads((root/"health.json").read_bytes())
    info["stale"]=not 0<=time.time()-info["heartbeat"]<30
    if info["stale"]:
        info["ready"]=False
    return info

class Link(Queue):
    def __init__(self,path,pin):
        require(pin[:3]==(REPO,"softify-control",MANIFEST) and sha(pin.commit)
                and re.fullmatch("[a-f0-9]{64}",pin.sha) and type(pin.expires)==int)
        self.pin=pin
        self.root=Path(path).parent
        super().__init__(path,slots=1,limit=1,resource_cap=1,first_revision=3)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS signal3(singleton INTEGER PRIMARY KEY CHECK(singleton=1),
            id TEXT UNIQUE,stamp TEXT UNIQUE);
        CREATE TABLE IF NOT EXISTS result3(correlation TEXT PRIMARY KEY,body_hash TEXT,verified REAL,
            delivered TEXT);
        CREATE TABLE IF NOT EXISTS ready3(ref TEXT PRIMARY KEY,stamp TEXT);
        CREATE TABLE IF NOT EXISTS policy3(singleton INTEGER PRIMARY KEY CHECK(singleton=1),pin TEXT);
        """)
        self.sql("insert or ignore into policy3 values(1,?)",(json.dumps(pin),))
        require(self.one("select pin from policy3")==json.dumps(pin))

    def accept(self,s,p,armed,ack):
        e=p.get("event") if isinstance(p,dict) else None
        now=time.time()
        if (not armed or not isinstance(e,dict) or not isinstance(e.get("ts"),str)
                or not re.fullmatch(STAMP,e["ts"]) or not max(armed,now-120)<float(e["ts"])<=now+3
                or now>=self.pin.expires or p.get("type")!="event_callback"
                or p.get("api_app_id")!=s["app_id"] or p.get("team_id")!=s["team"]
                or e.get("channel")!=s["channel"] or e.get("user")!=s["sender"]
                or e.get("user")==s["bot_user"] or e.get("type")!="app_mention"
                or any(k in e for k in ("bot_id","bot_profile","subtype","app_id","hidden"))
                or not ident(p.get("event_id"))):
            ack()
            return False
        with self.tx():
            fresh=self.sql("insert or ignore into signal3 values(1,?,?)",(p["event_id"],e["ts"])).rowcount
            if fresh:
                self.sql("insert into receipts values(?,?,0)",(p["event_id"],now))
        ack()
        return bool(fresh)

    def sync(self,raw):
        validate(self.pin,raw)
        event=self.pending()
        if event:
            self.admit(self.pin,self.pin,raw,event)
            if self.one("select event from jobs where k=?",(KEY,))==event:
                self.sql("update receipts set processed=1 where id=?",(event,))

    def claim(self):
        if self.status(KEY)=="queued":
            raw,saved,event=self.sql("select manifest,pin,event from jobs where k=?",(KEY,)).fetchone()
            require(saved==json.dumps(self.pin) and event==self.one("select id from signal3"))
            if time.time()<self.pin.expires:
                validate(self.pin,raw)
            return super().claim()

    def health(self,connected,git,armed=False):
        now=time.time()
        path=self.root/"health.json"
        old=status(self.root) if path.exists() else {}
        job=self.status(KEY)
        delivery=self.one("select state from outbox")
        info=dict(heartbeat=now,connected=connected,git=git,
                  last_connect=now if connected and not old.get("connected") else old.get("last_connect"),
                  last_reconcile=getattr(self,"last_fetch",old.get("last_reconcile")),
                  ready=bool(connected and git and armed and not job and time.time()<self.pin.expires),
                  job=job,queued=int(job=="queued"),running=int(job=="running"),
                  attempts=self.one("select count(*) from attempts"),
                  locks=self.one("select count(*) from locks"),outbox=delivery,
                  degraded=not connected or not git or delivery in ("ambiguous","conflict","exhausted")
                           or job in ("uncertain","blocked","failed"))
        tmp=path.with_suffix(".tmp")
        tmp.write_text(json.dumps(info))
        tmp.replace(path)

    def report(self):
        row=self.sql("""select j.manifest,j.pin,a.fence,s.id,s.stamp from jobs j
            join attempts a using(k) join outbox o using(k) join signal3 s on s.id=j.event
            join receipts r on r.id=s.id where j.k=? and j.state='succeeded'
            and a.state='succeeded' and a.fence=o.attempt and o.event=s.id and r.processed=1""",(KEY,)).fetchone()
        if not row:
            raise ValueError()
        raw,pin,fence,eid,stamp=row
        validate(self.pin,raw,True)
        require(pin==json.dumps(self.pin) and re.fullmatch("[a-f0-9]{32}",fence))
        proof=self.root/fence/"proof"
        if (proof.parent.is_symlink() or proof.is_symlink() or not proof.is_file()
                or proof.stat().st_size!=17 or proof.read_bytes()!=b"fixture complete\n"):
            raise ValueError()
        return Report(self.pin.commit,digest(json.dumps([pin,fence,eid,stamp]).encode())[:24])

    def flush(self,put,send):
        if self.status(KEY)!="succeeded":
            return
        state,due,n,ref=self.sql("select state,due,tries,ref from outbox where k=?",(KEY,)).fetchone()
        if state not in ("awaiting_git","ready") or time.time()<due:
            return
        report=self.report()
        if state=="awaiting_git":
            if n>=4:
                self.sql("update outbox set state='exhausted'")
                return
            self.sql("update outbox set tries=tries+1,due=?",(time.time()+15*2**n,))
            try:
                ref=sha(put(report))
            except Conflict:
                self.sql("update outbox set state='conflict'")
                return
            except Exception:
                return
            with self.tx():
                self.sql("insert into result3 values(?,?,?,NULL)",
                         (report.correlation,digest(report.body()),time.time()))
                self.sql("update outbox set state='ready',ref=?,due=0",(ref,))
        require(self.one("select body_hash from result3 where correlation=?",(report.correlation,))==digest(report.body()))
        if not self.sql("update outbox set state='sending' where state='ready'").rowcount:
            return
        try:
            stamp=send(sha(ref),report)
            require(re.fullmatch(STAMP,stamp))
        except Exception:
            self.sql("update outbox set state='ambiguous'")
            return
        with self.tx():
            self.sql("update result3 set delivered=?",(stamp,))
            self.sql("update outbox set state='sent'")

def post(adapter,ref,path,state):
    room=adapter.settings["channel"]
    url=f"https://github.com/{REPO}/blob/{sha(ref)}/{path}"
    result=adapter.web.chat_postMessage(channel=room,unfurl_links=False,unfurl_media=False,
        text=f"ARCHITECT | LINK | deterministic service | P0.3C | implementer | 003 | {state} | {ref} | {url}")
    require(result.get("ok") and result.get("channel")==room and re.fullmatch(STAMP,result["ts"]))
    return result["ts"]

def arm(q,adapter,policy,get=published):
    ref=sha(policy["ready_ref"])
    row=q.sql("select ref,stamp from ready3").fetchone()
    if row:
        require(row[0]==ref and row[1])
        return float(row[1])
    require(digest(get(REPO,ref,READY))==policy["ready_digest"])
    q.sql("insert into ready3 values(?,NULL)",(ref,))
    stamp=post(adapter,ref,READY,"READY")
    q.sql("update ready3 set stamp=?",(stamp,))
    return float(stamp)

def run(root,policy,s,stop):
    pin=Pin(**policy["pin"])
    require(policy["approved"] is True and policy["limit"]==1 and 1<=policy["timeout"]<=5)
    db=root/"new.db"
    q=Link(db,pin)
    q.recover()
    adapter=Listener(db,s,REPO,None)
    adapter.queue_type=lambda file:Link(file,pin)
    adapter.receive=Link.accept
    pool=Pool(q,root,timeout=policy["timeout"])
    listener=threading.Thread(target=adapter.loop,daemon=True)
    listener.start()
    due=heartbeat=0
    git=False
    delay=5
    try:
        while not stop.wait(.05 if pool.active else .25):
            require(listener.is_alive())
            online=adapter.ready.is_set()
            now=time.time()
            job=q.status(KEY)
            if not pool.active and now>=due and (job or now<pin.expires):
                try:
                    raw=published(REPO,pin.commit,MANIFEST)
                    if job:
                        validate(pin,raw,completed=True)
                    else:
                        q.sync(raw)
                    q.last_fetch=time.time()
                    git=True
                    delay=5
                    due=now+300
                except Exception:
                    git=False
                    due=now+delay
                    delay=min(300,delay*2)
            if adapter.wake.is_set():
                adapter.wake.clear()
                due=0
            if online and git and not adapter.armed and not job and now<pin.expires:
                adapter.armed=arm(q,adapter,policy)
            if pool.active or (job=="queued" and (online or now>=pin.expires)):
                pool.step()
            if now>=heartbeat:
                q.health(online,git,adapter.armed)
                heartbeat=now+3
                if online and git and q.status(KEY)=="succeeded" and q.one("select state from outbox") in ("ready","awaiting_git"):
                    q.flush(lambda r:submit(r,policy["socket_path"]),
                            lambda ref,r:post(adapter,ref,PATH,"PASS "+r.correlation))
    finally:
        adapter.stop.set()
        pool.close()
        q.health(False,git)
        q.db.close()

if __name__=="__main__":
    if sys.argv[1:]==["status"]:
        print(json.dumps(status(Path.cwd()),indent=2))
    else:
        require(len(sys.argv)==1 and os.getuid()!=0)
        logging.disable(logging.CRITICAL)
        os.umask(0o077)
        lock=open("link3.lock","a")
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        stop=threading.Event()
        for sig in (signal.SIGTERM,signal.SIGINT):
            signal.signal(sig,lambda *_:stop.set())
        policy=credentials("policy")
        require(Path.cwd().name=="softify-link3")
        run(Path.cwd(),policy,credentials("socket"),stop)
