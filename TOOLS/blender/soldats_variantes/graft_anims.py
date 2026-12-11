# Greffe des animations (par nom) d'un glb source dans un glb cible : nœuds associés par nom, géométrie de la cible intacte.
# python graft_anims.py source.glb cible.glb sortie.glb nom1,nom2,...
import sys;sys.path.insert(0,'/tmp/w/s')
import numpy as np
from glbedit import GLB
src,dst,out,names=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4].split(',')
S=GLB(src); T=GLB(dst)
tidx={n.get('name'):i for i,n in enumerate(T.js['nodes'])}
def copy_acc(i):
    a=dict(S.js['accessors'][i]); bv=S.js['bufferViews'][a['bufferView']]
    o=bv.get('byteOffset',0)+a.get('byteOffset',0)
    comp={'SCALAR':1,'VEC3':3,'VEC4':4,'VEC2':2}[a['type']]; size=4*comp*a['count']
    data=bytes(S.bin[o:o+size])
    while len(T.bin)%4: T.bin.append(0)
    off=len(T.bin); T.bin+=data
    T.js['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(data)})
    a['bufferView']=len(T.js['bufferViews'])-1; a.pop('byteOffset',None)
    T.js['accessors'].append(a); return len(T.js['accessors'])-1
existing={a.get('name') for a in T.js.get('animations',[])}
for an in S.js['animations']:
    if an['name'] not in names: continue
    if an['name'] in existing: print('déjà là',an['name']); continue
    new={'name':an['name'],'samplers':[],'channels':[]}; miss=0
    for ch in an['channels']:
        nn=S.js['nodes'][ch['target']['node']].get('name')
        if nn not in tidx: miss+=1; continue
        sm=an['samplers'][ch['sampler']]
        new['samplers'].append({'input':copy_acc(sm['input']),'output':copy_acc(sm['output']),'interpolation':sm.get('interpolation','LINEAR')})
        new['channels'].append({'sampler':len(new['samplers'])-1,'target':{'node':tidx[nn],'path':ch['target']['path']}})
    T.js.setdefault('animations',[]).append(new); print('greffée',an['name'],len(new['channels']),'canaux, manquants',miss)
T.js['buffers'][0]['byteLength']=len(T.bin)+((4-len(T.bin)%4)%4)
T.save(out)
