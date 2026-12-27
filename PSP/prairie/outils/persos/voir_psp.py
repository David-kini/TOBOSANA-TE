"""Contrôle des versions PSP cuites : voir_psp.py sortie.png angles zmin,zmax tete... (la tenue est déduite) ; NU=1 : sans texture"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
from commun import *
import tetes, apercu
D = TRAV + '/psp/'


def piece(sorte, nom):
    q = np.load(D + '%s_%s.npz' % (sorte, nom)); k = sorte + '_' + nom; m = bpy.data.materials.get(k)
    if not m:
        m = bpy.data.materials.new(k); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .85; b.inputs['Specular IOR Level'].default_value = .2
        if os.environ.get('NU'): b.inputs['Base Color'].default_value = (.5, .5, .5, 1)
        else: t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(D + k + '.png'); nt.links.new(t.outputs[0], b.inputs['Base Color'])
    me = bpy.data.meshes.new(k); me.from_pydata(q['P'].tolist(), [], q['F'].tolist()); U = q['U'].copy(); me.uv_layers.new(name='u').data.foreach_set('uv', U.reshape(-1).astype('f4')); me.polygons.foreach_set('use_smooth', [not os.environ.get('NU')] * len(q['F'])); me.materials.append(m); me.update(); me.normals_split_custom_set_from_vertices(q['N'].tolist()) if not os.environ.get('NU') else None; o = bpy.data.objects.new(k, me); bpy.context.scene.collection.objects.link(o); return o, len(q['F'])

if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True); sortie = sys.argv[1]; angles = [float(v) for v in sys.argv[2].split(',')]; zmin, zmax = [float(v) for v in sys.argv[3].split(',')]; h = zmax - zmin; larg = .95 if h > 1 else h * 1.05; k = 0
    for nom in sys.argv[4:]:
        t = tetes.TETES[nom][0]; O = []; n = 0
        for s, x in (('haut', t), ('gilet', t), ('bas', t), ('tete', nom), ('fusil', 'ak')):
            if os.path.exists(D + '%s_%s.npz' % (s, x)): o, c = piece(s, x); O.append(o); n += c
        dire(nom, n, 'triangles')
        for a in angles:
            for o in O: q = o.copy(); bpy.context.scene.collection.objects.link(q); q.rotation_euler = (0, 0, math.radians(a)); q.location = (k * larg, 0, 0)
            k += 1
        for o in O: bpy.data.objects.remove(o)
    W = larg * k; L = min(2000, int(700 * W / h)); apercu.scene(L, int(L * h / W), ((k - 1) * larg / 2, (zmin + zmax) / 2), max(W, h), sortie, ech=16); dire('rendu')
