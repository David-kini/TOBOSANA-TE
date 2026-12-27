"""MAKILA PSP - armes des FARDC en vue 1re personne (26/12/2026) : prépare un modèle téléchargé pour outils/armes_mkm.py.
Les modèles d'OpenGameArt arrivent sans texture (couleurs unies) ou avec une texture 1024 : ici, dépliage si besoin, matières
(bois, métal bruni, plastique) avec usure des arêtes et ombre de contact, tout cuit dans UNE image 256 px par arme.
Usage : python armes_fps.py -- arme dossier_sources sortie.npz   (arme : une clé de ARMES)
Repère de sortie (mètres) : +z vers la bouche du canon, +y vers le haut, origine au milieu de la poignée."""
import bpy, sys, os, math
import numpy as np
from mathutils import Matrix, Vector
nom, SRC, OUT = sys.argv[sys.argv.index('--') + 1:][:3]
# fichier, objets gardés (vide = tous), axe du canon, haut, échelle, poignée (repère d'origine), texture d'origine
ARMES = {
    'svd': dict(f='dragunov.blend', av=(0, 1, 0), ht=(0, 0, 1), ech=.1228, prise=(-4.82, -2.98, -.42)),
    'vss': dict(f='Soviet_Special_Sniper_Rifle.obj', av=(0, -1, 0), ht=(0, 0, 1), ech=.0312, prise=(0, .6, -1.8)),
    'pompe': dict(f='Shotgun.blend', av=(0, 1, 0), ht=(0, 0, 1), ech=.85, prise=(0, -.315, .015)),
    'pistolet': dict(f='Pistol.gltf', sans=('Pistol_Magazine',), av=(1, 0, 0), ht=(0, 0, 1), ech=.95, prise=(-.053, 0, .065), tex='Pistol_2_Albedo'),
    'scorpion': dict(f='smg.FBX', av=(0, -1, 0), ht=(0, 0, 1), ech=1, prise=(0, .110, -.032), tex='D.tga', clair=2.2,
                     sans=('bullet', 'bullet001', 'bullet002', 'Stock', 'bolt'), deplace={'magazine': (0, .142, -.076), 'trigger': (0, .13, -.052), 'switch': (0, .165, -.05)}),
    # 27/12 : mitrailleuse PKP de la porte de l'hélicoptère (modeles_sources/vehicules/telecharges/pkp_chipmunkman)
    'pkp': dict(f='pkm_decode.glb', av=(0, 1, 0), ht=(0, 0, 1), ech=1, prise=(.006, .085, .036), tex='blinn1_baseColor.jpg', clair=1.5),
    'bombe': dict(f='plastic.FBX', av=(0, 0, -1), ht=(0, 1, 0), ech=.13, prise=(0, -.62, .1), tex='diffus.tga'),
}
A = ARMES[nom]; f = os.path.join(SRC, A['f'])
if f.endswith('.blend'): bpy.ops.wm.open_mainfile(filepath=f, load_ui=False, use_scripts=False)
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    {'obj': bpy.ops.wm.obj_import, 'fbx': bpy.ops.import_scene.fbx, 'gltf': bpy.ops.import_scene.gltf, 'glb': bpy.ops.import_scene.gltf}[f.rsplit('.', 1)[1].lower()](filepath=f)
sc = bpy.context.scene
V, F, FM, UV, M = [], [], [], [], []
for o in list(sc.objects):
    if o.type != 'MESH' or o.name in A.get('sans', ()): continue
    me = o.data; W = np.array(o.matrix_world); b = len(V); m0 = len(M)
    V += [tuple(W[:3, :3] @ np.array(v.co) + W[:3, 3] + np.array(A.get('deplace', {}).get(o.name, (0, 0, 0)))) for v in me.vertices]   # deplace : modèle livré en pièces détachées
    M += [m for m in me.materials] or [None]
    uv = me.uv_layers[0].data if me.uv_layers else None
    for p in me.polygons:
        F.append(tuple(b + i for i in p.vertices)); FM.append(m0 + p.material_index)
        UV.append([tuple(uv[l].uv) if uv else (0, 0) for l in p.loop_indices])
V = np.array(V); print('dimensions', V.min(0).round(3), V.max(0).round(3), 'faces', len(F), 'matières', [(m.name, [round(c, 2) for c in m.diffuse_color]) if m else None for m in M])
if os.environ.get('VOIR'): A = dict(A, av=tuple(eval(os.environ['VOIR'])[0]), ht=tuple(eval(os.environ['VOIR'])[1]), prise=tuple(V.mean(0)))
av, ht = np.array(A['av'], float), np.array(A['ht'], float); R = np.array([np.cross(ht, av), ht, av])   # lignes : x, y, z du jeu
P = (V - np.array(A['prise'])) @ R.T * A['ech']                      # repère du jeu
B = np.c_[P[:, 0], -P[:, 2], P[:, 1]]                                 # repère de Blender (z en haut) pour cuire
def genre(k, c):
    """bois, metal, noir (plastique, caoutchouc), texture"""
    if A.get('tex'): return 'texture'
    m = M[FM[k]]; n = m.name if m else ''; d = m.diffuse_color if m else (0, 0, 0)
    if nom == 'pompe': return 'bois' if n == 'Wood' else 'noir' if c[2] < -.24 else 'metal'
    if nom == 'vss': return 'metal' if c[2] > -.045 or c[1] > .13 else 'bois'
    if d[0] - d[2] > .12: return 'bois' if d[0] > .3 else 'noir'
    return 'clair' if nom == 'svd' and d[0] > .7 and c[1] < .1 else 'metal'
GEN = ['bois', 'metal', 'noir', 'clair', 'texture']
me = bpy.data.meshes.new(nom); me.from_pydata(B.tolist(), [], F); me.validate(); ob = bpy.data.objects.new('Arme_' + nom, me); sc.collection.objects.link(ob)
for o in list(sc.objects):
    if o != ob: bpy.data.objects.remove(o)
bpy.context.view_layer.objects.active = ob; ob.select_set(True)
if len(me.polygons) != len(F): print('ATTENTION faces retirées', len(F) - len(me.polygons)); assert not A.get('tex')
def lin(h): return [((int(h[i:i + 2], 16) / 255) ** 2.2) for i in (0, 2, 4)] + [1]
COUL = dict(bois=('6b3f22', '8d5a33'), metal=('2a2b2e', '3b3d40'), noir=('1b1b1c', '262627'), clair=('777a7d', '8d9093'))
if nom == 'pompe': COUL['bois'] = ('75491f', '9a6a35')
if nom == 'vss': COUL['bois'] = ('4c2f1c', '6b4529')
img = bpy.data.images.new('cuit', 512, 512)
src_img = next((i for i in bpy.data.images if A.get('tex') and i.name.startswith(A['tex'].split('.')[0])), None)
if A.get('tex') and (src_img is None or not src_img.size[0] or nom in ('scorpion', 'pkp')): src_img = bpy.data.images.load(os.path.join(SRC, A['tex']))
for g in GEN:
    m = bpy.data.materials.new(g); me.materials.append(m); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links; N.clear()
    out = N.new('ShaderNodeOutputMaterial'); em = N.new('ShaderNodeEmission'); L.new(em.outputs[0], out.inputs[0]); mix = N.new('ShaderNodeMixRGB')
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .03; ao.samples = 16
    if g == 'texture':
        t = N.new('ShaderNodeTexImage'); t.image = src_img; u = N.new('ShaderNodeUVMap'); u.uv_map = 'origine'; L.new(u.outputs[0], t.inputs[0]); col = t.outputs[0]
    else:
        co = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); no = N.new('ShaderNodeTexNoise'); L.new(co.outputs['Object'], mp.inputs[0]); L.new(mp.outputs[0], no.inputs[0])
        mp.inputs['Scale'].default_value = (90, 6, 60) if g == 'bois' else (25, 25, 25); no.inputs['Detail'].default_value = 5
        rp = N.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = .35; rp.color_ramp.elements[1].position = .65
        rp.color_ramp.elements[0].color = lin(COUL[g][0]); rp.color_ramp.elements[1].color = lin(COUL[g][1]); L.new(no.outputs[0], rp.inputs[0]); col = rp.outputs[0]
        # arêtes usées : écart entre la normale et la normale arrondie
        bv = N.new('ShaderNodeBevel'); bv.inputs['Radius'].default_value = .003; bv.samples = 8; ge = N.new('ShaderNodeNewGeometry'); vd = N.new('ShaderNodeVectorMath'); vd.operation = 'DOT_PRODUCT'
        L.new(bv.outputs[0], vd.inputs[0]); L.new(ge.outputs['Normal'], vd.inputs[1]); r2 = N.new('ShaderNodeValToRGB'); r2.color_ramp.elements[0].position = .82; r2.color_ramp.elements[1].position = .98
        r2.color_ramp.elements[0].color = (.75,) * 3 + (1,); r2.color_ramp.elements[1].color = (0, 0, 0, 1); L.new(vd.outputs['Value'], r2.inputs[0])
        mx = N.new('ShaderNodeMixRGB'); L.new(r2.outputs[0], mx.inputs[0]); L.new(col, mx.inputs[1]); mx.inputs[2].default_value = lin('b98a5c' if g == 'bois' else '8a8d90'); col = mx.outputs[0]
    if g == 'texture' and A.get('clair'):   # texture d'origine très sombre
        ga = N.new('ShaderNodeMixRGB'); ga.blend_type = 'MULTIPLY'; ga.inputs[0].default_value = 1; ga.inputs[2].default_value = (A['clair'],) * 3 + (1,); ga.use_clamp = True; L.new(col, ga.inputs[1]); col = ga.outputs[0]
    if nom == 'pistolet':   # les arêtes claires de l'original brillent trop sur un petit écran
        ga = N.new('ShaderNodeMixRGB'); ga.blend_type = 'DARKEN'; ga.inputs[0].default_value = .8; ga.inputs[2].default_value = (.16, .165, .175, 1); L.new(col, ga.inputs[1]); col = ga.outputs[0]
    mix.blend_type = 'MULTIPLY'; mix.inputs[0].default_value = .8; L.new(col, mix.inputs[1]); L.new(ao.outputs[0], mix.inputs[2]); L.new(mix.outputs[0], em.inputs[0])
    c = N.new('ShaderNodeTexImage'); c.image = img; N.active = c
cen = np.array([P[list(p.vertices)].mean(0) for p in me.polygons])
for k, p in enumerate(me.polygons): p.material_index = GEN.index(genre(k, cen[k])); p.use_smooth = True
u0 = me.uv_layers.new(name='origine')
if A.get('tex'):
    for k, p in enumerate(me.polygons):
        for l, uv in zip(p.loop_indices, UV[k]): u0.data[l].uv = uv
u1 = me.uv_layers.new(name='jeu'); me.uv_layers.active = u1; u1.active_render = True
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.004); bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.shade_smooth_by_angle(angle=math.radians(38))
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 24; sc.view_settings.view_transform = 'Standard'; sc.render.bake.margin = 6
bpy.ops.object.bake(type='EMIT')
px = np.array(img.pixels[:]).reshape(512, 512, 4)[::-1, :, :3]
px = px if img.colorspace_settings.name != 'sRGB' else np.clip(px, 0, 1)
me.calc_loop_triangles(); cn = me.corner_normals; uvd = me.uv_layers['jeu'].data; vu = {}; vs = []; ix = []
for t in me.loop_triangles:
    for l in t.loops:
        i = me.loops[l].vertex_index; n = cn[l].vector; q = tuple(P[i].round(5)) + (round(n.x, 2), round(n.z, 2), round(-n.y, 2)) + (round(uvd[l].uv.x, 4), round(1 - uvd[l].uv.y, 4))
        if q not in vu: vu[q] = len(vs); vs.append(q)
        ix.append(vu[q])
np.savez(OUT, v=np.array(vs, np.float32), i=np.array(ix), t=(px * 255).astype(np.uint8))
print('arme', nom, 'triangles', len(ix) // 3, 'sommets', len(vs), 'bornes', P.min(0).round(3), P.max(0).round(3))
