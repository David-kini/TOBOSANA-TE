# Localise sur l'atlas UV de la veste l'endroit de l'écusson (haut du bras, face externe) pour chaque bras.
import sys,json,numpy as np
sys.path.insert(0,'/tmp/w/s')
from glbedit import GLB
g=GLB(sys.argv[1]); js=g.js
skin=js['skins'][0]; joints=skin['joints']; ibm=g.acc(skin['inverseBindMatrices']).reshape(-1,4,4)
names=[js['nodes'][j]['name'] for j in joints]
def head(n):
    M=np.linalg.inv(ibm[names.index(n)].T)  # glTF column-major
    return M[:3,3]
ni=[i for i,n in enumerate(js['nodes']) if n.get('name')=='Veste'][0]
p=js['meshes'][js['nodes'][ni]['mesh']]['primitives'][0]
P=g.acc(p['attributes']['POSITION']); UV=g.acc(p['attributes']['TEXCOORD_0']); N=g.acc(p['attributes']['NORMAL'])
out={}
for side,ua,la in [('g','LeftUpperArm','LeftLowerArm'),('d','RightUpperArm','RightLowerArm')]:
    h=head(ua); e=head(la); a=(e-h); L=np.linalg.norm(a); a/=L
    c=h+a*L*0.30
    f=np.array([0,0,1.0]); f-=a*a.dot(f); f/=np.linalg.norm(f)
    o=np.cross(a,f); 
    if o[0]*np.sign(h[0])<0: o=-o   # vers l'extérieur
    d=P-c; t=d@a; rr=d-np.outer(t,a)
    sel=(np.abs(t)<0.06)&(np.linalg.norm(rr,axis=1)<0.12)&((rr@o)>0.02)&((N@o)>0.5)&(np.abs(rr@f)<0.05)
    idx=np.where(sel)[0]
    # ajustement affine : uv = uv0 + A @ [s_a, s_f]
    X=np.c_[d[idx]@a, d[idx]@f, np.ones(len(idx))]
    sol,res,_,_=np.linalg.lstsq(X,UV[idx],rcond=None)
    pred=X@sol; err=np.abs(pred-UV[idx]).max()
    print(side,'bras',h.round(3),e.round(3),'verts',len(idx),'uv',UV[idx].min(0).round(3),UV[idx].max(0).round(3),'err',round(float(err),4))
    out[side]={'uv0':sol[2].tolist(),'du_da':sol[0].tolist(),'du_df':sol[1].tolist()}
json.dump(out,open(sys.argv[2],'w'),indent=1)
