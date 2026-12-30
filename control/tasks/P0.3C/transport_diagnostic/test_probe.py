import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from probe import Probe

S=dict(app_id="A",team="T",channel="C",sender="U",bot_user="B")
NOW=1800000000
class Tests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file=Path(tmp.name)/"test.db"
        self.p=Probe(self.file,S,lambda:NOW)
        self.addCleanup(self.p.db.close)
        self.ack=Mock()
        self.event=dict(type="app_mention",ts="1800000000.000001",user="U",channel="C",text="DO_NOT_STORE")
        self.payload=dict(type="event_callback",api_app_id="A",team_id="T",event_id="Ev1",event=self.event)
        self.frame=dict(type="events_api",envelope_id="env-1",payload=self.payload)
        self.hello()

    def hello(self,n=1):
        self.p.handle(json.dumps(dict(type="hello",connection_info=dict(app_id="A"),num_connections=n)),self.ack)
    def send(self):
        self.p.handle(json.dumps(self.frame),self.ack)
    def count(self):
        return self.p.db.execute("select count(*) from receipt").fetchone()[0]
    def seen(self):
        return [r[0] for r in self.p.db.execute("select stage from trace order by seq")]
    def test_exact(self):
        self.ack.side_effect=lambda env:self.assertEqual(self.count(),1)
        self.send()
        self.ack.assert_called_once_with("env-1")
        self.assertEqual(self.p.db.execute("select eid,stamp from receipt").fetchone(),("Ev1",self.event["ts"]))
        self.assertEqual(self.seen()[-3:],["accepted","persisted","ack_sent"])
        self.assertNotIn(b"DO_NOT_STORE",self.file.read_bytes())
    def test_retry(self):
        self.send()
        self.frame.update(retry_attempt=1,envelope_id="env-2")
        self.send()
        self.assertEqual(self.count(),1)
        self.assertIn("duplicate",self.seen())
        self.assertEqual(self.ack.call_count,2)
    def test_variants(self):
        for name,value in dict(app_id="other",hidden=False,bot_profile={},bot_id="B",subtype="bot_message",
                               user="X",channel="X",type="message",ts="1799999500.000001").items():
            self.payload["event"]=dict(self.event,**{name:value})
            self.send()
        self.assertEqual(self.count(),0)
        self.assertIn("reject_app_id",self.seen())
        self.assertIn("reject_hidden",self.seen())
    def test_envelope(self):
        self.p.handle("{",self.ack)
        self.p.handle("{}",self.ack)
        self.ack.assert_not_called()
        self.frame["type"]="interactive"
        self.send()
        self.assertIn("reject_envelope",self.seen())
        self.assertEqual(self.count(),0)
    def test_wrong_identity(self):
        for key in ("api_app_id","team_id","type","event_id"):
            self.frame["payload"]=dict(self.payload,**{key:""})
            self.send()
        self.assertEqual(self.count(),0)
    def test_reconnect(self):
        self.p.handle('{"type":"disconnect"}',self.ack)
        self.send()
        self.assertEqual(self.count(),0)
        self.hello()
        self.send()
        self.assertEqual(self.count(),1)
    def test_exclusive(self):
        self.hello(2)
        self.send()
        self.assertEqual(self.count(),0)
    def test_ack_error(self):
        self.ack.side_effect=TimeoutError("DO_NOT_STORE")
        self.send()
        self.assertEqual(self.count(),1)
        self.assertIn("ack_error",self.seen())
        self.assertNotIn(b"DO_NOT_STORE",self.file.read_bytes())
    def test_store_error(self):
        self.p.db.execute("create trigger fail before insert on receipt begin select raise(abort,'fail');end")
        self.send()
        self.ack.assert_not_called()
        self.assertIn("store_error",self.seen())
    def test_no_action(self):
        self.send()
        self.payload["event_id"]="Ev2"
        self.send()
        self.assertEqual(self.count(),1)
        tables={r[0] for r in self.p.db.execute("select name from sqlite_master where type='table'")}
        self.assertEqual(tables,{"trace","receipt"})
        self.assertIn("occupied",self.seen())
    def test_bounded(self):
        for _ in range(275):self.p.handle("bad",self.ack)
        self.assertLessEqual(len(self.seen()),256)

    def test_sdk_callback(self):
        from slack_sdk.socket_mode import SocketModeClient
        client=Mock()
        client.logger.isEnabledFor.return_value=False
        client.on_message_listeners=[lambda message:self.p.handle(message,self.ack)]
        SocketModeClient._on_message(client,json.dumps(self.frame))
        self.ack.assert_called_once_with("env-1")
        self.assertEqual(self.count(),1)

    def test_wrong_hello(self):
        self.p.handle('{"type":"hello","connection_info":{"app_id":"wrong"},"num_connections":1}',self.ack)
        self.send()
        self.assertIn("hello_mismatch",self.seen())
        self.assertEqual(self.count(),0)

    def test_known_message_fields(self):
        self.event.update(team="T",event_ts=self.event["ts"],thread_ts="1799999999.000000",blocks=[])
        self.frame.update(accepts_response_payload=False)
        self.send()
        self.assertEqual(self.count(),1)

    def test_failed_ack_reopens(self):
        from probe import Probe
        self.ack.side_effect=TimeoutError
        self.send()
        other=Probe(self.file,S,lambda:NOW)
        self.addCleanup(other.db.close)
        self.p=other
        self.hello()
        self.ack.side_effect=None
        self.send()
        self.assertEqual(self.count(),1)
        self.assertEqual(self.seen()[-2:],["duplicate","ack_sent"])
