import json,time,os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
S=os.path.dirname(os.path.abspath(__file__))+'/state.json'
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def out(self,b,ct="application/json"):
        self.send_response(200); self.send_header("Content-Type",ct); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        raw=self.rfile.read(int(self.headers.get("Content-Length",0))); s=json.load(open(S)); ep=self.path.strip("/")
        if ep=="detail": return self.out(json.dumps({"code":0,"message":"Success","detail":s}).encode())
        open(os.path.dirname(S)+'/cmds.log','ab').write(raw+b"\n"); self.out(b'{"code":0,"message":"Success"}')
    def do_GET(self):
        jp=open('/home/user/-/1_prilozhenie/printer_app/design/cam.jpg','rb').read()
        self.send_response(200); self.send_header("Content-Type","multipart/x-mixed-replace; boundary=b"); self.end_headers()
        try:
            while True: self.wfile.write(b"--b\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n"%len(jp)+jp+b"\r\n"); time.sleep(.5)
        except Exception: pass
ThreadingHTTPServer(("127.0.0.1",8898),H).serve_forever()
