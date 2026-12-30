import unittest
import test_probe

ORIGIN="ATEST000001"

class Origin(unittest.TestCase):
    def setUp(self):
        self.base=test_probe.Tests("test_exact")
        self.addCleanup(self.base.doCleanups)
        self.base.setUp()
        self.b=self.base
        self.b.event["app_id"]=ORIGIN
        self.b.p.s=dict(test_probe.S,origin=ORIGIN)

    def test_previous_rejection(self):
        self.b.send()
        self.assertIn("reject_app_id",self.b.seen())
        self.assertEqual(self.b.count(),0)

    def switch(self):
        from stage_a import StageA
        self.b.p.db.close()
        self.b.p=StageA(self.b.file,self.b.p.s,lambda:test_probe.NOW)
        self.addCleanup(self.b.p.db.close)
        self.b.hello()

    def test_expected_origin(self):
        self.switch()
        self.b.send()
        self.assertEqual(self.b.count(),1)
        self.assertIn("origin_match",self.b.seen())
        self.assertEqual(self.b.seen()[-1],"ack_sent")
        self.b.send()
        self.assertIn("duplicate",self.b.seen())
        self.b.payload["event_id"]="Ev2"
        self.b.send()
        self.assertEqual(self.b.count(),1)
        self.assertIn("occupied",self.b.seen())

    def test_direct(self):
        self.switch()
        del self.b.event["app_id"]
        self.b.send()
        self.assertEqual(self.b.count(),1)

    def test_invalid_pin(self):
        from stage_a import StageA
        for value in (None,"",ORIGIN+" ","bad",123,ORIGIN):
            with self.assertRaises(ValueError):
                StageA(self.b.file,dict(test_probe.S,app_id=ORIGIN,origin=value))

    def test_spoof(self):
        self.switch()
        for value in ("AOTHER00001","A",None,False,{},[ORIGIN],ORIGIN.lower()):
            self.b.event.update(app_id=value,text=ORIGIN)
            self.b.send()
        self.assertEqual(self.b.count(),0)

    def test_automation_and_identity(self):
        self.switch()
        for key,value in dict(bot_id="B",bot_profile={},subtype="bot_message",hidden=False,
                              user="X",channel="X",type="message",ts="1799999000.000000").items():
            self.b.payload["event"]=dict(self.b.event,**{key:value})
            self.b.send()
        self.b.payload["event"]=self.b.event
        for key in ("team_id","api_app_id","event_id","type"):
            self.b.frame["payload"]=dict(self.b.payload,**{key:""})
            self.b.send()
        self.assertEqual(self.b.count(),0)

    def test_reconnect_required(self):
        self.switch()
        self.b.hello(2)
        self.b.send()
        self.assertEqual(self.b.count(),0)

    def test_private_binding(self):
        import json,os
        from unittest.mock import patch
        from stage_a import configured
        pin={k:test_probe.S[k] for k in ("team","channel","sender","app_id")}
        pin.update(purpose="004-A",origin=ORIGIN)
        directory=self.b.file.parent
        with patch.dict(os.environ,CREDENTIALS_DIRECTORY=str(directory)):
            with self.assertRaises(FileNotFoundError):
                configured(directory/"fresh",test_probe.S)
            for key in ("purpose","team","channel","sender","app_id"):
                (directory/"origin").write_text(json.dumps(dict(pin,**{key:"other"})))
                with self.assertRaises(PermissionError):
                    configured(directory/"fresh",test_probe.S)
            self.assertFalse((directory/"fresh").exists())
            (directory/"origin").write_text(json.dumps(pin))
            p=configured(directory/"fresh",test_probe.S)
            self.addCleanup(p.db.close)
            self.assertEqual(p.origin,ORIGIN)
