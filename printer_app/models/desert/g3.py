import numpy as np, manifold3d as mf, time
from scipy.spatial import cKDTree
M_=mf.Manifold; T0=time.time()
v=np.load('vl.npy'); t=np.fromfile('p0_t.bin','<i4').reshape(-1,3)
z=v[:,2]; v=v.copy(); v[:,2]=z-6*np.clip((z+27)/7,0,1)
u,inv=np.unique(np.round(v,5),axis=0,return_inverse=True); t=inv.ravel()[t].astype(np.uint32); v=u.astype(np.float32)
ink0=np.load('ink.npy'); cen0=np.load('cen.npy')
m=M_(mf.Mesh(vert_properties=v,tri_verts=t)); print('status',m.status(),m.num_tri(),time.time()-T0)
ZC=-32.0
def box(x0,x1,y0,y1,z0,z1): return M_.cube([x1-x0,y1-y0,z1-z0]).translate([x0,y0,z0])
def cyl(x,y,z0,z1,r): return M_.cylinder(z1-z0,r,r,48).translate([x,y,z0])
def rod(p,q,r):
    p=np.array(p,float);q=np.array(q,float);d=q-p;L=np.linalg.norm(d);u=d/L
    ax=np.cross([0,0,1],u);s=np.linalg.norm(ax);a=np.degrees(np.arcsin(s)) if u[2]>0 else 180-np.degrees(np.arcsin(s))
    c=M_.cylinder(L,r,r,24)
    if s>1e-9:
        ax/=s; ang=np.radians(a); K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); R=np.eye(3)+np.sin(ang)*K+(1-np.cos(ang))*K@K
        c=c.transform(np.hstack([R,np.zeros((3,1))]))
    return c.translate(p)
m=m^box(-200,200,-200,200,ZC,100)                         # срез лишнего низа
PX,PY,PR,PZ=62,-74,22,4.0
# дерево (Shadow bonsai): поворот 90°, масштаб под высоту принтера, основание утоплено на 2 мм в площадку
from scipy.spatial import ConvexHull
TS=0.86; TV=np.load('tv.npy'); TF=np.load('tf.npy')
a=np.radians(90); RZ=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
TV=(TV@RZ.T)*TS
bot=TV[TV[:,2]<2.6*TS][:,:2]; ctr=(bot.min(0)+bot.max(0))/2
TCX,TCY=55,-60
TV[:,0]+=TCX-ctr[0]; TV[:,1]+=TCY-ctr[1]; TV[:,2]+=PZ-2.0
np.save('TVp.npy',TV-[0,0,ZC]); np.save('TFp.npy',TF)
hull=bot[ConvexHull(bot).vertices]+[TCX-ctr[0],TCY-ctr[1]]
cs=mf.CrossSection([hull.tolist()]).offset(3.0, mf.JoinType.Round)
prism=lambda z0,z1: M_.extrude(cs, z1-z0).translate([0,0,z0])
m=(m-prism(PZ,80))+prism(ZC+1,PZ)                          # ровная площадка по контуру основания дерева
PR=0
LX,LY=76.8,61.2
m=m+cyl(LX,LY,-26,8,3.4)                                   # нога верблюда толще под кабель
HX,HY,HT=80,80,39.4
cut = cyl(HX,HY,HT-9,HT+5,2.65)                               # гнездо светодиода 5 мм
cut+= rod((HX,HY,HT-8),(LX,LY,5),1.6)                      # канал горб → нога
cut+= cyl(LX,LY,ZC-1,6,1.6)                                # канал по ноге в основание
cut+= (cyl(LX,LY,ZC-1,ZC+4,2.5)+cyl(-44,-45,ZC-1,ZC+4,2.5)).hull()  # паз по дну
BX0,BX1,BY0,BY1=-102,-42,-62.5,-27.5
cut+= box(BX0,BX1,BY0,BY1,ZC-1,-15)                         # отсек 2×AA
cut+= box(BX0-3,BX1+3,BY0-3,BY1+3,ZC-1,ZC+2)                # уступ под крышку 2 мм
cut+= box(-112.6,BX0+1,-49.5,-40.5,ZC-1,ZC+4)               # паз выключателя SS12D00
cut+= box(-120,-112,-48,-42,ZC-1,ZC+3)                      # окно рычажка в боковой стенке
m=m-cut; print('bool',m.status(),m.num_tri(),'vol',m.volume()/1000,time.time()-T0)
o=m.to_mesh(); V=np.array(o.vert_properties)[:,:3]; Tr=np.array(o.tri_verts)
V[:,2]-=ZC
c=V[Tr].mean(1)
_,nn=cKDTree(cen0-[0,0,ZC]).query(c,workers=-1)
ink=ink0[nn].copy()
ink[ink==1]=0                                                # тёмный → коричневый (меньше смен)
nrm=np.cross(V[Tr[:,1]]-V[Tr[:,0]],V[Tr[:,2]]-V[Tr[:,0]]); nz=nrm[:,2]/(np.linalg.norm(nrm,axis=1)+1e-12)
ink[c[:,2]<-23-ZC]=0                                          # рамка и низ
pad=((c[:,0]-PX)**2+(c[:,1]-PY)**2<(PR+.5)**2)&(c[:,2]>PZ-ZC-6)
ink[pad]=2
np.save('V.npy',V);np.save('Tr.npy',Tr);np.save('inkF.npy',ink)
print('ink',np.bincount(ink,minlength=4),V.min(0).round(1),V.max(0).round(1))
# крышка
lid=box(BX0-2.7,BX1+2.7,BY0-2.7,BY1+2.7,0,1.6)-cyl(BX1+2.7,(BY0+BY1)/2,-1,3,4)
lo=lid.to_mesh(); np.save('LV.npy',np.array(lo.vert_properties)[:,:3]-[0,0,0]); np.save('LT.npy',np.array(lo.tri_verts))
