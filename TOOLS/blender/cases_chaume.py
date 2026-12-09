"""Cases de village à toit de chaume (Nord-Kivu rural) : murs en pisé ou en torchis, toits « en triangle »
à deux pans très pentus ou coniques, en herbe épaisse. Complète maisons_africaines.py (mêmes matériaux Poly Haven CC0).

Usage (Blender 4.2 ou module bpy) :
  python cases_chaume.py -- --textures ASSETS/source/polyhaven/textures --out ASSETS/models/buildings/village [--render dir] [--only N]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import maisons_africaines as M  # noqa: E402
from maisons_africaines import (Ctx, Opening, box, cyl, house_rect, roof_cone, walls_round, cut_openings,  # noqa: E402
                                opening_details, three_stone_fire, jerrycan, bench, _solid_from_faces)
from mathutils import Matrix  # noqa: E402

# terre crépie plus claire que les maisons de Kivunda : dans Godot, le pisé des cases sortait brun-rouge très sombre
M.MATS["pise"] = ("red_plaster_weathered", 2.2, (0.80, 0.60, 0.46), 0.95, 0.0)
M.MATS["pise_sombre"] = ("red_plaster_weathered", 2.2, (0.55, 0.40, 0.31), 0.95, 0.0)
M.MATS["adobe"] = ("brown_brick_02", 1.3, (0.95, 0.76, 0.62), 0.95, 0.0)


# ---------------------------------------------------------------------------
# Toit de chaume à deux pans (le « triangle ») : herbe épaisse, bord tombant irrégulier, boudin de faîtage
# ---------------------------------------------------------------------------
def roof_thatch_gable(w, d, h, rise, over, gable_key="pise", thick=0.32, sag=0.0, hole=None):
    """Faîtage selon X. rise grand = toit pointu. sag : affaissement du milieu du faîtage (case abandonnée).
    hole : (x0, x1) bande du pan avant où le chaume a disparu (charpente visible)."""
    parts = []
    hw, hd = w / 2 + over, d / 2 + over * 0.6
    # même pente que le pignon (de (d/2, h) au faîte) : le pignon reste caché sous l'épaisseur du chaume
    z_eave = h - (hd - d / 2) * rise / (d / 2)
    top = h + rise
    for s in (-1, 1):
        if hole and s < 0:
            spans = [(-hw, hole[0]), (hole[1], hw)]
        else:
            spans = [(-hw, hw)]
        for (x0, x1) in spans:
            nx = max(2, int((x1 - x0) / 0.5))
            verts, faces = [], []
            ny = 8
            for j in range(ny + 1):
                f = j / ny
                for i in range(nx + 1):
                    x = x0 + (x1 - x0) * i / nx
                    z = z_eave + (top - z_eave) * f
                    # affaissement : le faîte et le haut des pans descendent au milieu
                    z -= sag * f * math.cos(x / hw * math.pi / 2) ** 2
                    # bombé de l'herbe
                    z += 0.06 * math.sin(f * math.pi)
                    verts.append((x, s * hd * (1 - f), z))
            for j in range(ny):
                for i in range(nx):
                    a = j * (nx + 1) + i
                    q = (a, a + 1, a + nx + 2, a + nx + 1)
                    faces.append(q if s < 0 else q[::-1])
            parts.append(_solid_from_faces("chaume", verts, faces, "chaume", thick, eave_z=z_eave, eave_jitter=0.16))
    # boudin de faîtage (herbe roulée et liée)
    n = max(3, int(w / 1.2))
    for i in range(n):
        x = -hw + 0.2 + (2 * hw - 0.4) * (i + 0.5) / n
        z = top - sag * math.cos(x / hw * math.pi / 2) ** 2 + 0.02
        parts.append(cyl("faitage", 0.2, (2 * hw - 0.4) / n + 0.1, (x, 0, z), "chaume_clair", seg=8, rot=Matrix.Rotation(math.pi / 2, 4, "Y")))
    # pignons triangulaires (terre ou torchis), petite ouverture d'aération
    if gable_key:
        for s in (-1, 1):
            x = s * (w / 2 - 0.02)
            ob = _solid_from_faces("pignon", [(x, -d / 2 + 0.25, h - 0.3), (x, d / 2 - 0.25, h - 0.3), (x, 0, top - 0.55 - sag)], [(0, 1, 2) if s > 0 else (2, 1, 0)], gable_key, 0.22)
            parts.append(ob)
    # perches de charpente qui dépassent sous le bord (visibles de près)
    for i in range(int(w / 0.8) + 1):
        x = -w / 2 + i * w / max(1, int(w / 0.8))
        for s in (-1, 1):
            ang = math.atan2(top - z_eave, hd)
            L = math.hypot(hd, top - z_eave)
            R = Matrix.Rotation(-s * ang, 4, "X")
            parts.append(cyl("perche", 0.035, L, (x, s * hd / 2, (top + z_eave) / 2 - 0.3), "bois_brut", seg=5, rot=R @ Matrix.Rotation(math.pi / 2, 4, "X")))
    return parts


def wattle_patches(w, d, h, n):
    """Torchis tombé : clayonnage (baguettes horizontales sur poteaux) visible par endroits sur la façade avant."""
    parts = []
    for k in range(n):
        cx = Ctx.rng.uniform(-w / 2 + 0.6, w / 2 - 0.6)
        cz = Ctx.rng.uniform(0.5, h - 0.6)
        pw, ph = Ctx.rng.uniform(0.4, 0.9), Ctx.rng.uniform(0.3, 0.6)
        y = -d / 2 - 0.015
        parts.append(box("trou_torchis", (pw, 0.02, ph), (cx, y, cz), "pise_sombre"))
        for j in range(int(ph / 0.09)):
            parts.append(box("baguette", (pw + 0.1, 0.03, 0.035), (cx, y - 0.02, cz - ph / 2 + 0.05 + j * 0.09), "bois_brut"))
        for i in range(2):
            parts.append(box("poteau_t", (0.06, 0.04, ph + 0.1), (cx - pw / 3 + i * pw * 0.66, y - 0.035, cz), "bois_brut"))
    return parts


def hoe_and_mortar(loc):
    """Mortier à piler en bois et son pilon, posés devant la case."""
    x, y, z = loc
    return [cyl("mortier", 0.24, 0.6, (x, y, 0.3), "bois_brut", seg=12, r2=0.18),
            cyl("pilon", 0.04, 1.4, (x + 0.12, y + 0.05, 0.75), "bois_brut", seg=6, rot=Matrix.Rotation(0.25, 4, "Y"))]


# ---------------------------------------------------------------------------
# Modèles
# ---------------------------------------------------------------------------
def case_01():
    """Case rectangulaire en pisé, toit de chaume à deux pans très pentu (le « triangle »)."""
    w, d, h, t = 5.2, 4.0, 2.0, 0.3
    ops = [Opening("S", 0.0, 0.85, 1.75, 0.0, "porte"), Opening("S", -1.6, 0.5, 0.5, 0.95, "fenetre"), Opening("N", 1.0, 0.5, 0.5, 0.95, "fenetre")]
    p = house_rect(w, d, h, t, "pise", ops, {"porte": "planches", "volets": "planches", "porte_entrouverte": 0.6}, plinth_key="pise_sombre")
    p += roof_thatch_gable(w, d, h, 2.4, 0.75)
    p += three_stone_fire((-2.0, -d / 2 - 2.0, 0)) + jerrycan((1.0, -d / 2 - 0.5, 0), 0.4)
    return p


def case_02():
    """Longue case familiale en pisé (deux portes), chaume à deux pans, petit banc."""
    w, d, h, t = 7.6, 4.2, 2.1, 0.3
    ops = [Opening("S", -1.6, 0.85, 1.8, 0.0, "porte"), Opening("S", 1.9, 0.85, 1.8, 0.0, "porte"), Opening("S", 0.2, 0.5, 0.5, 0.95, "fenetre"), Opening("N", -2.0, 0.5, 0.5, 0.95, "fenetre"), Opening("E", 0.0, 0.5, 0.5, 0.95, "fenetre")]
    p = house_rect(w, d, h, t, "adobe", ops, {"porte": "bois_brut", "volets": "planches", "porte_entrouverte": 0.3}, plinth_key="pise_sombre")
    p += roof_thatch_gable(w, d, h, 2.3, 0.8, gable_key="adobe")
    p += bench((-0.3, -d / 2 - 0.45, 0)) + hoe_and_mortar((3.4, -d / 2 - 1.0, 0))
    return p


def case_03():
    """Petite case ronde en pisé, toit conique de chaume."""
    r, h, t = 1.8, 1.9, 0.26
    ops = [Opening(None, -math.pi / 2, 0.8, 1.65, 0.0, "porte")]
    p = [cyl("dalle", r - 0.02, 0.7, (0, 0, -0.6 + 0.35), "pise_sombre", seg=24)]
    wall = cut_openings(walls_round(r, h, t, "pise", seg=24), ops, 0, 0, t, round_r=r - t / 2)
    p.append(wall)
    p += opening_details(ops, 0, 0, t, {"porte": "planches", "porte_entrouverte": 1.0}, round_r=r)
    p += roof_cone(r, h, 2.1, 0.65)
    return p


def case_04():
    """Grande case ronde en torchis, toit conique haut, foyer devant."""
    r, h, t = 3.0, 2.1, 0.3
    ops = [Opening(None, -math.pi / 2, 0.9, 1.8, 0.0, "porte"), Opening(None, 0.6, 0.5, 0.5, 1.0, "fenetre"), Opening(None, 2.3, 0.5, 0.5, 1.0, "fenetre")]
    p = [cyl("dalle", r - 0.02, 0.72, (0, 0, -0.6 + 0.36), "pise_sombre", seg=32)]
    wall = cut_openings(walls_round(r, h, t, "pise", seg=32), ops, 0, 0, t, round_r=r - t / 2)
    p.append(wall)
    p += opening_details(ops, 0, 0, t, {"porte": "bois_brut", "volets": "bois_brut", "porte_entrouverte": 0.7}, round_r=r)
    p += roof_cone(r, h, 2.8, 0.8)
    p += three_stone_fire((2.2, -3.4, 0)) + hoe_and_mortar((-2.0, -3.6, 0))
    return p


def case_05():
    """Case en torchis abîmé (clayonnage visible), chaume à deux pans."""
    w, d, h, t = 5.6, 4.0, 2.0, 0.24
    ops = [Opening("S", 0.6, 0.85, 1.75, 0.0, "porte"), Opening("E", 0.0, 0.5, 0.5, 0.95, "fenetre")]
    p = house_rect(w, d, h, t, "pise", ops, {"porte": "planches", "porte_entrouverte": 0.2}, plinth_key="pise_sombre")
    p += wattle_patches(w, d, h, 3)
    p += roof_thatch_gable(w, d, h, 2.2, 0.7)
    p += jerrycan((-2.3, -d / 2 - 0.5, 0), 1.0, "bleu_plastique")
    return p


def case_06():
    """Grenier rond sur pilotis (sorgho, haricots), chapeau de chaume conique."""
    p = []
    r = 1.0
    for i in range(6):
        a = i * math.pi / 3
        p.append(cyl("pilotis", 0.07, 1.4, (math.cos(a) * 0.75, math.sin(a) * 0.75, 0.1), "bois_brut", seg=6))
    p.append(cyl("plancher", r + 0.05, 0.12, (0, 0, 0.85), "bois_brut", seg=16))
    p.append(cyl("panier", r, 1.3, (0, 0, 1.55), "chaume_clair", seg=16, r2=r * 1.08))
    p.append(cyl("cerclage", r * 1.1, 0.06, (0, 0, 2.15), "corde", seg=16))
    p.append(cyl("cerclage", r * 1.02, 0.06, (0, 0, 1.3), "corde", seg=16))
    cone = roof_cone(r * 1.1, 2.2, 1.3, 0.45, thick=0.22, seg=20)
    p += cone
    # échelle : deux montants et des barreaux
    R = Matrix.Rotation(0.35, 4, "X")
    for sx in (-0.17, 0.17):
        p.append(box("montant", (0.05, 0.05, 1.3), (sx, -1.25, 0.6), "bois_brut", rot=R))
    for k in range(4):
        zz = 0.2 + k * 0.28
        p.append(box("barreau", (0.4, 0.035, 0.035), (0, -1.25 - (zz - 0.6) * math.tan(0.35), zz), "bois_brut"))
    return p


def case_07():
    """Cuisine extérieure : abri de chaume à deux pans sur poteaux, murets de roseaux, foyer à trois pierres."""
    w, d, h = 3.6, 3.0, 1.9
    p = []
    for sx in (-1, 0, 1):
        for sy in (-1, 1):
            tilt = Matrix.Rotation(Ctx.rng.uniform(-0.05, 0.05), 4, "X")
            p.append(cyl("poteau", 0.07, h + 0.5, (sx * w / 2, sy * d / 2, (h - 0.5) / 2), "bois_brut", seg=6, rot=tilt))
    p.append(box("muret", (w, 0.08, 0.9), (0, d / 2, 0.45), "chaume_clair"))
    p.append(box("muret", (0.08, d, 0.9), (-w / 2, 0, 0.45), "chaume_clair"))
    p += roof_thatch_gable(w, d, h, 1.5, 0.55, gable_key=None, thick=0.26)
    p += three_stone_fire((0.3, 0.2, 0))
    p.append(cyl("marmite", 0.25, 0.3, (0.3, 0.2, 0.33), "marmite", seg=12, r2=0.2))
    p += jerrycan((1.3, 0.9, 0), 0.2)
    return p


def case_08():
    """Case abandonnée (habitants partis) : chaume affaissé et troué, porte arrachée."""
    w, d, h, t = 5.2, 4.0, 2.0, 0.3
    ops = [Opening("S", 0.0, 0.85, 1.75, 0.0, "porte"), Opening("S", -1.6, 0.5, 0.5, 0.95, "fenetre")]
    p = house_rect(w, d, h, t, "pise", ops, {"porte": None, "volets": "planches"}, plinth_key="pise_sombre")
    p += wattle_patches(w, d, h, 2)
    p += roof_thatch_gable(w, d, h, 2.3, 0.7, sag=0.45, hole=(-0.6, 1.6))
    p.append(box("porte_au_sol", (0.85, 1.75, 0.05), (1.2, -d / 2 - 1.2, 0.03), "planches", rot=Matrix.Rotation(0.4, 4, "Z")))
    return p


CASES = [
    ("case_chaume_01_deux_pans", case_01),
    ("case_chaume_02_longue", case_02),
    ("case_chaume_03_ronde_petite", case_03),
    ("case_chaume_04_ronde_grande", case_04),
    ("case_chaume_05_torchis", case_05),
    ("case_chaume_06_grenier", case_06),
    ("case_chaume_07_cuisine", case_07),
    ("case_chaume_08_abandonnee", case_08),
]


if __name__ == "__main__":
    M.HOUSES[:] = CASES
    M.main()
