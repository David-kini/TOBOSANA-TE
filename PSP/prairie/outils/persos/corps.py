"""Corps nu : Human ZBuilder (humain_rig.blend, 54 os, les mêmes que tous les personnages du jeu) avec ses morphes.
Écrit un .npz (repère Blender : x gauche, -y devant, z haut) : sommets de base, écarts de chaque morphe utile, faces, uv, poids des os.
Usage : python corps.py humain_rig.blend soldat.glb sortie.npz"""
import sys, os
import numpy as np
import bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from squelette import Squelette

RIG, SOLDAT, OUT = sys.argv[1:4]
S = Squelette(SOLDAT)
bpy.ops.wm.open_mainfile(filepath=RIG)
me = bpy.data.objects['Humain'].data; K = me.shape_keys.key_blocks; n = len(me.vertices)
def lire(k): a = np.empty(n * 3, np.float32); k.data.foreach_get('co', a); return a.reshape(-1, 3)
base = lire(K[0]); morphes = {k.name: (lire(k) - base).astype(np.float32) for k in K[1:]}
F = np.array([p.vertices[:] for p in me.polygons if len(p.vertices) == 3] + [q for p in me.polygons if len(p.vertices) == 4 for q in ((p.vertices[0], p.vertices[1], p.vertices[2]), (p.vertices[0], p.vertices[2], p.vertices[3]))])
uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
FU = np.array([[uv[l] for l in p.loop_indices] for p in me.polygons if len(p.vertices) == 3], np.float32)
noms = [g.name for g in bpy.data.objects['Humain'].vertex_groups]; W = np.zeros((n, len(S.noms)), np.float32)
for v in me.vertices:
    for g in v.groups:
        if noms[g.group] in S.i: W[v.index, S.i[noms[g.group]]] += g.weight
W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
print(n, 'sommets', len(F), 'faces', len(FU), 'uv', len(morphes), 'morphes')
np.savez(OUT, base=base, F=F, FU=FU, W=W, noms=np.array(S.noms), mn=np.array(list(morphes)), md=np.stack(list(morphes.values())))
