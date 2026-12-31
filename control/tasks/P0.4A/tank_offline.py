"""Offline TANK adapter. No listener, credential loader, live publisher or model client."""
import fcntl
import hmac
import json
import os
import re
import stat
import subprocess
import time
from pathlib import Path

from engine import Pool
from link5 import Transport
from publisher5 import BRANCH, REPO, provenance, require, sha
from queue_core import Queue, Pin, digest, ident

TASK = 'P0.4A-TANK'
KEY = TASK + ':1'
PATH = 'control/tasks/P0.4A/reports/implementer/fixture-001.md'
MANIFEST = 'control/tasks/P0.4A/fixture-001.json'
INTERFACE = 'codex-cli 0.173.0'
ACTION = 'offline-fixed-proof'


def check_interface():
    """Only for a trusted read-only test mount, before any fixture is admitted."""
    binary = Path(__file__).resolve().with_name('codex')
    st = binary.lstat()
    require(stat.S_ISREG(st.st_mode) and st.st_uid==0 and not st.st_mode & 0o022)
    require(not os.access(binary,os.W_OK) and os.geteuid()!=0)
    def inspect(args):
        return subprocess.run([str(binary), *args], env={}, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              check=True, timeout=5).stdout
    require(inspect(['--version']).strip()==INTERFACE.encode())
    help_text = inspect(['exec','--help'])
    for flag in (b'--sandbox',b'--json',b'--ephemeral',b'--ignore-user-config',b'--output-schema'):
        require(flag in help_text)


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def fixture(expiry):
    return encode(dict(task=TASK, revision=1, scope='fixture', action='proof',
                       expires=expiry, priority=0, resources=['tank-only'], dependencies=[]))


class OfflineTank:
    """One trusted test controller per private state directory. Mocks supply both boundaries."""

    def __init__(self, root, settings, pin, base, verification_key):
        root = Path(root)
        st = root.lstat()
        require(stat.S_ISDIR(st.st_mode) and st.st_uid == os.geteuid() and not st.st_mode & 0o077)
        require(type(verification_key) is bytes and len(verification_key) == 32)
        require(type(pin) is Pin and type(pin.expires) is int and
                pin == Pin(REPO, 'softify-control', MANIFEST, sha(pin.commit),
                           digest(fixture(pin.expires)), pin.expires))
        self.pin, self.base, self.key = pin, sha(base), verification_key
        self.settings = {k: settings[k] for k in ('team','channel','sender','app_id','origin','bot_user')}
        require(all(ident(v) for v in self.settings.values()))
        self.root = root
        self.lock = os.fdopen(os.open(root/'singleton',os.O_CREAT|os.O_NOFOLLOW|os.O_WRONLY,0o600),'w')
        try:
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.lock.close()
            raise
        for name in ('tank.db','wake.db'):
            require(not (root/name).is_symlink())
        self.q = Queue(root/'tank.db', slots=1, limit=1)
        self.q.recover()
        self.transport = Transport(root/'wake.db', self.settings, pin)
        self.pool = Pool(self.q, root)
        self.q.sql('CREATE TABLE IF NOT EXISTS tank_intent(k TEXT PRIMARY KEY, body_hash TEXT)')
        self.q.sql('CREATE TABLE IF NOT EXISTS tank_grant(slot INTEGER PRIMARY KEY CHECK(slot=1), binding TEXT)')
        self.authorized = False

    def close(self):
        self.pool.close()
        self.transport.db.close()
        self.q.db.close()
        self.lock.close()

    def contract(self, nonce, issued):
        return dict(version=1, project='SOFTIFY', role='TANK', task=TASK, attempt=1,
                    origin=self.settings, action=ACTION, interface=INTERFACE, pin=list(self.pin),
                    report=[BRANCH, PATH, self.base], nonce=nonce, issued=issued,
                    budget=dict(cents=0, requests=0, seconds=5, slots=1))

    def authorize(self, nonce, issued, mac):
        # A test issuer supplies a MAC over the canonical contract, never over Slack text.
        require(not self.authorized and type(nonce) is str and re.fullmatch('[0-9a-f]{32}', nonce))
        require(type(issued) is int and issued <= time.time() < self.pin.expires <= issued+300)
        body = encode(self.contract(nonce, issued))
        require(type(mac) is bytes and hmac.compare_digest(hmac.digest(self.key, body, 'sha256'), mac))
        self.binding = digest(body)
        self.q.sql('INSERT OR IGNORE INTO tank_grant VALUES(1,?)',(self.binding,))
        require(self.q.one('SELECT binding FROM tank_grant')==self.binding)
        self.grant = self.contract(nonce,issued)
        self.transport.armed = issued
        self.authorized = True

    def _event(self):
        require(self.authorized and self.transport.valid.is_set() and time.time() < self.pin.expires)
        require(self.transport.pin==self.pin and digest(encode(self.grant))==self.binding)
        require(self.transport.armed==self.grant['issued'] and self.transport.origin==self.settings['origin'])
        row = self.transport.db.execute('SELECT eid,stamp,envelope,origin,pin FROM handoff').fetchone()
        require(row and row[3]=='matched' and row[4]==json.dumps(self.pin))
        require(self.transport.armed < float(row[1]) <= time.time()+3 and time.time()-float(row[1]) < 120)
        return digest(encode([self.binding, *row[:3]]))[:48]

    def admit(self, origin, raw):
        event = self._event()
        require(type(origin) is Pin and origin == self.pin and raw == fixture(self.pin.expires))
        return self.q.admit(self.pin, origin, raw, event)

    def _check(self):
        row = self.q.sql('SELECT event,pin,manifest FROM jobs WHERE k=?',(KEY,)).fetchone()
        require(row == (self._event(), json.dumps(self.pin), fixture(self.pin.expires)))

    def step(self):
        if not self.pool.active and self.q.status(KEY) != 'queued':
            return
        if not self.pool.active:
            self._check()
            require(self.q.one('SELECT count(*) FROM jobs')==1)
        self.pool.step()

    def report(self):
        self._check()
        row = self.q.sql("""SELECT a.fence FROM jobs j JOIN attempts a USING(k)
            JOIN outbox o USING(k) WHERE j.k=? AND j.state='succeeded'
            AND a.state='succeeded' AND o.event=j.event AND o.attempt=a.fence""",(KEY,)).fetchone()
        require(row and re.fullmatch('[a-f0-9]{32}', row[0]))
        proof = self.root/row[0]/'proof'
        require(not proof.parent.is_symlink() and not proof.is_symlink() and proof.is_file()
                and proof.stat().st_size==17 and proof.read_bytes()==b'fixture complete\n')
        correlation = digest(encode([self._event(), row[0], self.binding]))[:24]
        return (f'# {TASK} | TANK | attempt 1\n\nOffline deterministic fixture only.\n'
                f'Candidate `{self.pin.commit}`\n\nCorrelation `{correlation}`\n').encode()

    def flush(self, git, notify):
        """Test doubles only. Persist intent before create. On restart reconcile by read only."""
        if self.q.status(KEY)!='succeeded':
            return
        state,ref = self.q.sql('SELECT state,ref FROM outbox WHERE k=?',(KEY,)).fetchone()
        if state not in ('awaiting_git','ready'):
            return
        body = self.report()
        first = self.q.sql('INSERT OR IGNORE INTO tank_intent VALUES(?,?)',(KEY,digest(body))).rowcount
        require(self.q.one('SELECT body_hash FROM tank_intent WHERE k=?',(KEY,))==digest(body))
        head = sha(git.head(BRANCH))
        if first and head==self.base and state=='awaiting_git':
            git.create(BRANCH,PATH,body)
            head = sha(git.head(BRANCH))
        require(head!=self.base)
        rest,graph = git.metadata(head)
        require(provenance(rest,graph,head,self.base,PATH,git.bot,git.platform))
        require(git.read(head,PATH)==body and git.head(BRANCH)==head)
        if state=='awaiting_git':
            require(self.q.link(KEY,head))
        else:
            require(ref==head)
        claim = self.q.send_claim()
        require(claim and claim[0]==KEY and claim[1]==self._event() and claim[3]==head)
        try:
            stamp = notify(head,PATH,digest(body))
            require(isinstance(stamp,str) and re.fullmatch(r'[0-9]{10}\.[0-9]{6}',stamp))
        except Exception:
            self.q.delivery(KEY,'ambiguous')
            raise
        self.q.delivery(KEY,'sent')
