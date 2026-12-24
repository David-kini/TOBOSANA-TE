#!/usr/bin/env python3
"""Soldat v9 avec le corps entier (24/12, tenues légères du M23) : dans soldat_complet_v9.glb la peau sous la veste a été retirée ; on reprend ses triangles dans soldat_complet_anims_armees.glb (mêmes sommets).
Usage : corps_m23.py soldat_complet_v9.glb soldat_complet_anims_armees.glb sortie.glb"""
import json,struct,sys,numpy as np
def lire(f):
    b=open(f,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; return json.loads(b[20:20+n]),bytearray(b[28+n:])
CT={5123:'<u2',5125:'<u4',5126:'<f4'};NC={'SCALAR':1,'VEC2':2,'VEC3':3}
def acc(J,B,i):
    x=J['accessors'][i]; bv=J['bufferViews'][x['bufferView']]; n=NC[x['type']]; o=bv.get('byteOffset',0)+x.get('byteOffset',0); assert not bv.get('byteStride') or bv['byteStride']==4*n
    return np.frombuffer(bytes(B[o:o+x['count']*n*np.dtype(CT[x['componentType']]).itemsize]),CT[x['componentType']]).reshape(-1,n)
v9,compl,out=sys.argv[1:4]
J,B=lire(v9); K,D=lire(compl)
g=lambda J:next(m for m in J['meshes'] if J['materials'][m['primitives'][0]['material']]['name']=='Peau')['primitives'][0]
p,q=g(J),g(K); a,b=acc(J,B,p['attributes']['POSITION']),acc(K,D,q['attributes']['POSITION'])
print('écart sommets',np.abs(a-b).max(),'uv',np.abs(acc(J,B,p['attributes']['TEXCOORD_0'])-acc(K,D,q['attributes']['TEXCOORD_0'])).max())
I=acc(K,D,q['indices']).astype('<u4')
while len(B)%4: B.append(0)
J['bufferViews'].append({'buffer':0,'byteOffset':len(B),'byteLength':I.nbytes,'target':34963}); B.extend(I.tobytes())
J['accessors'].append({'bufferView':len(J['bufferViews'])-1,'componentType':5125,'count':I.size,'type':'SCALAR'}); p['indices']=len(J['accessors'])-1
J['buffers'][0]['byteLength']=len(B); j=json.dumps(J,separators=(',',':')).encode(); j+=b' '*(-len(j)%4)
open(out,'wb').write(b'glTF'+struct.pack('<2I',2,28+len(j)+len(B))+struct.pack('<I',len(j))+b'JSON'+j+struct.pack('<I',len(B))+b'BIN\0'+B)
