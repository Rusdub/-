# Честный рендер по G-code: каждая дорожка — нить толщиной сопла, свет и тень по её направлению
import re,sys,numpy as np,matplotlib.colors as mc
from PIL import Image
fn,out,cols=sys.argv[1],sys.argv[2],sys.argv[3].split(",")
C=np.array([mc.to_rgb(c) for c in cols]);t=0;x=y=z=0;S=[]
for l in open(fn):
    if re.match(r"T\d\b",l): t=int(l[1]);continue
    if l.startswith("G1") or l.startswith("G0"):
        m=dict(re.findall(r"([XYZE])([-\d.]+)",l));nx=float(m.get('X',x));ny=float(m.get('Y',y));nz=float(m.get('Z',z))
        if 'E' in m and float(m['E'])>0 and l.startswith("G1") and ('X' in m or 'Y' in m) and nz>0.5 and np.hypot(nx-128,ny-128)<120: S.append((x,y,z,nx,ny,nz,t))
        x,y,z=nx,ny,nz
S=np.array(S);a=S[:,:3];b=S[:,3:6];L=np.linalg.norm(b-a,axis=1);n=np.maximum(1,(L/0.25).astype(int))
idx=np.repeat(np.arange(len(S)),n);fr=(np.arange(n.sum())-np.repeat(np.cumsum(n)-n,n))/np.repeat(n,n)
P=a[idx]+(b-a)[idx]*fr[:,None];T=(b-a)[idx]/np.maximum(1e-6,L[idx])[:,None];tool=S[idx,6].astype(int)
P[:,0]-=128;P[:,1]-=128
up=np.array([0,0,1.0]);N=np.cross(T,up);rad=np.stack([P[:,0],P[:,1],0*P[:,0]],1)
N=N*np.sign((N*rad).sum(1))[:,None];N/=np.maximum(1e-6,np.linalg.norm(N,axis=1))[:,None]
pitch=np.radians(-12);cp,sp=np.cos(pitch),np.sin(pitch)
X=P[:,0];D=P[:,1]*cp+P[:,2]*sp;Y=-P[:,2]*cp+P[:,1]*sp          # D<0 — к зрителю
Ncam_d=N[:,1]*cp+N[:,2]*sp
sc=4.0;W=int((X.max()-X.min())*sc)+40;H=int((Y.max()-Y.min())*sc)+40
px=((X-X.min())*sc+20).astype(int);py=((Y-Y.min())*sc+20).astype(int)
Ld=np.array([-0.45,-0.75,0.5]);Ld/=np.linalg.norm(Ld)
lam=np.clip((N*Ld).sum(1),0,1)
# нить круглая: сбоку от оси дорожки нормаль наклоняется — даём каждому пикселю свой оттенок
img=np.full((H,W,3),0.96);zb=np.full((H,W),1e9)
o=np.argsort(D)
for dy in (-2,-1,0,1,2):
  for dx in (-2,-1,0,1,2):
    if dx*dx+dy*dy>5: continue
    bend=dy/2.5*0.55
    sh=np.clip(lam*0.75+0.25+bend*(-0.6)+0.1,0,1.2)
    col=C[tool]*(0.25+0.85*sh)[:,None]+0.25*np.clip(lam-0.6,0,1)[:,None]**2
    yy=np.clip(py+dy,0,H-1);xx=np.clip(px+dx,0,W-1)
    d=D+0.05*(dx*dx+dy*dy)
    # z-buffer: ближайшая точка побеждает
    order=np.argsort(-d)
    zb_flat=zb.reshape(-1);img_flat=img.reshape(-1,3);k=yy[order]*W+xx[order]
    img_flat[k]=np.where((d[order]<zb_flat[k])[:,None],np.clip(col[order],0,1),img_flat[k]);zb_flat[k]=np.minimum(zb_flat[k],d[order])
Image.fromarray((img*255).astype(np.uint8)).save(out)
print(W,H,len(P))
