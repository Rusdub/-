import numpy as np, json, struct, sys
d = np.load(sys.argv[1]); OUT = sys.argv[2]
cols = [(0xF4,0xF1,0xEA),(0xE8,0xB0,0x20),(0xC6,0x28,0x28),(0x1F,0x7A,0x43)]
names = ['Белый','Золото','Красный','Зелёный']
bin_ = bytearray(); views=[]; accs=[]; meshes=[]; nodes=[]
def add(arr, target, typ, ctype, mm=False):
    b = arr.tobytes(); off = len(bin_); bin_.extend(b); bin_.extend(b'\0'*((-len(b))%4))
    views.append({"buffer":0,"byteOffset":off,"byteLength":len(b),"target":target})
    a = {"bufferView":len(views)-1,"componentType":ctype,"count":int(arr.shape[0]),"type":typ}
    if mm: a["min"]=arr.min(0).tolist(); a["max"]=arr.max(0).tolist()
    accs.append(a); return len(accs)-1
for nm,(V,F,S) in (('Баран тело',(d['VB'],d['FB'],d['SB'])),('Крышка спины',(d['VL'],d['FL'],d['SL']))):
    Vy = np.c_[V[:,0], V[:,2], -V[:,1]].astype(np.float32)   # Z вверх → Y вверх
    pa = add(Vy, 34962, "VEC3", 5126, True); prims=[]
    for c in range(1,5):
        f = F[S==c]
        if len(f)==0: continue
        prims.append({"attributes":{"POSITION":pa},"indices":add(f.astype(np.uint32).ravel(),34963,"SCALAR",5125),"material":c-1})
        print(nm, names[c-1], len(f))
    meshes.append({"name":nm,"primitives":prims}); nodes.append({"name":nm,"mesh":len(meshes)-1})
mats=[{"name":n,"pbrMetallicRoughness":{"baseColorFactor":[r/255,g/255,b/255,1],"metallicFactor":0,"roughnessFactor":0.6}} for n,(r,g,b) in zip(names,cols)]
j={"asset":{"version":"2.0","generator":"qoshqar"},"scene":0,"scenes":[{"nodes":list(range(len(nodes)))}],"nodes":nodes,"meshes":meshes,
   "materials":mats,"accessors":accs,"bufferViews":views,"buffers":[{"byteLength":len(bin_)}]}
js=json.dumps(j,ensure_ascii=False).encode(); js+=b' '*((-len(js))%4)
with open(OUT,'wb') as o:
    o.write(struct.pack('<III',0x46546C67,2,12+8+len(js)+8+len(bin_)))
    o.write(struct.pack('<II',len(js),0x4E4F534A)); o.write(js)
    o.write(struct.pack('<II',len(bin_),0x004E4942)); o.write(bin_)
