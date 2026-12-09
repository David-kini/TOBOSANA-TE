"""Abris d'un site de déplacés (ouest de Goma) : perches de bois et bâches plastique blanches ou bleues (SANS logo
d'organisation), abris d'herbe rapiécés, tente familiale, latrines, réservoirs d'eau, grande tente (distribution / soins).
Les bâches sont des grilles subdivisées et froissées (ondulations), lestées de pierres de lave.

Usage : python abris_camp.py -- --textures ASSETS/source/polyhaven/textures --out ASSETS/models/buildings/camp [--render dir] [--only N]
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import maisons_africaines as M  # noqa: E402
from maisons_africaines import Ctx, box, cyl, rock, roof_cone, jerrycan, three_stone_fire, new_obj, roof_lean_to  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

M.MATS.update({
    "bache_blanche": (None, 1.0, (0.66, 0.65, 0.61), 0.6, 0.0),
    "bache_grise":   (None, 1.0, (0.46, 0.46, 0.43), 0.65, 0.0),
    "bache_bleue":   (None, 1.0, (0.10, 0.28, 0.55), 0.5, 0.0),
    "bache_sale":    (None, 1.0, (0.50, 0.44, 0.38), 0.8, 0.0),
    "toile":         (None, 1.0, (0.52, 0.46, 0.35), 0.9, 0.0),
    "lave":          (None, 1.0, (0.09, 0.085, 0.08), 0.95, 0.0),
    "reservoir":     (None, 1.0, (0.85, 0.83, 0.78), 0.5, 0.0),
    "robinet":       (None, 1.0, (0.35, 0.36, 0.36), 0.4, 0.8),
})


def sheet(name, corners, nu, nv, mkey, amp=0.05, thick=0.012, sag=0.0):
    """Bâche : quadrilatère (4 coins) en grille nu x nv, froissée (ondulations aléatoires), affaissée au milieu (sag)."""
    a, b, c, d = [Vector(p) for p in corners]
    bm = bmesh.new()
    vs = []
    ph = [Ctx.rng.uniform(0, 6.28) for _ in range(4)]
    nu, nv = nu * 2, nv * 2
    for j in range(nv + 1):
        v = j / nv
        row = []
        for i in range(nu + 1):
            u = i / nu
            p = a.lerp(b, u).lerp(d.lerp(c, u), v)
            edge = min(u, 1 - u, v, 1 - v)
            w = min(1.0, edge * 6.0)
            # plis : ondulations fines + gonflement large + plis diagonaux (bâche tendue sur des perches)
            amp2 = amp * 2.2
            dz = amp2 * w * (math.sin(u * 17 + ph[0]) * math.sin(v * 11 + ph[1]) + 0.6 * math.sin(u * 37 + v * 23 + ph[2])
                             + 0.8 * math.sin(u * 5.0 + ph[3]) * math.sin(v * 3.0) + 0.5 * abs(math.sin((u - v) * 9.0 + ph[1])))
            dz -= sag * math.sin(u * math.pi) * math.sin(v * math.pi)
            dz += Ctx.rng.uniform(-amp, amp) * 0.25 * w
            row.append(bm.verts.new(p + Vector((0, 0, dz))))
        vs.append(row)
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    bm.normal_update()
    ob = new_obj(name, bm, [mkey])
    mod = ob.modifiers.new("e", "SOLIDIFY")
    mod.thickness = thick
    import bpy
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear()
    ob.data = me
    return ob


def pole(p0, p1, r=0.04, mkey="bois_brut"):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    L = d.length
    q = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    return cyl("perche", r, L, tuple((p0 + p1) / 2), mkey, seg=6, rot=q)


def lava_stones(xs, y, n=1):
    out = []
    for x in xs:
        out.append(rock("pierre_lave", Ctx.rng.uniform(0.1, 0.2), (x, y, 0.05), "lave"))
    return out


def a_frame(w, d, h, cover, front_key=None, door=True):
    """Abri en A : faîtage selon X (longueur w), bâche des deux côtés jusqu'au sol, pignon arrière fermé."""
    p = []
    hd = d / 2
    for x in (-w / 2, 0.0, w / 2):
        for s in (-1, 1):
            p.append(pole((x, s * hd, -0.3), (x, 0, h + 0.15)))
    p.append(pole((-w / 2 - 0.25, 0, h + 0.05), (w / 2 + 0.25, 0, h + 0.05)))
    for s in (-1, 1):
        corners = [(-w / 2 - 0.15, s * (hd + 0.15), 0.02), (w / 2 + 0.15, s * (hd + 0.15), 0.02), (w / 2 + 0.15, 0, h + 0.12), (-w / 2 - 0.15, 0, h + 0.12)]
        if s > 0:
            corners = [corners[1], corners[0], corners[3], corners[2]]
        p.append(sheet("bache", corners, 14, 8, cover, amp=0.05, sag=0.04))
        p += [rock("pierre_lave", Ctx.rng.uniform(0.1, 0.18), (x, s * (hd + 0.25), 0.05), "lave") for x in [-w / 2 + k * w / 4 for k in range(5)]]
        # cordes passées par-dessus la bâche (vent) et attachées à des piquets
        for x in (-w / 4, w / 4):
            p.append(pole((x, s * (hd + 0.6), 0.0), (x, s * 0.05, h + 0.22), 0.008, "corde"))
    # pignon arrière (x = +w/2) fermé, avant (x = -w/2) à moitié fermé avec un rabat
    back = front_key or cover
    p.append(_tri_sheet((w / 2 + 0.05, -hd, 0.0), (w / 2 + 0.05, hd, 0.0), (w / 2 + 0.05, 0, h), back))
    if door:
        p.append(_tri_sheet((-w / 2 - 0.05, -hd, 0.0), (-w / 2 - 0.05, -0.35, 0.0), (-w / 2 - 0.05, -0.05, h * 0.9), back))
        p.append(sheet("rabat", [(-w / 2 - 0.4, 0.2, 0.0), (-w / 2 - 0.25, 0.8, 0.0), (-w / 2 - 0.08, 0.35, h * 0.75), (-w / 2 - 0.12, -0.05, h * 0.8)], 4, 6, back, amp=0.04))
    return p


def _tri_sheet(a, b, c, mkey):
    bm = bmesh.new()
    v = [bm.verts.new(x) for x in (a, b, c)]
    bm.faces.new(v)
    bm.normal_update()
    return new_obj("pignon_bache", bm, [mkey])


# ---------------------------------------------------------------------------
def abri_01():
    """Abri en A, perches et bâche blanche, pierres de lave sur les bords."""
    p = a_frame(3.6, 2.8, 2.1, "bache_blanche")
    p += jerrycan((-2.3, 0.9, 0), 0.4) + jerrycan((-2.4, 1.3, 0), -0.3, "bleu_plastique")
    return p


def abri_02():
    """Abri en A rapiécé : bâche grise, pignon en bâche bleue, linge sur une corde."""
    p = a_frame(4.0, 3.0, 2.2, "bache_grise", front_key="bache_bleue")
    p.append(sheet("rapiecage", [(-0.6, -1.2, 0.8), (0.6, -1.2, 0.8), (0.6, -0.5, 1.6), (-0.6, -0.5, 1.6)], 4, 3, "bache_blanche", amp=0.03))
    p += [pole((-3.0, 1.6, 0), (-3.0, 1.6, 1.7), 0.03), pole((1.5, 2.4, 0), (1.5, 2.4, 1.7), 0.03), pole((-3.0, 1.6, 1.65), (1.5, 2.4, 1.65), 0.01, "corde")]
    for k in range(4):
        x = -2.6 + k * 1.0
        p.append(box("linge", (0.5, 0.02, 0.6), (x, 1.6 + 0.8 * (x + 3.0) / 4.5, 1.33), M.Ctx.rng.choice(["tissu_rouge", "tissu_jaune", "bache_bleue"])))
    return p


def abri_03():
    """Abri à murs droits (perches + bâche) et toit à un pan, bâche blanche et sale."""
    w, d, h = 3.4, 3.0, 1.9
    p = []
    for sx in (-1, 0, 1):
        for sy in (-1, 1):
            p.append(pole((sx * w / 2, sy * d / 2, -0.3), (sx * w / 2, sy * d / 2, h + (0.35 if sy < 0 else 0.0))))
    for (a, b, c, dd, key) in [((-w / 2, d / 2, 0), (w / 2, d / 2, 0), (w / 2, d / 2, h), (-w / 2, d / 2, h), "bache_sale"),
                               ((w / 2, -d / 2, 0), (w / 2, d / 2, 0), (w / 2, d / 2, h), (w / 2, -d / 2, h + 0.3), "bache_blanche"),
                               ((-w / 2, d / 2, 0), (-w / 2, -d / 2, 0), (-w / 2, -d / 2, h + 0.3), (-w / 2, d / 2, h), "bache_blanche"),
                               ((0.0, -d / 2, 0), (w / 2, -d / 2, 0), (w / 2, -d / 2, h + 0.3), (0.0, -d / 2, h + 0.3), "bache_blanche")]:
        p.append(sheet("mur", [a, b, c, dd], 8, 6, key, amp=0.03))
    p.append(sheet("toit", [(-w / 2 - 0.3, -d / 2 - 0.3, h + 0.4), (w / 2 + 0.3, -d / 2 - 0.3, h + 0.4), (w / 2 + 0.3, d / 2 + 0.3, h - 0.05), (-w / 2 - 0.3, d / 2 + 0.3, h - 0.05)], 10, 8, "bache_blanche", amp=0.05, sag=0.08))
    p += [rock("pierre_lave", 0.15, (Ctx.rng.uniform(-1.4, 1.4), Ctx.rng.uniform(-1.2, 1.2), h + 0.25), "lave") for _ in range(4)]
    p += three_stone_fire((-1.0, -2.6, 0))
    return p


def abri_04():
    """Case d'herbe arrondie, recouverte en partie d'une bâche (abri de fortune)."""
    p = [cyl("murs_herbe", 1.6, 1.3, (0, 0, 0.6), "chaume_clair", seg=18, r2=1.5)]
    p += roof_cone(1.55, 1.25, 1.2, 0.3, thick=0.2, seg=24)
    p.append(sheet("bache", [(-1.9, -1.0, 1.0), (1.9, -1.0, 1.0), (1.2, 0.9, 2.45), (-1.2, 0.9, 2.45)], 10, 6, "bache_blanche", amp=0.06))
    p.append(box("entree", (0.8, 0.05, 1.1), (0, -1.6, 0.55), "pise_sombre"))
    return p


def tente_01():
    """Tente familiale en toile (faîtage, deux mâts, haubans)."""
    w, d, h = 4.2, 3.2, 2.3
    p = []
    for s in (-1, 1):
        corners = [(-w / 2, s * d / 2, 0.55), (w / 2, s * d / 2, 0.55), (w / 2, 0, h), (-w / 2, 0, h)]
        if s > 0:
            corners = [corners[1], corners[0], corners[3], corners[2]]
        p.append(sheet("toit", corners, 10, 6, "toile", amp=0.03, sag=0.05))
        p.append(sheet("muret", [(-w / 2, s * d / 2, 0.0), (w / 2, s * d / 2, 0.0), (w / 2, s * d / 2, 0.58), (-w / 2, s * d / 2, 0.58)][::(1 if s < 0 else -1)], 8, 2, "toile", amp=0.02))
    p.append(_tri_sheet((w / 2, -d / 2, 0.55), (w / 2, d / 2, 0.55), (w / 2, 0, h), "toile"))
    p.append(box("pignon_bas", (0.02, d, 0.58), (w / 2, 0, 0.29), "toile"))
    for x in (-w / 2, w / 2):
        p.append(pole((x, 0, 0), (x, 0, h + 0.2), 0.035, "robinet"))
        for s in (-1, 1):
            p.append(pole((x, 0, h), (x + (0.6 if x > 0 else -0.6), s * 1.2, 0), 0.006, "corde"))
    p.append(sheet("porte", [(-w / 2 - 0.02, -0.9, 0.0), (-w / 2 - 0.02, 0.9, 0.0), (-w / 2 - 0.02, 0.0, h - 0.1), (-w / 2 - 0.02, -0.4, h - 0.2)], 4, 6, "toile", amp=0.02))
    return p


def latrines():
    """Bloc de 4 latrines : cadre en bois, murs en bâche, toit de tôle, dalle en ciment, marche."""
    n, cw, d, h = 4, 1.2, 1.4, 2.0
    w = n * cw
    p = [box("dalle", (w + 0.3, d + 0.3, 0.3), (0, 0, 0.05), "ciment")]
    for k in range(n + 1):
        x = -w / 2 + k * cw
        for s in (-1, 1):
            p.append(box("montant", (0.07, 0.07, h + 0.3), (x, s * d / 2, (h + 0.3) / 2), "bois_brut"))
    p.append(sheet("dos", [(w / 2, d / 2, 0.2), (-w / 2, d / 2, 0.2), (-w / 2, d / 2, h), (w / 2, d / 2, h)], 12, 4, "bache_blanche", amp=0.02))
    for x in (-w / 2, w / 2):
        p.append(sheet("cote", [(x, -d / 2, 0.2), (x, d / 2, 0.2), (x, d / 2, h), (x, -d / 2, h)][::(1 if x > 0 else -1)], 4, 4, "bache_blanche", amp=0.02))
    for k in range(n):
        x0 = -w / 2 + k * cw
        p.append(box("porte", (cw - 0.12, 0.03, 1.7), (x0 + cw / 2, -d / 2 - 0.02, 1.07), Ctx.rng.choice(["bache_bleue", "bache_grise", "planches"])))
    p += roof_lean_to(w, d, h + 0.35, h + 0.1, 0.25, "tole")
    p.append(box("marche", (w, 0.5, 0.15), (0, -d / 2 - 0.4, 0.02), "ciment"))
    return p


def reservoir():
    """Point d'eau : plateforme en bois, deux réservoirs en plastique, rampe de robinets et dalle d'écoulement."""
    p = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.append(box("pied", (0.15, 0.15, 2.0), (sx * 1.6, sy * 0.8, 1.0), "bois_brut"))
    p.append(box("plateau", (3.6, 2.0, 0.15), (0, 0, 2.05), "planches"))
    for x in (-0.9, 0.9):
        p.append(cyl("cuve", 0.85, 1.6, (x, 0, 2.95), "reservoir", seg=20))
        p.append(cyl("couvercle", 0.3, 0.1, (x, 0, 3.8), "bleu_plastique", seg=12))
    p.append(pole((0, 0.4, 2.0), (0, 0.4, 0.9), 0.04, "robinet"))
    p.append(pole((-2.2, 1.6, 0.9), (2.2, 1.6, 0.9), 0.04, "robinet"))
    p.append(pole((0, 0.4, 0.9), (0, 1.6, 0.9), 0.04, "robinet"))
    for k in range(6):
        x = -1.9 + k * 0.76
        p.append(box("robinet", (0.05, 0.12, 0.05), (x, 1.68, 0.85), "robinet"))
        p += jerrycan((x, 2.0, 0.0), Ctx.rng.uniform(-0.5, 0.5), Ctx.rng.choice(["jaune_plastique", "jaune_plastique", "bleu_plastique"]))
    p.append(box("dalle", (4.8, 1.4, 0.12), (0, 1.9, 0.0), "ciment"))
    return p


def grande_tente():
    """Grande tente (distribution ou soins) : armature de poteaux, toit de bâche à deux pans, côtés ouverts."""
    w, d, h, rise = 10.0, 6.0, 2.4, 1.3
    p = []
    for k in range(6):
        x = -w / 2 + k * w / 5
        for s in (-1, 1):
            p.append(pole((x, s * d / 2, 0), (x, s * d / 2, h), 0.06))
        p.append(pole((x, 0, 0), (x, 0, h + rise), 0.06))
    for s in (-1, 1):
        corners = [(-w / 2 - 0.3, s * (d / 2 + 0.4), h - 0.15), (w / 2 + 0.3, s * (d / 2 + 0.4), h - 0.15), (w / 2 + 0.3, 0, h + rise + 0.05), (-w / 2 - 0.3, 0, h + rise + 0.05)]
        if s > 0:
            corners = [corners[1], corners[0], corners[3], corners[2]]
        p.append(sheet("toit", corners, 20, 8, "bache_blanche", amp=0.06, sag=0.12))
    p.append(sheet("fond", [(w / 2, d / 2, 0), (-w / 2, d / 2, 0), (-w / 2, d / 2, h), (w / 2, d / 2, h)], 16, 4, "bache_grise", amp=0.03))
    for k in range(3):
        p.append(box("table", (1.8, 0.8, 0.05), (-3 + k * 3, 0.8, 0.8), "planches"))
        for sx in (-0.8, 0.8):
            for sy in (-0.35, 0.35):
                p.append(box("pied", (0.05, 0.05, 0.78), (-3 + k * 3 + sx, 0.8 + sy, 0.39), "bois_brut"))
    for k in range(8):
        p.append(box("sac", (0.5, 0.35, 0.22), (3.4 + (k % 2) * 0.55, 1.5, 0.11 + (k // 2) * 0.23), "toile"))
    return p


CAMP = [
    ("abri_bache_01", abri_01), ("abri_bache_02_rapiece", abri_02), ("abri_bache_03_murs", abri_03), ("abri_herbe_bache", abri_04),
    ("tente_familiale", tente_01), ("latrines_bloc", latrines), ("point_eau_reservoirs", reservoir), ("grande_tente", grande_tente),
]

if __name__ == "__main__":
    M.HOUSES[:] = CAMP
    M.main()
