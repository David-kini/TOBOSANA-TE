"""Embarcations du lac Kivu (génériques, sans marque) : pirogue monoxyle, grande barque en planches à moteur hors-bord,
pirogue de pêche avec perches. Export glTF dans ASSETS/models/vehicles/lac.

Usage : python bateaux_lac.py -- --textures ASSETS/source/polyhaven/textures --out ASSETS/models/vehicles/lac [--render dir] [--only N]
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import maisons_africaines as M  # noqa: E402
from maisons_africaines import Ctx, box, cyl, new_obj, jerrycan  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Matrix  # noqa: E402

M.MATS.update({
    "bois_coque": ("weathered_planks", 1.6, (0.75, 0.62, 0.50), 0.85, 0.0),
    "bois_sombre": ("rough_wood", 1.2, (0.55, 0.45, 0.38), 0.9, 0.0),
    "peinture_bleue": ("rough_wood", 1.2, (0.30, 0.45, 0.70), 0.8, 0.0),
    "moteur": (None, 1.0, (0.12, 0.12, 0.13), 0.4, 0.5),
    "filet": (None, 1.0, (0.25, 0.32, 0.30), 1.0, 0.0),
})


def hull(name, L, W, H, mkey, rows=14, cols=10, flat=0.35):
    """Coque ouverte : demi-ellipsoïde allongé, pointu aux deux bouts, creusé (épaisseur par Solidify)."""
    bm = bmesh.new()
    vs = []
    for i in range(rows + 1):
        u = i / rows
        x = (u - 0.5) * L
        taper = math.sin(math.pi * u) ** 0.7
        row = []
        for j in range(cols + 1):
            a = math.pi * j / cols         # 0..pi : bord gauche -> fond -> bord droit
            y = math.cos(a) * W / 2 * taper
            z = H - math.sin(a) * H * (0.4 + 0.6 * taper) * (1 - flat * math.sin(a) ** 4)
            z += 0.12 * (2 * u - 1) ** 4 * H * 2   # étrave et poupe relevées
            row.append(bm.verts.new((x, y, z)))
        vs.append(row)
    for i in range(rows):
        for j in range(cols):
            bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
    bm.normal_update()
    ob = new_obj(name, bm, [mkey])
    mod = ob.modifiers.new("e", "SOLIDIFY")
    mod.thickness = 0.05
    import bpy
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear()
    ob.data = me
    return ob


def pirogue():
    """Pirogue monoxyle (6 m), une pagaie et un seau."""
    p = [hull("coque", 6.0, 0.75, 0.45, "bois_sombre")]
    for x in (-1.6, 0.2, 1.8):
        p.append(box("banc", (0.18, 0.6, 0.04), (x, 0, 0.32), "bois_coque"))
    p.append(box("pagaie", (1.6, 0.05, 0.03), (0.8, 0.15, 0.36), "bois_coque", rot=Matrix.Rotation(0.15, 4, "Z")))
    p.append(cyl("seau", 0.14, 0.25, (-0.8, 0, 0.2), "bleu_plastique", seg=10))
    return p


def barque():
    """Grande barque en planches (11 m) peinte, bancs, moteur hors-bord générique, bidons."""
    p = [hull("coque", 11.0, 2.0, 0.95, "peinture_bleue", rows=18, cols=12, flat=0.6)]
    for k in range(6):
        p.append(box("banc", (0.25, 1.7, 0.05), (-4.0 + k * 1.6, 0, 0.7), "bois_coque"))
    p.append(box("tableau", (0.08, 1.0, 0.6), (5.35, 0, 0.75), "bois_coque"))
    p.append(box("moteur", (0.5, 0.4, 0.6), (5.45, 0, 1.25), "moteur"))
    p.append(box("pied_moteur", (0.12, 0.12, 1.0), (5.5, 0, 0.55), "moteur"))
    p += jerrycan((4.2, 0.35, 0.25), 0.2) + jerrycan((4.2, -0.35, 0.25), -0.1, "bleu_plastique")
    return p


def pirogue_peche():
    """Pirogue de pêche (8 m) : longues perches (balancier du filet), filet roulé."""
    p = [hull("coque", 8.0, 0.95, 0.55, "bois_sombre", rows=16)]
    for x in (-2.5, 0.0, 2.5):
        p.append(box("banc", (0.2, 0.8, 0.04), (x, 0, 0.42), "bois_coque"))
    for s in (-1, 1):
        p.append(cyl("perche", 0.04, 9.0, (0.0, s * 0.3, 0.9), "bois_coque", seg=6, rot=Matrix.Rotation(math.pi / 2 + s * 0.12, 4, "Y")))
    p.append(cyl("filet", 0.18, 1.0, (-1.2, 0, 0.32), "filet", seg=10, rot=Matrix.Rotation(math.pi / 2, 4, "Y")))
    return p


BATEAUX = [("pirogue", pirogue), ("barque_moteur", barque), ("pirogue_peche", pirogue_peche)]

if __name__ == "__main__":
    M.HOUSES[:] = BATEAUX
    M.main()
