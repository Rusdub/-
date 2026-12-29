import numpy as np, glob
from PIL import Image
from scipy import ndimage as nd
from multiprocessing import Pool
A=np.arange(0,360,.5); rr=np.linspace(.36,.93,60)
# дуга луча: центр .515, радиус .485 (доли R веера) -> угол от радиуса
t=np.linspace(-150,-14,800)*np.pi/180; X=.515+.485*np.cos(t); Y=.485*np.sin(t); r=np.hypot(X,Y); k=np.argmin(r); g=np.interp(rr,r[k:],np.degrees(np.arctan2(Y,X))[k:])
def f(a):
    i,p=a; im=np.asarray(Image.open(p).convert('RGB')).astype(float); m=(im[...,0]>150)&(im[...,0]-im[...,2]>25); m=nd.binary_opening(m,iterations=2); l,n=nd.label(nd.binary_closing(m,iterations=4))
    if not n: return None
    j=1+np.argmax(nd.sum(m,l,range(1,n+1))); b=nd.find_objects(l)[j-1]; cy=(b[0].start+b[0].stop)/2; cx=(b[1].start+b[1].stop)/2; rh=(b[1].stop-b[1].start+b[0].stop-b[0].start)/4
    G=im.mean(2); d=np.clip(nd.gaussian_filter(G,9)-G,0,60); o=[6.5+i/10]
    for s in (1,-1):
        best=None
        for q in np.arange(3.2,3.75,.06):
            R=q*rh; th=np.radians(A[None,:]+s*g[:,None]); v=nd.map_coordinates(d,[cy-rr[:,None]*R*np.sin(th),cx+rr[:,None]*R*np.cos(th)],order=1).mean(0)
            sc=nd.uniform_filter1d(v,3,mode='wrap'); c=np.zeros(720)
            for gr in range(3):
                for h in range(5): c+=np.roll(sc,-int(round(2*(gr*120+h*13.5*1))))
            c=(c[:240]+c[240:480]+c[480:])/3
            if best is None or c.max()>best[0]: best=(c.max(),np.argmax(c)/2,q,np.sort(c)[::-1][0]/np.median(c))
        o+=[best[1],round(best[3],2),round(best[2],2)]
    return o
if __name__=='__main__':
    with Pool(4) as p: L=[x for x in p.map(f,list(enumerate(sorted(glob.glob('fr/*.png'))))) if x]
    L=np.array(L); np.save('faza.npy',L)
    for c in (1,4): L[:,c]=np.degrees(np.unwrap(np.radians(L[:,c]*3)))/3
    for x in L[::3]: print('%.1f  перед %.1f (%.1f)  зад %.1f (%.1f)'%(x[0],x[1],x[2],x[4],x[5]), end=' | ' if int(x[0]*10)%2 else '\n')
