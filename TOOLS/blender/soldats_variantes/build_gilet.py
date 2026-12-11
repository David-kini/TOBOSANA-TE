# Gilet tactique (porte-plaques) en VOLUME, construit à partir de la veste de chaque version et SKINNÉ comme elle
# (il suit le corps dans toutes les poses, sans plaque rigide qui dépasse) : panneaux avant/arrière + ceinture latérale,
# bretelles d'épaule, bords épais, 3 porte-chargeurs + poche radio dans le dos + sangles horizontales.
# python build_gilet.py entree.glb sortie.glb
import sys;sys.path.insert(0,'/tmp/w/s')
import numpy as np
from glbedit import GLB, displayed, weld, normals
from scipy.spatial import cKDTree
g=GLB(sys.argv[1]); j=g.js
WALLS=not (len(sys.argv)>3 and sys.argv[3]=='sans_bords')
vi=[i for i,n in enumerate(j['nodes']) if n.get('name')=='Veste'][0]
p=g.prim('Veste'); m=j['meshes'][j['nodes'][vi]['mesh']]
P0=g.acc(p['attributes']['POSITION']).astype(np.float64); Pd=displayed(g,'Veste')
JO=g.acc(p['attributes']['JOINTS_0']); WE=g.acc(p['attributes']['WEIGHTS_0'])
I=g.acc(p['indices']).reshape(-1,3)
tnames=m['extras']['targetNames']; TD={nm:g.acc(t['POSITION']) for nm,t in zip(tnames,p['targets'])}
keep_t=[nm for nm in ('Muscle','Heavy') if nm in TD]
U,inv=weld(Pd); TU=inv[I]
# moyenne des attributs par sommet soudé
def wavg(A):
    S=np.zeros((len(U),A.shape[1])); np.add.at(S,inv,A); return S/np.bincount(inv)[:,None]
U0=wavg(P0); NU=normals(U,TU)
rep=np.zeros(len(U),int); rep[inv]=np.arange(len(inv))   # un sommet d'origine par sommet soudé (joints/poids)
x,y,z=U[:,0],U[:,1],U[:,2]; ax=np.abs(x)
torso=(y>1.0)&(ax<0.172)&((y<1.20)|((ax<0.132)&(y<1.355)))
strap=(y>=1.33)&(y<1.53)&(ax>0.06)&(ax<0.118)
reg=torso|strap
F=TU[reg[TU].all(1)]
used=np.unique(F); print('faces gilet',len(F),'sommets',len(used))
# bords
e=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1)
ue,cnt=np.unique(e,axis=0,return_counts=True); bedges=ue[cnt==1]
# normales lissées de la zone
NN=NU.copy()
OFF=np.where(strap&~torso,0.019,0.024)
out=lambda idx: U0[idx]+NN[idx]*OFF[idx][:,None]
V=[];N=[];Jt=[];Wt=[];Dl={nm:[] for nm in keep_t};T=[]
def add_verts(pos,nor,src):
    b=len(V) if not V else sum(len(a) for a in V)
    V.append(pos);N.append(nor);Jt.append(JO[rep[src]]);Wt.append(WE[rep[src]])
    for nm in keep_t: Dl[nm].append(TD[nm][rep[src]])
    return b
# surface extérieure
mp=-np.ones(len(U),int); mp[used]=np.arange(len(used))
b0=add_verts(out(used),NN[used],used)
# orientation : normale de la face alignée sur la normale moyenne
Fm=mp[F]+b0
FN=np.cross(U[F[:,1]]-U[F[:,0]],U[F[:,2]]-U[F[:,0]])
flip=(FN*NN[F].mean(1)).sum(1)<0
Fm[flip]=Fm[flip][:,[0,2,1]]; T.append(Fm)
# bords épais : bande qui rejoint la veste (paroi)
bi=np.unique(bedges)
inner=U0[bi]+NN[bi]*0.002
b1=add_verts(inner,NN[bi],bi); mb=-np.ones(len(U),int); mb[bi]=np.arange(len(bi))+b1
walls=[]
for a,c in bedges:
    oa,oc=mp[a]+b0,mp[c]+b0; ia,ic=mb[a],mb[c]
    walls+= [[oa,ia,ic],[oa,ic,oc]]
walls=np.array(walls)
if WALLS: T.append(walls)   # face simple : le matériau Godot n'élimine pas les faces arrière
# poches (boîtes) posées sur la surface, skinnées sur le sommet d'ancrage
kd=cKDTree(U[used])
def box(center_hint,w,h,d,tilt=0.0):
    _,k=kd.query(center_hint); a=used[k]
    n=NN[a]/np.linalg.norm(NN[a]); up=np.array([0,1.0,0]); up=up-n*up.dot(n); up/=np.linalg.norm(up); rt=np.cross(up,n)
    c=U0[a]+n*(OFF[a]+d/2-0.004)
    corners=[]; faces=[]
    for sx in (-1,1):
        for sy in (-1,1):
            for sz in (-1,1): corners.append(c+rt*sx*w/2+up*sy*h/2+n*sz*d/2)
    corners=np.array(corners)
    quads=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    for q in quads:
        pts=corners[list(q)]; fn=np.cross(pts[1]-pts[0],pts[2]-pts[0]); fn/=np.linalg.norm(fn)
        if fn.dot(pts.mean(0)-c)<0: pts=pts[::-1]; fn=-fn
        b=add_verts(pts,np.tile(fn,(4,1)),np.full(4,a))
        T.append(np.array([[b,b+1,b+2],[b,b+2,b+3]]))
    return c,n,up,rt
zf=U[used,2].max()
for xx in (-0.075,0.0,0.075):
    box(np.array([xx,1.13,zf]),0.066,0.11,0.034)
    box(np.array([xx,1.195,zf]),0.07,0.018,0.04)          # rabat
box(np.array([0.0,1.22,U[used,2].min()]),0.12,0.14,0.05)   # poche dorsale (radio / hydratation)
box(np.array([-0.12,1.27,zf-0.02]),0.05,0.07,0.028)       # petite poche (pansement)
# sangles horizontales (bandes en relief) sur la ceinture latérale
for yy in (1.04,1.075):
    for side in (-1,1):
        box(np.array([side*0.165,yy,0.0]),0.012,0.012,0.012)
V=np.concatenate(V).astype(np.float32); N=np.concatenate(N).astype(np.float32)
N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9
Jt=np.concatenate(Jt).astype(np.uint8); Wt=np.concatenate(Wt).astype(np.float32)
T=np.concatenate(T).astype(np.uint32)
print('gilet : %d sommets, %d triangles'%(len(V),len(T)))
def acc(arr,typ,ct,target=34962,mm=False):
    arr=np.ascontiguousarray(arr)
    while len(g.bin)%4: g.bin.append(0)
    o=len(g.bin); g.bin+=arr.tobytes()
    bv={'buffer':0,'byteOffset':o,'byteLength':arr.nbytes}
    if target: bv['target']=target
    j['bufferViews'].append(bv)
    a={'bufferView':len(j['bufferViews'])-1,'componentType':ct,'count':len(arr),'type':typ}
    if mm: a['min']=arr.min(0).tolist(); a['max']=arr.max(0).tolist()
    j['accessors'].append(a); return len(j['accessors'])-1
UVc=(np.stack([V[:,0]+V[:,2],V[:,1]],1)*3).astype(np.float32)
attrs={'TEXCOORD_0':acc(UVc,'VEC2',5126),'POSITION':acc(V,'VEC3',5126,mm=True),'NORMAL':acc(N,'VEC3',5126),'JOINTS_0':acc(Jt,'VEC4',5121),'WEIGHTS_0':acc(Wt,'VEC4',5126)}
idx=acc(T.ravel(),'SCALAR',5125,target=34963)
targets=[{'POSITION':acc(np.concatenate(Dl[nm]).astype(np.float32),'VEC3',5126,mm=True)} for nm in keep_t]
j['materials'].append({'name':'Gilet','pbrMetallicRoughness':{'baseColorFactor':[0.2,0.22,0.15,1],'metallicFactor':0.0,'roughnessFactor':0.95}})
mesh={'name':'Gilet','primitives':[{'attributes':attrs,'indices':idx,'material':len(j['materials'])-1,'targets':targets}],
      'weights':[0.0]*len(keep_t),'extras':{'targetNames':keep_t}}
j['meshes'].append(mesh)
node={'name':'Gilet','mesh':len(j['meshes'])-1,'skin':j['nodes'][vi]['skin']}
for k in ('translation','rotation','scale','matrix'):
    if k in j['nodes'][vi]: node[k]=j['nodes'][vi][k]
j['nodes'].append(node); par=[n for n in j['nodes'] if vi in n.get('children',[])][0]; par['children'].append(len(j['nodes'])-1)
j['buffers'][0]['byteLength']=len(g.bin)+((4-len(g.bin)%4)%4)
# veste coupée en deux : « VesteTorse » (sous le gilet, cachée quand le gilet est porté) + le reste
under=reg[inv[I]].all(1)
g.set_indices(p,I[~under].ravel())
it=acc(I[under].ravel().astype(np.uint32),'SCALAR',5125,target=34963)
pt=dict(p); pt['indices']=it
j['meshes'].append({'name':'VesteTorse','primitives':[pt],'weights':list(m.get('weights',[])),'extras':dict(m.get('extras',{}))})
nt={'name':'VesteTorse','mesh':len(j['meshes'])-1,'skin':j['nodes'][vi]['skin']}
for k in ('translation','rotation','scale','matrix'):
    if k in j['nodes'][vi]: nt[k]=j['nodes'][vi][k]
j['nodes'].append(nt); par['children'].append(len(j['nodes'])-1)
print('veste torse',under.sum(),'faces / reste',(~under).sum())
j['buffers'][0]['byteLength']=len(g.bin)+((4-len(g.bin)%4)%4)
g.save(sys.argv[2]); print('ok',sys.argv[2])
