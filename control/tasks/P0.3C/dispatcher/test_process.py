import time
from engine import Pool
from test_queue import example,pin
from queue_core import Queue,receive,reconcile
import unittest,tempfile,json
from pathlib import Path

class ProcessCases(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.q=Queue(self.root/"state",slots=2,limit=6)
        self.addCleanup(self.q.db.close)
        self.pool=Pool(self.q,self.root)
        self.addCleanup(self.pool.close)
    def add(self,m):
        p=pin(m)
        self.assertTrue(self.q.admit(p,p,json.dumps(m).encode(),"poll"))
    def until(self,k,state):
        deadline=time.monotonic()+7
        while time.monotonic()<deadline:
            self.pool.step()
            if self.q.status(k)==state:return
            time.sleep(.02)
        self.fail(self.q.status(k))
    def test_overlap(self):
        self.add(example())
        self.pool.step()
        self.add(example("B","beta"))
        self.add(example("C","alpha",1))
        self.pool.step()
        self.assertEqual(len(self.pool.active),2)
        self.assertEqual(len(set(v[2] for v in self.pool.active.values())),2)
        self.assertEqual(self.q.status("C:1"),"queued")
        time.sleep(.15)
        self.assertTrue(all(x[0].poll() is None for x in self.pool.active.values()))
        self.until("C:1","succeeded")
        self.assertEqual(len(list(self.root.glob("*/proof"))),3)
    def test_cooperative(self):
        self.add(example())
        self.pool.step()
        self.q.message("A:1",1,"cancel")
        self.until("A:1","cancelled")
        self.assertFalse(list(self.root.glob("*/proof")))
    def test_timeout(self):
        self.pool.timeout=.03
        self.add(example())
        self.until("A:1","uncertain")
        self.assertFalse(self.pool.active)
        self.assertIsNone(self.q.claim())
    def test_crash(self):
        self.add(example())
        self.pool.step()
        next(iter(self.pool.active.values()))[0].kill()
        self.until("A:1","uncertain")
        self.assertIsNone(self.q.claim())
    def test_poll_and_duplicate(self):
        m=example()
        p=pin(m)
        feed=lambda tag:(json.dumps(m).encode(),None)
        self.assertTrue(reconcile(self.q,p,feed))
        self.assertFalse(reconcile(self.q,p,feed))
        self.until("A:1","succeeded")
        for _ in range(10):self.pool.step()
        self.assertEqual(self.q.one("SELECT count(*) FROM attempts"),1)
    def test_untrusted(self):
        m=example()
        p=pin(m)
        with self.assertRaises(ValueError):reconcile(self.q,p,lambda tag:(b"{}",None))
        self.pool.step()
        self.assertFalse(self.pool.active)
        self.assertEqual(self.q.one("SELECT count(*) FROM attempts"),0)

if __name__=="__main__":unittest.main()
