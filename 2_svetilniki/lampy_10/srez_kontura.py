"""Срез верхнего века по высоте: наружный край нитей в столбике X, старый и новый файл."""
import re,sys,numpy as np
from PIL import Image,ImageDraw
r=re.compile(r'([XYZE])(-?\d*\.?\d+)'); X0=106+31.5; K=60; Z0,Z1=119,130
def seg(fn):
    x=y=z=0.;o=[];on=False;t=0;lh=.3
    for l in open(fn):
        if l.startswith(';LAYER:'): on=True; zl=(int(l[7:])+1)*.3
        if l[0]=='T' and l[1:2].isdigit(): t=int(l[1])
        if l[:3] not in('G0 ','G1 '): continue
        v={a:float(b) for a,b in r.findall(l.split(';')[0])}; nx,ny=v.get('X',x),v.get('Y',y); z=v.get('Z',z)
        if on and Z0<z<Z1 and v.get('E',0)>0 and min(x,nx)<=X0<=max(x,nx) and nx!=x and max(y,ny)<100:
            e=v['E']*2.40528/np.hypot(nx-x,ny-y); half=abs(z/.3-round(z/.3))>.2; o.append((y+(ny-y)*(X0-x)/(nx-x),z,t,half,e))
        x,y=nx,ny
    return o
im=[]
for f in sys.argv[1:3]:
    q=seg(f); y0=min(a[0] for a in q)-1; I=Image.new('RGB',(7*K,int((Z1-Z0)*K)),'white'); d=ImageDraw.Draw(I)
    for y,z,t,h,e in q:
        th=.15 if e<.1 else .3; w=min(e/th,.8); d.rounded_rectangle([(y-w/2-y0)*K,(Z1-z)*K,(y+w/2-y0)*K,(Z1-z+th)*K],4,fill=[(150,150,155),(60,90,220),(225,170,40),(150,60,45)][t],outline='black')
    im.append(I)
o=Image.new('RGB',(im[0].width*2+20,im[0].height),'red'); o.paste(im[0],(0,0)); o.paste(im[1],(im[0].width+20,0)); o.save(sys.argv[3])
