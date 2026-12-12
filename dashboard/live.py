"""Read via Kali loopback. Receive aggregate snapshots from the lab Jenkins bridge only."""
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from threading import Thread

CACHE = Path.home() / '.local/state/devsecops-dashboard/latest.json'
TOOLS = {'semgrep', 'gitleaks', 'trivy', 'trivy-image', 'zap'}
LEVELS = {'SECRET', 'INFO', 'LOW', 'MEDIUM', 'WARNING', 'ERROR', 'HIGH', 'CRITICAL', 'UNKNOWN'}
STATES = ('PASS', 'ERROR', 'BLOCK')


def require(condition):
    if not condition:
        raise ValueError('Invalid dashboard snapshot')


def number(value):
    return type(value) is int and 0 <= value < 2**53


def validate(rows):
    require(isinstance(rows, list) and 1 <= len(rows) <= 50)
    previous = 2**53
    for row in rows:
        require(isinstance(row, dict) and row.keys() == {
            'n', 'status', 'start', 'duration', 'gate', 'checks', 'tools', 'sbom'})
        require(all(number(row[k]) for k in ('n', 'start', 'duration')))
        require(0 < row['n'] < previous)
        previous = row['n']
        require(row['sbom'] is None or number(row['sbom']))
        require(row['status'] in ('SUCCESS', 'FAILURE', 'ABORTED', 'UNSTABLE', 'NOT_BUILT'))
        require(row['gate'] is None or row['gate'] in STATES)
        for key in ('checks', 'tools'):
            require(isinstance(row[key], dict) and row[key].keys() <= TOOLS)
        require(all(s in STATES for s in row['checks'].values()))
        for counts in row['tools'].values():
            require(isinstance(counts, dict) and counts.keys() <= LEVELS)
            require(all(number(n) for n in counts.values()))


class Handler(BaseHTTPRequestHandler):
    timeout = 5

    def reply(self, code, body=b'', mime='application/json'):
        self.send_response(code)
        self.send_header('Content-Type', mime)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.server.server_address[0] != '127.0.0.1' or self.headers.get('Host') != '127.0.0.1:18762':
            return self.reply(403)
        if self.path == '/latest.json' and CACHE.exists():
            return self.reply(200, CACHE.read_bytes())
        if self.path == '/':
            return self.reply(200, Path(__file__).with_name('index.html').read_bytes(), 'text/html; charset=utf-8')
        return self.reply(404)

    def do_POST(self):
        if (self.server.server_address[0] != '172.18.0.1' or self.client_address[0] != '172.18.0.3'
                or self.path != '/devsecops-test' or self.headers.get('Content-Type') != 'application/json'):
            return self.reply(403)
        try:
            length = int(self.headers.get('Content-Length', 0))
            require(0 < length <= 131072)
            rows = json.loads(self.rfile.read(length))
            validate(rows)
        except (ValueError, RecursionError):
            return self.reply(400)
        if CACHE.exists() and rows[0]['n'] <= json.loads(CACHE.read_bytes())[0]['n']:
            return self.reply(409)
        tmp = CACHE.with_suffix('.tmp')
        tmp.write_text(json.dumps(rows), encoding='utf-8')
        tmp.replace(CACHE)
        self.reply(201)


if __name__ == '__main__':
    from http.server import ThreadingHTTPServer
    os.umask(0o077)
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    with HTTPServer(('172.18.0.1', 18763), Handler) as receiver, ThreadingHTTPServer(('127.0.0.1', 18762), Handler) as ui:
        Thread(target=ui.serve_forever, daemon=True).start()
        receiver.serve_forever()
