"""Only an operator-installed local pin enables a single proof."""
import http.client
import json
import logging
from pathlib import Path
import re
import sys
import threading
import time
from queue_core import Pin,Queue,receive,reconcile

class Throttle(Exception):
    def __init__(self,seconds):
        self.delay=max(30,int(seconds))

def canonical(p,etag):
    # Direct TLS to a single origin, no redirects, helpers or ambient credentials.
    if not (re.fullmatch(r"[A-Za-z0-9_-]+/[A-Za-z0-9_-]+",p.repo)
            and re.fullmatch("[a-f0-9]{40}",p.commit)
            and p.branch=="softify-control"
            and p.path=="control/tasks/P0.3C/fixture-002.json"):
        raise ValueError()
    c=http.client.HTTPSConnection("raw.githubusercontent.com",timeout=8)
    try:
        headers={"If-None-Match":etag} if etag else {}
        c.request("GET",f"/{p.repo}/{p.commit}/{p.path}",headers=headers)
        result=c.getresponse()
        if result.status==304 and etag:return None,etag
        if result.status==429:raise Throttle(result.getheader("Retry-After","60"))
        if result.status!=200:raise ValueError()
        return result.read(4097),result.getheader("ETag")
    finally:c.close()

class Poll:
    def __init__(self,interval=300):
        if not 30<=interval<=3600:raise ValueError()
        self.period=interval
        self.next=self.floor=self.errors=0

    def run(self,q,pin,fetch,now):
        if now<self.floor or (now<self.next and not q.pending()):return "idle"
        self.floor=now+10
        try:
            result=reconcile(q,pin,fetch)
        except Exception as ex:
            self.errors=min(self.errors+1,6)
            self.floor=now+max(10*2**self.errors,getattr(ex,"delay",0))
            q.log(None,"fetch-deferred")
            return "deferred"
        self.errors=0
        self.next=now+self.period
        q.log(None,"admitted" if result else "checked")
        return "admitted" if result else "checked"

def handle(q,client,req,team,channel,respond):
    def ack():
        client.send_socket_mode_response(respond(envelope_id=req.envelope_id))
    if req.type!="events_api":
        ack()
        return False
    return receive(q,req.payload,team,channel,ack)

def deliver(q,send):
    row=q.send_claim()
    if not row:return
    k,event,fence,ref=row
    try:
        ok=send(k,ref,q.status(k))
    except Throttle as ex:
        q.delivery(k,"retry",ex.delay)
    except Exception:
        q.delivery(k,"ambiguous")
    else:
        q.delivery(k,"sent" if ok else "ambiguous")

class Adapter:
    def __init__(self,db,settings,repo,report):
        self.db,self.settings,self.repo,self.report=db,settings,repo,report
        self.client=None
        self.web=None
        self.stop=threading.Event()
        self.ready=threading.Event()
        self.wake=threading.Event()

    def connect(self):
        from slack_sdk import WebClient
        from slack_sdk.socket_mode import SocketModeClient
        from slack_sdk.socket_mode.response import SocketModeResponse
        s=self.settings
        if not s["app"].startswith("xapp-") or not s["bot"].startswith("xoxb-"):raise ValueError()
        web=WebClient(token=s["bot"],timeout=5,retry_handlers=[])
        me=web.auth_test()
        if me.get("team_id")!=s["team"] or me.get("user_id")!=s["bot_user"] or not me.get("bot_id"):
            raise ValueError()
        room=web.conversations_info(channel=s["channel"])["channel"]
        if not room.get("is_member") or not room.get("is_private") or room.get("is_ext_shared"):
            raise ValueError()
        client=SocketModeClient(app_token=s["app"],web_client=web,concurrency=1,
                                auto_reconnect_enabled=False)
        def on_event(c,req):
            if req.payload.get("api_app_id")!=s["app_id"]:
                c.send_socket_mode_response(SocketModeResponse(envelope_id=req.envelope_id))
                return
            q=Queue(self.db)
            try:
                if handle(q,c,req,s["team"],s["channel"],SocketModeResponse):
                    self.wake.set()
            finally:q.db.close()
        client.socket_mode_request_listeners.append(on_event)
        self.client=client
        client.connect()
        self.web=web

    def loop(self):
        delay=2
        while not self.stop.is_set():
            try:
                self.connect()
                self.ready.set()
                while not self.stop.wait(1) and self.client.is_connected():
                    delay=2
            except Exception as exc:
                r=getattr(exc,"response",None)
                if getattr(r,"status_code",0)==429:
                    delay=max(delay,int(r.headers.get("Retry-After","60")))
            finally:
                self.ready.clear()
                if self.client:
                    try:self.client.close()
                    except Exception:pass
            if self.stop.wait(delay):break
            delay=min(300,delay*2)

    def send(self,key,ref,status):
        if not re.fullmatch("[a-f0-9]{40}",ref):raise ValueError()
        url=f"https://github.com/{self.repo}/blob/{ref}/{self.report}"
        try:
            result=self.web.chat_postMessage(channel=self.settings["channel"],
                text=f"Fixture {key} {status} {ref} {url}",unfurl_links=False,unfurl_media=False)
        except Exception as exc:
            response=getattr(exc,"response",None)
            if getattr(response,"status_code",0)==429:
                raise Throttle(response.headers.get("Retry-After","60"))
            raise
        return bool(result.get("ok") and result.get("ts") and result.get("channel")==self.settings["channel"])
