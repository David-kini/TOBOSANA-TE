"""Plan de la carte zone 6 « Rive du lac Kivu : Minova–Kalehe » (chapitre 5, « Les témoins », fév. 2025).

Interprétation ORIGINALE (ne reproduit pas le plan réel de Minova) : petite ville de bord de lac (marché, église,
école, centre de santé, maisons en briques et tôle), plage-port avec pirogues et barques, route du lac vers Kalehe et
Bukavu, collines en terrasses au nord avec des hameaux FICTIFS (cases de chaume et maisons en tôle). Mission prévue :
retrouver les familles parties en bateau. Minova est un lieu réel ; hameaux et lieux nommés de la carte sont fictifs.

Écrit PLANS/zone_sud_kivu_plan.json et .png (même format que les autres plans). x = est, z = sud (Godot).
"""
import json
import math
import random
import sys

OUT = sys.argv[1] if len(sys.argv) > 1 else "PLANS"
SIZE = 1024
rng = random.Random(20250214)


# --- rive du lac (le lac occupe le sud-est) ; même fonction que SudKivuRelief côté Godot
def shore_z(x):
    return 700.0 + 0.18 * (x - 512.0) + 22.0 * math.sin(x * 0.011 + 0.4)


# route du lac (ouest -> est, en retrait de la rive) : vers Bweremana/Sake à l'ouest, Kalehe/Bukavu à l'est
C = (470.0, 560.0)
ROAD = [(-30, 545), (90, 548), (210, 552), (330, 556), C, (590, 575), (700, 598), (810, 622), (930, 650), (1060, 680)]
ROAD_W = 8.0
STREETS = []


def street(name, pts, w, surface="terre"):
    STREETS.append({"name": name, "points": [[round(x, 1), round(z, 1)] for x, z in pts], "largeur_m": w, "revetement": surface})


street("Descente du port", [C, (480, 610), (495, shore_z(495) - 8)], 6.0)
street("Rue du marché", [(330, 556), (340, 610), (360, 640)], 5.0)
street("Rue de l'église", [C, (460, 500), (450, 460)], 5.0)
street("Sentier des collines ouest", [(210, 552), (200, 470), (180, 380), (160, 300)], 3.0)
street("Sentier des collines nord", [(450, 460), (440, 360), (420, 260), (400, 180)], 3.0)
street("Sentier des collines est", [(700, 598), (720, 500), (740, 410), (760, 330)], 3.0)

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
    if z > shore_z(x) - 12 - r:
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


# ======================= MINOVA (interprétation) =======================
add("depart", 120, 548, 90.0, note="route du lac, entrée ouest : regard vers l'est (ville, lac, collines)")
add("place", 345, 612, 0.0, rayon=18, nom="Marché")
place_building("ville/eglise_interieur", 455, 470, 90.0, check_streets=False, nom="Église (interprétation)")
place_building("ville/ecole_primaire", 380, 500, 0.0, check_streets=False, nom="École primaire")
place_building("ville/centre_sante", 600, 530, 180.0, check_streets=False, nom="Centre de santé")
for k in range(14):
    a = (k / 14.0) * 2 * math.pi
    x, z = 345 + math.cos(a) * 12, 612 + math.sin(a) * 12
    add("etal", x, z, math.degrees(-a) + 90, variante=k % 4)
add("kiosque", C[0] + 12, C[1] + 8, 20.0)
add("place", 495, shore_z(495) - 14, 0.0, rayon=14, nom="Plage du port")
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
for i in (2, 3, 4, 5, 6):
    for side in (-1, 1):
        frontage(ROAD[i], ROAD[i + 1], side, rng.uniform(10.0, 12.0), CENTER_MODELS, step=(11.0, 19.0))
frontage(C, (480, 610), 1, 8.0, CENTER_MODELS)
frontage(C, (480, 610), -1, 8.0, CENTER_MODELS)
frontage((330, 556), (340, 610), 1, 8.0, CENTER_MODELS)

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


hamlet("Hameau des collines ouest (fictif)", 170, 340, 7, 55)
hamlet("Hameau des collines nord (fictif)", 420, 250, 7, 55)
hamlet("Hameau des collines est (fictif)", 760, 380, 7, 55)
hamlet("Hameau du bord du lac (fictif)", 820, 700, 4, 35, fields=2)
hamlet("Hameau de la crête (fictif)", 600, 300, 4, 40, fields=3)

# cases isolées le long de la piste, hors du centre : c'est le paysage rural (pas de rangée régulière)
for i in (0, 1, 7, 8):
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

# véhicules : motos, pick-up, camion ; embarcations sur la plage et sur l'eau
add("vehicule", C[0] + 8, C[1] - 6, 75.0, model="moto_125")
add("vehicule", C[0] + 14, C[1] - 7, 80.0, model="moto_125")
add("vehicule", 380, 560, 95.0, model="pickup_gris")
add("vehicule", 640, 590, 110.0, model="camion")
add("vehicule", 250, 556, 95.0, model="microbus")
for k in range(9):
    x = 455 + k * 9 + rng.uniform(-2, 2)
    beached = k % 3 != 2
    add("bateau", x, shore_z(x) + (-1.0 if beached else rng.uniform(12, 30)), rng.uniform(-20, 20) + (90 if beached else rng.uniform(0, 180)),
        model=rng.choice(["lac/pirogue", "lac/pirogue", "lac/barque_moteur", "lac/pirogue_peche"]), echoue=beached)
add("arbre_isole", 345, 612, 0.0, espece="jacaranda", echelle=6.5, nom="Grand arbre du marché")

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
clear.append({"x": C[0], "z": C[1] + 20, "r": 90})

plan = {
    "nom": "Rive du lac Kivu : Minova–Kalehe (zone 6, Sud-Kivu)",
    "taille_m": [SIZE, SIZE],
    "note": "Sud-Kivu, territoire de Kalehe. Minova est un lieu réel ; la carte est une interprétation originale. Hameaux et lieux nommés fictifs.",
    "convention": "Coordonnées Godot (x, z). Image : -z en haut, +x à droite.",
    "relief": {"rive": "shore_z(x) = 700 + 0.18 (x - 512) + 22 sin(0.011 x + 0.4)", "collines_nord_m": 70.0},
    "route": {"points": [[round(x, 1), round(z, 1)] for x, z in ROAD], "largeur_m": ROAD_W},
    "rues": STREETS,
    "lac": {"rive": "shore_z"},
    "objets": objects,
    "clairieres_foret": clear,
}
json.dump(plan, open(OUT + "/zone_sud_kivu_plan.json", "w"), ensure_ascii=False, indent=1)
counts = {}
for o in objects:
    k = o["type"] if o["type"] != "batiment" else ("case" if o["model"].startswith("village/") else "maison")
    counts[k] = counts.get(k, 0) + 1
print(counts)

try:
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (SIZE, SIZE), (55, 95, 50))
    dr = ImageDraw.Draw(im)
    dr.polygon([(x, shore_z(x)) for x in range(0, SIZE + 1, 8)] + [(SIZE, SIZE), (0, SIZE)], fill=(50, 90, 120))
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
    for o in objects:
        if o["type"] == "bateau":
            dr.ellipse([o["x"] - 3, o["z"] - 1.5, o["x"] + 3, o["z"] + 1.5], fill=(200, 180, 140))
    fp = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    font, small = ImageFont.truetype(fp, 18), ImageFont.truetype(fp, 13)
    for o in objects:
        if o["type"] == "hameau":
            dr.text((o["x"] - 60, o["z"] - 70), o["nom"].replace(" (fictif", "\n(fictif"), fill=(255, 255, 255), font=small, stroke_width=2, stroke_fill=(0, 0, 0))
    for (tx, tz, txt, f) in [(380, 530, "MINOVA (interprétation)", font), (500, 850, "Lac Kivu", font), (870, 620, "vers Kalehe, Bukavu →", small), (10, 520, "← vers Bweremana, Sake", small),
                             (30, 990, "Plan 1024 x 1024 m, vue de dessus comme dans Godot (-z en haut). Hameaux fictifs.", small)]:
        dr.text((tx, tz), txt, fill=(255, 255, 255), font=f, stroke_width=2, stroke_fill=(0, 0, 0))
    im.save(OUT + "/zone_sud_kivu_plan.png")
except ImportError:
    pass
