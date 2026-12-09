"""Plan de la carte « Hauteurs de Pinga » (zone 5, chapitre 6 « L'espoir », territoire de Walikale, axe Pinga–Mpeti).

Interprétation ORIGINALE (ne reproduit pas le plan réel de Pinga) : un petit centre sur une crête (marché, église,
école, centre de santé, maisons en briques et tôle) entouré de hameaux FICTIFS de cases en pisé à toit de chaume,
de champs en pente, de bananeraies et de forêt. Un ruisseau sans nom coule au fond de la vallée sud, franchi par une
passerelle en bois ; le hameau au-delà est en partie abandonné (retours progressifs, thème du chapitre).

Écrit PLANS/zone_pinga_plan.json et .png. Même format que zone_kivunda_plan.json. x = est, z = sud (Godot, -z = nord).
Usage : python plan_zone_pinga.py [dossier_sortie]
"""
import json
import math
import random
import sys

OUT = sys.argv[1] if len(sys.argv) > 1 else "PLANS"
SIZE = 1024
rng = random.Random(20261209)


# --- ruisseau (ouest -> est) au fond de la vallée sud ; même fonction que PingaRelief côté Godot
def stream_z(x):
    return 790.0 + 30.0 * math.sin(x * 0.006 + 1.1) + 9.0 * math.sin(x * 0.019)


STREAM = [(x, round(stream_z(x), 1)) for x in range(-40, SIZE + 41, 16)]
STREAM_W = 9.0

# --- piste principale sur la crête (ouest -> centre -> est, vers Mpeti)
C = (512.0, 470.0)   # carrefour du centre
ROAD = [(-30, 540), (80, 528), (190, 505), (300, 488), (410, 478), C, (610, 462), (720, 440), (830, 420), (940, 410), (1060, 400)]
ROAD_W = 7.0

STREETS = []


def street(name, pts, w, surface="terre"):
    STREETS.append({"name": name, "points": [[round(x, 1), round(z, 1)] for x, z in pts], "largeur_m": w, "revetement": surface})


CROSS_X = 575.0
street("Chemin de la vallée", [C, (520, 540), (545, 620), (565, 700), (CROSS_X, stream_z(CROSS_X) - 14), (CROSS_X, stream_z(CROSS_X) + 14), (590, 860), (620, 905)], 4.0)
street("Rue de l'église", [C, (505, 420), (498, 380)], 6.0)
street("Sentier du hameau nord", [(505, 420), (470, 330), (430, 260), (410, 210)], 3.0)
street("Sentier du hameau ouest", [(190, 505), (185, 560), (175, 610)], 3.0)
street("Sentier du hameau est", [(830, 420), (845, 360), (860, 320)], 3.0)
street("Sentier des champs", [(300, 488), (320, 600), (360, 680)], 2.5)

objects = []
placed = []


def add(kind, x, z, yaw=0.0, **kw):
    o = {"type": kind, "x": round(x, 2), "z": round(z, 2), "yaw": round(yaw, 1)}
    o.update(kw)
    objects.append(o)
    return o


CAT = {
    "ville/eglise_interieur": (17.0, 27.0), "ville/hopital_interieur": (31.0, 20.0),
    "ville/maison_r1_salon": (11.0, 9.0), "ville/maison_boutique_r1": (12.5, 10.5), "ville/maison_r2_interieur": (10.5, 11.5),
    # cases de chaume (TOOLS/blender/cases_chaume.py) : emprise avec débord du toit
    "village/case_chaume_01_deux_pans": (6.7, 5.4), "village/case_chaume_02_longue": (9.2, 5.6), "village/case_chaume_03_ronde_petite": (5.0, 5.0),
    "village/case_chaume_04_ronde_grande": (7.6, 7.6), "village/case_chaume_05_torchis": (7.0, 5.4), "village/case_chaume_06_grenier": (3.0, 3.0),
    "village/case_chaume_07_cuisine": (4.8, 4.2), "village/case_chaume_08_abandonnee": (6.7, 5.4),
    # centre : bâtiments existants
    "ville/eglise_clocher": (17.0, 27.0), "ville/ecole_primaire": (35.0, 13.0), "ville/centre_sante": (23.0, 11.5), "ville/kiosque": (4.0, 4.0),
    "maison_01_pise_chaume": (7.0, 7.5), "maison_03_briques_tole": (8.0, 7.0), "maison_04_crepie_veranda": (9.0, 9.0),
    "maison_05_planches_appentis": (8.0, 7.0), "maison_06_boutique": (12.0, 7.0), "maison_07_longue_adobe": (7.0, 7.0),
    "maison_09_peinte_barreaux": (8.0, 7.0), "maison_10_endommagee": (9.0, 8.0), "maison_12_boutique_etage": (8.5, 8.5),
}

SEGS = []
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
    return all(seg_dist(x, z, a, b) >= hw + r for a, b, hw in SEGS)


def free(x, z, r):
    if abs(z - stream_z(x)) < STREAM_W / 2 + 10 + r:
        return False
    if any(math.hypot(x - px, z - pz) < pr + r for (px, pz, pr) in placed):
        return False
    return 20 < x < SIZE - 20 and 20 < z < SIZE - 20


def place_building(model, x, z, yaw, check_streets=True, pad=0.0, **kw):
    w, d = CAT[model]
    r = 0.5 * math.hypot(w, d) * 0.9 + pad
    if not free(x, z, r):
        return None
    if check_streets and not street_clear(x, z, 0.5 * min(w, d) + 1.0):
        return None
    placed.append((x, z, r))
    return add("batiment", x, z, yaw, model=model, **kw)


def seg_point(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def face_yaw(x, z, tx, tz):
    """yaw (degrés) pour que la façade (porte au sud local, -y Blender = +z Godot) regarde le point (tx, tz)."""
    return math.degrees(math.atan2(tx - x, tz - z))


# ======================= CENTRE DE PINGA (interprétation) =======================
add("depart", 186, 515, 0.0, note="piste ouest, à l'entrée du hameau ouest : regard vers le sud-est (cases de chaume, centre au loin)")
add("place", C[0] + 30, C[1] + 30, 0.0, rayon=20, nom="Place du marché")
place_building("ville/eglise_interieur", 470, 395, 90.0, check_streets=False, nom="Église (interprétation)")
place_building("ville/ecole_primaire", 560, 405, 0.0, check_streets=False, nom="École primaire")
place_building("ville/centre_sante", 590, 520, 180.0, check_streets=False, nom="Centre de santé")
for k in range(14):
    a = (k / 14.0) * 2 * math.pi
    x, z = C[0] + 30 + math.cos(a) * 14, C[1] + 30 + math.sin(a) * 14
    add("etal", x, z, math.degrees(-a) + 90, variante=k % 4)
add("kiosque", C[0] + 12, C[1] + 6, 20.0)
CENTER_MODELS = ["maison_03_briques_tole", "maison_06_boutique", "maison_09_peinte_barreaux", "maison_04_crepie_veranda", "maison_12_boutique_etage",
                 "maison_05_planches_appentis", "maison_07_longue_adobe", "maison_10_endommagee", "maison_01_pise_chaume"]


def frontage(a, b, side, setback, models, step=(12.0, 17.0)):
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    ux, uz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    nx, nz = -uz * side, ux * side
    t = 6.0
    while t < L - 6.0:
        m = rng.choice(models)
        x, z = a[0] + ux * t + nx * setback, a[1] + uz * t + nz * setback
        place_building(m, x, z, face_yaw(x, z, x - nx, z - nz) + rng.uniform(-4, 4))
        t += rng.uniform(*step)


# le centre reste petit (bourg enclavé) : maisons en dur seulement autour du carrefour, irrégulières
for i in (4, 5, 6):
    for side in (-1, 1):
        frontage(ROAD[i], ROAD[i + 1], side, rng.uniform(10.0, 13.0), CENTER_MODELS, step=(13.0, 24.0))
frontage(C, (520, 540), 1, 9.0, CENTER_MODELS)
frontage(C, (520, 540), -1, 9.0, CENTER_MODELS)

# ======================= HAMEAUX DE CASES DE CHAUME (fictifs) =======================
HUTS = ["village/case_chaume_01_deux_pans", "village/case_chaume_02_longue", "village/case_chaume_03_ronde_petite",
        "village/case_chaume_04_ronde_grande", "village/case_chaume_05_torchis", "village/case_chaume_01_deux_pans", "village/case_chaume_03_ronde_petite"]


def compound(cx, cz, abandoned=0.0, fence=True):
    """Enclos familial : 2 à 4 cases autour d'une cour en terre battue, cuisine, grenier, parfois une clôture de branches."""
    if not free(cx, cz, 6.0) or not street_clear(cx, cz, 6.0):
        return 0
    n = rng.randint(2, 4)
    a0 = rng.uniform(0, 2 * math.pi)
    made = 0
    for k in range(n):
        a = a0 + k * 2 * math.pi / n + rng.uniform(-0.3, 0.3)
        rad = rng.uniform(8.5, 11.0)
        x, z = cx + math.cos(a) * rad, cz + math.sin(a) * rad
        m = rng.choice(HUTS)
        if rng.random() < abandoned and "ronde" not in m:
            m = "village/case_chaume_08_abandonnee"
        # la porte regarde la cour
        if place_building(m, x, z, face_yaw(x, z, cx, cz) + rng.uniform(-8, 8)):
            made += 1
    a = a0 + math.pi / n
    for m, rad in (("village/case_chaume_07_cuisine", 6.5), ("village/case_chaume_06_grenier", 7.5)):
        a += rng.uniform(0.6, 1.4)
        x, z = cx + math.cos(a) * rad, cz + math.sin(a) * rad
        if rng.random() < 0.85:
            place_building(m, x, z, face_yaw(x, z, cx, cz))
    placed.append((cx, cz, 4.0))
    add("place", cx, cz, 0.0, rayon=0, nom="cour")
    if fence and made >= 2 and rng.random() < 0.6:
        R = 16.5
        pts = []
        gap = rng.uniform(0, 2 * math.pi)
        for k in range(13):
            ang = gap + 0.35 + k * (2 * math.pi - 0.7) / 12
            pts.append([round(cx + math.cos(ang) * R * rng.uniform(0.95, 1.05), 1), round(cz + math.sin(ang) * R * rng.uniform(0.95, 1.05), 1)])
        add("cloture", 0, 0, 0, points=pts, ouvertures=[], style="branches")
    return made


def hamlet(name, cx, cz, n_comp, spread, abandoned=0.0, fields=4):
    count = 0
    tries = 0
    k = 0
    while k < n_comp and tries < 200:
        tries += 1
        a = rng.uniform(0, 2 * math.pi)
        r = spread * math.sqrt(rng.random())
        made = compound(cx + math.cos(a) * r, cz + math.sin(a) * r, abandoned)
        if made:
            count += made
            k += 1
    f = 0
    tries = 0
    while f < fields and tries < 100:
        tries += 1
        a = rng.uniform(0, 2 * math.pi)
        r = spread + rng.uniform(25, 60)
        x, z = cx + math.cos(a) * r, cz + math.sin(a) * r
        size = [rng.choice([30, 40, 50]), rng.choice([25, 30, 40])]
        rr = 0.5 * math.hypot(*size)
        if free(x, z, rr) and street_clear(x, z, rr * 0.7):
            placed.append((x, z, rr))
            add("champ", x, z, rng.uniform(-30, 30), taille=size, culture=rng.choice(["manioc", "haricots", "sorgho", "maïs"]))
            f += 1
    add("hameau", cx, cz, 0.0, nom=name, cases=count)
    return count


hamlet("Hameau de l'ouest (fictif)", 175, 590, 9, 60)
hamlet("Hameau du nord (fictif)", 420, 240, 8, 55)
hamlet("Hameau de l'est (fictif)", 870, 330, 8, 55)
hamlet("Hameau de la crête (fictif)", 300, 420, 5, 40, fields=3)
hamlet("Hameau au-delà du ruisseau (fictif, en partie abandonné)", 640, 905, 7, 55, abandoned=0.45)
hamlet("Hameau de la vallée (fictif)", 380, 690, 5, 45, fields=4)

# cases isolées le long de la piste, hors du centre : c'est le paysage rural (pas de rangée régulière)
for i in (0, 1, 2, 3, 7, 8, 9):
    a, b = ROAD[i], ROAD[i + 1]
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    t = rng.uniform(5, 20)
    while t < L - 5:
        if rng.random() < 0.55:
            side = rng.choice((-1, 1))
            ux, uz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            nx, nz = -uz * side, ux * side
            off = rng.uniform(11, 24)
            x, z = a[0] + ux * t + nx * off, a[1] + uz * t + nz * off
            place_building(rng.choice(HUTS + ["maison_01_pise_chaume", "maison_07_longue_adobe"]), x, z, face_yaw(x, z, x - nx, z - nz) + rng.uniform(-25, 25))
        t += rng.uniform(14, 30)

# véhicules : peu (zone enclavée) : motos-taxis au marché, un pick-up humanitaire sans logo
add("vehicule", C[0] + 8, C[1] - 6, 75.0, model="moto_125")
add("vehicule", C[0] + 14, C[1] - 7, 80.0, model="moto_125")
add("vehicule", 420, 474, 95.0, model="moto_125")
add("vehicule", 600, 470, 100.0, model="pickup_gris")
add("arbre_isole", C[0] + 30, C[1] + 30, 0.0, espece="jacaranda", echelle=7.0, nom="Grand jacaranda du marché")

for o in objects:
    if o["type"] == "batiment":
        o["emprise"] = list(CAT[o["model"]])

clear = []
for o in objects:
    if o["type"] == "batiment":
        w, d = CAT[o["model"]]
        clear.append({"x": o["x"], "z": o["z"], "r": round(0.5 * math.hypot(w, d) + 3.0, 1)})
    elif o["type"] == "place":
        clear.append({"x": o["x"], "z": o["z"], "r": (o["rayon"] + 4) if o["rayon"] else 9.0})
    elif o["type"] == "champ":
        clear.append({"x": o["x"], "z": o["z"], "r": round(0.5 * math.hypot(*o["taille"]) + 2, 1)})
clear.append({"x": C[0] + 20, "z": C[1] + 10, "r": 70})

plan = {
    "nom": "Hauteurs de Pinga (zone 5) : centre de Pinga (interprétation) et hameaux fictifs",
    "taille_m": [SIZE, SIZE],
    "note": "Territoire de Walikale (Nord-Kivu), axe Pinga–Mpeti. Pinga est un lieu réel ; la carte est une interprétation originale. Les hameaux et le ruisseau n'ont pas de nom réel.",
    "convention": "Coordonnées Godot (x, z). Image : -z en haut, +x à droite.",
    "relief": {"ruisseau": "stream_z(x) = 790 + 30 sin(0.006 x + 1.1) + 9 sin(0.019 x)", "crete_z": 480, "crete_hauteur_m": 26.0},
    "route": {"points": [[round(x, 1), round(z, 1)] for x, z in ROAD], "largeur_m": ROAD_W},
    "rues": STREETS,
    "riviere": {"points": [[x, z] for x, z in STREAM], "largeur_m": STREAM_W, "profondeur_m": 1.2},
    "passerelle": {"x": CROSS_X, "z": round(stream_z(CROSS_X), 1), "longueur_m": 22.0, "largeur_m": 3.2},
    "objets": objects,
    "clairieres_foret": clear,
}
json.dump(plan, open(OUT + "/zone_pinga_plan.json", "w"), ensure_ascii=False, indent=1)
counts = {}
for o in objects:
    k = o["type"] if o["type"] != "batiment" else ("case" if o["model"].startswith("village/") else "maison")
    counts[k] = counts.get(k, 0) + 1
print(counts)

try:
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (SIZE, SIZE), (55, 95, 50))
    dr = ImageDraw.Draw(im)
    dr.line(STREAM, fill=(60, 110, 160), width=int(STREAM_W))
    for s in STREETS:
        dr.line([tuple(p) for p in s["points"]], fill=(170, 95, 60), width=int(s["largeur_m"]))
    dr.line(ROAD, fill=(150, 85, 55), width=int(ROAD_W))
    for o in objects:
        x, z = o["x"], o["z"]
        if o["type"] == "batiment":
            w, d = CAT[o["model"]]
            a = math.radians(o["yaw"])
            pts = [(x + u * math.cos(a) + v * math.sin(a), z - u * math.sin(a) + v * math.cos(a)) for (u, v) in [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]]
            col = (200, 170, 100) if o["model"].startswith("village/") else ((230, 230, 230) if "ville/" in o["model"] else (190, 120, 90))
            if "abandonnee" in o["model"]:
                col = (90, 80, 70)
            dr.polygon(pts, fill=col, outline=(40, 40, 40))
        elif o["type"] == "champ":
            w, d = o["taille"]
            dr.rectangle([x - w / 2, z - d / 2, x + w / 2, z + d / 2], outline=(220, 220, 120))
        elif o["type"] == "cloture":
            dr.line([tuple(p) for p in o["points"]], fill=(120, 80, 40), width=1)
        elif o["type"] == "depart":
            dr.ellipse([x - 5, z - 5, x + 5, z + 5], fill=(255, 0, 0))
    dr.line([(CROSS_X, stream_z(CROSS_X) - 11), (CROSS_X, stream_z(CROSS_X) + 11)], fill=(140, 100, 60), width=4)
    fp = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    font, small = ImageFont.truetype(fp, 18), ImageFont.truetype(fp, 13)
    for o in objects:
        if o["type"] == "hameau":
            dr.text((o["x"] - 60, o["z"] - 70), o["nom"].replace(" (fictif", "\n(fictif"), fill=(255, 255, 255), font=small, stroke_width=2, stroke_fill=(0, 0, 0))
    for (tx, tz, txt, f) in [(440, 500, "PINGA (centre, interprétation)", font), (40, 820, "Ruisseau (sans nom)", small), (900, 380, "vers Mpeti →", small),
                             (30, 990, "Plan 1024 x 1024 m, vue de dessus comme dans Godot (-z en haut). Hameaux fictifs.", small)]:
        dr.text((tx, tz), txt, fill=(255, 255, 255), font=f, stroke_width=2, stroke_fill=(0, 0, 0))
    im.save(OUT + "/zone_pinga_plan.png")
except ImportError:
    pass
