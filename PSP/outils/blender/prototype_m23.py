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
Tenues légères du M23 (24/12) : TENUE=singlet_chapeau | singlet | torse (entrée : sortie de corps_m23.py, voir outils/m23_tenues.sh) :
  ni veste ni gilet ; singlet découpé dans le corps et décollé de la peau, chapeau de brousse, ou torse nu avec cartouchière.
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
TENUE = os.environ.get('TENUE', '')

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

if os.environ.get('CAMO'):   # 24/12 : treillis du M23 différent de celui des FARDC
    cam_ = bpy.data.images.load(os.environ['CAMO']); cam_.pack()
    for n in O['Pantalon'].data.materials[0].node_tree.nodes:
        if n.type == 'TEX_IMAGE': n.image = cam_

def monde(o):
    return [o.matrix_world @ v.co for v in o.data.vertices]

if TENUE:
    for nm in ('Veste', 'VesteTorse', 'Gilet', 'GiletSimple'):
        if nm in O: bpy.data.objects.remove(O.pop(nm))
    bpy.data.images['peau_afro_2k'].filepath   # la peau d'origine porte un t-shirt peint : on prend la peau nue
    nue = bpy.data.images.load(os.environ['PEAU_NUE']); nue.pack()
    for n in O['Humain'].data.materials[0].node_tree.nodes:
        if n.type == 'TEX_IMAGE': n.image = nue

# 2. peau cachée sous les vêtements (Veste, Pantalon, Rangers, Gilet ; PAS VesteTorse, cachée chez le M23)
if TENUE.startswith('singlet'):   # singlet : bande de peau du torse découpée proprement (échancrures cou et bras), décollée de 9 mm
    hum = O['Humain']; gn = {g.index: g.name for g in hum.vertex_groups}
    def decoupe(p):   # > 0 : dans le singlet (repère monde, pose de repos ; -Y = avant)
        x, z = abs(p.x), p.z
        def inter(z, T):
            if z <= T[0][0]: return T[0][1]
            for (a0, b0), (a1, b1) in zip(T, T[1:]):
                if z <= a1: return b0 + (b1 - b0) * (z - a0) / (a1 - a0)
            return T[-1][1]
        dehors = inter(z, [(1.24, 0.26), (1.30, 0.172), (1.35, 0.135), (1.41, 0.118), (1.50, 0.112)])
        dedans = inter(z, [(1.325, -0.05), (1.345, 0.03), (1.39, 0.056), (1.46, 0.066)] if p.y < 0.03 else [(1.395, -0.05), (1.415, 0.03), (1.45, 0.06), (1.47, 0.066)])
        return min(dehors - x, x - dedans, z - 0.955, 1.53 - z)
    bras = [bool(v.groups) and any(k in gn[max(v.groups, key=lambda g: g.weight).group] for k in ('UpperArm', 'LowerArm', 'Hand', 'UpperLeg', 'Head', 'Index', 'Thumb', 'Middle', 'Ring', 'Little')) for v in hum.data.vertices]
    sg = hum.copy(); sg.data = hum.data.copy(); sc.collection.objects.link(sg); sg.name = sg.data.name = 'Singlet'
    Mh = hum.matrix_world; bm = bmesh.new(); bm.from_mesh(sg.data); bm.verts.ensure_lookup_table()
    val = {v: (min(decoupe(Mh @ v.co), -0.004) if bras[v.index] and (Mh @ v.co).z > 1.1 and abs((Mh @ v.co).x) > 0.2 else decoupe(Mh @ v.co)) for v in bm.verts}
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(val[v] < -0.03 for v in f.verts)], context='FACES')
    neufs = []
    for e in list(bm.edges):
        u, w = e.verts
        if val[u] * val[w] < 0 and min(abs(val[u]), abs(val[w])) > 1e-4:
            t = val[u] / (val[u] - val[w]); _, nv = bmesh.utils.edge_split(e, u, t); val[nv] = 0.0; neufs.append(nv)
    bmesh.ops.connect_verts(bm, verts=neufs)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if sum(val[v] for v in f.verts) <= 0], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bord = {v for v in bm.verts if v.is_boundary}
    for _ in range(14): bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if v not in bord], factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)   # le tissu passe par-dessus les creux
    for _ in range(3): bmesh.ops.smooth_vert(bm, verts=list(bord), factor=0.4, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()
    ech = Mh.to_scale().x; peau_ = BVHTree.FromBMesh((lambda b: (b.from_mesh(hum.data), b)[1])(bmesh.new()))
    for v in bm.verts: v.co += v.normal * (0.009 / ech)
    for v in bm.verts:   # jamais sous la peau
        q, nq, _, d = peau_.find_nearest(v.co)
        if q is not None and (v.co - q).dot(nq) < 0.005 / ech: v.co = q + nq * (0.007 / ech)
    bm.to_mesh(sg.data); bm.free(); sg.data.materials.clear(); O['Singlet'] = sg
occ = []
for n in ('Singlet',) * ('Singlet' in O) + ('Pantalon', 'Rangers') if TENUE else ('Veste', 'Pantalon', 'Rangers', 'Gilet'):
    o = O[n]; bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); occ.append(BVHTree.FromBMesh(bm)); bm.free()
hum = O['Humain']; M = hum.matrix_world; N3 = M.to_3x3()
bm = bmesh.new(); bm.from_mesh(hum.data)
cache = []
for f in bm.faces:
    c = M @ f.calc_center_median(); n = (N3 @ f.normal).normalized()
    vus = 0
    if TENUE and c.z < 0.93 and abs(c.x) < 0.33: cache.append(f); continue   # jambes : toujours sous le pantalon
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
img = nue if TENUE else bpy.data.images['peau_afro_2k']; W, H = img.size
import numpy as np
px = np.array(img.pixels[:], np.float32).reshape(H, W, 4)
x0, x1 = int(u0 * W), int(math.ceil(u1 * W)); y0, y1 = int(v0 * H), int(math.ceil(v1 * H))
crop = px[y0:y1, x0:x1]
from PIL import Image, ImageFilter, ImageEnhance
im = Image.fromarray((np.clip(crop[::-1], 0, 1) * 255).astype(np.uint8)).convert('RGB').resize((512, 512), Image.LANCZOS)
if TENUE:   # crâne rasé de près : cheveux courts peints au-dessus d'une ligne mesurée sur le modèle
    ch = np.array(im, np.float32); Mt = tete.matrix_world; aire = Image.new('L', (512, 512)); from PIL import ImageDraw; des = ImageDraw.Draw(aire)
    for p in tete.data.polygons:
        c_ = Mt @ p.center; haut = c_.z - (1.665 if c_.y < -0.06 else 1.665 - (c_.y + 0.06) * 0.75)
        if haut > 0 and not (abs(c_.x) > 0.072 and c_.z < 1.65 and -0.02 < c_.y < 0.05):
            des.polygon([((uvl[l].uv[0] * W - x0_) / (x1_ - x0_) * 512, (1 - (uvl[l].uv[1] * H - y0_) / (y1_ - y0_)) * 512) for l in p.loop_indices for x0_, x1_, y0_, y1_ in [(int(u0 * W), int(math.ceil(u1 * W)), int(v0 * H), int(math.ceil(v1 * H)))]], fill=255)
    k_ = np.asarray(aire.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(7)), np.float32)[..., None] / 255 * 0.66
    bruit = np.random.default_rng(3).normal(0, 5, (512, 512, 1)); im = Image.fromarray(np.clip(ch * (1 - k_) + (np.array([24, 20, 18]) + bruit) * k_, 0, 255).astype(np.uint8))
# lisibilité sur le petit écran : un peu de contraste local (yeux, sourcils, bouche)
im = im.filter(ImageFilter.UnsharpMask(radius=3, percent=60, threshold=2)); im = ImageEnhance.Contrast(im).enhance(1.08)
fv = os.path.join(TEXD, 'visage_m23.png'); im.save(fv)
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

if 'Singlet' in O: O['Singlet'].data.materials.append(mat_couleur('Singlet', [int(x) for x in os.environ.get('COULEUR_SINGLET', '206,200,186').split(',')], 0.9))

# 4. casque remodélisé (coque + bord évasé + bande + jugulaire), à la place de la demi-sphère
cq = O['Casque']; cm = cq.matrix_world
pts = [cm @ v.co for v in cq.data.vertices]
cmin = Vector([min(p[i] for p in pts) for i in range(3)]); cmax = Vector([max(p[i] for p in pts) for i in range(3)])
cc = (cmin + cmax) / 2; cmin.z += 0.012; rx, ry = (cmax.x - cmin.x) / 2, (cmax.y - cmin.y) / 2; base_z = cmin.z; ht = cmax.z - cmin.z
bm = bmesh.new()
# profil (rayon relatif, hauteur relative) du haut vers le bord
BROUSSE = TENUE == 'singlet_chapeau'   # chapeau de brousse : calotte plate, grand bord souple
if BROUSSE: base_z += 0.012; ht *= 0.86
prof = [(0.0, 1.0), (0.5, 1.0), (0.84, 0.95), (0.93, 0.80), (0.98, 0.40), (1.0, 0.06), (1.20, 0.02), (1.42, -0.09), (1.42, -0.12), (1.18, -0.03), (0.97, 0.0)] if BROUSSE else [(0.0, 1.0), (0.32, 0.97), (0.58, 0.88), (0.78, 0.72), (0.92, 0.5), (0.99, 0.26), (1.02, 0.06), (1.09, -0.02), (1.13, -0.05), (1.10, -0.09), (1.0, -0.05)]
S = 20; anneaux = []
for (r, h) in prof:
    ring = []
    for k in range(S):
        t = 2 * math.pi * k / S
        avant = max(0.0, -math.sin(t))   # visière un peu plus basse derrière (forme PASGT) : -Y = avant
        hh = h - (0.0 if h > 0.3 else 0.06 * (1 - avant))
        if BROUSSE: hh = h + (0.10 * math.cos(2 * t) + 0.04 * math.sin(3 * t) if r > 1.2 else 0)   # bord ondulé, relevé sur les côtés
        ring.append(bm.verts.new((cc.x + math.cos(t) * rx * r, cc.y + math.sin(t) * ry * r, base_z + ht * hh)))
    anneaux.append(ring)
for i in range(len(anneaux) - 1):
    for k in range(S):
        a_, b_ = anneaux[i][k], anneaux[i][(k + 1) % S]; c_, d_ = anneaux[i + 1][(k + 1) % S], anneaux[i + 1][k]
        if i == 0: bm.faces.new((a_, d_, c_)) if a_ != c_ else None
        else: bm.faces.new((a_, d_, c_, b_))
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
coque = bm.faces[:]
for f in coque: f.material_index = 0
# bande de toile autour du casque (léger relief)
def bande(z0, z1, r, mi):
    rr = []
    for z in (z0, z1):
        rr.append([bm.verts.new((cc.x + math.cos(2 * math.pi * k / S) * rx * r, cc.y + math.sin(2 * math.pi * k / S) * ry * r, base_z + ht * z)) for k in range(S)])
    for k in range(S):
        f = bm.faces.new((rr[0][k], rr[0][(k + 1) % S], rr[1][(k + 1) % S], rr[1][k])); f.material_index = mi
bande(0.08, 0.28, 1.02, 1) if BROUSSE else bande(0.34, 0.5, 0.965, 1)
# jugulaire : deux sangles des tempes au menton
for sx in () if BROUSSE else (-1, 1):
    p0 = Vector((cc.x + sx * rx * 0.98, cc.y, base_z + ht * 0.05)); p1 = Vector((cc.x + sx * rx * 0.55, cc.y - ry * 0.55, base_z - ht * 0.75))
    p2 = Vector((cc.x, cc.y - ry * 0.75, base_z - ht * 0.92))
    for (u, w) in ((p0, p1), (p1, p2)):
        d = (w - u).normalized(); lat = d.cross(Vector((0, -1, 0))).normalized() * 0.006
        ep = d.cross(lat).normalized() * 0.002   # sangle avec une épaisseur (2 faces distinctes)
        q = [bm.verts.new(u - lat), bm.verts.new(u + lat), bm.verts.new(w + lat), bm.verts.new(w - lat)]
        q2 = [bm.verts.new(x.co + ep) for x in q]
        f = bm.faces.new(q); f.material_index = 2; f2 = bm.faces.new(q2[::-1]); f2.material_index = 2
if BROUSSE:
    luv = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        for l in f.loops: l[luv].uv = ((l.vert.co.x - cc.x) * 2.4 + 0.3, (l.vert.co.y - cc.y) * 2.4 + l.vert.co.z * 1.6)
bm.normal_update()
if os.environ.get('CAMO'): CASQUE_, BANDE_ = (112, 94, 62), (70, 54, 36)
else: CASQUE_, BANDE_ = (62, 70, 44), (40, 44, 30)
casque = nouvel_objet('CasqueNeuf', bm, ([O['Pantalon'].data.materials[0] if BROUSSE else mat_couleur('Casque', CASQUE_, 0.7), mat_couleur('BandeCasque', BANDE_)]) + [mat_couleur('Sangle', (22, 22, 20))])
casque.parent = arm; casque.matrix_parent_inverse = arm.matrix_world.inverted()
casque.vertex_groups.new(name='Head').add(list(range(len(casque.data.vertices))), 1.0, 'REPLACE')   # rigide sur la tête
casque.modifiers.new('Armature', 'ARMATURE').object = arm
if TENUE in ('singlet', 'torse'): bpy.data.objects.remove(casque); casque = cq.copy(); casque.data = cq.data.copy()   # tête nue
bpy.data.objects.remove(cq); casque.name = 'Casque'; casque.data.name = 'Casque'

# 5. rangers REMODÉLISÉES : l'ancienne botte (bosselée, sans semelle) est remplacée par une botte propre construite
#    par sections sur ses propres mesures : avant-pied arrondi, talon, tige montante, semelle crantée débordante,
#    cuir / semelle / laçage en matériaux distincts ; poids des os repris de l'ancienne botte.
rg = O['Rangers']; P = monde(rg)
M_CUIR, M_SEM, M_LAC = 0, 1, 2
bm = bmesh.new()
def anneau(pts, mi_list=None):
    return [bm.verts.new(p) for p in pts]
def relier(r0, r1, mis):
    n = len(r0)
    for k in range(n):
        f = bm.faces.new((r0[k], r0[(k + 1) % n], r1[(k + 1) % n], r1[k])); f.material_index = mis[k] if isinstance(mis, list) else mis
def bouchon(r, mi):
    f = bm.faces.new(r); f.material_index = mi
for cote in (-1, 1):
    Q = [p for p in P if p.x * cote > 0]
    zmin = min(p.z for p in Q); ztop = max(p.z for p in Q); zA = zmin + 0.105
    pied = [p for p in Q if p.z < zA]
    ya, yb = min(p.y for p in pied), max(p.y for p in pied)   # -Y = avant (pointe)
    xs = [p.x for p in pied]; xc = (min(xs) + max(xs)) / 2
    NS = 11; sections = []
    for k in range(NS):
        t = k / (NS - 1); y = ya + (yb - ya) * t
        tr = [p for p in pied if abs(p.y - y) < (yb - ya) / (NS - 1)]
        if not tr: continue
        xl, xr = min(p.x for p in tr), max(p.x for p in tr)
        # hauteur : bout rond (bas à la pointe), cou-de-pied qui monte vers la cheville
        h = 0.045 + 0.06 * min(1, max(0, (t - 0.15) / 0.5))
        h = h * (0.55 + 0.45 * math.sin(min(1, t / 0.12) * math.pi / 2))
        sections.append((y, xl, xr, zmin + 0.014, zmin + 0.014 + h, t))
    # avant-pied : profil de 10 points par section (bas plat, flancs, dessus bombé)
    PROF = [(-1.0, 0.0), (-1.0, 0.45), (-0.85, 0.82), (-0.5, 1.0), (0.0, 1.06), (0.5, 1.0), (0.85, 0.82), (1.0, 0.45), (1.0, 0.0), (0.0, -0.02)]
    rings = []
    for (y, xl, xr, zb, zt, t) in sections:
        cx_, w = (xl + xr) / 2, (xr - xl) / 2 * 0.98
        rings.append(anneau([(cx_ + u * w, y, zb + v * (zt - zb)) for u, v in PROF]))
    mis = [M_CUIR] * 10
    for k in range(len(rings) - 1):
        lac = [M_CUIR] * 10
        if 0.3 < sections[k][5] < 0.75: lac[3] = lac[4] = M_LAC   # laçage sur le cou-de-pied
        relier(rings[k], rings[k + 1], lac)
    bouchon(rings[0][::-1], M_CUIR); bouchon(rings[-1], M_CUIR)
    # tige : anneaux de la cheville au haut de la botte, mesurés sur l'ancienne botte
    tiges = []
    for z in (zA - 0.02, zA + 0.03, (zA + ztop) / 2, ztop - 0.005):
        tr = [p for p in Q if abs(p.z - z) < 0.015 and p.y > ya + (yb - ya) * 0.35]
        if len(tr) < 4: continue
        cxr = (min(p.x for p in tr) + max(p.x for p in tr)) / 2; cyr = (min(p.y for p in tr) + max(p.y for p in tr)) / 2
        rx_ = (max(p.x for p in tr) - min(p.x for p in tr)) / 2 + 0.003; ry_ = (max(p.y for p in tr) - min(p.y for p in tr)) / 2 + 0.003
        tiges.append(anneau([(cxr + math.cos(2 * math.pi * q / 12) * rx_, cyr + math.sin(2 * math.pi * q / 12) * ry_, z) for q in range(12)]))
    for k in range(len(tiges) - 1):
        lac = [M_CUIR] * 12; lac[8] = lac[9] = M_LAC   # -Y : devant de la tige lacée
        relier(tiges[k], tiges[k + 1], lac)
    if tiges: bouchon(tiges[0][::-1], M_CUIR)
    # semelle crantée débordante (2 étages : semelle + talon)
    for (z0, z1, t0, t1, dw) in ((zmin - 0.002, zmin + 0.016, 0.0, 1.0, 1.06), (zmin - 0.012, zmin - 0.002, 0.68, 1.0, 1.0), (zmin - 0.008, zmin - 0.002, 0.04, 0.55, 0.92)):
        sel = [s_ for s_ in sections if t0 - 1e-6 <= s_[5] <= t1 + 1e-6]
        if len(sel) < 2: continue
        bord_g = [(s_[0], (s_[1] + s_[2]) / 2 - (s_[2] - s_[1]) / 2 * dw) for s_ in sel]
        bord_d = [(s_[0], (s_[1] + s_[2]) / 2 + (s_[2] - s_[1]) / 2 * dw) for s_ in sel]
        contour = [(x, y) for y, x in bord_g] + [(x, y) for y, x in bord_d[::-1]]
        bas_ = anneau([(x, y, z0) for x, y in contour]); haut_ = anneau([(x, y, z1) for x, y in contour])
        relier(bas_, haut_, M_SEM); bouchon(bas_[::-1], M_SEM); bouchon(haut_, M_SEM)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
for f in bm.faces: f.smooth = f.material_index != M_SEM
botte = nouvel_objet('RangersNeuves', bm, [mat_couleur('Cuir', (44, 38, 32), 0.55), mat_couleur('Semelle', (20, 19, 18), 0.95), mat_couleur('Lacage', (28, 26, 24), 0.8)])
lier_os(botte, rg)
bpy.data.objects.remove(rg); botte.name = 'Rangers'; botte.data.name = 'Rangers'
# 6. ceinturon + boucle + porte-chargeurs, à la hauteur du haut du pantalon visible sous le gilet
pa = O['Pantalon']; P = monde(pa)
z_gilet_bas = 1.005 if TENUE else min(p.z for p in monde(O['Gilet']))
zc = z_gilet_bas - 0.035
bvh_p = occ[-2] if TENUE else occ[1]
bm = bmesh.new(); S = 28; anneau = []
cxp = sum(p.x for p in P if abs(p.z - zc) < 0.03) / max(1, sum(1 for p in P if abs(p.z - zc) < 0.03))
cyp = sum(p.y for p in P if abs(p.z - zc) < 0.03) / max(1, sum(1 for p in P if abs(p.z - zc) < 0.03))
for z in (zc - 0.024, zc + 0.024):
    ring = []
    for k in range(S):
        t = 2 * math.pi * k / S; d = Vector((math.cos(t), math.sin(t), 0))
        hit = bvh_p.ray_cast(Vector((cxp, cyp, z)) + d * 0.4, -d, 0.5)
        r = ((hit[0] - Vector((cxp, cyp, z))).length if hit[0] is not None else 0.17) + 0.008
        ring.append(bm.verts.new((cxp + d.x * r, cyp + d.y * r, z)))
    anneau.append(ring)
for k in range(S):
    bm.faces.new((anneau[0][k], anneau[0][(k + 1) % S], anneau[1][(k + 1) % S], anneau[1][k]))
def boite(c, dx, dy, dz, mi):
    v = [bm.verts.new((c.x + sx * dx, c.y + sy * dy, c.z + sz * dz)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        f = bm.faces.new([v[i] for i in q]); f.material_index = mi
avant = anneau[0][S * 3 // 4].co   # -Y = avant
boite(Vector((cxp, avant.y - 0.006, zc)), 0.03, 0.006, 0.026, 1)
for sx in (-1, 1):   # porte-chargeurs sur les hanches
    t = math.radians(270 + sx * 38); d = Vector((math.cos(t), math.sin(t), 0))
    p = anneau[0][int(round((t / (2 * math.pi)) * S)) % S].co
    boite(Vector((p.x + d.x * 0.025, p.y + d.y * 0.025, zc - 0.035)), 0.035, 0.025, 0.05, 2)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
ceint = nouvel_objet('Ceinturon', bm, [mat_couleur('Ceinturon', (48, 46, 34), 0.85), mat_couleur('Boucle', (150, 146, 130), 0.35, 0.8), mat_couleur('Poche', (70, 72, 52), 0.9)])
lier_os(ceint, pa)

if TENUE == 'torse':   # cartouchière en travers de la poitrine : bande de toile et cartouches de laiton
    bh = bmesh.new(); bh.from_mesh(O['Humain'].data); bh.transform(O['Humain'].matrix_world)
    corps_ = BVHTree.FromBMesh(bh); bh.free(); bm = bmesh.new(); N_ = 44; pts = []
    e1 = Vector((0.62, 0, 0.79)).normalized(); e2 = Vector((0, 1, 0)); ctr = Vector((0.0, 0.02, 1.235)); nrm = e1.cross(e2).normalized()   # plan incliné : épaule gauche -> hanche droite
    for k in range(N_):
        t = 2 * math.pi * k / N_; d = e1 * math.cos(t) + e2 * math.sin(t); hit = corps_.ray_cast(ctr, d, 0.5)
        pts.append((ctr + d * (((hit[0] - ctr).length if hit[0] is not None else 0.16)), d))
    ray = [(p - ctr).length for p, _ in pts]; ray = [max(ray[k], (ray[k - 1] + ray[(k + 1) % N_]) / 2) + 0.008 for k in range(N_)]
    A_ = [[bm.verts.new(ctr + pts[k][1] * (ray[k] + e) + nrm * w) for w in (-0.024, 0.024)] for k in range(N_) for e in (0,)]
    for k in range(N_):
        f = bm.faces.new((A_[k][0], A_[(k + 1) % N_][0], A_[(k + 1) % N_][1], A_[k][1])); f.material_index = 0
        m_ = pts[k][1]; tg = (ctr + pts[(k + 1) % N_][1] * ray[(k + 1) % N_] - ctr - m_ * ray[k]); c0 = ctr + m_ * (ray[k] + 0.007) + tg * 0.5; tg = tg.normalized() * 0.0065
        q = [bm.verts.new(c0 + tg * sx + nrm * w + m_ * h) for sx, w, h in ((-1, -0.030, 0), (1, -0.030, 0), (1, 0.034, 0), (-1, 0.034, 0), (0, -0.030, 0.008), (0, 0.034, 0.005))]
        for idx in ((0, 1, 4), (0, 4, 5, 3), (4, 1, 2, 5), (3, 5, 2)): bm.faces.new([q[i_] for i_ in idx]).material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        if f.normal.dot(f.calc_center_median() - ctr) < 0: f.normal_flip()
    cart = nouvel_objet('Cartouchiere', bm, [mat_couleur('Toile', (62, 54, 38), 0.9), mat_couleur('Laiton', (176, 132, 58), 0.4)]); lier_os(cart, O['Humain'])
if os.environ.get('PATRICK'):   # civil : ni casque, ni gilet, ni ceinturon tactique (le convertisseur pose les textures civiles)
    for nm in ('Casque', 'Gilet', 'GiletSimple', 'Ceinturon'):
        if sc.objects.get(nm): bpy.data.objects.remove(sc.objects[nm])
# 7. allègement par pièce (budget en triangles) : visage et mains d'abord
if TENUE in ('singlet', 'torse'): bpy.data.objects.remove(casque)   # tête nue : la demi-sphère d'origine n'est pas exportée (elle flottait au-dessus de la tête)
BUDGET = {'Tete': 1900, 'Humain': 2900, 'Singlet': 800, 'Pantalon': 1500, 'Rangers': 800, 'Fusil': 1000} if TENUE else {'Tete': 2400, 'Humain': 1500, 'Veste': 1900, 'VesteTorse': 400, 'Pantalon': 1600, 'Rangers': 1000, 'Gilet': 1100, 'Fusil': 1300}
for nom, cible in BUDGET.items():
    o = sc.objects.get(nom)
    if not o: continue
    n = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if n <= cible: continue
    mods = [(m.name, m.show_viewport) for m in o.modifiers]
    for m in o.modifiers: m.show_viewport = False
    # bords ouverts (cou/tête, manches) protégés : sinon les deux pièces s'allègent différemment et s'écartent (fentes)
    bm_ = bmesh.new(); bm_.from_mesh(o.data)
    bord = [v.index for v in bm_.verts if any(e.is_boundary for e in v.link_edges) and (not TENUE or (o.matrix_world @ v.co).z > 1.4 and abs((o.matrix_world @ v.co).x) < 0.13)] if nom in ('Tete', 'Humain') else []; bm_.free()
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
for o in sc.objects:
    if o.type == 'MESH':
        print('  %-12s %6d triangles' % (o.name, sum(len(p.vertices) - 2 for p in o.data.polygons)))

arm.data.pose_position = 'POSE'
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=True, export_animation_mode='ACTIONS',
                          export_morph=False, export_skins=True, export_yup=True, export_apply=False, export_force_sampling=True,
                          export_def_bones=False, export_optimize_animation_size=False)
print('écrit', OUT)
