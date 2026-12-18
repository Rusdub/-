import trimesh, numpy as np, zipfile, re, sys, json
from PIL import Image
z=zipfile.ZipFile(sys.argv[1]); src=z.read("3D/Objects/vaza.model").decode(); ms=z.read("Metadata/model_settings.config").decode()
cols=json.loads(z.read("Metadata/project_settings.config"))["filament_colour"]
C=np.array([[int(c[i:i+2],16) for i in (1,3,5)] for c in cols])/255
ext=[int(x) for x in re.findall(r'key="extruder" value="(\d+)"',ms)][1:]
objs=re.findall(r'<object id="(\d+)".*?<vertices>(.*?)</vertices>\s*<triangles>(.*?)</triangles>',src,re.S)
bad=0;P=[];N=[];K=[]
for (oid,vs,ts),e in zip(objs,ext):
    V=np.array(re.findall(r'x="([-\d.]+)" y="([-\d.]+)" z="([-\d.]+)"',vs),float);F=np.array(re.findall(r'v1="(\d+)" v2="(\d+)" v3="(\d+)"',ts),int)
    m=trimesh.Trimesh(V,F,process=True)
    if not (m.is_watertight and m.volume>0): bad+=1
    pts,fi=trimesh.sample.sample_surface_even(m,int(m.area*8))
    P.append(pts);N.append(m.face_normals[fi]);K.append(np.full(len(pts),e-1))
print("bad parts",bad,"of",len(objs))
P=np.vstack(P);N=np.vstack(N);K=np.concatenate(K)
pitch=np.radians(-12);cp,sp=np.cos(pitch),np.sin(pitch)
X=P[:,0];D=P[:,1]*cp+P[:,2]*sp;Y=-P[:,2]*cp+P[:,1]*sp
Ld=np.array([-0.45,-0.75,0.5]);Ld/=np.linalg.norm(Ld);lam=np.clip((N*Ld).sum(1),0,1)
sc=float(sys.argv[3]) if len(sys.argv)>3 else 4.0;W=int((X.max()-X.min())*sc)+40;H=int((Y.max()-Y.min())*sc)+40
px=((X-X.min())*sc+20).astype(int);py=((Y-Y.min())*sc+20).astype(int)
col=np.clip(C[K]*(0.3+0.8*lam)[:,None]+0.2*np.clip(lam-0.7,0,1)[:,None],0,1)
img=np.full((H,W,3),0.96);zb=np.full(H*W,1e9);imf=img.reshape(-1,3);o=np.argsort(-D)
for dy in (0,1):
  for dx in (0,1):
    k=(np.clip(py+dy,0,H-1)*W+np.clip(px+dx,0,W-1))[o];dd=D[o];cc=col[o]
    imf[k]=np.where((dd<zb[k])[:,None],cc,imf[k]);zb[k]=np.minimum(zb[k],dd)
Image.fromarray((img*255).astype(np.uint8)).save(sys.argv[2]);print(W,H)
