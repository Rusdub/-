"""Отводы нити на каждые 10 мм (TPU зажёвывает, если много) и короткие нити: python3 -I otvody.py файл.gcode"""
import sys, numpy as np
fn=sys.argv[1]; t=0; st=False; x=y=z=0.; pos=[0.]*4; R=[[] for _ in range(4)]; run=0.; short=[]; e_run=0.; loc=None
for l in open(fn):
    if 'start_gcode end' in l: st=True
    if ';end_gcode' in l: break
    if l[0]=='T' and l[1:2].isdigit(): t=int(l[1]); run=0.; continue
    if l[:2] not in ('G0','G1') or not st: continue
    v={}
    for w in l.split()[1:]:
        try: v[w[0]]=float(w[1:])
        except ValueError: pass
    nx,ny,z=v.get('X',x),v.get('Y',y),v.get('Z',z); d=np.hypot(nx-x,ny-y); e=v.get('E',0)
    if e<0: R[t].append((pos[t],z,x,y))
    if e>0 and d>0: pos[t]+=e; run+=d; e_run+=e
    if d>0 and 'E' not in v:
        if 0<run<3: short.append((run,z,t,x,y))
        run=0.; e_run=0.
    x,y=nx,ny
nm=['красный','чёрный','зелёный','белый']
for t in range(4):
    p=np.array([q[0] for q in R[t]]); 
    if len(p)==0: continue
    j=np.searchsorted(p,p+10.); c=j-np.arange(len(p)); i=int(c.argmax()); print(nm[t],'нить %.1f м, отводов %d (в среднем через %.1f мм нити), больше всего на 10 мм нити: %d у z %.2f'%(pos[t]/1000,len(p),pos[t]/len(p),c[i],R[t][i][1]))
    h=np.bincount(np.minimum(c,40)); print('   распределение отводов на 10 мм:',{k:int(v) for k,v in enumerate(h) if v and k>=12})
s=np.array([(a,b,c) for a,b,c,_,_ in short]); print('нитей короче 3 мм:',len(s),'по цветам',np.bincount(s[:,2].astype(int),minlength=4)); hz=np.histogram(s[:,1],bins=range(0,101,10))[0]; print('  по высоте через 10 мм',hz)
