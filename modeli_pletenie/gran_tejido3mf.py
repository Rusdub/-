# Красная ваза «tejido» с видео: два шара с перехватом, звёздное плетение (полосы 4 мм со сдвигом на пол-зубца),
# красные ряды чередуются с рядами-«диагоналями» (зубцы жёлтый/зелёный/синий/красный со сдвигом на зубец в каждом ряду).
import numpy as np, zipfile, io, sys
PROF0=[(0,0.56),(0.05,0.62),(0.12,0.76),(0.2,0.87),(0.27,0.9),(0.34,0.82),(0.4,0.71),(0.45,0.65),(0.5,0.7),(0.57,0.85),(0.64,0.96),(0.7,1.0),(0.76,0.97),(0.83,0.86),(0.9,0.7),(0.95,0.62),(1.0,0.58)]
H=float(sys.argv[1]); out=sys.argv[2]
# гранёная ваза-оригами: узкий низ, пузо, горло, раскрытый венчик-звезда
PROF=[(0,0.66),(0.1,0.78),(0.25,0.95),(0.4,1.0),(0.55,0.97),(0.68,0.84),(0.78,0.72),(0.86,0.70),(0.93,0.78),(1.0,0.9)]
ASP=1.25; Rmax=H/ASP/2; NECK=H*9/11
BAND=H/11; WALL=float(sys.argv[3]) if len(sys.argv)>3 else 1.6; T0=float(sys.argv[4]) if len(sys.argv)>4 else 2.5; BASE=1.2; SEQ=[0]; NAMES=["Фиолетовый","Жёлтый","Зелёный","Синий"]
BC=[0,2,1,2,1,2,1,1,2,0,0]
NB=16; NF=8*NB; TF=2.0; FB=4.0
N=NF; M=2*N
tt=np.array([p[0] for p in PROF]); rr=np.array([p[1] for p in PROF])
from scipy.interpolate import PchipInterpolator
fr=PchipInterpolator(tt,rr)
def R(z): return Rmax*float(fr(min(1,max(0,z/H))))
NB=16; NF=8*NB; TF=2.0; FB=4.0
def ringpts(z,shift,off,ks):
    r=R(z); ks=np.asarray(ks); bb=min(10,int(z/BAND+1e-9)); zb=(z-bb*BAND)/BAND
    if z>=H-1e-6: bb=int((z-1e-6)/BAND); zb=1.0
    fsh=(int(z/FB+1e-9)%2)*np.pi/NF if shift is None else shift
    a=np.pi*ks/NF+fsh
    bsh=(bb%2)*0.5 if bb*BAND<NECK-1e-6 else 0
    q=NB*a/(2*np.pi)+bsh; tri=np.abs(2*(q%1)-1)
    mod=max(0.04,min(1.0,(z-NECK)/(0.6*(H-NECK)))) if bb*BAND>=NECK-1e-6 else max(0.04,1-abs(2*zb-1))   # горло раскрывается плавно от тела, без ступеньки
    big=T0*r/Rmax*mod*(1-tri)
    rr=r-big-np.where(ks%2==1,TF,0)-off
    return np.stack([rr*np.cos(a),rr*np.sin(a),np.full(len(ks),z)],1)
def shell_f(zs,shift,ks,closed):
    n=len(ks); V=[];F=[]
    for j,z in enumerate(zs):
        zz=z if j<len(zs)-1 else z-1e-4
        zz=max(zz,zs[0]+1e-4) if j>0 else zs[0]+1e-4
        p0=ringpts(zz,shift,0,ks); p1=ringpts(zz,shift,WALL,ks); p0[:,2]=z; p1[:,2]=z; V.append(p0); V.append(p1)
    V=np.vstack(V); O=lambda j,i:(2*j)*n+i; I=lambda j,i:(2*j+1)*n+i
    m=n if closed else n-1
    for j in range(len(zs)-1):
        for i in range(m):
            i1=(i+1)%n
            a,b,c,d=O(j,i),O(j,i1),O(j+1,i),O(j+1,i1); F+=[(a,b,c),(b,d,c)]
            a,b,c,d=I(j,i),I(j,i1),I(j+1,i),I(j+1,i1); F+=[(a,c,b),(b,c,d)]
        if not closed:
            e=n-1; F+=[(O(j,e),I(j,e),O(j+1,e)),(I(j,e),I(j+1,e),O(j+1,e))]
            F+=[(O(j,0),O(j+1,0),I(j,0)),(I(j,0),O(j+1,0),I(j+1,0))]
    L=len(zs)-1
    for i in range(m):
        i1=(i+1)%n
        a,b,c,d=O(0,i),O(0,i1),I(0,i),I(0,i1); F+=[(a,c,b),(b,c,d)]
        a,b,c,d=O(L,i),O(L,i1),I(L,i),I(L,i1); F+=[(a,b,c),(b,d,c)]
    return V,np.array(F)
def merge(sh):
    V=[];F=[];o=0
    for v,f in sh: V.append(v);F.append(f+o);o+=len(v)
    return np.vstack(V),np.vstack(F)
parts=[]; nb=int(np.ceil(H/BAND)); changes_layers=0
cuts=np.unique(np.r_[np.arange(0,H,FB),np.arange(0,H,BAND),H]); cuts=cuts[np.r_[True,np.diff(cuts)>0.3]]
if cuts[-1]<H: cuts=np.r_[cuts,H]
for s0,s1 in zip(cuts[:-1],cuts[1:]):
    fsh=(int((s0+1e-6)/FB)%2)*np.pi/NF; bb=min(10,int((s0+1e-6)/BAND))
    zs=np.unique(np.r_[np.arange(s0,s1,0.4),s1])
    def rp(z,shift,off,ks,_f=fsh,_s0=s0): return ringpts(min(max(z,_s0+1e-6),H) if z<H else z,_f,off,ks)
    V,F=shell_f(zs,fsh,np.arange(M),True)
    c=BC[bb]; parts.append(("%05.1f %s"%(s0,NAMES[c]),c,V,F))
rg0=ringpts(1e-4,0,WALL,np.arange(M))[:, :2]; V=np.vstack([np.c_[rg0,np.zeros(M)],np.c_[rg0,np.full(M,BASE)],[[0,0,0],[0,0,BASE]]]); F=[]
cb,ct=2*M,2*M+1
for i in range(M):
    i1=(i+1)%M; F+=[(cb,i1,i),(ct,M+i,M+i1),(i,i1,M+i),(i1,M+i1,M+i)]
parts.insert(0,("00 Дно",0,V,np.array(F)))
cols=["#5B2A86","#F2B705","#1E7A46","#1F5FD1"]
obj=io.StringIO(); obj.write('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">\n <resources>\n')
for k,(nm,col,V,F) in enumerate(parts):
    obj.write('  <object id="%d" type="model">\n<mesh>\n<vertices>\n'%(k+1))
    obj.write("".join('<vertex x="%.3f" y="%.3f" z="%.3f"/>\n'%tuple(v) for v in V))
    obj.write('</vertices>\n<triangles>\n'+"".join('<triangle v1="%d" v2="%d" v3="%d"/>\n'%tuple(f) for f in F)+'</triangles>\n</mesh>\n  </object>\n')
obj.write(' </resources>\n</model>\n')
oid=len(parts)+1
top='<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">\n <metadata name="Application">BambuStudio-02.08.01.55</metadata>\n <metadata name="BambuStudio:3mfVersion">1</metadata>\n <metadata name="Title">Vaza tejido</metadata>\n <resources>\n  <object id="%d" type="model">\n   <components>\n'%oid
top+="".join('    <component p:path="/3D/Objects/vaza.model" objectid="%d" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n'%(k+1) for k in range(len(parts)))
top+='   </components>\n  </object>\n </resources>\n <build>\n  <item objectid="%d" transform="1 0 0 0 1 0 0 0 1 128 128 0" printable="1"/>\n </build>\n</model>\n'%oid
ms='<?xml version="1.0" encoding="UTF-8"?>\n<config>\n  <object id="%d">\n    <metadata key="name" value="Ваза tejido"/>\n    <metadata key="extruder" value="1"/>\n'%oid
for k,(nm,col,V,F) in enumerate(parts):
    ms+='    <part id="%d" subtype="normal_part">\n      <metadata key="name" value="%s"/>\n      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n      <metadata key="extruder" value="%d"/>\n    </part>\n'%(k+1,nm,col+1)
ms+='  </object>\n  <plate>\n    <metadata key="plater_id" value="1"/>\n    <model_instance>\n      <metadata key="object_id" value="%d"/>\n      <metadata key="instance_id" value="0"/>\n    </model_instance>\n  </plate>\n</config>\n'%oid
with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as z:
    z.writestr("[Content_Types].xml",'<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n <Default Extension="png" ContentType="image/png"/>\n</Types>\n')
    z.writestr("_rels/.rels",'<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n')
    z.writestr("3D/_rels/3dmodel.model.rels",'<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n <Relationship Target="/3D/Objects/vaza.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n')
    z.writestr("3D/3dmodel.model",top); z.writestr("3D/Objects/vaza.model",obj.getvalue())
    z.writestr("Metadata/model_settings.config",ms)
    z.writestr("Metadata/project_settings.config",'{\n "filament_colour": %s,\n "filament_type": ["PETG", "PETG", "PETG", "PETG"]\n}\n'%str(cols).replace("'",'"'))
print("H",H,"D %.0f"%(2*Rmax),"zubcov",N,"chastey",len(parts),"mm s 4 cvetami",changes_layers)
