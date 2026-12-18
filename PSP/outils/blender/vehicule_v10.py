"""MAKILA PSP v1.0 lot 2 : véhicules génériques sans marque (pickup, microbus, camion) dans Blender.
Usage : python vehicule_v10.py -- sortie.glb pickup|microbus|camion|citadine|taxi|moto
(v1.0 lot 7 : citadine / taxi = voiture compacte 5 portes générique à la place de la Toyota IST du dépôt de dev ;
 moto = moto 125 cm3 générique, type moto-taxi de la région, à la place de la Honda CB750)"""
"""(base) MAKILA PSP v1.0 - prototype véhicule : 4x4 tout-terrain blanc (type véhicule d'ONG / pick-up long de la région,
modèle générique, sans marque) modélisé dans Blender (bpy 5.0) pour la carte PSP.
Remplace (à côté, rien n'est supprimé) le 4x4 du kit Kenney : carrosserie anguleuse, roues à 6 pans.
  - carrosserie : profil latéral extrudé + biseau arrondi (Bevel), capot, pare-brise incliné, toit
  - vitres posées en relief (verre sombre) avec encadrements noirs ; montants
  - portes : joints creusés et poignées ; 4 portes + porte arrière avec roue de secours
  - roues rondes (24 pans) : pneus à crampons en relief, jantes à 6 rayons, moyeu
  - élargisseurs d'ailes, pare-chocs acier, calandre à barres, phares ronds cerclés, clignotants, feux arrière
  - rétroviseurs sur bras, snorkel, galerie de toit, marchepieds
Matériaux : Carrosserie (repeinte par instance), Vitre, Noir (plastique), Caoutchouc, Jante (métal), Chrome,
Phare, Feu, Clignotant. Sortie : glb (avant = +Z, haut = +Y après export glTF), ~2 500 triangles.
Usage : python prototype_4x4.py -- sortie.glb"""
import bpy, bmesh, sys, math
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]
OUT = a[0]; TYPE = a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
MATS = {}
def mat(nom, rgb, rough=0.6, metal=0.0):
    m = bpy.data.materials.new(nom); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*[(c / 255) ** 2.2 for c in rgb], 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    MATS[nom] = m; return m
for args in (('Carrosserie', (236, 236, 232), 0.35), ('Vitre', (34, 44, 52), 0.1), ('Noir', (38, 38, 40), 0.8), ('Caoutchouc', (30, 30, 30), 0.95),
             ('Jante', (170, 172, 176), 0.4, 0.8), ('Chrome', (205, 208, 212), 0.2, 1.0), ('Phare', (250, 246, 222), 0.2), ('Feu', (200, 30, 26), 0.3),
             ('Clignotant', (240, 150, 30), 0.3), ('Joint', (90, 92, 94), 0.6), ('Enseigne', (240, 236, 222), 0.4)):
    mat(*args)
ORDRE = list(MATS)

def objet(nom, bm, smooth=False):
    me = bpy.data.meshes.new(nom); bm.to_mesh(me); bm.free()
    for m in ORDRE: me.materials.append(MATS[m])
    for p in me.polygons: p.use_smooth = smooth
    o = bpy.data.objects.new(nom, me); sc.collection.objects.link(o); return o

def appliquer(o):
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
    for m in list(o.modifiers): o.modifiers.remove(m)
    o.data = me

MI = {n: i for i, n in enumerate(ORDRE)}

HELP_CODE = ''
def boite(c, dx, dy, dz, m, rot=None):
    vs = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                v = Vector((sx * dx, sy * dy, sz * dz))
                if rot: v = rot @ v
                vs.append(bm.verts.new(Vector(c) + v))
    for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        f = bm.faces.new([vs[i] for i in q]); f.material_index = MI[m]
def plaque(pts, m, decal=Vector((0, 0, 0))):
    vs = [bm.verts.new(Vector(p) + decal) for p in pts]
    f = bm.faces.new(vs); f.material_index = MI[m]; return f
def cylindre(c, axe, r, l, seg, m, r2=None, bouts=True):
    axe = Vector(axe).normalized(); u = axe.orthogonal().normalized(); v = axe.cross(u)
    r2 = r if r2 is None else r2
    a0 = [bm.verts.new(Vector(c) - axe * l / 2 + (u * math.cos(t) + v * math.sin(t)) * r) for t in (2 * math.pi * k / seg for k in range(seg))]
    a1 = [bm.verts.new(Vector(c) + axe * l / 2 + (u * math.cos(t) + v * math.sin(t)) * r2) for t in (2 * math.pi * k / seg for k in range(seg))]
    for k in range(seg):
        f = bm.faces.new((a0[k], a0[(k + 1) % seg], a1[(k + 1) % seg], a1[k])); f.material_index = MI[m]
    if bouts:
        f = bm.faces.new(a0[::-1]); f.material_index = MI[m]; f = bm.faces.new(a1); f.material_index = MI[m]
    return a0, a1



e = 0.012
def caisse_profil(prof, W, bevel=0.06, noir_bas=0.56):
    bm0 = bmesh.new()
    g = [bm0.verts.new((x, -W / 2, z)) for x, z in prof]; d = [bm0.verts.new((x, W / 2, z)) for x, z in prof]
    n = len(prof)
    bm0.faces.new(g[::-1]); bm0.faces.new(d)
    for k in range(n): bm0.faces.new((g[k], g[(k + 1) % n], d[(k + 1) % n], d[k]))
    for f in bm0.faces: f.material_index = MI['Carrosserie']
    bmesh.ops.recalc_face_normals(bm0, faces=bm0.faces)
    c = objet('Caisse', bm0)
    bv = c.modifiers.new('arrondi', 'BEVEL'); bv.width = bevel; bv.segments = 3; bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(25)
    appliquer(c)
    for p in c.data.polygons:
        p.use_smooth = True
        cc = p.center
        for xe in AXES:
            if math.hypot(cc.x - xe, cc.z - R_ROUE) < R_ROUE + 0.1 and abs(cc.y) > W / 2 - 0.12: p.material_index = MI['Noir']
        if cc.z < noir_bas: p.material_index = MI['Noir']
    return c

def vitre_laterale(x0, x1, z0, z1, W, cadre=True, haut_x1=None):
    """vitre en relief des deux côtés ; haut_x1 : abscisse du bord haut côté x1 (montant incliné)"""
    hx1 = x1 if haut_x1 is None else haut_x1
    for cote in (-1, 1):
        y = cote * (W / 2 + e)
        pts = [(x0, y, z0), (x1, y, z0), (hx1, y, z1), (x0, y, z1)]
        if cote < 0: pts = pts[::-1]
        plaque(pts, 'Vitre')
        if cadre:
            for (p, q) in zip(pts, pts[1:] + pts[:1]):
                pv, qv = Vector(p), Vector(q); mid = (pv + qv) / 2; dl = qv - pv
                if abs(dl.x) > 0.05 and abs(dl.z) > 0.05:   # bord incliné : baguette tournée (v1.0 lot 7 ; avant : boîte englobante = gros pavé noir)
                    boite(mid + Vector((0, cote * 0.004, 0)), dl.length / 2, 0.006, 0.012, 'Noir', Matrix.Rotation(-math.atan2(dl.z, dl.x), 3, 'Y'))
                else: boite(mid + Vector((0, cote * 0.004, 0)), max(abs(dl.x) / 2, 0.012), 0.006, max(abs(dl.z) / 2, 0.012), 'Noir')

def portes(W, joints, poignees, z0, z1, zp):
    for cote in (-1, 1):
        for x in joints: boite((x, cote * (W / 2 + 0.004), (z0 + z1) / 2), 0.006, 0.004, (z1 - z0) / 2, 'Joint')
        for x in poignees: boite((x, cote * (W / 2 + 0.018), zp), 0.07, 0.014, 0.018, 'Chrome')

def retro(W, x, z):
    for cote in (-1, 1):
        boite((x + 0.02, cote * (W / 2 + 0.07), z - 0.05), 0.03, 0.08, 0.012, 'Noir')
        boite((x, cote * (W / 2 + 0.17), z), 0.025, 0.07, 0.085, 'Noir')

def aile_arcs(W, xs, rr_, zc):
    for cote in (-1, 1):
        for xe in xs:
            for k in range(8):
                t0, t1 = math.pi * k / 8, math.pi * (k + 1) / 8
                rr = rr_ + 0.11
                p0 = Vector((xe + math.cos(t0) * rr, 0, zc + 0.02 + math.sin(t0) * rr)); p1 = Vector((xe + math.cos(t1) * rr, 0, zc + 0.02 + math.sin(t1) * rr))
                mid = (p0 + p1) / 2; ang = math.atan2(p1.z - p0.z, p1.x - p0.x)
                boite((mid.x, cote * (W / 2 + 0.035), mid.z), (p1 - p0).length / 2 + 0.01, 0.04, 0.045, 'Noir', Matrix.Rotation(-ang, 3, 'Y'))

def avant(xf, W, zb, zg0, zg1, zphare, ecart=0.62, rphare=0.10):
    """pare-chocs, calandre à barres, phares ronds, clignotants"""
    boite((xf + 0.06, 0, zb), 0.07, W / 2 + 0.02, 0.09, 'Noir')
    plaque([(xf + 0.015, -ecart + 0.2, zg0), (xf + 0.015, ecart - 0.2, zg0), (xf + 0.015, ecart - 0.2, zg1), (xf + 0.015, -ecart + 0.2, zg1)][::-1], 'Noir')
    for k in range(4): boite((xf + 0.025, 0, zg0 + 0.04 + k * (zg1 - zg0 - 0.06) / 3), 0.008, ecart - 0.2, 0.009, 'Chrome')
    for cote in (-1, 1):
        cylindre((xf, cote * ecart, zphare), (1, 0, 0), rphare + 0.012, 0.05, 14, 'Chrome')
        cylindre((xf + 0.022, cote * ecart, zphare), (1, 0, 0), rphare - 0.015, 0.012, 14, 'Phare')
        boite((xf, cote * (ecart + 0.19), zphare - 0.15), 0.02, 0.06, 0.03, 'Clignotant')

def arriere_feux(xr, W, z, h=0.15):
    for cote in (-1, 1): boite((xr, cote * (W / 2 - 0.1), z), 0.02, 0.06, h, 'Feu')
    boite((xr - 0.06, 0, z - h - 0.1), 0.06, W / 2 + 0.02, 0.08, 'Noir')

AXES = ()
if TYPE == 'pickup':
    W = 1.86; R_ROUE, L_ROUE = 0.40, 0.27; XAV, XAR = 1.65, -1.45; AXES = (XAV, XAR)
    caisse = caisse_profil([(-0.55, 0.55), (2.52, 0.55), (2.60, 0.68), (2.60, 1.05), (2.46, 1.18), (1.50, 1.22), (1.00, 1.84), (-0.42, 1.86), (-0.55, 1.74)], W)
    bm = bmesh.new()
    plaque([(1.46, -W / 2 + 0.12, 1.26), (1.46, W / 2 - 0.12, 1.26), (1.04, W / 2 - 0.14, 1.80), (1.04, -W / 2 + 0.14, 1.80)], 'Vitre', Vector((0.5, 0, 0.4)).normalized() * 0.03)
    vitre_laterale(0.18, 1.22, 1.24, 1.72, W, haut_x1=0.98); vitre_laterale(-0.48, 0.10, 1.24, 1.72, W)
    plaque([(-0.57 - e, W / 2 - 0.16, 1.26), (-0.57 - e, -W / 2 + 0.16, 1.26), (-0.53 - e, -W / 2 + 0.2, 1.70), (-0.53 - e, W / 2 - 0.2, 1.70)], 'Vitre')
    portes(W, (1.30, 0.14, -0.50), (0.95, -0.05), 0.72, 1.15, 1.08)
    retro(W, 1.12, 1.30); aile_arcs(W, (XAV, XAR), R_ROUE, R_ROUE)
    avant(2.60, W, 0.62, 0.78, 1.02, 0.90)
    for cote in (-1, 1): boite((0.2, cote * (W / 2 + 0.06), 0.50), 0.9, 0.09, 0.025, 'Noir')   # marchepieds
    # benne : plancher, ridelles, hayon, passages de roue, châssis noir dessous
    boite((-1.6, 0, 0.83), 1.02, W / 2, 0.03, 'Noir')
    for cote in (-1, 1):
        boite((-1.6, cote * (W / 2 - 0.035), 1.08), 1.02, 0.035, 0.22, 'Carrosserie')
        boite((-1.6, cote * (W / 2 + 0.002), 1.31), 1.02, 0.045, 0.02, 'Noir')   # liseré de ridelle
        boite((XAR, cote * (W / 2 - 0.30), 1.0), 0.33, 0.24, 0.10, 'Carrosserie')   # passage de roue dans la benne
        for x in (-1.0, -1.6, -2.2): boite((x, cote * (W / 2 + 0.004), 1.08), 0.006, 0.004, 0.2, 'Joint')   # nervures
    boite((-0.63, 0, 1.08), 0.035, W / 2 - 0.02, 0.22, 'Carrosserie')   # paroi avant de benne
    boite((-2.60, 0, 1.0), 0.035, W / 2, 0.19, 'Carrosserie')           # hayon
    boite((-2.64, 0, 1.0), 0.012, 0.2, 0.025, 'Chrome')
    boite((-1.6, 0, 0.62), 1.02, 0.40, 0.14, 'Noir')                    # longerons / réservoir
    arriere_feux(-2.62, W, 0.95)
    # arceau de protection derrière la cabine
    for cote in (-1, 1): boite((-0.66, cote * (W / 2 - 0.12), 1.55), 0.03, 0.03, 0.34, 'Noir')
    boite((-0.66, 0, 1.88), 0.03, W / 2 - 0.12, 0.03, 'Noir')
elif TYPE == 'microbus':
    W = 1.90; R_ROUE, L_ROUE = 0.34, 0.22; XAV, XAR = 1.50, -1.35; AXES = (XAV, XAR)
    caisse = caisse_profil([(-2.36, 0.46), (2.26, 0.46), (2.42, 0.60), (2.42, 1.12), (2.28, 1.22), (1.90, 1.28), (1.50, 1.94), (1.34, 2.05), (-2.24, 2.06), (-2.38, 1.94), (-2.40, 0.60)], W, noir_bas=0.55)
    bm = bmesh.new()
    plaque([(1.88, -W / 2 + 0.10, 1.32), (1.88, W / 2 - 0.10, 1.32), (1.52, W / 2 - 0.12, 1.92), (1.52, -W / 2 + 0.12, 1.92)], 'Vitre', Vector((0.7, 0, 0.5)).normalized() * 0.03)
    vitre_laterale(0.92, 1.80, 1.30, 1.88, W, haut_x1=1.55)
    for (x0, x1) in ((-0.26, 0.70), (-1.34, -0.40), (-2.22, -1.48)): vitre_laterale(x0, x1, 1.30, 1.88, W)
    plaque([(-2.41 - e, W / 2 - 0.16, 1.30), (-2.41 - e, -W / 2 + 0.16, 1.30), (-2.40 - e, -W / 2 + 0.18, 1.86), (-2.40 - e, W / 2 - 0.18, 1.86)], 'Vitre')
    portes(W, (0.84, -0.34, -1.44), (1.5, 0.55, -0.30), 0.62, 1.2, 1.02)
    for cote in (-1, 1): boite((0.2, cote * (W / 2 + 0.012), 0.80), 0.55, 0.008, 0.012, 'Joint')   # rail de porte coulissante
    retro(W, 1.62, 1.35); aile_arcs(W, (XAV, XAR), R_ROUE, R_ROUE)
    avant(2.42, W, 0.58, 0.70, 0.98, 0.84, ecart=0.60, rphare=0.095)
    arriere_feux(-2.42, W, 0.96, 0.22)
    for cote in (-1, 1): boite((-0.1, cote * (W / 2 - 0.10), 2.10), 1.9, 0.02, 0.025, 'Noir')   # barres de toit
    for x in (-1.6, -0.7, 0.2, 1.0): boite((x, 0, 2.10), 0.015, W / 2 - 0.10, 0.012, 'Noir')
    boite((-2.44, 0, 1.42), 0.015, 0.45, 0.025, 'Noir')
elif TYPE == 'camion':
    W = 2.30; R_ROUE, L_ROUE = 0.50, 0.30; XAV, XAR = 2.45, -1.95; AXES = (XAV, XAR)
    caisse = caisse_profil([(1.25, 0.95), (3.42, 0.95), (3.55, 1.10), (3.55, 1.95), (3.42, 2.10), (3.02, 2.14), (2.62, 3.00), (1.25, 3.02)], W, bevel=0.08, noir_bas=1.0)
    bm = bmesh.new()
    plaque([(3.00, -W / 2 + 0.12, 2.20), (3.00, W / 2 - 0.12, 2.20), (2.66, W / 2 - 0.14, 2.92), (2.66, -W / 2 + 0.14, 2.92)], 'Vitre', Vector((0.6, 0, 0.35)).normalized() * 0.03)
    vitre_laterale(1.55, 2.90, 2.20, 2.90, W, haut_x1=2.66)
    portes(W, (3.12, 1.40), (2.45,), 1.05, 2.1, 2.0)
    retro(W, 3.0, 2.55); aile_arcs(W, (XAV, XAR), R_ROUE, R_ROUE)
    avant(3.55, W, 1.00, 1.08, 1.62, 1.35, ecart=0.78, rphare=0.12)
    # châssis noir + caisse (fourgon)
    boite((-0.2, 0, 0.82), 3.7, 0.55, 0.14, 'Noir')
    boite((-1.2, 0, 1.0), 2.35, W / 2, 0.03, 'Noir')
    boite((-1.2, 0, 2.05), 2.30, W / 2 - 0.01, 1.0, 'Carrosserie')
    for cote in (-1, 1): boite((-1.2, cote * (W / 2 - 0.05), 3.07), 2.30, 0.05, 0.03, 'Noir')   # liseré de toit
    for cote in (-1, 1):
        for x in (-3.0, -2.2, -1.4, -0.6, 0.2):   # nervures de la caisse
            boite((x, cote * (W / 2 + 0.002), 2.05), 0.015, 0.012, 0.98, 'Joint')
        boite((-1.2, cote * (W / 2 + 0.004), 1.07), 2.3, 0.008, 0.018, 'Noir')
        boite((-1.2, cote * (W / 2 + 0.004), 3.0), 2.3, 0.008, 0.018, 'Noir')
    boite((-3.52, 0, 2.05), 0.02, W / 2 - 0.02, 0.96, 'Carrosserie')   # portes arrière
    boite((-3.54, 0, 2.05), 0.008, 0.012, 0.96, 'Joint')
    for cote in (-1, 1): boite((-3.55, cote * 0.5, 2.05), 0.014, 0.012, 0.1, 'Chrome')
    arriere_feux(-3.54, W, 1.35, 0.18)
    boite((-3.5, 0, 0.98), 0.06, W / 2, 0.06, 'Noir')   # pare-chocs / protection arrière
    for cote in (-1, 1): boite((0.5, cote * (W / 2 + 0.05), 0.98), 0.35, 0.10, 0.20, 'Noir')   # réservoirs
elif TYPE in ('citadine', 'taxi'):
    W = 1.70; R_ROUE, L_ROUE = 0.30, 0.19; XAV, XAR = 1.25, -1.25; AXES = (XAV, XAR)
    caisse = caisse_profil([(-1.93, 0.34), (1.90, 0.34), (1.95, 0.48), (1.95, 0.70), (1.80, 0.80), (1.05, 0.92), (0.42, 1.40), (-1.30, 1.46), (-1.76, 1.37), (-1.92, 1.02), (-1.95, 0.52)], W, bevel=0.07, noir_bas=0.40)
    bm = bmesh.new()
    plaque([(1.02, -W / 2 + 0.12, 0.96), (1.02, W / 2 - 0.12, 0.96), (0.47, W / 2 - 0.13, 1.39), (0.47, -W / 2 + 0.13, 1.39)], 'Vitre', Vector((0.6, 0, 0.75)).normalized() * 0.03)
    vitre_laterale(0.06, 0.96, 0.98, 1.38, W, haut_x1=0.50)
    vitre_laterale(-0.86, -0.04, 0.98, 1.37, W)
    vitre_laterale(-1.40, -0.96, 0.98, 1.34, W, haut_x1=-1.25)
    plaque([(-1.92 - e, W / 2 - 0.16, 1.06), (-1.92 - e, -W / 2 + 0.16, 1.06), (-1.78 - e, -W / 2 + 0.2, 1.34), (-1.78 - e, W / 2 - 0.2, 1.34)], 'Vitre', Vector((-0.9, 0, 0.35)).normalized() * 0.01)
    portes(W, (1.02, 0.0, -0.92), (0.14, -0.80), 0.55, 0.96, 0.90)
    retro(W, 0.98, 1.0); aile_arcs(W, (XAV, XAR), R_ROUE, R_ROUE)
    avant(1.95, W, 0.44, 0.52, 0.66, 0.70, ecart=0.55, rphare=0.075)
    arriere_feux(-1.95, W, 0.86, 0.12)
    boite((-1.94, 0, 0.66), 0.01, 0.22, 0.06, 'Enseigne')   # plaque d'immatriculation
    boite((1.99, 0, 0.42), 0.01, 0.22, 0.06, 'Enseigne')
    for cote in (-1, 1): boite((0.0, cote * (W / 2 + 0.006), 0.42), 1.0, 0.012, 0.03, 'Noir')   # bas de caisse
    if TYPE == 'taxi':
        boite((-0.35, 0, 1.54), 0.14, 0.30, 0.08, 'Enseigne')   # enseigne TAXI sur le toit
        boite((-0.35, 0, 1.47), 0.16, 0.32, 0.02, 'Noir')
        for cote in (-1, 1):   # bande à damier sur les portières
            for k in range(14):
                boite((-0.95 + k * 0.14 + 0.07, cote * (W / 2 + 0.008), 0.78 + (0.035 if k % 2 else -0.0)), 0.07, 0.006, 0.0175, 'Noir')
elif TYPE == 'moto':
    W = 0.2; AXES = ()
    bm = bmesh.new()
    def tube(p0, p1, r, m, seg=6):
        p0, p1 = Vector(p0), Vector(p1); cylindre((p0 + p1) / 2, p1 - p0, r, (p1 - p0).length, seg, m)
    RR = 0.30; XF, XR = 0.66, -0.64
    for xe in (XF, XR):   # roues fines à rayons
        cylindre((xe, 0, RR), (0, 1, 0), RR, 0.09, 18, 'Caoutchouc')
        cylindre((xe, 0, RR), (0, 1, 0), RR * 0.78, 0.095, 18, 'Jante', bouts=False)
        cylindre((xe, 0, RR), (0, 1, 0), 0.055, 0.13, 8, 'Chrome')
        for k in range(8):
            t = math.pi * k / 8
            boite((xe, 0, RR), RR * 0.76, 0.004, 0.006, 'Jante', Matrix.Rotation(-t, 3, 'Y'))
        for k in range(7):   # garde-boue en arc au-dessus de la roue
            t0, t1 = math.radians(20 + 20 * k), math.radians(40 + 20 * k)
            p0 = Vector((xe + math.cos(t0) * (RR + 0.06), 0, RR + math.sin(t0) * (RR + 0.06))); p1 = Vector((xe + math.cos(t1) * (RR + 0.06), 0, RR + math.sin(t1) * (RR + 0.06)))
            if xe == XF and k > 4: continue
            if xe == XR and k < 2: continue
            mid = (p0 + p1) / 2; ang = math.atan2(p1.z - p0.z, p1.x - p0.x)
            boite(mid, (p1 - p0).length / 2 + 0.005, 0.065, 0.006, 'Carrosserie', Matrix.Rotation(-ang, 3, 'Y'))
    for cote in (-1, 1):
        tube((XF, cote * 0.075, RR), (0.47, cote * 0.075, 0.96), 0.022, 'Chrome')        # fourche
        tube((XR, cote * 0.08, RR), (-0.05, cote * 0.09, 0.42), 0.022, 'Noir')           # bras oscillant
        tube((XR + 0.08, cote * 0.1, RR + 0.05), (-0.48, cote * 0.1, 0.84), 0.022, 'Chrome')   # amortisseurs
        boite((0.05, cote * 0.2, 0.34), 0.05, 0.06, 0.012, 'Noir')                       # repose-pieds
        boite((-0.35, cote * 0.18, 0.40), 0.04, 0.05, 0.012, 'Noir')
    tube((0.47, 0, 0.98), (0.08, 0, 0.55), 0.03, 'Carrosserie')                          # cadre
    tube((0.47, 0, 0.98), (-0.05, 0, 0.82), 0.025, 'Carrosserie')
    tube((-0.05, 0, 0.82), (-0.78, 0, 0.88), 0.02, 'Noir')
    boite((0.22, 0, 0.88), 0.21, 0.14, 0.09, 'Carrosserie', Matrix.Rotation(math.radians(8), 3, 'Y'))   # réservoir
    boite((0.22, 0, 0.975), 0.08, 0.05, 0.012, 'Chrome')                                 # bouchon
    boite((-0.28, 0, 0.86), 0.36, 0.13, 0.05, 'Noir')                                    # selle longue (2 places)
    boite((-0.16, 0, 0.70), 0.15, 0.11, 0.09, 'Carrosserie')                             # caches latéraux
    boite((0.08, 0, 0.44), 0.17, 0.11, 0.13, 'Jante')                                    # moteur
    for k in range(4): boite((0.22 + 0.0, 0, 0.42 + k * 0.05), 0.05, 0.1, 0.008, 'Joint')   # ailettes du cylindre
    cylindre((-0.05, 0.13, 0.45), (0, 1, 0), 0.09, 0.03, 10, 'Jante')                    # carter
    tube((0.2, 0.08, 0.32), (-0.30, 0.15, 0.34), 0.03, 'Chrome')                         # échappement
    tube((-0.30, 0.15, 0.34), (-0.78, 0.15, 0.48), 0.045, 'Chrome', 8)
    boite((-0.35, -0.12, 0.40), 0.30, 0.012, 0.04, 'Noir')                               # carter de chaîne
    cylindre((0.54, 0, 0.93), (1, 0, 0), 0.085, 0.08, 12, 'Chrome')                      # phare
    cylindre((0.585, 0, 0.93), (1, 0, 0), 0.065, 0.01, 12, 'Phare')
    for cote in (-1, 1): boite((0.53, cote * 0.12, 0.88), 0.025, 0.02, 0.02, 'Clignotant')
    boite((0.44, 0, 1.08), 0.015, 0.34, 0.014, 'Noir')                                   # guidon
    for cote in (-1, 1):
        boite((0.44, cote * 0.32, 1.08), 0.022, 0.06, 0.022, 'Caoutchouc')               # poignées
        tube((0.44, cote * 0.22, 1.08), (0.40, cote * 0.27, 1.22), 0.008, 'Chrome', 4)    # rétroviseurs
        boite((0.40, cote * 0.28, 1.24), 0.01, 0.045, 0.03, 'Noir')
    boite((0.46, 0, 1.03), 0.05, 0.06, 0.04, 'Noir')                                     # compteur
    boite((-0.72, 0, 0.92), 0.17, 0.12, 0.012, 'Noir')                                   # porte-bagages
    boite((-0.84, 0, 0.84), 0.015, 0.06, 0.03, 'Feu')
    boite((-0.84, 0, 0.76), 0.01, 0.08, 0.04, 'Enseigne')                                # plaque
    caisse = None
else:
    raise SystemExit('type inconnu')
# ------------------------------------------------------------------ roues : pneus à crampons, jantes à 6 rayons
for xe in AXES:
    for cote in (-1, 1):
        yc = cote * (W / 2 - 0.10)
        SEG = 24
        axe = Vector((0, 1, 0))
        for k in range(SEG):   # bande de roulement : crampons alternés
            t0, t1 = 2 * math.pi * k / SEG, 2 * math.pi * (k + 1) / SEG
            rr = R_ROUE + (0.018 if k % 2 == 0 else 0.0)
            pts = []
            for t in (t0, t1):
                for yy in (-L_ROUE / 2, L_ROUE / 2):
                    pts.append(Vector((xe + math.cos(t) * rr, yc + yy, R_ROUE + math.sin(t) * rr)))
            f = plaque([pts[0], pts[2], pts[3], pts[1]], 'Caoutchouc')
            if f.normal.dot(Vector((math.cos((t0 + t1) / 2), 0, math.sin((t0 + t1) / 2)))) < 0: f.normal_flip()
            # flancs des crampons
            if k % 2 == 0:
                for t, sgn in ((t0, -1), (t1, 1)):
                    q = [Vector((xe + math.cos(t) * R_ROUE, yc - L_ROUE / 2, R_ROUE + math.sin(t) * R_ROUE)), Vector((xe + math.cos(t) * R_ROUE, yc + L_ROUE / 2, R_ROUE + math.sin(t) * R_ROUE)),
                         Vector((xe + math.cos(t) * rr, yc + L_ROUE / 2, R_ROUE + math.sin(t) * rr)), Vector((xe + math.cos(t) * rr, yc - L_ROUE / 2, R_ROUE + math.sin(t) * rr))]
                    plaque(q if sgn > 0 else q[::-1], 'Caoutchouc')
        # flanc extérieur (anneau pneu -> jante)
        ye = yc + cote * L_ROUE / 2
        ext = [bm.verts.new((xe + math.cos(2 * math.pi * k / SEG) * R_ROUE, ye, R_ROUE + math.sin(2 * math.pi * k / SEG) * R_ROUE)) for k in range(SEG)]
        jan = [bm.verts.new((xe + math.cos(2 * math.pi * k / SEG) * R_ROUE * 0.62, ye - cote * 0.01, R_ROUE + math.sin(2 * math.pi * k / SEG) * R_ROUE * 0.62)) for k in range(SEG)]
        for k in range(SEG):
            q = (ext[k], ext[(k + 1) % SEG], jan[(k + 1) % SEG], jan[k])
            f = bm.faces.new(q if cote > 0 else q[::-1]); f.material_index = MI['Caoutchouc']
        # jante : cuvette + 6 rayons + moyeu
        fond = [bm.verts.new((xe + math.cos(2 * math.pi * k / 12) * R_ROUE * 0.6, ye - cote * 0.07, R_ROUE + math.sin(2 * math.pi * k / 12) * R_ROUE * 0.6)) for k in range(12)]
        f = bm.faces.new(fond if cote > 0 else fond[::-1]); f.material_index = MI['Noir']
        for k in range(6):
            t = 2 * math.pi * k / 6
            c = Vector((xe + math.cos(t) * R_ROUE * 0.33, ye - cote * 0.03, R_ROUE + math.sin(t) * R_ROUE * 0.33))
            boite(c, R_ROUE * 0.16, 0.012, 0.022, 'Jante', Matrix.Rotation(-t, 3, 'Y'))
        cylindre((xe, ye - cote * 0.025, R_ROUE), (0, 1, 0), 0.07, 0.04, 10, 'Chrome')
        # anneau de jante (lèvre)
        cylindre((xe, ye - cote * 0.012, R_ROUE), (0, 1, 0), R_ROUE * 0.63, 0.02, SEG, 'Jante', bouts=False)
bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces])
details = objet('Details', bm)
# fusion en un seul objet
if caisse is None: caisse = details
else:
  bpy.context.view_layer.objects.active = caisse
  caisse.select_set(True); details.select_set(True)
  with bpy.context.temp_override(active_object=caisse, selected_editable_objects=[caisse, details], selected_objects=[caisse, details]):
    bpy.ops.object.join()
caisse.name = 'Vehicule_' + TYPE
caisse.rotation_euler = (0, 0, -math.pi / 2)   # avant (+X) -> -Y Blender = +Z glTF (convention de vehicules_psp)
print('triangles', sum(len(p.vertices) - 2 for p in caisse.data.polygons))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True)
print('écrit', OUT)
