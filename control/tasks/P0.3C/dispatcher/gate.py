"""Fixed second demonstration. Local policy is the only authority."""
import json
import re
import time
from queue_core import Pin,Queue,parse,receive,ident,digest

TASK="P0.3C-002"
KEY=TASK+":2"
RESOURCE="second-proof"
MANIFEST="control/tasks/P0.3C/fixture-002.json"
SCOPES={"groups:read","app_mentions:read","chat:write"}

class Gate(Queue):
    def __init__(self,path):
        super().__init__(path,slots=1,limit=1,resource_cap=1,first_revision=2)

def verify(s,me,room,channels,scopes):
    if not (me.get("team_id")==s["team"] and me.get("user_id")==s["bot_user"] and me.get("bot_id")
            and room.get("id")==s["channel"] and room.get("is_member") is True
            and room.get("is_private") is True and room.get("is_ext_shared") is False
            and not room.get("is_archived") and not room.get("is_shared")
            and channels==[s["channel"]] and scopes==SCOPES):
        raise ValueError("identity or membership mismatch")

def hello(s,message):
    return message.get("type")=="hello" and message.get("connection_info",{}).get("app_id")==s["app_id"]

def intake(q,s,p,armed,ack):
    e=p.get("event") if isinstance(p,dict) else None
    if not isinstance(e,dict):ack();return False
    try:stamp=float(e.get("ts",0))
    except (TypeError,ValueError):stamp=0
    now=time.time()
    if (not armed or not max(armed,now-120)<=stamp<=now+3 or p.get("type")!="event_callback"
        or p.get("api_app_id")!=s["app_id"] or e.get("user")!=s["sender"]
        or e.get("user")==s["bot_user"] or e.get("app_id")==s["app_id"]
        or e.get("bot_profile") or e.get("hidden") or e.get("bot_id") or e.get("subtype")
        or p.get("team_id")!=s["team"] or e.get("channel")!=s["channel"]
        or e.get("type")!="app_mention" or not ident(p.get("event_id"))):
        ack()
        q.log(None,"ignored-automated" if e.get("bot_id") or e.get("subtype") else "ignored")
        return False
    return receive(q,p,s["team"],s["channel"],ack)

def checked(pin,raw):
    m=parse(pin,pin,raw)
    if not (pin.path==MANIFEST and pin.branch=="softify-control" and m and
            m["task"]==TASK and m["revision"]==2 and m["resources"]==[RESOURCE]
            and not m["dependencies"] and m["priority"]==0):
        raise ValueError("unapproved")
    return m

def sync(q,pin,fetch):
    # Snapshot before I/O. Never consume a receipt that arrived during a poll.
    top=q.one("SELECT max(rowid) FROM receipts") or 0
    eid=q.one("SELECT id FROM receipts WHERE processed=0 AND rowid<=? ORDER BY rowid LIMIT 1",(top,))
    key=digest(json.dumps(pin).encode())
    tag=None if eid else q.one("SELECT tag FROM cache WHERE pin=?",(key,))
    raw,newtag=fetch(pin,tag)
    if raw is None:
        if not tag or eid:raise ValueError("full read required")
        return False
    checked(pin,raw)
    q.log(KEY,"wake-fetch" if eid else "poll-only")
    ok=bool(eid and q.admit(pin,pin,raw,eid))
    with q.tx():
        q.sql("INSERT OR REPLACE INTO cache VALUES(?,?)",(key,newtag))
        q.sql("UPDATE receipts SET processed=1 WHERE rowid<=?",(top,))
    return ok

def report_path(kind):
    if kind not in ("ready","complete"):raise ValueError()
    return "control/tasks/P0.3C/reports/verifier/"+("002-readiness.md" if kind=="ready" else "002.md")

def confirmed(ref,sha,kind,get):
    return bool(re.fullmatch("[0-9a-f]{40}",ref) and digest(get(ref,report_path(kind)))==sha)
