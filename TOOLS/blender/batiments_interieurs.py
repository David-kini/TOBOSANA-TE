"""
batiments_interieurs.py : bâtiments où l'on peut ENTRER, avec intérieurs meublés et escaliers praticables
(« L'EST N'OUBLIE PAS »). Tous les bâtiments sont fictifs et génériques (aucune enseigne réelle).

  1. eglise_interieur      : église (nef, bancs, chœur surélevé, autel, tribune en bois avec escalier)
  2. hopital_interieur     : hôpital R+1 (hall d'accueil, couloir, consultation, pharmacie, soins, urgences,
                             salles de malades à l'étage, cage d'escalier à deux volées)
  3. maison_r1_salon       : maison familiale R+1, escalier droit intérieur le long du mur
  4. maison_boutique_r1    : boutique au rez, logement à l'étage, escalier à deux volées derrière une porte sur rue
  5. maison_r2_interieur   : maison R+2 (trois niveaux), cage d'escalier à deux volées sur toute la hauteur, balcon

Escaliers : marches visibles + RAMPE INVISIBLE (matériau « rampe_invisible ») posée sur le nez des marches.
Dans Godot, la rampe sert de sol au joueur (le CharacterBody ne monte pas les marches tout seul) et n'est pas
affichée (WORLD/zones/kivunda_zone.gd). Même chose devant les portes extérieures (petites rampes de seuil).
Portes intérieures et extérieures sans battant (passages ouverts, largeur libre >= 0,9 m).

Utilisation (module bpy 4.2, comme batiments_ville.py) :
  python batiments_interieurs.py -- --textures ASSETS/source/polyhaven/textures --out ASSETS/models/buildings/ville \
         [--render DIR --samples 24] [--only 2] [--coupe]
  --coupe : rendus en coupe (toit et étages au-dessus du niveau montré retirés) pour contrôler l'aménagement.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import maisons_africaines as M  # noqa: E402
import batiments_ville as V  # noqa: E402  (ajoute ses matériaux à MATS)
from maisons_africaines import Opening, box, cyl, Ctx, MATS, walls_rect, cut_openings, opening_details, apply_boolean  # noqa: E402
from batiments_ville import arched_cutters, sign  # noqa: E402
import bpy  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Vector, Matrix  # noqa: E402

RAMP = "rampe_invisible"
MATS.update({
    RAMP:            (None, 1.0, (1.0, 0.0, 1.0), 1.0, 0.0),
    "carrelage":     ("concrete_floor_02", 0.9, (0.95, 0.86, 0.74), 0.6, 0.0),
    "carrelage_gris": ("concrete_floor_02", 0.9, (0.78, 0.80, 0.80), 0.6, 0.0),
    "sol_hopital":   ("concrete_floor_02", 1.2, (0.86, 0.87, 0.85), 0.6, 0.0),
    "plafond":       ("white_stucco_02", 3.0, (0.92, 0.91, 0.88), 0.95, 0.0),
    "bois_sombre":   ("rough_wood", 1.2, (0.50, 0.36, 0.25), 0.8, 0.0),
    "matelas":       (None, 1.0, (0.18, 0.30, 0.50), 0.9, 0.0),
    "drap":          (None, 1.0, (0.82, 0.83, 0.80), 0.95, 0.0),
    "pagne":         (None, 1.0, (0.70, 0.35, 0.10), 0.95, 0.0),
    "tissu_vert":    (None, 1.0, (0.16, 0.36, 0.26), 1.0, 0.0),
    "tissu_bleu":    (None, 1.0, (0.10, 0.20, 0.42), 1.0, 0.0),
    "tissu_brun":    (None, 1.0, (0.33, 0.20, 0.13), 1.0, 0.0),
    "nappe_blanche": (None, 1.0, (0.88, 0.88, 0.84), 0.9, 0.0),
    "rideau_vert":   (None, 1.0, (0.40, 0.58, 0.48), 1.0, 0.0),
    "carton":        (None, 1.0, (0.55, 0.42, 0.28), 1.0, 0.0),
    "sac_farine":    (None, 1.0, (0.80, 0.76, 0.66), 1.0, 0.0),
    "casier_rouge":  (None, 1.0, (0.55, 0.08, 0.06), 0.6, 0.0),
    "casier_vert":   (None, 1.0, (0.08, 0.35, 0.15), 0.6, 0.0),
    "ecran":         (None, 1.0, (0.02, 0.02, 0.02), 0.3, 0.0),
    "inox":          (None, 1.0, (0.62, 0.63, 0.63), 0.35, 0.9),
    "moustiquaire":  (None, 1.0, (0.85, 0.87, 0.85), 1.0, 0.0),
    "bougie":        (None, 1.0, (0.92, 0.88, 0.75), 0.6, 0.0),
})

T_INT = 0.12        # épaisseur des cloisons
DOOR_H = 2.15       # hauteur des passages intérieurs


# ---------------------------------------------------------------------------
# Outils : ouvertures en coordonnées du plan, cloisons, dalles, escaliers, rampes
# ---------------------------------------------------------------------------
def op(side, c, width, height, sill, kind="fenetre"):
    """Ouverture donnée par sa coordonnée dans le plan (x pour S/N, y pour E/O) au lieu de la position le long du mur."""
    pos = {"S": c, "N": -c, "E": c, "O": -c}[side]
    return Opening(side, pos, width, height, sill, kind)


def rot2(cx, cy, ang, lx, ly):
    c, s = math.cos(ang), math.sin(ang)
    return cx + lx * c - ly * s, cy + lx * s + ly * c


def wall_line(a, b, z0, h, doors=(), key="crepi_blanc", t=T_INT, door_h=DOOR_H, frame=True):
    """Cloison droite de a=(x,y) à b, de z0 à z0+h. doors = [(distance depuis a, largeur)] : passages sans battant."""
    ax, ay = a
    bx, by = b
    L = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / L, (by - ay) / L
    ang = math.atan2(uy, ux)
    cuts = sorted(doors)
    segs = []
    s = 0.0
    for p, wd in cuts:
        segs.append((s, p - wd / 2))
        s = p + wd / 2
    segs.append((s, L))
    parts = []
    for s0, s1 in segs:
        if s1 - s0 < 0.02:
            continue
        m = (s0 + s1) / 2
        parts.append(box("cloison", (s1 - s0, t, h), (ax + ux * m, ay + uy * m, z0 + h / 2), key, rot_z=ang))
    for p, wd in cuts:
        if h - door_h > 0.02:
            parts.append(box("linteau_int", (wd, t, h - door_h), (ax + ux * p, ay + uy * p, z0 + door_h + (h - door_h) / 2), key, rot_z=ang))
        if frame:
            for sg in (-1, 1):
                q = p + sg * (wd / 2 - 0.02)
                parts.append(box("chambranle", (0.04, t + 0.05, door_h), (ax + ux * q, ay + uy * q, z0 + door_h / 2), "bois_brut", rot_z=ang))
            parts.append(box("chambranle", (wd, t + 0.05, 0.05), (ax + ux * p, ay + uy * p, z0 + door_h - 0.025), "bois_brut", rot_z=ang))
    return parts


def slab(w, d, z, holes=(), key="ciment", finish=None, th=0.22, ceiling="plafond"):
    """Dalle d'étage (dessus à z) avec trémies (x0, y0, x1, y1), revêtement de sol et plafond peint dessous."""
    parts = []
    layers = [(th - 0.04, z - 0.02 - (th - 0.04) / 2, key)]
    if finish:
        layers.append((0.02, z - 0.01, finish))
    else:
        layers[0] = (th - 0.02, z - (th - 0.02) / 2, key)
    if ceiling:
        layers.append((0.02, z - th + 0.01, ceiling))
    for hh, cz, k in layers:
        s = box("dalle_" + k, (w, d, hh), (0, 0, cz), k)
        if holes:
            s = apply_boolean(s, [box("tremie", (x1 - x0, y1 - y0, hh + 1.0), ((x0 + x1) / 2, (y0 + y1) / 2, cz), k) for (x0, y0, x1, y1) in holes])
        parts.append(s)
    return parts


def ramp_box(p0, p1, width, th=0.06, key=RAMP):
    """Plan incliné invisible dont la FACE DU DESSUS va de p0 à p1 (Vector 3D, même largeur perpendiculaire)."""
    d = p1 - p0
    hor = Vector((d.x, d.y, 0.0))
    ang = math.atan2(-d.x, d.y)                 # direction horizontale -> +y local
    a = math.atan2(d.z, hor.length)
    R = Matrix.Rotation(ang, 4, "Z") @ Matrix.Rotation(a, 4, "X")
    n = R @ Vector((0, 0, 1))
    c = (p0 + p1) / 2 - n * (th / 2)
    return box("rampe", (width, d.length, th), c, key, rot=R)


def stair_flight(x0, y0, ang, width, z0, rise, n=None, tread=0.28, key="ciment", solid=False, rail=None):
    """Volée droite. (x0, y0) = bord avant de la 1re marche, montée dans la direction ang (0 = +y, pi = -y,
    -pi/2 = +x). n marches de hauteur rise/n. Paillasse en dents de scie (ou marches pleines jusqu'à z0).
    Rampe invisible posée 2 cm au-dessus du nez des marches, prolongée d'un giron au départ.
    rail = +1/-1 : main courante à droite/gauche (sens de la montée)."""
    if n is None:
        n = max(2, round(rise / 0.17))
    rh = rise / n
    R = Matrix.Rotation(ang, 4, "Z")
    O = Vector((x0, y0, 0.0))
    parts = []
    for i in range(n):
        top = z0 + (i + 1) * rh
        hgt = (top - z0 + 0.01) if solid else min(rh + 0.20, top - z0 + 0.01)
        c = O + R @ Vector((0, tread * (i + 0.5), 0))
        c.z = top - hgt / 2
        parts.append(box("marche", (width, tread + 0.005, hgt), c, key, rot=R))
    p0 = O + R @ Vector((0, -tread, 0))
    p0.z = z0 + 0.02
    p1 = O + R @ Vector((0, (n - 1) * tread, 0))
    p1.z = z0 + rise + 0.02
    parts.append(ramp_box(p0, p1, width - 0.04))
    if rail:
        off = rail * (width / 2 - 0.04)
        for i in (0, n // 2, n - 1):
            c = O + R @ Vector((off, tread * (i + 0.5), 0))
            c.z = z0 + (i + 1) * rh + 0.45
            parts.append(box("balustre", (0.05, 0.05, 0.9), c, "metal_peint", rot=R))
        a0 = O + R @ Vector((off, tread * 0.5, 0))
        a0.z = z0 + rh + 0.92
        a1 = O + R @ Vector((off, tread * (n - 0.5), 0))
        a1.z = z0 + rise + 0.92
        parts.append(ramp_box(a0, a1, 0.06, th=0.05, key="bois_sombre"))
    return parts


def dogleg(cx, y0, z0, h, key="ciment", top=False, first=False):
    """Escalier à deux volées dans une cage de 2,4 m (x de cx-1,2 à cx+1,2), entre z0 et z0+h.
    Palier d'arrivée/départ au sud (y0 .. y0+1,2), volée A à l'est (monte vers le nord), palier
    intermédiaire au nord, volée B à l'ouest (monte vers le sud), mur noyau entre les volées.
    Retourne (pièces, trémie à découper dans la dalle de z0+h, y du fond de cage)."""
    hh = h / 2
    n = max(2, round(hh / 0.17))
    tr = 0.28
    L = n * tr
    ya = y0 + 1.2
    p = []
    p += stair_flight(cx + 0.65, ya, 0.0, 1.1, z0, hh, n, tr, key)
    p.append(box("palier", (2.4, 1.2, 0.22), (cx, ya + L + 0.6, z0 + hh - 0.11), key))
    p.append(ramp_box(Vector((cx, ya + L - 0.02, z0 + hh + 0.02)), Vector((cx, ya + L + 1.2, z0 + hh + 0.02)), 2.36))
    p += stair_flight(cx - 0.65, ya + L, math.pi, 1.1, z0 + hh, hh, n, tr, key)
    p.append(box("mur_noyau", (0.2, L, h), (cx, ya + L / 2, z0 + h / 2), "crepi_blanc"))
    p.append(box("main_courante", (0.08, L, 0.06), (cx, ya + L / 2, z0 + h + 0.9 if top else z0 + h - 0.05), "bois_sombre"))
    if first:
        # sous la volée B du rez : placard fermé (évite de se glisser sous l'escalier)
        p.append(box("mur_sous_escalier", (1.2, 0.12, h - 0.55), (cx - 0.6, ya + 0.06, z0 + (h - 0.55) / 2), "crepi_blanc"))
    if top:
        # dernier niveau : garde-corps au bord de la trémie (côté volée A, qui ne monte plus)
        p.append(box("garde_corps", (1.2, 0.1, 1.0), (cx + 0.6, ya, z0 + h + 0.5), "crepi_blanc"))
        p.append(box("garde_corps", (0.2, L, 1.0), (cx, ya + L / 2, z0 + h + 0.5), "crepi_blanc"))
        p.append(box("garde_corps", (1.2, 0.1, 1.0), (cx + 0.6, ya + L + 1.15, z0 + h + 0.5), "crepi_blanc"))
    return p, (cx - 1.2, ya, cx + 1.2, ya + L + 1.2), ya + L + 1.2


def door_ramp(w, d, side, c, width, z_top=0.14, out=1.3, z_low=-0.35):
    """Rampe invisible de seuil devant une porte extérieure (le sol du terrain peut être plus bas que la dalle)."""
    origin, u, nrm = M.side_frame(side, w, d)
    pos = {"S": c, "N": -c, "E": c, "O": -c}[side]
    base = origin + u * pos
    p0 = base + nrm * out
    p0.z = z_low
    p1 = base - nrm * 0.02
    p1.z = z_top
    return [ramp_box(p0, p1, width)]


def railing(a, b, z, h=1.0, key="metal_peint", step=0.12):
    """Garde-corps à barreaux : main courante + lisse basse + barreaux, de a à b à la hauteur de plancher z."""
    ax, ay = a
    bx, by = b
    L = math.hypot(bx - ax, by - ay)
    ang = math.atan2(by - ay, bx - ax)
    mx, my = (ax + bx) / 2, (ay + by) / 2
    p = [box("main_courante", (L, 0.06, 0.06), (mx, my, z + h), key, rot_z=ang),
         box("lisse", (L, 0.04, 0.04), (mx, my, z + 0.1), key, rot_z=ang)]
    nb = max(2, int(L / step))
    for i in range(nb + 1):
        f = i / nb
        p.append(box("barreau", (0.025, 0.025, h), (ax + (bx - ax) * f, ay + (by - ay) * f, z + h / 2), key))
    return p


# ---------------------------------------------------------------------------
# Mobilier (boîtes simples, échelle réelle)
# ---------------------------------------------------------------------------
def _b(name, size, cx, cy, ang, lx, ly, z, key):
    x, y = rot2(cx, cy, ang, lx, ly)
    return box(name, size, (x, y, z), key, rot_z=ang)


def bed(cx, cy, ang, z0, w=0.9, L=1.95, metal=True, sheet="drap", net=False):
    """Lit (tête vers +y local) : cadre, matelas, drap, oreiller ; moustiquaire en option."""
    fk = "metal_blanc" if metal else "bois_brut"
    p = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.append(_b("pied_lit", (0.05, 0.05, 0.45 if sy < 0 else 0.9), cx, cy, ang, sx * (w / 2 - 0.03), sy * (L / 2 - 0.03), z0 + (0.225 if sy < 0 else 0.45), fk))
    p.append(_b("cadre_lit", (w, L, 0.06), cx, cy, ang, 0, 0, z0 + 0.38, fk))
    p.append(_b("tete_lit", (w, 0.04, 0.4), cx, cy, ang, 0, L / 2 - 0.03, z0 + 0.7, fk))
    p.append(_b("matelas", (w - 0.04, L - 0.08, 0.14), cx, cy, ang, 0, 0, z0 + 0.48, "matelas"))
    p.append(_b("drap", (w - 0.02, L * 0.62, 0.03), cx, cy, ang, 0, -L * 0.17, z0 + 0.56, sheet))
    p.append(_b("oreiller", (w - 0.25, 0.35, 0.1), cx, cy, ang, 0, L / 2 - 0.3, z0 + 0.6, "nappe_blanche"))
    if net:
        p.append(_b("moustiquaire", (w + 0.3, L + 0.2, 1.3), cx, cy, ang, 0, 0, z0 + 1.45, "moustiquaire"))
    return p


def table(cx, cy, ang, z0, w=1.2, d=0.8, h=0.76, key="bois_brut", top=None):
    p = [_b("plateau", (w, d, 0.04), cx, cy, ang, 0, 0, z0 + h - 0.02, top or key)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.append(_b("pied", (0.05, 0.05, h - 0.04), cx, cy, ang, sx * (w / 2 - 0.05), sy * (d / 2 - 0.05), z0 + (h - 0.04) / 2, key))
    return p


def chair(cx, cy, ang, z0, key="bois_brut"):
    """Chaise (dossier vers +y local)."""
    p = [_b("assise", (0.42, 0.42, 0.04), cx, cy, ang, 0, 0, z0 + 0.45, key),
         _b("dossier", (0.42, 0.03, 0.45), cx, cy, ang, 0, 0.2, z0 + 0.7, key)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.append(_b("pied", (0.035, 0.035, 0.45), cx, cy, ang, sx * 0.18, sy * 0.18, z0 + 0.225, key))
    return p


def plastic_chair(cx, cy, ang, z0, key="bleu_plastique"):
    return [_b("assise", (0.45, 0.45, 0.05), cx, cy, ang, 0, 0, z0 + 0.44, key),
            _b("dossier", (0.45, 0.04, 0.42), cx, cy, ang, 0, 0.22, z0 + 0.68, key),
            _b("pieds", (0.42, 0.42, 0.42), cx, cy, ang, 0, 0, z0 + 0.21, key)]


def sofa(cx, cy, ang, z0, w=1.9, key="tissu_brun"):
    """Canapé (dossier vers +y local)."""
    return [_b("assise", (w, 0.8, 0.42), cx, cy, ang, 0, 0, z0 + 0.21, key),
            _b("dossier", (w, 0.2, 0.45), cx, cy, ang, 0, 0.3, z0 + 0.62, key),
            _b("accoudoir", (0.18, 0.8, 0.22), cx, cy, ang, -w / 2 + 0.09, 0, z0 + 0.53, key),
            _b("accoudoir", (0.18, 0.8, 0.22), cx, cy, ang, w / 2 - 0.09, 0, z0 + 0.53, key),
            _b("coussin", (w - 0.5, 0.12, 0.35), cx, cy, ang, 0, 0.15, z0 + 0.6, "pagne")]


def cabinet(cx, cy, ang, z0, w=1.0, d=0.5, h=1.8, key="bois_sombre"):
    """Armoire / meuble plein (face avant vers -y local)."""
    return [_b("armoire", (w, d, h), cx, cy, ang, 0, 0, z0 + h / 2, key),
            _b("poignee", (0.03, 0.02, 0.15), cx, cy, ang, 0.06, -d / 2 - 0.01, z0 + h * 0.55, "metal_peint")]


def shelves(cx, cy, ang, z0, w=1.6, d=0.4, h=2.0, n=4, key="planches", goods=True):
    """Étagère ouverte (dos vers +y local) avec marchandises."""
    p = [_b("montant", (0.04, d, h), cx, cy, ang, -w / 2, 0, z0 + h / 2, key),
         _b("montant", (0.04, d, h), cx, cy, ang, w / 2, 0, z0 + h / 2, key),
         _b("fond", (w, 0.02, h), cx, cy, ang, 0, d / 2, z0 + h / 2, key)]
    cols = ["carton", "jaune_plastique", "casier_rouge", "sac_farine", "bleu_plastique", "casier_vert", "nappe_blanche"]
    rnd = Ctx.rng
    for k in range(n):
        z = z0 + 0.1 + k * (h - 0.15) / (n - 1) if n > 1 else z0 + 0.1
        p.append(_b("tablette", (w, d, 0.03), cx, cy, ang, 0, 0, z, key))
        if goods and k < n - 1:
            x = -w / 2 + 0.1
            while x < w / 2 - 0.2:
                bw = rnd.uniform(0.12, 0.3)
                bh = rnd.uniform(0.12, min(0.35, (h - 0.15) / (n - 1) - 0.06))
                if rnd.random() > 0.15:
                    p.append(_b("article", (bw, d * 0.7, bh), cx, cy, ang, x + bw / 2, -0.02, z + 0.015 + bh / 2, rnd.choice(cols)))
                x += bw + 0.03
    return p


def pew(cx, cy, z0, w=3.2):
    """Banc d'église (dossier vers -y : les fidèles regardent le chœur au nord)."""
    p = [box("banc_assise", (w, 0.38, 0.05), (cx, cy, z0 + 0.45), "bois_sombre"),
         box("banc_dossier", (w, 0.05, 0.45), (cx, cy - 0.2, z0 + 0.78), "bois_sombre"),
         box("banc_agenouilloir", (w - 0.1, 0.14, 0.06), (cx, cy + 0.42, z0 + 0.14), "bois_sombre")]
    for sx in (-1, 1):
        p.append(box("banc_joue", (0.05, 0.55, 0.95), (cx + sx * (w / 2 - 0.025), cy - 0.05, z0 + 0.475), "bois_sombre"))
    return p


def counter(cx, cy, ang, z0, w=2.4, d=0.6, h=1.05, key="planches_horiz", top="ciment"):
    return [_b("comptoir", (w, d, h - 0.04), cx, cy, ang, 0, 0, z0 + (h - 0.04) / 2, key),
            _b("comptoir_dessus", (w + 0.06, d + 0.08, 0.04), cx, cy, ang, 0, 0, z0 + h - 0.02, top)]


def couch_exam(cx, cy, ang, z0):
    """Table d'examen médical."""
    return [_b("divan", (0.7, 1.9, 0.12), cx, cy, ang, 0, 0, z0 + 0.78, "tissu_vert"),
            _b("divan_pied", (0.6, 1.7, 0.7), cx, cy, ang, 0, 0, z0 + 0.36, "metal_blanc"),
            _b("divan_tete", (0.7, 0.5, 0.1), cx, cy, ang, 0, 0.75, z0 + 0.92, "tissu_vert")]


def iv_pole(x, y, z0):
    return [cyl("perfusion", 0.015, 1.8, (x, y, z0 + 0.9), "metal_blanc", seg=6),
            box("perfusion_pied", (0.45, 0.45, 0.03), (x, y, z0 + 0.03), "metal_blanc"),
            box("poche", (0.1, 0.04, 0.18), (x + 0.08, y, z0 + 1.65), "nappe_blanche")]


def curtain(a, b, z0, h=1.9):
    ax, ay = a
    bx, by = b
    L = math.hypot(bx - ax, by - ay)
    ang = math.atan2(by - ay, bx - ax)
    return [box("rideau_tringle", (L, 0.03, 0.03), ((ax + bx) / 2, (ay + by) / 2, z0 + h + 0.15), "metal_blanc", rot_z=ang),
            box("rideau", (L, 0.02, h - 0.25), ((ax + bx) / 2, (ay + by) / 2, z0 + 0.25 + (h - 0.25) / 2), "rideau_vert", rot_z=ang)]


def outer_walls(w, d, top, t, key, ops, style, plinth="soubassement"):
    """Anneau de murs extérieurs sur toute la hauteur (fondation comprise) + ouvertures à appui absolu."""
    p = [M.floor_slab(w - 0.05, d - 0.05)]
    wall = walls_rect(w, d, top, t, key)
    p.append(cut_openings(wall, ops, w, d, t))
    if plinth:
        pl = M.plinth_rect(w, d, plinth)
        pl = cut_openings(pl, [o for o in ops if o.kind in ("porte", "rideau") and o.sill < 0.5], w + 0.06, d + 0.06, 0.12)
        p.append(pl)
    p += opening_details(ops, w, d, t, style)
    for o in ops:
        if o.kind in ("porte", "rideau") and o.sill < 0.5:
            c = {"S": o.pos, "N": -o.pos, "E": o.pos, "O": -o.pos}[o.side]
            p += door_ramp(w, d, o.side, c, o.width - 0.1)
    return p


def floor_finish(x0, y0, x1, y1, z, key):
    return box("revetement", (x1 - x0, y1 - y0, 0.02), ((x0 + x1) / 2, (y0 + y1) / 2, z - 0.01 + 0.005), key)


# ---------------------------------------------------------------------------
# 1. Église
# ---------------------------------------------------------------------------
def eglise_interieur():
    """Église en briques crépies où l'on entre : portail en arc ouvert, nef à bancs (allée centrale), chœur
    surélevé de 3 marches avec autel, ambon et croix, tribune en bois au-dessus de l'entrée avec son escalier,
    entraits de charpente, porte latérale vers la sacristie (extérieur est)."""
    w, d, h, t = 12.0, 24.0, 6.0, 0.35
    xi, yi = w / 2 - t, d / 2 - t        # demi-dimensions intérieures
    z0 = 0.12
    ops = [Opening("S", 0.0, 1.9, 2.9, 0.0, "porte_arc"), Opening("S", -3.6, 1.0, 2.0, 1.6, "fenetre_arc"), Opening("S", 3.6, 1.0, 2.0, 1.6, "fenetre_arc")]
    for k in range(5):
        y = -d / 2 + 3.0 + k * 4.4
        ops.append(Opening("E", y, 1.1, 2.4, 1.6, "fenetre_arc"))
        ops.append(Opening("O", -y, 1.1, 2.4, 1.6, "fenetre_arc"))
    side_door = op("E", 6.4, 1.1, 2.2, 0.0, "porte")
    ops.append(side_door)
    p = [M.floor_slab(w - 0.05, d - 0.05)]
    wall = walls_rect(w, d, h, t, "crepi_creme")
    wall = cut_openings(wall, ops, w, d, t)
    wall = apply_boolean(wall, arched_cutters(ops, w, d, t))
    p.append(wall)
    p += opening_details([side_door], w, d, t, {"porte": None})
    # baies en arc (vitraux sombres) et portail : on garde les détails de batiments_ville sans les battants ni les marches
    arc = V.arch_details(ops, w, d, t, "bois_peint_vert")
    for ob in arc:
        if ob.name.startswith(("porte", "marche")):
            bpy.data.objects.remove(ob, do_unlink=True)
        else:
            p.append(ob)
    # portail : deux battants ouverts rabattus contre le mur intérieur, deux marches et rampe de seuil
    for s in (-1, 1):
        p.append(box("battant", (0.07, 0.92, 2.85), (s * 1.0, -yi + 0.5, 1.45), "bois_peint_vert"))
    p.append(box("marche", (3.2, 1.2, 0.14), (0, -d / 2 - 0.6, 0.0), "ciment"))
    p += door_ramp(w, d, "S", 0.0, 1.8)
    p.append(M.plinth_rect(w, d, "soubassement", h=0.6))
    p[-1] = cut_openings(p[-1], [Opening("S", 0.0, 1.9, 2.9, 0.0, "porte"), side_door], w + 0.06, d + 0.06, 0.12)
    p += door_ramp(w, d, "E", 6.4, 1.0)
    for k in range(6):
        y = -d / 2 + 0.8 + k * 4.5
        for s in (-1, 1):
            if s > 0 and abs(y - 6.4) < 1.0:
                continue
            p.append(box("contrefort", (0.5, 0.6, 3.2), (s * (w / 2 + 0.25), y, 1.0), "crepi_creme"))
    # sol : carrelage, allée centrale plus claire
    p.append(floor_finish(-xi, -yi, xi, yi, z0 + 0.01, "carrelage"))
    p.append(floor_finish(-1.0, -yi, 1.0, 8.0, z0 + 0.02, "carrelage_gris"))
    # ---- bancs : deux rangées de 10, allée centrale de 2 m, allées latérales
    for k in range(10):
        y = -6.8 + k * 1.3
        for s in (-1, 1):
            p += pew(s * 2.6, y, z0, 3.1)
    # ---- chœur : estrade de 0,45 m, 3 marches sur toute la largeur centrale
    yc = 8.4
    p.append(box("estrade", (2 * xi, yi - yc, 0.45 + 0.6), (0, (yc + yi) / 2, z0 + 0.45 - (0.45 + 0.6) / 2), "carrelage"))
    p += stair_flight(0.0, yc - 0.9, 0.0, 7.0, z0, 0.45, 3, 0.3, "carrelage")
    zc = z0 + 0.45
    p.append(box("autel", (2.4, 0.9, 1.0), (0, 10.0, zc + 0.5), "crepi_blanc"))
    p.append(box("nappe", (2.5, 1.0, 0.02), (0, 10.0, zc + 1.01), "nappe_blanche"))
    p.append(box("nappe_tombe", (2.5, 0.02, 0.4), (0, 9.5, zc + 0.8), "nappe_blanche"))
    for s in (-1, 1):
        p.append(cyl("bougie", 0.04, 0.35, (s * 0.8, 10.1, zc + 1.2), "bougie", seg=8))
        p.append(cyl("chandelier", 0.08, 0.04, (s * 0.8, 10.1, zc + 1.03), "rouille", seg=8))
    p.append(box("ambon", (0.6, 0.5, 1.15), (-3.6, 9.0, zc + 0.575), "bois_sombre"))
    p.append(box("ambon_pupitre", (0.7, 0.55, 0.05), (-3.6, 8.95, zc + 1.18), "bois_sombre", rot=Matrix.Rotation(-0.25, 4, "X")))
    for x in (-1.2, 0.0, 1.2):
        p += chair(x, 11.0, 0.0, zc, "bois_sombre")
    p.append(box("croix_v", (0.2, 0.12, 3.2), (0, yi - 0.07, 4.0), "bois_sombre"))
    p.append(box("croix_h", (1.7, 0.12, 0.2), (0, yi - 0.07, 4.7), "bois_sombre"))
    p.append(box("tenture", (3.6, 0.03, 4.2), (0, yi - 0.02, zc + 2.6), "tissu_rouge"))
    p.append(cyl("tambour", 0.32, 0.6, (4.0, 10.5, zc + 0.3), "tissu_brun", seg=16))
    p.append(cyl("tambour", 0.25, 0.5, (4.6, 10.9, zc + 0.25), "tissu_brun", seg=16))
    # ---- tribune en bois au-dessus de l'entrée + escalier droit le long du mur ouest
    zt = z0 + 3.0
    yt = -8.0
    p.append(box("tribune", (2 * xi, yt + yi, 0.2), (0, (yt - yi) / 2, zt - 0.1), "planches"))
    for x in (-3.2, 3.2):
        p.append(cyl("poteau_tribune", 0.14, zt - 0.2, (x, yt - 0.2, z0 + (zt - 0.2 - z0) / 2), "bois_sombre", seg=10))
    p.append(box("poutre_tribune", (2 * xi, 0.25, 0.3), (0, yt - 0.15, zt - 0.3), "bois_sombre"))
    xs = -xi + 0.55
    L = 18 * 0.27
    p += stair_flight(xs, yt + L, math.pi, 1.0, z0, 3.0, 18, 0.27, "planches", rail=-1)
    p += railing((xs + 0.55, yt), (xi, yt), zt, key="bois_sombre", step=0.2)
    for x in (-3.0, -1.0, 1.0, 3.0):
        p += M.bench((x, -10.5, zt), 1.6)
    p.append(box("harmonium", (1.2, 0.5, 1.0), (3.8, -11.2, zt + 0.5), "bois_sombre"))
    # ---- charpente apparente : entraits à hauteur de corniche
    for k in range(5):
        y = -d / 2 + 2.5 + k * 4.75
        p.append(box("entrait", (w - 0.1, 0.18, 0.22), (0, y, h - 0.2), "bois_sombre"))
        p.append(box("poincon", (0.15, 0.15, 3.3), (0, y, h + 1.6), "bois_sombre"))
    # ---- toit, façade-pignon, clocher (comme l'église de batiments_ville)
    p += M.roof_gable(w, d, h, 3.6, 0.5, "tole_rouille", ridge_axis="Y", gable_key="crepi_creme")
    fy = -d / 2 - 0.05
    p.append(M._solid_from_faces("fronton", [(-w / 2 - 0.3, fy, h - 0.3), (w / 2 + 0.3, fy, h - 0.3), (0, fy, h + 4.6)], [(0, 1, 2)], "crepi_creme", 0.6))
    p.append(box("corniche", (w + 0.8, 0.9, 0.3), (0, fy - 0.05, h - 0.2), "crepi_blanc"))
    for s in (-1, 1):
        ang = math.atan2(4.9, w / 2 + 0.3)
        Lr = math.hypot(4.9, w / 2 + 0.3)
        p.append(box("rampant", (Lr, 0.75, 0.25), (s * (w / 4 + 0.15), fy - 0.05, h - 0.2 + 2.45 + 0.1), "crepi_blanc", rot=Matrix.Rotation(s * ang, 4, "Y")))
        p.append(box("pilastre", (0.6, 0.7, h + 0.4), (s * (w / 2 + 0.05), fy - 0.05, (h - 0.6) / 2 + 0.2), "crepi_blanc"))
    p.append(cyl("oculus", 0.75, 0.15, (0, fy - 0.33, h + 1.6), "vitre_bleue", seg=24, rot=Matrix.Rotation(math.pi / 2, 4, "X")))
    p.append(cyl("oculus_cadre", 0.9, 0.12, (0, fy - 0.3, h + 1.6), "crepi_blanc", seg=24, rot=Matrix.Rotation(math.pi / 2, 4, "X")))
    p.append(box("croix_v", (0.22, 0.22, 2.0), (0, fy - 0.05, h + 5.4), "crepi_blanc"))
    p.append(box("croix_h", (1.2, 0.22, 0.22), (0, fy - 0.05, h + 5.7), "crepi_blanc"))
    bx, by, bs, bh = w / 2 + 1.7, -d / 2 + 1.7, 3.4, 13.0
    tw = walls_rect(bs, bs, bh, 0.3, "crepi_creme")
    tw.location = (bx, by, 0)
    bpy.context.view_layer.update()
    cuts = []
    for k in range(4):
        R = Matrix.Rotation(k * math.pi / 2, 4, "Z")
        c = Vector((bx, by, 0)) + R @ Vector((0, -bs / 2, bh - 2.2))
        cuts.append(box("cut", (1.2, 1.0, 2.0), c, "crepi_creme", rot=R))
        cuts.append(cyl("cut_arc", 0.6, 1.0, c + Vector((0, 0, 1.0)), "crepi_creme", seg=16, rot=R @ Matrix.Rotation(math.pi / 2, 4, "X")))
    p.append(apply_boolean(tw, cuts))
    p.append(box("dalle_cloche", (bs, bs, 0.2), (bx, by, bh - 3.3), "beton_brut"))
    p.append(cyl("cloche", 0.45, 0.8, (bx, by, bh - 2.2), "rouille", seg=16, r2=0.25))
    for z in (h - 0.2, bh - 3.4):
        p.append(walls_rect(bs + 0.2, bs + 0.2, z + 0.25, 0.14, "crepi_blanc", z0=z))
        p[-1].location = (bx, by, 0)
    roof = M.roof_hip(bs, bs, bh, 2.6, 0.35, "tole_rouille")
    for r in roof:
        r.location.x += bx
        r.location.y += by
    p += roof
    p.append(box("croix_cl_v", (0.12, 0.12, 1.4), (bx, by, bh + 3.2), "metal_blanc"))
    p.append(box("croix_cl_h", (0.7, 0.12, 0.12), (bx, by, bh + 3.3), "metal_blanc"))
    p += M.bench((-3.0, -d / 2 - 4.0, 0), 2.4) + M.bench((3.0, -d / 2 - 4.0, 0), 2.4)
    return p


# ---------------------------------------------------------------------------
# 2. Hôpital
# ---------------------------------------------------------------------------
def hopital_interieur():
    """Hôpital R+1 (fictif) où l'on entre. Rez : hall d'accueil, couloir traversant (sorties est et ouest),
    consultation, pharmacie, salle de soins, urgences (porte sur rue), laboratoire, bureau, maternité, réserve.
    Étage : salles de malades (hommes, femmes, pédiatrie), poste des infirmiers, bureau du médecin.
    Cage d'escalier à deux volées ouverte sur le couloir."""
    w, d, t = 24.0, 12.0, 0.25
    xi, yi = w / 2 - t, d / 2 - t
    hf = 3.3
    z = [0.12, 0.12 + hf]
    top = 0.12 + 2 * hf
    yc0, yc1 = -1.45, 0.55            # couloir
    ops = [op("S", 0.0, 2.2, 2.5, 0.0, "porte"), op("S", 9.6, 1.8, 2.4, 0.0, "porte"),
           op("E", -0.45, 1.2, 2.2, 0.0, "porte"), op("O", -0.45, 1.2, 2.2, 0.0, "porte")]
    for x in (-10.0, -5.0, 5.0):
        ops.append(op("S", x, 1.3, 1.3, 1.0))
    for x in (-10.0, -7.0, -4.2, 0.0, 4.6, 7.4, 10.4):
        ops.append(op("S", x, 1.3, 1.3, z[1] + 0.9))
    for x in (-9.5, -4.0, 4.0, 9.5):
        ops.append(op("N", x, 1.3, 1.3, 1.0))
    for x in (-9.5, -4.0, 4.0, 7.2, 10.2):
        ops.append(op("N", x, 1.3, 1.3, z[1] + 0.9))
    for side in ("E", "O"):
        for y in (-3.6, 3.2):
            ops.append(op(side, y, 1.2, 1.3, 1.0))
            ops.append(op(side, y, 1.2, 1.3, z[1] + 0.9))
        ops.append(op(side, -0.45, 1.0, 1.3, z[1] + 0.9))
    style = {"porte": None, "barreaux": True, "appui_ciment": True}
    p = outer_walls(w, d, top + 0.1, t, "crepi_blanc", ops, style, plinth="bande_bleue")
    for k in range(1, 3):
        p.append(box("bande", (w + 0.12, d + 0.12, 0.35), (0, 0, 0.12 + hf * k - 0.25), "bande_bleue"))
        p[-1] = apply_boolean(p[-1], [box("c", (w - 0.2, d - 0.2, 1.0), (0, 0, 0.12 + hf * k - 0.25), "bande_bleue")])
    # escaliers (cage au nord du couloir, x de -1,2 à 1,2)
    st, hole, yend = dogleg(0.0, yc1, z[0], hf, top=True, first=True)
    p += st
    p += slab(w - 0.05, d - 0.05, z[1], [hole], finish="sol_hopital")
    p += slab(w - 0.05, d - 0.05, top, [], finish=None, key="beton_brut")
    p.append(floor_finish(-xi, -yi, xi, yi, z[0] + 0.01, "sol_hopital"))
    for zz in z:
        hh = hf - 0.22
        # murs de la cage (pleins sur les deux niveaux, ouverts sur le couloir)
        for x in (-1.26, 1.26):
            p += wall_line((x, yc1), (x, yi), zz, hh if zz > 0.5 else hf - 0.22)
        # cloisons nord (côté cage exclu)
        p += wall_line((-xi, yc1), (-1.32, yc1), zz, hh, [(xi - 9.0, 1.1), (xi - 4.0, 1.1)])
        p += wall_line((1.32, yc1), (xi, yc1), zz, hh, [(4.0 - 1.32, 1.1), (9.0 - 1.32, 1.1)])
    # ---- rez-de-chaussée
    zz = z[0]
    hh = hf - 0.22
    p += wall_line((-xi, yc0), (-2.5, yc0), zz, hh, [(xi - 9.6, 1.1), (xi - 5.0, 1.1)])
    p += wall_line((2.5, yc0), (xi, yc0), zz, hh, [(5.0 - 2.5, 1.1), (9.6 - 2.5, 1.4)])
    for x in (-7.5, -2.5, 2.5, 7.5):
        p += wall_line((x, -yi), (x, yc0), zz, hh)
    for x in (-6.5, 6.5):
        p += wall_line((x, yc1), (x, yi), zz, hh)
    # hall d'accueil
    p += counter(-1.3, -3.6, math.pi / 2, zz, 2.0, 0.6)
    p.append(box("registre", (0.4, 0.3, 0.04), (-1.3, -3.3, zz + 1.07), "nappe_blanche"))
    p += plastic_chair(-1.9, -3.4, math.pi / 2, zz)
    for k in range(3):
        p += plastic_chair(1.6, -4.8 + k * 0.55, -math.pi / 2, zz, "bleu_plastique")
        p += plastic_chair(1.6, -2.9 + k * 0.55, -math.pi / 2, zz, "jaune_plastique")
    p += sign("ACCUEIL", 1.6, 0.4, (-1.3, -yi + 0.05, 2.6), "panneau_bleu", "panneau_blanc", rot_z=math.pi, size=0.25)
    # consultation (S, x -7,5..-2,5)
    p += table(-5.0, -4.2, 0.0, zz, 1.4, 0.7)
    p += chair(-5.0, -3.6, 0.0, zz) + chair(-5.0, -4.9, math.pi, zz)
    p += couch_exam(-3.3, -3.9, 0.0, zz)
    p += cabinet(-7.15, -4.6, math.pi / 2, zz, 1.0, 0.45, 1.9, "metal_blanc")
    p += curtain((-4.0, -5.7), (-4.0, -2.0), zz)
    # pharmacie (S, x -11,75..-7,5)
    p += counter(-9.8, -3.0, 0.0, zz, 2.6, 0.6)
    for k in range(2):
        p += shelves(-10.6 + k * 2.0, -5.45, math.pi, zz, 1.8, 0.4, 2.1, 5)
    p.append(box("cartons", (0.6, 0.4, 0.4), (-8.0, -5.2, zz + 0.2), "carton"))
    # salle de soins (S, x 2,5..7,5)
    p += couch_exam(4.0, -4.2, 0.0, zz) + couch_exam(6.2, -4.2, 0.0, zz)
    p += iv_pole(4.7, -4.9, zz) + iv_pole(6.9, -4.9, zz)
    p += cabinet(3.1, -2.3, math.pi / 2, zz, 0.9, 0.45, 1.6, "metal_blanc")
    p += table(7.0, -2.3, 0.0, zz, 0.9, 0.5, 0.9, "metal_blanc", "inox")
    # urgences (S, x 7,5..11,75 ; porte sur la rue)
    for x in (8.3, 11.1):
        p += bed(x, -3.0, 0.0, zz, 0.85, 1.95)
    p += iv_pole(11.3, -1.75, zz) + iv_pole(7.8, -1.75, zz)
    # nord : laboratoire, bureau, maternité, réserve
    p += counter(-9.0, yi - 0.4, 0.0, zz, 4.2, 0.65, 0.92, "metal_blanc", "inox")
    p.append(box("microscope", (0.25, 0.3, 0.4), (-9.8, yi - 0.4, zz + 1.12), "metal_peint"))
    p.append(box("centrifugeuse", (0.4, 0.4, 0.3), (-8.4, yi - 0.4, zz + 1.07), "metal_blanc"))
    p += plastic_chair(-9.0, 3.6, 0.0, zz) + plastic_chair(-10.0, 3.6, 0.0, zz)
    p += table(-4.0, 3.6, 0.0, zz, 1.5, 0.75) + chair(-4.0, 4.3, 0.0, zz) + chair(-4.0, 2.9, math.pi, zz)
    p += shelves(-5.5, yi - 0.25, 0.0, zz, 1.5, 0.4, 2.0, 4, "bois_brut")
    p += cabinet(-2.3, yi - 0.3, 0.0, zz, 1.2, 0.5, 1.9)
    for x in (2.8, 4.9):
        p += bed(x, 3.9, 0.0, zz, 0.9, 1.95, net=True)
    p.append(box("berceau", (0.5, 0.8, 0.5), (5.9, 2.0, zz + 0.55), "metal_blanc"))
    p += curtain((3.85, 1.9), (3.85, 5.7), zz)
    for k in range(3):
        p += shelves(7.6 + k * 1.45, yi - 0.25, 0.0, zz, 1.4, 0.45, 2.2, 4)
    for k in range(5):
        p.append(box("carton", (0.6, 0.45, 0.4), (8.4 + (k % 3) * 0.7, 2.0 + (k // 3) * 0.6, zz + 0.2 + 0.0), "carton"))
    # ---- étage
    zz = z[1]
    p += wall_line((-xi, yc0), (xi, yc0), zz, hh, [(xi - 9.0, 1.1), (xi - 0.0, 1.1), (xi + 7.0, 1.1)])
    for x in (-2.5, 2.5):
        p += wall_line((x, -yi), (x, yc0), zz, hh)
    p += wall_line((-6.5, yc1), (-6.5, yi), zz, hh)
    # salle des hommes (S ouest) : 5 lits
    for k in range(5):
        p += bed(-11.0 + k * 1.75, -4.6, math.pi, zz, 0.85, 1.9, net=k % 2 == 0)
        p.append(box("chevet", (0.4, 0.4, 0.6), (-10.2 + k * 1.75, -5.3, zz + 0.3), "metal_blanc"))
    p += iv_pole(-6.5, -3.5, zz)
    # poste des infirmiers (S centre)
    p += counter(0.0, -2.6, 0.0, zz, 2.6, 0.6)
    p += plastic_chair(0.0, -3.3, math.pi, zz) + cabinet(-1.6, -5.4, math.pi, zz, 1.0, 0.45, 1.9, "metal_blanc")
    p += table(1.3, -5.0, 0.0, zz, 1.0, 0.6)
    # pédiatrie (S est) : petits lits
    for k in range(4):
        p += bed(3.6 + k * 2.0, -4.7, math.pi, zz, 0.7, 1.4, sheet="pagne", net=True)
    p += plastic_chair(4.6, -2.6, 0.0, zz, "jaune_plastique") + plastic_chair(8.6, -2.6, 0.0, zz)
    # bureau du médecin (N ouest)
    p += table(-9.0, 3.4, 0.0, zz, 1.6, 0.8) + chair(-9.0, 4.2, 0.0, zz) + chair(-9.2, 2.6, math.pi, zz) + chair(-8.4, 2.6, math.pi, zz)
    p += cabinet(-11.4, 4.6, math.pi / 2, zz) + couch_exam(-7.4, 3.6, 0.0, zz)
    # salle des femmes (N, x -6,5..-1,26 et 1,26..11,75)
    for k in range(2):
        p += bed(-5.4 + k * 2.2, 4.6, 0.0, zz, 0.85, 1.9, net=True)
    for k in range(5):
        p += bed(2.4 + k * 2.0, 4.6, 0.0, zz, 0.85, 1.9, sheet="pagne" if k % 2 else "drap", net=k != 2)
    p += iv_pole(5.4, 3.2, zz) + plastic_chair(3.4, 2.6, math.pi, zz)
    # ---- toit à quatre pans en tôle bleue, auvent des urgences, enseignes
    p += M.roof_hip(w, d, top + 0.1, 1.6, 0.6, "tole_bleue")
    for x in (7.6, 11.6):
        p.append(box("poteau", (0.25, 0.25, 3.0), (x, -d / 2 - 3.2, 1.5), "metal_blanc"))
    p.append(box("auvent", (4.8, 3.6, 0.2), (9.6, -d / 2 - 1.8, 3.05), "metal_blanc"))
    p += sign("HOPITAL", 4.0, 0.8, (-0.0, -d / 2 - 0.12, 3.05), "panneau_blanc", "panneau_bleu")
    p += sign("URGENCES", 3.6, 0.6, (9.6, -d / 2 - 3.65, 2.8), "panneau_rouge", "panneau_blanc")
    p += M.bench((-3.5, -d / 2 - 1.2, 0), 2.4) + M.bench((3.5, -d / 2 - 1.2, 0), 2.4)
    for x in (14.0,):
        p.append(cyl("cuve", 1.0, 2.2, (x, 3.0, 1.35), "citerne_noire", seg=20))
    return p


# ---------------------------------------------------------------------------
# 3. Maison familiale R+1, escalier droit intérieur
# ---------------------------------------------------------------------------
def maison_r1_salon():
    """Maison R+1 crépie ocre. Rez : salon-séjour avec l'escalier droit le long du mur ouest, cuisine (porte de
    service à l'est), chambre des parents. Étage : palier, deux chambres. Toit de tôle à deux pans."""
    w, d, t = 10.0, 8.0, 0.25
    xi, yi = w / 2 - t, d / 2 - t
    h1, h2 = 3.0, 2.8
    z = [0.12, 0.12 + h1]
    top = z[1] + h2
    ops = [op("S", -1.5, 1.0, 2.2, 0.0, "porte"), op("S", -3.6, 1.1, 1.2, 0.95), op("S", 3.0, 1.2, 1.2, 0.95),
           op("N", -2.0, 1.2, 1.2, 0.95), op("N", 3.0, 1.1, 1.1, 1.0), op("E", -1.8, 1.0, 2.1, 0.0, "porte"), op("E", 2.0, 1.1, 1.1, 1.0),
           op("S", -3.0, 0.9, 1.1, z[1] + 0.9), op("S", 1.0, 1.2, 1.2, z[1] + 0.9), op("S", 3.5, 1.2, 1.2, z[1] + 0.9),
           op("N", 1.0, 1.1, 1.1, z[1] + 1.0), op("N", 3.5, 1.1, 1.1, z[1] + 1.0), op("E", -1.8, 1.0, 1.1, z[1] + 1.0),
           op("E", 2.0, 1.0, 1.1, z[1] + 1.0), op("O", 2.8, 0.8, 1.0, z[1] + 1.1)]
    style = {"porte": None, "volets": "bois_peint_bleu", "barreaux": True, "appui_ciment": True}
    p = outer_walls(w, d, top, t, "crepi_ocre", ops, style)
    p.append(floor_finish(-xi, -yi, xi, yi, z[0] + 0.01, "carrelage"))
    # escalier droit : 18 marches de 16,7 cm, giron 27 cm, le long du mur ouest, monte vers le nord
    xs, ys, n, tr = -xi + 0.5, -2.95, 18, 0.27
    L = n * tr
    p += stair_flight(xs, ys, 0.0, 0.96, z[0], h1, n, tr, "ciment", solid=True, rail=1)
    hole = (-xi, ys, xs + 0.5, ys + L)
    p += slab(w - 0.05, d - 0.05, z[1], [hole], finish="carrelage")
    p += slab(w - 0.05, d - 0.05, top, [], finish=None)
    hh1, hh2 = h1 - 0.22, h2 - 0.02
    # rez
    zz = z[0]
    p += wall_line((1.2, -yi), (1.2, yi), zz, hh1, [(yi - 1.8, 1.0), (yi + 3.0, 1.0)])
    p += wall_line((1.26, 0.0), (xi, 0.0), zz, hh1)
    p += sofa(-1.4, 2.9, 0.0, zz, 2.0) + sofa(0.6, 1.2, -math.pi / 2, zz, 1.2, "tissu_bleu")
    p += table(-1.4, 1.75, 0.0, zz, 1.0, 0.55, 0.42)
    p += cabinet(-1.4, 0.55, 0.0, zz, 1.6, 0.45, 0.6)
    p.append(box("televiseur", (0.9, 0.08, 0.55), (-1.4, 0.6, zz + 0.9), "ecran"))
    p += table(-2.4, -1.2, 0.0, zz, 1.3, 0.8)
    for dx, dy, a in ((-0.4, 0.6, 0.0), (0.4, 0.6, 0.0), (-0.4, -0.6, math.pi), (0.4, -0.6, math.pi)):
        p += chair(-2.4 + dx, -1.2 + dy, a, zz)
    p.append(box("calendrier", (0.4, 0.02, 0.55), (0.5, yi - 0.01, zz + 1.6), "nappe_blanche"))
    # cuisine (SE)
    p += counter(3.0, -yi + 0.35, 0.0, zz, 2.6, 0.6, 0.9, "ciment", "carrelage_gris")
    p.append(cyl("brasero", 0.18, 0.3, (3.8, -1.0, zz + 0.15), "rouille", seg=12))
    p.append(cyl("marmite", 0.16, 0.2, (3.8, -1.0, zz + 0.4), "marmite", seg=12))
    p += M.jerrycan((4.4, -0.5, zz), 0.3) + M.jerrycan((4.1, -0.4, zz), -0.2, "bleu_plastique") + M.barrel((1.8, -0.6, zz))
    p += shelves(2.6, -0.27, 0.0, zz, 1.4, 0.35, 1.6, 4)
    # chambre des parents (NE)
    p += bed(3.0, 2.6, 0.0, zz, 1.4, 1.95, sheet="pagne", net=True)
    p += cabinet(xi - 0.3, 1.0, -math.pi / 2, zz, 1.1, 0.55, 1.9)
    p += chair(1.7, 0.5, -math.pi / 2, zz)
    # étage : couloir le long de la trémie (garde-corps), deux chambres
    zz = z[1]
    p += railing((xs + 0.52, ys), (xs + 0.52, ys + L - 0.05), zz)
    p += railing((-xi, ys), (xs + 0.52, ys), zz)
    p += wall_line((-2.4, -yi), (-2.4, yi), zz, hh2, [(yi - 1.8, 1.0), (yi + 2.3, 1.0)], door_h=2.05)
    p += wall_line((-2.34, 0.0), (xi, 0.0), zz, hh2)
    p += bed(0.5, -2.4, math.pi, zz, 1.4, 1.95, sheet="pagne", net=True) + cabinet(3.8, -0.3, 0.0, zz, 1.2, 0.5, 1.9)
    p += bed(0.0, 2.6, 0.0, zz, 0.9, 1.9) + bed(2.4, 2.6, 0.0, zz, 0.9, 1.9, sheet="pagne")
    p += table(4.0, 1.0, math.pi / 2, zz, 1.0, 0.5) + chair(3.5, 1.0, math.pi / 2, zz)
    p.append(box("valise", (0.6, 0.2, 0.4), (-1.6, 3.4, zz + 0.2), "tissu_bleu"))
    p += M.roof_gable(w, d, top, 1.6, 0.5, "tole_rouille", gable_key="crepi_ocre")
    return p


# ---------------------------------------------------------------------------
# 4. Boutique au rez, logement à l'étage
# ---------------------------------------------------------------------------
def maison_boutique_r1():
    """Bâtiment R+1 vert pâle : boutique d'alimentation au rez (rideau métallique levé, comptoir, étagères, sacs,
    casiers de boissons) et sa réserve ; porte sur rue vers une entrée et une cage d'escalier à deux volées qui
    monte au logement (séjour, deux chambres)."""
    w, d, t = 12.0, 9.0, 0.25
    xi, yi = w / 2 - t, d / 2 - t
    h1, h2 = 3.0, 2.8
    z = [0.12, 0.12 + h1]
    top = z[1] + h2
    cx = xi - 1.2
    ops = [op("S", -2.5, 3.2, 2.5, 0.0, "rideau"), op("S", cx, 1.0, 2.2, 0.0, "porte"), op("S", 1.6, 1.0, 1.2, 1.0),
           op("N", -3.5, 1.0, 1.0, 1.1), op("O", -2.0, 1.0, 1.0, 1.1),
           op("S", -4.0, 1.2, 1.2, z[1] + 0.9), op("S", -1.0, 1.2, 1.2, z[1] + 0.9), op("S", 2.0, 1.2, 1.2, z[1] + 0.9),
           op("S", cx, 0.8, 1.0, z[1] + 1.0), op("N", -3.5, 1.1, 1.1, z[1] + 1.0), op("N", 0.8, 1.1, 1.1, z[1] + 1.0),
           op("O", -2.2, 1.1, 1.1, z[1] + 1.0), op("O", 2.2, 1.1, 1.1, z[1] + 1.0)]
    style = {"porte": None, "volets": "bois_peint_vert", "barreaux": True, "appui_ciment": True, "rideau_ouvert": 0.9, "rideau_entree": True}
    p = outer_walls(w, d, top, t, "crepi_vert", ops, style)
    p.append(floor_finish(-xi, -yi, xi, yi, z[0] + 0.01, "carrelage_gris"))
    y0 = yi - (1.2 + 9 * 0.28 + 1.2) - 0.0
    st0, hole, _ = dogleg(cx, y0, z[0], h1, top=True, first=True)
    p += st0
    p += slab(w - 0.05, d - 0.05, z[1], [hole], finish="carrelage")
    p += slab(w - 0.05, d - 0.05, top, [])
    hh1, hh2 = h1 - 0.22, h2 - 0.02
    xw = cx - 1.26
    for zz, hh in ((z[0], hh1), (z[1], hh2)):
        p += wall_line((xw, -yi), (xw, yi), zz, hh, [(yi - 2.6, 1.0)], door_h=min(DOOR_H, hh - 0.1))
    # boutique
    zz = z[0]
    p += wall_line((-xi, 1.6), (xw - 0.06, 1.6), zz, hh1, [(xi + 1.5, 1.0)])
    p += counter(-2.5, -1.6, 0.0, zz, 3.0, 0.6)
    p.append(box("balance", (0.3, 0.3, 0.12), (-1.6, -1.6, zz + 1.11), "metal_blanc"))
    for k in range(3):
        p += shelves(-4.6 + k * 1.9, 1.3, 0.0, zz, 1.8, 0.4, 2.1, 5)
    p += shelves(-xi + 0.25, -2.0, math.pi / 2, zz, 2.0, 0.4, 2.1, 5)
    for k in range(6):
        p.append(box("sac", (0.55, 0.38, 0.26), (1.6 + (k % 2) * 0.6, -2.8 + (k // 2) * 0.45, zz + 0.13 + 0.0), "sac_farine"))
    for k in range(4):
        p.append(box("casier", (0.4, 0.3, 0.3), (2.2, -0.4 + k * 0.0, zz + 0.15 + k * 0.3), "casier_rouge" if k % 2 else "casier_vert"))
    p += plastic_chair(-2.5, -1.0, 0.0, zz)
    # réserve
    for k in range(8):
        p.append(box("carton", (0.6, 0.45, 0.4), (-4.8 + (k % 4) * 0.75, 3.3 + (k // 4) * 0.55, zz + 0.2), "carton"))
    for k in range(4):
        p.append(box("sac", (0.55, 0.38, 0.26), (0.6, 2.6 + k * 0.42, zz + 0.13), "sac_farine"))
    p += M.barrel((1.8, 3.6, zz))
    # entrée côté escalier : vélo appuyé, compteur
    p.append(box("compteur", (0.3, 0.12, 0.4), (xi - 0.07, -2.5, zz + 1.6), "metal_blanc"))
    # logement
    zz = z[1]
    p += wall_line((-xi, 0.6), (xw - 0.06, 0.6), zz, hh2, [(xi - 3.5, 1.0), (xi + 0.6, 1.0)], door_h=2.05)
    p += wall_line((-1.2, 0.66), (-1.2, yi), zz, hh2)
    p += sofa(-3.0, -1.0, 0.0, zz, 2.2, "tissu_vert") + sofa(0.8, -1.6, -math.pi / 2, zz, 1.5, "tissu_vert")
    p += table(-3.0, -2.3, 0.0, zz, 1.0, 0.6, 0.45)
    p += cabinet(-2.0, -yi + 0.3, math.pi, zz, 1.8, 0.45, 0.7)
    p.append(box("televiseur", (0.9, 0.08, 0.55), (-2.0, -yi + 0.35, zz + 1.0), "ecran"))
    p += table(-4.8, -2.5, math.pi / 2, zz, 1.2, 0.8) + chair(-4.8, -1.8, 0.0, zz) + chair(-4.8, -3.2, math.pi, zz)
    p += bed(-3.6, 2.6, 0.0, zz, 1.4, 1.95, sheet="pagne", net=True) + cabinet(-5.4, 1.4, math.pi / 2, zz, 1.0, 0.5, 1.9)
    p += bed(0.2, 2.8, 0.0, zz, 0.9, 1.9) + bed(1.9, 2.8, 0.0, zz, 0.9, 1.9, sheet="pagne")
    p += M.roof_hip(w, d, top, 1.4, 0.5, "tole_rouille")
    p += sign("ALIMENTATION", 3.6, 0.55, (-2.5, -d / 2 - 0.12, 2.9), "panneau_jaune", "texte_noir", size=0.3)
    p += M.bench((1.8, -d / 2 - 1.4, 0), 1.8) + M.jerrycan((-5.0, -d / 2 - 0.8, 0), 0.5)
    return p


# ---------------------------------------------------------------------------
# 5. Maison R+2 (trois niveaux)
# ---------------------------------------------------------------------------
def maison_r2_interieur():
    """Maison de ville R+2 crépie blanche à bandeaux jaunes : entrée et cage d'escalier à deux volées sur trois
    niveaux (côté ouest), séjour et cuisine au rez, deux chambres au 1er avec balcon sur rue, grande pièce
    (atelier de couture / dortoir) au 2e. Toit de tôle verte à quatre pans."""
    w, d, t = 10.0, 10.0, 0.25
    xi, yi = w / 2 - t, d / 2 - t
    hf = 3.0
    z = [0.12, 0.12 + hf, 0.12 + 2 * hf]
    top = 0.12 + 3 * hf
    cx = -xi + 1.2
    xw = cx + 1.26
    ops = [op("S", cx, 1.0, 2.2, 0.0, "porte"), op("S", 1.0, 1.2, 1.2, 0.95), op("S", 3.4, 1.2, 1.2, 0.95),
           op("N", 2.0, 1.1, 1.1, 1.0), op("E", -0.2, 1.0, 2.1, 0.0, "porte"), op("E", 2.6, 1.0, 1.1, 1.0)]
    for lvl in (1, 2):
        zs = z[lvl]
        ops += [op("S", 3.4, 1.2, 1.2, zs + 0.9), op("N", 0.0, 1.1, 1.1, zs + 1.0), op("N", 3.0, 1.1, 1.1, zs + 1.0),
                op("E", -2.0, 1.1, 1.1, zs + 1.0), op("E", 2.6, 1.1, 1.1, zs + 1.0), op("S", cx, 0.8, 1.0, zs + 1.0)]
    ops.append(op("S", 0.6, 1.0, 2.2, z[1], "porte"))          # porte-fenêtre du balcon (1er)
    ops.append(op("S", 0.6, 1.2, 1.2, z[2] + 0.9))
    style = {"porte": None, "volets": "bois_peint_bleu", "barreaux": True, "appui_ciment": True}
    p = outer_walls(w, d, top + 0.1, t, "crepi_blanc", ops, style)
    for k in (1, 2, 3):
        b = box("bandeau", (w + 0.1, d + 0.1, 0.3), (0, 0, 0.12 + hf * k - 0.15), "crepi_jaune")
        p.append(apply_boolean(b, [box("c", (w - 0.2, d - 0.2, 1.0), (0, 0, 0.12 + hf * k - 0.15), "crepi_jaune")]))
    p.append(floor_finish(-xi, -yi, xi, yi, z[0] + 0.01, "carrelage"))
    y0 = yi - (1.2 + 9 * 0.28 + 1.2)
    holes = []
    for lvl in (0, 1):
        st, hole, _ = dogleg(cx, y0, z[lvl], hf, top=(lvl == 1), first=(lvl == 0))
        p += st
        holes.append(hole)
    p += slab(w - 0.05, d - 0.05, z[1], [holes[0]], finish="carrelage")
    p += slab(w - 0.05, d - 0.05, z[2], [holes[1]], finish="carrelage_gris")
    p += slab(w - 0.05, d - 0.05, top, [])
    hh = hf - 0.22
    for zz in z:
        p += wall_line((xw, -yi), (xw, yi), zz, hh, [(yi - 2.5, 1.0)])
    # rez : séjour (sud) et cuisine (nord)
    zz = z[0]
    p += wall_line((xw + 0.06, 0.8), (xi, 0.8), zz, hh, [(1.2 - xw + 0.0, 1.0)])
    p += sofa(1.6, -1.0, 0.0, zz, 2.0, "tissu_brun") + sofa(3.9, -2.6, -math.pi / 2, zz, 1.4, "tissu_brun")
    p += table(1.6, -2.4, 0.0, zz, 1.0, 0.55, 0.42)
    p += cabinet(1.5, -yi + 0.3, math.pi, zz, 1.4, 0.45, 0.6)
    p.append(box("televiseur", (0.8, 0.08, 0.5), (1.5, -yi + 0.35, zz + 0.88), "ecran"))
    p += counter(xi - 0.35, 2.8, math.pi / 2, zz, 3.0, 0.6, 0.9, "ciment", "carrelage_gris")
    p += table(0.4, 2.8, 0.0, zz, 1.2, 0.8) + chair(0.0, 3.5, 0.0, zz) + chair(0.8, 3.5, 0.0, zz) + chair(0.4, 2.1, math.pi, zz)
    p += M.jerrycan((2.4, yi - 0.3, zz), 0.0) + M.barrel((3.4, 1.4, zz))
    p.append(cyl("brasero", 0.18, 0.3, (2.0, 1.5, zz + 0.15), "rouille", seg=12))
    # 1er : deux chambres (sud avec balcon, nord)
    zz = z[1]
    p += wall_line((xw + 0.06, 0.8), (xi, 0.8), zz, hh, [(0.6 - xw, 1.0)])
    p += bed(2.6, -2.4, math.pi / 2, zz, 1.4, 1.95, sheet="pagne", net=True) + cabinet(xi - 0.3, -0.1, -math.pi / 2, zz, 1.0, 0.5, 1.9)
    p += bed(1.2, 3.4, 0.0, zz, 0.9, 1.9) + bed(3.4, 3.4, 0.0, zz, 0.9, 1.9, sheet="pagne")
    p += table(-1.0, 3.6, 0.0, zz, 1.0, 0.5) + chair(-1.0, 3.0, math.pi, zz)
    p += M.balcony(w, d, 1.2, z[1])
    # 2e : grande pièce (atelier de couture) et dortoir
    zz = z[2]
    for k in range(3):
        p += table(0.6 + k * 1.6, -3.2, 0.0, zz, 1.2, 0.6)
        p.append(box("machine_coudre", (0.45, 0.2, 0.3), (0.6 + k * 1.6, -3.25, zz + 0.91), "ecran"))
        p += chair(0.6 + k * 1.6, -2.6, 0.0, zz)
    p.append(box("rouleaux_tissu", (1.6, 0.5, 0.5), (3.6, -0.6, zz + 0.25), "pagne"))
    for k in range(3):
        p.append(box("matelas_sol", (0.9, 1.9, 0.15), (0.2 + k * 1.4, 3.3, zz + 0.075), "matelas"))
        p.append(box("pagne_sol", (0.92, 1.2, 0.02), (0.2 + k * 1.4, 3.0, zz + 0.16), "pagne" if k % 2 else "tissu_bleu"))
    p += M.roof_hip(w, d, top + 0.1, 1.5, 0.5, "tole_verte")
    return p


BATIMENTS = [
    ("eglise_interieur", eglise_interieur),
    ("hopital_interieur", hopital_interieur),
    ("maison_r1_salon", maison_r1_salon),
    ("maison_boutique_r1", maison_boutique_r1),
    ("maison_r2_interieur", maison_r2_interieur),
]

# niveaux de coupe pour les rendus de contrôle (hauteurs au-dessus desquelles on enlève tout)
COUPES = {
    "eglise_interieur": [4.6],
    "hopital_interieur": [2.6, 5.9],
    "maison_r1_salon": [2.4, 5.2],
    "maison_boutique_r1": [2.4, 5.2],
    "maison_r2_interieur": [2.4, 5.4, 8.4],
}


def cut_above(ob, zc):
    """Copie de l'objet coupée à la hauteur zc (tout ce qui est au-dessus est supprimé), rampes invisibles ôtées."""
    me = ob.data.copy()
    cp = bpy.data.objects.new(ob.name + "_coupe", me)
    bpy.context.scene.collection.objects.link(cp)
    bm = bmesh.new()
    bm.from_mesh(me)
    ri = [i for i, m in enumerate(me.materials) if m and m.name.startswith(RAMP)]
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in ri], context="FACES")
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, zc), plane_no=(0, 0, 1), clear_outer=True)
    bm.to_mesh(me)
    bm.free()
    return cp


# demi-dimensions intérieures (nu intérieur des murs) et hauteur max des pièces « intérieur »
INNER = {
    "eglise_interieur": (5.65, 11.65, 6.0),
    "hopital_interieur": (11.75, 5.75, 1e9),
    "maison_r1_salon": (4.75, 3.75, 1e9),
    "maison_boutique_r1": (5.75, 4.25, 1e9),
    "maison_r2_interieur": (4.75, 4.75, 1e9),
}


def _net_alpha(ob):
    if ob is None:
        return
    for m in ob.data.materials:
        if m and m.name.startswith("moustiquaire"):
            # tulle de moustiquaire : semi-transparent (exporté en glTF alphaMode BLEND)
            m.node_tree.nodes.get("Principled BSDF").inputs["Alpha"].default_value = 0.35
            m.blend_method = "BLEND"


def main():
    import argparse
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--textures", default="")
    ap.add_argument("--out", default=os.path.join(os.getcwd(), "interieurs_export"))
    ap.add_argument("--render", default="")
    ap.add_argument("--only", type=int, default=0)
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--coupe", action="store_true")
    ap.add_argument("--no-export", action="store_true")
    a, _ = ap.parse_known_args(argv)
    Ctx.tex_dir = os.path.abspath(a.textures) if a.textures and os.path.isdir(a.textures) else ""
    for i, (name, fn) in enumerate(BATIMENTS, start=1):
        if a.only and a.only != i:
            continue
        M.clear_scene()
        if not a.render:
            # export du jeu : coque + intérieur séparés (l'intérieur n'est dessiné que près du joueur)
            hx, hy, top = INNER[name]
            ob, ins = M.build_house_split(200 + i, name, fn, hx, hy, top)
            _net_alpha(ob)
            _net_alpha(ins)
            tc = sum(len(p.vertices) - 2 for p in ob.data.polygons)
            ti = sum(len(p.vertices) - 2 for p in ins.data.polygons) if ins else 0
            path = M.export_gltf(ob, a.out, ins)
            print(f"{name}: coque {tc} + intérieur {ti} triangles -> {path}", flush=True)
            continue
        ob = M.build_house(200 + i, name, fn)
        for m in ob.data.materials:
            if m and m.name.startswith("moustiquaire"):
                # tulle de moustiquaire : semi-transparent (exporté en glTF alphaMode BLEND)
                m.node_tree.nodes.get("Principled BSDF").inputs["Alpha"].default_value = 0.35
                m.blend_method = "BLEND"
        tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        if not a.no_export:
            path = M.export_gltf(ob, a.out)
            print(f"{name}: {tris} triangles, {len(ob.data.materials)} matériaux -> {path}", flush=True)
        if a.render:
            os.makedirs(a.render, exist_ok=True)
            if not a.coupe:
                M.setup_render(ob, samples=a.samples)
                M.render(os.path.join(os.path.abspath(a.render), name + ".png"))
                continue
            for k, zc in enumerate(COUPES[name]):
                for o in list(bpy.context.scene.objects):
                    if o.name.endswith("_coupe"):
                        bpy.data.objects.remove(o, do_unlink=True)
                cp = cut_above(ob, zc)
                ob.hide_render = True
                if k == 0:
                    M.setup_render(ob, samples=a.samples)
                    bpy.context.scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
                cam = bpy.context.scene.camera
                bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
                mn = Vector((min(v.x for v in bb), min(v.y for v in bb), 0))
                mx = Vector((max(v.x for v in bb), max(v.y for v in bb), 0))
                ctr = (mn + mx) / 2
                ctr.z = zc - 1.5
                span = max(mx.x - mn.x, mx.y - mn.y)
                cam.data.lens = 30
                cam.location = ctr + Vector((span * 0.35, -span * 0.75, span * 0.95))
                cam.rotation_euler = (ctr - cam.location).to_track_quat("-Z", "Y").to_euler()
                M.render(os.path.join(os.path.abspath(a.render), f"{name}_niveau{k}.png"))


if __name__ == "__main__":
    main()
