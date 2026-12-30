"""Pinned fixture queue. Only the trusted local controller may supply a Pin."""
import hashlib
import json
import re
import secrets
import sqlite3
import time
from contextlib import contextmanager
from typing import NamedTuple

class Pin(NamedTuple):
    repo:str
    branch:str
    path:str
    commit:str
    sha:str
    expires:int

class Claim(NamedTuple):
    key:str
    fence:str

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def unique(pairs):
    result=dict(pairs)
    if len(result)!=len(pairs):
        raise ValueError()
    return result

def ident(x):
    return isinstance(x,str) and bool(re.fullmatch("[A-Za-z0-9][A-Za-z0-9_.-]{0,47}",x))

def parse(pin,origin,raw):
    if not isinstance(pin,Pin) or pin!=origin or not re.fullmatch("[a-f0-9]{40}",pin.commit):
        return
    if not isinstance(raw,bytes) or len(raw)>4096 or digest(raw)!=pin.sha:
        return
    try:
        m=json.loads(raw.decode(),object_pairs_hook=unique)
    except (ValueError,RecursionError):
        return
    if type(m)!=dict or set(m)!=set("task revision action scope priority resources dependencies expires".split()):
        return
    if not ident(m["task"]) or m["action"]!="proof" or m["scope"]!="fixture":
        return
    if any(type(m[k])!=int for k in ("priority","revision","expires")):
        return
    if not (0<m["revision"]<=1000 and m["priority"] in (0,1) and time.time()<m["expires"]==pin.expires):
        return
    for k in ("resources","dependencies"):
        v=m[k]
        if type(v)!=list or len(v)>8 or not all(map(ident,v)) or len(v)!=len(set(v)):
            return
    if m["resources"] and m["task"] not in m["dependencies"]:
        return m

class Queue:
    def __init__(self,path,slots=1,limit=1,resource_cap=8,first_revision=1):
        if not (1<=slots<=2 and 1<=limit<=64 and 1<=resource_cap<=8):
            raise ValueError()
        self.first_revision=first_revision
        self.slots,self.limit,self.cap=slots,limit,resource_cap
        self.db=sqlite3.connect(path,timeout=.4,isolation_level=None)
        self.sql=self.db.execute
        self.sql("PRAGMA journal_mode=WAL")
        self.sql("PRAGMA synchronous=FULL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS receipts(id TEXT PRIMARY KEY,seen REAL,processed INTEGER);
        CREATE TABLE IF NOT EXISTS jobs(k TEXT PRIMARY KEY,task TEXT,rev INTEGER,manifest BLOB,pin TEXT,
            priority INTEGER,expiry INTEGER,state TEXT,event TEXT,created REAL,UNIQUE(task,rev));
        CREATE TABLE IF NOT EXISTS attempts(fence TEXT PRIMARY KEY,k TEXT,state TEXT,started REAL,beat REAL,lease REAL);
        CREATE TABLE IF NOT EXISTS locks(resource TEXT PRIMARY KEY,fence TEXT);
        CREATE TABLE IF NOT EXISTS mailbox(k TEXT,seq INTEGER,op TEXT,done INTEGER,PRIMARY KEY(k,seq));
        CREATE TABLE IF NOT EXISTS audit(ts REAL,k TEXT,kind TEXT);
        CREATE TABLE IF NOT EXISTS outbox(k TEXT PRIMARY KEY,event TEXT,attempt TEXT,ref TEXT,state TEXT,due REAL,tries INTEGER);
        CREATE TABLE IF NOT EXISTS cache(pin TEXT PRIMARY KEY,tag TEXT);
        """)

    @contextmanager
    def tx(self):
        self.sql("BEGIN IMMEDIATE")
        try:
            yield
            self.sql("COMMIT")
        except BaseException:
            if self.db.in_transaction:self.sql("ROLLBACK")
            raise

    def log(self,k,what):
        self.sql("INSERT INTO audit VALUES(?,?,?)",(time.time(),k,what))

    def one(self,s,args=()):
        row=self.sql(s,args).fetchone()
        return row[0] if row else None

    def status(self,k):
        return self.one("SELECT state FROM jobs WHERE k=?",(k,))

    def admit(self,pin,origin,raw,event):
        m=parse(pin,origin,raw)
        with self.tx():
            if not m or not ident(event) or len(m["resources"])>self.cap:
                self.log(None,"rejected")
                return False
            task,rev=m["task"],m["revision"]
            k=f"{task}:{rev}"
            last=self.one("SELECT coalesce(max(rev),0) FROM jobs WHERE task=?",(task,))
            if rev!=(last+1 if last else self.first_revision) or self.one("SELECT count(*) FROM jobs")>=self.limit:
                return False
            self.sql("INSERT INTO jobs VALUES(?,?,?,?,?,?,?,'queued',?,?)",
                     (k,task,rev,raw,json.dumps(pin),m["priority"],m["expires"],event,time.time()))
            self.log(k,"queued")
            return True

    def claim(self):
        with self.tx():
            now=time.time()
            if self.one("SELECT count(*) FROM attempts WHERE state='running'")>=self.slots:
                return
            rows=self.sql("SELECT k,task,rev,manifest,expiry,pin FROM jobs WHERE state='queued' ORDER BY priority DESC,created").fetchall()
            for k,task,rev,raw,expiry,pin in rows:
                trusted=Pin(*json.loads(pin))
                m=parse(trusted,trusted,raw)
                if expiry<=now or not m:
                    self.sql("UPDATE jobs SET state='blocked' WHERE k=?",(k,))
                    self.log(k,"blocked")
                    continue
                if rev>self.first_revision and self.status(f"{task}:{rev-1}")!="succeeded":
                    continue
                if any(self.one("SELECT state FROM jobs WHERE task=? ORDER BY rev DESC LIMIT 1",(d,))!="succeeded" for d in m["dependencies"]):
                    continue
                if any(self.one("SELECT 1 FROM locks WHERE resource=?",(x,)) for x in m["resources"]):
                    continue
                f=secrets.token_hex(16)
                self.db.executemany("INSERT INTO locks VALUES(?,?)",[(x,f) for x in m["resources"]])
                self.sql("INSERT INTO attempts VALUES(?,?,'running',?,?,?)",(f,k,now,now,now+5))
                self.sql("UPDATE jobs SET state='running' WHERE k=?",(k,))
                self.log(k,"running")
                return Claim(k,f)

    def message(self,k,seq,op):
        with self.tx():
            if op not in ("pause","cancel") or self.status(k)!="running" or type(seq)!=int:
                return False
            if seq!=1+self.one("SELECT count(*) FROM mailbox WHERE k=?",(k,)):
                return False
            self.sql("INSERT INTO mailbox VALUES(?,?,?,0)",(k,seq,op))
            self.log(k,"message")
            return True

    def _end(self,c,state):
        self.sql("UPDATE jobs SET state=? WHERE k=?",(state,c.key))
        self.sql("UPDATE attempts SET state=? WHERE fence=?",(state,c.fence))
        if state!="uncertain":
            self.sql("DELETE FROM locks WHERE fence=?",(c.fence,))
        self.sql("INSERT INTO outbox SELECT k,event,?,NULL,'awaiting_git',0,0 FROM jobs WHERE k=?",(c.fence,c.key))
        self.log(c.key,state)

    def recover(self):
        # Only after acquiring the controller's singleton lock.
        with self.tx():
            for row in self.sql("SELECT k,fence FROM attempts WHERE state='running'").fetchall():
                self._end(Claim(*row),"uncertain")
            self.sql("UPDATE outbox SET state='ambiguous' WHERE state='sending'")

    def _step(self,c,final=None):
        with self.tx():
            lease=self.one("SELECT lease FROM attempts WHERE k=? AND fence=? AND state='running'",c)
            if lease is None:return None if final else ("uncertain" if self.status(c.key)=="running" else self.status(c.key))
            if lease<=time.time() or self.one("SELECT expiry FROM jobs WHERE k=?",(c.key,))<=time.time():
                final="uncertain"
            elif final is None:
                op=self.one("SELECT op FROM mailbox WHERE k=? AND done=0 ORDER BY seq LIMIT 1",(c.key,))
                if op:
                    self.sql("UPDATE mailbox SET done=1 WHERE k=? AND done=0 AND seq=(SELECT min(seq) FROM mailbox WHERE k=? AND done=0)",(c.key,c.key))
                    final={"pause":"paused","cancel":"cancelled"}[op]
            if final:
                self._end(c,final)
                return final
            now=time.time()
            self.sql("UPDATE attempts SET beat=?,lease=? WHERE fence=?",(now,now+5,c.fence))
            return "running"

    def tick(self,c):
        return self._step(c)

    def finish(self,c,state):
        if state not in ("succeeded","failed","uncertain"):return False
        if not self.one("SELECT 1 FROM attempts WHERE k=? AND fence=? AND state='running'",c):return False
        return self._step(c,state)==state

    def link(self,k,ref):
        if not re.fullmatch("[a-f0-9]{40}",ref):return False
        with self.tx():
            return bool(self.sql("UPDATE outbox SET ref=?,state='ready' WHERE k=? AND state='awaiting_git'",(ref,k)).rowcount)

    def send_claim(self):
        with self.tx():
            row=self.sql("SELECT k,event,attempt,ref FROM outbox WHERE state='ready' AND due<=? AND tries<3 ORDER BY rowid LIMIT 1",(time.time(),)).fetchone()
            if row:
                self.sql("UPDATE outbox SET state='sending',tries=tries+1 WHERE k=?",(row[0],))
                return row

    def delivery(self,k,result,delay=30):
        if result not in ("sent","ambiguous","retry"):raise ValueError()
        with self.tx():
            self.sql("""UPDATE outbox SET state=CASE WHEN ?='retry' THEN
                CASE WHEN tries>=3 THEN 'blocked' ELSE 'ready' END ELSE ? END,due=?
                WHERE k=? AND state='sending'""",(result,result,time.time()+max(30,delay),k))

    def pending(self):
        return self.one("SELECT id FROM receipts WHERE processed=0 ORDER BY rowid LIMIT 1")

def receive(q,payload,team,channel,ack):
    event=payload.get("event") if isinstance(payload,dict) else None
    fresh=False
    if (team and channel and type(event)==dict and event.get("type")=="app_mention"
        and event.get("channel")==channel and payload.get("team_id")==team
        and ident(payload.get("event_id")) and not event.get("bot_id") and not event.get("subtype")):
        with q.tx():
            fresh=bool(q.sql("INSERT OR IGNORE INTO receipts VALUES(?,?,0)",(payload["event_id"],time.time())).rowcount)
    ack()
    return fresh

def reconcile(q,pin,fetch):
    boundary=q.one("SELECT max(rowid) FROM receipts") or 0
    key=digest(json.dumps(pin).encode())
    tag=q.one("SELECT tag FROM cache WHERE pin=?",(key,))
    raw,newtag=fetch(tag)
    ok=False
    if raw is not None:
        if not parse(pin,pin,raw):raise ValueError("untrusted manifest")
        ok=q.admit(pin,pin,raw,q.pending() or "poll")
    with q.tx():
        q.sql("INSERT OR REPLACE INTO cache VALUES(?,?)",(key,newtag))
        q.sql("UPDATE receipts SET processed=1 WHERE rowid<=?",(boundary,))
    return ok
