# Masque UV : zones du corps qui doivent rester cachées (sous un vêtement, à plus de 4 cm d'une ouverture : manche, col, taille, bottes)
import sys;sys.path.insert(0,'/tmp/w/s')
import numpy as np
from glbedit import GLB, displayed, weld
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw
g=GLB('/tmp/w/var/soldat_complet_peau_noire_visages.glb')
p=g.prim('Humain'); H=displayed(g,'Humain'); UV=g.acc(p['attributes']['TEXCOORD_0'])
g0=GLB('/tmp/w/out/soldat_complet.glb'); I=g0.acc(g0.prim('Humain')['indices']).reshape(-1,3)  # toutes les faces d'origine
cloth=[];border=[]
for n in ['Veste','Pantalon','Rangers']:
    C=displayed(g,n); TI=g.acc(g.prim(n)['indices']).reshape(-1,3)
    U,inv=weld(C); TU=inv[TI]
    e=np.sort(np.concatenate([TU[:,[0,1]],TU[:,[1,2]],TU[:,[2,0]]]),1)
    ue,cnt=np.unique(e,axis=0,return_counts=True)
    b=np.unique(ue[cnt==1].ravel()); cloth.append(U); border.append(U[b])
    print(n,'bord',len(b))
cloth=np.concatenate(cloth); border=np.concatenate(border)
dc,_=cKDTree(cloth).query(H); db,_=cKDTree(border).query(H)
cov=(dc<0.06)&(db>0.045)
waist=(H[:,1]>0.88)&(H[:,1]<1.10)
cov&=~waist; cov&=~((H[:,1]>1.30)&(np.abs(H[:,0])<0.11))
S=1024; im=Image.new('L',(S,S),0); d=ImageDraw.Draw(im)
for t in I:
    if cov[t].all(): d.polygon([(UV[k,0]*S,UV[k,1]*S) for k in t],fill=255)
im.save(sys.argv[1]); print('couvert',cov.mean())
