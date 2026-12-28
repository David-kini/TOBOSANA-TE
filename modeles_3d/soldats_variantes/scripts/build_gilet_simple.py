# Gilet simplifié (~500 triangles) pour Android léger, AJOUTÉ à côté du gilet existant (nœud « GiletSimple »).
# Surface = faces « VesteTorse » simplifiées par regroupement de sommets (grille), décalée vers l'extérieur, skinnée.
# python build_gilet_simple.py entree.glb sortie.glb [taille_grille]
import sys;sys.path.insert(0,'/tmp/w/s')
import numpy as np
from glbedit import GLB, displayed, weld, normals
g=GLB(sys.argv[1]); j=g.js; cell=float(sys.argv[3]) if len(sys.argv)>3 else 0.05
vt=[i for i,n in enumerate(j['nodes']) if n.get('name')=='VesteTorse'][0]
mt=j['meshes'][j['nodes'][vt]['mesh']]; p=mt['primitives'][0]
Pd=displayed(g,'VesteTorse'); P0=g.acc(p['attributes']['POSITION']).astype(float)
JO=g.acc(p['attributes']['JOINTS_0']); WE=g.acc(p['attributes']['WEIGHTS_0']); I=g.acc(p['indices']).reshape(-1,3)
TD={nm:g.acc(t['POSITION']) for nm,t in zip(mt['extras']['targetNames'],p['targets'])}
keep_t=[nm for nm in ('Muscle','Heavy') if nm in TD]
used=np.unique(I)
# regroupement : cellule de grille, séparée avant/arrière/côtés par le signe de la normale (évite de souder avant et dos)
U,inv=weld(Pd); TU=inv[I]; NU=normals(U,TU)
nsign=np.sign(NU[:,2]).astype(int)
key=np.concatenate([np.floor(U/cell).astype(int),nsign[:,None]],1)
uk,cl=np.unique(key,axis=0,return_inverse=True); cl=cl.ravel()
nc=len(uk)
def cavg(A):
    S=np.zeros((nc,A.shape[1])); np.add.at(S,cl,A); return S/np.bincount(cl,minlength=nc)[:,None].clip(1)
rep_w=np.zeros(len(U),int); rep_w[inv]=np.arange(len(inv))
C0=cavg(np.array([P0[rep_w[k]] for k in range(len(U))]))
CN=cavg(NU); CN/=np.linalg.norm(CN,axis=1,keepdims=True)+1e-9
# représentant de chaque cellule (sommet le plus proche du centre) pour les poids
Cd=cavg(U); rep=np.zeros(nc,int); best=np.full(nc,9.0)
d=np.linalg.norm(U-Cd[cl],axis=1)
for k in range(len(U)):
    c=cl[k]
    if d[k]<best[c]: best[c]=d[k]; rep[c]=rep_w[k]
F=cl[TU]; F=F[(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2])]
F=np.unique(np.sort(F,1),axis=0) if False else F
Fs=np.sort(F,1); _,ui=np.unique(Fs,axis=0,return_index=True); F=F[np.sort(ui)]
usedc=np.unique(F); mp=-np.ones(nc,int); mp[usedc]=np.arange(len(usedc))
V=[C0[usedc]+CN[usedc]*0.026]; N=[CN[usedc]]; Jt=[JO[rep[usedc]]]; Wt=[WE[rep[usedc]]]; Dl={nm:[TD[nm][rep[usedc]]] for nm in keep_t}
T=[mp[F]]
FN=np.cross(V[0][T[0][:,1]]-V[0][T[0][:,0]],V[0][T[0][:,2]]-V[0][T[0][:,0]])
flip=(FN*CN[usedc][T[0]].mean(1)).sum(1)<0; T[0][flip]=T[0][flip][:,[0,2,1]]
nv=len(usedc)
def box(hint,w,h,dd):
    global nv
    k=np.argmin(np.linalg.norm(V[0]-hint,axis=1)); n=N[0][k]; up=np.array([0,1.0,0]); up-=n*up.dot(n); up/=np.linalg.norm(up); rt=np.cross(up,n)
    c=V[0][k]+n*(dd/2-0.004); cs=[]
    for sx in (-1,1):
        for sy in (-1,1):
            for sz in (-1,1): cs.append(c+rt*sx*w/2+up*sy*h/2+n*sz*dd/2)
    cs=np.array(cs); V.append(cs); N.append(np.tile(n,(8,1))); Jt.append(np.tile(Jt[0][k],(8,1))); Wt.append(np.tile(Wt[0][k],(8,1)))
    for nm in keep_t: Dl[nm].append(np.tile(Dl[nm][0][k],(8,1)))
    q=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]; tr=[]
    for a,b,c_,d_ in q:
        t1=[a,b,c_]; t2=[a,c_,d_]
        pts=cs[[a,b,c_]]; fn=np.cross(pts[1]-pts[0],pts[2]-pts[0])
        if fn.dot(pts.mean(0)-c)<0: t1=t1[::-1]; t2=t2[::-1]
        tr+= [t1,t2]
    T.append(np.array(tr)+nv); nv+=8
zf=V[0][:,2].max(); zb=V[0][:,2].min()
box(np.array([0,1.13,zf]),0.21,0.11,0.034)
box(np.array([0,1.22,zb]),0.12,0.14,0.045)
V=np.concatenate(V).astype(np.float32); N=np.concatenate(N).astype(np.float32); Jt=np.concatenate(Jt).astype(np.uint8); Wt=np.concatenate(Wt).astype(np.float32)
T=np.concatenate(T).astype(np.uint32)
print('gilet simple : %d sommets, %d triangles (grille %.3f)'%(len(V),len(T),cell))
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
mat=[i for i,mm in enumerate(j['materials']) if mm.get('name')=='Gilet'][0]
j['meshes'].append({'name':'GiletSimple','primitives':[{'attributes':attrs,'indices':idx,'material':mat,'targets':targets}],'weights':[0.0]*len(keep_t),'extras':{'targetNames':keep_t}})
node={'name':'GiletSimple','mesh':len(j['meshes'])-1,'skin':j['nodes'][vt]['skin']}
for k in ('translation','rotation','scale','matrix'):
    if k in j['nodes'][vt]: node[k]=j['nodes'][vt][k]
j['nodes'].append(node); par=[n for n in j['nodes'] if vt in n.get('children',[])][0]; par['children'].append(len(j['nodes'])-1)
j['buffers'][0]['byteLength']=len(g.bin)+((4-len(g.bin)%4)%4)
g.save(sys.argv[2])
