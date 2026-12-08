"""
vehicules_ville.py : véhicules civils génériques (sans marque ni logo) pour la ville et le village de Kivunda-Nord.

4x4 blanc à pare-buffle et galerie, pick-up, taxi (berline break), moto 125 cm3 avec porte-bagages.
Carrosserie obtenue par extrusion d'un profil latéral puis chanfreinée ; passages de roues creusés ; vitres,
phares, pare-chocs, rétroviseurs et salissures de terre rouge en bas de caisse.

Repère : origine au sol au centre du véhicule, avant vers y- (Blender), donc vers +Z dans Godot après export.
Utilisation : python vehicules_ville.py --textures ASSETS/source/polyhaven/textures --out ASSETS/models/vehicles/ville [--render DOSSIER]
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import maisons_africaines as M  # noqa: E402
from maisons_africaines import box, cyl, mat, apply_boolean, Ctx, MATS  # noqa: E402
import bpy  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Vector, Matrix  # noqa: E402

MATS.update({
    "carrosserie_blanche": (None, 1.0, (0.80, 0.81, 0.80), 0.32, 0.0),
    "carrosserie_jaune":   (None, 1.0, (0.85, 0.62, 0.06), 0.35, 0.0),
    "carrosserie_bleue":   (None, 1.0, (0.10, 0.22, 0.48), 0.35, 0.0),
    "carrosserie_rouge":   (None, 1.0, (0.55, 0.06, 0.05), 0.35, 0.0),
    "carrosserie_grise":   (None, 1.0, (0.38, 0.39, 0.40), 0.40, 0.2),
    "caoutchouc":          (None, 1.0, (0.025, 0.025, 0.025), 0.9, 0.0),
    "jante":               (None, 1.0, (0.55, 0.56, 0.56), 0.35, 0.8),
    "chrome":              (None, 1.0, (0.75, 0.75, 0.75), 0.15, 1.0),
    "noir_mat":            (None, 1.0, (0.04, 0.04, 0.04), 0.7, 0.0),
    "vitre_auto":          (None, 1.0, (0.03, 0.045, 0.05), 0.05, 0.2),
    "phare":               (None, 1.0, (0.55, 0.60, 0.62), 0.05, 0.6),
    "feu_rouge":           (None, 1.0, (0.60, 0.02, 0.02), 0.2, 0.0),
    "feu_orange":          (None, 1.0, (0.85, 0.40, 0.02), 0.2, 0.0),
    "boue":                ("red_plaster_weathered", 1.2, (0.55, 0.32, 0.20), 1.0, 0.0),
    "siege":               (None, 1.0, (0.08, 0.07, 0.06), 0.8, 0.0),
    "plaque":              (None, 1.0, (0.92, 0.90, 0.75), 0.5, 0.0),
})


def profile_solid(name, pts, width, mkey, bevel=0.05, x0=None):
    """Extrusion selon x d'un profil (y, z) ; arêtes chanfreinées."""
    bm = bmesh.new()
    xa = -width / 2 if x0 is None else x0
    vs = [bm.verts.new((xa, y, z)) for (y, z) in pts]
    f = bm.faces.new(vs)
    bm.normal_update()
    if f.normal.x > 0:
        f.normal_flip()
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    nv = [g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=Vector((width, 0, 0)), verts=nv)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
    return M.new_obj(name, bm, [mkey])


def quad(name, pts, mkey, thick=0.01):
    return M._solid_from_faces(name, pts, [tuple(range(len(pts)))], mkey, thick)


def wheel(x, y, r, wdt, side, rim_key="jante", hub_r=None):
    R = Matrix.Rotation(math.pi / 2, 4, "Y")
    parts = [cyl("pneu", r, wdt, (x, y, r), "caoutchouc", seg=24, rot=R)]
    parts.append(cyl("flanc", r * 0.78, wdt + 0.01, (x, y, r), "caoutchouc", seg=24, rot=R))
    parts.append(cyl("jante", (hub_r or r * 0.6), 0.05, (x + side * (wdt / 2 - 0.01), y, r), rim_key, seg=16, rot=R))
    parts.append(cyl("moyeu", r * 0.18, 0.07, (x + side * (wdt / 2 + 0.01), y, r), "chrome", seg=10, rot=R))
    for k in range(6):
        a = k * math.pi / 3
        parts.append(cyl("ecrou", 0.018, 0.05, (x + side * (wdt / 2 + 0.01), y + math.cos(a) * r * 0.32, r + math.sin(a) * r * 0.32), "chrome", seg=6, rot=R))
    return parts


def arch_cutters(ys, r, width, zc):
    R = Matrix.Rotation(math.pi / 2, 4, "Y")
    return [cyl("cut", r, width + 0.4, (0, y, zc), "noir_mat", seg=24, rot=R) for y in ys]


def side_windows(width, segs, mkey="vitre_auto"):
    """segs : liste de polygones (y, z) ; posés juste à l'extérieur des deux flancs."""
    parts = []
    for s in (-1, 1):
        x = s * (width / 2 + 0.006)
        for poly in segs:
            pts = [(x, y, z) for (y, z) in poly]
            if s < 0:
                pts = pts[::-1]
            parts.append(quad("vitre", pts, mkey, 0.008))
    return parts


def mud(width, pts, mkey="boue"):
    """Salissures de terre rouge sur le bas de caisse (bande légèrement en saillie)."""
    parts = []
    for s in (-1, 1):
        x = s * (width / 2 + 0.004)
        p3 = [(x, y, z) for (y, z) in pts]
        if s < 0:
            p3 = p3[::-1]
        parts.append(quad("boue", p3, mkey, 0.006))
    return parts


def lights(width, y_front, y_rear, z_f, z_r, xf=0.62, wf=0.28, hf=0.16):
    p = []
    for s in (-1, 1):
        p.append(box("phare", (wf, 0.05, hf), (s * xf, y_front - 0.01, z_f), "phare"))
        p.append(box("clignotant", (0.1, 0.05, 0.08), (s * (xf + wf / 2 + 0.07), y_front + 0.01, z_f), "feu_orange"))
        p.append(box("feu", (0.14, 0.05, 0.26), (s * (width / 2 - 0.1), y_rear + 0.01, z_r), "feu_rouge"))
    return p


def mirrors(width, y, z):
    p = []
    for s in (-1, 1):
        p.append(box("bras_retro", (0.16, 0.04, 0.04), (s * (width / 2 + 0.06), y, z), "noir_mat"))
        p.append(box("retro", (0.06, 0.12, 0.18), (s * (width / 2 + 0.15), y + 0.02, z + 0.05), "noir_mat"))
    return p


def plate(y, z, side):
    return [box("plaque", (0.52, 0.02, 0.12), (0, y + side * 0.01, z), "plaque")]


# ---------------------------------------------------------------------------
def vehicule_4x4():
    """4x4 blanc (type véhicule d'ONG ou d'administration, sans logo) : pare-buffle, galerie, roue de secours, snorkel."""
    W, L = 1.92, 4.9
    yf, yr = -L / 2, L / 2
    prof = [(yf, 0.42), (yf, 1.05), (yf + 0.12, 1.16), (-1.05, 1.22), (-0.62, 1.86), (yr - 0.12, 1.9), (yr, 1.82), (yr, 0.42)]
    body = profile_solid("caisse", prof, W, "carrosserie_blanche", bevel=0.06)
    wy = (-1.45, 1.42)
    body = apply_boolean(body, arch_cutters(wy, 0.47, W, 0.42))
    p = [body]
    # bas de caisse noir + élargisseurs d'ailes
    p.append(box("bas", (W + 0.02, L - 0.3, 0.18), (0, 0, 0.42), "noir_mat"))
    for y in wy:
        for s in (-1, 1):
            p.append(box("aile", (0.06, 1.1, 0.08), (s * (W / 2 + 0.01), y, 0.93), "noir_mat"))
    for y in wy:
        for s in (-1, 1):
            p += wheel(s * (W / 2 - 0.15), y, 0.40, 0.3, s)
    # vitres
    p += side_windows(W, [[(-0.95, 1.28), (0.55, 1.28), (0.55, 1.79), (-0.6, 1.79)],
                          [(0.68, 1.28), (1.55, 1.28), (1.55, 1.81), (0.68, 1.81)],
                          [(1.68, 1.28), (yr - 0.18, 1.28), (yr - 0.18, 1.8), (1.68, 1.81)]])
    # pare-brise sur le pan incliné
    def on_slope(z):
        return -1.05 + (z - 1.22) / (1.86 - 1.22) * (1.05 - 0.62)
    p.append(quad("pare_brise", [(-0.82, on_slope(1.28) - 0.012, 1.28), (0.82, on_slope(1.28) - 0.012, 1.28), (0.78, on_slope(1.8) - 0.012, 1.8), (-0.78, on_slope(1.8) - 0.012, 1.8)][::-1], "vitre_auto", 0.008))
    p.append(quad("lunette", [(-0.75, yr + 0.008, 1.28), (0.75, yr + 0.008, 1.28), (0.75, yr + 0.008, 1.75), (-0.75, yr + 0.008, 1.75)], "vitre_auto", 0.008))
    # calandre, pare-chocs, pare-buffle
    p.append(box("calandre", (1.0, 0.04, 0.3), (0, yf - 0.01, 0.88), "noir_mat"))
    for i in range(5):
        p.append(box("lame", (1.0, 0.05, 0.025), (0, yf - 0.03, 0.76 + i * 0.06), "chrome"))
    p += lights(W, yf, yr, 0.9, 1.0)
    p.append(box("pc_av", (W + 0.06, 0.2, 0.24), (0, yf - 0.06, 0.52), "noir_mat"))
    p.append(box("pc_ar", (W + 0.02, 0.16, 0.22), (0, yr + 0.05, 0.52), "noir_mat"))
    R = Matrix.Rotation(math.pi / 2, 4, "Y")
    for z in (0.62, 1.0):
        p.append(cyl("buffle_h", 0.035, W - 0.3, (0, yf - 0.28, z), "metal_peint" if "metal_peint" in MATS else "noir_mat", seg=8, rot=R))
    for s in (-1, 1):
        for x in (0.35, 0.75):
            p.append(cyl("buffle_v", 0.035, 0.62, (s * x, yf - 0.28, 0.71), "noir_mat", seg=8))
    # galerie de toit
    for s in (-1, 1):
        p.append(box("rail", (0.04, 2.8, 0.04), (s * 0.82, 0.9, 2.04), "noir_mat"))
        for y in (-0.4, 0.5, 1.4, 2.2):
            p.append(box("pied", (0.04, 0.04, 0.14), (s * 0.82, y, 1.96), "noir_mat"))
    for y in (-0.4, 0.2, 0.8, 1.4, 2.0):
        p.append(box("traverse", (1.66, 0.04, 0.03), (0, y, 2.05), "noir_mat"))
    p.append(box("bache", (1.2, 1.0, 0.35), (0, 1.3, 2.25), "bleu_plastique"))
    # roue de secours, snorkel, antenne, rétros, plaques
    p += [cyl("secours", 0.38, 0.26, (0, yr + 0.22, 1.12), "caoutchouc", seg=24, rot=Matrix.Rotation(math.pi / 2, 4, "X"))]
    p.append(cyl("secours_j", 0.22, 0.27, (0, yr + 0.22, 1.12), "jante", seg=16, rot=Matrix.Rotation(math.pi / 2, 4, "X")))
    p.append(box("snorkel", (0.12, 0.12, 0.95), (W / 2 + 0.05, -1.05, 1.45), "noir_mat"))
    p.append(box("snorkel_t", (0.14, 0.24, 0.12), (W / 2 + 0.05, -1.12, 1.95), "noir_mat"))
    p.append(cyl("antenne", 0.008, 1.2, (-W / 2 + 0.1, -1.6, 1.75), "noir_mat", seg=4))
    p += mirrors(W, -0.85, 1.3)
    p += plate(yf - 0.17, 0.52, -1) + plate(yr + 0.14, 0.75, 1)
    # poignées
    for s in (-1, 1):
        for y in (-0.2, 0.9):
            p.append(box("poignee", (0.03, 0.16, 0.04), (s * (W / 2 + 0.02), y, 1.15), "noir_mat"))
    p += mud(W, [(yf + 0.05, 0.45), (yr - 0.05, 0.45), (yr - 0.05, 0.75), (1.0, 0.62), (0.0, 0.7), (-1.0, 0.6), (yf + 0.05, 0.72)])
    return p


def pickup():
    """Pick-up double cabine gris, benne ouverte avec bidons et sacs."""
    W, L = 1.85, 5.3
    yf, yr = -L / 2, L / 2
    cab = [(yf, 0.42), (yf, 1.02), (yf + 0.12, 1.12), (-1.35, 1.18), (-0.9, 1.8), (0.55, 1.82), (0.62, 1.75), (0.62, 0.42)]
    body = profile_solid("cabine", cab, W, "carrosserie_grise", bevel=0.05)
    bed = profile_solid("benne", [(0.66, 0.42), (0.66, 1.12), (yr, 1.12), (yr, 0.42)], W, "carrosserie_grise", bevel=0.03)
    inner = box("creux", (W - 0.12, L / 2 - 0.85, 0.7), (0, (0.72 + yr - 0.06) / 2 + 0.0, 1.17), "carrosserie_grise")
    bed = apply_boolean(bed, [inner])
    wy = (-1.6, 1.65)
    body = apply_boolean(body, arch_cutters(wy[:1], 0.46, W, 0.4))
    bed = apply_boolean(bed, arch_cutters(wy[1:], 0.46, W, 0.4))
    p = [body, bed, box("bas", (W + 0.02, L - 0.4, 0.16), (0, 0, 0.42), "noir_mat")]
    for y in wy:
        for s in (-1, 1):
            p += wheel(s * (W / 2 - 0.15), y, 0.38, 0.27, s)

    def on_slope(z):
        return -1.35 + (z - 1.18) / (1.8 - 1.18) * 0.45
    p += side_windows(W, [[(-1.25, 1.24), (-0.25, 1.24), (-0.25, 1.74), (-0.95, 1.74)], [(-0.12, 1.24), (0.5, 1.24), (0.5, 1.76), (-0.12, 1.76)]])
    p.append(quad("pare_brise", [(-0.78, on_slope(1.24) - 0.012, 1.24), (0.78, on_slope(1.24) - 0.012, 1.24), (0.74, on_slope(1.74) - 0.012, 1.74), (-0.74, on_slope(1.74) - 0.012, 1.74)][::-1], "vitre_auto", 0.008))
    p.append(quad("lunette", [(-0.6, 0.628, 1.3), (0.6, 0.628, 1.3), (0.6, 0.628, 1.68), (-0.6, 0.628, 1.68)], "vitre_auto", 0.008))
    p.append(box("calandre", (1.0, 0.04, 0.28), (0, yf - 0.01, 0.86), "noir_mat"))
    p += lights(W, yf, yr, 0.88, 0.95)
    p.append(box("pc_av", (W + 0.04, 0.18, 0.22), (0, yf - 0.05, 0.52), "chrome"))
    p.append(box("pc_ar", (W, 0.14, 0.18), (0, yr + 0.04, 0.5), "chrome"))
    p += mirrors(W, -1.15, 1.25)
    p += plate(yf - 0.15, 0.52, -1) + plate(yr + 0.12, 0.72, 1)
    # chargement
    p += M.jerrycan((-0.5, 1.4, 0.75), 0.2) + M.jerrycan((-0.1, 1.5, 0.75), -0.3)
    p.append(box("sac", (0.6, 0.4, 0.3), (0.45, 1.9, 0.92), "corde"))
    p.append(box("sac2", (0.6, 0.4, 0.3), (0.4, 2.3, 0.92), "corde"))
    p += mud(W, [(yf + 0.05, 0.45), (yr - 0.05, 0.45), (yr - 0.05, 0.68), (0.0, 0.62), (yf + 0.05, 0.7)])
    return p


def taxi():
    """Taxi (berline break) jaune à bande bleue, porte-bagages chargé."""
    W, L = 1.72, 4.45
    yf, yr = -L / 2, L / 2
    prof = [(yf, 0.36), (yf, 0.78), (yf + 0.1, 0.86), (-1.05, 0.95), (-0.45, 1.45), (yr - 0.25, 1.47), (yr - 0.05, 1.38), (yr, 0.95), (yr, 0.36)]
    body = profile_solid("caisse", prof, W, "carrosserie_jaune", bevel=0.07)
    wy = (-1.35, 1.35)
    body = apply_boolean(body, arch_cutters(wy, 0.37, W, 0.32))
    p = [body]
    for y in wy:
        for s in (-1, 1):
            p += wheel(s * (W / 2 - 0.13), y, 0.31, 0.2, s, hub_r=0.2)

    def on_slope(z):
        return -1.05 + (z - 0.95) / (1.45 - 0.95) * 0.6
    p += side_windows(W, [[(-0.9, 1.0), (0.2, 1.0), (0.2, 1.4), (-0.48, 1.41)], [(0.32, 1.0), (1.2, 1.0), (1.2, 1.42), (0.32, 1.42)], [(1.32, 1.0), (yr - 0.12, 1.0), (yr - 0.25, 1.4), (1.32, 1.42)]])
    p.append(quad("pare_brise", [(-0.7, on_slope(1.0) - 0.012, 1.0), (0.7, on_slope(1.0) - 0.012, 1.0), (0.64, on_slope(1.41) - 0.012, 1.41), (-0.64, on_slope(1.41) - 0.012, 1.41)][::-1], "vitre_auto", 0.008))
    p.append(quad("lunette", [(-0.6, yr + 0.004, 1.0), (0.6, yr + 0.004, 1.0), (0.58, yr - 0.03, 1.33), (-0.58, yr - 0.03, 1.33)], "vitre_auto", 0.008))
    p += mud(W, [(yf + 0.05, 0.62), (yr - 0.05, 0.62), (yr - 0.05, 0.74), (yf + 0.05, 0.74)], "carrosserie_bleue")
    p.append(box("calandre", (0.8, 0.04, 0.16), (0, yf - 0.01, 0.65), "noir_mat"))
    p += lights(W, yf, yr, 0.7, 0.85, xf=0.55, wf=0.3, hf=0.12)
    p.append(box("pc_av", (W + 0.02, 0.14, 0.18), (0, yf - 0.04, 0.45), "carrosserie_grise"))
    p.append(box("pc_ar", (W, 0.12, 0.18), (0, yr + 0.03, 0.45), "carrosserie_grise"))
    p += mirrors(W, -0.85, 1.05)
    p += plate(yf - 0.12, 0.45, -1) + plate(yr + 0.1, 0.62, 1)
    # porte-bagages + chargement (valise, sacs)
    for s in (-1, 1):
        p.append(box("rail", (0.03, 1.9, 0.03), (s * 0.62, 0.55, 1.55), "noir_mat"))
    for y in (-0.3, 0.4, 1.1):
        p.append(box("traverse", (1.3, 0.03, 0.03), (0, y, 1.57), "noir_mat"))
    p.append(box("valise", (0.8, 0.55, 0.3), (-0.15, 0.2, 1.73), "tissu_rouge"))
    p.append(box("sac", (0.7, 0.5, 0.35), (0.2, 0.9, 1.75), "corde"))
    p.append(box("taxi", (0.5, 0.15, 0.16), (0, -0.55, 1.55), "panneau_blanc" if "panneau_blanc" in MATS else "phare"))
    p += mud(W, [(yf + 0.05, 0.38), (yr - 0.05, 0.38), (yr - 0.05, 0.5), (yf + 0.05, 0.52)])
    return p


def moto():
    """Moto 125 cm3 rouge type « taxi-moto », porte-bagages arrière, garde-boue."""
    p = []
    r = 0.31
    yf, yr = -0.68, 0.66
    R = Matrix.Rotation(math.pi / 2, 4, "Y")
    for y in (yf, yr):
        p.append(cyl("pneu", r, 0.09, (0, y, r), "caoutchouc", seg=24, rot=R))
        ring = cyl("jante", r * 0.74, 0.05, (0, y, r), "chrome", seg=24, rot=R)
        p.append(apply_boolean(ring, [cyl("c", r * 0.64, 0.3, (0, y, r), "chrome", seg=24, rot=R)]))
        p.append(cyl("moyeu", 0.06, 0.13, (0, y, r), "jante", seg=10, rot=R))
        for k in range(5):
            a = k * 2 * math.pi / 5
            p.append(box("branche", (0.02, 0.04, r * 0.6), (0, y + math.sin(a) * r * 0.33, r + math.cos(a) * r * 0.33), "jante", rot=Matrix.Rotation(a, 4, "X")))
    # fourche, cadre, réservoir, selle
    p.append(_tube(Vector((0, yf, r)), Vector((0, yf + 0.25, 0.98)), 0.025, "chrome"))
    p.append(_tube(Vector((0, yf + 0.25, 0.98)), Vector((0, 0.15, 0.55)), 0.03, "noir_mat"))
    p.append(_tube(Vector((0, 0.15, 0.55)), Vector((0, yr, r)), 0.03, "noir_mat"))
    p.append(_tube(Vector((0, 0.0, 0.85)), Vector((0, yr - 0.1, 0.7)), 0.025, "noir_mat"))
    p.append(box("reservoir", (0.26, 0.42, 0.2), (0, -0.2, 0.9), "carrosserie_rouge"))
    p.append(box("caches", (0.22, 0.4, 0.22), (0, 0.25, 0.7), "carrosserie_rouge"))
    p.append(box("selle", (0.26, 0.7, 0.1), (0, 0.22, 0.88), "siege"))
    p.append(box("moteur", (0.22, 0.32, 0.28), (0, 0.0, 0.42), "jante"))
    p.append(_tube(Vector((0.13, 0.05, 0.32)), Vector((0.13, yr + 0.1, 0.45)), 0.035, "chrome"))
    p.append(box("porte_bagages", (0.3, 0.38, 0.03), (0, yr - 0.05, 0.92), "noir_mat"))
    p.append(box("garde_boue_av", (0.12, 0.4, 0.04), (0, yf, r + 0.36), "carrosserie_rouge"))
    p.append(box("garde_boue_ar", (0.14, 0.4, 0.04), (0, yr + 0.05, r + 0.34), "noir_mat"))
    p.append(_tube(Vector((-0.36, yf + 0.3, 1.08)), Vector((0.36, yf + 0.3, 1.08)), 0.015, "chrome"))
    for s in (-1, 1):
        p.append(box("poignee", (0.1, 0.04, 0.04), (s * 0.33, yf + 0.3, 1.08), "caoutchouc"))
        p.append(_tube(Vector((s * 0.2, yf + 0.3, 1.08)), Vector((s * 0.26, yf + 0.25, 1.26)), 0.008, "chrome"))
        p.append(box("retro", (0.08, 0.02, 0.06), (s * 0.26, yf + 0.25, 1.28), "chrome"))
    p.append(cyl("phare", 0.08, 0.08, (0, yf + 0.18, 1.0), "phare", seg=16, rot=Matrix.Rotation(math.pi / 2, 4, "X")))
    p.append(box("feu", (0.1, 0.03, 0.05), (0, yr + 0.25, 0.68), "feu_rouge"))
    p.append(box("bequille", (0.02, 0.02, 0.32), (0.12, 0.1, 0.16), "noir_mat", rot=Matrix.Rotation(0.4, 4, "Y")))
    return p


def _tube(a, b, r, key):
    d = b - a
    q = d.to_track_quat("Z", "Y")
    return cyl("tube", r, d.length, (a + b) / 2, key, seg=8, rot=q.to_matrix().to_4x4())


VEHICULES = [
    ("vehicule_4x4_blanc", vehicule_4x4),
    ("pickup_gris", pickup),
    ("taxi_break", taxi),
    ("moto_125", moto),
]


def main():
    import argparse
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--textures", default="")
    ap.add_argument("--out", default=os.path.join(os.getcwd(), "vehicules_export"))
    ap.add_argument("--render", default="")
    ap.add_argument("--only", type=int, default=0)
    ap.add_argument("--samples", type=int, default=32)
    a, _ = ap.parse_known_args(argv)
    Ctx.tex_dir = os.path.abspath(a.textures) if a.textures and os.path.isdir(a.textures) else ""
    MATS.setdefault("metal_peint", (None, 1.0, (0.22, 0.24, 0.25), 0.55, 0.7))
    MATS.setdefault("panneau_blanc", (None, 1.0, (0.88, 0.88, 0.85), 0.6, 0.0))
    for i, (name, fn) in enumerate(VEHICULES, start=1):
        if a.only and a.only != i:
            continue
        M.clear_scene()
        Ctx.rng = M.random.Random(500 + i)
        parts = fn()
        ob = M.join(parts, name)
        M.world_uv(ob)
        for poly in ob.data.polygons:
            poly.use_smooth = False
        tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        path = M.export_gltf(ob, a.out)
        print(f"{name}: {tris} triangles -> {path}", flush=True)
        if a.render:
            os.makedirs(a.render, exist_ok=True)
            M.setup_render(ob, samples=a.samples)
            cam = bpy.context.scene.camera
            cam.data.lens = 35
            ctr = Vector((0, 0, 0.8 if name != "moto_125" else 0.6))
            dist = 9.0 if name != "moto_125" else 3.6
            cam.location = ctr + Vector((-dist * 0.62, -dist * 0.78, dist * 0.22))
            cam.rotation_euler = (ctr - cam.location).to_track_quat("-Z", "Y").to_euler()
            M.render(os.path.join(os.path.abspath(a.render), name + ".png"))


if __name__ == "__main__":
    main()
