# вид по G-code: слева — цветной слой, справа — «через линзу» прямо и под углом (n=1,57)
import re, math, numpy as np
from PIL import Image, ImageDraw
F='Glaz_proba_2sht.gcode'; S=30; im=Image.new('RGB',(26*S,26*S),(235,235,235)); d=ImageDraw.Draw(im); L=-1; t=1; x=y=0
col={1:(22,22,24),3:(206,150,40)}
for l in open(F):
    if l.startswith(';LAYER'): L+=1
    if re.match(r'T\d$',l): t=int(l[1])
    if L>2: break
    m=re.match(r'G[01] X([\d.]+) Y([\d.]+)( E)?',l)
    if m:
        nx,ny=float(m[1]),float(m[2])
        if m[3] and nx>130 and t in col: d.line([((x-135)*S,(141-y)*S),((nx-135)*S,(141-ny)*S)],fill=col[t],width=int(.47*S)); 
        x,y=nx,ny
tex=np.array(im).astype(float); R=13.0; zc=-5.0; n=1.57; N=560
def look(ang):
    a=math.radians(ang); D=np.array([0,-math.sin(a),-math.cos(a)]) @ np.array([[0,1,0],[1,0,0],[0,0,1]])
    u=np.array([math.cos(a),0,-math.sin(a)]); u=np.array([D[2]*-1,0,D[0]]); u/=np.linalg.norm(u); v=np.array([0,1.,0])
    g=np.linspace(-14,14,N); X,Y=np.meshgrid(g,-g); O=X[...,None]*u+Y[...,None]*v-D*60
    oc=O-np.array([0,0,zc]); b=(oc@D); c=(oc**2).sum(-1)-R*R; disc=b*b-c; tt=-b-np.sqrt(np.maximum(disc,0)); P=O+tt[...,None]*D
    hit=(disc>0)&(P[...,2]>=0); Nn=(P-np.array([0,0,zc]))/R; ci=-(Nn@D); r=1/n; T=r*D+(r*ci-np.sqrt(np.maximum(1-r*r*(1-ci**2),0)))[...,None]*Nn
    s=-P[...,2]/T[...,2]; Q=P+s[...,None]*T; px=((Q[...,0]+13)*S).astype(int); py=((13-Q[...,1])*S).astype(int)
    ok=hit&(Q[...,0]**2+Q[...,1]**2<12.2**2); out=np.full((N,N,3),70.); out[hit]=(40,34,26); out[ok]=tex[np.clip(py,0,26*S-1)[ok],np.clip(px,0,26*S-1)[ok]]
    Lh=np.array([-.4,.5,.77]); H=Lh-D; H/=np.linalg.norm(H); sp=np.clip(Nn@H,0,1)**250; out[hit]+= (230*sp[hit])[:,None]; return out
ims=[np.array(im.resize((N,N))).astype(float)]+[look(a) for a in (0,30,55)]
Image.fromarray(np.hstack(ims).clip(0,255).astype(np.uint8)).save('vid.png')
