"""Synthetic inputs only. No remote operations."""
import json
import tempfile
import time
import unittest
from pathlib import Path
from queue_core import Queue, Pin, digest, receive, reconcile

def example(task="A", resource="alpha", priority=0, deps=None, revision=1):
    return dict(task=task, revision=revision, scope="fixture", action="proof",
                resources=[resource], dependencies=deps or [], priority=priority,
                expires=int(time.time())+600)

def pin(m):
    return Pin("example/repo","control","fixture.json","a"*40,digest(json.dumps(m).encode()),m["expires"])

class Cases(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db=Path(self.tmp.name)/"q"
        self.q=Queue(self.db,slots=2,limit=9)
        self.addCleanup(self.q.db.close)

    def add(self,m):
        p=pin(m)
        return self.q.admit(p,p,json.dumps(m).encode(),"poll")

    def test_authority(self):
        m=example()
        raw=json.dumps(m).encode()
        p=pin(m)
        for field,value in zip(p._fields,["other","main","other","b"*40,"0"*64,0]):
            self.assertFalse(self.q.admit(p,p._replace(**{field:value}),raw,"event"))
        for b in [b"{",raw+b" ",b"null"]:
            self.assertFalse(self.q.admit(p,p,b,"event"))
        self.assertFalse(self.q.admit(None,p,raw,"event"))
        self.assertIsNone(self.q.claim())

    def test_schema(self):
        for patch in [dict(task="../x"),dict(revision=True),dict(revision=0),dict(priority=2),
                      dict(action="anything"),dict(scope="unknown"),dict(extra=1),
                      dict(resources=[]),dict(resources=["x","x"]),dict(resources=["../"]),
                      dict(dependencies=["A"]),dict(expires=0)]:
            self.assertFalse(self.add({**example(),**patch}))
        self.assertIsNone(self.q.claim())

    def test_replay(self):
        self.assertTrue(self.add(example()))
        self.assertFalse(self.add(example()))
        self.assertFalse(self.add(example(resource="changed")))
        self.assertTrue(self.q.claim())
        self.assertIsNone(self.q.claim())

    def test_lock_and_priority(self):
        self.add(example())
        a=self.q.claim()
        self.add(example("B","alpha",1))
        self.add(example("C","beta"))
        self.add(example("D","gamma",1))
        self.assertEqual(self.q.claim().key,"D:1")
        self.assertIsNone(self.q.claim())
        self.assertEqual(self.q.status(a.key),"running")
        self.q.finish(a,"succeeded")
        self.assertEqual(self.q.claim().key,"B:1")

    def test_dependency(self):
        self.add(example("B","beta",1,["A"]))
        self.assertIsNone(self.q.claim())
        self.add(example())
        a=self.q.claim()
        self.assertIsNone(self.q.claim())
        self.q.finish(a,"succeeded")
        self.assertEqual(self.q.claim().key,"B:1")

    def test_mailbox(self):
        self.add(example())
        a=self.q.claim()
        self.assertFalse(self.q.message(a.key,2,"cancel"))
        self.assertTrue(self.q.message(a.key,1,"cancel"))
        self.assertFalse(self.q.message(a.key,1,"cancel"))
        self.assertEqual(self.q.status(a.key),"running")
        self.assertEqual(self.q.tick(a),"cancelled")

    def test_revision_and_pause(self):
        self.add(example())
        a=self.q.claim()
        self.assertTrue(self.add(example(revision=2)))
        self.assertIsNone(self.q.claim())
        self.assertEqual(self.q.tick(a),"running")
        self.q.message(a.key,1,"pause")
        self.assertEqual(self.q.tick(a),"paused")
        self.assertIsNone(self.q.claim())

    def test_subsequent(self):
        self.add(example())
        a=self.q.claim()
        self.add(example(revision=2))
        self.q.finish(a,"succeeded")
        self.assertEqual(self.q.claim().key,"A:2")

    def test_restart(self):
        self.add(example())
        a=self.q.claim()
        self.add(example("B","beta"))
        q=Queue(self.db)
        self.addCleanup(q.db.close)
        q.recover()
        self.assertFalse(self.q.finish(a,"succeeded"))
        self.assertEqual(q.status(a.key),"uncertain")
        self.assertEqual(q.claim().key,"B:1")

    def test_fencing(self):
        self.add(example())
        a=self.q.claim()
        self.assertFalse(self.q.finish(a._replace(fence="bad"),"succeeded"))
        self.q.db.execute("UPDATE attempts SET lease=0")
        self.assertFalse(self.q.finish(a,"succeeded"))
        self.assertEqual(self.q.tick(a),"uncertain")
        self.add(example("B"))
        self.assertIsNone(self.q.claim())

    def test_outbox(self):
        self.add(example())
        a=self.q.claim()
        self.q.finish(a,"succeeded")
        self.assertFalse(self.q.send_claim())
        self.assertTrue(self.q.link(a.key,"c"*40))
        self.assertFalse(self.q.link(a.key,"d"*40))
        self.assertTrue(self.q.send_claim())
        self.q.recover()
        self.assertFalse(self.q.send_claim())
        self.assertEqual(self.q.db.execute("SELECT state FROM outbox").fetchone()[0],"ambiguous")

    def test_limits(self):
        self.q.limit=1
        self.add(example())
        self.assertFalse(self.add(example("B")))
        self.q.finish(self.q.claim(),"failed")
        self.assertIsNone(self.q.claim())

    def test_events(self):
        event=dict(team_id="T",event_id="E",event=dict(type="app_mention",channel="C",text="anything"))
        seen=[]
        def ack():
            seen.append(self.q.db.execute("SELECT count(*) FROM receipts").fetchone()[0])
        self.assertFalse(receive(self.q,event,"X","C",ack))
        self.assertFalse(receive(self.q,event,"T","X",ack))
        self.assertTrue(receive(self.q,event,"T","C",ack))
        self.assertFalse(receive(self.q,event,"T","C",ack))
        self.assertEqual(seen[-2:],[1,1])
        self.assertIsNone(self.q.claim())

    def test_ack_loss(self):
        e=dict(team_id="T",event_id="E",event=dict(type="app_mention",channel="C"))
        with self.assertRaises(TimeoutError):
            receive(self.q,e,"T","C",lambda: (_ for _ in ()).throw(TimeoutError()))
        self.assertFalse(receive(self.q,e,"T","C",lambda:None))
        self.assertTrue(self.q.pending())

    def test_fallback(self):
        m=example()
        p=pin(m)
        def fetch(tag):
            return (None,tag) if tag else (json.dumps(m).encode(),"v")
        self.assertTrue(reconcile(self.q,p,fetch))
        self.assertFalse(reconcile(self.q,p,fetch))
        self.assertEqual(self.q.claim().key,"A:1")
        self.assertIsNone(self.q.claim())

if __name__=="__main__":
    unittest.main()
