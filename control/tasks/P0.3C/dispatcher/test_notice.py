import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from gate import Gate,Pin,digest,report_path
from service import identity,notice

class Mock(dict):
    headers={'x-oauth-scopes':'groups:read,chat:write,app_mentions:read'}
    def auth_test(self):return self
    def conversations_info(self,**kw):
        return {"channel":dict(id="C",is_member=True,is_private=True,is_ext_shared=False)}
    def users_conversations(self,**kw):
        return {"channels":[{"id":"C"}]}
    def chat_postMessage(self,**kw):
        self.sent+=1
        self.text=kw["text"]
        if self.fail:raise TimeoutError()
        return dict(ok=True,channel="C",ts="100.0")

class Notices(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.q=Gate(Path(tmp.name)/"db")
        self.addCleanup(self.q.db.close)
        self.pin=Pin("example/repo","softify-control","fixture.json","b"*40,"d"*64,0)
        self.web=Mock(team_id="T",user_id="U",bot_id="B")
        self.web.sent=0
        self.web.fail=False
        self.s=dict(team="T",channel="C",bot_user="U")
        self.a=SimpleNamespace(web=self.web,settings=self.s)
        self.receipt=dict(ref="c"*40,sha=digest(b"approved"))
    def post(self,kind="ready",body=b"approved"):
        return notice(self.q,self.pin,self.a,kind,self.receipt,lambda *args:body)
    def test_scope(self):
        identity(self.web,self.s)
        self.web.headers={"x-oauth-scopes":"chat:write"}
        with self.assertRaises(ValueError):identity(self.web,self.s)
    def test_no_premature(self):
        with self.assertRaises(ValueError):self.post("complete")
        with self.assertRaises(ValueError):self.post(body=b"changed")
        self.assertEqual(self.web.sent,0)
    def test_readiness(self):
        self.assertEqual(self.post(),100)
        self.post()
        self.assertEqual(self.web.sent,1)
        self.assertIn(report_path("ready"),self.web.text)
        self.assertEqual(self.q.one("SELECT count(*) FROM jobs"),0)
    def test_ambiguous(self):
        self.web.fail=True
        with self.assertRaises(TimeoutError):self.post()
        with self.assertRaises(ValueError):self.post()
        self.assertEqual(self.web.sent,1)
    def test_completion(self):
        from test_queue import example,pin
        m=example("P0.3C-002","second-proof",revision=2)
        p=pin(m)
        self.q.admit(p,p,json.dumps(m).encode(),"event")
        self.q.finish(self.q.claim(),"succeeded")
        self.post("complete")
        self.assertIn(report_path("complete"),self.web.text)
        self.assertEqual(self.q.one("SELECT state FROM outbox"),"sent")
