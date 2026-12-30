"""One-shot synthetic gateway. No general URL, credentials or model selection by clients."""
import hashlib
import http.client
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
            n = int(self.headers['Content-Length'])
            if not 0 < n <= 90000 or self.headers.get('Transfer-Encoding'):
                raise ValueError()
            raw = self.rfile.read(n)
            data = policy.admit(self.path, raw)
            print('admitted', n, data['max_tokens'], flush=True)
            if not live:
                import runpy
                runpy.run_path(str(Path(__file__).with_name('simulate.py')))['reply'](self,data)
                return
            api = http.client.HTTPSConnection('api.anthropic.com', timeout=75)
            headers = {'x-api-key': key, 'content-type':'application/json','anthropic-version':'2023-06-01'}
            if self.headers.get('anthropic-beta'):
                headers['anthropic-beta'] = self.headers['anthropic-beta']
            api.request('POST', self.path, raw, headers)
            res = api.getresponse()
            print('status',res.status,flush=True)
            if res.status != 200:
                raise ValueError()
            self.send_response(200)
            self.send_header('Content-Type','text/event-stream')
            self.end_headers()
            for line in res:
                self.wfile.write(line)
            api.close()
        except Exception:
            with policy.lock:
                policy.failed = True
            print('closed',flush=True)
            self.send_error(403)


if __name__ == '__main__':
    policy = Policy()
    live = 'CREDENTIALS_DIRECTORY' in os.environ
    if (os.environ.get('PROOF_MODE') == 'supervised') != live:
        raise SystemExit('mode mismatch')
    if live:
        key = (Path(os.environ['CREDENTIALS_DIRECTORY'])/'provider').read_text().strip()
        conn = http.client.HTTPSConnection('api.anthropic.com',timeout=10)
        conn.request('GET','/v1/models/'+MODEL,headers={'x-api-key':key,'anthropic-version':'2023-06-01'})
        response = conn.getresponse()
        if response.status != 200 or json.load(response)['id'] != MODEL:
            raise SystemExit('catalog unavailable')
        conn.close()
    with Server('gateway',Request) as server:
        os.chmod('gateway',0o660)
        server.serve_forever()
