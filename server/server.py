#!/usr/bin/env python3
"""Erinnerungen sync service: receives recordings from the iPad, admin page for the family.

Runs behind nginx on 127.0.0.1. Two areas:
  /api/...    used by the iPad app; needs the upload key (header X-Key)
  /admin/...  admin page; nginx protects it with a password (basic auth)
nginx maps /erinnerungen/api/X -> /api/X and /erinnerungen/admin/X -> /admin/X,
so a request from outside can never reach /admin/ through the api location.

Deleting never destroys anything: the file moves to trash/ and the iPad drops its copy.
Only the Python standard library is used.
"""
import hmac, html, json, os, re, shutil, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

PORT = int(os.environ.get('PORT', '8472'))
KEY = os.environ.get('UPLOAD_KEY', '')
DATA = os.environ.get('STATE_DIRECTORY', '/var/lib/erinnerungen')
FILES, TRASH, META = os.path.join(DATA, 'files'), os.path.join(DATA, 'trash'), os.path.join(DATA, 'meta.json')
MAX_UPLOAD = 300 * 1024 * 1024
NAME_OK = re.compile(r'^[\w.-]{1,80}$')
EXT = {'audio/mp4': 'm4a', 'audio/webm': 'webm'}

lock = threading.Lock()


def load():
    try:
        with open(META) as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def save(meta):
    tmp = META + '.tmp'
    with open(tmp, 'w') as f:
        json.dump(meta, f, indent=1, ensure_ascii=False)
        f.flush(); os.fsync(f.fileno())
    os.replace(tmp, META)


class Handler(BaseHTTPRequestHandler):
    server_version = 'erinnerungen'

    def log_message(self, fmt, *args):  # journald adds the time
        print(f'{self.headers.get("X-Real-IP", "-")} {fmt % args}', flush=True)

    def reply(self, code, body=b'', ctype='application/json'):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(body)

    def keyed(self):
        given = self.headers.get('X-Key', '')
        return bool(KEY) and hmac.compare_digest(given.encode(), KEY.encode())

    def body_json(self):
        if not self.headers.get('Content-Type', '').startswith('application/json'):
            return None  # JSON only: a foreign website cannot send this without a CORS preflight
        n = int(self.headers.get('Content-Length') or 0)
        if n > 10000:
            return None
        try:
            return json.loads(self.rfile.read(n) or b'{}')
        except ValueError:
            return None

    # ---------- routing ----------
    def do_GET(self):
        u = urlparse(self.path)
        if u.path == '/api/state':
            return self.state() if self.keyed() else self.reply(403, {'error': 'key'})
        if u.path in ('/admin', '/admin/'):
            return self.reply(200, ADMIN_HTML, 'text/html; charset=utf-8')
        if u.path == '/admin/list':
            return self.admin_list()
        m = re.fullmatch(r'/admin/file/(\d+)', u.path)
        if m:
            return self.send_audio(m.group(1), 'download' in parse_qs(u.query))
        self.reply(404, {'error': 'not found'})

    do_HEAD = do_GET

    def do_PUT(self):
        u = urlparse(self.path)
        if u.path != '/api/upload':
            return self.reply(404, {'error': 'not found'})
        if not self.keyed():
            return self.reply(403, {'error': 'key'})
        self.upload({k: v[0] for k, v in parse_qs(u.query).items()})

    def do_POST(self):
        path = urlparse(self.path).path
        if path not in ('/admin/rename', '/admin/delete'):
            return self.reply(404, {'error': 'not found'})
        data = self.body_json()
        if not data or not str(data.get('id', '')).isdigit():
            return self.reply(400, {'error': 'bad request'})
        with lock:
            meta = load()
            rec = meta.get(str(data['id']))
            if not rec or rec.get('deleted'):
                return self.reply(404, {'error': 'unknown recording'})
            if path == '/admin/rename':
                rec['title'] = str(data.get('title', '')).strip()[:120]
            else:
                os.makedirs(TRASH, exist_ok=True)
                src = os.path.join(FILES, rec['file'])
                if os.path.exists(src):
                    shutil.move(src, os.path.join(TRASH, rec['file']))
                rec['deleted'] = int(time.time() * 1000)
            save(meta)
        self.reply(200, {'ok': True})

    # ---------- iPad ----------
    def upload(self, q):
        rid, name = q.get('id', ''), q.get('name', '')
        n = int(self.headers.get('Content-Length') or 0)
        if not rid.isdigit() or not NAME_OK.match(name) or not 0 < n <= MAX_UPLOAD:
            return self.reply(400, {'error': 'bad request'})
        mime = q.get('mime', 'audio/mp4').split(';')[0]
        fname = f'{name.rsplit(".", 1)[0]}.{EXT.get(mime, "audio")}'
        os.makedirs(FILES, exist_ok=True)
        tmp = os.path.join(FILES, f'.{rid}.part')
        with open(tmp, 'wb') as f:
            left = n
            while left:
                chunk = self.rfile.read(min(left, 1 << 20))
                if not chunk:
                    break
                f.write(chunk); left -= len(chunk)
            f.flush(); os.fsync(f.fileno())
        if left:
            os.remove(tmp)
            return self.reply(400, {'error': 'incomplete'})
        with lock:
            meta = load()
            rec = meta.get(rid)
            if rec:  # sent twice (an answer got lost): keep the first copy
                os.remove(tmp)
                return self.reply(200, {'ok': True, 'again': True})
            os.replace(tmp, os.path.join(FILES, fname))
            num = lambda k: int(q[k]) if q.get(k, '').isdigit() else None
            meta[rid] = {'file': fname, 'mime': mime, 'size': n, 'start': num('start'), 'end': num('end'),
                         'uploaded': int(time.time() * 1000), 'title': ''}
            save(meta)
        self.reply(200, {'ok': True})

    def state(self):
        with lock:
            meta = load()
        self.reply(200, {
            'have': [int(i) for i in meta],
            'deleted': [int(i) for i, r in meta.items() if r.get('deleted')],
            'titles': {i: r['title'] for i, r in meta.items() if r.get('title') and not r.get('deleted')},
        })

    # ---------- admin ----------
    def admin_list(self):
        with lock:
            meta = load()
        rows = [{'id': int(i), **r} for i, r in meta.items() if not r.get('deleted')]
        self.reply(200, sorted(rows, key=lambda r: -(r.get('start') or 0)))

    def send_audio(self, rid, download):
        with lock:
            rec = load().get(rid)
        if not rec or rec.get('deleted'):
            return self.reply(404, {'error': 'not found'})
        path = os.path.join(FILES, rec['file'])
        size = os.path.getsize(path)
        start, end = 0, size - 1
        m = re.fullmatch(r'bytes=(\d*)-(\d*)', self.headers.get('Range', ''))
        if m and (m.group(1) or m.group(2)):  # Safari plays audio only with range requests
            if m.group(1):
                start, end = int(m.group(1)), min(int(m.group(2) or end), end)
            else:
                start = max(0, size - int(m.group(2)))
            if start > end:
                self.send_response(416); self.send_header('Content-Range', f'bytes */{size}'); self.end_headers()
                return
            self.send_response(206)
            self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
        else:
            self.send_response(200)
        self.send_header('Content-Type', rec['mime'])
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Content-Length', str(end - start + 1))
        if download:
            self.send_header('Content-Disposition', f'attachment; filename="{rec["file"]}"')
        self.end_headers()
        if self.command == 'HEAD':
            return
        with open(path, 'rb') as f:
            f.seek(start)
            left = end - start + 1
            while left:
                chunk = f.read(min(left, 1 << 16))
                if not chunk:
                    break
                self.wfile.write(chunk); left -= len(chunk)


ADMIN_HTML = '''<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex"><title>Erinnerungen · Admin</title>
<style>
 body { font: 17px -apple-system, system-ui, sans-serif; max-width: 900px; margin: 2em auto; padding: 0 1em; color: #222; }
 h1 { font-size: 1.6em; } .muted { color: #777; font-size: .9em; }
 .rec { border-bottom: 1px solid #ddd; padding: 1em 0; }
 .rec input { font: inherit; width: 60%; padding: .3em; }
 .rec audio { display: block; width: 100%; margin: .6em 0; }
 button, a.btn { font: inherit; padding: .3em .8em; margin-right: .4em; cursor: pointer; }
 .del { color: #b00; }
</style></head><body>
<h1>👵 Erinnerungen</h1>
<p class="muted">Names you give appear in her Anhören list. Deleting moves the file to the server's trash
and removes it from her iPad the next time it syncs (within about 5 minutes).</p>
<div id="list">Loading …</div>
<script>
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';');
const day = t => new Date(t).toLocaleString('de-DE', { weekday: 'short', day: 'numeric', month: 'long', year: 'numeric', hour: '2-digit', minute: '2-digit' });
const len = r => r.end && r.start ? Math.max(1, Math.round((r.end - r.start) / 60000)) + ' min' : '';
async function post(url, data) {
  const r = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });
  if (!r.ok) alert('Error ' + r.status);
  return r.ok;
}
async function load() {
  const rows = await (await fetch('list')).json();
  const el = document.getElementById('list');
  if (!rows.length) { el.textContent = 'No recordings yet.'; return; }
  el.innerHTML = rows.map(r => `<div class="rec" data-id="${r.id}">
    <b>${day(r.start)}</b> <span class="muted">${len(r)} · ${(r.size / 1048576).toFixed(1)} MB · ${esc(r.file)}</span><br>
    <input value="${esc(r.title)}" placeholder="Name, e.g. Kindheit in Jena"> <button class="save">Save name</button>
    <audio controls preload="none" src="file/${r.id}"></audio>
    <a class="btn" href="file/${r.id}?download">Download</a> <button class="del">Delete</button></div>`).join('');
  for (const d of el.querySelectorAll('.rec')) {
    const id = +d.dataset.id;
    d.querySelector('.save').onclick = async () => { if (await post('rename', { id, title: d.querySelector('input').value })) d.querySelector('.save').textContent = 'Saved ✓'; };
    d.querySelector('input').oninput = () => d.querySelector('.save').textContent = 'Save name';
    d.querySelector('.del').onclick = async () => { if (confirm('Delete this recording? It also disappears from her iPad.') && await post('delete', { id })) d.remove(); };
  }
}
load();
</script></body></html>'''

if __name__ == '__main__':
    if not KEY:
        raise SystemExit('UPLOAD_KEY is not set')
    os.makedirs(FILES, exist_ok=True)
    print(f'listening on 127.0.0.1:{PORT}, data in {DATA}', flush=True)
    ThreadingHTTPServer(('127.0.0.1', PORT), Handler).serve_forever()
