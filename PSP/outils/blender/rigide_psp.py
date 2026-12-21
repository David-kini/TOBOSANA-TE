"""MAKILA PSP - missions « Kivunda 2012 » : boîte à outils des OBJETS RIGIDES (char, tourelle, camion) pour Blender (bpy 5.0).

Le format MKM du jeu ne connaît que les personnages animés : un objet rigide y devient un « personnage » à un os.
  - Geo : construction bmesh par primitives (boîte, cylindre, prisme extrudé, disque, boucle de chenille),
    chaque face porte une ZONE de l'atlas de texture (peinture, chenille, caoutchouc, noir, bois…) et dit si elle est lisse.
  - atlas() : petite texture 256 px (128 px sur PSP) peinte en numpy : peinture olive délavée avec poussière en bas
    (la coordonnée v suit la hauteur réelle de la face), maillons de chenille, pastilles de couleurs unies.
  - exporter() : une armature à 1 os « Racine », tous les sommets liés à 100 %, une action « Repos » d'1 image,
    export glb (avant = -Y Blender = +Z glTF, haut = +Y glTF). Le glb se convertit ensuite avec
    glb_vers_psp.py --clips Repos --tex-psp 128.
Toutes les faces des solides sont orientées vers l'extérieur (la PSP écarte les faces de dos) ; une face isolée
est orientée selon la normale qu'on lui donne. Modélisation : avant = +X, largeur = Y, haut = Z (tourné à l'export)."""
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix

# pastilles de couleur unie : colonne (0-1), rangée (0-7) dans la bande droite de l'atlas (u 0,75-1)
PASTILLES = {'caoutchouc': (0, 0), 'noir': (1, 0), 'bois': (0, 1), 'acier': (1, 1), 'verre': (0, 2), 'rouille': (1, 2),
             'feu': (0, 3), 'olive_sombre': (1, 3), 'toile': (0, 4), 'phare': (1, 4), 'sable': (0, 5), 'interieur': (1, 5),
             'acier_clair': (0, 6), 'cuir': (1, 6), 'kaki': (0, 7), 'jaune': (1, 7)}
ZONES = ['peinture', 'chenille'] + list(PASTILLES)
ZI = {z: i for i, z in enumerate(ZONES)}


class Geo:
    def __init__(self):
        self.bm = bmesh.new()
        self.zone = self.bm.faces.layers.int.new('zone')
        self.fix = self.bm.faces.layers.int.new('fix')   # n° (+1) des UV imposés (chenille) dans self.uvfix
        self.uvfix = []

    def face(self, pts, zone, lisse=False, normale=None):
        vs = [self.bm.verts.new(Vector(p)) for p in pts]
        f = self.bm.faces.new(vs)
        f[self.zone] = ZI[zone]; f.smooth = lisse
        f.normal_update()
        if normale is not None and f.normal.dot(Vector(normale)) < 0:
            f.normal_flip()
        return f

    def _solide(self, faces):
        bmesh.ops.recalc_face_normals(self.bm, faces=faces)
        return faces

    def boite(self, c, dx, dy, dz, zone, rot=None, lisse=False):
        c = Vector(c); vs = []
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    v = Vector((sx * dx, sy * dy, sz * dz))
                    if rot is not None: v = rot @ v
                    vs.append(c + v)
        fs = []
        for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            pts = [vs[i] for i in q]
            ctr = sum(pts, Vector()) / 4
            fs.append(self.face(pts, zone, lisse, normale=ctr - c))
        return fs

    def cylindre(self, c, axe, r, l, seg, zone, r2=None, bouts=True, zone_bouts=None, lisse=True, phase=0.0):
        """cylindre (ou tronc de cône si r2) d'axe donné ; bouts fermés par des polygones plats"""
        c = Vector(c); axe = Vector(axe).normalized(); u = axe.orthogonal().normalized(); v = axe.cross(u)
        r2 = r if r2 is None else r2
        ang = [phase + 2 * math.pi * k / seg for k in range(seg)]
        a0 = [c - axe * l / 2 + (u * math.cos(t) + v * math.sin(t)) * r for t in ang]
        a1 = [c + axe * l / 2 + (u * math.cos(t) + v * math.sin(t)) * r2 for t in ang]
        fs = []
        for k in range(seg):
            k2 = (k + 1) % seg
            mid = (a0[k] + a0[k2] + a1[k] + a1[k2]) / 4
            ctr_ax = c + axe * (mid - c).dot(axe)
            fs.append(self.face((a0[k], a0[k2], a1[k2], a1[k]), zone, lisse, normale=mid - ctr_ax))
        if bouts:
            zb = zone_bouts or zone
            fs.append(self.face(a0, zb, False, normale=-axe)); fs.append(self.face(a1, zb, False, normale=axe))
        return fs

    def disque(self, c, axe, r, seg, zone, phase=0.0):
        c = Vector(c); axe = Vector(axe).normalized(); u = axe.orthogonal().normalized(); v = axe.cross(u)
        return self.face([c + (u * math.cos(phase + 2 * math.pi * k / seg) + v * math.sin(phase + 2 * math.pi * k / seg)) * r for k in range(seg)], zone, normale=axe)

    def prisme(self, prof, y0, y1, zone, zone_flancs=None, lisse=False):
        """profil (x, z) CONVEXE ou non, extrudé de y0 à y1 ; flancs plats (y = cte) éventuellement d'une autre zone"""
        n = len(prof); fs = []
        if y0 > y1: y0, y1 = y1, y0
        g = [Vector((x, y0, z)) for x, z in prof]; d = [Vector((x, y1, z)) for x, z in prof]
        cx = sum(p[0] for p in prof) / n; cz = sum(p[1] for p in prof) / n
        for k in range(n):
            k2 = (k + 1) % n
            mid = (g[k] + g[k2]) / 2
            # normale extérieure du côté k du profil (sens du profil indifférent : comparée au centre)
            t = g[k2] - g[k]; nrm = Vector((t.z, 0, -t.x))
            if nrm.dot(Vector((mid.x - cx, 0, mid.z - cz))) < 0: nrm = -nrm
            fs.append(self.face((g[k], g[k2], d[k2], d[k]), zone, lisse, normale=nrm))
        zf = zone_flancs or zone
        fs.append(self.face(g, zf, normale=(0, -1, 0))); fs.append(self.face(d, zf, normale=(0, 1, 0)))
        return fs

    def chenille(self, boucle, y0, y1, ep, maillons_par_seg=2):
        """bande de chenille : boucle (x, z) parcourue dans le sens horaire vu de +Y ; section rectangulaire d'épaisseur ep.
        UV imposés : la zone « chenille » de l'atlas montre 4 maillons sur toute sa hauteur."""
        n = len(boucle)
        P = [Vector((x, 0, z)) for x, z in boucle]
        cx = sum(p.x for p in P) / n; cz = sum(p.z for p in P) / n
        # normales extérieures de la boucle (sommets)
        nout = []
        for k in range(n):
            t = (P[(k + 1) % n] - P[k - 1]); nn = Vector((t.z, 0, -t.x)).normalized()
            if nn.dot(Vector((P[k].x - cx, 0, P[k].z - cz))) < 0: nn = -nn
            nout.append(nn)
        ext = [P[k] for k in range(n)]; inn = [P[k] - nout[k] * ep for k in range(n)]
        for k in range(n):
            k2 = (k + 1) % n
            v0 = 0.02 + 0.48 * (k % 2); v1 = v0 + 0.46
            for (A, B, nrm_s, uv) in ((ext, ext, 1, (0.53, 0.72)), (inn, inn, -1, (0.53, 0.72))):
                pts = (A[k] + Vector((0, y0, 0)), A[k2] + Vector((0, y0, 0)), A[k2] + Vector((0, y1, 0)), A[k] + Vector((0, y1, 0)))
                f = self.face(pts, 'chenille', normale=(nout[k] + nout[k2]) * nrm_s)
                self._uv_quad(f, pts, uv, (v0, v1))
            for (yy, sgn) in ((y0, -1), (y1, 1)):   # flancs de la bande
                pts = (ext[k] + Vector((0, yy, 0)), ext[k2] + Vector((0, yy, 0)), inn[k2] + Vector((0, yy, 0)), inn[k] + Vector((0, yy, 0)))
                f = self.face(pts, 'chenille', normale=(0, sgn, 0))
                self._uv_quad(f, pts, (0.53, 0.56), (v0, v1))

    def _uv_quad(self, f, pts, ur, vr):
        # pts dans l'ordre (a0 b0 b1 a1) : a -> b = sens de la boucle (v), 0 -> 1 = largeur (u)
        cible = {tuple(round(c, 5) for c in pts[0]): (ur[0], vr[0]), tuple(round(c, 5) for c in pts[1]): (ur[0], vr[1]),
                 tuple(round(c, 5) for c in pts[2]): (ur[1], vr[1]), tuple(round(c, 5) for c in pts[3]): (ur[1], vr[0])}
        f[self.zone] = ZI['chenille']
        self.uvfix.append(cible); f[self.fix] = len(self.uvfix)

    def transformer(self, M):
        bmesh.ops.transform(self.bm, matrix=M, verts=self.bm.verts)


def bruit(h, w, echelle, graine):
    """bruit de valeur lissé (somme d'octaves), numpy seulement"""
    rng = np.random.default_rng(graine); out = np.zeros((h, w), np.float32); amp = 1.0; tot = 0
    for o in range(4):
        n = max(2, int(echelle * 2 ** o))
        g = rng.random((n + 1, n + 1)).astype(np.float32)
        ys = np.linspace(0, n, h, endpoint=False); xs = np.linspace(0, n, w, endpoint=False)
        y0 = ys.astype(int); x0 = xs.astype(int); fy = (ys - y0)[:, None]; fx = (xs - x0)[None, :]
        fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
        a = g[y0][:, x0]; b = g[y0][:, x0 + 1]; c = g[y0 + 1][:, x0]; d = g[y0 + 1][:, x0 + 1]
        out += amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy); tot += amp; amp *= 0.5
    return out / tot


def atlas(olive=(108, 112, 72), poussiere=(150, 130, 98), graine=1, cote=256, couleurs=None):
    """image RGBA float (Blender : rangée 0 = BAS de l'image) ; zones : u<0,5 peinture, 0,5-0,75 chenille, >0,75 pastilles"""
    W = cote; img = np.zeros((W, W, 3), np.float32)
    # --- peinture : v (rangée depuis le bas) = hauteur sur le véhicule (0 = sol, poussiéreux)
    h = W; w = W // 2
    n1 = bruit(h, w, 3, graine); n2 = bruit(h, w, 12, graine + 1); n3 = bruit(h, w, 40, graine + 2)
    v = (np.arange(h, dtype=np.float32) / (h - 1))[:, None]
    ol = np.array(olive, np.float32) / 255; po = np.array(poussiere, np.float32) / 255
    delave = np.clip((n1 - 0.45) * 2.5, 0, 1)[..., None]                       # plaques délavées (plus claires, plus jaunes)
    base = ol * (1 - 0.22 * delave) + np.array((150, 148, 104), np.float32) / 255 * 0.22 * delave
    base = base * (0.90 + 0.18 * n2[..., None])                              # grain
    # coulures verticales sombres (rouille/huile) et claires (poussière)
    rng = np.random.default_rng(graine + 7); col = np.zeros(w, np.float32)
    for _ in range(w // 6):
        x = rng.integers(0, w); col[max(0, x - 1):x + 1] += rng.uniform(-0.10, 0.08)
    base = base * (1 + col[None, :, None] * (0.4 + 0.6 * n3[..., None]))
    pous = np.clip(1.45 - v * 2.5 + (n2 - 0.5) * 0.8, 0, 1)[..., None]         # poussière en bas (v < ~0,45)
    pous_haut = np.clip((n3 - 0.72) * 3, 0, 1)[..., None] * 0.35              # un peu de poussière partout
    pein = base * (1 - pous) + po * pous
    pein = pein * (1 - pous_haut) + po * pous_haut
    img[:, :w] = pein
    # --- chenille : 4 maillons sur la hauteur ; acier sombre poussiéreux, creux entre maillons, guide central
    x0, x1 = W // 2, W * 3 // 4
    hh = np.arange(h)[:, None] % (h // 4); ww = np.arange(x1 - x0)[None, :]
    acier = np.array((70, 66, 58), np.float32) / 255
    ch = np.ones((h, x1 - x0, 1), np.float32) * acier
    creux = np.broadcast_to(hh < h // 4 * 0.18, (h, x1 - x0))
    ch[creux] *= 0.45
    nerv = np.broadcast_to((hh > h // 4 * 0.45) & (hh < h // 4 * 0.6), (h, x1 - x0))
    ch[nerv] *= 1.35
    guide = (np.abs(ww - (x1 - x0) / 2) < (x1 - x0) * 0.08) & ~creux
    ch[np.broadcast_to(guide, ch.shape[:2])] = np.array((105, 100, 90), np.float32) / 255
    pc = np.clip(bruit(h, x1 - x0, 8, graine + 3) - 0.35, 0, 1)[..., None] * 1.1
    ch = ch * (1 - pc) + po * 0.85 * pc
    img[:, x0:x1] = ch
    # --- pastilles unies (32 px)
    C = {'caoutchouc': (34, 34, 33), 'noir': (22, 22, 24), 'bois': (112, 82, 52), 'acier': (92, 92, 92), 'verre': (40, 52, 58),
         'rouille': (112, 62, 36), 'feu': (150, 28, 22), 'olive_sombre': (72, 76, 48), 'toile': (104, 100, 70), 'phare': (210, 204, 160),
         'sable': (160, 140, 104), 'interieur': (60, 62, 44), 'acier_clair': (140, 142, 140), 'cuir': (70, 48, 30), 'kaki': (120, 110, 76), 'jaune': (200, 160, 40)}
    if couleurs: C.update(couleurs)
    p = W // 8
    for nom, (cx, ry) in PASTILLES.items():
        x = W * 3 // 4 + cx * p; y = ry * p
        nn = bruit(p, p, 2, graine + ry * 2 + cx)[..., None]
        img[y:y + p, x:x + p] = np.array(C[nom], np.float32) / 255 * (0.94 + 0.12 * nn)
    img = np.clip(img, 0, 1)
    return np.concatenate([img, np.ones((W, W, 1), np.float32)], 2)


def uv_auto(geo, h_ref=2.4, z0=0.0, echelle=0.075):
    """UV de chaque face selon sa zone. Peinture : v = hauteur réelle (z + z0) / h_ref (poussière en bas),
    u = position le long de la face ; faces horizontales : v dans le haut de la bande (peinture propre, bruitée)."""
    bm = geo.bm
    uvl = bm.loops.layers.uv.verify()
    p = 1.0 / 8
    for f in bm.faces:
        z = ZONES[f[geo.zone]]
        if f[geo.fix]:
            cible = geo.uvfix[f[geo.fix] - 1]
            for l in f.loops:
                l[uvl].uv = cible.get(tuple(round(c, 5) for c in l.vert.co), (0.6, 0.5))
            continue
        if z == 'peinture':
            n = f.normal
            if abs(n.z) > 0.8:   # dessus / dessous
                s = [l.vert.co.x * echelle for l in f.loops]; t = [l.vert.co.y * echelle for l in f.loops]
                bs, bt = math.floor(min(s)), math.floor(min(t))
                for l, ss, tt in zip(f.loops, s, t):
                    l[uvl].uv = (0.03 + 0.44 * min(1, ss - bs), 0.55 + 0.40 * min(1, tt - bt) if n.z > 0 else 0.05 + 0.1 * min(1, tt - bt))
            else:
                axe = 'y' if abs(n.x) > abs(n.y) else 'x'
                s = [getattr(l.vert.co, axe) * echelle for l in f.loops]; bs = math.floor(min(s))
                for l, ss in zip(f.loops, s):
                    hz = (l.vert.co.z + z0) / h_ref
                    l[uvl].uv = (0.03 + 0.44 * min(1, ss - bs), 0.03 + 0.94 * min(1, max(0, hz)))
        else:
            cx, ry = PASTILLES[z]
            u = 0.75 + (cx + 0.5) * (0.25 / 2)
            v = (ry + 0.5) * p
            for k, l in enumerate(f.loops):   # léger étalement dans la pastille (pas un seul texel)
                l[uvl].uv = (u + 0.02 * math.cos(k * 2.1), v + 0.02 * math.sin(k * 2.1))


def objet_maillage(nom, geo, image_np, rot_export=True):
    """bmesh -> objet Blender ; matériau unique avec l'atlas ; avant +X -> -Y (glTF +Z)"""
    bm = geo.bm
    if rot_export:
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(-math.pi / 2, 3, 'Z'), verts=bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)   # sommets communs : normales lissées là où la face est « lisse »
    me = bpy.data.meshes.new(nom); bm.to_mesh(me)
    img = bpy.data.images.new(nom + '_atlas', image_np.shape[1], image_np.shape[0], alpha=False)
    img.pixels.foreach_set(image_np.ravel().astype(np.float32))
    img.file_format = 'PNG'; img.pack()
    m = bpy.data.materials.new(nom + '_mat'); m.use_nodes = True
    bsdf = m.node_tree.nodes['Principled BSDF']; bsdf.inputs['Roughness'].default_value = 0.85
    it = m.node_tree.nodes.new('ShaderNodeTexImage'); it.image = img
    m.node_tree.links.new(it.outputs['Color'], bsdf.inputs['Base Color'])
    me.materials.append(m)
    ob = bpy.data.objects.new(nom, me); bpy.context.scene.collection.objects.link(ob)
    return ob


def armature(nom_os=('Racine',), tetes=None):
    """armature : os à plat (tête au point donné, queue 0,5 m au-dessus) ; les os suivants sont enfants du premier"""
    sc = bpy.context.scene
    arm = bpy.data.armatures.new('Squelette'); ao = bpy.data.objects.new('Squelette', arm); sc.collection.objects.link(ao)
    bpy.context.view_layer.objects.active = ao; ao.select_set(True)
    with bpy.context.temp_override(active_object=ao, object=ao, selected_objects=[ao], selected_editable_objects=[ao]):
        bpy.ops.object.mode_set(mode='EDIT')
    prem = None
    for k, n in enumerate(nom_os):
        eb = arm.edit_bones.new(n); t = Vector(tetes[k]) if tetes else Vector()
        eb.head = t; eb.tail = t + Vector((0, 0, 0.5))
        if prem is not None: eb.parent = prem
        if prem is None: prem = eb
    with bpy.context.temp_override(active_object=ao, object=ao):
        bpy.ops.object.mode_set(mode='OBJECT')
    return ao


def lier(ob, ao, groupes):
    """groupes : {nom_os: liste d'indices de sommets} (poids 1 : objet rigide)"""
    ob.parent = ao
    for n, ids in groupes.items():
        vg = ob.vertex_groups.new(name=n); vg.add(list(ids), 1.0, 'REPLACE')
    md = ob.modifiers.new('Armature', 'ARMATURE'); md.object = ao


def action_repos(ao, nom='Repos'):
    ao.animation_data_create()
    for pb in ao.pose.bones:
        pb.keyframe_insert('location', frame=1); pb.keyframe_insert('rotation_quaternion', frame=1)
    act = ao.animation_data.action; act.name = nom
    return act


def exporter(sortie):
    bpy.ops.export_scene.gltf(filepath=sortie, export_format='GLB', export_yup=True, export_animations=True,
                              export_animation_mode='ACTIONS', export_apply=False, export_image_format='AUTO')
    print('écrit', sortie)


def compter(geo):
    return sum(len(f.verts) - 2 for f in geo.bm.faces)
