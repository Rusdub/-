"""Внутренний край ёлки у стыка по G-code -> prof.pkl; запускать из папки elka_niti: python3 styazhka/prof.py"""
import re,math,numpy as np
r=re.compile(r'([XYZE])(-?\d*\.?\d+)')
def rd(f):
    L=[];x=y=0;z=0
    for l in open(f):
        if l.startswith(';LAYER:'): L.append([]);continue
        if l[:3] in('G0 ','G1 '):
            v=dict(r.findall(l));nx=float(v.get('X',x));ny=float(v.get('Y',y));z=float(v.get('Z',z));e=float(v.get('E',0))
            if L and e>0 and (nx!=x or ny!=y):
                d=math.hypot(nx-x,ny-y);n=max(1,int(d/.4));w=e*2.405/d/.3
                for q in range(n): t=(q+.5)/n;L[-1].append((x+(nx-x)*t-128,y+(ny-y)*t-128,w,z))
            x,y=nx,ny
    return [np.array(a) if a else np.zeros((0,4)) for a in L]
import pickle
D={'niz':rd('Elka_kak_na_video_2_NIZ_slot1_PLA_shelk.gcode')[680:],'ver':rd('Elka_VERH_pod_zvezdu_slot1_PLA_shelk.gcode')[:60]}
B=720;O={}
for k,(L) in D.items():
    for a in L:
        A=np.degrees(np.arctan2(a[:,1],a[:,0]))%360;R=np.hypot(a[:,0],a[:,1]);r=np.full(B,999.);np.minimum.at(r,(A*2).astype(int)%B,R-a[:,2]/2);h=round(a[0,3]-.15-(249 if k=='niz' else 0),2);O[k,h]=r
pickle.dump(O,open('styazhka/prof.pkl','wb'))
for h in (.45,2.85,3.15,5.85,6.15,8.85,9.15,12.15): print('верх',h,O['ver',h][:120:4].round(1).tolist())
for h in (4.35,.45,-.15,-1.05,-3.15,-6.15,-26.85,-29.85,-30.15,-33.15): print('низ',h,O['niz',h][:120:4].round(1).tolist())
