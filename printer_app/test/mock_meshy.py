# Имитация API Meshy для теста клиента: image-to-3d и print/multi-color, отдаёт файлы из аргументов.
import base64, json, sys, http.server, hashlib
PORT, GLB, MF = int(sys.argv[1]), sys.argv[2], sys.argv[3]
polls = {}
got = {}
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, code, obj=None, raw=None, ctype='application/json'):
        b = raw if raw is not None else json.dumps(obj).encode()
        self.send_response(code); self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def auth(self):
        a = self.headers.get('Authorization', '')
        if a == 'Bearer nocredits': self.send(402, {'message': 'Insufficient credits'}); return False
        if not a.startswith('Bearer msy_'): self.send(401, {'message': 'Invalid API key'}); return False
        return True
    def do_POST(self):
        if not self.auth(): return
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        if self.path.endswith('/image-to-3d'):
            u = body.get('image_url', '')
            assert u.startswith('data:image/jpeg;base64,'), u[:40]
            data = base64.b64decode(u.split(',', 1)[1])
            got['img'] = hashlib.md5(data).hexdigest()
            assert body.get('should_texture') is True and body.get('target_polycount') in (120000, 300000)
            polls['t1'] = 0; self.send(202, {'result': 't1'})
        elif self.path.endswith('/print/multi-color'):
            assert body.get('input_task_id') == 't1' and body.get('max_colors') == 3
            polls['m1'] = 0; self.send(202, {'result': 'm1'})
        else: self.send(404, {'message': 'nope'})
    def do_GET(self):
        if self.path.startswith('/files/'):
            f = GLB if self.path.endswith('.glb') else MF
            return self.send(200, raw=open(f, 'rb').read(), ctype='application/octet-stream')
        if self.path == '/got': return self.send(200, got)
        if not self.auth(): return
        tid = self.path.rsplit('/', 1)[1]
        polls[tid] = polls.get(tid, 0) + 1
        done = polls[tid] >= 2
        o = {'id': tid, 'status': 'SUCCEEDED' if done else 'IN_PROGRESS', 'progress': 100 if done else 50}
        if done: o['model_urls'] = {'glb': 'http://127.0.0.1:%d/files/m.glb' % PORT} if tid == 't1' else {'3mf': 'http://127.0.0.1:%d/files/m.3mf' % PORT}
        self.send(200, o)
http.server.HTTPServer(('127.0.0.1', PORT), H).serve_forever()
