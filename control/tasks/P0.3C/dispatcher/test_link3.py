import json, tempfile, time, unittest, threading
from pathlib import Path
from unittest.mock import Mock
from link3 import Link, KEY, Pin, digest, MANIFEST, REPO, status, Pool
from publisher3 import Report, BRANCH, PATH, Conflict, publish

COMMIT="a"*40
HEAD="b"*40
BASE="c"*40
S=dict(team="T",sender="U",channel="C",app_id="A",bot_user="B")

class Cases(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root=Path(d.name)
        self.m=dict(task="P0.3C-003",revision=3,action="proof",scope="fixture",
                    resources=["third-proof"],priority=0,dependencies=[],expires=int(time.time())+600)
        self.raw=json.dumps(self.m).encode()
        self.p=Pin(REPO,"softify-control",MANIFEST,COMMIT,digest(self.raw),self.m["expires"])
        self.reopen()
        self.ts="%.6f"%time.time()
        self.payload=dict(event_id="Ev1",api_app_id="A",type="event_callback",team_id="T",
                          event=dict(ts=self.ts,type="app_mention",user="U",channel="C"))
        self.send=Mock(return_value=self.ts)
        self.put=Mock(return_value=HEAD)

    def reopen(self):
        self.q=Link(self.root/"new.db",self.p)
        self.addCleanup(self.q.db.close)
        self.q.recover()

    def wake(self):
        return self.q.accept(S,self.payload,float(self.ts)-2,lambda:None)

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
            self.assertFalse(self.q.accept(S,e,time.time()-5,lambda:None))
        self.assertFalse(self.q.accept(S,self.payload,None,lambda:None))

    def test_pin(self):
        self.wake()
        for update in [dict(task="other"),dict(resources=["other"]),dict(expires=1),dict(action="exec")]:
            raw=json.dumps(dict(self.m,**update)).encode()
            with self.assertRaises(ValueError):self.q.sync(raw)
        self.assertIsNone(self.q.status(KEY))

    def test_concurrent(self):
        def receive():
            q=Link(self.root/"new.db",self.p)
            try:return q.accept(S,self.payload,float(self.ts)-1,lambda:None)
            finally:q.db.close()
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(2) as ex:self.assertEqual(sum(ex.map(lambda _:receive(),range(2))),1)
        self.q.sync(self.raw)
        self.q.claim()
        self.assertFalse(self.wake())
        self.payload["event_id"]="Ev2"
        self.assertFalse(self.wake())
        self.assertEqual(self.q.sql("select id,stamp from signal3").fetchall(),[("Ev1",self.ts)])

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
        self.assertEqual(self.q.one("select delivered from result3"),self.ts)
        self.assertEqual(self.q.one("select ref from outbox"),HEAD)

    def test_loop(self):
        import link3
        from unittest.mock import patch
        stop=threading.Event()
        adapter=Mock(armed=None,ready=threading.Event(),stop=threading.Event(),wake=threading.Event())
        adapter.loop=adapter.stop.wait
        policy=dict(pin=self.p._asdict(),approved=True,limit=1,timeout=5,socket_path="stub")
        errors=[]
        def start():
            try:link3.run(self.root,policy,S,stop)
            except Exception as ex:errors.append(ex)
        def wait(pred):
            for _ in range(130):
                if errors:raise errors[0]
                if pred():return
                time.sleep(.05)
            self.fail("loop timeout")
        with patch.object(link3,"Listener",return_value=adapter),patch.object(link3,"published",return_value=self.raw), \
             patch.object(link3,"arm",return_value=float(self.ts)-1),patch.object(link3,"submit",return_value=HEAD), \
             patch.object(link3,"post",return_value=self.ts) as sent:
            t=threading.Thread(target=start)
            t.start()
            try:
                wait(lambda:(self.root/"health.json").exists())
                self.assertIsNone(self.q.status(KEY))
                adapter.ready.set()
                wait(lambda:adapter.armed)
                self.assertTrue(self.wake())
                adapter.wake.set()
                wait(lambda:self.q.one("select state from outbox")=="sent")
                sent.assert_called_once()
                adapter.ready.clear()
                wait(lambda:not status(self.root)["connected"])
                adapter.ready.set()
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
        from link3 import arm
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

    def test_mismatch(self):
        self.api.read.return_value=b"wrong"
        with self.assertRaises(Conflict):publish(self.api,self.r,BASE)

    def test_identity(self):
        self.api.verify.return_value=False
        with self.assertRaises(Conflict):publish(self.api,self.r,BASE)

    def test_paths(self):
        for ref,path in [("main",PATH),("softify-control",PATH),(BRANCH,"../other"),(BRANCH,PATH+"/x")]:
            with self.assertRaises(Conflict):publish(self.api,self.r,BASE,ref,path)
        self.api.create.assert_not_called()

    def test_schema(self):
        for value in ["","d"*25,"../bad","a"*24+"\n","https://example.org"]:
            with self.assertRaises(Conflict):Report(COMMIT,value).body()

    def test_github_adapter(self):
        from publisher3 import Github
        api=Github("synthetic",42)
        api.call=Mock(return_value={"sha":HEAD,"parents":[{"sha":BASE}],"author":{"id":42},
                        "committer":{"id":42},"files":[{"filename":PATH,"status":"added"}]})
        self.assertTrue(api.verify(HEAD,BASE))
        api.call.return_value["files"].append({"filename":"other","status":"added"})
        self.assertFalse(api.verify(HEAD,BASE))
        api.create(self.r.body())
        path,data,method=api.call.call_args.args
        self.assertEqual((path,data["branch"],method),("contents/"+PATH,BRANCH,"PUT"))
        self.assertNotIn("sha",data)

    def test_broker_isolation(self):
        import socket,os
        from publisher3 import exchange
        a,b=socket.socketpair()
        with a,b:
            with self.assertRaises(Conflict):
                exchange(a,dict(listener_uid=os.getuid()+1,approved=True))
            with self.assertRaises(Conflict):
                exchange(a,dict(listener_uid=os.getuid(),approved=False))

    def test_signing(self):
        from publisher3 import token
        from unittest.mock import patch
        from cryptography.hazmat.primitives.asymmetric import rsa
        from cryptography.hazmat.primitives.serialization import Encoding,PrivateFormat,NoEncryption
        key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        pem=key.private_bytes(Encoding.PEM,PrivateFormat.PKCS8,NoEncryption())
        permissions=dict(contents="write",metadata="read")
        info=dict(id=1,repository_selection="selected",permissions=permissions)
        with patch("publisher3.request",side_effect=[info,dict(permissions=permissions,token="stub")]) as call:
            self.assertEqual(token(dict(app=2,installation=1),pem),"stub")
            self.assertEqual(call.call_args.args[2],dict(repositories=["softify"],permissions=permissions))
        with patch("publisher3.request",return_value=dict(info,repository_selection="all")):
            with self.assertRaises(Conflict):token(dict(app=2,installation=1),pem)
