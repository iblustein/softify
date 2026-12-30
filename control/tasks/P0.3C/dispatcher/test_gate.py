import json,tempfile,threading,time,unittest
from pathlib import Path
from gate import *
from engine import Pool

class Tests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/'db'
        self.q=Gate(self.path)
        self.addCleanup(self.q.db.close)
        self.data=dict(task=TASK,revision=2,scope='fixture',action='proof',priority=0,
                       expires=int(time.time())+300,resources=[RESOURCE],dependencies=[])
        self.raw=json.dumps(self.data).encode()
        self.pin=Pin('example/repo','softify-control',MANIFEST,'a'*40,digest(self.raw),self.data['expires'])
        self.s=dict(team='T',channel='C',bot_user='B',app_id='A',sender='U')
        self.event=dict(type='event_callback',team_id='T',api_app_id='A',event_id='E',
                        event=dict(type='app_mention',user='U',channel='C',ts=str(time.time())))
        self.armed=time.time()-1
    def recv(self,q=None,e=None):
        return intake(q or self.q,self.s,e or self.event,self.armed,lambda:None)
    def fetch(self,p,tag):
        return (self.raw,'tag')
    def test_no_auto(self):
        for _ in range(3):self.assertFalse(sync(self.q,self.pin,self.fetch))
        self.assertIsNone(self.q.claim())
    def test_allowlist(self):
        for k in ('team_id','api_app_id','type'):
            self.assertFalse(self.recv(e={**self.event,k:'other'}))
        for kw in [dict(bot_id='B'),dict(subtype='bot_message'),dict(user='B'),dict(user='other'),
                   dict(channel='other'),dict(type='message'),dict(ts='0'),dict(ts='nan')]:
            self.assertFalse(self.recv(e={**self.event,'event':{**self.event['event'],**kw}}))
        self.assertFalse(self.q.pending())
    def test_before_ready(self):
        self.armed=None
        self.assertFalse(self.recv())
        self.assertIsNone(self.q.pending())
    def test_changed(self):
        self.recv()
        with self.assertRaises(ValueError):sync(self.q,self.pin,lambda *args:(b'{}',None))
        self.assertIsNone(self.q.claim())
    def test_poll_recover(self):
        self.recv()
        def broken(*args):raise TimeoutError()
        with self.assertRaises(TimeoutError):sync(self.q,self.pin,broken)
        q=Gate(self.path)
        self.addCleanup(q.db.close)
        q.recover()
        self.assertTrue(sync(q,self.pin,self.fetch))
        self.assertFalse(self.recv(q))
        self.assertFalse(sync(q,self.pin,self.fetch))
        self.assertEqual(q.claim().key,KEY)
    def test_arrival_during_fetch(self):
        def racing(p,tag):
            self.recv()
            return self.fetch(p,tag)
        self.assertFalse(sync(self.q,self.pin,racing))
        self.assertTrue(self.q.pending())
        self.assertTrue(sync(self.q,self.pin,self.fetch))
    def test_concurrent(self):
        self.recv()
        sync(self.q,self.pin,self.fetch)
        pool=Pool(self.q,self.path.parent)
        self.addCleanup(pool.close)
        pool.step()
        self.assertTrue(pool.active)
        def arrive(n):
            q=Gate(self.path)
            try:return self.recv(q,{**self.event,'event_id':'E'+str(n%2)})
            finally:q.db.close()
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor(2) as jobs:
            self.assertEqual(sum(jobs.map(arrive,range(6))),2)
        while pool.active:
            pool.step()
            time.sleep(.02)
        self.assertEqual(self.q.status(KEY),'succeeded')
        self.assertFalse(sync(self.q,self.pin,self.fetch))
        self.assertFalse(self.q.pending())
        self.assertEqual(self.q.one('SELECT count(*) FROM attempts'),1)
    def test_unknown_report(self):
        for kind in ('001','../../other','unknown'):
            with self.assertRaises(ValueError):report_path(kind)
    def test_commit_binding(self):
        ref='b'*40
        raw=b'approved'
        self.assertTrue(confirmed(ref,digest(raw),'ready',lambda sha,path:raw))
        self.assertFalse(confirmed(ref,digest(raw),'ready',lambda sha,path:b'other'))
        self.assertFalse(confirmed('main',digest(raw),'ready',lambda *a:raw))
    def test_identity(self):
        me=dict(team_id='T',user_id='B',bot_id='bot')
        room=dict(id='C',is_private=True,is_member=True,is_ext_shared=False)
        verify(self.s,me,room,['C'],SCOPES)
        for args in [({**me,'user_id':'wrong'},room,['C'],SCOPES),(me,room,['C','X'],SCOPES),
                     (me,{**room,'is_ext_shared':True},['C'],SCOPES),(me,room,['C'],SCOPES|{'admin'})]:
            with self.assertRaises(ValueError):verify(self.s,*args)
    def test_hello(self):
        self.assertTrue(hello(self.s,{'type':'hello','connection_info':{'app_id':'A'}}))
        self.assertFalse(hello(self.s,{'type':'hello','connection_info':{'app_id':'wrong'}}))

if __name__=='__main__':unittest.main()
