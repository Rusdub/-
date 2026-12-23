# вынос наружного края за край прошлого слоя, мм: подошва и верх
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import sloi, numpy as np
from multiprocessing import get_context
from shapely.geometry import Polygon
from shapely.ops import unary_union
def g(k):
    o=sloi.one(k); a=o.get('S',Polygon()); b=unary_union([o[n] for n in 'SU' if n in o]); return a,b
K0,K1=int(sys.argv[1]),int(sys.argv[2])
if __name__=='__main__':
    with get_context('fork').Pool(4) as p: L=p.map(g,range(K0,K1),chunksize=4)
    out=[]
    for i in range(1,len(L)):
        k=K0+i; h=sloi.H[k]; A=L[i][1]; P=L[i-1][1]; lo,hi=0.,1.6; D=A.difference(P)
        if D.is_empty: continue
        # наибольший вынос, который занимает по краю хотя бы 1 мм
        for d in np.arange(.2,1.6,.05):
            q=[p for p in sloi.parts(A.difference(P.buffer(d))) if p.length>2.4]
            if not q: break
        out.append((round(sloi.Z[k],2),round(d,2),round(np.degrees(np.arctan2(d,h)))))
        if d>.42: R=[p for p in sloi.parts(A.difference(P.buffer(.4))) if p.length>2.4]; print('z %.2f вынос %.2f мм = %d° мест %d, длиной до %.1f мм у'%(sloi.Z[k],d,out[-1][2],len(R),max((p.length/2 for p in R),default=0)),[tuple(round(v) for v in p.representative_point().coords[0]) for p in sorted(R,key=lambda p:-p.length)[:3]])
    print('наибольшие углы:',sorted(out,key=lambda t:-t[2])[:6])
