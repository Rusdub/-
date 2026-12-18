import numpy as np, zipfile, io
V=np.load('V.npy');T=np.load('Tr.npy');I=np.load('inkF.npy');LV=np.load('LV.npy');LT=np.load('LT.npy')
col=['#7A4A25','#2D231E','#C8965A','#F0DCB4']
def obj(id,name,V,T,I,dx):
    b=io.StringIO(); b.write(f'<object id="{id}" type="model" name="{name}" pid="1" pindex="0"><mesh><vertices>\n')
    b.write(''.join(f'<vertex x="{x+dx:.3f}" y="{y:.3f}" z="{z:.3f}"/>\n' for x,y,z in V))
    b.write('</vertices><triangles>\n')
    b.write(''.join(f'<triangle v1="{a}" v2="{c}" v3="{d}" pid="1" p1="{k}"/>\n' for (a,c,d),k in zip(T,I)))
    b.write('</triangles></mesh></object>\n'); return b.getvalue()
x='<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources><basematerials id="1">'
x+=''.join(f'<base name="{c}" displaycolor="{c}FF"/>' for c in col)+'</basematerials>\n'
x+=obj(2,'diorama',V,T,I,0)
x+=obj(3,'battery_lid',LV,LT,np.zeros(len(LT),int),0)
TV=np.load('TVp.npy');TF=np.load('TFp.npy')
x+=obj(4,'bonsai_tree',TV,TF,np.zeros(len(TF),int),0)
x+='</resources><build><item objectid="2" transform="1 0 0 0 1 0 0 0 1 0 0 0"/><item objectid="3" transform="1 0 0 0 1 0 0 0 1 0 0 0"/><item objectid="4" transform="1 0 0 0 1 0 0 0 1 0 0 0"/></build></model>'
out='/home/user/-/1_prilozhenie/printer_app/../desert_diorama_tree.3mf'
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
    z.writestr('[Content_Types].xml','<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    z.writestr('_rels/.rels','<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    z.writestr('3D/3dmodel.model',x)
import os;print(os.path.getsize(out)/1e6)
# preview: top view + bottom view
from PIL import Image
pal=np.array([[122,74,37],[45,35,30],[200,150,90],[240,220,180]],float)
c=V[T].mean(1); n=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); n/=np.linalg.norm(n,axis=1)[:,None]+1e-12
sh=np.clip(0.45+0.55*(n@np.array([-.4,.3,.85])),0.2,1)
def view(sign,fn):
    img=np.zeros((430,470,3),np.uint8); o=np.argsort(sign*c[:,2]); cc=c[o]
    i=np.clip(((cc[:,1]+107)*2).astype(int),0,429); j=np.clip(((sign*cc[:,0]+117)*2).astype(int),0,469)
    img[429-i,j]=(pal[I[o]]*sh[o,None]).astype(np.uint8); return img
Image.fromarray(np.hstack([view(1,0),view(-1,0)])).save('prev.png')
