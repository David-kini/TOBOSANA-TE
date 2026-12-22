"""MAKILA PSP - barque du lac (mission 13), reprise de « Medieval Boat » (AnyRPG, d'après « Simple wood boat », OpenGameArt, CC0).
Travail fait ici : proportions d'une barque de pêche (8,6 m x 2,1 m), planches éclaircies par le soleil, bande de peinture usée,
ombrage cuit dans les couleurs de sommets. Usage : python barque.py -- entree.blend sortie.glb"""
import bpy, bmesh, sys, os
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vehicule_libre as V
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0], load_ui=False, use_scripts=False)
im = bpy.data.images['WoodPlanksOld.jpg']; im.scale(256, 256)
px = np.array(im.pixels[:], np.float32).reshape(256, 256, 4)[..., :3]
g = px.mean(2, keepdims=True); m = g.mean()
img = np.clip((0.55 * px / px.mean((0, 1)) * np.array((0.50, 0.41, 0.31)) + 0.45 * g / m * np.array((0.50, 0.43, 0.35))) * 1.05, 0, 1) ** 0.95
A = V.Assemblage(); P = []
for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
    me = o.data.copy(); me.transform(o.matrix_world)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); P.append((o.name, me))
B = [v.co for n, me in P if n == 'body' for v in me.vertices]; mn = Vector([min(v[i] for v in B) for i in range(3)]); mx = Vector([max(v[i] for v in B) for i in range(3)])
S = Matrix.Diagonal((2.1 / (mx.x - mn.x), 8.6 / (mx.y - mn.y), 0.95 / (mx.z - mn.z), 1)) @ Matrix.Translation((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z))
zone = {'body': ('coque',), 'division': ('banc',), 'Paddle': ('rame',)}
for n, me in P: A.ajouter(me, lambda mat, z=zone[n]: z, lambda c: 0, S, 25)
def uv(z, v, n, q, h, ech=0):
    a0 = np.floor(np.min(np.array(q), 0)); return [tuple(np.array(k) - a0) for k in q]
V.uv_final = uv
base = V.ombrage
def ombre(A, h_boue, **k):
    r = base(A, 0.35, rayon=0.8, force=0.5)
    for i, (t, nn, z) in enumerate(zip(A.v, A.n, A.z)):
        if z[0] != 'coque': continue
        # coque : une seule peau vue des deux côtés ; pas d'occlusion (les rayons partaient vers l'intérieur), normale vers le dehors et le haut, bas sombre et mouillé
        nn[:] = [Vector((p.x * 1.2, p.y * 0.12, 0.75)).normalized() for p in t]
        r[i] = [tuple((0.60 + 0.42 * min(1, p.z / 0.8)) * f for f in ((0.66, 0.90, 0.98) if p.z > 0.6 else (1, 0.98, 0.95))) for p in t]
    return r
V.ombrage = ombre
V.finir(A, img, a[1], 1.0, ['Racine'], [(0, 0, 0)], [('Repos', V.clip_repos)])
