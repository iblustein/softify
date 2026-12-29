import concurrent.futures
import json
import tempfile
import time
import unittest
from pathlib import Path
from queue_core import Queue,receive,reconcile
from test_queue import example,pin
from transport import Adapter,Poll,deliver

class Extra(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"db"
        self.q=Queue(self.path)
        self.addCleanup(self.q.db.close)
        self.m=example()
        self.p=pin(self.m)
    def add(self):
        return self.q.admit(self.p,self.p,json.dumps(self.m).encode(),"poll")
    def test_race(self):
        self.add()
        def claim(_):
            db=Queue(self.path)
            try:return db.claim()
            finally:db.db.close()
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            self.assertEqual(sum(bool(c) for c in pool.map(claim,[1,2])),1)
    def test_idle(self):
        self.add()
        c=self.q.claim()
        self.q.finish(c,"succeeded")
        self.assertFalse(self.add())
        self.assertIsNone(self.q.claim())
    def test_outbox_success(self):
        self.add()
        c=self.q.claim()
        self.q.finish(c,"succeeded")
        self.q.link(c.key,"a"*40)
        sent=[]
        for _ in range(2):deliver(self.q,lambda *args:sent.append(args) or True)
        self.assertEqual(len(sent),1)
        self.assertEqual(self.q.one("SELECT state FROM outbox"),"sent")
    def test_reconnect_duplicate(self):
        e=dict(team_id="T",event_id="E",event=dict(type="app_mention",channel="C"))
        self.assertTrue(receive(self.q,e,"T","C",lambda:None))
        other=Queue(self.path)
        self.addCleanup(other.db.close)
        self.assertFalse(receive(other,e,"T","C",lambda:None))
        self.assertEqual(other.pending(),"E")
    def test_clock(self):
        self.add()
        self.q.sql("UPDATE jobs SET expiry=0")
        self.assertIsNone(self.q.claim())
        self.assertEqual(self.q.status("A:1"),"blocked")
    def test_sdk(self):
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().with_name("sdk.whl")))
        from slack_sdk.socket_mode import SocketModeClient
        from slack_sdk.socket_mode.response import SocketModeResponse
        from slack_sdk.socket_mode.request import SocketModeRequest
        from transport import handle
        envelope=SocketModeRequest(type="events_api",envelope_id="example",
            payload=dict(team_id="T",event_id="E",event=dict(type="app_mention",channel="C")))
        class Connection:
            def send_socket_mode_response(self,response):
                self.sent=response.envelope_id
        client=Connection()
        self.assertTrue(handle(self.q,client,envelope,"T","C",SocketModeResponse))
        self.assertEqual(client.sent,"example")
