"""One-shot synthetic gateway. No general URL, credentials or model selection by clients."""
import hashlib
import http.client
import sys
import runpy
import http.server
import json
import os
from pathlib import Path
import socketserver
import threading
import time

MODEL = 'claude-haiku-4-5-20251001'


class Policy:
    def __init__(self):
        self.deadline = time.monotonic() + 70
        self.remaining = 12
        self.micro = 0
        self.intervals = {}
        self.seen = set()
        self.lock = threading.Lock()
        self.failed = False

    def cancel(self):
        with self.lock:
            self.failed = True
            return 12 - self.remaining

    def account(self, counts, role='other', sent=0, ended=0):
        with self.lock:
            if role!='other':
                if role in self.intervals or sent>=ended:
                    self.failed = True
                    raise ValueError()
                self.intervals[role]=(sent,ended)
                if len(self.intervals)==2 and max(i[0] for i in self.intervals.values())>=min(i[1] for i in self.intervals.values()):
                    self.failed = True
                    raise ValueError()
            self.micro += 2*sum(counts[:3])+5*counts[3]
            if self.micro>2600000:
                self.failed = True
                raise ValueError()
            return self.micro

    def admit(self, path, raw):
        with self.lock:
            if self.failed or not self.remaining or time.monotonic() >= self.deadline:
                raise ValueError()
            self.failed = True
            if self.remaining<=9 and len(self.intervals)!=2:
                raise ValueError()
            if path not in ('/v1/messages', '/v1/messages?beta=true') or len(raw) > 90000:
                raise ValueError()
            data = json.loads(raw)
            fingerprint = hashlib.sha256(json.dumps(data.get('messages'),sort_keys=True).encode()).digest()
            if fingerprint in self.seen or not data.get('messages'):
                raise ValueError()
            self.seen.add(fingerprint)
            if type(data['max_tokens'])!=int or data['model'] != MODEL or not 0 < data['max_tokens'] <= 2048:
                raise ValueError()
            if data.get('stream') is not True or any(k in data for k in ('mcp_servers','container','inference_geo','service_tier')):
                raise ValueError()
            if any(t.get('name') not in ('Agent','StructuredOutput') or 'type' in t for t in data.get('tools', [])):
                raise ValueError()
            self.remaining -= 1
            self.failed = False
            return data,12-self.remaining


class Server(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    daemon_threads = True


class Request(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        number = None
        try:
            if self.path == '/cancel':
                print('cancelled',policy.cancel(),flush=True)
                self.send_response(204)
                self.end_headers()
                return
            n = int(self.headers['Content-Length'])
            if not 0 < n <= 90000 or self.headers.get('Transfer-Encoding'):
                raise ValueError()
            raw = self.rfile.read(n)
            if len(raw)!=n:
                raise ValueError()
            data,number = policy.admit(self.path, raw)
            print('admitted', n, data['max_tokens'], flush=True)
            history = json.dumps(data['messages'])
            role = 'other'
            if not data.get('tools'):
                if 'total quantity' in history:
                    role = 'units'
                elif 'total sales' in history:
                    role = 'revenue'
            print('pending',number,role,flush=True)
            if key is None:
                connection = transport['simulated_connection'](simulator['reply'])
            else:
                connection = http.client.HTTPSConnection(transport['HOST'],timeout=40)
            lines,counts,sent,ended = transport['exchange'](
                connection,self.path,raw,key or 'offline-placeholder',self.headers.get('anthropic-beta'))
            cumulative = policy.account(counts,role,sent,ended)
            print('usage',number,role,sent,ended,*counts,cumulative,flush=True)
            number = None
            self.send_response(200)
            self.send_header('Content-Type','text/event-stream')
            self.end_headers()
            self.wfile.writelines(lines)
        except Exception:
            policy.cancel()
            if number is not None:
                print('uncertain',number,flush=True)
            print('closed',flush=True)
            self.send_error(403)


if __name__ == '__main__':
    policy = Policy()
    root = Path(__file__).resolve().parent
    transport = runpy.run_path(str(root/'transport.py'))
    try:
        key = transport['select'](sys.argv[1:],os.environ,root)
    except Exception:
        raise SystemExit('admission refused')
    if key is None:
        simulator = runpy.run_path(str(root/'simulate.py'))
    with Server('gateway',Request) as server:
        os.chmod('gateway',0o660)
        server.serve_forever()
