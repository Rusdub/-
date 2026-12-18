# Имитация IP-камеры: RTSP с паролем Digest, путь /h264/ch1/main/av_stream, звук PCMU 8 кГц (синус 440 Гц) поверх TCP.
import socket, threading, hashlib, sys, math, struct, time, re
PORT=int(sys.argv[1]); USER='admin'; PASS='ABCDEF'; REALM='cam'; NONCE='n0nce'; PATH='/h264/ch1/main/av_stream'
def md5(s): return hashlib.md5(s.encode()).hexdigest()
def ulaw(x):
    s=0x80 if x<0 else 0; x=min(32635,abs(x))+0x84; e=7
    while e>0 and not (x & (0x4000>>(7-e))) : e-=1
    e=max(0,min(7,int(math.log2(x>>7)) if x>>7 else 0)); m=(x>>(e+3))&0x0F
    return (~(s|(e<<4)|m))&0xFF
SDP="v=0\r\no=- 0 0 IN IP4 127.0.0.1\r\ns=cam\r\nt=0 0\r\nm=video 0 RTP/AVP 96\r\na=rtpmap:96 H264/90000\r\na=control:trackID=1\r\nm=audio 0 RTP/AVP 0\r\na=rtpmap:0 PCMU/8000\r\na=control:trackID=2\r\n"
def client(c):
    f=c.makefile('rb'); playing=False; seq=0; ts=0; ph=0
    while True:
        req=b''
        while not req.endswith(b'\r\n\r\n'):
            ch=f.read(1)
            if not ch: return
            req+=ch
        t=req.decode(); m=t.split(' ')[0]; uri=t.split(' ')[1]; cs=re.search(r'CSeq: (\d+)',t).group(1)
        a=re.search(r'Authorization: Digest .*response="([0-9a-f]+)"',t)
        ok=a and a.group(1)==md5(md5(USER+':'+REALM+':'+PASS)+':'+NONCE+':'+md5(m+':'+uri))
        if not ok:
            c.sendall(('RTSP/1.0 401 Unauthorized\r\nCSeq: %s\r\nWWW-Authenticate: Digest realm="%s", nonce="%s"\r\n\r\n'%(cs,REALM,NONCE)).encode()); continue
        if m=='DESCRIBE':
            if not uri.endswith(PATH): c.sendall(('RTSP/1.0 404 Not Found\r\nCSeq: %s\r\n\r\n'%cs).encode()); continue
            c.sendall(('RTSP/1.0 200 OK\r\nCSeq: %s\r\nContent-Base: %s/\r\nContent-Type: application/sdp\r\nContent-Length: %d\r\n\r\n%s'%(cs,uri,len(SDP),SDP)).encode())
        elif m=='SETUP': c.sendall(('RTSP/1.0 200 OK\r\nCSeq: %s\r\nSession: 12345;timeout=60\r\nTransport: RTP/AVP/TCP;unicast;interleaved=0-1\r\n\r\n'%cs).encode())
        elif m=='PLAY':
            c.sendall(('RTSP/1.0 200 OK\r\nCSeq: %s\r\nSession: 12345\r\n\r\n'%cs).encode())
            def stream():
                nonlocal seq,ts,ph
                try:
                    while True:
                        pay=bytes(ulaw(int(12000*math.sin(2*math.pi*440*(ph+i)/8000))) for i in range(160)); ph+=160
                        rtp=struct.pack('>BBHII',0x80,0,seq&0xFFFF,ts,1234)+pay; seq+=1; ts+=160
                        c.sendall(b'$'+bytes([0])+struct.pack('>H',len(rtp))+rtp); time.sleep(0.02)
                except Exception: pass
            threading.Thread(target=stream,daemon=True).start()
        elif m=='TEARDOWN': c.sendall(('RTSP/1.0 200 OK\r\nCSeq: %s\r\n\r\n'%cs).encode()); return
        else: c.sendall(('RTSP/1.0 200 OK\r\nCSeq: %s\r\nPublic: DESCRIBE, SETUP, PLAY, TEARDOWN\r\n\r\n'%cs).encode())
s=socket.socket(); s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1); s.bind(('127.0.0.1',PORT)); s.listen(5)
while True:
    c,_=s.accept(); threading.Thread(target=client,args=(c,),daemon=True).start()
