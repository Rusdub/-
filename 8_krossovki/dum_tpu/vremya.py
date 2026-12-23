"""Время печати по G-code с разгонами принтера (Klipper: ускорение, Z 20 мм/с и 300 мм/с², угловая 9). python3 -I vremya.py файл [уск] → движение, по видам, смены"""
import re,math,sys
def est(fn,acc=10000.,scv=9.,zacc=300.,zv=20.,eacc=5000.,evmax=50.):
    x=y=z=0.;f=1000;P=[];T={'печать':0,'переезд':0,'Z':0,'E':0,'пауза':0};tc=0;seg=[]
    def flush():
        # двухпроходный профиль скоростей для цепочки XY-движений
        n=len(seg)
        if not n: return
        vj=[0.]*(n+1)
        for i in range(1,n):
            a,b=seg[i-1],seg[i]; c=-(a[1]*b[1]+a[2]*b[2]); c=max(-1.,min(1.,c)); 
            if c>.999999: v=0.
            else:
                s=math.sqrt(max(0.,(1-c)/2)); v=1e9 if s>=.999999 else math.sqrt(scv*scv*(math.sqrt(2)-1)*s/(1-s))
            vj[i]=min(v,a[3],b[3])
        for i in range(n): vj[i+1]=min(vj[i+1],math.sqrt(vj[i]**2+2*acc*seg[i][0]))
        for i in range(n-1,-1,-1): vj[i]=min(vj[i],math.sqrt(vj[i+1]**2+2*acc*seg[i][0]))
        for i in range(n):
            d,_,_,V,k=seg[i]; a,b=vj[i],vj[i+1]; vp=min(V,math.sqrt((2*acc*d+a*a+b*b)/2)); da=(vp*vp-a*a)/2/acc; db=(vp*vp-b*b)/2/acc
            T[k]+=(vp-a)/acc+(vp-b)/acc+max(0.,d-da-db)/vp
        seg.clear()
    for l in open(fn,errors='ignore'):
        if l[0]=='T' and l[1:2].isdigit(): tc+=1; flush(); continue
        if l[:3]=='G4 ': m=re.search(r'P(\d+)',l); T['пауза']+=int(m[1])/1000 if m else 0; flush(); continue
        if l[:2] not in('G0','G1'): continue
        v={}
        for w in l.split(';')[0].split()[1:]:
            try: v[w[0]]=float(w[1:])
            except ValueError: pass
        f=v.get('F',f); nx,ny,nz=v.get('X',x),v.get('Y',y),v.get('Z',z); d=math.hypot(nx-x,ny-y); dz=abs(nz-z); e=v.get('E',0.); V=f/60
        if d<1e-4:
            flush()
            if dz>1e-6: s,a,V,k=dz,zacc,min(V,zv),'Z'
            else: s,a,V,k=abs(e),eacc,min(V,evmax),'E'
            if s>0: T[k]+= 2*math.sqrt(s/a) if s<V*V/a else s/V+V/a
        else:
            if dz>1e-6: V=min(V,zv*math.hypot(d,dz)/dz)
            seg.append((d,(nx-x)/d,(ny-y)/d,min(V,600.),'печать' if e>0 else 'переезд'))
        x,y,z=nx,ny,nz
    flush(); return T,tc
if __name__=='__main__':
    fn=sys.argv[1]; acc=float(sys.argv[2]) if len(sys.argv)>2 else 10000.
    T,tc=est(fn,acc); S=sum(T.values()); HM=sum(1 for l in open(fn,errors='ignore') if l.startswith('M109')); tot=S+tc*10.; print(fn.split('/')[-1],'движение %.2f ч'%(S/3600),{k:round(v/3600,2) for k,v in T.items()},'смен',tc,'всего=%d'%tot)
