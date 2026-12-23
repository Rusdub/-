"""То же, что aircheck.py, но в 3 процесса и с местами, где висит: python3 -I vozduh.py файл.gcode"""
import re, sys, math, collections
from multiprocessing import Pool
from shapely.geometry import LineString
from shapely.strtree import STRtree
F=sys.argv[1]; NP=3
def load(lo,hi):
    L=-1;x=y=0;lay={};pid=0;PID={};T=1
    for l in open(F):
        if l.startswith(';LAYER:'): L=int(l[7:]); continue
        if re.fullmatch(r'T\d',l.strip()): T=int(l[1]); continue
        m=re.match(r'G1 (?:F\d+ )?X([\d.]+) Y([\d.]+)(?: Z[\d.]+)? E([\d.]+)',l)
        if m:
            nx,ny=float(m[1]),float(m[2])
            if (nx,ny)!=(x,y) and lo-2<=L<=hi:
                n=max(1,int(math.hypot(nx-x,ny-y)/.8)+1)
                for q in range(n):
                    g=LineString([(x+(nx-x)*q/n,y+(ny-y)*q/n),(x+(nx-x)*(q+1)/n,y+(ny-y)*(q+1)/n)]); PID[id(g)]=(pid,T); lay.setdefault(L,[]).append(g)
            x,y=nx,ny; continue
        m=re.match(r'G[01] (?:F\d+ )?X([\d.]+) Y([\d.]+)',l)
        if m: x,y=float(m[1]),float(m[2]); pid+=1
    return lay,PID
def work(a):
    lo,hi=a; lay,PID=load(lo,hi); out=[]
    for L in range(max(lo,1),hi+1):
        if L not in lay: continue
        pg=lay.get(L-1,[])+lay.get(L-2,[]); prev=STRtree(pg); grid={}; run=0; last=None; mxr=0
        for s in lay[L]:
            if last is None or s.coords[0]!=last: run=0
            last=s.coords[-1]
            d=min([s.distance(pg[j]) for j in prev.query(s.buffer(.5))],default=99)
            cx,cy=int(s.centroid.x//2),int(s.centroid.y//2)
            if d>.45:
                near=[c for a_ in (-1,0,1) for b_ in (-1,0,1) for c in grid.get((cx+a_,cy+b_),[]) if PID[id(c)][0]!=PID[id(s)][0] and s.distance(c)<=.45]
                if not near:
                    run+=s.length
                    if run>5: out.append((L,round(run,1),PID[id(s)][1],tuple(round(v) for v in s.coords[0])))
                else: run=0
            else: run=0
            grid.setdefault((cx,cy),[]).append(s)
    return out
if __name__=='__main__':
    n=max(int(l[7:]) for l in open(F) if l.startswith(';LAYER:'))+1; w=collections.Counter(); L=-1
    for l in open(F):
        if l.startswith(';LAYER:'): L=int(l[7:])
        elif l.startswith('G1'): w[L]+=1
    # куски поровну по числу строк
    tot=sum(w.values()); ch=[]; lo=0; acc=0
    for k in range(n):
        acc+=w[k]
        if acc>tot/12 or k==n-1: ch.append((lo,k)); lo=k+1; acc=0
    with Pool(NP) as p: R=sum(p.imap_unordered(work,ch),[])
    by=collections.defaultdict(list)
    for r in R: by[r[0]].append(r)
    for k in sorted(by): q=by[k]; m=max(q,key=lambda r:r[1]); print('слой',k,'висит отрезков',len(q),'пролёт до',m[1],'мм, головка T%d'%m[2],m[3])
    print('итого в воздухе:',len(R))
