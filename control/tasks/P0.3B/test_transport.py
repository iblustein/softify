import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock
from gate import Policy
from transport import TASK, MODEL, select, consume, exchange, simulated_connection, parse


def response():
    return [
        dict(type='message_start',message=dict(id='synthetic',model=MODEL,usage=dict(input_tokens=9))),
        dict(type='message_delta',usage=dict(output_tokens=2)),
        dict(type='message_stop')
    ]


def encode(events):
    return b''.join(b'data: '+json.dumps(e).encode()+b'\n\n' for e in events)


class Transport(unittest.TestCase):
    def test_modes(self):
        self.assertIsNone(select(['offline'],{},Path.cwd()))
        for args,env in [([],{}),(['live'],{}),(['supervised','a'*40],{}),
                         (['offline'],{'CREDENTIALS_DIRECTORY':'unused'}),
                         (['offline'],{'PROOF_MODE':'supervised'}),
                         (['supervised','a'*40],{'CASE':'forward'})]:
            with self.assertRaises((ValueError,KeyError)):
                select(args,env,Path.cwd())

    def test_binding_and_replay(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            candidate,actual = 'a'*40,'b'*64
            decision = dict(task=TASK,candidate=candidate,digest=actual,decision='ARCHITECT-GO',
                            controls=True,reserve_cents=25,new_cents=260)
            for k in decision:
                with self.assertRaises(ValueError):
                    consume({**decision,k:None},candidate,actual,root)
            with self.assertRaises(ValueError):
                consume(dict(decision,task='2df6079f1a5802004d36c97169cdeac7e66b9529'),candidate,actual,root)
            with self.assertRaises(ValueError):
                consume(dict(decision,task='6411b64b82e3f2ed488b4dab28299bb817826f7e'),candidate,actual,root)
            self.assertFalse((root/'consumed-005').exists())
            consume(decision,candidate,actual,root)
            self.assertTrue((root/'consumed-005').exists())
            with self.assertRaises(FileExistsError):
                consume(decision,candidate,actual,root)

    def test_stream_errors(self):
        a,b,c = response()
        for events in [[],[a],[a,b],[a,c],[b,c],[a,a,b,c],[a,b,c,c],
                       [a,dict(type='error')],[a,dict(type='message_delta',usage={}),c],
                       [a,dict(type='message_delta',usage=dict(output_tokens=2049)),c],
                       [dict(a,message=dict(a['message'],model='other')),b,c]]:
            with self.assertRaises(ValueError):
                parse(io.BytesIO(encode(events)))

    def test_truncated_exchange(self):
        def partial(handler,data):
            handler.send_response(200)
            handler.send_header('Content-Type','text/event-stream')
            handler.end_headers()
            handler.wfile.write(encode(response()[:-1]))
        with self.assertRaises(ValueError):
            exchange(simulated_connection(partial),'/v1/messages',b'{}','offline-placeholder',None)

    def test_timeout_no_retry(self):
        conn = Mock()
        conn.getresponse.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            exchange(conn,'/v1/messages',b'{}','offline-placeholder',None)
        conn.request.assert_called_once()
        conn.close.assert_called_once()

    def test_overlap_required(self):
        p = Policy()
        p.account([1,0,0,1],'units',1,3)
        with self.assertRaises(ValueError):
            p.account([1,0,0,1],'revenue',3,5)
        self.assertTrue(p.failed)

    def test_usage_reserve(self):
        p = Policy()
        for i in range(12):
            self.assertEqual(p.account([90000,0,0,2048]),190240*(i+1))
        self.assertEqual(p.micro+250000,2532880)
        p.micro = 2600000
        with self.assertRaises(ValueError):
            p.account([0,0,0,1])
        self.assertTrue(p.failed)

    def test_inflight_after_cancel(self):
        p = Policy()
        p.cancel()
        self.assertEqual(p.account([10,10,10,4]),80)
        self.assertTrue(p.failed)
        with self.assertRaises(ValueError):
            p.admit('/v1/messages',b'{}')


if __name__=='__main__':
    unittest.main()
