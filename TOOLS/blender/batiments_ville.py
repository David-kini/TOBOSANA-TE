"""
batiments_ville.py : bâtiments de ville et équipements de village pour « L'EST N'OUBLIE PAS » (Kivunda-Nord, fictif).

Réutilise les outils de maisons_africaines.py (murs à ouvertures réelles, toits, textures Poly Haven CC0).
Bâtiments : immeubles à 3 et 4 niveaux (structure béton apparente, commerces au rez, balcons, toit-terrasse
avec citerne et fers d'attente), école primaire à étage avec galeries, église à clocher, château d'eau,
centre de santé, station-service, kiosques. Tous les noms affichés sont fictifs ou génériques.

Utilisation (module bpy 4.2) :
  python batiments_ville.py --textures ASSETS/source/polyhaven/textures --out ASSETS/models/buildings/ville \
         [--render REPORTS/screens/ville] [--only 3] [--samples 32]
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import maisons_africaines as M  # noqa: E402
from maisons_africaines import (Opening, box, cyl, mat, house_rect, upper_floor, roof_hip, roof_gable,  # noqa: E402
                                roof_lean_to, walls_rect, cut_openings, opening_details, plinth_rect,
                                floor_slab, apply_boolean, jerrycan, barrel, bench, Ctx, MATS)
import bpy  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Vector, Matrix  # noqa: E402

# Matériaux supplémentaires (textures déjà dans le dépôt, ou couleurs unies)
MATS.update({
    "crepi_jaune":    ("yellow_plaster_02", 2.5, (1.0, 0.95, 0.85), 0.9, 0.0),
    "crepi_use":      ("worn_plaster_wall", 2.5, (1.0, 0.97, 0.92), 0.9, 0.0),
    "crepi_rose":     ("plastered_wall_02", 2.5, (0.98, 0.74, 0.68), 0.9, 0.0),
    "crepi_creme2":   ("white_stucco_02", 2.5, (1.0, 0.93, 0.80), 0.9, 0.0),
    "beton_brut":     ("concrete_wall_008", 2.5, (1.0, 0.98, 0.94), 0.9, 0.0),
    "metal_jaune":    ("painted_metal_shutter", 1.5, (1.0, 0.80, 0.25), 0.6, 0.4),
    "metal_rouge":    ("painted_metal_shutter", 1.5, (0.95, 0.30, 0.22), 0.6, 0.4),
    "bande_bleue":    ("blue_plaster_weathered", 2.0, (0.75, 0.85, 1.0), 0.85, 0.0),
    "tole_bleue":     ("worn_corrugated_iron", 1.4, (0.35, 0.50, 0.75), 0.55, 0.5),
    "tole_verte":     ("worn_corrugated_iron", 1.4, (0.40, 0.62, 0.42), 0.55, 0.5),
    "metal_peint":    (None, 1.0, (0.22, 0.24, 0.25), 0.55, 0.7),
    "metal_blanc":    (None, 1.0, (0.80, 0.80, 0.78), 0.45, 0.6),
    "citerne_noire":  (None, 1.0, (0.04, 0.04, 0.045), 0.6, 0.0),
    "panneau_blanc":  (None, 1.0, (0.88, 0.88, 0.85), 0.6, 0.0),
    "panneau_bleu":   (None, 1.0, (0.05, 0.18, 0.55), 0.6, 0.0),
    "panneau_vert":   (None, 1.0, (0.05, 0.40, 0.18), 0.6, 0.0),
    "panneau_rouge":  (None, 1.0, (0.70, 0.06, 0.05), 0.6, 0.0),
    "panneau_jaune":  (None, 1.0, (0.90, 0.68, 0.05), 0.6, 0.0),
    "texte_noir":     (None, 1.0, (0.03, 0.03, 0.03), 0.6, 0.0),
    "vitre_bleue":    (None, 1.0, (0.10, 0.16, 0.20), 0.1, 0.3),
    "pompe_rouge":    (None, 1.0, (0.65, 0.08, 0.06), 0.4, 0.2),
})


# ---------------------------------------------------------------------------
# Outils
# ---------------------------------------------------------------------------
def text_mesh(txt, size, loc, mkey, rot_z=0.0, depth=0.02, align="CENTER"):
    """Texte en relief (police intégrée de Blender), converti en maillage, debout face à y-."""
    cu = bpy.data.curves.new("txt", "FONT")
    cu.body = txt
    cu.size = size
    cu.extrude = depth
    cu.align_x = align
    cu.align_y = "CENTER"
    ob = bpy.data.objects.new("txt", cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob, do_unlink=True)
    m = Matrix.Translation(Vector(loc)) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")
    me.transform(m)
    o2 = bpy.data.objects.new("texte", me)
    bpy.context.scene.collection.objects.link(o2)
    o2.data.materials.clear()
    o2.data.materials.append(mat(mkey))
    return o2


def sign(txt, w, h, loc, bg, fg, rot_z=0.0, size=None):
    """Enseigne : panneau + texte en relief côté y- (après rotation rot_z)."""
    R = Matrix.Rotation(rot_z, 4, "Z")
    c = Vector(loc)
    parts = [box("enseigne", (w, 0.06, h), c, bg, rot=R)]
    parts.append(box("cadre_ens", (w + 0.08, 0.04, h + 0.08), c + R @ Vector((0, 0.02, 0)), "metal_peint", rot=R))
    if txt:
        parts.append(text_mesh(txt, size or h * 0.55, c + R @ Vector((0, -0.035, 0)), fg, rot_z=rot_z))
    return parts


def arched_cutters(ops, w, d, t):
    """Demi-cylindres au-dessus des ouvertures dont le type finit par _arc."""
    cs = []
    for o in ops:
        if not o.kind.endswith("_arc"):
            continue
        origin, u, n = M.side_frame(o.side, w, d)
        R = M.frame_matrix(u, n) @ Matrix.Rotation(math.pi / 2, 4, "X")
        c = origin + u * o.pos - n * (t / 2) + Vector((0, 0, o.sill + o.height))
        cs.append(cyl("cut_arc", o.width / 2, t * 3, c, "beton_brut", seg=20, rot=R))
    return cs


def arch_details(ops, w, d, t, door_key="bois_peint_vert"):
    parts = []
    for o in ops:
        if not o.kind.endswith("_arc"):
            continue
        origin, u, n = M.side_frame(o.side, w, d)
        origin = origin + u * o.pos   # (corrigé 09/12 : les détails étaient tous posés au milieu du mur)
        R = M.frame_matrix(u, n)
        Rc = R @ Matrix.Rotation(math.pi / 2, 4, "X")
        top = o.sill + o.height
        # encadrement en relief (bandeau clair)
        for s in (-1, 1):
            parts.append(box("jambage", (0.14, 0.06, o.height), origin + u * (s * (o.width / 2 + 0.07)) + n * 0.02 + Vector((0, 0, o.sill + o.height / 2)), "crepi_blanc", rot=R))
        ring = cyl("arc", o.width / 2 + 0.14, 0.06, origin + n * 0.02 + Vector((0, 0, top)), "crepi_blanc", seg=20, rot=Rc)
        inner = cyl("arc_in", o.width / 2, 0.3, origin + n * 0.02 + Vector((0, 0, top)), "crepi_blanc", seg=20, rot=Rc)
        low = box("arc_bas", (o.width + 0.5, 0.4, o.width), origin + Vector((0, 0, top - o.width / 2)), "crepi_blanc", rot=R)
        parts.append(apply_boolean(ring, [inner, low]))
        if o.kind == "porte_arc":
            dk = door_key
            parts.append(box("porte", (o.width - 0.05, 0.06, o.height), origin - n * (t * 0.6) + Vector((0, 0, o.sill + o.height / 2)), dk, rot=R))
            half = cyl("porte_haut", o.width / 2 - 0.02, 0.06, origin - n * (t * 0.6) + Vector((0, 0, top)), dk, seg=20, rot=Rc)
            cutl = box("c", (o.width + 0.2, 0.3, o.width), origin - n * (t * 0.6) + Vector((0, 0, top - o.width / 2)), dk, rot=R)
            parts.append(apply_boolean(half, [cutl]))
            parts.append(box("marche", (o.width + 1.2, 1.0, 0.3), origin + n * 0.5 + Vector((0, 0, 0.0)), "ciment", rot=R))
            parts.append(box("marche2", (o.width + 0.8, 0.6, 0.3), origin + n * 0.3 + Vector((0, 0, 0.15)), "ciment", rot=R))
        else:
            parts.append(box("fond", (o.width, 0.02, o.height), origin - n * (t * 0.75) + Vector((0, 0, o.sill + o.height / 2)), "vitre_bleue", rot=R))
            half = cyl("fond_haut", o.width / 2, 0.02, origin - n * (t * 0.75) + Vector((0, 0, top)), "vitre_bleue", seg=20, rot=Rc)
            cutl = box("c", (o.width + 0.2, 0.3, o.width), origin - n * (t * 0.75) + Vector((0, 0, top - o.width / 2)), "vitre_bleue", rot=R)
            parts.append(apply_boolean(half, [cutl]))
            # croisillons
            parts.append(box("crois", (0.05, 0.05, o.height + o.width / 2), origin - n * (t * 0.6) + Vector((0, 0, o.sill + (o.height + o.width / 2) / 2)), "metal_peint", rot=R))
            parts.append(box("appui", (o.width + 0.15, t + 0.1, 0.07), origin - n * (t / 2 - 0.05) + Vector((0, 0, o.sill - 0.035)), "ciment", rot=R))
    return parts


def floor_bands(w, d, levels, key="beton_brut", e=0.06, hgt=0.30):
    """Bandeaux de dalles (structure béton apparente) au niveau de chaque plancher, et poteaux d'angle."""
    parts = []
    for z in levels:
        parts.append(walls_rect(w + 2 * e, d + 2 * e, z + hgt / 2, e + 0.02, key, z0=z - hgt / 2))
    return parts


def corner_pillars(w, d, top, key="beton_brut", s=0.36):
    parts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(box("poteau", (s, s, top + 0.6), (sx * (w / 2 - s / 2 + 0.04), sy * (d / 2 - s / 2 + 0.04), (top - 0.6) / 2), key))
    return parts


def flat_roof(w, d, top, wall_key, tank=True, rebars=True, hut=False, parapet=0.9):
    """Toit-terrasse : dalle, acrotère, citerne noire sur support, fers d'attente rouillés (étage « à venir »)."""
    parts = [box("dalle_toit", (w, d, 0.25), (0, 0, top + 0.12), "beton_brut")]
    parts.append(walls_rect(w + 0.08, d + 0.08, top + parapet, 0.16, wall_key, z0=top))
    parts.append(walls_rect(w + 0.16, d + 0.16, top + parapet + 0.08, 0.22, "beton_brut", z0=top + parapet))
    if tank:
        x, y = w / 2 - 1.6, d / 2 - 1.6
        for sx in (-1, 1):
            for sy in (-1, 1):
                parts.append(box("pied_cit", (0.08, 0.08, 1.2), (x + sx * 0.55, y + sy * 0.55, top + 0.85), "rouille"))
        parts.append(box("plateau_cit", (1.3, 1.3, 0.08), (x, y, top + 1.48), "rouille"))
        parts.append(cyl("citerne", 0.62, 1.3, (x, y, top + 2.17), "citerne_noire", seg=24))
        parts.append(cyl("couvercle", 0.25, 0.1, (x, y, top + 2.86), "citerne_noire", seg=12))
    if rebars:
        for sx in (-1, 1):
            for sy in (-1, 1):
                for k in range(4):
                    ox, oy = (k % 2) * 0.16 - 0.08, (k // 2) * 0.16 - 0.08
                    parts.append(cyl("fer", 0.01, 1.1, (sx * (w / 2 - 0.25) + ox, sy * (d / 2 - 0.25) + oy, top + 0.8), "rouille", seg=5))
    if hut:
        parts.append(box("edicule", (2.6, 2.4, 2.4), (-w / 2 + 1.6, d / 2 - 1.5, top + 1.3), wall_key))
        parts += roof_lean_to(2.6, 2.4, top + 2.6, top + 2.45, 0.2, "tole_rouille")
        for p in parts[-1:]:
            p.location.x += -w / 2 + 1.6
            p.location.y += d / 2 - 1.5
    return parts


def cantilever_balcony(x, w_b, d, depth, z, key="crepi_blanc", rail="rouille", solid=False):
    """Balcon en porte-à-faux sur la façade y- (sans poteaux), centré en x."""
    parts = []
    y = -d / 2 - depth / 2
    parts.append(box("dalle_balcon", (w_b, depth, 0.16), (x, y, z - 0.08), key))
    y1 = -d / 2 - depth + 0.05
    if solid:
        parts.append(box("garde_corps", (w_b, 0.1, 1.0), (x, y1, z + 0.5), key))
        for sx in (-1, 1):
            parts.append(box("garde_corps", (0.1, depth, 1.0), (x + sx * (w_b / 2 - 0.05), y, z + 0.5), key))
    else:
        n = max(2, int(w_b / 0.13))
        for i in range(n):
            xx = x - w_b / 2 + 0.03 + i * (w_b - 0.06) / (n - 1)
            parts.append(cyl("barreau", 0.012, 1.0, (xx, y1, z + 0.5), rail, seg=5))
        parts.append(box("main_courante", (w_b, 0.05, 0.05), (x, y1, z + 1.0), rail))
        for sx in (-1, 1):
            parts.append(box("main_courante", (0.05, depth, 0.05), (x + sx * (w_b / 2 - 0.03), y, z + 1.0), rail))
    return parts


def clothes(x, y, z, n=4):
    keys = ("tissu_rouge", "tissu_jaune", "bleu_plastique", "panneau_blanc")
    return [box("linge", (0.5, 0.01, 0.6), (x + i * 0.6, y, z), keys[(i + n) % 4]) for i in range(n)]


def immeuble(w, d, n_floors, hf, wall_keys, shops, style, roof="flat", balconies=(), signs=(), win_w=1.2, plinth="soubassement",
             back_windows=True, hut=False, tank=True, rebars=True):
    """Immeuble en béton de n niveaux (R+n-1). shops : ouvertures du rez. wall_keys : un matériau par niveau."""
    t = 0.25
    parts = house_rect(w, d, hf, t, wall_keys[0], shops, style, plinth_key=plinth)
    n_bays = max(2, int((w - 1.0) / 3.0))
    bay = (w - 1.0) / n_bays
    for k in range(1, n_floors):
        z = hf * k
        ops = []
        for i in range(n_bays):
            x = -w / 2 + 0.5 + bay * (i + 0.5)
            is_door = any(abs(b[0] - x) < bay * 0.5 and b[1] == k for b in balconies)
            if is_door:
                ops.append(Opening("S", x, 1.0, 2.1, z + 0.05, "fenetre"))
            else:
                ops.append(Opening("S", x, win_w, 1.25, z + 0.9, "fenetre"))
            if back_windows and i % 2 == 0:
                ops.append(Opening("N", -x, 1.0, 1.2, z + 0.95, "fenetre"))
        nd = max(1, int((d - 1.0) / 3.5))
        for j in range(nd):
            y = -d / 2 + 0.5 + (d - 1.0) * (j + 0.5) / nd
            ops.append(Opening("E", y, 0.9, 1.2, z + 0.95, "fenetre"))
            if j % 2 == 0:
                ops.append(Opening("O", -y, 0.9, 1.2, z + 0.95, "fenetre"))
        parts += upper_floor(w, d, z, hf, t, wall_keys[min(k, len(wall_keys) - 1)], ops, style)
    top = hf * n_floors
    parts += floor_bands(w, d, [hf * k for k in range(1, n_floors + 1)])
    parts += corner_pillars(w, d, top)
    for (x, k, depth, solid) in balconies:
        parts += cantilever_balcony(x, 2.4, d, depth, hf * k, key=wall_keys[min(k, len(wall_keys) - 1)], solid=solid)
    if roof == "flat":
        parts += flat_roof(w, d, top, wall_keys[-1], tank=tank, rebars=rebars, hut=hut)
    elif roof == "hip":
        parts += roof_hip(w, d, top, 1.3, 0.6, "tole_rouille", rocks=4)
    for s in signs:
        parts += sign(*s)
    return parts


# ---------------------------------------------------------------------------
# Bâtiments
# ---------------------------------------------------------------------------
def immeuble_r2_ocre():
    """Immeuble R+2 (3 niveaux) : boutiques au rez, logements, toit-terrasse inachevé (fers d'attente, citerne)."""
    w, d, hf = 12.0, 10.0, 3.2
    shops = [Opening("S", -3.6, 2.6, 2.4, 0.0, "rideau"), Opening("S", 0.0, 2.6, 2.4, 0.0, "rideau"), Opening("S", 3.9, 1.0, 2.2, 0.0, "porte")]
    style = {"porte": "porte_metal", "barreaux": True, "appui_ciment": True, "rideau_ouvert": 0.7, "volets": None}
    p = immeuble(w, d, 3, hf, ["crepi_ocre", "crepi_ocre", "crepi_creme"], shops, style,
                 balconies=[(-3.6, 1, 1.1, False), (2.4, 2, 1.1, True)],
                 signs=[("ALIMENTATION", 4.2, 0.7, (-1.8, -d / 2 - 0.12, 2.85), "panneau_jaune", "texte_noir")])
    p += clothes(-4.5, -d / 2 - 1.05, hf + 1.5)
    p += jerrycan((5.0, -d / 2 - 0.6, 0), 0.3) + barrel((-5.4, -d / 2 - 0.5, 0))
    return p


def immeuble_r2_blanc():
    """Immeuble R+2 blanc à bande bleue, pharmacie au rez (enseigne générique), garde-corps pleins."""
    w, d, hf = 10.0, 9.0, 3.3
    shops = [Opening("S", -2.2, 3.2, 2.5, 0.0, "rideau"), Opening("S", 2.6, 1.0, 2.2, 0.0, "porte")]
    style = {"porte": "porte_metal", "barreaux": True, "appui_ciment": True, "rideau_ouvert": 0.9}
    p = immeuble(w, d, 3, hf, ["crepi_blanc", "crepi_blanc", "crepi_blanc"], shops, style, plinth="bande_bleue",
                 balconies=[(2.6, 1, 1.2, True), (2.6, 2, 1.2, True)],
                 signs=[("PHARMACIE", 3.6, 0.7, (-2.2, -d / 2 - 0.12, 2.95), "panneau_vert", "panneau_blanc")])
    # croix de pharmacie en drapeau
    p.append(box("croix_v", (0.06, 0.25, 0.8), (w / 2 + 0.25, -d / 2 + 0.3, 3.0), "panneau_vert"))
    p.append(box("croix_h", (0.06, 0.8, 0.25), (w / 2 + 0.25, -d / 2 + 0.3, 3.0), "panneau_vert"))
    p.append(box("bras", (0.45, 0.05, 0.05), (w / 2 + 0.05, -d / 2 + 0.3, 3.45), "metal_peint"))
    return p


def immeuble_r3_jaune():
    """Immeuble R+3 (4 niveaux), crépi jaune, hôtel-bureaux, édicule d'escalier sur le toit."""
    w, d, hf = 14.0, 11.0, 3.2
    shops = [Opening("S", -4.5, 2.6, 2.4, 0.0, "rideau"), Opening("S", 0.0, 2.0, 2.4, 0.0, "porte"), Opening("S", 4.5, 2.6, 2.4, 0.0, "rideau")]
    style = {"porte": "porte_metal", "barreaux": False, "appui_ciment": True, "rideau_ouvert": 0.35}
    p = immeuble(w, d, 4, hf, ["crepi_jaune", "crepi_jaune", "crepi_jaune", "crepi_jaune"], shops, style,
                 balconies=[(-4.4, 1, 1.0, False), (4.4, 1, 1.0, False), (-4.4, 2, 1.0, False), (4.4, 3, 1.0, False)],
                 signs=[("HOTEL", 3.0, 0.8, (0, -d / 2 - 0.12, 2.95), "panneau_bleu", "panneau_blanc")], hut=True, rebars=False)
    # auvent d'entrée en béton
    p.append(box("auvent", (3.2, 1.6, 0.15), (0, -d / 2 - 0.8, 2.65), "beton_brut"))
    p += clothes(3.5, -d / 2 - 0.95, 2 * hf + 1.5, 3)
    return p


def immeuble_r2_inacheve():
    """Immeuble R+2 en chantier : rez crépi rose et habité, étages en briques nues, pas de toit (très courant)."""
    w, d, hf = 11.0, 9.0, 3.1
    shops = [Opening("S", -2.8, 2.4, 2.3, 0.0, "rideau"), Opening("S", 1.0, 1.0, 2.2, 0.0, "porte"), Opening("S", 3.6, 1.2, 1.2, 0.9, "fenetre")]
    style = {"porte": "porte_metal", "barreaux": True, "appui_ciment": True, "rideau_ouvert": 0.5}
    p = immeuble(w, d, 3, hf, ["crepi_rose", "brique", "brique"], shops, style, tank=False,
                 signs=[("QUINCAILLERIE", 4.0, 0.6, (-2.0, -d / 2 - 0.12, 2.75), "panneau_rouge", "panneau_blanc")])
    p += M.rubble((4.8, -d / 2 - 1.5, 0), 14, 0.8)
    return p


def immeuble_r2_toit_rouge():
    """Immeuble R+2 saumon à toit de tôle rouge à quatre pans (vue aérienne de la ville), commerce et bureaux."""
    w, d, hf = 13.0, 10.0, 3.2
    shops = [Opening("S", -4.0, 2.8, 2.4, 0.0, "rideau"), Opening("S", 0.2, 1.2, 2.3, 0.0, "porte"), Opening("S", 4.0, 2.8, 2.4, 0.0, "rideau")]
    style = {"porte": "porte_metal", "barreaux": True, "appui_ciment": True, "rideau_ouvert": 0.8}
    p = immeuble(w, d, 3, hf, ["crepi_rose", "crepi_rose", "crepi_rose"], shops, style, roof="hip", plinth="soubassement",
                 balconies=[(0.2, 1, 1.0, False), (0.2, 2, 1.0, False)],
                 signs=[("TELEPHONES", 3.6, 0.6, (-4.0, -d / 2 - 0.12, 2.8), "panneau_bleu", "panneau_blanc"),
                        ("BOUTIQUE", 3.2, 0.6, (4.0, -d / 2 - 0.12, 2.8), "panneau_rouge", "panneau_blanc")])
    return p


def immeuble_r4_bureaux():
    """Immeuble de bureaux R+4 (5 niveaux), blanc, fenêtres en bandeau bleuté : repère du centre-ville."""
    w, d, hf = 16.0, 12.0, 3.3
    shops = [Opening("S", -5.0, 3.0, 2.5, 0.0, "rideau"), Opening("S", 0.0, 2.4, 2.6, 0.0, "porte"), Opening("S", 5.0, 3.0, 2.5, 0.0, "rideau")]
    style = {"porte": "metal_blanc", "barreaux": False, "appui_ciment": True, "rideau_ouvert": 0.95}
    p = immeuble(w, d, 5, hf, ["crepi_blanc"] * 5, shops, style, win_w=2.2, hut=True, rebars=False,
                 signs=[("BUREAUX", 3.4, 0.7, (0, -d / 2 - 0.12, 2.95), "panneau_bleu", "panneau_blanc")])
    p.append(box("auvent", (4.0, 1.8, 0.15), (0, -d / 2 - 0.9, 2.75), "beton_brut"))
    for k in range(1, 5):
        p.append(box("bandeau_bleu", (w + 0.12, 0.05, 0.35), (0, -d / 2 - 0.08, hf * k + 2.35), "bande_bleue"))
    return p


def ecole_primaire():
    """École primaire à étage : 8 salles, galeries à colonnes sur deux niveaux, soubassement bleu, toit de tôle."""
    w, d, hf, t = 30.0, 8.0, 3.3, 0.25
    gal = 2.4  # profondeur de la galerie
    ops = []
    for i in range(4):
        cx = -w / 2 + w * (i + 0.5) / 4
        ops += [Opening("S", cx - 2.2, 1.0, 2.1, 0.0, "porte"), Opening("S", cx + 0.2, 1.6, 1.3, 0.9, "fenetre"), Opening("S", cx + 2.6, 1.6, 1.3, 0.9, "fenetre")]
        ops += [Opening("N", -cx - 1.6, 1.6, 1.3, 1.0, "fenetre"), Opening("N", -cx + 1.6, 1.6, 1.3, 1.0, "fenetre")]
    style = {"porte": "bois_peint_bleu", "volets": None, "barreaux": True, "appui_ciment": True}
    p = house_rect(w, d, hf, t, "crepi_creme2", ops, style, plinth_key="soubassement")
    up = []
    for o in ops:
        up.append(Opening(o.side, o.pos, o.width, o.height, o.sill + hf, o.kind if o.kind != "porte" else "fenetre"))
    up = [Opening(o.side, o.pos, o.width, 2.1 if o.width < 1.2 else o.height, hf + 0.05 if o.width < 1.2 else o.sill, "fenetre") for o in up]
    p += upper_floor(w, d, hf, hf, t, "crepi_creme2", up, style)
    p += floor_bands(w, d, [hf, 2 * hf], key="crepi_blanc")
    # bande bleue en bas des murs (rez)
    p.append(walls_rect(w + 0.04, d + 0.04, 1.0, 0.04, "bande_bleue", z0=0.0))
    # galeries avant (deux niveaux) : dalle, colonnes carrées, garde-corps plein peint
    y = -d / 2 - gal / 2
    p.append(box("dalle_gal0", (w + 0.6, gal, 0.6), (0, y, -0.25), "ciment"))
    p.append(box("dalle_gal1", (w + 0.6, gal, 0.22), (0, y, hf - 0.11), "beton_brut"))
    ncol = 9
    for i in range(ncol):
        x = -w / 2 - 0.1 + i * (w + 0.2) / (ncol - 1)
        p.append(box("colonne", (0.32, 0.32, 2 * hf), (x, -d / 2 - gal + 0.2, hf), "crepi_blanc"))
        p.append(box("pied_col", (0.36, 0.36, 1.0), (x, -d / 2 - gal + 0.2, 0.5), "bande_bleue"))
    p.append(box("garde_corps", (w + 0.5, 0.12, 0.95), (0, -d / 2 - gal + 0.2, hf + 0.47), "crepi_blanc"))
    p.append(box("bande_gc", (w + 0.52, 0.13, 0.18), (0, -d / 2 - gal + 0.2, hf + 0.85), "bande_bleue"))
    # escalier extérieur au bout (côté est), avec mur d'échiffre
    p += M.outer_stair(w / 2 + 1.2, -d / 2 - gal - 2.4, -d / 2 + 0.4, hf, width=1.4)
    # toit à quatre pans couvrant aussi la galerie
    roof = roof_hip(w + 0.6, d + gal, 2 * hf, 1.6, 0.6, "tole_rouille", rocks=0)
    for r in roof:
        r.location.y -= gal / 2
    p += roof
    # enseigne
    p += sign("ECOLE PRIMAIRE DE KIVUNDA", 7.5, 1.1, (0, -d / 2 - gal - 0.05, 2 * hf - 0.55), "panneau_blanc", "panneau_bleu", size=0.42)
    p.append(box("bande_ens", (7.6, 0.07, 0.12), (0, -d / 2 - gal - 0.08, 2 * hf - 0.95), "panneau_bleu"))
    # mât de drapeau (drapeau uni, sans emblème)
    p.append(cyl("mat", 0.04, 7.0, (-6.0, -d / 2 - gal - 8.0, 3.5), "metal_blanc", seg=8))
    p.append(box("drapeau", (1.2, 0.02, 0.8), (-5.38, -d / 2 - gal - 8.0, 6.5), "panneau_bleu"))
    p += bench((6.0, -d / 2 - gal - 1.0, 0), 2.0) + bench((-9.0, -d / 2 - gal - 1.0, 0), 2.0)
    return p


def eglise():
    """Église en briques crépies : nef, façade-pignon surélevée avec croix, clocher carré, fenêtres en arc."""
    w, d, h, t = 12.0, 24.0, 6.0, 0.35
    ops = [Opening("S", 0.0, 1.8, 2.8, 0.0, "porte_arc"), Opening("S", -3.6, 1.0, 2.0, 1.6, "fenetre_arc"), Opening("S", 3.6, 1.0, 2.0, 1.6, "fenetre_arc")]
    for k in range(5):
        y = -d / 2 + 3.0 + k * 4.4
        ops.append(Opening("E", y, 1.1, 2.4, 1.6, "fenetre_arc"))
        ops.append(Opening("O", -y, 1.1, 2.4, 1.6, "fenetre_arc"))
    ops.append(Opening("N", 3.5, 1.0, 2.1, 0.0, "porte"))
    p = [floor_slab(w - 0.05, d - 0.05)]
    wall = walls_rect(w, d, h, t, "crepi_creme")
    wall = cut_openings(wall, ops, w, d, t)
    wall = apply_boolean(wall, arched_cutters(ops, w, d, t))
    p.append(wall)
    p += opening_details([o for o in ops if not o.kind.endswith("_arc")], w, d, t, {"porte": "bois_peint_vert"})
    p += arch_details(ops, w, d, t, "bois_peint_vert")
    p.append(plinth_rect(w, d, "soubassement", h=0.6))
    # contreforts
    for k in range(6):
        y = -d / 2 + 0.8 + k * 4.5
        for s in (-1, 1):
            p.append(box("contrefort", (0.5, 0.6, 3.2), (s * (w / 2 + 0.25), y, 1.0), "crepi_creme"))
    # toit à deux pans (faîtage selon y), tôle rouillée
    p += roof_gable(w, d, h, 3.6, 0.5, "tole_rouille", ridge_axis="Y", gable_key="crepi_creme")
    # façade-pignon surélevée (dépasse le toit) avec rampants et croix
    fy = -d / 2 - 0.05
    fa = M._solid_from_faces("fronton", [(-w / 2 - 0.3, fy, h - 0.3), (w / 2 + 0.3, fy, h - 0.3), (0, fy, h + 4.6)], [(0, 1, 2)], "crepi_creme", 0.6)
    p.append(fa)
    p.append(box("corniche", (w + 0.8, 0.9, 0.3), (0, fy - 0.05, h - 0.2), "crepi_blanc"))
    for s in (-1, 1):
        ang = math.atan2(4.9, w / 2 + 0.3)
        L = math.hypot(4.9, w / 2 + 0.3)
        p.append(box("rampant", (L, 0.75, 0.25), (s * (w / 4 + 0.15), fy - 0.05, h - 0.2 + 2.45 + 0.1), "crepi_blanc", rot=Matrix.Rotation(s * ang, 4, "Y")))
        p.append(box("pilastre", (0.6, 0.7, h + 0.4), (s * (w / 2 + 0.05), fy - 0.05, (h - 0.6) / 2 + 0.2), "crepi_blanc"))
    # oculus (rosace) sur le fronton
    p.append(cyl("oculus", 0.75, 0.15, (0, fy - 0.33, h + 1.6), "vitre_bleue", seg=24, rot=Matrix.Rotation(math.pi / 2, 4, "X")))
    p.append(cyl("oculus_cadre", 0.9, 0.12, (0, fy - 0.3, h + 1.6), "crepi_blanc", seg=24, rot=Matrix.Rotation(math.pi / 2, 4, "X")))
    p.append(box("croix_v", (0.22, 0.22, 2.0), (0, fy - 0.05, h + 5.4), "crepi_blanc"))
    p.append(box("croix_h", (1.2, 0.22, 0.22), (0, fy - 0.05, h + 5.7), "crepi_blanc"))
    # clocher carré accolé (côté est de la façade)
    bx, by, bs, bh = w / 2 + 1.7, -d / 2 + 1.7, 3.4, 13.0
    tw = walls_rect(bs, bs, bh, 0.3, "crepi_creme")
    tw.location = (bx, by, 0)
    bpy.context.view_layer.update()
    # baies du beffroi
    cuts = []
    for ang in range(4):
        R = Matrix.Rotation(ang * math.pi / 2, 4, "Z")
        c = Vector((bx, by, 0)) + R @ Vector((0, -bs / 2, bh - 2.2))
        cuts.append(box("cut", (1.2, 1.0, 2.0), c, "crepi_creme", rot=R))
        cuts.append(cyl("cut_arc", 0.6, 1.0, c + Vector((0, 0, 1.0)), "crepi_creme", seg=16, rot=R @ Matrix.Rotation(math.pi / 2, 4, "X")))
    p.append(apply_boolean(tw, cuts))
    p.append(box("dalle_cloche", (bs, bs, 0.2), (bx, by, bh - 3.3), "beton_brut"))
    p.append(cyl("cloche", 0.45, 0.8, (bx, by, bh - 2.2), "rouille", seg=16, r2=0.25))
    for z in (h - 0.2, bh - 3.4):
        p.append(walls_rect(bs + 0.2, bs + 0.2, z + 0.25, 0.14, "crepi_blanc", z0=z))
        p[-1].location = (bx, by, 0)
    roof = roof_hip(bs, bs, bh, 2.6, 0.35, "tole_rouille")
    for r in roof:
        r.location.x += bx
        r.location.y += by
    p += roof
    p.append(box("croix_cl_v", (0.12, 0.12, 1.4), (bx, by, bh + 3.2), "metal_blanc"))
    p.append(box("croix_cl_h", (0.7, 0.12, 0.12), (bx, by, bh + 3.3), "metal_blanc"))
    p += bench((-3.0, -d / 2 - 4.0, 0), 2.4) + bench((3.0, -d / 2 - 4.0, 0), 2.4)
    return p


def chateau_eau():
    """Château d'eau : pylône métallique en treillis (12 m), réservoir cylindrique, échelle, plate-forme."""
    p = []
    H, base, topw = 12.0, 2.6, 1.6
    def leg_pos(sx, sy, z):
        f = z / H
        hw = base + (topw - base) * f
        return Vector((sx * hw, sy * hw, z))
    legs = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for sx, sy in legs:
        a, b = leg_pos(sx, sy, -0.5), leg_pos(sx, sy, H)
        p.append(_beam(a, b, 0.11, "metal_peint"))
        p.append(box("socle", (0.7, 0.7, 0.6), (a.x, a.y, -0.1), "beton_brut"))
    levels = [0.0, 3.0, 6.0, 9.0, H]
    for i in range(len(levels) - 1):
        z0, z1 = levels[i], levels[i + 1]
        for k in range(4):
            s0, s1 = legs[k], legs[(k + 1) % 4]
            p.append(_beam(leg_pos(*s0, z1), leg_pos(*s1, z1), 0.05, "metal_peint"))
            p.append(_beam(leg_pos(*s0, z0), leg_pos(*s1, z1), 0.035, "metal_peint"))
            p.append(_beam(leg_pos(*s1, z0), leg_pos(*s0, z1), 0.035, "metal_peint"))
    p.append(box("plateforme", (2 * topw + 1.0, 2 * topw + 1.0, 0.12), (0, 0, H + 0.06), "rouille"))
    for k in range(4):
        R = Matrix.Rotation(k * math.pi / 2, 4, "Z")
        p.append(box("gc", (2 * topw + 1.0, 0.04, 0.04), R @ Vector((0, -(topw + 0.5), H + 1.0)), "metal_peint", rot=R))
    p.append(cyl("reservoir", 1.9, 3.2, (0, 0, H + 1.75), "metal_blanc", seg=32))
    p.append(cyl("cone", 1.95, 0.7, (0, 0, H + 3.7), "metal_blanc", seg=32, r2=0.3))
    for z in (H + 0.6, H + 1.75, H + 2.9):
        p.append(cyl("cerclage", 1.93, 0.06, (0, 0, z), "rouille", seg=32))
    # échelle
    lx, ly = base + 0.25, 0.0
    for s in (-1, 1):
        p.append(_beam(Vector((lx, ly + s * 0.22, 0)), Vector((topw + 0.55, ly + s * 0.22, H + 1.0)), 0.025, "metal_peint"))
    for i in range(int(H / 0.35)):
        z = i * 0.35 + 0.3
        x = lx + (topw + 0.55 - lx) * z / (H + 1.0)
        p.append(box("barreau", (0.03, 0.44, 0.03), (x, ly, z), "metal_peint"))
    # tuyau descendant + robinet au sol (point d'eau)
    p.append(cyl("tuyau", 0.07, H + 0.3, (-0.4, 0.4, H / 2 + 0.1), "rouille", seg=8))
    p.append(box("dalle_pe", (2.4, 1.6, 0.25), (-1.0, 1.6, 0.05), "ciment"))
    p.append(box("tuyau_h", (0.1, 1.4, 0.1), (-0.4, 1.1, 0.75), "rouille"))
    p += jerrycan((-1.4, 1.8, 0.17), 0.2) + jerrycan((-0.9, 2.0, 0.17), -0.5, "bleu_plastique")
    return p


def _beam(a, b, r, key):
    d = b - a
    L = d.length
    q = d.to_track_quat("Z", "Y")
    return cyl("barre", r, L, (a + b) / 2, key, seg=6, rot=q.to_matrix().to_4x4())


def centre_sante():
    """Centre de santé : bâtiment long blanc, bande bleue, véranda, croix rouge, citerne de pluie."""
    w, d, h, t = 20.0, 8.0, 3.4, 0.25
    ops = [Opening("S", -6.5, 1.2, 2.2, 0.0, "porte"), Opening("S", 1.0, 1.2, 2.2, 0.0, "porte")]
    for x in (-8.8, -4.0, -1.5, 3.6, 6.2, 8.6):
        ops.append(Opening("S", x, 1.3, 1.2, 1.0, "fenetre"))
    for x in (-7.0, -2.5, 2.5, 7.0):
        ops.append(Opening("N", x, 1.3, 1.2, 1.0, "fenetre"))
    ops += [Opening("E", 0.0, 1.0, 2.1, 0.0, "porte"), Opening("O", 1.5, 1.2, 1.2, 1.0, "fenetre")]
    style = {"porte": "metal_blanc", "barreaux": True, "appui_ciment": True}
    p = house_rect(w, d, h, t, "crepi_blanc", ops, style, plinth_key="bande_bleue")
    p.append(walls_rect(w + 0.04, d + 0.04, 1.1, 0.04, "bande_bleue", z0=0.0))
    p += roof_hip(w, d, h, 1.4, 0.7, "tole_bleue")
    p += M.veranda(w - 1.0, 2.4, h - 0.3, -d / 2, 8, "tole_bleue", post_key="metal_blanc", rise=0.3)
    p += sign("CENTRE DE SANTE", 5.0, 0.8, (-2.5, -d / 2 - 2.6, h + 0.25), "panneau_blanc", "panneau_rouge", size=0.4)
    p.append(box("croix_v", (0.4, 0.06, 1.3), (1.5, -d / 2 - 2.62, h + 0.25), "panneau_rouge"))
    p.append(box("croix_h", (1.3, 0.06, 0.4), (1.5, -d / 2 - 2.62, h + 0.25), "panneau_rouge"))
    p.append(cyl("cuve", 1.0, 2.0, (w / 2 + 1.4, d / 2 - 1.2, 1.25), "citerne_noire", seg=24))
    p.append(box("socle_cuve", (2.2, 2.2, 0.25), (w / 2 + 1.4, d / 2 - 1.2, 0.1), "ciment"))
    p += bench((-4.0, -d / 2 - 1.2, 0), 2.4) + bench((4.0, -d / 2 - 1.2, 0), 2.4)
    return p


def station_service():
    """Petite station-service fictive : auvent sur poteaux, deux pompes, kiosque-boutique."""
    p = [box("dalle", (16.0, 12.0, 0.7), (0, 0, -0.3), "ciment")]
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.append(box("poteau", (0.35, 0.35, 5.0), (sx * 4.0, sy * 2.2, 2.5), "metal_blanc"))
    p.append(box("auvent", (11.0, 7.0, 0.5), (0, 0, 5.2), "metal_blanc"))
    p.append(box("bandeau", (11.05, 7.05, 0.25), (0, 0, 5.05), "panneau_jaune"))
    for x in (-2.0, 2.0):
        p.append(box("ilot", (0.9, 2.6, 0.25), (x, 0, 0.12), "ciment"))
        p.append(box("pompe", (0.6, 0.9, 1.8), (x, 0, 1.15), "pompe_rouge"))
        p.append(box("ecran", (0.62, 0.02, 0.4), (x, -0.46, 1.6), "texte_noir"))
    shop = house_rect(6.0, 4.5, 3.0, 0.2, "crepi_blanc", [Opening("S", -1.2, 1.0, 2.1, 0.0, "porte"), Opening("S", 1.3, 2.0, 1.3, 0.9, "fenetre")], {"porte": "metal_blanc", "appui_ciment": True})
    for o in shop:
        o.location.y += 4.0
        o.location.x += 3.5
    p += shop
    r = roof_lean_to(6.0, 4.5, 3.4, 3.1, 0.3, "tole")
    for o in r:
        o.location.y += 4.0
        o.location.x += 3.5
    p += r
    p += sign("CARBURANT", 3.6, 0.6, (0, -3.55, 5.2), "panneau_jaune", "texte_noir")
    # totem
    p.append(box("totem", (0.3, 0.3, 4.0), (-7.0, -5.0, 2.0), "metal_peint"))
    p += sign("", 1.6, 1.6, (-7.0, -5.1, 4.6), "panneau_jaune", "texte_noir")
    p += barrel((6.5, -4.0, 0)) + barrel((7.2, -4.2, 0))
    return p


def kiosque():
    """Kiosque de vente (crédit téléphonique, boissons) en tôle peinte, très présent dans les rues."""
    p = []
    w, d, h = 2.2, 1.6, 2.3
    p.append(box("socle", (w + 0.2, d + 0.2, 0.4), (0, 0, 0.0), "ciment"))
    for sx in (-1, 1):
        p.append(box("paroi", (0.04, d, h), (sx * w / 2, 0, h / 2 + 0.2), "metal_jaune"))
    p.append(box("dos", (w, 0.04, h), (0, d / 2, h / 2 + 0.2), "metal_jaune"))
    p.append(box("comptoir", (w, 0.5, 1.0), (0, -d / 2 + 0.25, 0.7), "metal_jaune"))
    p.append(box("toit", (w + 0.7, d + 0.8, 0.05), (0, -0.2, h + 0.25), "tole"))
    p.append(box("bandeau", (w + 0.02, 0.04, 0.4), (0, -d / 2, h + 0.0), "metal_rouge"))
    p.append(box("parasol_pied", (0.05, 0.05, 2.2), (-1.8, -1.6, 1.1), "metal_peint"))
    p.append(cyl("parasol", 1.1, 0.35, (-1.8, -1.6, 2.3), "panneau_rouge", seg=16, r2=0.05))
    p.append(box("chaise", (0.45, 0.45, 0.45), (-1.3, -1.3, 0.22), "bleu_plastique"))
    return p


# ---------------------------------------------------------------------------
# Finition (09/12) : plus de diversité, façades détaillées, toitures variées, bâtiments prêts pour des intérieurs
# ---------------------------------------------------------------------------
def interior_room_walls(w, d, h, t, z0, splits, key="crepi_blanc", door_w=1.0):
    """Cloisons intérieures (prêt pour intérieurs accessibles) : murs nord-sud à x donné, avec un passage de porte."""
    parts = []
    for x in splits:
        seg = (d - 2 * t - door_w) / 2
        for sgn in (-1, 1):
            parts.append(box("cloison", (0.12, seg, h - 0.05), (x, sgn * (door_w / 2 + seg / 2), z0 + (h - 0.05) / 2), key))
        parts.append(box("cloison_linteau", (0.12, door_w, 0.4), (x, 0, z0 + h - 0.25), key))
    return parts


def immeuble_r2_arcades():
    """Immeuble d'angle R+2 : galerie couverte à arcades au rez (piliers), volets peints aux étages, toit-terrasse."""
    w, d, hf = 15.0, 11.0, 3.3
    shops = [Opening("S", -5.0, 2.8, 2.5, 0.0, "rideau"), Opening("S", -1.2, 2.8, 2.5, 0.0, "rideau"), Opening("S", 2.6, 1.1, 2.3, 0.0, "porte"),
             Opening("S", 5.4, 2.4, 2.5, 0.0, "rideau"), Opening("E", -2.0, 2.6, 2.5, 0.0, "rideau")]
    style = {"porte": "porte_metal", "barreaux": True, "appui_ciment": True, "rideau_ouvert": 0.85, "volets": "bois_peint_vert"}
    p = immeuble(w, d, 3, hf, ["crepi_creme2", "crepi_vert", "crepi_vert"], shops, style, plinth="soubassement",
                 balconies=[(-5.0, 2, 1.0, False)],
                 signs=[("MULTI-SERVICES", 4.6, 0.6, (-3.1, -d / 2 - 2.75, 3.0), "panneau_bleu", "panneau_blanc")])
    # galerie : dalle de l'étage prolongée de 2,5 m sur la rue, portée par des piliers (abri contre la pluie)
    g = 2.5
    p.append(box("dalle_galerie", (w + 0.4, g, 0.25), (0, -d / 2 - g / 2, hf - 0.12), "beton_brut"))
    for i in range(6):
        x = -w / 2 + 0.2 + i * (w - 0.4) / 5
        p.append(box("pilier", (0.4, 0.4, hf - 0.2), (x, -d / 2 - g + 0.25, (hf - 0.2) / 2), "crepi_creme2"))
    p.append(box("trottoir_galerie", (w + 0.4, g, 0.18), (0, -d / 2 - g / 2, 0.09), "ciment"))
    p += jerrycan((4.0, -d / 2 - 1.2, 0.18), 0.3) + barrel((6.8, -d / 2 - 0.8, 0.18))
    p += clothes(-6.0, -d / 2 - 0.95, 2 * hf + 1.5, 3)
    return p


def immeuble_r3_balcons():
    """Immeuble R+3 bleu ciel : un balcon à garde-corps par logement et par étage, toit de tôle verte à quatre pans."""
    w, d, hf = 12.0, 10.0, 3.1
    shops = [Opening("S", -3.2, 2.6, 2.4, 0.0, "rideau"), Opening("S", 0.4, 1.0, 2.2, 0.0, "porte"), Opening("S", 3.4, 2.4, 2.4, 0.0, "rideau")]
    style = {"porte": "porte_metal", "barreaux": True, "appui_ciment": True, "rideau_ouvert": 0.4, "volets": "bois_peint_bleu"}
    balc = [(-3.0, k, 1.1, False) for k in (1, 2, 3)] + [(3.0, k, 1.1, k == 2) for k in (1, 2, 3)]
    p = immeuble(w, d, 4, hf, ["crepi_blanc", "crepi_bleu", "crepi_bleu", "crepi_bleu"], shops, style, roof="none",
                 balconies=balc, signs=[("COIFFURE", 3.0, 0.6, (-3.2, -d / 2 - 0.12, 2.8), "panneau_rouge", "panneau_blanc")])
    p += M.roof_hip(w, d, hf * 4, 1.6, 0.6, "tole_verte", rocks=0)
    p += clothes(-3.8, -d / 2 - 1.05, hf * 2 + 1.5) + clothes(2.4, -d / 2 - 1.05, hf * 3 + 1.5, 3)
    return p


def rangee_boutiques():
    """Rangée de 5 boutiques de plain-pied, façades peintes de couleurs différentes, auvent de tôle sur poteaux.
    PRÊT POUR INTÉRIEURS : chaque boutique est une pièce séparée par une cloison, accessible par son rideau levé."""
    w, d, h, t = 20.0, 6.0, 3.2, 0.22
    n = 5
    bw = w / n
    shops = [Opening("S", -w / 2 + bw * (i + 0.5), 2.6, 2.5, 0.0, "rideau") for i in range(n)]
    style = {"barreaux": False, "appui_ciment": True, "rideau_ouvert": 0.92, "rideau_entree": True}
    p = M.house_rect(w, d, h, t, "crepi_creme", shops, style, plinth_key="soubassement")
    # bandeaux de couleur au-dessus de chaque devanture (chaque boutique a sa couleur)
    cols = ["crepi_jaune", "bande_bleue", "crepi_rose", "crepi_vert", "crepi_ocre"]
    labels = [("DEPOT BOISSONS", "panneau_rouge"), ("ATELIER COUTURE", "panneau_bleu"), ("MOTO PIECES", "panneau_jaune"),
              ("COIFFURE", "panneau_vert"), ("PHONE ET TRANSFERT", "panneau_bleu")]
    for i in range(n):
        x = -w / 2 + bw * (i + 0.5)
        p.append(box("facade_peinte", (bw - 0.1, 0.03, h - 0.05), (x, -d / 2 - 0.015, h / 2), cols[i]))
        p += sign(labels[i][0], bw - 0.5, 0.55, (x, -d / 2 - 0.14, h - 0.45), labels[i][1], "panneau_blanc", size=0.28)
    for i in range(1, n):
        x = -w / 2 + bw * i
        p.append(box("mur_mitoyen", (0.14, d - 2 * t, h - 0.05), (x, 0, (h - 0.05) / 2), "crepi_blanc"))
    p.append(box("plafond", (w - 0.1, d - 0.1, 0.1), (0, 0, h - 0.02), "ciment"))
    p += M.roof_lean_to(w, d, h + 0.3, h + 0.9, 0.4, "tole_rouille")
    p += M.veranda(w, 2.2, h - 0.3, -d / 2, 6, "tole", post_key="bois_brut")
    p += jerrycan((-6.0, -d / 2 - 1.2, 0), 0.4) + barrel((7.5, -d / 2 - 1.0, 0)) + bench((1.0, -d / 2 - 1.5, 0))
    return p


def maison_etage_interieur():
    """Maison R+1 en briques à pignons et tôle bleue, escalier extérieur.
    PRÊT POUR INTÉRIEURS : portes ouvertes (sans battant), 3 pièces au rez et 2 à l'étage, plancher et plafonds."""
    w, d, h1, h2, t = 11.0, 8.0, 3.0, 2.8, 0.25
    ops = [Opening("S", -1.0, 1.0, 2.2, 0.0, "porte"), Opening("S", -3.8, 1.2, 1.2, 0.9, "fenetre"), Opening("S", 2.2, 1.2, 1.2, 0.9, "fenetre"),
           Opening("S", 4.3, 1.0, 2.2, 0.0, "porte"), Opening("N", 1.5, 1.0, 1.1, 1.0, "fenetre"), Opening("E", 0.0, 1.0, 1.1, 1.0, "fenetre")]
    style = {"porte": None, "volets": "bois_peint_bleu", "barreaux": True, "appui_ciment": True}
    p = M.house_rect(w, d, h1, t, "brique", ops, style, plinth_key="soubassement")
    p += interior_room_walls(w, d, h1, t, 0.0, [-2.3, 3.0])
    up = [Opening("S", -3.0, 1.2, 1.2, h1 + 0.9, "fenetre"), Opening("S", 1.0, 1.2, 1.2, h1 + 0.9, "fenetre"), Opening("E", 1.8, 0.9, 2.1, h1 + 0.05, "porte"),
          Opening("N", -1.5, 1.0, 1.1, h1 + 1.0, "fenetre")]
    p += M.upper_floor(w, d, h1, h2, t, "brique", up, {"porte": None, "volets": "bois_peint_bleu", "appui_ciment": True})
    p += interior_room_walls(w, d, h2, t, h1, [0.0])
    p.append(box("plafond", (w - 0.1, d - 0.1, 0.1), (0, 0, h1 + h2 - 0.02), "ciment"))
    p += M.roof_gable(w, d, h1 + h2, 1.5, 0.5, "tole_bleue", gable_key="brique")
    # escalier extérieur le long du pignon est, palier devant la porte de l'étage
    for i in range(12):
        hh = h1 * (i + 1) / 12
        p.append(box("marche", (1.0, 0.3, hh + 0.6), (w / 2 + 0.7, -d / 2 + 0.4 + 0.3 * i, -0.6 + (hh + 0.6) / 2), "ciment"))
    p.append(box("palier", (1.2, 1.6, 0.2), (w / 2 + 0.7, 1.8, h1 - 0.1), "ciment"))
    p += M.clothesline((-w / 2 - 1.0, -d / 2 - 2.5, 0), (-w / 2 - 1.0, d / 2, 0))
    return p


def mairie():
    """Bâtiment administratif (mairie, fictif) R+1 : façade symétrique, portique à colonnes, mât, escalier, parking."""
    w, d, hf = 26.0, 12.0, 3.6
    shops = [Opening("S", 0.0, 2.4, 2.8, 0.0, "porte")]
    for x in (-10.5, -7.5, -4.5, 4.5, 7.5, 10.5):
        shops.append(Opening("S", x, 1.4, 1.6, 0.9, "fenetre"))
    style = {"porte": "bois_peint_vert", "barreaux": True, "appui_ciment": True}
    p = immeuble(w, d, 2, hf, ["crepi_creme2", "crepi_creme2"], shops, style, roof="hip", win_w=1.4, tank=False, rebars=False,
                 signs=[("HOTEL DE VILLE", 6.5, 0.8, (0, -d / 2 - 2.45, 2 * hf + 0.15), "panneau_blanc", "texte_noir")])
    # portique : 6 colonnes, fronton plat, marches
    for x in (-5.0, -3.0, -1.0, 1.0, 3.0, 5.0):
        p.append(cyl("colonne", 0.28, 2 * hf, (x, -d / 2 - 2.0, hf), "crepi_blanc", seg=16))
    p.append(box("entablement", (11.6, 2.8, 0.6), (0, -d / 2 - 1.3, 2 * hf + 0.15), "crepi_blanc"))
    for k in range(4):
        p.append(box("marche", (10.0 - k * 0.6, 3.6 - k * 0.5, 0.16), (0, -d / 2 - 1.8 + k * 0.25, 0.08 + k * 0.16), "ciment"))
    # mât (drapeau générique, sans emblème) et parking
    p.append(cyl("mat", 0.07, 9.0, (-9.0, -d / 2 - 9.0, 4.5), "metal_blanc", seg=8))
    p.append(box("drapeau", (1.6, 0.02, 1.0), (-8.15, -d / 2 - 9.0, 8.4), "panneau_bleu"))
    p.append(box("parking", (24.0, 10.0, 0.08), (0, -d / 2 - 9.5, 0.02), "ciment"))
    for k in range(9):
        p.append(box("ligne", (0.12, 4.5, 0.01), (-10.0 + k * 2.6, -d / 2 - 11.5, 0.07), "panneau_blanc"))
    return p


def hopital():
    """Hôpital (fictif) : deux ailes R+1 en L autour d'une cour, galerie couverte, entrée des urgences, citernes."""
    p = []
    w1, d1, hf = 30.0, 10.0, 3.4
    shops = [Opening("S", -9.0, 2.2, 2.4, 0.0, "porte"), Opening("S", 6.0, 3.0, 2.6, 0.0, "porte")]
    for x in (-13.0, -5.0, -2.0, 1.0, 10.0, 13.0):
        shops.append(Opening("S", x, 1.3, 1.4, 1.0, "fenetre"))
    style = {"porte": "metal_blanc", "barreaux": True, "appui_ciment": True}
    p += immeuble(w1, d1, 2, hf, ["crepi_blanc", "crepi_blanc"], shops, style, roof="hip", win_w=1.3, tank=False, rebars=False,
                  signs=[("HOPITAL", 4.0, 0.8, (-9.0, -d1 / 2 - 0.12, 3.05), "panneau_blanc", "panneau_bleu"),
                         ("URGENCES", 4.0, 0.7, (6.0, -d1 / 2 - 2.65, 3.25), "panneau_rouge", "panneau_blanc")])
    for k in range(1, 3):
        p.append(box("bande", (w1 + 0.12, 0.05, 0.4), (0, -d1 / 2 - 0.08, hf * k - 0.4), "bande_bleue"))
    # auvent des urgences
    for x in (3.5, 8.5):
        p.append(box("poteau", (0.3, 0.3, 3.2), (x, -d1 / 2 - 4.5, 1.6), "metal_blanc"))
    p.append(box("auvent", (6.4, 5.0, 0.25), (6.0, -d1 / 2 - 2.5, 3.3), "metal_blanc"))
    p.append(box("croix_v", (0.45, 0.06, 1.5), (-13.0, -d1 / 2 - 0.1, 2 * hf + 0.9), "panneau_rouge"))
    p.append(box("croix_h", (1.5, 0.06, 0.45), (-13.0, -d1 / 2 - 0.1, 2 * hf + 0.9), "panneau_rouge"))
    # aile arrière (salles), décalée vers le nord, reliée par une galerie couverte
    w2, d2 = 22.0, 8.0
    ops2 = [Opening("S", x, 1.2, 1.3, 1.0, "fenetre") for x in (-8.0, -4.0, 0.0, 4.0, 8.0)] + [Opening("S", -10.0, 1.2, 2.2, 0.0, "porte")]
    wing = house_rect(w2, d2, hf, 0.25, "crepi_blanc", ops2, style, plinth_key="bande_bleue")
    wing += roof_hip(w2, d2, hf, 1.3, 0.6, "tole_bleue")
    for o in wing:
        o.location.y += d1 / 2 + 12.0 + d2 / 2
        o.location.x += 3.0
    p += wing
    for k in range(4):
        x = -6.0 + k * 1.0
        p.append(box("poteau_gal", (0.2, 0.2, 2.6), (-6.0, d1 / 2 + 1.5 + k * 3.0, 1.3), "metal_blanc"))
        p.append(box("poteau_gal", (0.2, 0.2, 2.6), (-3.5, d1 / 2 + 1.5 + k * 3.0, 1.3), "metal_blanc"))
    p.append(box("galerie", (3.2, 12.0, 0.12), (-4.75, d1 / 2 + 6.0, 2.65), "tole"))
    for x in (12.0, 14.5):
        p.append(cyl("cuve", 1.0, 2.2, (x, d1 / 2 + 3.0, 1.35), "citerne_noire", seg=20))
    p += bench((-2.0, -d1 / 2 - 1.0, 0), 3.0) + bench((-14.0, -d1 / 2 - 1.0, 0), 2.4)
    return p


BATIMENTS = [
    ("immeuble_r2_ocre", immeuble_r2_ocre),
    ("immeuble_r2_blanc", immeuble_r2_blanc),
    ("immeuble_r3_jaune", immeuble_r3_jaune),
    ("immeuble_r2_inacheve", immeuble_r2_inacheve),
    ("ecole_primaire", ecole_primaire),
    ("eglise_clocher", eglise),
    ("chateau_eau", chateau_eau),
    ("centre_sante", centre_sante),
    ("station_service", station_service),
    ("kiosque", kiosque),
    ("immeuble_r2_toit_rouge", immeuble_r2_toit_rouge),
    ("immeuble_r4_bureaux", immeuble_r4_bureaux),
    ("immeuble_r2_arcades", immeuble_r2_arcades),
    ("immeuble_r3_balcons", immeuble_r3_balcons),
    ("rangee_boutiques", rangee_boutiques),
    ("maison_etage_interieur", maison_etage_interieur),
    ("mairie", mairie),
    ("hopital", hopital),
]


# bâtiments visitables : demi-dimensions intérieures, hauteur max des pièces « intérieur »
INNER = {"rangee_boutiques": (9.78, 2.78, 1e9), "maison_etage_interieur": (5.25, 3.75, 1e9)}


def main():
    import argparse
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--textures", default="")
    ap.add_argument("--out", default=os.path.join(os.getcwd(), "ville_export"))
    ap.add_argument("--render", default="")
    ap.add_argument("--only", type=int, default=0)
    ap.add_argument("--samples", type=int, default=32)
    a, _ = ap.parse_known_args(argv)
    Ctx.tex_dir = os.path.abspath(a.textures) if a.textures and os.path.isdir(a.textures) else ""
    for i, (name, fn) in enumerate(BATIMENTS, start=1):
        if a.only and a.only != i:
            continue
        M.clear_scene()
        if name in INNER and not a.render:
            # bâtiment visitable : coque + intérieur séparés (l'intérieur n'est dessiné que près du joueur)
            ob, ins = M.build_house_split(100 + i, name, fn, *INNER[name])
            path = M.export_gltf(ob, a.out, ins)
            print(f"{name}: coque + intérieur -> {path}", flush=True)
            continue
        ob = M.build_house(100 + i, name, fn)
        tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        path = M.export_gltf(ob, a.out)
        print(f"{name}: {tris} triangles, {len(ob.data.materials)} matériaux -> {path}", flush=True)
        if a.render:
            os.makedirs(a.render, exist_ok=True)
            M.setup_render(ob, samples=a.samples)
            cam = bpy.context.scene.camera
            bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
            hz = max(v.z for v in bb)
            ctr = Vector((sum(v.x for v in bb) / 8, sum(v.y for v in bb) / 8, hz * 0.42))
            dist = max(hz * 2.0, max(v.x for v in bb) - min(v.x for v in bb)) * 1.05 + 6
            cam.location = ctr + Vector((dist * 0.55, -dist * 1.0, dist * 0.12 + 1.5))
            cam.rotation_euler = (ctr - cam.location).to_track_quat("-Z", "Y").to_euler()
            M.render(os.path.join(os.path.abspath(a.render), name + ".png"))


if __name__ == "__main__":
    main()
