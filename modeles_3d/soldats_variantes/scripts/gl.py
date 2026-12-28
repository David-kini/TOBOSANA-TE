import json,struct,sys
import numpy as np
f=open(sys.argv[1],'rb').read()
jl=struct.unpack('<I',f[12:16])[0]; J=json.loads(f[20:20+jl]); B=f[20+jl+8:]
def acc(i):
    a=J['accessors'][i]; bv=J['bufferViews'][a['bufferView']]
    n={'SCALAR':1,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
    o=bv.get('byteOffset',0)+a.get('byteOffset',0)
    return np.frombuffer(B[o:o+a['count']*n*4],dtype=np.float32).reshape(a['count'],n)
nodes=J['nodes']
for an in J['animations']:
    if an['name'] not in sys.argv[2:]: continue
    for ch in an['channels']:
        nd=nodes[ch['target']['node']]['name']
        if nd in ('RightHand','RightHandIndex3','RightForeArm','Hips'):
            s=an['samplers'][ch['sampler']]; v=acc(s['output'])
            print(an['name'],nd,ch['target']['path'],v.shape,np.round(v[0],3), 'norm' , np.round(np.linalg.norm(v[0]),3) if v.shape[1]==4 else '')
for n in nodes:
    if n['name'] in ('RightHandIndex3','RightForeArm'): print("REST",n['name'],n.get('translation'),n.get('rotation'),n.get('scale'))
print("----")
for an in J['animations']:
    if an['name']!='accroupi_changer_arme': continue
    for ch in an['channels']:
        nd=nodes[ch['target']['node']]['name']; s=an['samplers'][ch['sampler']]; v=acc(s['output']); tm=acc(s['input'])
        if ch['target']['path']=='rotation':
            d=(v[1:]*v[:-1]).sum(1); nr=np.linalg.norm(v,axis=1)
            if d.min()<0.5 or abs(nr-1).max()>1e-3: print("ROT",nd,round(d.min(),3),round(abs(nr-1).max(),4),len(v),s.get('interpolation'))
        elif ch['target']['path']=='scale' and abs(v-1).max()>1e-3: print("SCALE",nd,abs(v-1).max())
        elif ch['target']['path']=='translation' and nd!='Hips' and np.abs(v-v[0]).max()>1e-3: print("TR",nd,np.abs(v-v[0]).max())
