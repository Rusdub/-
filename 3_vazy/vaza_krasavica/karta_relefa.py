# карта рельефа прямо из G-code: самая дальняя вперёд нить (Y меньше) в клетке 0,4x0,3 мм, минус сглаженная форма
import re,sys,math,numpy as np
from scipy import ndimage as nd
from PIL import Image
r=re.compile(r'([XYZE])(-?[\d.]+)');x=y=z=0;A=np.full((800,400),999.);k=-1
for l in open(sys.argv[1]):
    if l.startswith(';LAYER:'): k=int(l[7:])
    if l[:3] in('G0 ','G1 '):
        v=dict(r.findall(l.split(';')[0]));nx=float(v.get('X',x));ny=float(v.get('Y',y));e=float(v.get('E',0))
        if k>=0 and e>0 and (nx,ny)!=(x,y) and min(y,ny)<128:
            n=max(1,int(math.hypot(nx-x,ny-y)/.15));t=(np.arange(n)+.5)/n;i=((x+(nx-x)*t-48)/.4).astype(int);np.minimum.at(A[k],i,y+(ny-y)*t)
        x,y=nx,ny
import os;os.chdir('/home/user/-/3_vazy/vaza_krasavica');sys.argv=['x','y'];sys.path.insert(0,'.')
import gen as g
H=np.zeros((800,400))
for k in range(800):
    P,N,*_=g.forma(k);m=P[:,1]<0;o=np.argsort(P[m,0]);xs=np.arange(400)*.4+48.2-128;H[k]=np.interp(xs,P[m,0][o],P[m,1][o]+128,left=np.nan,right=np.nan)-A[k]
rel=np.where(np.isfinite(H)&(H>-20),H,np.nan)
L,li=g.karty();line=np.zeros((800,400),bool)
c=slice(120,280);b=rel[200:560,c];print('доля лица, где нить выступает больше 1 мм: %.0f %%'%(100*np.nanmean(b>1)),'шнур, медиана %.1f мм'%np.nanmedian(b[b>.5]),'плетение, медиана %.1f, самые выступающие зубцы %.1f'%(np.nanmedian(b[b<.3]),np.nanpercentile(b[b<.3],95)))
im=np.clip((np.nan_to_num(rel,nan=-2)+2)/3.7,0,1)[::-1];Image.fromarray((im*255).astype(np.uint8)).resize((1000,1500)).save(sys.path[0] and '/tmp/claude-0/s/129253375569/scratchpad/lamp4/rel.png')
