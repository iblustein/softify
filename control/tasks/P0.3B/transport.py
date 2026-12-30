"""Fixed transport. Only a supervised decision can select a real TLS socket."""
import hashlib
import http.client
import http.server
import json
import os
from pathlib import Path
import re
import socket
import threading
import time

TASK = '2df6079f1a5802004d36c97169cdeac7e66b9529'
MODEL = 'claude-haiku-4-5-20251001'
HOST = 'api.anthropic.com'
FILES = ('gate.py','transport.py','proof.ts','runner.ts','package.json','package-lock.json',
         'out/runner.js','out/proof.js','node-linux-x64/package/bin/node')


def digest(root):
    h = hashlib.sha256()
    modules = sorted(str(p.relative_to(root)) for p in (root/'node_modules').rglob('*')
                     if p.is_file() and '.bin' not in p.parts)
    if not modules:
        raise ValueError()
    for name in (*FILES,*modules):
        h.update(name.encode()+b'\0')
        with (root/name).open('rb') as f:
            h.update(hashlib.file_digest(f,'sha256').digest())
    return h.hexdigest()


def consume(decision, candidate, actual, ledger):
    if not re.fullmatch('[0-9a-f]{40}',candidate) or not re.fullmatch('[0-9a-f]{64}',actual):
        raise ValueError()
    if not isinstance(decision,dict) or decision.get('controls') is not True:
        raise ValueError()
    if decision != dict(task=TASK,candidate=candidate,digest=actual,decision='ARCHITECT-GO',
                        controls=True,reserve_cents=25,new_cents=260):
        raise ValueError()
    with (ledger/'consumed-003').open('xb') as f:
        f.write(json.dumps(decision).encode())
        f.flush()
        os.fsync(f.fileno())
    fd = os.open(ledger,os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def select(args, env, root):
    if args == ['offline'] and not {'PROOF_MODE','CREDENTIALS_DIRECTORY','ANTHROPIC_API_KEY'} & env.keys():
        return None
    if len(args)!=2 or args[0]!='supervised' or 'CASE' in env or 'PROOF_MODE' in env:
        raise ValueError()
    credentials = Path(env['CREDENTIALS_DIRECTORY'])
    ledger = Path(env['STATE_DIRECTORY'])
    if not ledger.is_dir() or ledger.stat().st_mode & 0o077:
        raise ValueError()
    if not credentials.is_absolute() or not ledger.is_absolute() or not os.statvfs(credentials).f_flag & os.ST_RDONLY:
        raise ValueError()
    consume(json.loads((credentials/'decision').read_text()),args[1],digest(root),ledger)
    key = (credentials/'provider').read_text().strip()
    if not key or not key.isascii() or any(c.isspace() for c in key):
        raise ValueError()
    return key


def simulated_connection(reply):
    # Keep HTTP serialization and parsing identical. Substitute only the connected socket.
    client,server = socket.socketpair()
    client.settimeout(8)
    class Synthetic(http.server.BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass

        def do_POST(self):
            if self.headers['Host']!=HOST or self.headers['x-api-key']!='offline-placeholder':
                self.send_error(403)
                return
            reply(self,json.loads(self.rfile.read(int(self.headers['Content-Length']))))
    def serve():
        with server:
            Synthetic(server,(),None)
    threading.Thread(target=serve,daemon=True).start()
    connection = http.client.HTTPSConnection(HOST, timeout=8)
    connection.sock = client
    return connection


def parse(stream, model=MODEL):
    start = delta = end = False
    total = 0
    lines = []
    usage = {}
    for line in stream:
        total += len(line)
        if total>2000000:
            raise ValueError()
        lines.append(line)
        if not line.startswith(b'data:'):
            continue
        obj = json.loads(line[5:])
        kind = obj['type']
        if end or kind=='error':
            raise ValueError()
        if kind=='message_start':
            message = obj['message']
            if start or message['model']!=model or not message['id']:
                raise ValueError()
            start = True
            usage.update(message['usage'])
        elif kind=='message_delta':
            if not start or delta:
                raise ValueError()
            delta = True
            usage.update(obj['usage'])
            if 'output_tokens' not in obj['usage']:
                raise ValueError()
        elif kind=='message_stop':
            if not delta:
                raise ValueError()
            end = True
        elif kind!='ping' and (not start or delta or kind not in ('content_block_start','content_block_delta','content_block_stop')):
            raise ValueError()
    if not end:
        raise ValueError()
    counts = [usage['input_tokens'],usage.get('cache_creation_input_tokens',0),
              usage.get('cache_read_input_tokens',0),usage['output_tokens']]
    if any(type(x)!=int or x<0 for x in counts) or counts[-1]>2048 or sum(counts[:3])>90000:
        raise ValueError()
    return lines,counts


def exchange(connection, path, raw, key, beta):
    headers = {'x-api-key':key,'content-type':'application/json','anthropic-version':'2023-06-01'}
    if beta:
        headers['anthropic-beta'] = beta
    try:
        connection.request('POST',path,raw,headers)
        sent = time.monotonic_ns()
        response = connection.getresponse()
        if response.status!=200 or response.getheader('Content-Type','').split(';')[0]!='text/event-stream':
            raise ValueError()
        lines,counts = parse(response)
        return lines,counts,sent,time.monotonic_ns()
    finally:
        connection.close()
