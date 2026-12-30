"""One-shot synthetic gateway. No general URL, credentials or model selection by clients."""
import hashlib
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
        self.deadline = time.monotonic() + 900
        self.remaining = 12
        self.seen = set()
        self.lock = threading.Lock()
        self.failed = False

    def cancel(self):
        with self.lock:
            self.failed = True
            return 12 - self.remaining

    def admit(self, path, raw):
        with self.lock:
            if self.failed or not self.remaining or time.monotonic() >= self.deadline:
                raise ValueError()
            self.failed = True
            if path not in ('/v1/messages', '/v1/messages?beta=true') or len(raw) > 90000:
                raise ValueError()
            data = json.loads(raw)
            fingerprint = hashlib.sha256(json.dumps(data.get('messages'),sort_keys=True).encode()).digest()
            if fingerprint in self.seen or not data.get('messages'):
                raise ValueError()
            self.seen.add(fingerprint)
            if data['model'] != MODEL or not 0 < data['max_tokens'] <= 2048:
                raise ValueError()
            if data.get('stream') is not True or any(k in data for k in ('mcp_servers','container','inference_geo','service_tier')):
                raise ValueError()
            if any(t.get('name') not in ('Agent','StructuredOutput') or 'type' in t for t in data.get('tools', [])):
                raise ValueError()
            self.remaining -= 1
            self.failed = False
            return data


class Server(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    daemon_threads = True


class Request(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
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
            data = policy.admit(self.path, raw)
            print('admitted', n, data['max_tokens'], flush=True)
            simulator['reply'](self,data)
        except Exception:
            policy.cancel()
            print('closed',flush=True)
            self.send_error(403)


if __name__ == '__main__':
    policy = Policy()
    if 'CREDENTIALS_DIRECTORY' in os.environ or 'PROOF_MODE' in os.environ:
        raise SystemExit('offline only')
    simulator = runpy.run_path(str(Path(__file__).with_name('simulate.py')))
    with Server('gateway',Request) as server:
        os.chmod('gateway',0o660)
        server.serve_forever()
