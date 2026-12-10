# Звёздная плетёная ваза «НЛО» как в Rhino: сечение-звезда, полосы по 4 мм повёрнуты на пол-зубца, каждая полоса — отдельная часть со своим соплом.
import numpy as np, zipfile, io, sys
UFO=[0.42,0.415,0.41,0.41,0.415,0.42,0.425,0.43,0.44,0.47,0.52,0.56,0.60,0.67,0.74,0.80,0.86,0.905,0.95,0.975,1.0,0.995,0.97,0.94,0.88,0.82,0.76,0.70,0.645,0.59,0.54,0.50,0.46,0.43,0.415,0.405,0.40,0.40,0.40,0.395,0.385]
BANDS=[0,3,2,1,0,1,2,0,0,0,0,0,0,0,3,2,1,2,0,0,0,2,3,1,0,2,1,3,2,1,0,0,0,0,0,0,2,1,2,0,0,0,3,2,1,2,3,0]
NAMES=["Жёлтый","Красный","Синий","Зелёный"]
D=float(sys.argv[1]); out=sys.argv[2]
Rmax=D/2; H=round(D*0.8); BAND=4.0; WALL=1.6; T0=2.5; BASE=1.2
N=int(round(2*np.pi*Rmax/4.5)); M=2*N
def R(z): t=min(1,max(0,z/H))*(len(UFO)-1); i=min(len(UFO)-2,int(t)); return Rmax*(UFO[i]+(UFO[i+1]-UFO[i])*(t-i))
def ring(z,shift,off):
    r=R(z); T=T0*r/Rmax; a=np.pi*np.arange(M)/N+shift
    rr=r-np.where(np.arange(M)%2==1,T,0)-off
    return np.stack([rr*np.cos(a),rr*np.sin(a),np.full(M,z)],1)
parts=[]
nb=int(np.ceil(H/BAND))
for b in range(nb):
    z0=b*BAND; z1=min(H,(b+1)*BAND); shift=(b%2)*np.pi/N
    zs=np.unique(np.r_[np.arange(z0,z1,0.5),z1])
    V=[];F=[]
    for j,z in enumerate(zs): V.append(ring(z,shift,0)); V.append(ring(z,shift,WALL))
    V=np.vstack(V); O=lambda j,i:(2*j)*M+i%M; I=lambda j,i:(2*j+1)*M+i%M
    for j in range(len(zs)-1):
        for i in range(M):
            a,bq,c,d=O(j,i),O(j,i+1),O(j+1,i),O(j+1,i+1); F+= [(a,bq,c),(bq,d,c)]
            a,bq,c,d=I(j,i),I(j,i+1),I(j+1,i),I(j+1,i+1); F+= [(a,c,bq),(bq,c,d)]
    L=len(zs)-1
    for i in range(M):
        a,bq,c,d=O(0,i),O(0,i+1),I(0,i),I(0,i+1); F+=[(a,c,bq),(bq,c,d)]
        a,bq,c,d=O(L,i),O(L,i+1),I(L,i),I(L,i+1); F+=[(a,bq,c),(bq,d,c)]
    col=BANDS[min(len(BANDS)-1,int(b*len(BANDS)/nb))]
    parts.append(("%02d %s"%(b+1,NAMES[col]),col,V,np.array(F)))
# дно: звезда по внутренней стенке первой полосы
rg0=ring(0,0,WALL)[:, :2]; V=np.vstack([np.c_[rg0,np.zeros(M)],np.c_[rg0,np.full(M,BASE)],[[0,0,0],[0,0,BASE]]]); F=[]
cb,ct=2*M,2*M+1
for i in range(M):
    i1=(i+1)%M; F+=[(cb,i1,i),(ct,M+i,M+i1),(i,i1,M+i),(i1,M+i1,M+i)]
parts.insert(0,("00 Дно",BANDS[0],V,np.array(F)))
# 3MF в формате Bambu/Orca: части одного объекта, у каждой своё сопло
obj=io.StringIO(); obj.write('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">\n <resources>\n')
for k,(nm,col,V,F) in enumerate(parts):
    obj.write('  <object id="%d" type="model">\n<mesh>\n<vertices>\n'%(k+1))
    obj.write("".join('<vertex x="%.3f" y="%.3f" z="%.3f"/>\n'%tuple(v) for v in V))
    obj.write('</vertices>\n<triangles>\n'+"".join('<triangle v1="%d" v2="%d" v3="%d"/>\n'%tuple(f) for f in F)+'</triangles>\n</mesh>\n  </object>\n')
obj.write(' </resources>\n</model>\n')
top='<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">\n <metadata name="Application">BambuStudio-02.08.01.55</metadata>\n <metadata name="BambuStudio:3mfVersion">1</metadata>\n <metadata name="Title">Vaza NLO zvezda</metadata>\n <resources>\n  <object id="%d" type="model">\n   <components>\n'%(len(parts)+1)
top+="".join('    <component p:path="/3D/Objects/vaza.model" objectid="%d" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n'%(k+1) for k in range(len(parts)))
top+='   </components>\n  </object>\n </resources>\n <build>\n  <item objectid="%d" transform="1 0 0 0 1 0 0 0 1 128 128 0" printable="1"/>\n </build>\n</model>\n'%(len(parts)+1)
ms='<?xml version="1.0" encoding="UTF-8"?>\n<config>\n  <object id="%d">\n    <metadata key="name" value="Ваза НЛО звезда"/>\n    <metadata key="extruder" value="1"/>\n'%(len(parts)+1)
for k,(nm,col,V,F) in enumerate(parts):
    ms+='    <part id="%d" subtype="normal_part">\n      <metadata key="name" value="%s"/>\n      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n      <metadata key="extruder" value="%d"/>\n    </part>\n'%(k+1,nm,col+1)
ms+='  </object>\n  <plate>\n    <metadata key="plater_id" value="1"/>\n    <model_instance>\n      <metadata key="object_id" value="%d"/>\n      <metadata key="instance_id" value="0"/>\n    </model_instance>\n  </plate>\n</config>\n'%(len(parts)+1)
ps='{\n "filament_colour": ["#F5C400", "#D7261E", "#1F5FD1", "#1E9E3A"],\n "filament_type": ["PETG", "PETG", "PETG", "PETG"]\n}\n'
with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as z:
    z.writestr("[Content_Types].xml",'<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n <Default Extension="png" ContentType="image/png"/>\n</Types>\n')
    z.writestr("_rels/.rels",'<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n')
    z.writestr("3D/_rels/3dmodel.model.rels",'<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n <Relationship Target="/3D/Objects/vaza.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n')
    z.writestr("3D/3dmodel.model",top); z.writestr("3D/Objects/vaza.model",obj.getvalue())
    z.writestr("Metadata/model_settings.config",ms); z.writestr("Metadata/project_settings.config",ps)
# одна STL на всякий случай
tri=[];
for nm,col,V,F in parts: tri.append(V[F])
T=np.vstack(tri); n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); n/=np.maximum(1e-9,np.linalg.norm(n,axis=1))[:,None]
rec=np.zeros(len(T),dtype=[('n','<f4',3),('v','<f4',(3,3)),('a','<u2')]); rec['n']=n; rec['v']=T
with open(out.replace(".3mf",".stl"),"wb") as f: f.write(b"vaza NLO zvezda".ljust(80,b" ")); f.write(np.uint32(len(T)).tobytes()); f.write(rec.tobytes())
np.save(out.replace(".3mf","_pts.npy"),np.array([0]))
print("H",H,"D",D,"zubcov",N,"chastey",len(parts),"treug",len(T))
