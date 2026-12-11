# Masque UV des zones du corps qui doivent rester COUVERTES par l'uniforme (blanc) ; tête, cou, mains, col en V = noir.
import sys;sys.path.insert(0,'/tmp/w/s')
import numpy as np
from glbedit import GLB
from PIL import Image, ImageDraw
F=np.load('/tmp/w/faces/fbx_morphs.npz'); B=F['Basis']
T=lambda A: np.stack([A[:,0],A[:,2],-A[:,1]],1)
g0=GLB('/tmp/w/out/soldat_complet.glb'); p=g0.prim('Humain')
P=g0.acc(p['attributes']['POSITION']); UV=g0.acc(p['attributes']['TEXCOORD_0']); I=g0.acc(p['indices']).reshape(-1,3)
from scipy.spatial import cKDTree
_,idx=cKDTree(T(B)).query(P)
hand=np.linalg.norm(F['Hands-Big']-B,axis=1)[idx]>3e-3
hx=np.abs(P[hand,0]).min(); print('main |x| min',hx)
cov=(P[:,1]<1.33)&(np.abs(P[:,0])<hx-0.05)
vneck=(P[:,1]>1.20)&(np.abs(P[:,0])<0.12)&(P[:,2]>0.0)
cov&=~vneck
S=1024; im=Image.new('L',(S,S),0); d=ImageDraw.Draw(im)
for t in I:
    if cov[t].all():
        d.polygon([(UV[k,0]*S,UV[k,1]*S) for k in t],fill=255)
im.save(sys.argv[1]); print('couvert',cov.mean())
