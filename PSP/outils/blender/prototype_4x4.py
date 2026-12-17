"""MAKILA PSP v1.0 - prototype véhicule : 4x4 tout-terrain blanc (type véhicule d'ONG / pick-up long de la région,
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
OUT = a[0]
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
             ('Clignotant', (240, 150, 30), 0.3), ('Joint', (90, 92, 94), 0.6)):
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
# repère Blender : X = longueur (avant +X), Y = largeur, Z = haut
L, W, H = 4.6, 1.80, 1.90
R_ROUE, L_ROUE = 0.39, 0.26
XAV, XAR = 1.45, -1.30          # essieux
# ------------------------------------------------------------------ caisse (profil latéral extrudé + biseau)
prof = [(-2.22, 0.50), (2.22, 0.50), (2.30, 0.62), (2.30, 0.98), (2.18, 1.10), (1.12, 1.16), (0.62, 1.82), (-2.12, 1.86), (-2.26, 1.78), (-2.28, 0.62)]
bm = bmesh.new()
g = [bm.verts.new((x, -W / 2, z)) for x, z in prof]; d = [bm.verts.new((x, W / 2, z)) for x, z in prof]
n = len(prof)
bm.faces.new(g[::-1]); bm.faces.new(d)
for k in range(n):
    bm.faces.new((g[k], g[(k + 1) % n], d[(k + 1) % n], d[k]))
for f in bm.faces: f.material_index = MI['Carrosserie']
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
caisse = objet('Caisse', bm)
bv = caisse.modifiers.new('arrondi', 'BEVEL'); bv.width = 0.07; bv.segments = 3; bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(25)
appliquer(caisse)
for p in caisse.data.polygons: p.use_smooth = True
# passages de roue : creusés en assombrissant (Noir) les faces de bas de caisse au-dessus des roues
for p in caisse.data.polygons:
    c = p.center
    for xe in (XAV, XAR):
        if math.hypot(c.x - xe, c.z - R_ROUE) < R_ROUE + 0.1 and abs(c.y) > W / 2 - 0.12: p.material_index = MI['Noir']
    if c.z < 0.56: p.material_index = MI['Noir']   # bas de caisse protégé

bm = bmesh.new()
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

# ------------------------------------------------------------------ vitres en relief (verre sombre + cadre noir)
e = 0.012
pb = [(1.10, -W / 2 + 0.12, 1.19), (1.10, W / 2 - 0.12, 1.19), (0.66, W / 2 - 0.14, 1.76), (0.66, -W / 2 + 0.14, 1.76)]
nrm = Vector((0.8, 0, 0.6)).normalized()
plaque(pb, 'Vitre', nrm * 0.03)
for cote in (-1, 1):
    y = cote * (W / 2 + e)
    for (x0, x1) in ((0.08, 0.98), (-0.98, -0.04), (-2.05, -1.10)):   # porte avant, porte arrière, custode
        haut = 1.70 if x0 > 0 else 1.74
        x1b = min(x1, 0.62 + (1.12 - 0.62) * 0) if x0 > 0 else x1
        pts = [(x0, y, 1.20), (x1, y, 1.20), (min(x1, 0.70 + (1.70 - 1.20) * 0), y, haut) if x0 > 0 else (x1, y, haut), (x0, y, haut)]
        if x0 > 0: pts = [(x0, y, 1.20), (1.0, y, 1.20), (0.70, y, 1.68), (x0, y, 1.68)]
        if cote < 0: pts = pts[::-1]
        plaque(pts, 'Vitre')
        # cadre noir autour
        for (p, q) in zip(pts, pts[1:] + pts[:1]):
            pv, qv = Vector(p), Vector(q); mid = (pv + qv) / 2; dl = (qv - pv)
            boite(mid + Vector((0, cote * 0.004, 0)), max(abs(dl.x) / 2, 0.012), 0.006, max(abs(dl.z) / 2, 0.012), 'Noir')
for cote in (-1, 1):   # vitre arrière (porte de coffre)
    pass
plaque([(-2.29 - e, W / 2 - 0.16, 1.22), (-2.29 - e, -W / 2 + 0.16, 1.22), (-2.24 - e, -W / 2 + 0.18, 1.72), (-2.24 - e, W / 2 - 0.18, 1.72)], 'Vitre')
# ------------------------------------------------------------------ portes : joints creusés + poignées
for cote in (-1, 1):
    y = cote * (W / 2 + 0.004)
    for x in (1.02, 0.02, -1.02):
        boite((x, y, 0.88), 0.006, 0.004, 0.36, 'Joint')
    for x in (0.18, -0.86):
        boite((x, cote * (W / 2 + 0.018), 1.08), 0.07, 0.014, 0.018, 'Chrome')
    # marchepied
    boite((-0.05, cote * (W / 2 + 0.06), 0.47), 0.95, 0.09, 0.025, 'Noir')
    # rétroviseur sur bras
    boite((1.02, cote * (W / 2 + 0.07), 1.25), 0.03, 0.08, 0.012, 'Noir')
    boite((1.0, cote * (W / 2 + 0.17), 1.30), 0.025, 0.07, 0.085, 'Noir')
    plaque([(0.973, cote * (W / 2 + 0.11), 1.23), (0.973, cote * (W / 2 + 0.23), 1.23), (0.973, cote * (W / 2 + 0.23), 1.37), (0.973, cote * (W / 2 + 0.11), 1.37)][::(1 if cote < 0 else -1)], 'Chrome')
    # élargisseurs d'ailes (arcs noirs)
    for xe in (XAV, XAR):
        for k in range(8):
            t0, t1 = math.pi * k / 8, math.pi * (k + 1) / 8
            rr = R_ROUE + 0.11
            p0 = Vector((xe + math.cos(t0) * rr, 0, R_ROUE + 0.02 + math.sin(t0) * rr)); p1 = Vector((xe + math.cos(t1) * rr, 0, R_ROUE + 0.02 + math.sin(t1) * rr))
            mid = (p0 + p1) / 2; ang = math.atan2(p1.z - p0.z, p1.x - p0.x)
            boite((mid.x, cote * (W / 2 + 0.035), mid.z), (p1 - p0).length / 2 + 0.01, 0.04, 0.045, 'Noir', Matrix.Rotation(-ang, 3, 'Y'))
# ------------------------------------------------------------------ avant : pare-chocs, calandre, phares ronds, clignotants
boite((2.36, 0, 0.62), 0.07, W / 2 + 0.02, 0.09, 'Noir')
boite((2.44, 0, 0.66), 0.03, 0.30, 0.05, 'Noir')                      # renfort / treuil
plaque([(2.315, -0.42, 0.74), (2.315, 0.42, 0.74), (2.315, 0.42, 1.02), (2.315, -0.42, 1.02)][::-1], 'Noir')
for k in range(5):
    boite((2.325, 0, 0.78 + k * 0.055), 0.008, 0.41, 0.01, 'Chrome')
for cote in (-1, 1):
    a0, a1 = cylindre((2.30, cote * 0.62, 0.90), (1, 0, 0), 0.11, 0.05, 14, 'Chrome')
    cylindre((2.322, cote * 0.62, 0.90), (1, 0, 0), 0.085, 0.012, 14, 'Phare')
    boite((2.30, cote * 0.80, 0.74), 0.02, 0.06, 0.03, 'Clignotant')
    # feux arrière verticaux
    boite((-2.29, cote * 0.80, 0.96), 0.02, 0.06, 0.16, 'Feu')
# pare-chocs arrière + roue de secours sur la porte
boite((-2.35, 0, 0.62), 0.06, W / 2 + 0.02, 0.08, 'Noir')
cylindre((-2.40, 0.25, 1.0), (1, 0, 0), R_ROUE * 0.95, 0.24, 20, 'Caoutchouc')
cylindre((-2.525, 0.25, 1.0), (1, 0, 0), 0.2, 0.02, 12, 'Jante')
# ------------------------------------------------------------------ toit : galerie, snorkel
for y in (-W / 2 + 0.12, W / 2 - 0.12):
    boite((-0.75, y, 1.92), 1.25, 0.02, 0.02, 'Noir')
    for x in (-1.9, -0.75, 0.4):
        boite((x, y, 1.885), 0.02, 0.02, 0.03, 'Noir')
for x in (-1.6, -1.0, -0.4, 0.2):
    boite((x, 0, 1.92), 0.015, W / 2 - 0.12, 0.012, 'Noir')
cylindre((1.08, W / 2 + 0.035, 0.95), (0, 0, 1), 0.045, 0.6, 8, 'Noir')
cylindre((0.98, W / 2 + 0.035, 1.55), (0, 0, 1), 0.045, 0.6, 8, 'Noir')
boite((0.98, W / 2 + 0.035, 1.88), 0.08, 0.05, 0.04, 'Noir')
# ------------------------------------------------------------------ roues : pneus à crampons, jantes à 6 rayons
for xe in (XAV, XAR):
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
bpy.context.view_layer.objects.active = caisse
caisse.select_set(True); details.select_set(True)
with bpy.context.temp_override(active_object=caisse, selected_editable_objects=[caisse, details], selected_objects=[caisse, details]):
    bpy.ops.object.join()
caisse.name = 'Vehicule_4x4'
caisse.rotation_euler = (0, 0, -math.pi / 2)   # avant (+X) -> -Y Blender = +Z glTF (convention de vehicules_psp)
print('triangles', sum(len(p.vertices) - 2 for p in caisse.data.polygons))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True)
print('écrit', OUT)
