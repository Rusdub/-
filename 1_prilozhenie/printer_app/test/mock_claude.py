# Имитация Claude API: проверяет, что пришли картинки, и отвечает вердиктом «не тот цвет».
import json, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
class H(BaseHTTPRequestHandler):
    def do_POST(self):
        body=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        imgs=[c for c in body['messages'][0]['content'] if c['type']=='image']
        v={"failure":False,"mismatch":len(imgs)>=3,"confidence":0.9,"fix":"remap","reason":"картинок %d; золотое печатается оранжевым"%len(imgs)}
        out={"stop_reason":"end_turn","content":[{"type":"text","text":json.dumps(v,ensure_ascii=False)}]}
        d=json.dumps(out).encode(); self.send_response(200); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(d))); self.end_headers(); self.wfile.write(d)
    def log_message(self,*a): pass
HTTPServer(('127.0.0.1',int(sys.argv[1])),H).serve_forever()
