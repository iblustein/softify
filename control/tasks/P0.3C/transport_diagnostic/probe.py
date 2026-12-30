"""Bounded Slack receipt diagnostic. No execution or publishing dependencies."""
import json
import logging
import os
from pathlib import Path
import re
import signal
import sqlite3
import sys
import threading
import time

sys.path.insert(0,str(Path(__file__).with_name("sdk.whl")))
from slack_sdk import WebClient
from slack_sdk.socket_mode import SocketModeClient
from slack_sdk.socket_mode.request import SocketModeRequest
from slack_sdk.socket_mode.response import SocketModeResponse

def field(value,pattern):
    return value if isinstance(value,str) and re.fullmatch(pattern,value) else None

def ident(value):
    return field(value,r"[A-Za-z0-9][A-Za-z0-9_.-]{0,47}")

class Probe:
    def __init__(self,path,settings,clock=time.time):
        self.s=settings
        self.clock=clock
        self.start=clock()
        self.valid=threading.Event()
        self.drop=threading.Event()
        self.lock=threading.RLock()
        self.db=sqlite3.connect(path,isolation_level=None,check_same_thread=False)
        self.db.executescript("""
          pragma synchronous=FULL;
          create table if not exists trace(seq integer primary key,observed real,stage text,
              envelope text,eid text,stamp text,retry integer);
          create trigger if not exists trim after insert on trace begin
              delete from trace where seq<=new.seq-256;
          end;
          create table if not exists receipt(slot integer primary key check(slot=1),
              observed real,envelope text,eid text,stamp text);
        """)

    def mark(self,stage,meta=(None,None,None,None)):
        with self.lock:
            self.db.execute("insert into trace values(null,?,?,?,?,?,?)",(self.clock(),stage,*meta))

    def category(self,p,e,eid,stamp):
        if not self.valid.is_set():return "connection"
        if p.get("type")!="event_callback":return "callback"
        if p.get("api_app_id")!=self.s["app_id"]:return "application"
        if p.get("team_id")!=self.s["team"]:return "team"
        if e.get("channel")!=self.s["channel"]:return "channel"
        if e.get("user")!=self.s["sender"] or e.get("user")==self.s["bot_user"]:return "sender"
        if e.get("type")!="app_mention":return "type"
        if not eid:return "event_id"
        now=self.clock()
        if not stamp or not max(self.start,now-120)<float(stamp)<=now+3:return "timestamp"
        for key in ("bot_id","bot_profile","subtype","app_id","hidden"):
            if key in e:return key
        return None

    def handle(self,raw,ack):
        with self.lock:
            try:
                self.mark("arrival")
                self.process(json.loads(raw),ack)
            except (ValueError,TypeError,RecursionError):
                self.mark("parse_error")
            except sqlite3.Error:
                try:self.mark("store_error")
                except sqlite3.Error:self.drop.set()
            except Exception:
                self.mark("callback_error")

    def process(self,m,ack):
        if not isinstance(m,dict):
            self.mark("malformed")
            return
        if m.get("type")=="hello":
            self.valid.clear()
            info=m.get("connection_info")
            if not isinstance(info,dict) or info.get("app_id")!=self.s["app_id"]:
                self.mark("hello_mismatch")
            elif m.get("num_connections")!=1:
                self.mark("connection_count_unverified")
            else:
                self.mark("hello_single")
                self.valid.set()
            return
        if m.get("type")=="disconnect":
            self.valid.clear()
            self.mark("disconnect")
            self.drop.set()
            return
        env=field(m.get("envelope_id"),r"[A-Za-z0-9_-]{1,100}")
        if not env:
            self.mark("missing_envelope")
            return
        req=SocketModeRequest.from_dict(m)
        p=m.get("payload")
        p=p if isinstance(p,dict) else {}
        e=p.get("event")
        e=e if isinstance(e,dict) else {}
        eid=ident(p.get("event_id"))
        stamp=field(e.get("ts"),r"[0-9]{10}\.[0-9]{6}")
        retry=m.get("retry_attempt")
        meta=(env,eid,stamp,retry if type(retry)==int and 0<=retry<=999 else None)
        self.mark("envelope",meta)
        reason="envelope" if not req or req.type!="events_api" else self.category(p,e,eid,stamp)
        if reason:
            self.mark("reject_"+reason,meta)
        else:
            old=self.db.execute("select eid,stamp from receipt").fetchone()
            if old:
                self.mark("duplicate" if old==(eid,stamp) else "occupied",meta)
            else:
                self.mark("accepted",meta)
                self.db.execute("insert into receipt values(1,?,?,?,?)",(self.clock(),env,eid,stamp))
                self.mark("persisted",meta)
        try:ack(env)
        except Exception:self.mark("ack_error",meta)
        else:self.mark("ack_sent",meta)

def verify(web,s):
    me=web.auth_test()
    scopes={k.lower():v for k,v in me.headers.items()}.get("x-oauth-scopes","")
    room=web.conversations_info(channel=s["channel"])["channel"]
    page=web.users_conversations(types="private_channel",exclude_archived=False,limit=100)
    if not (me["team_id"]==s["team"] and me["user_id"]==s["bot_user"]!=s["sender"]
            and me["bot_id"] and room["id"]==s["channel"] and room["is_member"] is True
            and room["is_private"] is True and room["is_ext_shared"] is False
            and not room.get("is_shared") and not room.get("is_archived")
            and [c["id"] for c in page["channels"]]==[s["channel"]]
            and not page.get("response_metadata",{}).get("next_cursor")
            and set(scopes.replace(" ","").split(","))=={"groups:read","app_mentions:read","chat:write"}):
        raise PermissionError()

def session(probe,stop):
    s=probe.s
    web=WebClient(token=s["bot"],timeout=6,retry_handlers=[])
    verify(web,s)
    probe.mark("identity_ok")
    probe.drop.clear()
    probe.valid.clear()
    active=threading.Event()
    active.set()
    def raw(message):
        if active.is_set():
            probe.handle(message,lambda env:client.send_socket_mode_response(SocketModeResponse(envelope_id=env)))
    client=SocketModeClient(app_token=s["app"],web_client=web,concurrency=1,
        auto_reconnect_enabled=False,on_message_listeners=[raw],
        on_error_listeners=[lambda _:probe.mark("socket_error")])
    try:
        client.connect()
        if not probe.valid.wait(10) or not client.is_connected():
            raise ConnectionError()
        probe.mark("connected")
        while not stop.wait(1):
            if probe.drop.is_set() or not probe.valid.is_set() or not client.is_connected():
                break
    finally:
        active.clear()
        probe.valid.clear()
        client.close()
        probe.mark("closed")

def main(factory=Probe):
    logging.disable(logging.CRITICAL)
    if os.getuid()==0 or len(sys.argv)!=1:raise PermissionError()
    os.umask(0o077)
    s=json.loads((Path(os.environ["CREDENTIALS_DIRECTORY"])/"socket").read_bytes())
    if not all(s[k] for k in ("sender","app_id","bot_user","team","channel","app","bot")):
        raise ValueError()
    probe=factory("transport.db",s)
    stop=threading.Event()
    for sig in (signal.SIGTERM,signal.SIGINT):
        signal.signal(sig,lambda *_:stop.set())
    delay=2
    while not stop.is_set():
        start=time.monotonic()
        probe.mark("connecting")
        try:session(probe,stop)
        except PermissionError:
            probe.mark("identity_error")
            return
        except Exception:probe.mark("connection_error")
        if time.monotonic()-start>60:delay=2
        if stop.wait(delay):break
        probe.mark("reconnect")
        delay=min(120,delay*2)
    probe.mark("stopped")

if __name__=="__main__":main()
