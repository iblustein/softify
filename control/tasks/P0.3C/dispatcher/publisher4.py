"""Single-purpose broker. Run under a separate service account with socket activation."""
import base64
import hashlib
import http.client
import json
import os
import re
import socket
import struct
import sys
import time
from pathlib import Path
from typing import NamedTuple

REPO="iblustein/softify"
BRANCH="softify-reports"
PATH="control/tasks/P0.3C/reports/implementer/004-link.md"

class Conflict(Exception):
    pass

def require(ok):
    if not ok:
        raise Conflict()

def sha(s):
    require(isinstance(s,str) and re.fullmatch("[0-9a-f]{40}",s))
    return s

class Report(NamedTuple):
    candidate:str
    correlation:str

    def body(self):
        sha(self.candidate)
        require(re.fullmatch("[0-9a-f]{24}",self.correlation))
        data=("# P0.3C | Attempt 004 Stage B | LINK\n\n"
              "Deterministic remote service | implementer | PASS for fixture only\n\n"
              f"Candidate `{self.candidate}`\n\nCorrelation `{self.correlation}`\n\n"
              "Verified one pinned deterministic result and proof. One passed, zero failed, "
              "zero skipped. Self-reported. Delivery and independent acceptance pending ARCHITECT review.\n").encode()
        require(len(data)<=512 and not re.search(rb"(?i)https?:|@|xox.|gh[pousr]_|-----|[0-9a-f]{41}",data))
        return data

def publish(api,report,base,branch=BRANCH,path=PATH,*,create=True):
    require(branch==BRANCH and path==PATH and type(report) is Report)
    data=report.body()
    head=sha(api.head())
    if head==sha(base):
        if create is not True:raise TimeoutError()
        # Contents create omits blob sha. GitHub rejects replacement of an existing file.
        api.create(data)
        head=sha(api.head())
        if head==base:
            raise TimeoutError()
    require(api.verify(head,base) and api.read(head)==data and api.head()==head)
    return head

def encode(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=")

def request(path,auth,data=None,method="GET"):
    conn=http.client.HTTPSConnection("api.github.com",timeout=7)
    try:
        conn.request(method,path,json.dumps(data).encode() if data else None,
                     {"User-Agent":"LINK-reporter","Authorization":"Bearer "+auth,
                      "Content-Type":"application/json","Accept":"application/vnd.github+json"})
        r=conn.getresponse()
        if r.status not in (200,201):
            raise OSError()
        raw=r.read(262145)
        require(len(raw)<=262144)
        return json.loads(raw)
    finally:
        conn.close()

def token(config,pem):
    from cryptography.hazmat.primitives import hashes,serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    now=int(time.time())
    claims=dict(iss=str(int(config["app"])),iat=now-60,exp=now+300)
    data=encode(b'{"alg":"RS256","typ":"JWT"}')+b"."+encode(json.dumps(claims).encode())
    signer=serialization.load_pem_private_key(pem,password=None)
    jwt=(data+b"."+encode(signer.sign(data,padding.PKCS1v15(),hashes.SHA256()))).decode()
    installation=int(config["installation"])
    info=request(f"/repos/{REPO}/installation",jwt)
    require(info["id"]==installation and info["repository_selection"]=="selected")
    permissions={"contents":"write","metadata":"read"}
    require(info["permissions"]==permissions)
    grant=request(f"/app/installations/{installation}/access_tokens",jwt,
                  {"repositories":["softify"],"permissions":permissions},"POST")
    require(grant["permissions"]==permissions)
    return grant["token"]

class Github:
    def __init__(self,auth,bot):
        self.auth,self.bot=auth,bot

    def call(self,suffix,*args):
        return request(f"/repos/{REPO}/"+suffix,self.auth,*args)

    def head(self):
        return self.call("git/ref/heads/"+BRANCH)["object"]["sha"]

    def create(self,data):
        self.call("contents/"+PATH,dict(branch=BRANCH,message="P0.3C - Record LINK fixture 004",
                  content=base64.b64encode(data).decode()),"PUT")

    def verify(self,head,base):
        c=self.call("commits/"+sha(head))
        return (c["sha"]==head and [p["sha"] for p in c["parents"]]==[base]
                and c["author"]["id"]==c["committer"]["id"]==self.bot
                and [(f["filename"],f["status"]) for f in c["files"]]==[(PATH,"added")])

    def read(self,head):
        f=self.call(f"contents/{PATH}?ref={sha(head)}")
        require(f["path"]==PATH and f["type"]=="file" and f["size"]<=512 and f["encoding"]=="base64")
        return base64.b64decode(f["content"])

def exchange(stream,policy):
    uid=struct.unpack("3i",stream.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))[1]
    require(uid==policy["listener_uid"] and uid!=0 and policy["approved"] is True)
    stream.settimeout(5)
    raw=stream.makefile("rb").read(26)
    require(len(raw)==25 and raw[:1] in (b"C",b"R"))
    report=Report(policy["candidate"],raw[1:].decode("ascii"))
    report.body()
    root=Path(os.environ["CREDENTIALS_DIRECTORY"])
    auth=token(policy,(root/"signer").read_bytes())
    head=publish(Github(auth,policy["bot"]),report,policy["base"],create=raw[:1]==b"C")
    stream.sendall((head+hashlib.sha256(report.body()).hexdigest()).encode())

def broker():
    require(os.getuid()!=0)
    with socket.socket(fileno=0) as stream:
        try:
            exchange(stream,json.loads((Path(os.environ["CREDENTIALS_DIRECTORY"])/"broker").read_bytes()))
        except Conflict:
            stream.sendall(b"conflict")
        except Exception:
            return

def submit(report,address,create):
    with socket.socket(socket.AF_UNIX) as client:
        client.settimeout(85)
        client.connect(address)
        client.sendall((b"C" if create is True else b"R")+report.correlation.encode())
        client.shutdown(socket.SHUT_WR)
        result=client.makefile("rb").read(105)
    if result==b"conflict":
        raise Conflict()
    if len(result)!=104:
        raise OSError()
    require(result[40:]==hashlib.sha256(report.body()).hexdigest().encode())
    return sha(result[:40].decode())

if __name__=="__main__":
    broker()
