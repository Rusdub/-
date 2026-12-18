# Реалистичный вид напечатанной вазы: каждый слой 0.2 мм — круглый валик PETG, свет, блик, швы слоёв
import numpy as np,sys
from PIL import Image,ImageFilter
sys.argv=["x","240","/dev/null","2.6","16.8"]
src=open("gran_tejido3mf.py").read(); src=src[:src.index("parts=[]; nb=")]; g={}; exec(src,g)
ringpts,M,H,BAND,BC,WALL=g['ringpts'],g['M'],g['H'],g['BAND'],g['BC'],g['WALL']
COL=np.array([[0x5B,0x2A,0x86],[0xF2,0xB7,0x05],[0x1E,0x7A,0x46]])/255.0
LH=0.2; SUB=16; sc=8.0
pitch=np.radians(-14); cp,sp=np.cos(pitch),np.sin(pitch)
Wd=int(205*sc)+80; Hd=int(275*sc)+480
img=np.zeros((Hd,Wd,3)); zb=np.full(Hd*Wd,1e9); imf=img.reshape(-1,3)
L1=np.array([-0.5,-0.7,0.55]);L1/=np.linalg.norm(L1); V=np.array([0,-cp,-sp]) # к зрителю (y<0), сверху
Hh=(L1+np.array([0,-1,0.25]));Hh/=np.linalg.norm(Hh)
def splat(P,N,C):
    X=P[:,0];D=P[:,1]*cp+P[:,2]*sp;Y=-P[:,2]*cp+P[:,1]*sp
    lam=np.clip(N@L1,0,1); fill=np.clip(N@np.array([0.6,-0.5,0.2]),0,1)*0.25
    spec=np.clip(N@Hh,0,1)**40*0.55
    c=np.clip(C*(0.18+0.85*lam+fill)[:,None]+spec[:,None],0,1)
    px=(X*sc+Wd/2).astype(int);py=(Y*sc+H*sc*cp+360).astype(int)
    o=np.argsort(-D);px=px[o];py=py[o];d=D[o];c=c[o]
    for dx,dy in ((0,0),(1,0),(0,1),(1,1)):
        qx=px+dx;qy=py+dy;ok=(qx>=0)&(qx<Wd)&(qy>=0)&(qy<Hd);k=qy[ok]*Wd+qx[ok];dd=d[ok];cc=c[ok]
        imf[k]=np.where((dd<zb[k])[:,None],cc,imf[k]);zb[k]=np.minimum(zb[k],dd)
ks=np.arange(M)
for z in np.arange(LH/2,H,LH):
    bb=min(len(BC)-1,int(z/BAND)); C0=COL[BC[bb]]
    for side in (0,1):
        R=ringpts(z,None,0 if side==0 else WALL,ks)
        A=R; B=np.roll(R,-1,0); t=np.linspace(0,1,SUB,endpoint=False)
        P=(A[:,None,:]+(B-A)[:,None,:]*t[None,:,None]).reshape(-1,3)
        E=np.repeat(B-A,SUB,0); n=np.stack([E[:,1],-E[:,0],0*E[:,0]],1); n/=np.maximum(1e-9,np.linalg.norm(n,axis=1))[:,None]
        if side==1: n=-n
        if side==0:
            vis=(P[:,1]<40)
        else:
            vis=P[:,1]>-30
        P=P[vis];n=n[vis]
        for tilt in (-0.7,-0.35,0,0.35,0.7):              # валик: нормаль наклоняется вверх-вниз внутри слоя
            Q=P.copy();Q[:,2]+=tilt*LH*0.5; Q[:,:2]+=n[:,:2]*(np.cos(tilt*1.4)-1)*0.12
            nn=n*np.cos(tilt*1.4);nn[:,2]=np.sin(tilt*1.4);C=np.repeat(C0[None],len(Q),0)*(0.55 if side==1 else 1)
            splat(Q,nn,C)
# дно не видно; фон и мягкая тень
mask=(zb.reshape(Hd,Wd)<1e8)
bg=np.linspace(0.93,0.82,Hd)[:,None,None]*np.ones((1,Wd,3))
yy,xx=np.mgrid[0:Hd,0:Wd]; base_y=int(Hd/2+60-0*cp)+int(0)
sh=np.exp(-(((xx-Wd/2)/(100*sc))**2+((yy-(H*sc*cp+360+8*sc))/(10*sc))**2)*2)
out=np.where(mask[:,:,None],img,bg*(1-0.35*sh[:,:,None]))
im=Image.fromarray((np.clip(out,0,1)*255).astype(np.uint8))
bb=im.getbbox(); im=im.crop((max(0,np.argwhere(mask.any(0))[0][0]-120),max(0,np.argwhere(mask.any(1))[0][0]-100),min(Wd,np.argwhere(mask.any(0))[-1][0]+120),min(Hd,np.argwhere(mask.any(1))[-1][0]+140)))
im=im.filter(ImageFilter.GaussianBlur(0.7)).resize((im.width*60//100,im.height*60//100),Image.LANCZOS)
im.save(sys.argv[0] if False else "/home/user/-/6_figurki_dekor/modeli_pletenie/vaza_granenaya_tejido_realno.jpg",quality=92); print(im.size)
