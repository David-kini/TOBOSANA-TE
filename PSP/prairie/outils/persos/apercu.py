"""Aperçu d'une tenue (version détaillée, matières comprises) ou de sa version légère.
Usage : apercu.py tenue sortie.png angles zmin,zmax [haut|bas] [largeur image] ; chemins absolus"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
from commun import *
from couleurs import *
from tenues import TENUES, motif


def scene(larg, haut, centre, cote, sortie, ech=16, fond=(.62, .66, .70)):
    sc = bpy.context.scene; cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = cote; cam.data.clip_end = 200; cam.location = (centre[0], -50, centre[1]); cam.rotation_euler = (math.pi / 2, 0, 0)
    for r, e, an in (((42, 0, -32), 3.2, 8), ((60, 0, 55), .8, 40)):
        l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'SUN')); l.data.energy = e; l.data.angle = math.radians(an); l.rotation_euler = [math.radians(v) for v in r]; sc.collection.objects.link(l)
    w = bpy.data.worlds.new('w'); w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (*fond, 1); bg.inputs[1].default_value = .7; sc.world = w
    sc.render.engine = 'CYCLES'; sc.cycles.samples = ech; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 3; sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x, sc.render.resolution_y = larg, haut; sc.render.filepath = sortie; bpy.ops.render.render(write_still=True)


def monter(f, detail=True):
    """crée les objets Blender d'une tenue ; rend la liste"""
    O = []
    for nom, V, m in (('veste', f.V, f.mat_veste), ('pantalon', f.B, f.mat_pant)):
        o = objet(nom, V['P'], V['F'], m, V['uv']); O.append(o)
        if nom == 'veste':
            for k, (m2, q) in enumerate(getattr(f, 'taches', [])): o.data.materials.append(matiere(m2)); o.data.polygons.foreach_set('material_index', (q * (k + 1)).astype('i4'))
    for p in f.pieces:
        if detail:
            for k, (P, F, m, uv) in enumerate(p.haut): O.append(objet('%s_%d' % (p.nom, k), P, F, m, motif(P, F) if uv is None and m in IMG else uv))
        elif p.bas is not None: P, F = p.bas; m = p.haut[0][2]; O.append(objet(p.nom, P, F, m, motif(P, F) if m in IMG else None, False))
    return O


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    nom, sortie = sys.argv[1:3]; angles = [float(v) for v in sys.argv[3].split(',')]; zmin, zmax = [float(v) for v in sys.argv[4].split(',')]; detail = len(sys.argv) < 6 or sys.argv[5] == 'haut'; L = int(sys.argv[6]) if len(sys.argv) > 6 else 1900
    C = Corps(Male=.8, Afro=1, Skinny=.10); f = TENUES[nom](C); dire('tenue', nom, len(f.pieces), 'pièces')
    for p in f.pieces:
        for P, F, m, uv in p.haut:
            if np.isnan(P).any(): print('NaN', p.nom, m)
    O = monter(f, detail); PB = poser(C.P, C.W, C.M0()); O.append(objet('corps', PB, C.F[(C.bras[C.F].all(1) & (C.ap[C.F].min(1) > (.95 if 'veste' == getattr(f, 'x', '') else .5))) | (PB[C.F][:, :, 2].min(1) > 1.46)], 'cuir_brun'))
    h = zmax - zmin; larg = min(1.0, h * 1.05) if h < 1.1 else .95; n = len(angles)
    for k, a in enumerate(angles):
        for o in O:
            q = o if k == 0 else o.copy()
            if k: bpy.context.scene.collection.objects.link(q)
            q.rotation_euler = (0, 0, math.radians(a)); q.location = (k * larg, 0, 0)
    W = larg * n; scene(L, int(L * h / W), ((n - 1) * larg / 2, (zmin + zmax) / 2), max(W, h), sortie); dire('rendu')
