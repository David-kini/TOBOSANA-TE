# Petite bibliothèque pour modifier positions/normales/indices d'un GLB sans toucher aux animations
import json,struct
import numpy as np
class GLB:
    def __init__(s,path):
        d=open(path,'rb').read()
        jl=struct.unpack('<I',d[12:16])[0]; s.js=json.loads(d[20:20+jl]); bo=20+jl
        bl=struct.unpack('<I',d[bo:bo+4])[0]; s.bin=bytearray(d[bo+8:bo+8+bl])
    def prim(s,node_name):
        n=[n for n in s.js['nodes'] if n.get('name')==node_name][0]
        return s.js['meshes'][n['mesh']]['primitives'][0]
    def acc(s,i):
        a=s.js['accessors'][i]; bv=s.js['bufferViews'][a['bufferView']]
        off=bv.get('byteOffset',0)+a.get('byteOffset',0)
        n={'SCALAR':1,'VEC3':3,'VEC2':2,'VEC4':4,'MAT4':16}[a['type']]
        dt={5126:np.float32,5125:np.uint32,5123:np.uint16,5121:np.uint8}[a['componentType']]
        arr=np.frombuffer(s.bin,dtype=dt,count=a['count']*n,offset=off).copy()
        return (arr.reshape(-1,n) if n>1 else arr)
    def write(s,i,arr):
        a=s.js['accessors'][i]; bv=s.js['bufferViews'][a['bufferView']]
        off=bv.get('byteOffset',0)+a.get('byteOffset',0)
        b=arr.tobytes(); s.bin[off:off+len(b)]=b
        if 'min' in a and arr.ndim==2: a['min']=arr.min(0).tolist(); a['max']=arr.max(0).tolist()
    def set_indices(s,prim,idx):
        # écrit des indices (moins nombreux) dans le même bufferView
        a=s.js['accessors'][prim['indices']]
        dt={5125:np.uint32,5123:np.uint16}[a['componentType']]
        arr=idx.astype(dt); bv=s.js['bufferViews'][a['bufferView']]
        off=bv.get('byteOffset',0)+a.get('byteOffset',0)
        s.bin[off:off+arr.nbytes]=arr.tobytes(); a['count']=int(arr.size)
        if 'max' in a: a['max']=[int(arr.max())]; a['min']=[int(arr.min())]
    def save(s,path):
        j=json.dumps(s.js,separators=(',',':')).encode(); j+=b' '*((4-len(j)%4)%4)
        b=bytes(s.bin); b+=b'\0'*((4-len(b)%4)%4)
        out=b'glTF'+struct.pack('<II',2,12+8+len(j)+8+len(b))+struct.pack('<I',len(j))+b'JSON'+j+struct.pack('<I',len(b))+b'BIN\0'+b
        open(path,'wb').write(out)
def weld(P):
    key=np.round(P*1e5).astype(np.int64); uk,inv=np.unique(key,axis=0,return_inverse=True); inv=inv.ravel()
    U=np.zeros((len(uk),3)); np.add.at(U,inv,P); U/=np.bincount(inv)[:,None]; return U,inv
def neighbors(TU,n):
    nb=[set() for _ in range(n)]
    for a,b,c in TU: nb[a].update((b,c)); nb[b].update((a,c)); nb[c].update((a,b))
    K=max(len(x) for x in nb); NB=np.full((n,K),-1)
    for i,x in enumerate(nb): NB[i,:len(x)]=list(x)
    valid=NB>=0; return np.where(valid,NB,0),valid,valid.sum(1)[:,None].clip(1)
def normals(U,TU):
    FN=np.cross(U[TU[:,1]]-U[TU[:,0]],U[TU[:,2]]-U[TU[:,0]]); VN=np.zeros_like(U)
    for k in range(3): np.add.at(VN,TU[:,k],FN)
    return VN/(np.linalg.norm(VN,axis=1,keepdims=True)+1e-12)

def add_targets(g, node_name, names, deltas):
    """Ajoute des morph targets (POSITION seulement) à la 1re primitive du maillage du nœud."""
    n=[n for n in g.js['nodes'] if n.get('name')==node_name][0]
    m=g.js['meshes'][n['mesh']]; p=m['primitives'][0]
    p.setdefault('targets',[]); m.setdefault('weights',[0.0]*len(p['targets']))
    tn=m.setdefault('extras',{}).setdefault('targetNames',[])
    while len(tn)<len(p['targets']): tn.append('t%d'%len(tn))
    for name,D in zip(names,deltas):
        D=np.ascontiguousarray(D,dtype=np.float32)
        while len(g.bin)%4: g.bin.append(0)
        off=len(g.bin); g.bin+=D.tobytes()
        g.js['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':D.nbytes,'target':34962})
        g.js['accessors'].append({'bufferView':len(g.js['bufferViews'])-1,'componentType':5126,'count':len(D),'type':'VEC3','min':D.min(0).tolist(),'max':D.max(0).tolist()})
        p['targets'].append({'POSITION':len(g.js['accessors'])-1}); m['weights'].append(0.0); tn.append(name)
    g.js['buffers'][0]['byteLength']=len(g.bin)+((4-len(g.bin)%4)%4)

def displayed(g, node_name, prim=None):
    n=[n for n in g.js['nodes'] if n.get('name')==node_name][0]
    m=g.js['meshes'][n['mesh']]; p=m['primitives'][0]
    P=g.acc(p['attributes']['POSITION']).astype(np.float64)
    for w,t in zip(m.get('weights',[]),p.get('targets',[])):
        if w: P+=w*g.acc(t['POSITION'])
    return P
