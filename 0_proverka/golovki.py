"""Головки по ходу файла: греются ли до смены, нет ли печати холодным соплом, рамка, граммы, подача: python3 -I golovki.py файл.gcode"""
import sys,re
fn=sys.argv[1]; T={0:0,1:0,2:0,3:0}; cur=None; t=0.; x=y=z=0.; f=100.; on={}; bad=[]; first={}; ex=[0]*4; stat=False; lay=0; nT=0; mx=[1e9,-1e9,1e9,-1e9]; zone=0; w=[]; vmax=0; dry=0; ret=0.; low=[]
for n,l in enumerate(open(fn),1):
    if l.startswith(';LAYER:'): lay=int(l[7:])
    if 'start_gcode end' in l: stat=True
    if l.startswith(';end_gcode'): break
    c=l.split(';')[0].split()
    if not c: continue
    if c[0] in ('M104','M109'):
        s=[int(a[1:]) for a in c if a[0]=='S'][0]; tt=[int(a[1:]) for a in c if a[0]=='T']; tt=tt[0] if tt else cur
        if c[0]=='M109': w.append(t-on.get(tt,t))
        if s>T[tt]: on[tt]=t
        T[tt]=s
    elif re.fullmatch(r'T\d',c[0]): cur=int(c[0][1]); nT+=1; t+=7; ret=None
    elif c[0] in ('G0','G1'):
        v={a[0]:float(a[1:]) for a in c[1:]}
        if 'F' in v: f=v['F']/60
        nx,ny,nz=v.get('X',x),v.get('Y',y),v.get('Z',z); d=((nx-x)**2+(ny-y)**2+(nz-z)**2)**.5; e=v.get('E',0)
        if e>0 and T[cur]<225: bad.append((n,cur,T[cur]))
        if stat and e>0 and d>0:
            ex[cur]+=e; first.setdefault(cur,(n,lay,z)); mx=[min(mx[0],nx),max(mx[1],nx),min(mx[2],ny),max(mx[3],ny)]; q=e*2.40528/d*f; vmax=max(vmax,q if d>.3 else 0); zone+=nx>206 and ny<14
            if nz<z-1e-6: low.append(n)
        t+=max(d/max(f,1),abs(e)/max(f,1)) if d or e else 0; x,y,z=nx,ny,nz
g=w[5:] or w or [0.]; print('nan',open(fn).read().lower().count('nan'),'смен',nT,'холодных',len(bad),'первое',first,'рамка',[round(a,1) for a in mx],'зона прочистки',zone,'г',[round(q*2.40528/1000*1.22,1) for q in ex],'подача до %.2f мм³/с'%vmax,'прогрев мин %.0f медиана %.0f с'%(min(g),sorted(g)[len(g)//2]))
