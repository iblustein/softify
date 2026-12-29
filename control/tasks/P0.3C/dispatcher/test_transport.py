import tempfile
import time
from pathlib import Path
import unittest
from types import SimpleNamespace
from test_queue import example,pin
from queue_core import Queue
from transport import handle,Poll,Throttle,deliver,Adapter
import json

class Transport(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'db'
        self.q=Queue(self.path)
        self.addCleanup(self.q.db.close)
        self.m=example()
        self.p=pin(self.m)
        self.req=SimpleNamespace(type="events_api",envelope_id="01",
            payload=dict(team_id="T",event_id="E",event=dict(type="app_mention",channel="C")))
        self.acks=0
    def send_socket_mode_response(self,x):
        self.assertEqual(self.q.pending(),"E")
        self.acks+=1
    def wake(self):
        return handle(self.q,self,self.req,"T","C",SimpleNamespace)
    def fetch(self,tag):
        return json.dumps(self.m).encode(),"v1"
    def test_wake(self):
        poll=Poll()
        t=time.monotonic()
        self.assertTrue(self.wake())
        ack=time.monotonic()-t
        self.assertLess(ack,2.5)
        self.assertFalse(self.wake())
        self.assertEqual(self.acks,2)
        self.assertEqual(poll.run(self.q,self.p,self.fetch,1),"admitted")
        self.assertTrue(self.q.claim())
        print("synthetic ack ms / wake-to-claim ms",round(ack*1000,2),round(1000*(time.monotonic()-t),2))
    def test_storage_error(self):
        self.q.db.execute("PRAGMA query_only=ON")
        import sqlite3
        with self.assertRaises(sqlite3.OperationalError):self.wake()
        self.assertEqual(self.acks,0)
    def test_reconnect(self):
        a=Adapter(self.path,{},None,None)
        calls=[]
        def connect():
            calls.append(1)
            if len(calls)==1:raise TimeoutError()
            a.stop.set()
        a.connect=connect
        a.loop()
        self.assertEqual(len(calls),2)
    def test_backoff_poll(self):
        p=Poll()
        def limited(tag):raise Throttle(50)
        self.assertEqual(p.run(self.q,self.p,limited,0),"deferred")
        self.wake()
        self.assertEqual(p.run(self.q,self.p,self.fetch,49),"idle")
        self.assertEqual(p.run(self.q,self.p,self.fetch,50),"admitted")
        self.assertEqual(p.run(self.q,self.p,self.fetch,349),"idle")
        self.assertEqual(p.run(self.q,self.p,lambda tag:(None,tag),350),"checked")
    def test_delivery(self):
        self.wake()
        Poll().run(self.q,self.p,self.fetch,0)
        c=self.q.claim()
        self.q.finish(c,"succeeded")
        self.q.link(c.key,"f"*40)
        def throttle(*args):raise Throttle(50)
        deliver(self.q,throttle)
        self.assertFalse(self.q.send_claim())
        self.q.sql("UPDATE outbox SET due=0")
        deliver(self.q,lambda *args:False)
        self.assertEqual(self.q.one("SELECT state FROM outbox"),"ambiguous")
        self.assertFalse(self.q.send_claim())

if __name__=="__main__":unittest.main()
