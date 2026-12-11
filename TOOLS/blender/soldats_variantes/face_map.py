import sys;sys.path.insert(0,'/tmp/w/s')
import numpy as np
from glbedit import GLB
from scipy.spatial import cKDTree
F=np.load('/tmp/w/faces/fbx_morphs.npz')
g=GLB(sys.argv[1] if len(sys.argv)>1 else '/tmp/w/out/soldat_complet.glb')
p=g.prim('Humain'); P=g.acc(p['attributes']['POSITION'])
B=F['Basis']; print('fbx bbox',B.min(0),B.max(0)); print('glb bbox',P.min(0),P.max(0))
T=lambda A: np.stack([A[:,0],A[:,2],-A[:,1]],1)
Bt=T(B); kd=cKDTree(Bt); dist,idx=kd.query(P); print('max map dist',dist.max())
# validate Male
t=p['targets'][0]; D=g.acc(t['POSITION']); Dm=T(F['Male']-B)[idx]; print('Male err',np.abs(D-Dm).max(), np.abs(D).max())
for n in F.files:
    if n=='Basis': continue
    d=np.linalg.norm(F[n]-B,axis=1); m=d>1e-4
    if m.sum()==0: print(n,'vide'); continue
    z=B[m,2]; print(f'{n:14s} max {d.max()*100:5.2f}cm  n {m.sum():6d}  zmin {z.min():.3f} zmax {z.max():.3f}  >1mm sous 1.45: {(d[B[:,2]<1.45]>1e-3).sum()}')
np.save('/tmp/w/faces/idx_complet.npy',idx)
