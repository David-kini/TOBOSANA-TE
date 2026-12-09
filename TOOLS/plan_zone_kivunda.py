"""Plan de la carte « Kivunda et la ville » (Zone 1 Collines de Kivunda + pont sur la Luhoma + Zone 4 ville).
Reconstitue les deux images de référence : village de Kivunda sur sa colline (carrefour, marché, école à étage,
église, château d'eau, maisons en briques et clôtures) ; rivière Luhoma et pont en arc en béton ; ville à l'est
(avenue goudronnée, rues en terre en damier, immeubles à 3 et 4 niveaux au centre, parcelles murées autour).

Écrit PLANS/zone_kivunda_plan.json et .png. Mètres ; x = est, z = nord (coordonnées Godot). Tout est fictif.
Usage : python plan_zone_kivunda.py [dossier_sortie]
"""
import json
import math
import random
import sys

OUT = sys.argv[1] if len(sys.argv) > 1 else "PLANS"
SIZE = 1024
rng = random.Random(20261208)


# --- Rivière Rutshuru (ex-« Luhoma », nord-sud), même fonction que KivundaRelief côté Godot
def river_x(z):
    return 505.0 + 28.0 * math.sin(z * 0.0065 + 0.5) + 10.0 * math.sin(z * 0.017)


RIVER = [(round(river_x(z), 1), z) for z in range(-40, SIZE + 41, 16)]
RIVER_W = 30.0

# --- Route principale : ouest -> village (carrefour) -> descente -> pont -> avenue de la ville -> est
V = (250.0, 560.0)          # carrefour du village (image 2)
BRIDGE_Z = 505.0
bx = river_x(BRIDGE_Z)
ROAD = [(-30, 585), (60, 580), (150, 568), (V[0], V[1]), (310, 548), (380, 530), (440, 512), (bx - 40, BRIDGE_Z + 2),
        (bx, BRIDGE_Z), (bx + 40, BRIDGE_Z - 2), (630, 500), (690, 500), (1060, 500)]
ROAD_W = 9.0

# --- Rues secondaires : (nom, points, largeur, revêtement)
STREETS = []


def street(name, pts, w, surface="terre"):
    STREETS.append({"name": name, "points": [[round(x, 1), round(z, 1)] for x, z in pts], "largeur_m": w, "revetement": surface})


# village : rue nord-sud du carrefour vers l'église (nord) et vers les champs (sud)
street("Rue de l'église", [(V[0], V[1]), (252, 600), (251, 626)], 8.0)
street("Rue du sud", [(V[0], V[1]), (246, 500), (238, 430), (226, 360)], 7.0)
street("Chemin du marché", [(V[0], V[1]), (296, 600), (332, 640)], 5.5)
street("Chemin des collines", [(252, 600), (200, 645), (150, 700)], 5.0)
street("Chemin ouest", [(246, 500), (180, 490), (120, 470)], 5.0)
street("Sentier de la rivière", [(380, 530), (420, 600), (470, 640)], 3.5)
# ville : damier (avenue z = 500, déjà la route principale)
TOWN_X = [680, 740, 800, 860, 920, 980]
TOWN_Z = [380, 440, 560, 620, 680]
for x in TOWN_X:
    surf = "goudron" if x == 800 else "terre"
    street("Rue %d" % x, [(x, 330), (x, 720)], 12.0 if x == 800 else 9.0, surf)
for z in TOWN_Z:
    street("Rue z%d" % z, [(650, z), (1010, z)], 9.0)
street("Route de Mulenge", [(980, 720), (990, 820), (1010, 920), (1040, 1040)], 8.0)
street("Route de Nyabisa", [(680, 380), (650, 330), (630, 250), (620, 150)], 8.0)

# --- objets
objects = []
placed = []   # (x, z, rayon)


def add(kind, x, z, yaw=0.0, **kw):
    o = {"type": kind, "x": round(x, 2), "z": round(z, 2), "yaw": round(yaw, 1)}
    o.update(kw)
    objects.append(o)
    return o


# catalogue : modèle -> (largeur de façade, profondeur) en m, empreinte au sol avec annexes
CAT = {
    "ville/eglise_interieur": (17.0, 27.0), "ville/hopital_interieur": (31.0, 20.0),
    "ville/maison_r1_salon": (11.0, 9.0), "ville/maison_boutique_r1": (12.5, 10.5), "ville/maison_r2_interieur": (10.5, 11.5),
    "ville/immeuble_r2_ocre": (12.5, 11.5), "ville/immeuble_r2_blanc": (11.0, 10.5), "ville/immeuble_r3_jaune": (14.5, 12.5),
    "ville/immeuble_r2_inacheve": (12.0, 10.0), "ville/ecole_primaire": (35.0, 13.0), "ville/eglise_clocher": (17.0, 27.0),
    "ville/chateau_eau": (7.0, 7.0), "ville/centre_sante": (23.0, 11.5), "ville/station_service": (16.5, 12.5), "ville/kiosque": (4.0, 4.0),
    "ville/immeuble_r2_toit_rouge": (14.5, 11.5), "ville/immeuble_r4_bureaux": (17.0, 13.5),
    "ville/immeuble_r2_arcades": (16.0, 14.5), "ville/immeuble_r3_balcons": (13.5, 12.5), "ville/rangee_boutiques": (21.5, 9.5),
    "ville/maison_etage_interieur": (13.5, 9.5),
    "maison_01_pise_chaume": (7.0, 7.5), "maison_02_case_ronde": (6.0, 6.0), "maison_03_briques_tole": (8.0, 7.0),
    "maison_04_crepie_veranda": (9.0, 9.0), "maison_05_planches_appentis": (8.0, 7.0), "maison_06_boutique": (12.0, 7.0),
    "maison_07_longue_adobe": (7.0, 7.0), "maison_08_cuisine_exterieure": (9.0, 9.5), "maison_09_peinte_barreaux": (8.0, 7.0),
    "maison_10_endommagee": (9.0, 8.0), "maison_11_etage_balcon": (10.5, 9.5), "maison_12_boutique_etage": (8.5, 8.5),
}

SEGS = []  # tous les axes de circulation : (a, b, demi-largeur)
for i in range(len(ROAD) - 1):
    SEGS.append((ROAD[i], ROAD[i + 1], ROAD_W / 2))
for s in STREETS:
    p = s["points"]
    for i in range(len(p) - 1):
        SEGS.append((tuple(p[i]), tuple(p[i + 1]), s["largeur_m"] / 2))


def seg_dist(px, pz, a, b):
    ax, az = a
    bx_, bz = b
    dx, dz = bx_ - ax, bz - az
    L2 = dx * dx + dz * dz
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / L2))
    return math.hypot(px - (ax + dx * t), pz - (az + dz * t))


def street_clear(x, z, r):
    for a, b, hw in SEGS:
        if seg_dist(x, z, a, b) < hw + r:
            return False
    return True


def free(x, z, r):
    if abs(x - river_x(z)) < RIVER_W / 2 + 14 + r:
        return False
    for (px, pz, pr) in placed:
        if math.hypot(x - px, z - pz) < pr + r:
            return False
    return 0 < x < SIZE and 0 < z < SIZE


def place_building(model, x, z, yaw, extra_r=0.0, check_streets=True, **kw):
    w, d = CAT[model]
    r = 0.5 * math.hypot(w, d) * 0.92 + extra_r
    if not free(x, z, r):
        return None
    if check_streets and not street_clear(x, z, 0.5 * min(w, d) + 0.5):
        return None
    placed.append((x, z, r))
    return add("batiment", x, z, yaw, model=model, **kw)


def frontage(a, b, side, models, setback, gap=(1.5, 4.0), margin=8.0, walls=False, plot_extra=(3.0, 5.0)):
    """Aligne des bâtiments le long d'un segment (a -> b), du côté side (+1 = gauche dans le sens a->b), façade vers la rue."""
    ax, az = a
    bx_, bz = b
    L = math.hypot(bx_ - ax, bz - az)
    ux, uz = (bx_ - ax) / L, (bz - az) / L
    nx, nz = -uz * side, ux * side          # normale vers le côté choisi
    face_yaw = math.degrees(math.atan2(-nx, -nz))
    s = margin
    while s < L - margin:
        model = models() if callable(models) else rng.choice(models)
        w, d = CAT[model]
        pw, pd = (w + plot_extra[0], d + plot_extra[1]) if walls else (w, d)
        if s + pw > L - margin:
            break
        off = setback + pd / 2
        cx = ax + ux * (s + pw / 2) + nx * off
        cz = az + uz * (s + pw / 2) + nz * off
        if walls:
            ok = free(cx, cz, 0.5 * math.hypot(pw, pd) * 0.9) and street_clear(cx, cz, 0.5 * min(pw, pd) - 0.5)
            if ok:
                placed.append((cx, cz, 0.5 * math.hypot(pw, pd) * 0.9))
                hx = cx - nx * (pd / 2 - d / 2 - 1.5)
                hz = cz - nz * (pd / 2 - d / 2 - 1.5)
                hx += nx * 0.0
                add("batiment", cx + nx * 1.0, cz + nz * 1.0, face_yaw, model=model)
                add("parcelle", cx, cz, face_yaw, largeur=round(pw, 2), profondeur=round(pd, 2), portail=round(rng.uniform(-pw / 4, pw / 4), 2),
                    mur=rng.choice(["brique", "brique", "crepi", "parpaing"]))
                s += pw + rng.uniform(*gap) * 0.3
                continue
        else:
            if place_building(model, cx, cz, face_yaw):
                s += pw + rng.uniform(*gap)
                continue
        s += 3.0


def seg_point(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


# ======================= VILLAGE DE KIVUNDA (image 2) =======================
add("depart", 247, 492, 0.0, note="sur la rue du sud, regard vers le nord (carrefour, marché, église)")
# monuments
place_building("ville/eglise_interieur", 250, 648, 180.0, check_streets=False, nom="Église de Kivunda")
place_building("ville/chateau_eau", 217, 668, 0.0, check_streets=False, nom="Château d'eau du village")
place_building("ville/ecole_primaire", 209, 598, 90.0, check_streets=False, nom="École primaire de Kivunda (2 niveaux)")
add("place", 284, 584, 0.0, rayon=24, nom="Place du marché")
add("place", 250, 640, 0.0, rayon=24, nom="Parvis de l'église")
add("place", 200, 600, 0.0, rayon=26, nom="Cour de l'école")
placed.append((284, 584, 22))
placed.append((200, 625, 6))
# marché : étals en rangées (bâches bleues / beiges)
for row in range(3):
    for col in range(4):
        x = 271 + col * 7.5 + (row % 2) * 2.0
        z = 572 + row * 9.0
        add("etal", x, z, 90.0 if row % 2 else -90.0, variante=(row * 4 + col) % 8)
add("arbre_isole", 274, 612, 0.0, espece="island_tree_03", echelle=7.5, nom="Grand jacaranda de la place (feuillage teinté)")
# maisons de briques à gauche de la rue du sud (image 2) avec clôtures en bois
VILLAGE = ["maison_03_briques_tole", "maison_03_briques_tole", "maison_09_peinte_barreaux", "maison_04_crepie_veranda",
           "maison_07_longue_adobe", "maison_08_cuisine_exterieure", "maison_05_planches_appentis", "maison_01_pise_chaume",
           "maison_11_etage_balcon", "maison_06_boutique", "maison_12_boutique_etage", "maison_02_case_ronde"]
WEIGHTS = [3, 3, 2, 2, 2, 2, 1, 1, 1, 1, 1, 1]


def vill_model():
    return rng.choices(VILLAGE, WEIGHTS)[0]


south = STREETS[1]["points"]
frontage(tuple(south[0]), tuple(south[1]), 1, ["maison_03_briques_tole", "maison_09_peinte_barreaux", "maison_03_briques_tole"], 9.0, margin=10)
frontage(tuple(south[0]), tuple(south[1]), -1, ["maison_06_boutique", "maison_04_crepie_veranda", "maison_12_boutique_etage"], 8.0, margin=12)
for i in range(len(south) - 1):
    a, b = tuple(south[i]), tuple(south[i + 1])
    frontage(a, b, 1, vill_model, 10.0, gap=(4, 10), margin=6)
    frontage(a, b, -1, vill_model, 10.0, gap=(4, 10), margin=6)
for s in STREETS[2:6]:
    p = s["points"]
    for i in range(len(p) - 1):
        frontage(tuple(p[i]), tuple(p[i + 1]), 1, vill_model, 9.0, gap=(5, 12), margin=6)
        frontage(tuple(p[i]), tuple(p[i + 1]), -1, vill_model, 9.0, gap=(5, 12), margin=6)
for i in range(4):
    a, b = ROAD[i], ROAD[i + 1]
    if i < 3:
        frontage(a, b, 1, vill_model, 10.0, gap=(4, 12), margin=6)
        frontage(a, b, -1, vill_model, 10.0, gap=(4, 12), margin=6)
for i in (4, 5):
    frontage(ROAD[i], ROAD[i + 1], 1, vill_model, 11.0, gap=(8, 18), margin=8)
    frontage(ROAD[i], ROAD[i + 1], -1, vill_model, 11.0, gap=(8, 18), margin=8)
# hameau dispersé sur la colline (maisons hors des rues, comme sur l'image aérienne)
for k in range(70):
    x = rng.uniform(110, 400)
    z = rng.uniform(380, 780)
    m = vill_model()
    place_building(m, x, z, rng.choice([0, 90, 180, -90]) + rng.uniform(-12, 12))
# clôtures en bois le long de la rue du sud (image 2), côté ouest et devant l'école
for (a, b, side) in [((243, 470), (245, 548), 1), ((244, 575), (243, 622), 1), ((200, 520), (243, 522), 1)]:
    ax, az = a
    bx2, bz2 = b
    L = math.hypot(bx2 - ax, bz2 - az)
    nx, nz = -(bz2 - az) / L * side, (bx2 - ax) / L * side
    off = 4.6
    add("cloture", 0, 0, 0, points=[[round(ax + nx * off, 1), round(az + nz * off, 1)], [round(bx2 + nx * off, 1), round(bz2 + nz * off, 1)]], ouvertures=[0.35, 0.72])
# champs en terrasses au sud du village (manioc, haricots) et bananeraies réservées
add("champ", 180, 420, 0.0, taille=[60, 40], culture="manioc")
add("champ", 300, 440, 15.0, taille=[50, 35], culture="haricots")
add("champ", 330, 380, -10.0, taille=[70, 45], culture="maïs")
add("terrain_foot", 150, 640, 10.0, taille=[60, 38], nom="Terrain de football")

# ======================= PONT SUR LA LUHOMA (image 1) =======================
add("pont_arc", bx, BRIDGE_Z, math.degrees(math.atan2(80, -4)), longueur_m=60.0, largeur_m=9.5, arches=3, nom="Pont sur la rivière Rutshuru (béton, arches)")

# ======================= VILLE (image 1, au-delà de la rivière) =======================
add("place", 830, 510, 0.0, rayon=0, nom="Centre-ville")
CENTER = ["ville/immeuble_r2_ocre", "ville/immeuble_r2_blanc", "ville/immeuble_r3_jaune", "ville/immeuble_r2_inacheve", "maison_12_boutique_etage", "ville/immeuble_r2_toit_rouge", "ville/immeuble_r4_bureaux",
          "ville/immeuble_r2_arcades", "ville/immeuble_r3_balcons", "ville/rangee_boutiques"]
CW = [3, 3, 2, 2, 1, 3, 1, 3, 3, 2]


def center_model():
    return rng.choices(CENTER, CW)[0]


MID = ["maison_11_etage_balcon", "maison_12_boutique_etage", "maison_06_boutique", "ville/immeuble_r2_inacheve", "maison_09_peinte_barreaux", "maison_04_crepie_veranda", "ville/immeuble_r2_toit_rouge",
       "ville/rangee_boutiques", "ville/maison_etage_interieur", "ville/immeuble_r3_balcons"]
MW = [3, 3, 2, 1, 2, 2, 2, 2, 3, 1]


def mid_model():
    return rng.choices(MID, MW)[0]


OUTER = ["maison_03_briques_tole", "maison_04_crepie_veranda", "maison_09_peinte_barreaux", "maison_11_etage_balcon", "maison_05_planches_appentis",
         "maison_07_longue_adobe", "maison_08_cuisine_exterieure", "maison_10_endommagee"]
OW = [3, 3, 3, 2, 1, 1, 1, 1]


def outer_model():
    return rng.choices(OUTER, OW)[0]


# équipements de la ville
place_building("ville/station_service", 662, 478, 0.0, check_streets=False, nom="Station-service (fictive)")
place_building("ville/centre_sante", 890, 590, 180.0, check_streets=False, nom="Hôpital / centre de santé")
place_building("ville/chateau_eau", 950, 650, 0.0, check_streets=False, nom="Château d'eau de la ville")
place_building("ville/ecole_primaire", 710, 590, 180.0, check_streets=False, nom="École de la ville (même modèle)")
place_building("ville/eglise_interieur", 950, 410, 0.0, check_streets=False, nom="Église de la ville")
add("place", 830, 410, 0.0, rayon=22, nom="Marché central")
placed.append((830, 410, 24))
for row in range(4):
    for col in range(5):
        add("etal", 814 + col * 7.5, 397 + row * 8.5, 0.0 if row % 2 == 0 else 180.0, variante=(row * 5 + col) % 8)
# avenue : immeubles serrés des deux côtés, façade sur trottoir (centre x 700..1000)
for i, x0 in enumerate(TOWN_X[:-1]):
    x1 = TOWN_X[i + 1]
    core = 740 <= x0 <= 900
    frontage((x0 + 4.5, 500), (x1 - 4.5, 500), 1, center_model if core else mid_model, ROAD_W / 2 + 3.5, gap=(0.5, 2.0), margin=2.5)
    frontage((x1 - 4.5, 500), (x0 + 4.5, 500), 1, center_model if core else mid_model, ROAD_W / 2 + 3.5, gap=(0.5, 2.0), margin=2.5)
# rue goudronnée x = 800 : immeubles aussi
for (z0, z1) in [(380, 440), (440, 500), (500, 560), (560, 620)]:
    frontage((800, z0 + 5), (800, z1 - 5), 1, center_model, 6.0 + 3.0, gap=(0.5, 2.0), margin=2.5)
    frontage((800, z1 - 5), (800, z0 + 5), 1, center_model, 6.0 + 3.0, gap=(0.5, 2.0), margin=2.5)
# autres rues : maisons à étage près du centre, parcelles murées vers l'extérieur
for z in TOWN_Z:
    for i, x0 in enumerate(TOWN_X[:-1]):
        x1 = TOWN_X[i + 1]
        near = abs(z - 500) <= 60 and 740 <= x0 <= 900
        for (a, b) in [((x0 + 4.5, z), (x1 - 4.5, z)), ((x1 - 4.5, z), (x0 + 4.5, z))]:
            if near:
                frontage(a, b, 1, mid_model, 4.5 + 2.0, gap=(1, 3), margin=3)
            else:
                frontage(a, b, 1, outer_model, 4.5 + 1.0, gap=(1, 3), margin=3, walls=True)
for x in TOWN_X:
    zs = [330] + TOWN_Z[:2] + [500] + TOWN_Z[2:] + [720]
    for i in range(len(zs) - 1):
        z0, z1 = zs[i], zs[i + 1]
        hw = 6.0 if x == 800 else 4.5
        for (a, b) in [((x, z0 + 5), (x, z1 - 5)), ((x, z1 - 5), (x, z0 + 5))]:
            frontage(a, b, 1, outer_model, hw + 1.0, gap=(1, 3), margin=3, walls=True)
# kiosques le long de l'avenue
for x in (712, 768, 846, 905, 958):
    add("kiosque", x, 500 + rng.choice([-1, 1]) * (ROAD_W / 2 + 2.0), 0.0)
# poteaux électriques le long de la route et de l'avenue
POLES = []
for i in range(len(ROAD) - 1):
    a, b = ROAD[i], ROAD[i + 1]
    L = math.dist(a, b)
    n = int(L // 38)
    for k in range(n):
        t = (k + 0.5) / max(n, 1)
        x, z = seg_point(a, b, t)
        if abs(x - river_x(z)) < 40:
            continue
        ux, uz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        POLES.append([round(x - uz * (ROAD_W / 2 + 2.2), 1), round(z + ux * (ROAD_W / 2 + 2.2), 1)])
add("ligne_electrique", 0, 0, 0, points=POLES)

# ======================= VÉHICULES (stationnés, garés) =======================
VEH = ["vehicule_4x4_blanc", "pickup_gris", "taxi_break", "moto_125", "microbus", "camion"]


def park(a, b, t, side, model, shift=1.6):
    x, z = seg_point(a, b, t)
    L = math.dist(a, b)
    ux, uz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    nx, nz = -uz * side, ux * side
    for seg in SEGS:
        if seg[0] == a and seg[1] == b:
            hw = seg[2]
            break
    else:
        hw = 4.5
    add("vehicule", x + nx * (hw - shift), z + nz * (hw - shift), math.degrees(math.atan2(ux, uz)) + rng.uniform(-4, 4), model=model)


# village : 4x4 blanc et moto au carrefour (image 2), taxi-moto, pick-up au marché
park(ROAD[3], ROAD[4], 0.35, -1, "vehicule_4x4_blanc", 2.2)
park((250, 560), (252, 610), 0.25, -1, "moto_125", 1.0)
park((250, 560), (296, 600), 0.6, -1, "pickup_gris", 1.6)
park((246, 500), (238, 430), 0.3, 1, "moto_125", 0.9)
park((250, 560), (252, 610), 0.7, 1, "microbus", 1.8)
# ville : véhicules garés le long de l'avenue et des rues
for k in range(22):
    a, b = ROAD[-2], ROAD[-1]
    t = rng.uniform(0.02, 0.85)
    x, z = seg_point(a, b, t)
    if any(abs(x - xs) < 9 for xs in TOWN_X):
        continue
    park(a, b, t, rng.choice([-1, 1]), rng.choices(VEH, [3, 2, 4, 4, 2, 1])[0], 1.6)
for k in range(18):
    s = rng.choice(STREETS[6:17])
    p = s["points"]
    park(tuple(p[0]), tuple(p[1]), rng.uniform(0.08, 0.92), rng.choice([-1, 1]), rng.choices(VEH, [3, 2, 4, 5, 1, 1])[0], 1.4)
park(ROAD[-3], ROAD[-2], 0.0, 1, "camion", 1.6)

# bâtiments où l'on entre (TOOLS/blender/batiments_interieurs.py) : un immeuble sur trois de même gabarit
# est remplacé par une des trois maisons visitables (le tracé de la ville ne change pas)
_visitables = ["ville/maison_r1_salon", "ville/maison_boutique_r1", "ville/maison_r2_interieur"]
_k = 0
for o in objects:
    if o["type"] == "batiment" and o["model"] in ("ville/immeuble_r2_ocre", "ville/immeuble_r3_jaune", "ville/immeuble_r2_toit_rouge"):
        if _k % 3 == 1:
            o["model"] = _visitables[(_k // 3) % 3]
            o["nom"] = "Maison visitable"
        _k += 1

for o in objects:
    if o["type"] == "batiment":
        o["emprise"] = list(CAT[o["model"]])

# ======================= CLAIRIÈRES (pas d'arbres) =======================
clear = []
for o in objects:
    if o["type"] == "batiment":
        w, d = CAT[o["model"]]
        clear.append({"x": o["x"], "z": o["z"], "r": round(0.5 * math.hypot(w, d) + 3.0, 1)})
    elif o["type"] == "parcelle":
        clear.append({"x": o["x"], "z": o["z"], "r": round(0.5 * math.hypot(o["largeur"], o["profondeur"]) + 1.0, 1)})
    elif o["type"] in ("place",) and o.get("rayon", 0) > 0:
        clear.append({"x": o["x"], "z": o["z"], "r": o["rayon"] + 4})
    elif o["type"] in ("champ", "terrain_foot"):
        clear.append({"x": o["x"], "z": o["z"], "r": round(0.5 * math.hypot(*o["taille"]) + 2, 1)})
clear.append({"x": 840, "z": 500, "r": 120})   # centre-ville : pas d'arbres de forêt
clear.append({"x": 250, "z": 585, "r": 60})    # carrefour du village

plan = {
    "nom": "Territoire de Rutshuru : village de Kivunda (fictif) et cité de Rutshuru (Zone 1)",
    "taille_m": [SIZE, SIZE],
    "note": "Territoire de Rutshuru (Nord-Kivu). Kivunda est un village FICTIF ; la ville est la cité de Rutshuru (nom réel, WORLD_DESIGN validé le 09/12/2026). Interprétation originale : ne reproduit pas le plan réel de Rutshuru.",
    "convention": "Coordonnées Godot (x, z). L'image du plan est une vue de dessus fidèle au jeu : -z en haut, +x à droite.",
    "relief": {"riviere": "river_x(z) = 505 + 28 sin(0.0065 z + 0.5) + 10 sin(0.017 z)", "colline_village": [240, 660, 24.0, 230.0],
               "vallee_profondeur_m": 14.0, "vallee_largeur_m": 150.0, "plateau_ville": [840, 510, 200.0, 45.0]},
    "route": {"points": [[round(x, 1), round(z, 1)] for x, z in ROAD], "largeur_m": ROAD_W},
    "rues": STREETS,
    "riviere": {"points": [[x, z] for x, z in RIVER], "largeur_m": RIVER_W, "profondeur_m": 2.8},
    "objets": objects,
    "clairieres_foret": clear,
}
json.dump(plan, open(OUT + "/zone_kivunda_plan.json", "w"), ensure_ascii=False, indent=1)
counts = {}
for o in objects:
    k = o["type"] if o["type"] != "batiment" else ("immeuble" if "immeuble" in o["model"] else ("equipement" if "ville/" in o["model"] else "maison"))
    counts[k] = counts.get(k, 0) + 1
print(counts, "clairières", len(clear))

# --- image du plan
try:
    from PIL import Image, ImageDraw
    S = 1.0
    im = Image.new("RGB", (SIZE, SIZE), (70, 105, 55))
    dr = ImageDraw.Draw(im)
    Y = lambda z: z   # vue de dessus conforme à Godot : -z (nord) en haut, +x à droite
    dr.line([(x, Y(z)) for x, z in RIVER], fill=(60, 110, 160), width=int(RIVER_W))
    for s in STREETS:
        col = (60, 60, 60) if s["revetement"] == "goudron" else (170, 95, 60)
        dr.line([(x, Y(z)) for x, z in s["points"]], fill=col, width=int(s["largeur_m"]))
    dr.line([(x, Y(z)) for x, z in ROAD], fill=(150, 85, 55), width=int(ROAD_W))
    dr.line([(x, Y(z)) for x, z in ROAD[9:]], fill=(60, 60, 60), width=int(ROAD_W + 2))
    for o in objects:
        x, z = o["x"], o["z"]
        if o["type"] == "batiment":
            w, d = CAT[o["model"]]
            a = math.radians(o["yaw"])
            pts = []
            for (u, v) in [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]:
                px = x + u * math.cos(a) + v * math.sin(a)
                pz = z - u * math.sin(a) + v * math.cos(a)
                pts.append((px, Y(pz)))
            col = (230, 200, 90) if "immeuble" in o["model"] else ((230, 230, 230) if "ville/" in o["model"] else (190, 120, 90))
            dr.polygon(pts, fill=col, outline=(40, 40, 40))
        elif o["type"] == "parcelle":
            w, d = o["largeur"], o["profondeur"]
            a = math.radians(o["yaw"])
            pts = []
            for (u, v) in [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]:
                pts.append((x + u * math.cos(a) + v * math.sin(a), Y(z - u * math.sin(a) + v * math.cos(a))))
            dr.polygon(pts, outline=(120, 40, 30))
        elif o["type"] == "etal":
            dr.rectangle([x - 2, Y(z) - 1.5, x + 2, Y(z) + 1.5], fill=(40, 90, 200))
        elif o["type"] == "vehicule":
            dr.ellipse([x - 2, Y(z) - 2, x + 2, Y(z) + 2], fill=(255, 255, 255))
        elif o["type"] == "pont_arc":
            dr.line([(x - 30, Y(z)), (x + 30, Y(z))], fill=(200, 200, 200), width=10)
        elif o["type"] in ("champ", "terrain_foot"):
            w, d = o["taille"]
            dr.rectangle([x - w / 2, Y(z) - d / 2, x + w / 2, Y(z) + d / 2], outline=(220, 220, 120))
        elif o["type"] == "depart":
            dr.ellipse([x - 5, Y(z) - 5, x + 5, Y(z) + 5], fill=(255, 0, 0))
    try:
        from PIL import ImageFont
        fp = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        font = ImageFont.truetype(fp, 18)
        small = ImageFont.truetype(fp, 13)
    except Exception:
        font = small = None
    for (tx, tz, txt, f) in [(110, 345, "VILLAGE DE KIVUNDA (fictif)", font), (bx + 18, 40, "Rivière Rutshuru", font),
                             (bx - 20, BRIDGE_Z + 22, "Pont en arc", small), (700, 300, "RUTSHURU (cité)", font),
                             (290, 560, "Marché", small), (160, 625, "École", small), (232, 670, "Église", small),
                             (800, 452, "Marché central", small), (870, 612, "Hôpital", small), (640, 462, "Station", small),
                             (30, 990, "Plan 1024 x 1024 m, vue de dessus comme dans Godot (-z en haut). Tout est fictif.", small)]:
        dr.text((tx, Y(tz)), txt, fill=(255, 255, 255), font=f, stroke_width=2, stroke_fill=(0, 0, 0))
    im.save(OUT + "/zone_kivunda_plan.png")
except ImportError:
    pass
