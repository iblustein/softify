import json, tempfile, time, unittest, threading
from pathlib import Path
from unittest.mock import Mock
from link5 import Transport, Link, KEY, Pin, digest, MANIFEST, REPO, status, Pool
from publisher5 import Report, BRANCH, PATH, Conflict, publish

COMMIT="a"*40
HEAD="b"*40
BASE="c"*40
S=dict(team="T",sender="U",channel="C",app_id="A",bot_user="B",origin="ATEST000001")

class Cases(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root=Path(d.name)
        self.m=dict(task="P0.3C-005",revision=5,action="proof",scope="fixture",
                    resources=["fifth-proof"],priority=0,dependencies=[],expires=int(time.time())+600)
        self.raw=json.dumps(self.m).encode()
        self.p=Pin(REPO,"softify-control",MANIFEST,COMMIT,digest(self.raw),self.m["expires"])
        self.reopen()
        self.transport=Transport(self.root/"transport.db",S,self.p)
        self.addCleanup(self.transport.db.close)
        self.transport.valid.set()
        self.transport.armed=time.time()-2
        self.ts="%.6f"%time.time()
        self.payload=dict(event_id="Ev1",api_app_id="A",type="event_callback",team_id="T",
                          event=dict(app_id=S["origin"],ts=self.ts,type="app_mention",user="U",channel="C"))
        self.send=Mock(return_value=self.ts)
        self.put=Mock(return_value=HEAD)

    def reopen(self):
        self.q=Link(self.root/"queue5.db",self.p)
        self.addCleanup(self.q.db.close)
        self.q.recover()

    def wake(self):
        self.frame(self.payload)
        return self.q.collect(self.transport)

    def frame(self,p,ack=lambda env:None):
        self.transport.handle(json.dumps(dict(type="events_api",envelope_id="env-4",payload=p)),ack)

    def test_no_ack(self):
        self.frame(self.payload,Mock(side_effect=TimeoutError))
        self.assertFalse(self.q.collect(self.transport))
        self.q.sync(self.raw)
        self.assertIsNone(self.q.status(KEY))

    def test_origin_and_scope(self):
        for key,value in dict(app_id="AOTHER00001",bot_profile={},hidden=False,bot_id="other",subtype="bot_message").items():
            self.frame(dict(self.payload,event=dict(self.payload["event"],**{key:value})))
        self.assertFalse(self.q.collect(self.transport))
        self.assertTrue(self.wake())
        self.assertEqual(self.q.one("select envelope from signal5"),"env-4")
        self.assertEqual(self.q.one("select origin from signal5"),"matched")

    def test_wrong_binding(self):
        self.frame(self.payload)
        self.transport.db.execute("update handoff set pin='other'")
        with self.assertRaises(Conflict):self.q.collect(self.transport)
        self.assertIsNone(self.q.pending())

    def test_pre_ready(self):
        self.transport.armed=float(self.ts)+1
        self.assertFalse(self.wake())
        self.assertIsNone(self.q.pending())

    def test_old_revision(self):
        old=json.dumps(dict(self.m,revision=3,task="P0.3C-003",resources=["third-proof"])).encode()
        from link5 import validate
        with self.assertRaises(ValueError):validate(self.p._replace(sha=digest(old)),old)
        with self.assertRaises(Conflict):Link(self.root/"bad",self.p._replace(path="control/tasks/P0.3C/fixture-003.json"))

    def queue(self):
        self.assertTrue(self.wake())
        self.q.sync(self.raw)
        self.assertEqual(self.q.status(KEY),"queued")

    def result(self):
        self.queue()
        c=self.q.claim()
        (self.root/c.fence).mkdir()
        (self.root/c.fence/"proof").write_bytes(b"fixture complete\n")
        self.q.finish(c,"succeeded")

    def flush(self):
        self.q.flush(self.put,self.send)
        return self.q.one("select state from outbox")

    def test_idle_disconnect(self):
        for online in (True,False,True):
            self.q.sync(self.raw)
            self.q.health(online,True)
            self.assertEqual(status(self.root)["connected"],online)
            self.assertIsNone(self.q.status(KEY))

    def test_bad_events(self):
        for k,v in dict(user="X",channel="X",bot_id="B",ts="nan",subtype="bot_message").items():
            e=dict(self.payload,event=dict(self.payload["event"],**{k:v}))
            self.frame(e)
            self.assertFalse(self.q.collect(self.transport))
        self.transport.armed=None
        self.assertFalse(self.wake())

    def test_pin(self):
        self.wake()
        for update in [dict(task="other"),dict(resources=["other"]),dict(expires=1),dict(action="exec")]:
            raw=json.dumps(dict(self.m,**update)).encode()
            with self.assertRaises(ValueError):self.q.sync(raw)
        self.assertIsNone(self.q.status(KEY))

    def test_concurrent(self):
        def receive():
            q=Link(self.root/"queue5.db",self.p)
            try:
                self.frame(self.payload)
                return q.collect(self.transport)
            finally:q.db.close()
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(2) as ex:self.assertEqual(sum(ex.map(lambda _:receive(),range(2))),1)
        self.q.sync(self.raw)
        self.q.claim()
        self.assertFalse(self.wake())
        self.payload["event_id"]="Ev2"
        self.assertFalse(self.wake())
        self.assertEqual(self.q.sql("select id,stamp from signal5").fetchall(),[("Ev1",self.ts)])

    def test_restart_running(self):
        self.queue()
        self.reopen()
        self.assertTrue(self.q.claim())
        self.reopen()
        self.assertEqual(self.q.status(KEY),"uncertain")
        self.assertFalse(self.q.claim())
        self.flush()
        self.put.assert_not_called()

    def test_worker(self):
        self.queue()
        pool=Pool(self.q,self.root)
        self.addCleanup(pool.close)
        for _ in range(160):
            pool.step()
            if self.q.status(KEY)=="succeeded":break
            time.sleep(.05)
        self.assertEqual(self.q.status(KEY),"succeeded")
        self.assertEqual(self.q.one("select count(*) from locks"),0)
        self.assertEqual(self.flush(),"sent")
        self.reopen()
        self.q.sync(self.raw)
        self.assertEqual(self.flush(),"sent")
        self.assertFalse(self.wake())
        self.send.assert_called_once()
        self.put.assert_called_once()

    def test_bad_proof(self):
        self.result()
        next(self.root.glob("*/proof")).unlink()
        with self.assertRaises(ValueError):self.flush()
        self.put.assert_not_called()

    def test_retry(self):
        self.result()
        self.put.side_effect=TimeoutError
        for _ in range(10):
            self.flush()
            self.q.sql("update outbox set due=0")
        self.assertEqual(self.put.call_count,4)
        self.assertEqual([x.args[1] for x in self.put.call_args_list],[True,False,False,False])
        self.send.assert_not_called()

    def test_ambiguous(self):
        self.result()
        self.send.side_effect=TimeoutError
        self.assertEqual(self.flush(),"ambiguous")
        self.reopen()
        self.assertEqual(self.flush(),"ambiguous")
        self.send.assert_called_once()

    def test_crash_sending(self):
        self.result()
        self.q.sql("update outbox set state='sending'")
        self.reopen()
        self.assertEqual(self.flush(),"ambiguous")
        self.send.assert_not_called()

    def test_conflict(self):
        self.result()
        self.put.side_effect=Conflict
        self.assertEqual(self.flush(),"conflict")
        self.send.assert_not_called()

    def test_expired(self):
        from unittest.mock import patch
        self.queue()
        with patch("time.time",return_value=self.p.expires+1):
            self.assertFalse(self.q.claim())
            self.assertEqual(self.q.status(KEY),"blocked")

    def test_restart_complete_pending(self):
        self.result()
        self.reopen()
        self.assertEqual(self.flush(),"sent")
        self.assertEqual(self.q.one("select delivered from result5"),self.ts)
        self.assertEqual(self.q.one("select ref from outbox"),HEAD)

    def test_loop(self):
        import link5
        from unittest.mock import patch
        stop=threading.Event()
        adapter=self.transport
        adapter.armed=None
        adapter.valid.clear()
        adapter.loop=adapter.stop.wait
        policy=dict(pin=self.p._asdict(),approved=True,limit=1,timeout=5,socket_path="stub")
        errors=[]
        def start():
            try:link5.run(self.root,policy,S,stop)
            except Exception as ex:errors.append(ex)
        def wait(pred):
            for _ in range(130):
                if errors:raise errors[0]
                if pred():return
                time.sleep(.05)
            self.fail("loop timeout")
        with patch.object(link5,"Transport",return_value=adapter),patch.object(link5,"published",return_value=self.raw), \
             patch.object(link5,"arm",return_value=float(self.ts)-1),patch.object(link5,"submit",return_value=HEAD), \
             patch.object(link5,"post",return_value=self.ts) as sent:
            t=threading.Thread(target=start)
            t.start()
            try:
                wait(lambda:(self.root/"health.json").exists())
                self.assertIsNone(self.q.status(KEY))
                adapter.valid.set()
                wait(lambda:adapter.armed)
                self.payload["event"]["ts"]="%.6f"%time.time()
                self.frame(self.payload)
                wait(lambda:self.q.one("select state from outbox")=="sent")
                sent.assert_called_once()
                adapter.valid.clear()
                wait(lambda:not status(self.root)["connected"])
                adapter.valid.set()
                wait(lambda:status(self.root)["connected"])
                self.assertTrue(t.is_alive())
                self.assertFalse(status(self.root)["ready"])
                self.assertEqual(status(self.root)["attempts"],1)
            finally:
                stop.set()
                t.join(3)
            self.assertFalse(t.is_alive())
            self.assertFalse(errors)

    def test_readiness(self):
        from link5 import arm
        listener=Mock(settings=S)
        listener.web.chat_postMessage.return_value=dict(ok=True,channel="C",ts=self.ts)
        policy=dict(ready_ref=HEAD,ready_digest=digest(b"approved"))
        with self.assertRaises(Conflict):arm(self.q,listener,policy,lambda *a:b"wrong")
        listener.web.chat_postMessage.assert_not_called()
        for _ in range(2):
            self.assertEqual(arm(self.q,listener,policy,lambda *a:b"approved"),float(self.ts))
        listener.web.chat_postMessage.assert_called_once()

class Publishing(unittest.TestCase):
    def setUp(self):
        self.r=Report(COMMIT,"d"*24)
        self.api=Mock()
        self.api.head.side_effect=[BASE,HEAD,HEAD,HEAD]
        self.api.read.return_value=self.r.body()
        self.api.verify.return_value=True

    def test_crash_after_put(self):
        self.api.create.side_effect=TimeoutError
        with self.assertRaises(TimeoutError):publish(self.api,self.r,BASE)
        self.assertEqual(publish(self.api,self.r,BASE),HEAD)
        self.api.create.assert_called_once()

    def test_read_only_recovery(self):
        with self.assertRaises(TimeoutError):
            publish(self.api,self.r,BASE,create=False)
        self.api.create.assert_not_called()
        self.assertEqual(publish(self.api,self.r,BASE,create=False),HEAD)
        self.api.create.assert_not_called()

    def test_mismatch(self):
        self.api.read.return_value=b"wrong"
        with self.assertRaises(Conflict):publish(self.api,self.r,BASE)

    def test_identity(self):
        self.api.verify.return_value=False
        with self.assertRaises(Conflict):publish(self.api,self.r,BASE)

    def test_paths(self):
        for ref,path in [("main",PATH),("softify-control",PATH),(BRANCH,PATH.replace("005","004")),(BRANCH,"../other"),(BRANCH,PATH+"/x")]:
            with self.assertRaises(Conflict):publish(self.api,self.r,BASE,ref,path)
        self.api.create.assert_not_called()

    def test_schema(self):
        for value in ["","d"*25,"../bad","a"*24+"\n","https://example.org"]:
            with self.assertRaises(Conflict):Report(COMMIT,value).body()

    def metadata(self):
        c=dict(sha=HEAD,parents=[dict(sha=BASE)],author=dict(id=42,type="Bot"),
               committer=dict(id=77,type="User"),files=[dict(filename=PATH,status="added")],
               commit=dict(verification=dict(verified=True,reason="valid",signature="sig",payload="payload")))
        obj=dict(oid=HEAD,author=dict(user=dict(databaseId=42)),
                 signature=dict(isValid=True,state="VALID",wasSignedByGitHub=True,
                                signer=dict(databaseId=77)))
        return c,obj

    def test_reproduce_distinct_committer(self):
        c,obj=self.metadata()
        self.assertFalse(c["author"]["id"]==c["committer"]["id"]==42)
        from publisher5 import provenance
        self.assertTrue(provenance(c,obj,HEAD,BASE,PATH,42,77))

    def test_negative_provenance(self):
        from publisher5 import provenance
        for field,value in [
            ("author.id",43),("author.type","User"),("committer.id",42),("committer.id",78),
            ("committer.type","Bot"),("author.id",None),("commit.verification.verified",False),
            ("commit.verification.verified",1),("commit.verification.reason","unsigned"),
            ("commit.verification.signature",None),("commit.verification.payload",""),
            ("sha","f"*40),("parents",[]),("parents",[dict(sha=HEAD)]),
            ("parents",[dict(sha=BASE)]*2),("files",[dict(filename="other",status="added")]),
            ("files",[dict(filename=PATH,status="modified")]),
            ("graph.oid",BASE),("graph.author.user.databaseId",43),
            ("graph.signature.isValid",False),("graph.signature.state","INVALID"),
            ("graph.signature.wasSignedByGitHub",False),("graph.signature.signer.databaseId",42),
            ("graph.signature.signer",None),("graph.signature",None)]:
            with self.subTest(field=field):
                c,obj=self.metadata()
                keys=field.split(".")
                target=dict(c,graph=obj)
                for k in keys[:-1]:target=target[k]
                target[keys[-1]]=value
                self.assertFalse(provenance(target,obj,HEAD,BASE,PATH,42,77))

    def test_changed_head(self):
        self.api.head.side_effect=[HEAD,BASE]
        with self.assertRaises(Conflict):publish(self.api,self.r,BASE,create=False)
        self.api.create.assert_not_called()

    def test_github_adapter(self):
        from publisher5 import Github
        api=Github("synthetic",42,77)
        c,obj=self.metadata()
        api.call=Mock(return_value=c)
        api.signed_commit=Mock(return_value=obj)
        self.assertTrue(api.verify(HEAD,BASE))
        c["files"].append({"filename":"other","status":"added"})
        self.assertFalse(api.verify(HEAD,BASE))
        api.create(self.r.body())
        path,data,method=api.call.call_args.args
        self.assertEqual((path,data["branch"],method),("contents/"+PATH,BRANCH,"PUT"))
        self.assertEqual(set(data),{"branch","message","content"})

    def test_broker_isolation(self):
        import socket,os
        from publisher5 import exchange
        a,b=socket.socketpair()
        with a,b:
            with self.assertRaises(Conflict):
                exchange(a,dict(listener_uid=os.getuid()+1,approved=True))
            with self.assertRaises(Conflict):
                exchange(a,dict(listener_uid=os.getuid(),approved=False))

    def test_signing(self):
        from publisher5 import token
        from unittest.mock import patch
        from cryptography.hazmat.primitives.asymmetric import rsa
        from cryptography.hazmat.primitives.serialization import Encoding,PrivateFormat,NoEncryption
        key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        pem=key.private_bytes(Encoding.PEM,PrivateFormat.PKCS8,NoEncryption())
        permissions=dict(contents="write",metadata="read")
        info=dict(id=1,repository_selection="selected",permissions=permissions)
        with patch("publisher5.request",side_effect=[info,dict(permissions=permissions,token="stub")]) as call:
            self.assertEqual(token(dict(app=2,installation=1),pem),"stub")
            self.assertEqual(call.call_args.args[2],dict(repositories=["softify"],permissions=permissions))
        with patch("publisher5.request",return_value=dict(info,repository_selection="all")):
            with self.assertRaises(Conflict):token(dict(app=2,installation=1),pem)

    def test_broker_protocol(self):
        import socket,os,publisher5
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as root,socket.socket(socket.AF_UNIX) as server:
            address=str(Path(root)/"test.sock")
            server.bind(address)
            server.listen()
            self.api.head.side_effect=[BASE,HEAD,HEAD,HEAD,HEAD]
            (Path(root)/"signer").write_bytes(b"synthetic")
            policy=dict(listener_uid=os.getuid(),approved=True,candidate=COMMIT,base=BASE,bot=11,platform=77)
            def serve():
                stream,_=server.accept()
                with stream:publisher5.exchange(stream,policy)
            with patch.dict(os.environ,CREDENTIALS_DIRECTORY=root),patch.object(publisher5,"token",return_value="stub"),patch.object(publisher5,"Github",return_value=self.api):
                for create in (True,False):
                    t=threading.Thread(target=serve,daemon=True)
                    t.start()
                    self.assertEqual(publisher5.submit(self.r,address,create),HEAD)
                    t.join(2)
                self.api.create.assert_called_once_with(self.r.body())
