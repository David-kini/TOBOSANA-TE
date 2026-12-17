"""v1.0 lot 1b : civils (homme, femme, garçon, vendeuse) : peau cachée retirée, visage séparé 512 px, allègement par pièce.
Usage : python prototype_civil.py -- civil.glb sortie.glb dossier_tex"""
"""MAKILA PSP v1.0 - prototype personnage : combattant M23 remodélisé dans Blender (bpy 5.0).
Source : soldat_complet_v9.glb (123 000 triangles, même squelette et mêmes animations que le M23 du jeu).
Ce que fait ce script (vraies modifications de géométrie, pas seulement des textures) :
  1. corps : morphes de base cuits ; peau cachée sous les vêtements supprimée (lancer de rayons) -> budget rendu au visage/mains
  2. tête séparée (objet « Tete ») avec sa PROPRE texture de visage (zone du visage recadrée 512 px -> 128 px PSP
     au lieu de la peau entière en 128 px : visage ~6x plus net) et un budget de triangles 4x plus grand
  3. casque remodélisé : coque à bord évasé, bande de toile, jugulaire (avant : demi-sphère lisse)
  4. rangers : vraies semelles crantées en caoutchouc (avant : chaussure sans semelle)
  5. ceinturon avec boucle et 2 porte-chargeurs ; poids des os copiés des vêtements voisins (Data Transfer)
  6. allègement par pièce avec budget (visage, mains prioritaires), même squelette, mêmes animations
Usage : python prototype_m23.py -- soldat_complet_v9.glb sortie.glb dossier_tex"""
import bpy, bmesh, sys, math, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT, TEXD = a[0], a[1], a[2]
os.makedirs(TEXD, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == 'ARMATURE')
arm.data.pose_position = 'REST'; bpy.context.view_layer.update()
for o in list(sc.objects):
    if o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
O = {o.name: o for o in sc.objects if o.type == 'MESH'}

def actif(o):
    for x in sc.objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
def ctx(o, sel=None):
    return bpy.context.temp_override(object=o, active_object=o, selected_objects=sel or [o], selected_editable_objects=sel or [o])

# 1. morphes cuits (Male=1, Afro=1, Muscle=0,3...) : sans ça, Godot/convertisseur verraient le corps de base
for o in O.values():
    if o.data.shape_keys:
        kb = o.data.shape_keys.key_blocks; base = kb[0]
        co = [v.co.copy() for v in base.data]
        for k in kb[1:]:
            if abs(k.value) > 1e-6:
                for i, d in enumerate(k.data): co[i] += (d.co - base.data[i].co) * k.value
        o.shape_key_clear()
        for i, v in enumerate(o.data.vertices): v.co = co[i]

def monde(o):
    return [o.matrix_world @ v.co for v in o.data.vertices]

# 2. peau cachée sous les vêtements (Veste, Pantalon, Rangers, Gilet ; PAS VesteTorse, cachée chez le M23)
occ = []
for n in [k for k in O if k not in ('Corps', 'Cheveux')]:
    o = O[n]; bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); occ.append(BVHTree.FromBMesh(bm)); bm.free()
hum = O['Corps']; M = hum.matrix_world; N3 = M.to_3x3()
bm = bmesh.new(); bm.from_mesh(hum.data)
cache = []
for f in bm.faces:
    c = M @ f.calc_center_median(); n = (N3 @ f.normal).normalized()
    vus = 0
    for d in (n, (n + Vector((0, 0, 0.3))).normalized(), (n - Vector((0, 0, 0.3))).normalized()):
        if not any(t.ray_cast(c + d * 0.002, d, 0.09)[0] is not None for t in occ): vus += 1
    if vus == 0: cache.append(f)
print('peau cachée supprimée :', len(cache), 'faces sur', len(bm.faces))
bmesh.ops.delete(bm, geom=cache, context='FACES'); bm.to_mesh(hum.data); bm.free()

# 3. tête séparée (faces dont l'os principal est Head ou Neck)
gi = {g.name: g.index for g in hum.vertex_groups}
tete_os = {gi[n] for n in ('Head', 'Neck') if n in gi}
def os_principal(v):
    return max(v.groups, key=lambda g: g.weight).group if v.groups else -1
est_tete = [sum(os_principal(hum.data.vertices[i]) in tete_os for i in p.vertices) >= 2 for p in hum.data.polygons]
tete = hum.copy(); tete.data = hum.data.copy(); sc.collection.objects.link(tete)
def garder_faces(o, garder):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not garder[f.index]], context='FACES'); bm.to_mesh(o.data); bm.free()
garder_faces(tete, est_tete); garder_faces(hum, [not x for x in est_tete])
tete.name = 'Tete'; tete.data.name = 'Tete'
# texture du visage : zone UV de la tête recadrée
uvl = tete.data.uv_layers.active.data
us = [d.uv[0] for d in uvl]; vs = [d.uv[1] for d in uvl]
u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
mg = 0.01; u0, v0, u1, v1 = max(0, u0 - mg), max(0, v0 - mg), min(1, u1 + mg), min(1, v1 + mg)
img = next(n.image for n in hum.data.materials[0].node_tree.nodes if n.type=='TEX_IMAGE' and n.image and 'cheveux' not in n.image.name.lower()); W, H = img.size
import numpy as np
px = np.array(img.pixels[:], np.float32).reshape(H, W, 4)
x0, x1 = int(u0 * W), int(math.ceil(u1 * W)); y0, y1 = int(v0 * H), int(math.ceil(v1 * H))
crop = px[y0:y1, x0:x1]
from PIL import Image, ImageFilter, ImageEnhance
im = Image.fromarray((np.clip(crop[::-1], 0, 1) * 255).astype(np.uint8)).convert('RGB').resize((512, 512), Image.LANCZOS)
# lisibilité sur le petit écran : un peu de contraste local (yeux, sourcils, bouche)
im = im.filter(ImageFilter.UnsharpMask(radius=3, percent=60, threshold=2)); im = ImageEnhance.Contrast(im).enhance(1.08)
fv = os.path.join(TEXD, 'visage_civil.png'); im.save(fv)
for d in uvl:
    d.uv = ((d.uv[0] - x0 / W) / ((x1 - x0) / W), (d.uv[1] - y0 / H) / ((y1 - y0) / H))
mat = bpy.data.materials.new('Visage'); mat.use_nodes = True
tn = mat.node_tree.nodes.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(fv); tn.image.pack()
bsdf = mat.node_tree.nodes['Principled BSDF']; mat.node_tree.links.new(tn.outputs['Color'], bsdf.inputs['Base Color']); bsdf.inputs['Roughness'].default_value = 0.6
tete.data.materials.clear(); tete.data.materials.append(mat)
print('visage : zone UV', round(u0, 3), round(u1, 3), round(v0, 3), round(v1, 3))

def mat_couleur(nom, rgb, rough=0.8, metal=0.0):
    m = bpy.data.materials.new(nom); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*[c / 255 for c in rgb], 1)   # valeurs sRGB : le convertisseur PSP les lit telles quelles; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m

def lier_os(obj, source):
    """poids des os copiés du vêtement voisin (même squelette, mêmes animations)"""
    obj.parent = arm; obj.matrix_parent_inverse = arm.matrix_world.inverted()
    for g in source.vertex_groups: obj.vertex_groups.new(name=g.name)
    from mathutils.kdtree import KDTree
    sw = [source.matrix_world @ v.co for v in source.data.vertices]
    kd = KDTree(len(sw))
    for i, p in enumerate(sw): kd.insert(p, i)
    kd.balance()
    noms = [g.name for g in source.vertex_groups]
    for v in obj.data.vertices:
        _, j, _ = kd.find(obj.matrix_world @ v.co)
        for g in source.data.vertices[j].groups:
            if g.weight > 0.001: obj.vertex_groups[noms[g.group]].add([v.index], g.weight, 'REPLACE')
    m = obj.modifiers.new('Armature', 'ARMATURE'); m.object = arm

def nouvel_objet(nom, bm, mats):
    me = bpy.data.meshes.new(nom); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    ob = bpy.data.objects.new(nom, me); sc.collection.objects.link(ob); return ob

# 4. allègement par pièce : visage et mains d'abord, bords du cou protégés
CAS = {'Tete': 2200, 'Corps': 1300}
for nom in list(sc.objects.keys()):
    o = sc.objects[nom]
    if o.type != 'MESH': continue
    n = sum(len(p.vertices) - 2 for p in o.data.polygons)
    cible = CAS.get(nom, min(2400, max(250, int(n * 0.12))))
    if n <= cible: continue
    mods = [(m.name, m.show_viewport) for m in o.modifiers]
    for m in o.modifiers: m.show_viewport = False
    bm_ = bmesh.new(); bm_.from_mesh(o.data)
    bord = [v.index for v in bm_.verts if any(e.is_boundary for e in v.link_edges)] if nom in ('Tete', 'Corps') else []; bm_.free()
    g = o.vertex_groups.get('bord') or o.vertex_groups.new(name='bord')
    if bord: g.add(bord, 1.0, 'REPLACE')
    m = o.modifiers.new('allege', 'DECIMATE'); m.ratio = cible / n; m.use_collapse_triangulate = True
    m.vertex_group = 'bord'; m.invert_vertex_group = True; m.vertex_group_factor = 1.0
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    neuf = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    o.modifiers.remove(m)
    for nm, sv in mods: o.modifiers[nm].show_viewport = sv
    vieux = o.data; o.data = neuf; neuf.name = vieux.name
    o.vertex_groups.remove(o.vertex_groups['bord'])
tot = 0
for o in sc.objects:
    if o.type == 'MESH':
        t = sum(len(p.vertices) - 2 for p in o.data.polygons); tot += t; print('  %-14s %6d triangles' % (o.name, t))
print('TOTAL', tot)
arm.data.pose_position = 'POSE'
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=True, export_animation_mode='ACTIONS',
                          export_morph=False, export_skins=True, export_yup=True, export_apply=False, export_force_sampling=True,
                          export_def_bones=False, export_optimize_animation_size=False)
print('écrit', OUT)
