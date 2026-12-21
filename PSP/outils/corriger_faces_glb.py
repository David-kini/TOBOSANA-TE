#!/usr/bin/env python3
"""MAKILA PSP - remet à l'endroit les faces d'un .glb dont l'ordre des sommets contredit les normales.

La PSP écarte les faces vues de dos (GU_CCW + GU_CULL_FACE) : un maillage dont l'ordre des sommets est inversé
(jupe, short… exportés « recto-verso » dans Blender) laisse voir l'intérieur du vêtement en jeu.
Pour chaque primitive : on compare la normale géométrique de chaque triangle (ordre des sommets) à la moyenne
des normales stockées de ses 3 sommets. Si plus de la moitié des triangles sont contredits, on inverse
l'ordre (a, b, c) -> (a, c, b) de toute la primitive (les normales stockées, justes, ne changent pas).
Le fichier source n'est jamais modifié : on écrit une copie.
Usage : corriger_faces_glb.py entree.glb sortie.glb [--seuil 0.5] [--seulement Jupe,Short_Left]"""
import json, struct, sys, argparse
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('entree'); ap.add_argument('sortie')
ap.add_argument('--seuil', type=float, default=0.5)
ap.add_argument('--seulement', default='', help='noms de nœuds à traiter (défaut : tous)')
ap.add_argument('--retourner', default='', help='nœuds tournés vers l\'intérieur (ordre ET normales) : on inverse les deux')
a = ap.parse_args()
b = open(a.entree, 'rb').read()
lj = struct.unpack('<I', b[12:16])[0]
J = json.loads(b[20:20 + lj])
bin_ = bytearray(b[20 + lj + 8:])
CT = {5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
NC = {'SCALAR': 1, 'VEC3': 3}

def vue(i):
    x = J['accessors'][i]; bv = J['bufferViews'][x['bufferView']]
    dt = np.dtype(CT[x['componentType']]); n = NC[x['type']]
    off = bv.get('byteOffset', 0) + x.get('byteOffset', 0)
    return off, dt, n, x['count'], bv.get('byteStride') or dt.itemsize * n

def lire3(i):
    off, dt, n, c, st = vue(i)
    return np.stack([np.frombuffer(bytes(bin_[off + k * st:off + k * st + 12]), '<f4') for k in range(c)]) if st != 12 else \
        np.frombuffer(bytes(bin_[off:off + c * 12]), '<f4').reshape(c, 3)

seul = set(s for s in a.seulement.split(',') if s)
total = 0
for nd in J['nodes']:
    if 'mesh' not in nd or (seul and nd.get('name') not in seul):
        continue
    for k, p in enumerate(J['meshes'][nd['mesh']]['primitives']):
        if 'indices' not in p or p.get('mode', 4) != 4:
            continue
        P = lire3(p['attributes']['POSITION']); N = lire3(p['attributes']['NORMAL'])
        oi, dti, _, ci, sti = vue(p['indices'])
        assert sti == dti.itemsize
        I = np.frombuffer(bytes(bin_[oi:oi + ci * dti.itemsize]), dti).reshape(-1, 3).astype(np.int64)
        g = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]])
        nm = N[I].sum(1)
        ok = (g * nm).sum(1)
        frac = float((ok < 0).mean()) if len(ok) else 0.0
        if nd.get('name') in set(a.retourner.split(',')):
            off, _, _, c, st = vue(p['attributes']['NORMAL'])
            for kk in range(c):
                v = np.frombuffer(bytes(bin_[off + kk * st:off + kk * st + 12]), '<f4')
                bin_[off + kk * st:off + kk * st + 12] = (-v).astype('<f4').tobytes()
            frac = 1.0 - frac   # normales inversées : l'ordre est maintenant contredit là où il était juste
        if frac > a.seuil:
            I2 = I[:, [0, 2, 1]].astype(dti)
            bin_[oi:oi + ci * dti.itemsize] = I2.tobytes()
            total += 1
            print('retourné : %s (primitive %d) : %.0f %% des triangles à l\'envers' % (nd.get('name'), k, 100 * frac))
        elif frac > 0.02:
            print('laissé   : %s (primitive %d) : %.0f %% à l\'envers' % (nd.get('name'), k, 100 * frac))
js = json.dumps(J, separators=(',', ':')).encode()
js += b' ' * ((4 - len(js) % 4) % 4)
with open(a.sortie, 'wb') as f:
    f.write(struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(js) + 8 + len(bin_)))
    f.write(struct.pack('<I4s', len(js), b'JSON') + js)
    f.write(struct.pack('<I4s', len(bin_), b'BIN\0') + bytes(bin_))
print('primitives retournées :', total, '->', a.sortie)
