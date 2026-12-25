"""Сколько нитей выступает за предыдущий слой дальше 0,30 мм: python3 -I naves.py файл.gcode 60 (до какой высоты, мм). Слоёв с >15 % быть не должно: TPU там провисает."""
import sys,re,math,numpy as np
from scipy.spatial import cKDTree
# худшие слои: длина нитей, которые выступают за предыдущий слой больше чем на 0,30 мм (без перемычек >2 мм)
f=sys.argv[1]; x=y=z=0.; C=[]; prev=None; pz=None; out=[]
def end():
    global prev,C
    if len(C)>5:
        A=np.array(C)
        if prev is not None:
            d,_=cKDTree(prev).query(A,workers=1); m=(d>.30)&(d<2); out.append((m.sum()*.5,pz,m.mean()*100,A[m].mean(0).round() if m.any() else 0))
        prev=A
    C=[]
lz=0
for l in open(f,errors='ignore'):
    if l[:3] not in('G1 ','G0 '): continue
    d={q[0]:float(q[1:]) for q in l.split(';')[0].split()[1:] if re.match(r'[XYZE]-?[\d.]+$',q)}
    nx,ny=d.get('X',x),d.get('Y',y); z=d.get('Z',z)
    if z>int(sys.argv[2]): break
    if d.get('E',0)>0 and (nx,ny)!=(x,y):
        if abs(z-lz)>.05: end(); lz=z; pz=z
        n=max(1,int(math.hypot(nx-x,ny-y)/.5)); C+=[(x+(nx-x)*(i+.5)/n,y+(ny-y)*(i+.5)/n) for i in range(n)]
    x,y=nx,ny
end(); s=sum(o[0] for o in out[2:]); t=sorted(out[2:],key=lambda o:-o[2])[:3]
print(f.split('/')[-1],'слоёв',len(out),'| выступающих всего %.1f м'%(s/1000),'| слоёв с >15%%: %d'%sum(o[2]>15 for o in out[2:]),'| худшие',[(round(o[1],1),round(o[2]),list(o[3])) for o in t])
