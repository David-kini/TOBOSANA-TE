# Lisse les orteils des rangers (Taubin) directement dans le GLB, recalcule les normales du maillage
import json,struct,sys
import numpy as np
src,dst=sys.argv[1:3]
d=open(src,'rb').read()
jl=struct.unpack('<I',d[12:16])[0]; js=json.loads(d[20:20+jl]); bo=20+jl
bl=struct.unpack('<I',d[bo:bo+4])[0]; binc=bytearray(d[bo+8:bo+8+bl])
node=[n for n in js['nodes'] if n.get('name')=='Rangers'][0]
prim=js['meshes'][node['mesh']]['primitives'][0]
def acc(i):
    a=js['accessors'][i]; bv=js['bufferViews'][a['bufferView']]
    off=bv.get('byteOffset',0)+a.get('byteOffset',0)
    n={'SCALAR':1,'VEC3':3,'VEC2':2,'VEC4':4}[a['type']]
    dt={5126:np.float32,5125:np.uint32,5123:np.uint16}[a['componentType']]
    return off, np.frombuffer(binc,dtype=dt,count=a['count']*n,offset=off).reshape(-1,n).copy() if n>1 else np.frombuffer(binc,dtype=dt,count=a['count'],offset=off).copy()
poff,P=acc(prim['attributes']['POSITION']); noff,N=acc(prim['attributes']['NORMAL']); _,I=acc(prim['indices'])
T=I.reshape(-1,3)
# soudure par position
key=np.round(P*1e5).astype(np.int64); uk,inv=np.unique(key,axis=0,return_inverse=True); inv=inv.ravel()
U=np.zeros((len(uk),3)); np.add.at(U,inv,P); cnt=np.bincount(inv); U/=cnt[:,None]
TU=inv[T]
nb=[set() for _ in range(len(U))]
for a,b,c in TU:
    nb[a].update((b,c)); nb[b].update((a,c)); nb[c].update((a,b))
print('y range',U[:,1].min(),U[:,1].max())
sel=(U[:,1]<0.075)&(U[:,1]>0.006)   # pied (sous la cheville), semelle exclue
w=np.clip((0.075-U[:,1])/0.02,0,1)*sel
print('verts lissés',sel.sum())
# voisins sous forme de tableau rembourré (vectorisé)
K=max(len(x) for x in nb); NB=np.full((len(U),K),-1)
for i,x in enumerate(nb): NB[i,:len(x)]=list(x)
valid=NB>=0; NBc=np.where(valid,NB,0); deg=valid.sum(1)[:,None].clip(1)
def normals(U):
    FN=np.cross(U[TU[:,1]]-U[TU[:,0]],U[TU[:,2]]-U[TU[:,0]]); VN=np.zeros_like(U)
    for k in range(3): np.add.at(VN,TU[:,k],FN)
    return VN/(np.linalg.norm(VN,axis=1,keepdims=True)+1e-12)
# Enveloppe convexe par tranches (plan x-y, tranches le long de l'avant du pied +Z) : comble les creux entre les orteils
def hull(pts):
    pts=sorted(map(tuple,pts))
    if len(pts)<3: return np.array(pts)
    def cr(o,a,b): return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    lo=[];up=[]
    for p in pts:
        while len(lo)>=2 and cr(lo[-2],lo[-1],p)<=0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up)>=2 and cr(up[-2],up[-1],p)<=0: up.pop()
        up.append(p)
    return np.array(lo[:-1]+up[:-1])
def to_hull(c,p,H):
    d=p-c; n=np.linalg.norm(d)
    if n<1e-9: return p
    d/=n; best=None
    for k in range(len(H)):
        a=H[k]; b=H[(k+1)%len(H)]; e=b-a
        M=np.array([[d[0],-e[0]],[d[1],-e[1]]])
        if abs(np.linalg.det(M))<1e-12: continue
        t,u=np.linalg.solve(M,a-c)
        if t>0 and -1e-6<=u<=1+1e-6: best=t if best is None else min(best,t)
    return c+d*best if best is not None and best>n else p
moved=0
for side in (1,-1):
    foot=np.where((U[:,1]<0.09)&(np.sign(U[:,0])==side))[0]
    z0,z1=U[foot,2].min(),U[foot,2].max(); zc=z0+0.45*(z1-z0)
    front=foot[(U[foot,2]>zc)&(U[foot,1]>0.004)&(U[foot,1]<0.07)]
    bins=np.floor((U[front,2]-zc)/0.006).astype(int)
    for bi in np.unique(bins):
        ids=front[(bins>=bi-1)&(bins<=bi+1)]
        own=front[bins==bi]
        if len(ids)<4: continue
        H=hull(U[ids][:,:2]); c=U[ids][:,:2].mean(0)
        for i in own:
            q=to_hull(c,U[i,:2],H)
            if np.linalg.norm(q-U[i,:2])>1e-5: moved+=1
            U[i,:2]=q
print('déplacés',moved)
# lissage doux pour raccorder les tranches
K=max(len(x) for x in nb); NB=np.full((len(U),K),-1)
for i,x in enumerate(nb): NB[i,:len(x)]=list(x)
valid=NB>=0; NBc=np.where(valid,NB,0); deg=valid.sum(1)[:,None].clip(1)
for it in range(6):
    for lam in (0.5,-0.53):
        L=(U[NBc]*valid[...,None]).sum(1)/deg-U; U=U+lam*L*w[:,None]
P2=U[inv].astype(np.float32)
# normales
FN=np.cross(U[TU[:,1]]-U[TU[:,0]],U[TU[:,2]]-U[TU[:,0]])
VN=np.zeros_like(U); 
for k in range(3): np.add.at(VN,TU[:,k],FN)
VN/=np.linalg.norm(VN,axis=1,keepdims=True)+1e-12
N2=np.where(sel[inv][:,None],VN[inv],N).astype(np.float32)
binc[poff:poff+P2.nbytes]=P2.tobytes(); binc[noff:noff+N2.nbytes]=N2.tobytes()
a=js['accessors'][prim['attributes']['POSITION']]; a['min']=P2.min(0).tolist(); a['max']=P2.max(0).tolist()
j=json.dumps(js,separators=(',',':')).encode(); j+=b' '*((4-len(j)%4)%4)
out=b'glTF'+struct.pack('<II',2,12+8+len(j)+8+len(binc))+struct.pack('<I',len(j))+b'JSON'+j+struct.pack('<I',len(binc))+b'BIN\0'+bytes(binc)
open(dst,'wb').write(out); print('ok')
