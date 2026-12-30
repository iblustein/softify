"""Attempt 004 only. No command parser or general job interface."""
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
from service import credentials, published
sys.path.append(str(Path(__file__).resolve().parent.parent/"transport_diagnostic"))
from stage_a import StageA
from probe import session, WebClient
from publisher4 import Report, REPO, PATH, Conflict, submit, sha, require

MANIFEST="control/tasks/P0.3C/fixture-004.json"
KEY="P0.3C-004:4"
READY="control/tasks/P0.3C/reports/implementer/004-b-readiness.md"
STAMP=r"[0-9]{10}\.[0-9]{6}"

def validate(pin,raw,completed=False):
    m=json.loads(raw)
    if not (digest(raw)==pin.sha and len(raw)<=4096 and
            (completed or parse(pin,pin,raw)) and
            m==dict(task="P0.3C-004",revision=4,action="proof",scope="fixture",
                    resources=["fourth-proof"],priority=0,dependencies=[],expires=pin.expires)):
        raise ValueError()

def status(root):
    info=json.loads((root/"health.json").read_bytes())
    info["stale"]=not 0<=time.time()-info["heartbeat"]<30
    if info["stale"]:
        info["ready"]=False
    return info

class Transport(StageA):
    """Use the receipt-only handler unchanged, gated by the published READY timestamp."""
    def __init__(self,path,s,pin):
        super().__init__(path,s)
        self.pin=pin
        self.settings=s
        self.stop=threading.Event()
        self.armed=None
        self.origin_kind=None
        self.db.execute("""create table if not exists handoff(
            slot integer primary key check(slot=1),eid text,stamp text,envelope text,origin text,pin text)""")

    def category(self,p,e,eid,stamp):
        if not self.armed or self.clock()>=self.pin.expires:return "unarmed"
        reason=super().category(p,e,eid,stamp)
        if reason:return reason
        if float(stamp)<=self.armed:return "before_ready"
        self.origin_kind="matched" if "app_id" in e else "direct"
        return None

    def mark(self,stage,meta=(None,None,None,None)):
        with self.lock:
            super().mark(stage,meta)
            if stage=="ack_sent" and self.origin_kind:
                env,eid,stamp,_=meta
                # Only the first successful ACK directly after durable persistence.
                previous=self.db.execute("select stage from trace order by seq desc limit 1 offset 1").fetchone()
                if previous==("persisted",):
                    self.db.execute("""insert or ignore into handoff
                        select 1,eid,stamp,envelope,?,? from receipt
                        where eid=? and stamp=? and envelope=?""",
                        (self.origin_kind,json.dumps(self.pin),eid,stamp,env))
                self.origin_kind=None

    def loop(self):
        delay=2
        while not self.stop.is_set():
            start=time.monotonic()
            self.mark("connecting")
            try:
                self.web=WebClient(token=self.s["bot"],timeout=6,retry_handlers=[])
                session(self,self.stop)
            except PermissionError:
                self.mark("identity_error")
                return
            except Exception:
                self.mark("connection_error")
            if time.monotonic()-start>60:delay=2
            if self.stop.wait(delay):return
            self.mark("reconnect")
            delay=min(delay*2,120)

class Link(Queue):
    def __init__(self,path,pin):
        require(pin[:3]==(REPO,"softify-control",MANIFEST) and sha(pin.commit)
                and re.fullmatch("[a-f0-9]{64}",pin.sha) and type(pin.expires)==int)
        self.pin=pin
        self.root=Path(path).parent
        super().__init__(path,slots=1,limit=1,resource_cap=1,first_revision=4)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS signal4(singleton INTEGER PRIMARY KEY CHECK(singleton=1),
            id TEXT UNIQUE,stamp TEXT UNIQUE,envelope TEXT,origin TEXT);
        CREATE TABLE IF NOT EXISTS result4(correlation TEXT PRIMARY KEY,body_hash TEXT,verified REAL,
            delivered TEXT);
        CREATE TABLE IF NOT EXISTS ready4(ref TEXT PRIMARY KEY,stamp TEXT);
        CREATE TABLE IF NOT EXISTS policy4(singleton INTEGER PRIMARY KEY CHECK(singleton=1),pin TEXT);
        """)
        self.sql("insert or ignore into policy4 values(1,?)",(json.dumps(pin),))
        require(self.one("select pin from policy4")==json.dumps(pin))

    def collect(self,transport):
        if not transport.armed or time.time()>=self.pin.expires:return False
        with transport.lock:
            row=transport.db.execute("""select h.eid,h.stamp,h.envelope,h.origin,h.pin,r.observed
                 from handoff h join receipt r using(eid,stamp,envelope)""").fetchone()
        if not row:return False
        eid,stamp,env,kind,pin,seen=row
        require(pin==json.dumps(self.pin) and ident(eid) and kind in ("matched","direct")
                and re.fullmatch(STAMP,stamp) and transport.armed<float(stamp))
        with self.tx():
            fresh=self.sql("insert or ignore into signal4 values(1,?,?,?,?)",(eid,stamp,env,kind)).rowcount
            if fresh:self.sql("insert into receipts values(?,?,0)",(eid,seen))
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
            require(saved==json.dumps(self.pin) and event==self.one("select id from signal4"))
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
            join attempts a using(k) join outbox o using(k) join signal4 s on s.id=j.event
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
                ref=sha(put(report,n==0))
            except Conflict:
                self.sql("update outbox set state='conflict'")
                return
            except Exception:
                return
            with self.tx():
                self.sql("insert into result4 values(?,?,?,NULL)",
                         (report.correlation,digest(report.body()),time.time()))
                self.sql("update outbox set state='ready',ref=?,due=0",(ref,))
        require(self.one("select body_hash from result4 where correlation=?",(report.correlation,))==digest(report.body()))
        if not self.sql("update outbox set state='sending' where state='ready'").rowcount:
            return
        try:
            stamp=send(sha(ref),report)
            require(re.fullmatch(STAMP,stamp))
        except Exception:
            self.sql("update outbox set state='ambiguous'")
            return
        with self.tx():
            self.sql("update result4 set delivered=?",(stamp,))
            self.sql("update outbox set state='sent'")

def post(adapter,ref,path,state):
    room=adapter.settings["channel"]
    url=f"https://github.com/{REPO}/blob/{sha(ref)}/{path}"
    result=adapter.web.chat_postMessage(channel=room,unfurl_links=False,unfurl_media=False,
        text=f"ARCHITECT | LINK | deterministic service | P0.3C | implementer | 004 Stage B | {state} | {ref} | {url}")
    require(result.get("ok") and result.get("channel")==room and re.fullmatch(STAMP,result["ts"]))
    return result["ts"]

def arm(q,adapter,policy,get=published):
    ref=sha(policy["ready_ref"])
    row=q.sql("select ref,stamp from ready4").fetchone()
    if row:
        require(row[0]==ref and row[1])
        return float(row[1])
    require(digest(get(REPO,ref,READY))==policy["ready_digest"])
    q.sql("insert into ready4 values(?,NULL)",(ref,))
    stamp=post(adapter,ref,READY,"READY")
    q.sql("update ready4 set stamp=?",(stamp,))
    return float(stamp)

def run(root,policy,s,stop):
    pin=Pin(**policy["pin"])
    require(policy["approved"] is True and policy["limit"]==1 and 1<=policy["timeout"]<=5)
    db=root/"queue4.db"
    q=Link(db,pin)
    q.recover()
    adapter=Transport(root/"transport.db",s,pin)
    pool=Pool(q,root,timeout=policy["timeout"])
    listener=threading.Thread(target=adapter.loop,daemon=True)
    listener.start()
    due=heartbeat=0
    git=False
    delay=5
    try:
        while not stop.wait(.05 if pool.active else .25):
            require(listener.is_alive())
            online=adapter.valid.is_set()
            now=time.time()
            job=q.status(KEY)
            if not job and adapter.armed and not q.pending() and q.collect(adapter):
                due=0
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
            if online and git and not adapter.armed and not job and now<pin.expires:
                adapter.armed=arm(q,adapter,policy)
            if pool.active or (job=="queued" and (online or now>=pin.expires)):
                pool.step()
            if now>=heartbeat:
                with adapter.lock:
                    consumed=adapter.db.execute("select 1 from receipt").fetchone()
                q.health(online,git,adapter.armed and not consumed)
                heartbeat=now+3
                if online and git and q.status(KEY)=="succeeded" and q.one("select state from outbox") in ("ready","awaiting_git"):
                    q.flush(lambda r,create:submit(r,policy["socket_path"],create),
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
        lock=open("link4.lock","a")
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        stop=threading.Event()
        for sig in (signal.SIGTERM,signal.SIGINT):
            signal.signal(sig,lambda *_:stop.set())
        policy=credentials("policy")
        require(Path.cwd().name=="softify-link4")
        s=credentials("socket")
        origin=credentials("origin")
        require(origin["purpose"]=="004-B" and all(origin[k]==s[k] for k in ("team","channel","sender","app_id")))
        run(Path.cwd(),policy,dict(s,origin=origin["origin"]),stop)
