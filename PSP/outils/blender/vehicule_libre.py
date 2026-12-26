"""MAKILA PSP - véhicules REPRIS de modèles existants (dépôt de dev ou modèles libres), allégés pour la PSP.
  honda   : Honda CB750 du dépôt GTA-BOMA-MAP (honda_cb750_PHONE.glb, la moto de la version APK), 55 700 -> ~4 500 triangles
  jeep    : « soviet military off-road vehicle » (artie31, OpenGameArt, CC0), 4x4 militaire bâché en dur
  pickup  : « UAZ Truck » (ANDREO12 / farcodev, OpenGameArt, CC-BY 4.0), 86 000 -> ~6 500 triangles, + mitrailleuse sur affût
Travail fait ici : allègement pièce par pièce, un seul atlas 256 px (peinture de camouflage délavée, boue par le bas,
chrome à reflet peint, pneus à crampons, vitres à reflet de ciel), ombrage cuit dans les couleurs de sommets (AO + poussière),
roues sur des os (elles tournent dans le clip « Rouler »), avant vers +Z glTF, origine au sol au centre.
  camion : camion_fardc.py repeint avec les roues du 4x4 (entrée = fbx du 4x4)
  mitrailleuse : pièce construite ici (affût, bouclier), dessinée à part pour pouvoir tourner
Usage : python vehicule_libre.py -- honda|jeep|pickup|mitrailleuse entree sortie.glb [camo=fardc|m23] [tris=N] [jeep=fichier.fbx]"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rigide_psp as R
W = 256

# ------------------------------------------------------------------ atlas : moitié gauche = peinture ; droite = 4 x 8 cases de 32 px
CASES = ['chrome', 'metal', 'moteur', 'noir', 'caoutchouc', 'pneu', 'verre', 'phare', 'orange', 'rouge', 'cuir', 'interieur',
         'acier', 'toile', 'jante', 'cadran', 'bois', 'laiton', 'plaque', 'boue', 'olive', 'drapeau']
def rect(nom):
    k = CASES.index(nom); return 128 + (k % 4) * 32, (k // 4) * 32
def lisse(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def cases(img, jante=(92, 98, 66)):
    yy, xx = np.mgrid[0:32, 0:32].astype(np.float32) / 31
    n = lambda e, g: R.bruit(32, 32, e, g)[..., None]
    def mettre(nom, a): x, y = rect(nom); img[y:y + 32, x:x + 32] = np.clip(a, 0, 1)
    def uni(c, g=1, am=0.35, e=4): return np.array(c, np.float32) / 255 * (1 - am / 2 + am * n(e, g))
    # chrome : reflet peint (v = normale vers le haut) : sol brun sombre, ligne d'horizon nette, ciel gris clair
    v = yy[..., None]
    ch = np.where(v < 0.46, np.array((58, 48, 38)) / 255 * (0.55 + 1.2 * v), np.array((150, 152, 150)) / 255 * (0.72 + 0.75 * (v - 0.46)))
    ch = ch * (0.86 + 0.28 * np.abs(np.sin(xx * 9))[..., None] * 0.6)
    mettre('chrome', ch * (0.92 + 0.16 * n(6, 3)))
    mettre('metal', uni((112, 110, 104), 5, 0.45, 5))
    ail = 0.62 + 0.55 * ((np.arange(32) % 5) > 1)[:, None, None]                       # ailettes de refroidissement
    mettre('moteur', uni((104, 100, 92), 6, 0.3) * ail)
    mettre('noir', uni((38, 37, 35), 7)); mettre('caoutchouc', uni((44, 42, 39), 8, 0.3))
    cr = 0.65 + 0.6 * (((xx * 32 + (yy * 32 // 1) * 0.0) % 8) > 3)[..., None]            # crampons
    mettre('pneu', uni((50, 47, 42), 9, 0.3) * cr)
    ciel = np.array((34, 42, 46)) / 255 + (np.array((112, 124, 128)) - np.array((34, 42, 46))) / 255 * lisse(0.25, 1.0, v) * 0.75
    diag = lisse(0.42, 0.5, xx + yy * 0.35 - 0.12)[..., None] * (1 - lisse(0.62, 0.70, xx + yy * 0.35 - 0.12)[..., None])
    mettre('verre', ciel + 0.10 * diag)
    r = np.hypot(xx - 0.5, yy - 0.5)[..., None]
    mettre('phare', np.array((226, 220, 190)) / 255 * (1.0 - 0.75 * r) + 0.05 * n(8, 2))
    mettre('orange', uni((206, 112, 28), 3, 0.15)); mettre('rouge', uni((150, 30, 22), 3, 0.15))
    mettre('cuir', uni((40, 34, 30), 12, 0.4)); mettre('interieur', uni((58, 58, 46), 13, 0.3))
    mettre('acier', uni((74, 74, 74), 14, 0.35)); mettre('toile', uni((104, 98, 70), 15, 0.4, 8))
    mettre('jante', uni(jante, 16, 0.4)); mettre('cadran', uni((70, 72, 74), 17, 0.6, 6))
    mettre('bois', uni((106, 76, 48), 18, 0.5, 10)); mettre('laiton', uni((168, 128, 58), 19, 0.3))
    mettre('plaque', uni((176, 170, 150), 20, 0.25)); mettre('boue', uni((126, 88, 56), 21, 0.4))
    mettre('olive', uni((78, 84, 54), 22, 0.35))
    # drapeau de la RDC : bleu ciel, diagonale rouge bordée de jaune, étoile en haut à la hampe (rangée 0 = bas)
    d = np.abs(yy - xx) / math.sqrt(2); dr = np.broadcast_to(np.array((0, 118, 232)) / 255, (32, 32, 3)).copy()
    dr[d < .19] = np.array((250, 212, 30)) / 255; dr[d < .125] = np.array((206, 16, 33)) / 255
    ang = np.arctan2(yy - .74, xx - .24); ray = np.hypot(yy - .74, xx - .24); pic = np.abs((ang - math.pi / 2 + math.pi / 5) % (2 * math.pi / 5) - math.pi / 5) / (math.pi / 5); dr[ray < .21 * (1 - .55 * pic)] = np.array((250, 212, 30)) / 255
    mettre('drapeau', dr)

CAMO = {   # (fond, taches...) teintes délavées
    'fardc': ((122, 130, 84), (70, 86, 50), (140, 112, 72), (48, 50, 38)),
    'm23': ((112, 106, 78), (66, 70, 48), (128, 96, 62), (46, 44, 36)),
}
def peinture_camo(img, nom, graine):
    """bande de gauche : v = hauteur réelle ; taches larges, délavage, coulures, rouille aux bords, boue en bas"""
    h, w = W, 128; C = [np.array(c, np.float32) / 255 for c in CAMO[nom]]
    p = np.broadcast_to(C[0], (h, w, 3)).copy()
    for k, (c, seuil) in enumerate(zip(C[1:], (0.55, 0.60, 0.66))):
        b = R.bruit(h, w, 4 + k, graine + 11 * k); p = p + (c - p) * lisse(seuil - 0.02, seuil + 0.02, b)[..., None]
    b1, b2, b3 = R.bruit(h, w, 3, graine + 50), R.bruit(h, w, 14, graine + 51), R.bruit(h, w, 48, graine + 52)
    p = p * (0.86 + 0.28 * b2[..., None]); p = p + (np.array((150, 146, 112)) / 255 - p) * (np.clip(b1 - 0.45, 0, 1)[..., None] * 0.5)
    rng = np.random.default_rng(graine); col = np.zeros(w, np.float32)
    for _ in range(26): x = rng.integers(0, w - 1); col[x:x + 2] += rng.uniform(-0.16, 0.10)
    p = p * (1 + col[None, :, None] * b3[..., None])
    rou = lisse(0.70, 0.78, b3) * lisse(0.45, 0.6, b1); p = p + (np.array((96, 66, 46)) / 255 - p) * rou[..., None] * 0.45
    v = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    boue = np.clip(lisse(0.50, 0.16, v + (b2 - 0.5) * 0.45), 0, 1) if False else 1 - lisse(0.10, 0.46, v + (b2 - 0.5) * 0.5)
    p = p + (np.array((138, 110, 78)) / 255 - p) * (boue * (0.40 + 0.5 * b3))[..., None]
    img[:, :128] = np.clip(p, 0, 1)

# ------------------------------------------------------------------ lecture et allègement
def importer(f):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=f) if f.lower().endswith('.fbx') else bpy.ops.import_scene.gltf(filepath=f)
    return [o for o in bpy.context.scene.objects if o.type == 'MESH']

def alleger(me, ratio, planar=0.0):
    """soude puis réduit un maillage (modificateur Decimate évalué)"""
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-4); bmesh.ops.triangulate(bm, faces=bm.faces)
    m2 = me.copy(); bm.to_mesh(m2); bm.free()
    if ratio >= 0.999 or len(m2.polygons) < 30: return m2
    o = bpy.data.objects.new('tmp', m2); bpy.context.scene.collection.objects.link(o)
    md = o.modifiers.new('d', 'DECIMATE'); md.ratio = max(ratio, 12 / len(m2.polygons)); md.use_collapse_triangulate = True
    dg = bpy.context.evaluated_depsgraph_get(); r = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
    bpy.data.objects.remove(o); return r

class Assemblage:
    """triangles avec (case d'atlas ou mode, uv d'origine, os)"""
    def __init__(self): self.v = []; self.n = []; self.z = []; self.uv = []; self.os = []
    def ajouter(self, me, zone_de, os_de, M=Matrix(), angle=40):
        me.transform(M)
        if M.to_3x3().determinant() < 0: me.flip_normals()
        try: me.set_sharp_from_angle(angle=math.radians(angle))
        except Exception: pass
        for p in me.polygons: p.use_smooth = True
        me.calc_loop_triangles(); ul = me.uv_layers.active; cn = me.corner_normals
        for lt in me.loop_triangles:
            mat = me.materials[lt.material_index] if me.materials else None
            z = zone_de(mat.name.split('.')[0] if mat else '')
            if z is None: continue
            if lt.area < 1e-8: continue
            c = sum((me.vertices[i].co for i in lt.vertices), Vector()) / 3
            if callable(z): z = z(c)
            if z is None: continue
            self.v.append([me.vertices[i].co.copy() for i in lt.vertices]); self.n.append([Vector(cn[l].vector) for l in lt.loops])
            self.uv.append([tuple(ul.data[l].uv) if ul else (0.5, 0.5) for l in lt.loops]); self.z.append(z); self.os.append(os_de(c))
    def geo(self, g, os_n, table=None):
        """ajoute un R.Geo (pièces construites ici : mitrailleuse, etc.)"""
        me = bpy.data.meshes.new('g'); g.bm.normal_update()
        zi = [R.ZONES[f[g.zone]] for f in g.bm.faces]; g.bm.to_mesh(me); me.calc_loop_triangles()
        for lt in me.loop_triangles:
            nm = me.polygons[lt.polygon_index].normal
            z = (table or {}).get(zi[lt.polygon_index], ('acier',))
            self.v.append([me.vertices[i].co.copy() for i in lt.vertices]); self.n.append([nm.copy()] * 3); self.uv.append([(0.5, 0.5)] * 3); self.z.append(z); self.os.append(os_n)

def uv_final(z, v, n, uv, h_ref, ech=0.16):
    if z[0] == 'peinture':
        nm = (v[1] - v[0]).cross(v[2] - v[0]); nm.normalize(); r = []
        ax = (1, 0) if abs(nm.x) > abs(nm.y) else (0, 0)
        for p in v:
            if abs(nm.z) > 0.75: a, b = p.y * ech + 0.3, 0.60 + 0.34 * ((p.x * 0.30 + 0.5) % 1.0 if False else min(max(p.x * 0.42 + 0.5, 0), 1))
            else: a, b = (p.y if abs(nm.x) > abs(nm.y) else p.x + 0.37) * ech + 0.3, min(max(p.z / h_ref, 0.01), 0.99)
            r.append([a, b])
        a0 = math.floor(min(q[0] for q in r))
        return [(0.006 + 0.488 * min(max(q[0] - a0, 0), 1), q[1]) for q in r]
    if z[0] == 'reservoir':   # texture de la carrosserie d'origine (haut de la moitié gauche)
        return [(0.004 + 0.492 * min(max(q[0], 0), 1), 0.504 + 0.492 * min(max(q[1], 0), 1)) for q in uv]
    x, y = rect(z[0]); mode = z[1] if len(z) > 1 else 'plat'; r = []
    for p, m, q in zip(v, n, uv):
        if mode == 'chrome': a, b = 0.5 + 0.42 * m.x + 0.05 * m.y, 0.5 + 0.44 * m.z
        elif mode == 'uv': a, b = q
        elif mode == 'haut': a, b = 0.5 + p.x * 0.35 + p.y * 0.12, 0.5 + 0.5 * m.z + (p.z - 1.3) * 0.7
        elif mode == 'roue': a, b = (math.atan2(p.z - z[2][1], p.y - z[2][0]) / (2 * math.pi) * 6) % 1, 0.5 + p.x
        else: a, b = (p.x * 1.7 + p.z * 0.9), (p.y * 1.3 + p.z * 1.1)
        r.append([a, b])
    if mode in ('plat',):
        a0, b0 = math.floor(min(q[0] for q in r)), math.floor(min(q[1] for q in r)); r = [[q[0] - a0, q[1] - b0] for q in r]
    return [((x + 1.5 + 29 * min(max(q[0], 0), 1)) / W, (y + 1.5 + 29 * min(max(q[1], 0), 1)) / W) for q in r]

def drapeau(A, c, axe, l, h, nu=4, nv=3, tour=0):
    """drapeau de la RDC (l x h m) posé sur la tôle : grille projetée depuis l'extérieur le long de « axe » (x+, x-, z+), à 1 cm de la surface"""
    bvh = BVHTree.FromPolygons([tuple(p) for t in A.v for p in t], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(A.v))]); c = Vector(c)
    n = {'x+': Vector((1, 0, 0)), 'x-': Vector((-1, 0, 0)), 'z+': Vector((0, 0, 1))}[axe]; hv = Vector((0, 0, 1)) if axe[0] == 'x' else Vector((0, 1, 0)); du = hv.cross(n)   # du : vers la droite de qui regarde
    def pt(i, j):
        p = c + du * (i / nu - .5) * l + hv * (j / nv - .5) * h; r = bvh.ray_cast(p + n * 1.5, -n, 2.5); return (r[0] if r[0] is not None and abs((r[0] - c).dot(n)) < .35 else p) + n * .012
    G = [[pt(i, j) for j in range(nv + 1)] for i in range(nu + 1)]
    for i in range(nu):
        for j in range(nv):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            for t in ((0, 1, 2), (0, 2, 3)):
                A.v.append([G[q[k][0]][q[k][1]].copy() for k in t]); A.n.append([n.copy()] * 3); A.uv.append([(q[k][0] / nu, q[k][1] / nv) for k in t]); A.z.append(('drapeau', 'uv')); A.os.append(0)

def ombrage(A, h_boue, rayon=0.55, nb=26, force=0.62):
    """AO par sommet (rayons) + teinte de poussière vers le bas"""
    vs = [p for t in A.v for p in t]; bvh = BVHTree.FromPolygons([tuple(p) for p in vs], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(A.v))])
    rng = np.random.default_rng(4); D = rng.normal(size=(nb, 3)); D /= np.linalg.norm(D, axis=1)[:, None]; D = [Vector(d) for d in D]
    cache = {}; out = []
    for t, nn in zip(A.v, A.n):
        r = []
        for p, m in zip(t, nn):
            k = (round(p.x, 2), round(p.y, 2), round(p.z, 2), round(m.x, 1), round(m.y, 1), round(m.z, 1))
            if k not in cache:
                o = p + m * 0.012; occ = 0.0; tot = 0.0
                for d in D:
                    dd = d if d.dot(m) > 0 else -d; c = dd.dot(m); tot += c
                    h = bvh.ray_cast(o, dd, rayon)
                    if h[0] is not None: occ += c * (1 - h[3] / rayon * 0.6)
                    elif dd.z < 0 and o.z / -dd.z < rayon: occ += c * 0.5
                ao = 1 - force * occ / max(tot, 1e-6); b = max(0, min(1, 1 - p.z / h_boue)) * 0.6
                cache[k] = (ao * (1 - 0.02 * b), ao * (1 - 0.16 * b), ao * (1 - 0.34 * b))
            r.append(cache[k])
        out.append(r)
    return out

def finir(A, img, sortie, h_ref, os_noms, tetes, clips, h_boue=0.8):
    col = ombrage(A, h_boue)
    n = len(A.v); me = bpy.data.meshes.new('vehicule')
    me.from_pydata([tuple(p) for t in A.v for p in t], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(n)])
    ul = me.uv_layers.new(name='UVMap'); ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    for i in range(n):
        for k, (q, c) in enumerate(zip(uv_final(A.z[i], A.v[i], A.n[i], A.uv[i], h_ref), col[i])): ul.data[3 * i + k].uv = q; ca.data[3 * i + k].color = (*c, 1)
    for p in me.polygons: p.use_smooth = True
    me.normals_split_custom_set([tuple(m) for t in A.n for m in t]); me.color_attributes.active_color = ca
    im = bpy.data.images.new('atlas', W, W, alpha=False); im.pixels.foreach_set(np.concatenate([img, np.ones((W, W, 1), np.float32)], 2).ravel().astype(np.float32)); im.file_format = 'PNG'; im.pack()
    m = bpy.data.materials.new('vehicule'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; it = m.node_tree.nodes.new('ShaderNodeTexImage'); it.image = im
    m.node_tree.links.new(it.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.8; me.materials.append(m)
    sc = bpy.context.scene
    for o in list(sc.objects): bpy.data.objects.remove(o)
    ob = bpy.data.objects.new('vehicule', me); sc.collection.objects.link(ob)
    ao = R.armature(os_noms, tetes); gr = {o: [] for o in os_noms}
    for i in range(n): gr[os_noms[A.os[i]]] += [3 * i, 3 * i + 1, 3 * i + 2]
    R.lier(ob, ao, gr)
    for pb in ao.pose.bones: pb.rotation_mode = 'QUATERNION'
    for nom, f in clips: f(ao, nom)
    bpy.ops.export_scene.gltf(filepath=sortie, export_format='GLB', export_yup=True, export_animations=True, export_animation_mode='ACTIONS', export_vertex_color='ACTIVE', export_force_sampling=True)
    print('triangles', n, 'écrit', sortie)

def clip_rouler(roues, tours=1.0, images=24, corps=None):
    """roues qui tournent (tours par seconde) ; un tour entier par boucle ; léger tangage de la caisse (os 0) en option"""
    def f(ao, nom):
        ao.animation_data_create(); ao.animation_data.action = None
        for k in range(0, 9):
            fr = 1 + images * k / 8
            for r in roues:
                pb = ao.pose.bones[r]; Mr = pb.bone.matrix_local; h = Mr.to_translation()
                Mw = Matrix.Translation(h) @ Matrix.Rotation(2 * math.pi * tours * k / 8, 4, 'X') @ Matrix.Translation(-h)
                pb.matrix_basis = Mr.inverted() @ Mw @ Mr; q = pb.rotation_quaternion.copy()
                if k and pb.get('q') is not None and sum(a * b for a, b in zip(q, pb['q'])) < 0: q.negate(); pb.rotation_quaternion = q
                pb['q'] = list(pb.rotation_quaternion)
                pb.keyframe_insert('rotation_quaternion', frame=fr); pb.keyframe_insert('location', frame=fr)
        act = ao.animation_data.action; act.name = nom; lineaire(act)
    return f
def lineaire(act):
    try: fcs = act.fcurves
    except AttributeError: fcs = [fc for la in act.layers for s in la.strips for cb in s.channelbags for fc in cb.fcurves]
    for fc in fcs:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
def clip_repos(ao, nom):
    ao.animation_data_create(); ao.animation_data.action = None
    for pb in ao.pose.bones: pb.matrix_basis = Matrix(); pb.keyframe_insert('rotation_quaternion', frame=1); pb.keyframe_insert('location', frame=1)
    ao.animation_data.action.name = nom

def clip_chute(ao, nom, sens=-1):
    """mêmes clés que « Chute » de moto_m23.py : la moto se couche avec le pilote (dessiné à part)"""
    ao.animation_data_create(); ao.animation_data.action = None; pb = ao.pose.bones['Moto']; Mr = pb.bone.matrix_local
    for f, r, z in ((1, 0, 0), (6, 6, 0), (12, 30, .03), (17, 68, .13), (20, 84, .24), (23, 78, .21), (27, 82, .23), (37, 82, .23)):
        pb.matrix_basis = Mr.inverted() @ Matrix.Translation((0, 0, z)) @ Matrix.Rotation(math.radians(r * sens), 4, 'Y') @ Mr
        pb.keyframe_insert('location', frame=f); pb.keyframe_insert('rotation_quaternion', frame=f)
    for r in ('RoueAv', 'RoueAr'): ao.pose.bones[r].matrix_basis = Matrix(); ao.pose.bones[r].keyframe_insert('rotation_quaternion', frame=1)
    ao.animation_data.action.name = nom

def boite(objs):
    P = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    return Vector([min(p[k] for p in P) for k in range(3)]), Vector([max(p[k] for p in P) for k in range(3)])

# ------------------------------------------------------------------ les trois véhicules
def honda(f, cible):
    objs = importer(f); mn, mx = boite(objs)
    e = 2.10 / (mx.y - mn.y); T = Matrix.Scale(e, 4) @ Matrix.Translation(-Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z)))
    CH = ('chrome', 'chrome')
    Z = {'0CarrozzeriaLP': ('reservoir',), 'Gomma': ('caoutchouc',), '0Pneumatici': ('pneu', 'roue'), 'Cerchi': CH, 'CromMed': CH, 'CromeVarie': CH,
         'Manubrio': CH, 'raggi': ('metal',), 'terminali': CH, '0FregioCromato': CH, 'CarterHonda': ('metal',), 'CarterTestata': ('moteur',), 'engine': ('moteur',),
         'steel': ('metal',), 'Specchio': ('verre',), 'Tachimetri': ('cadran',), 'cruscotto': ('noir',), 'Fanale': ('phare', 'uv'), 'VetroClear': None, 'Frecce': ('orange',), 'stop': ('rouge',),
         'tela': ('cuir',), 'PlasticaBianca': ('plaque',), '0minuteria': ('metal',), '0BulloniBig': ('acier',), 'catena': ('acier',), 'Pedale': ('caoutchouc',)}
    # budget par matériau : les petites pièces cachées (boulons, chaîne, fils) sont réduites plus fort que la silhouette
    fort = {'catena': 0.02, '0minuteria': 0.05, '0BulloniBig': 0.03, 'steel': 0.05, 'raggi': 0.5, 'Gomma': 0.12, 'PlasticaNera': 0.12, 'CromeVarie': 0.13, 'frame': 0.13,
            '0Pneumatici': 0.75, 'Cerchi': 0.35, '0CarrozzeriaLP': 0.75, 'tela': 0.6, 'CromMed': 0.2, 'CarterTestata': 0.2, 'CarterHonda': 0.3, 'Manubrio': 0.18, 'engine': 0.2, 'aria': 0.0}
    k = cible / 4500.0; A = Assemblage(); centres = {}
    for o in objs:
        n = 'RoueAv' if 'Avant' in o.name or 'Front' in o.name else 'RoueAr' if 'Arri' in o.name or 'Rear' in o.name else 'Moto'
        if n != 'Moto': a, b = boite([o]); centres[n] = T @ ((a + b) / 2)
        me0 = o.data.copy(); me0.transform(T @ o.matrix_world)
        if o.matrix_world.to_3x3().determinant() < 0: me0.flip_normals()
        for i, mat in enumerate(o.data.materials):
            nom = mat.name.split('.')[0] if mat else ''
            z = Z.get(nom, ('noir',)); r = fort.get(nom, 0.25)
            if z is None or r <= 0: continue
            if cible < 1500:   # version de loin : la silhouette seulement
                if nom in ('catena', '0minuteria', '0BulloniBig', 'steel', 'Pedale', 'raggi', 'Gomma', 'CromeVarie', '0FregioCromato', 'cruscotto', 'Tachimetri'): continue
                r = min(r, 0.4) if nom != '0Pneumatici' else 0.9
            if z[0] == 'pneu': z = ('pneu', 'roue', (centres[n].y, centres[n].z)) if n != 'Moto' else ('caoutchouc',)
            bm = bmesh.new(); bm.from_mesh(me0); bmesh.ops.delete(bm, geom=[q for q in bm.faces if q.material_index != i], context='FACES'); mi = bpy.data.meshes.new('p'); bm.to_mesh(mi); bm.free()
            if not mi.polygons: continue
            mi = alleger(mi, min(1, r * k)); os_n = {'Moto': 0, 'RoueAv': 1, 'RoueAr': 2}[n]
            A.ajouter(mi, lambda _n, z=z: z, lambda c, q=os_n: q)
    img = np.zeros((W, W, 3), np.float32); cases(img)
    src = next(m for o in objs for m in o.data.materials if m and m.name.startswith('0CarrozzeriaLP')); ti = next(x.image for x in src.node_tree.nodes if x.type == 'TEX_IMAGE'); w0, h0 = ti.size
    px = np.array(ti.pixels[:], np.float32).reshape(h0, w0, 4)[..., :3]; px = px[:h0 // 128 * 128, :w0 // 128 * 128].reshape(128, h0 // 128, 128, w0 // 128, 3).mean((1, 3))
    bn = R.bruit(128, 128, 5, 3)[..., None]; bf = R.bruit(128, 128, 30, 4)[..., None]   # bleu d'origine éclairci (petit écran), griffé et poussiéreux
    px = np.clip(px * 1.45 + 0.03, 0, 1) * (0.85 + 0.3 * bf); px = px + (np.array((140, 106, 72)) / 255 - px) * np.clip((bn - 0.52) * 2.4, 0, 0.55)
    img[128:, :128] = px
    return A, img, ('Moto', 'RoueAv', 'RoueAr'), [(0, 0, 0), tuple(centres['RoueAv']), tuple(centres['RoueAr'])], [('Repos', clip_repos), ('Rouler', clip_rouler(('RoueAv', 'RoueAr'))), ('Chute', clip_chute)], 1.2

def jeep(f, camo):
    objs = importer(f); mn, mx = boite(objs); e = 4.05 / (mx.y - mn.y)
    T = Matrix.Scale(e, 4) @ Matrix.Translation(-Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z)))
    A = Assemblage(); tetes = [(0, 0, 0)]; noms = ['Racine']
    for o in objs:
        me = alleger(o.data, 1); M = T @ o.matrix_world; me.transform(M)
        if M.to_3x3().determinant() < 0: me.flip_normals()
        if 'wheel' in o.name:
            a, b = boite([o]); c = T @ ((a + b) / 2); tetes.append(tuple(c)); noms.append('Roue%d' % len(noms)); k = len(noms) - 1
            Z = lambda n, c=c: ('pneu', 'roue', (c.y, c.z)) if 'rubber' in n else ('jante',)
        else:
            k = 0; Z = lambda n: ('peinture',) if 'paint' in n else ('orange',) if 'orange' in n else ('rouge',) if 'red' in n else ('phare',) if 'yellow' in n else ('verre', 'haut') if 'mirror' in n else ('noir',)
        A.ajouter(me, Z, lambda _c, k=k: k, angle=35)
    # vitres : le modèle d'origine a des ouvertures vides -> on les ferme par des plaques sombres à reflet
    return A, camo, noms, tetes, 1.95

def roue_jeep(f_jeep, rayon):
    """la roue tout-terrain du 4x4 (CC0), remise à l'origine au rayon voulu : remplace les roues à 50 000 triangles du pick-up"""
    objs = importer(f_jeep); o = next(o for o in objs if o.name == 'soviet offroad wheel'); a, b = boite([o])
    me = alleger(o.data, 1); me.transform(Matrix.Scale(2 * rayon / (b.z - a.z), 4) @ Matrix.Translation(-(a + b) / 2) @ o.matrix_world); return me

def pickup(f, f_jeep, cible):
    """pick-up des combattants : carrosserie UAZ, roues du 4x4, arceau, caisse de munitions, bidon et sacs sur le plateau"""
    rme = roue_jeep(f_jeep, 0.40); rz = [('pneu' if 'rubber' in (m.name if m else '') else 'jante') for m in rme.materials]
    V = [v.co.copy() for v in rme.vertices]; F = [(tuple(p.vertices), p.material_index) for p in rme.polygons]
    objs = importer(f); mn, mx = boite(objs); e = 4.45 / (mx.y - mn.y)
    T = Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Scale(e, 4) @ Matrix.Translation(-Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z)))
    k = cible / 6500; plan = {'detali': (('peinture',), 0.42), 'glass': ((lambda c: ('phare',) if c.y < -1.75 and c.z < 1.05 else ('verre', 'haut')), 1), 'hrom': (('acier',), 0.22), 'plastik': (('noir',), 0.35), 'Default_Material': (('phare',), 0.5), 'N': (('acier',), 1), 'New_Material': (('noir',), 1), '2': (('noir',), 0.4)}
    A = Assemblage(); noms = ['Racine']; tetes = [(0, 0, 0)]
    for o in objs:
        nom = o.data.materials[0].name if o.data.materials else ''
        if nom not in plan: continue
        z, r = plan[nom]; me0 = o.data.copy(); M = T @ o.matrix_world; me0.transform(M)
        if M.to_3x3().determinant() < 0: me0.flip_normals()
        A.ajouter(alleger(me0, min(1, r * k)), lambda _n, z=z: z, lambda _c: 0, angle=38)
    for y in (-1.065, 1.065):
        for sg in (-1, 1):
            c = Vector((sg * 0.80, y, 0.40)); me = bpy.data.meshes.new('r'); q = Matrix.Rotation(0 if sg > 0 else math.pi, 3, 'Z')
            me.from_pydata([tuple(q @ v + c) for v in V], [], [f0 for f0, _ in F])
            for z in rz: me.materials.append(bpy.data.materials.new(z))
            for p, (_f, mi) in zip(me.polygons, F): p.material_index = mi
            tetes.append(tuple(c)); noms.append('Roue%d' % len(noms)); n = len(noms) - 1
            A.ajouter(me, lambda nm, c=c: ('pneu', 'roue', (c.y, c.z)) if nm.startswith('pneu') else ('jante',), lambda _c, n=n: n, angle=35)
    return A, noms, tetes

def mitrailleuse():
    """mitrailleuse lourde sur affût (origine : pivot au plancher, avant +X puis tourné) ; bouclier, caisse à munitions, poignées"""
    g = R.Geo(); H = 1.12
    g.cylindre((0, 0, 0.03), (0, 0, 1), 0.26, 0.05, 10, 'olive_sombre'); g.cylindre((0, 0, 0.52), (0, 0, 1), 0.055, 0.98, 8, 'olive_sombre')
    for t in range(3):
        a = 2 * math.pi * t / 3 + 0.5; d = Vector((math.cos(a), math.sin(a), 0)); p0, p1 = d * 0.24 + Vector((0, 0, 0.05)), Vector((0, 0, 0.55)); g.cylindre((p0 + p1) / 2, p1 - p0, 0.022, (p1 - p0).length, 6, 'olive_sombre')
    g.boite((0.02, 0, H - 0.09), 0.09, 0.07, 0.05, 'acier')                          # berceau
    g.boite((-0.05, 0, H + 0.02), 0.36, 0.055, 0.065, 'acier'); g.boite((-0.10, 0, H + 0.095), 0.20, 0.05, 0.015, 'noir')   # boîte de culasse, couvercle
    g.cylindre((0.62, 0, H + 0.03), (1, 0, 0), 0.034, 0.66, 8, 'noir')                # manchon à ailettes
    for t in range(9): g.cylindre((0.36 + t * 0.055, 0, H + 0.03), (1, 0, 0), 0.044, 0.016, 8, 'acier')
    g.cylindre((1.12, 0, H + 0.03), (1, 0, 0), 0.019, 0.42, 6, 'noir'); g.cylindre((1.36, 0, H + 0.03), (1, 0, 0), 0.036, 0.10, 8, 'noir')   # canon, frein de bouche
    g.cylindre((0.55, 0, H - 0.03), (1, 0, 0), 0.016, 0.50, 6, 'noir')               # tube des gaz
    g.boite((0.02, 0.17, H - 0.05), 0.13, 0.075, 0.12, 'olive_sombre'); g.boite((0.02, 0.08, H + 0.06), 0.04, 0.05, 0.012, 'jaune')   # caisse, bande
    for s in (-1, 1):
        g.cylindre((-0.46, s * 0.075, H + 0.02), (0, 0, 1), 0.017, 0.15, 6, 'noir'); g.boite((-0.42, s * 0.075, H + 0.085), 0.05, 0.012, 0.012, 'acier')
        r = Matrix.Rotation(s * 0.32, 3, 'Z'); g.boite((0.30, s * 0.235, H + 0.06), 0.008, 0.17, 0.24, 'olive_sombre', r)   # bouclier en deux volets
    g.boite((0.24, 0, H + 0.13), 0.006, 0.02, 0.05, 'acier')
    g.transformer(Matrix.Rotation(-math.pi / 2, 4, 'Z')); return g
def camion(f_jeep):
    """camion 6x6 de camion_fardc.py (même gabarit, même plateau) repeint : camouflage continu, poussière, ombres cuites, vraies roues crantées qui tournent"""
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'camion_fardc.py')).read().split('R.uv_auto(')[0]; av = sys.argv
    sys.argv = ['camion_fardc.py', '--', os.devnull]; ns = {'__file__': os.path.abspath(__file__), '__name__': 'camion'}; exec(compile(src, 'camion_fardc.py', 'exec'), ns); sys.argv = av
    g = ns['g']; axes = (2.55, -1.30, -2.50); rme = roue_jeep(f_jeep, 0.55)
    # retirer les anciennes roues (cylindres) avant de poser celles du 4x4
    import bmesh as bmm
    vieux = [q for q in g.bm.faces if any((v := q.calc_center_median()) and math.hypot(v.x - x, v.z - 0.55) < 0.60 and 0.76 < abs(v.y) < 1.27 and all(math.hypot(p.co.x - x, p.co.z - 0.55) < 0.62 for p in q.verts) for x in axes)]
    bmm.ops.delete(g.bm, geom=vieux, context='FACES'); g.transformer(Matrix.Rotation(-math.pi / 2, 4, 'Z'))
    A = Assemblage(); A.geo(g, 0, {**{k: (v,) for k, v in TABLE.items()}, 'peinture': ('peinture',), 'verre': ('verre', 'haut'), 'phare': ('phare',), 'feu': ('rouge',), 'jaune': ('orange',)})
    noms = ['Racine']; tetes = [(0, 0, 0)]; V = [v.co.copy() for v in rme.vertices]; F = [(tuple(p.vertices), p.material_index) for p in rme.polygons]
    for x in axes:
        for sg in (-1, 1):
            c = Vector((sg * 1.02, -x, 0.55)); me = bpy.data.meshes.new('r'); q = Matrix.Rotation(0 if sg > 0 else math.pi, 3, 'Z')
            me.from_pydata([tuple(q @ v + c) for v in V], [], [f0 for f0, _ in F])
            for m in rme.materials: me.materials.append(m)
            for p, (_f, mi) in zip(me.polygons, F): p.material_index = mi
            n = len(noms); noms.append('Roue%d' % n); tetes.append(tuple(c))
            A.ajouter(me, lambda nm, c=c: ('pneu', 'roue', (c.y, c.z)) if 'rubber' in nm else ('jante',), lambda _c, n=n: n, angle=35)
    return A, noms, tetes

def helico():
    """hélicoptère de transport armé des FARDC, construit ici (aucun modèle repris) : soute à deux portes ouvertes, bancs, paniers à roquettes, rotors sur des os.
    Avant +X, origine au sol au centre ; plancher à 0,80 m, portes de x = -0,9 à 1,3"""
    g = R.Geo(); S = [(5.0, .28, .95, 1.35), (4.62, .72, .74, 1.78), (3.9, .98, .62, 2.25), (3.05, 1.10, .55, 2.62), (2.4, 1.15, .55, 2.75), (1.3, 1.15, .55, 2.75), (-.9, 1.15, .55, 2.75), (-1.5, 1.15, .55, 2.75), (-2.6, .84, .92, 2.68), (-3.5, .46, 1.50, 2.52), (-5.2, .32, 1.76, 2.44), (-7.1, .20, 2.0, 2.40)]
    def anneau(x, w, b, t): h = t - b; q = [(.55 * w, b), (w, b + .11 * h), (w, b + .5 * h), (w, b + .86 * h), (.58 * w, t)]; return [(x, y, z) for y, z in q] + [(x, -y, z) for y, z in q[::-1]]
    An = [anneau(*s) for s in S]
    for i in range(len(S) - 1):
        for k in range(10):
            k2 = (k + 1) % 10; cote = k if k < 5 else 8 - k
            if i == 5 and cote in (1, 2): continue                                    # les deux portes
            z = 'verre' if (i in (1, 2) and cote in (2, 3)) or (i == 3 and cote == 2) or (i == 1 and k == 4) else 'peinture'
            p = [An[i][k], An[i][k2], An[i + 1][k2], An[i + 1][k]]; m = Vector(sum((Vector(q) for q in p), Vector()) / 4); g.face(p, z, normale=Vector((.15 if i < 4 else 0, m.y, m.z - (S[i][2] + S[i][3]) / 2)))
    g.face(An[0], 'peinture', normale=Vector((1, 0, 0))); g.face(An[-1][::-1], 'peinture', normale=Vector((-1, 0, 0)))
    # soute vue de l'intérieur : plancher, plafond, cloisons, montants de porte, bancs
    g.boite((.45, 0, .765), 1.95, 1.12, .035, 'acier'); g.boite((.45, 0, 2.47), 1.95, 1.05, .03, 'toile'); g.boite((-1.47, 0, 1.6), .03, 1.1, .85, 'toile'); g.boite((2.36, 0, 1.6), .03, 1.1, .85, 'toile')
    for s in (-1, 1):
        for x in (-.94, 1.34): g.boite((x, s * 1.11, 1.62), .05, .05, .84, 'olive_sombre')
        g.boite((-1.2, s * 1.10, 1.62), .25, .02, .84, 'toile'); g.boite((1.85, s * 1.10, 1.62), .48, .02, .84, 'toile'); g.boite((.2, s * 1.11, 2.42), 1.1, .05, .05, 'olive_sombre')
    g.boite((2.05, 0, 1.12), .22, .9, .03, 'toile'); g.boite((-1.2, 0, 1.12), .22, .9, .03, 'toile')
    # turbines, mât, ailerons à roquettes, train, empennage
    g.boite((.1, 0, 2.95), 1.5, .52, .24, 'peinture'); g.boite((-1.7, 0, 2.86), .45, .40, .16, 'peinture')
    for s in (-1, 1):
        g.cylindre((.5, s * .46, 3.0), (1, 0, 0), .27, 2.3, 8, 'peinture', zone_bouts='noir'); g.cylindre((-.95, s * .62, 3.02), (-1, s * .5, 0), .17, .5, 8, 'noir')
        g.boite((-1.75, s * 1.55, 1.42), .32, .62, .045, 'peinture')
        g.cylindre((-1.65, s * 1.85, 1.18), (1, 0, 0), .20, 1.35, 8, 'olive_sombre', zone_bouts='noir'); g.boite((-1.75, s * 1.85, 1.36), .1, .03, .06, 'acier')
        g.cylindre((-1.0, s * 1.22, .30), (0, 1, 0), .30, .18, 10, 'caoutchouc'); g.cylindre((-1.0, s * 1.05, .52), (0, s * .5, -.6), .045, .55, 6, 'acier')
        g.boite((-6.55, s * .62, 2.24), .30, .55, .03, 'peinture')
    g.cylindre((3.7, 0, .24), (0, 1, 0), .24, .26, 10, 'caoutchouc'); g.cylindre((3.7, 0, .5), (0, 0, 1), .045, .4, 6, 'acier')
    g.prisme([(-6.4, 2.35), (-7.1, 2.3), (-7.75, 3.65), (-7.25, 3.65)], -.07, .07, 'peinture'); g.cylindre((.2, 0, 3.32), (0, 0, 1), .10, .36, 8, 'acier')
    r = R.Geo(); r.cylindre((.2, 0, 3.5), (0, 0, 1), .22, .16, 8, 'acier')
    for k in range(5):
        a = 2 * math.pi * k / 5; M = Matrix.Rotation(a, 3, 'Z'); r.boite(Vector((.2, 0, 3.53)) + M @ Vector((2.75, 0, 0)), 2.6, .16, .018, 'noir', M); r.boite(Vector((.2, 0, 3.535)) + M @ Vector((5.15, 0, 0)), .2, .161, .02, 'jaune', M)
    q = R.Geo(); C = Vector((-7.45, .22, 3.45)); q.cylindre(C, (0, 1, 0), .09, .2, 6, 'acier')
    for k in range(3): M = Matrix.Rotation(2 * math.pi * k / 3, 3, 'Y'); q.boite(C + Vector((0, .06, 0)) + M @ Vector((.52, 0, 0)), .5, .015, .09, 'noir', M)
    A = Assemblage(); T = {**{k: (v,) for k, v in TABLE.items()}, 'peinture': ('peinture',), 'verre': ('verre', 'haut')}; tour = Matrix.Rotation(-math.pi / 2, 4, 'Z')
    for n, o in enumerate((g, r, q)): o.transformer(tour); A.geo(o, n, T)
    for s in ('x+', 'x-'): x = 1 if s == 'x+' else -1; drapeau(A, (x * 1.15, -1.86, 1.55), s, .84, .58); drapeau(A, (x * .5, 3.4, 2.05), s, 1.0, .62)
    return A, ['Racine', 'Rotor', 'RotorAr'], [(0, 0, 0), tuple(tour @ Vector((.2, 0, 3.5))), tuple(tour @ C)]
def clip_voler(ao, nom):
    """rotor principal : 2 tours par seconde ; rotor arrière : 4 (une boucle = un tour du grand rotor)"""
    ao.animation_data_create(); ao.animation_data.action = None
    for k in range(0, 13):
        for r, axe, t in (('Rotor', 'Z', 1), ('RotorAr', 'X', 2)):
            pb = ao.pose.bones[r]; Mr = pb.bone.matrix_local; h = Mr.to_translation(); pb.matrix_basis = Mr.inverted() @ Matrix.Translation(h) @ Matrix.Rotation(2 * math.pi * t * k / 12, 4, axe) @ Matrix.Translation(-h) @ Mr; q = pb.rotation_quaternion.copy()
            if k and sum(a * b for a, b in zip(q, pb['q'])) < 0: q.negate(); pb.rotation_quaternion = q
            pb['q'] = list(pb.rotation_quaternion); pb.keyframe_insert('rotation_quaternion', frame=1 + k); pb.keyframe_insert('location', frame=1 + k)
    ao.animation_data.action.name = nom; lineaire(ao.animation_data.action)

TABLE = {'acier': 'acier', 'noir': 'noir', 'olive_sombre': 'olive', 'jaune': 'laiton', 'bois': 'bois', 'toile': 'toile', 'rouille': 'boue', 'caoutchouc': 'caoutchouc'}

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; quoi, f, out = a[:3]; opt = dict(x.split('=') for x in a[3:])
    if quoi == 'honda':
        A, img, noms, tetes, clips, h = honda(f, int(opt.get('tris', 4500))); finir(A, img, out, h, noms, tetes, clips, 0.6)
    if quoi == 'jeep':
        A, camo, noms, tetes, h = jeep(f, opt.get('camo', 'fardc')); img = np.zeros((W, W, 3), np.float32); cases(img, (84, 90, 60)); peinture_camo(img, camo, 7)
        if opt.get('logo'):
            for q in opt['logo'].split(';'): v = q.split(','); drapeau(A, [float(x) for x in v[1:4]], v[0], float(v[4]), float(v[5]))
        finir(A, img, out, h, noms, tetes, [('Repos', clip_repos), ('Rouler', clip_rouler(noms[1:]))])
    if quoi == 'pickup':
        A, noms, tetes = pickup(f, opt['jeep'], int(opt.get('tris', 6500))); img = np.zeros((W, W, 3), np.float32); cases(img, (150, 140, 118)); peinture_camo(img, opt.get('camo', 'm23'), 23)
        vus = set(); garde = []   # tôles doublées (deux faces au même endroit) et fond de benne : une seule couche, le plancher de planches prend le relais
        for i, t in enumerate(A.v):
            c = (t[0] + t[1] + t[2]) / 3; nf = (t[1] - t[0]).cross(t[2] - t[0]); cle = tuple(round(v * 250) for v in c); plat = nf.length > 1e-9 and abs(nf.z) / nf.length > 0.9
            if abs(c.x) < 0.9 and -0.55 < c.y < 2.1 and 0.5 < c.z < 1.1 and plat and nf.length > 1 and A.z[i] == ('peinture',): continue
            if cle in vus: continue
            vus.add(cle); garde.append(i)
        for l in (A.v, A.n, A.z, A.uv, A.os): l[:] = [l[i] for i in garde]
        g = R.Geo(); Y = float(opt.get('plancher', 1.05))   # plancher de planches, cloison de cabine et chargement du plateau
        for k in range(7): g.boite((-0.98, -0.60 + k * 0.20, Y - 0.02 + 0.004 * (k % 2)), 1.10, 0.096, 0.02, 'bois')
        for x, y, h in ((-1.62, 0.52, 0.16), (-1.55, -0.50, 0.13)): g.boite((x, y, Y + h), 0.24, 0.17, h, 'bois')
        g.cylindre((-1.75, 0.02, Y + 0.20), (0, 0, 1), 0.13, 0.40, 8, 'olive_sombre'); g.transformer(Matrix.Rotation(-math.pi / 2, 4, 'Z')); A.geo(g, 0, {k: (v,) for k, v in TABLE.items()})
        if opt.get('logo'):   # drapeaux de la RDC : axe,x,y,z,largeur,hauteur ; séparés par « ; »
            for q in opt['logo'].split(';'): v = q.split(','); drapeau(A, [float(x) for x in v[1:4]], v[0], float(v[4]), float(v[5]))
        finir(A, img, out, 1.95, noms, tetes, [('Repos', clip_repos), ('Rouler', clip_rouler(noms[1:]))])
    if quoi == 'mitrailleuse':
        bpy.ops.wm.read_factory_settings(use_empty=True); A = Assemblage(); A.geo(mitrailleuse(), 0, {k: (v,) for k, v in TABLE.items()}); img = np.zeros((W, W, 3), np.float32); cases(img)
        finir(A, img, out, 1.5, ['Racine'], [(0, 0, 0)], [('Repos', clip_repos)], 0.1)
    if quoi == 'camion':
        A, noms, tetes = camion(f); img = np.zeros((W, W, 3), np.float32); cases(img, (84, 90, 60)); peinture_camo(img, opt.get('camo', 'fardc'), 41)
        if opt.get('logo'):
            for q in opt['logo'].split(';'): v = q.split(','); drapeau(A, [float(x) for x in v[1:4]], v[0], float(v[4]), float(v[5]))
        finir(A, img, out, 2.6, noms, tetes, [('Repos', clip_repos), ('Rouler', clip_rouler(noms[1:]))], 1.1)
    if quoi == 'helico':
        bpy.ops.wm.read_factory_settings(use_empty=True); A, noms, tetes = helico(); img = np.zeros((W, W, 3), np.float32); cases(img, (84, 90, 60)); peinture_camo(img, 'fardc', 63)
        finir(A, img, out, 3.3, noms, tetes, [('Repos', clip_repos), ('Voler', clip_voler)], .5)
