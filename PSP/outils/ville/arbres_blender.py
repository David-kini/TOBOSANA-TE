"""arbres_blender.py : feuillages de la ville. Arbres Poly Haven (CC0) photographiés entiers, et bouts de branches découpés dans leur couronne.
   arbres_blender.py MODELE LARGEUR_PX  ->  $RENDUS/arbre_<modele>.png (entier), branche_<modele>_0..2.png ; palme : palme.png"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from atelier import *
import numpy as np, shutil, tempfile, glob
quoi = sys.argv[-1]; MOD = os.path.join(RAC, 'ASSETS', 'source', 'polyhaven', 'models'); neuf()
def charger(nom):
    d = os.path.join(MOD, nom); t = tempfile.mkdtemp(); shutil.copytree(d, t + '/m'); parts = sorted(glob.glob(t + '/m/*.bin.part*'))
    if parts: open(parts[0][:-7], 'wb').write(b''.join(open(p, 'rb').read() for p in parts))
    bpy.ops.import_scene.gltf(filepath=glob.glob(t + '/m/*.gltf')[0]); o = [x for x in bpy.context.scene.objects if x.type == 'MESH']
    for x in o:
        for m in x.data.materials:   # feuilles : un peu de lumière au travers
            if m and m.use_nodes and 'Principled BSDF' in m.node_tree.nodes: b = m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .7; b.inputs['Specular IOR Level'].default_value = .25
    bpy.context.view_layer.objects.active = o[0]; [x.select_set(True) for x in o]; bpy.ops.object.join() if len(o) > 1 else None; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); return o[0]
if quoi == 'palme':   # feuille de palmier : nervure courbe et folioles
    v1 = matiere('pal1', None, (.10, .20, .035), rugueux=.6); v2 = matiere('pal2', None, (.16, .28, .05), rugueux=.6); v3 = matiere('pal3', None, (.24, .30, .08), rugueux=.6); r = random.Random(3); L = 4.0
    z = lambda x: .55 * math.sin(math.pi * (x / L) * .8) - .25 * (x / L) ** 2
    for k in range(24): a, b = L * k / 24, L * (k + 1) / 24; tube((a, 0, z(a)), (b, 0, z(b)), .035 * (1 - k / 26), matiere('nerv', None, (.24, .24, .10)), 6)
    for k in range(92):
        x = .35 + (L - .35) * k / 92; l = .85 * math.sin(math.pi * min(1, .16 + .84 * (x / L) ** .8)) ** .6 + .12
        for s in (-1, 1):
            a = r.uniform(.45, .75) - .15 * x / L; tb = r.uniform(.15, .42); P = [(x + math.cos(a) * l * t, r.uniform(-.02, .02) + s * .05, z(x) + s * math.sin(a) * l * t - tb * l * t * t * (1 if s > 0 else .4)) for t in (0, .35, .7, 1)]; w = [.012, .032, .026, .002]
            V = [(p[0] - q * math.sin(a) * s * .3 + d * q * .9, p[1], p[2] + d * q) for p, q in zip(P, w) for d in (-1, 1)]; maille('f', V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(3)], r.choice((v1, v1, v2, v2, v3)))
    lumiere(1.1, 3.0, (.2, .5, -1), 20); rendre('palme.png', L / 2, .1, L, L / 2, 1024, 512, 48, True); sys.exit()
o = charger(quoi); me = o.data; n = len(me.vertices); v = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); h = v[:, 2].max(); cx = (v[:, 0].min() + v[:, 0].max()) / 2; l = max(v[:, 0].max() - v[:, 0].min(), h) * 1.02; print(quoi, n, 'sommets, hauteur', h, 'largeur', l)
lumiere(1.0, 3.6, (.35, .55, -1.0), 8); rendre('arbre_%s.png' % quoi, cx, l / 2, l, l, 768, 768, 32, True, y=-60)
if len(sys.argv) > 2 or True:   # morceaux de couronne : boules de feuillage du bord de l'arbre
    import bmesh
    nf = len(me.polygons); c = np.empty(nf * 3, np.float32); me.polygons.foreach_get('center', c); c = c.reshape(-1, 3); haut = c[c[:, 2] > h * .5]; rng = np.random.default_rng(4); R = l * .17
    for k, az in enumerate((-90, -40, -140)):
        d = np.array([math.cos(math.radians(az)), math.sin(math.radians(az)), .25]); p = haut[np.argsort(haut @ d)[int(len(haut) * .985)]] - d * R * .55; dist = np.linalg.norm((c - p) * (1, 1, 1.15), axis=1); bruit_ = .82 + .18 * np.sin(c[:, 0] * 5) * np.cos(c[:, 2] * 5 + 1); garde = dist < R * bruit_
        m2 = me.copy(); bm = bmesh.new(); bm.from_mesh(m2); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[f for f, g in zip(bm.faces, garde) if not g], context='FACES'); bm.to_mesh(m2); bm.free(); o2 = bpy.data.objects.new('b', m2); bpy.context.scene.collection.objects.link(o2); o.hide_render = True; print('branche', k, garde.sum(), 'faces')
        o2.location = -p; o2.rotation_euler = (0, 0, 0); rot = math.radians(-90 - az); from mathutils import Matrix, Vector; o2.matrix_world = Matrix.Rotation(rot, 4, 'Z') @ Matrix.Translation(Vector([float(-q) for q in p])); rendre('branche_%s_%d.png' % (quoi, k), 0, 0, 2.05 * R, 2.05 * R, 512, 512, 32, True, y=-60); bpy.data.objects.remove(o2)
