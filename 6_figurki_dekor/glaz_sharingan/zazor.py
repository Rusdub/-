"""Пустоты под дуговыми проходами: где под нитью нет пластика ближе 0,6 мм."""
import re, math, numpy as np
from scipy.spatial import cKDTree
P=[];Q=[];x=y=z=0
for l in open('Glaz_sharingan_2sht.gcode'):
    if l[:2] not in('G0','G1'): continue
    v={a:float(b) for a,b in re.findall(r'([XYZE])([-\d.]+)',l)};nx,ny,nz=v.get('X',x),v.get('Y',y),v.get('Z',z);d=math.hypot(nx-x,ny-y)
    if v.get('E',0)>0 and d>.02 and ny>110:
        n=int(d/.15)+2;t=np.linspace(0,1,n);(Q if 'Z' in v else P).append(np.c_[x+(nx-x)*t,y+(ny-y)*t,z+(nz-z)*t])
    x,y,z=nx,ny,nz
P=np.concatenate(P);Q=np.concatenate(Q)[::7];g=np.array([q[2]-P[i,2].max() if i else 9 for q,i in zip(Q,cKDTree(P[:,:2]).query_ball_point(Q[:,:2],.33))])
b=g>.6;print('зазор мин %.2f, без опоры %d из %d'%(g.min(),b.sum(),len(g)));
r=np.hypot(Q[b,0]-108,Q[b,1]-128); print('радиусы',np.unique(r.round(1),return_counts=True)); print(np.c_[Q[b][:12].round(2),g[b][:12].round(2)])
