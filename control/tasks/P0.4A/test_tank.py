import hmac
import json
import secrets
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock

from tank_offline import check_interface, OfflineTank, fixture, encode, KEY, MANIFEST, PATH, REPO, BRANCH
from publisher5 import Conflict
from queue_core import Pin, digest

SETTINGS = dict(team='T', channel='C', sender='U', app_id='A', origin='ATEST000001', bot_user='B')
BASE, HEAD = 'b'*40, 'c'*40


class Remote:
    """In-memory REST, GraphQL, contents and Slack substitutes."""
    bot, platform = 41, 42

    def __init__(self):
        self.calls = []
        self.data = None
        self.head = lambda branch: HEAD if self.data else BASE

    def create(self, branch, path, body):
        if (branch,path)!=(BRANCH,PATH) or self.data:
            raise AssertionError()
        self.calls.append('create')
        self.data = body

    def metadata(self, head):
        self.calls.append('metadata')
        return (dict(sha=head, parents=[dict(sha=BASE)], files=[dict(filename=PATH,status='added')],
                     author=dict(type='Bot',id=41), committer=dict(type='User',id=42),
                     commit=dict(verification=dict(verified=True,reason='valid',signature='s',payload='p'))),
                dict(oid=head,author=dict(user=dict(databaseId=41)),
                     signature=dict(isValid=True,state='VALID',wasSignedByGitHub=True,signer=dict(databaseId=42))))

    def read(self, head, path):
        if (head,path)!=(HEAD,PATH):
            raise AssertionError()
        self.calls.append('read')
        return self.data

    def notify(self, head, path, sha):
        if (head,path,sha)!=(HEAD,PATH,digest(self.data)):
            raise AssertionError()
        self.calls.append('notify')
        return '1700000000.123456'


class Tank(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.issued=int(time.time())-1
        self.raw=fixture(self.issued+200)
        self.pin=Pin(REPO,'softify-control',MANIFEST,'a'*40,digest(self.raw),self.issued+200)
        self.nonce=secrets.token_hex(16)
        self.key=secrets.token_bytes(32)
        self.git=Remote()
        self.open()
        self.addCleanup(lambda:self.a.close())
        self.body=self.a.contract(self.nonce,self.issued)
        self.mac=hmac.digest(self.key,encode(self.body),'sha256')

    def open(self):
        self.a=OfflineTank(self.root,SETTINGS,self.pin,BASE,self.key)
        self.q=self.a.q
        self.a.transport.valid.set()  # synthetic authenticated socket, never live

    def authorize(self):
        self.a.authorize(self.nonce,self.issued,self.mac)

    def restart(self):
        self.a.close()
        self.open()
        self.authorize()

    def frame(self, ack=lambda env:None, **override):
        event=dict(type='app_mention',user='U',channel='C',app_id=SETTINGS['origin'],
                   ts='%.6f'%time.time(),text='ignored untrusted text')
        event.update(override)
        payload=dict(event_id='Ev1',api_app_id='A',type='event_callback',team_id='T',event=event)
        self.a.transport.handle(json.dumps(dict(type='events_api',envelope_id='env-1',payload=payload)),ack)

    def admit(self):
        self.authorize()
        self.frame()
        self.assertTrue(self.a.admit(self.pin,self.raw))

    def done(self):
        self.admit()
        self.a.step()
        self.assertEqual(len(self.a.pool.active),1)
        self.assertIsNone(self.q.claim())
        end=time.monotonic()+7
        while self.a.pool.active and time.monotonic()<end:
            self.a.step()
            time.sleep(.01)
        self.assertEqual(self.q.status(KEY),'succeeded')
        self.assertEqual(self.q.one('SELECT count(*) FROM locks'),0)

    def flush(self):
        self.a.flush(self.git,self.git.notify)

    def state(self):
        return self.q.one('SELECT state FROM outbox')

    def test_idle_and_singleton(self):
        self.a.step()
        self.flush()
        self.assertIsNone(self.q.status(KEY))
        self.assertFalse(self.git.calls)
        with self.assertRaises(BlockingIOError):
            OfflineTank(self.root,SETTINGS,self.pin,BASE,self.key)

    def test_public_wake_insufficient(self):
        self.frame()
        with self.assertRaises(Conflict):
            self.a.admit(self.pin,self.raw)
        self.assertIsNone(self.q.status(KEY))

    def test_authenticated_wake_filters(self):
        self.authorize()
        for bad in [dict(user='wrong'),dict(app_id='wrong'),dict(app_id=None),dict(channel='wrong'),
                    dict(bot_id='B'),dict(ts='1000000000.000000')]:
            self.frame(**bad)
            with self.assertRaises(Conflict):
                self.a.admit(self.pin,self.raw)
        self.assertIsNone(self.q.status(KEY))

    def test_ack_uncertain(self):
        self.authorize()
        self.frame(Mock(side_effect=TimeoutError))
        with self.assertRaises(Conflict):
            self.a.admit(self.pin,self.raw)

    def test_mac_and_scope(self):
        for k,v in dict(project='else',role='TRINITY',task='other',action='shell',attempt=2,
                        nonce='f'*32,issued=0,budget={'requests':1},pin=[],origin={},report=[],
                        interface='other').items():
            with self.subTest(k=k), self.assertRaises(Conflict):
                self.a.authorize(self.nonce,self.issued,hmac.digest(self.key,encode(dict(self.body,**{k:v})),'sha256'))
        with self.assertRaises(Conflict):
            self.a.authorize(self.nonce,self.issued,hmac.digest(secrets.token_bytes(32),encode(self.body),'sha256'))

    def test_wrong_revision_payload_and_repository(self):
        self.authorize()
        self.frame()
        for attr,value in [('commit','f'*40),('sha','0'*64),('repo','other'),('branch','main'),('path','other')]:
            with self.assertRaises(Conflict):
                self.a.admit(self.pin._replace(**{attr:value}),self.raw)
        with self.assertRaises(Conflict):
            self.a.admit(self.pin,self.raw+b' ')
        self.assertIsNone(self.q.status(KEY))

    def test_expiry(self):
        with unittest.mock.patch('time.time',return_value=self.pin.expires):
            with self.assertRaises(Conflict):
                self.authorize()
        self.admit()
        with unittest.mock.patch('time.time',return_value=self.pin.expires):
            with self.assertRaises(Conflict):
                self.a.step()
        self.assertFalse(self.a.pool.active)

    def test_replay_after_restart(self):
        self.admit()
        self.restart()
        self.frame()
        self.assertFalse(self.a.admit(self.pin,self.raw))
        self.assertEqual(self.q.one('SELECT count(*) FROM jobs'),1)
        self.a.close()
        self.open()
        nonce='1'*32
        with self.assertRaises(Conflict):
            self.a.authorize(nonce,self.issued,hmac.digest(self.key,encode(self.a.contract(nonce,self.issued)),'sha256'))

    def test_cancel(self):
        self.admit()
        self.a.step()
        self.assertTrue(self.q.message(KEY,1,'cancel'))
        for _ in range(200):
            self.a.step()
            if not self.a.pool.active:
                break
            time.sleep(.01)
        self.assertEqual(self.q.status(KEY),'cancelled')
        self.flush()
        self.assertFalse(self.git.calls)

    def test_timeout(self):
        self.admit()
        self.a.step()
        self.a.pool.timeout=0
        self.a.step()
        self.assertEqual(self.q.status(KEY),'uncertain')
        self.assertFalse(self.a.pool.active)

    def test_crash_after_claim(self):
        self.admit()
        claim=self.q.claim()
        self.restart()
        self.assertEqual(self.q.status(KEY),'uncertain')
        self.assertIsNone(self.q.claim())
        self.assertFalse(self.q.finish(claim,'succeeded'))
        self.assertEqual(self.q.one('SELECT count(*) FROM locks'),1)
        self.flush()
        self.assertFalse(self.git.calls)

    def test_worker_and_publication(self):
        sibling=self.root/'TRINITY'
        sibling.write_bytes(b'unchanged')
        self.done()
        self.flush()
        self.restart()
        self.flush()
        self.assertEqual(self.git.calls,['create','metadata','read','notify'])
        self.assertEqual(self.state(),'sent')
        self.assertEqual(sibling.read_bytes(),b'unchanged')
        self.assertNotIn(b'ignored',self.git.data)
        self.assertNotIn(b'TRINITY',self.git.data)
        self.assertLess(len(self.git.data),512)
        self.assertEqual(self.q.one('SELECT count(*) FROM attempts'),1)
        self.assertTrue((self.root/self.q.one('SELECT fence FROM attempts')/'proof').is_file())

    def test_untrusted_output_and_wrong_fence(self):
        self.done()
        proof=self.root/self.q.one('SELECT fence FROM attempts')/'proof'
        proof.write_bytes(b'not safe @example')
        with self.assertRaises(Conflict):
            self.flush()
        proof.write_bytes(b'fixture complete\n')
        self.q.sql("UPDATE outbox SET attempt='forged'")
        with self.assertRaises(Conflict):
            self.flush()
        self.assertFalse(self.git.calls)

    def test_create_interrupted(self):
        self.done()
        create=self.git.create
        def interrupted(*args):
            create(*args)
            raise TimeoutError()
        self.git.create=interrupted
        with self.assertRaises(TimeoutError):
            self.flush()
        self.restart()
        self.flush()
        self.assertEqual(self.git.calls.count('create'),1)
        self.assertEqual(self.state(),'sent')

    def test_forged_publication(self):
        self.done()
        self.git.bot=999
        with self.assertRaises(Conflict):
            self.flush()
        self.git.bot=41
        self.git.read=lambda *args:b'changed'
        with self.assertRaises(Conflict):
            self.flush()
        self.assertNotIn('notify',self.git.calls)

    def test_notification_uncertain(self):
        self.done()
        self.git.notify=Mock(side_effect=TimeoutError)
        with self.assertRaises(TimeoutError):
            self.flush()
        self.restart()
        self.flush()
        self.assertEqual(self.git.notify.call_count,1)
        self.assertEqual(self.state(),'ambiguous')

    def test_real_interface_version_and_help_only(self):
        check_interface()

    def test_no_identity_inheritance(self):
        self.authorize()
        self.a.transport.valid.clear()
        self.frame()
        with self.assertRaises(Conflict):
            self.a.admit(self.pin,self.raw)
        self.assertIsNone(self.q.status(KEY))

    def test_transport_drift(self):
        self.admit()
        self.a.transport.s['sender']='changed'
        with self.assertRaises(Conflict):
            self.a.step()
        self.assertFalse(self.a.pool.active)

    def test_tampered_queue_on_restart(self):
        self.admit()
        self.q.sql("UPDATE jobs SET event='wrong'")
        self.restart()
        with self.assertRaises(Conflict):
            self.a.step()
        self.assertFalse(self.a.pool.active)

    def test_workspace_permissions(self):
        workspace=self.root/'shared'
        workspace.mkdir()
        workspace.chmod(0o755)
        with self.assertRaises(Conflict):
            OfflineTank(workspace,SETTINGS,self.pin,BASE,self.key)

    def test_crash_between_send_and_confirmation(self):
        self.done()
        self.git.notify=Mock(side_effect=SystemExit)
        with self.assertRaises(SystemExit):
            self.flush()
        self.assertEqual(self.state(),'sending')
        self.restart()
        self.flush()
        self.assertEqual(self.git.notify.call_count,1)
        self.assertEqual(self.state(),'ambiguous')
