# Ajoute 20 morphes de visage (FBX Human ZBuilder) au corps du soldat complet,
# puis transfère visage + Angry (corps) et Muscle/Heavy (vêtements) aux 3 versions allégées.
import sys;sys.path.insert(0,'/tmp/w/s')
import numpy as np
from glbedit import GLB, add_targets, displayed
from scipy.spatial import cKDTree
FACE=['Head-Type','Head-InType','Head-Wide','Head-InWide','Mouth_Big','Mouth_Small','Mouth_Type','Mouth_InType',
      'Eyes-Big','Eyes-Small','Eyes-Type','Eyes-InType','Nouse-Big','Nouse-Small','Nouse-Type','Nouse-InType',
      'Ears-Big','Ears-Small','Ears-Type','Ears-InType']
V='/tmp/w/var/'
F=np.load('/tmp/w/faces/fbx_morphs.npz'); B=F['Basis']
T=lambda A: np.stack([A[:,0],A[:,2],-A[:,1]],1)
full=GLB(V+'soldat_complet_peau_noire.glb')
g0=GLB('/tmp/w/out/soldat_complet.glb'); P=g0.acc(g0.prim('Humain')['attributes']['POSITION'])
dist,idx=cKDTree(T(B)).query(P); assert dist.max()<1e-4
z=B[idx,2]; fade=np.clip((z-1.40)/0.08,0,1)[:,None]   # rien sous le cou (bruit aux pieds)
D=[ (T(F[n]-B)[idx]*fade).astype(np.float32) for n in FACE]
add_targets(full,'Humain',FACE,D)
full.save(V+'soldat_complet_peau_noire_visages.glb'); print('complet ok')
full=GLB(V+'soldat_complet_peau_noire_visages.glb')
def targets_of(g,node):
    n=[n for n in g.js['nodes'] if n.get('name')==node][0]; m=g.js['meshes'][n['mesh']]; p=m['primitives'][0]
    return {nm:g.acc(t['POSITION']) for nm,t in zip(m['extras']['targetNames'],p['targets'])}
SETS={'Humain':FACE+['Angry'],'Veste':['Muscle','Heavy'],'Pantalon':['Muscle','Heavy'],'Rangers':['Muscle','Heavy']}
for lod in ['soldat_pc_leger','soldat_android_normal','soldat_android_leger']:
    g=GLB(V+lod+'.glb')
    for node,names in SETS.items():
        src=displayed(full,node); tg=targets_of(full,node)
        q=g.acc(g.prim(node)['attributes']['POSITION'])
        d,ii=cKDTree(src).query(q,k=4); w=1/(d+1e-5); w/=w.sum(1,keepdims=True)
        print(lod,node,'dist max %.4f med %.5f'%(d[:,0].max(),np.median(d[:,0])))
        add_targets(g,node,names,[ (tg[nm][ii]*w[...,None]).sum(1) for nm in names])
    g.save(V+lod+'_visages.glb')
print('fini')
