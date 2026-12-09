"""Plan de la carte zone 4 « Goma » (chapitre 4, « La ville sous tension », 23 janv. -> fév. 2025).

Interprétation ORIGINALE (ne reproduit pas le plan réel de Goma) : quartiers inventés sur un sol de lave noire, lac Kivu
au sud, volcan au nord. Avenue goudronnée est-ouest (entrée ouest : route de Sake, reliée à la zone 3) et avenue
nord-sud, rond-point central ; marché central, hôpital, école Saint-Joseph (FICTIVE, abri des déplacés), hôtel de ville
(fictif) avec parking, église, station-service, gare routière à l'entrée ouest. Les lieux nommés sont fictifs.
Adaptation du scénario : Goma n'a pas de rivière ; « pont sud » devient l'entrée ouest (gare routière).

Écrit PLANS/zone_goma_plan.json et .png (format de zone_kivunda_plan.json). x = est, z = sud (Godot).
"""
import json
import math
import random
import sys

OUT = sys.argv[1] if len(sys.argv) > 1 else "PLANS"
SIZE = 1024
rng = random.Random(20250123)
SHORE_Z = 930.0

ROAD = [(-30, 640), (60, 632), (140, 625), (260, 620), (400, 620), (520, 620), (660, 620), (800, 615), (940, 610), (1060, 605)]
ROAD_W = 12.0
STREETS = []


def street(name, pts, w, surface="terre"):
    STREETS.append({"name": name, "points": [[round(x, 1), round(z, 1)] for x, z in pts], "largeur_m": w, "revetement": surface})


street("Avenue nord-sud", [(520, 60), (520, 620), (520, 880)], 12.0, "goudron")
street("Boulevard du lac", [(140, 880), (520, 880), (900, 875)], 10.0, "goudron")
GX = [200, 280, 360, 440, 600, 680, 760, 840]
GZ = [300, 380, 460, 540, 700, 780]
for x in GX:
    street("Rue %d" % x, [(x, 250), (x, 875)], 8.0)
for z in GZ:
    street("Rue z%d" % z, [(150, z), (900, z)], 8.0)

CAT = {
    "ville/eglise_interieur": (17.0, 27.0), "ville/hopital_interieur": (31.0, 20.0),
    "ville/maison_r1_salon": (11.0, 9.0), "ville/maison_boutique_r1": (12.5, 10.5), "ville/maison_r2_interieur": (10.5, 11.5),
    "ville/immeuble_r2_ocre": (12.5, 11.5), "ville/immeuble_r2_blanc": (11.0, 10.5), "ville/immeuble_r3_jaune": (14.5, 12.5),
    "ville/immeuble_r2_inacheve": (12.0, 10.0), "ville/ecole_primaire": (35.0, 13.0), "ville/eglise_clocher": (17.0, 27.0),
    "ville/chateau_eau": (7.0, 7.0), "ville/centre_sante": (23.0, 11.5), "ville/station_service": (16.5, 12.5), "ville/kiosque": (4.0, 4.0),
    "ville/immeuble_r2_toit_rouge": (14.5, 11.5), "ville/immeuble_r4_bureaux": (17.0, 13.5),
    "ville/immeuble_r2_arcades": (16.0, 14.5), "ville/immeuble_r3_balcons": (13.5, 12.5), "ville/rangee_boutiques": (21.5, 9.5),
    "ville/maison_etage_interieur": (13.5, 9.5), "ville/mairie": (28.0, 30.0), "ville/hopital": (32.0, 36.0),
    "maison_01_pise_chaume": (7.0, 7.5), "maison_02_case_ronde": (6.0, 6.0), "maison_03_briques_tole": (8.0, 7.0),
    "maison_04_crepie_veranda": (9.0, 9.0), "maison_05_planches_appentis": (8.0, 7.0), "maison_06_boutique": (12.0, 7.0),
    "maison_07_longue_adobe": (7.0, 7.0), "maison_08_cuisine_exterieure": (9.0, 9.5), "maison_09_peinte_barreaux": (8.0, 7.0),
    "maison_10_endommagee": (9.0, 8.0), "maison_11_etage_balcon": (10.5, 9.5), "maison_12_boutique_etage": (8.5, 8.5),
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


objects = []
placed = []


def add(kind, x, z, yaw=0.0, **kw):
    o = {"type": kind, "x": round(x, 2), "z": round(z, 2), "yaw": round(yaw, 1)}
    o.update(kw)
    objects.append(o)
    return o


def free(x, z, r):
    if z > SHORE_Z - 30 - r:
        return False
    if any(math.hypot(x - px, z - pz) < pr + r for (px, pz, pr) in placed):
        return False
    return 10 < x < SIZE - 10 and 10 < z < SIZE - 10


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
                    mur=rng.choice(["lave", "lave", "lave", "crepi", "brique", "parpaing"]))
                s += pw + rng.uniform(*gap) * 0.3
                continue
        else:
            if place_building(model, cx, cz, face_yaw):
                s += pw + rng.uniform(*gap)
                continue
        s += 3.0


def seg_point(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def seg_point(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


C = (520.0, 620.0)
add("depart", 70, 640, 90.0, note="entrée ouest (route de Sake, gare routière) : regard vers l'est, l'avenue")
add("place", C[0], C[1], 0.0, rayon=22, nom="Rond-point central")
placed.append((C[0], C[1], 24))
# --- lieux du scénario (fictifs)
add("place", 400, 500, 0.0, rayon=26, nom="Marché central")
placed.append((400, 500, 28))
for row in range(5):
    for col in range(6):
        add("etal", 383 + col * 7.0, 484 + row * 8.0, 0.0 if row % 2 == 0 else 180.0, variante=(row * 6 + col) % 8)
place_building("ville/rangee_boutiques", 400, 532, 180.0, check_streets=False, nom="Boutiques du marché")
place_building("ville/rangee_boutiques", 400, 467, 0.0, check_streets=False, nom="Boutiques du marché")
place_building("ville/hopital_interieur", 720, 505, 180.0, check_streets=False, nom="Hôpital (fictif)")
add("parcelle", 720, 505, 180.0, largeur=44.0, profondeur=48.0, portail=4.0, mur="brique")
place_building("ville/ecole_primaire", 320, 745, 180.0, check_streets=False, nom="École Saint-Joseph (fictive) : abri des déplacés")
add("parcelle", 320, 745, 180.0, largeur=50.0, profondeur=40.0, portail=0.0, mur="crepi")
add("place", 320, 765, 0.0, rayon=0, nom="Cour de l'école")
place_building("ville/mairie", 640, 735, 180.0, check_streets=False, nom="Hôtel de ville (fictif)")
place_building("ville/eglise_interieur", 480, 420, 90.0, check_streets=False, nom="Église (fictive)")
place_building("ville/station_service", 240, 650, 180.0, check_streets=False, nom="Station-service (fictive)")
place_building("ville/chateau_eau", 860, 420, 0.0, check_streets=False, nom="Château d'eau")
add("place", 110, 600, 0.0, rayon=20, nom="Gare routière (entrée ouest)")
placed.append((110, 600, 22))

CENTER = ["ville/immeuble_r2_ocre", "ville/immeuble_r2_blanc", "ville/immeuble_r3_jaune", "ville/immeuble_r2_inacheve", "maison_12_boutique_etage", "ville/immeuble_r2_toit_rouge", "ville/immeuble_r4_bureaux",
          "ville/immeuble_r2_arcades", "ville/immeuble_r3_balcons", "ville/rangee_boutiques"]
CW = [3, 3, 2, 2, 1, 3, 2, 3, 3, 2]
MID = ["maison_11_etage_balcon", "maison_12_boutique_etage", "maison_06_boutique", "ville/immeuble_r2_inacheve", "maison_09_peinte_barreaux", "maison_04_crepie_veranda", "ville/immeuble_r2_toit_rouge",
       "ville/rangee_boutiques", "ville/maison_etage_interieur", "ville/immeuble_r3_balcons"]
MW = [3, 3, 2, 1, 2, 2, 2, 2, 3, 1]
OUTER = ["maison_03_briques_tole", "maison_04_crepie_veranda", "maison_09_peinte_barreaux", "maison_11_etage_balcon", "maison_05_planches_appentis",
         "maison_07_longue_adobe", "maison_08_cuisine_exterieure", "maison_10_endommagee"]
OW = [3, 3, 3, 2, 2, 1, 1, 1]


def center_model():
    return rng.choices(CENTER, CW)[0]


def mid_model():
    return rng.choices(MID, MW)[0]


def outer_model():
    return rng.choices(OUTER, OW)[0]


# avenues goudronnées : immeubles serrés (centre) puis maisons à étage
XS = [150] + GX[:4] + [520] + GX[4:] + [900]
for i in range(len(XS) - 1):
    x0, x1 = XS[i], XS[i + 1]
    core = 280 <= x0 <= 680
    for (a, b) in [((x0 + 5, 620), (x1 - 5, 620)), ((x1 - 5, 620), (x0 + 5, 620))]:
        frontage(a, b, 1, center_model if core else mid_model, ROAD_W / 2 + 3.5, gap=(0.5, 2.0), margin=3.0)
ZS = [250] + GZ[:4] + [620] + GZ[4:] + [880]
for i in range(len(ZS) - 1):
    z0, z1 = ZS[i], ZS[i + 1]
    core = 460 <= z0 <= 700
    for (a, b) in [((520, z0 + 5), (520, z1 - 5)), ((520, z1 - 5), (520, z0 + 5))]:
        frontage(a, b, 1, center_model if core else mid_model, 6.0 + 3.5, gap=(0.5, 2.0), margin=3.0)
# rues en terre : maisons à étage près du centre, parcelles murées (murs de pierre de lave) plus loin
for z in GZ:
    for i in range(len(XS) - 1):
        x0, x1 = XS[i], XS[i + 1]
        near = abs(z - 620) <= 100 and 360 <= x0 <= 680
        for (a, b) in [((x0 + 5, z), (x1 - 5, z)), ((x1 - 5, z), (x0 + 5, z))]:
            if near:
                frontage(a, b, 1, mid_model, 4.0 + 2.0, gap=(1, 3), margin=3)
            else:
                frontage(a, b, 1, outer_model, 4.0 + 1.0, gap=(1, 3), margin=3, walls=True)
for x in GX:
    for i in range(len(ZS) - 1):
        z0, z1 = ZS[i], ZS[i + 1]
        for (a, b) in [((x, z0 + 5), (x, z1 - 5)), ((x, z1 - 5), (x, z0 + 5))]:
            frontage(a, b, 1, outer_model, 4.0 + 1.0, gap=(1, 3), margin=3, walls=True)
# kiosques et poteaux électriques
for x in (180, 300, 460, 590, 700, 820):
    add("kiosque", x, 620 + rng.choice([-1, 1]) * (ROAD_W / 2 + 2.0), 0.0)
POLES = []
for i in range(len(ROAD) - 1):
    a, b = ROAD[i], ROAD[i + 1]
    L = math.dist(a, b)
    n = int(L // 38)
    for k in range(n):
        x, z = seg_point(a, b, (k + 0.5) / max(n, 1))
        ux, uz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        POLES.append([round(x - uz * (ROAD_W / 2 + 2.2), 1), round(z + ux * (ROAD_W / 2 + 2.2), 1)])
add("ligne_electrique", 0, 0, 0, points=POLES)

# véhicules garés le long des avenues
VEH = ["vehicule_4x4_blanc", "pickup_gris", "taxi_break", "moto_125", "microbus", "camion"]


def park(a, b, t, side, model, shift=1.6, hw=ROAD_W / 2):
    x, z = seg_point(a, b, t)
    L = math.dist(a, b)
    ux, uz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    nx, nz = -uz * side, ux * side
    add("vehicule", x + nx * (hw - shift), z + nz * (hw - shift), math.degrees(math.atan2(ux, uz)) + rng.uniform(-4, 4), model=model)


for k in range(40):
    i = rng.randrange(len(ROAD) - 1)
    park(ROAD[i], ROAD[i + 1], rng.uniform(0.1, 0.9), rng.choice([-1, 1]), rng.choices(VEH, [3, 2, 4, 5, 2, 1])[0])
for k in range(20):
    t = rng.uniform(0.05, 0.95)
    park((520, 250), (520, 875), t, rng.choice([-1, 1]), rng.choices(VEH, [3, 2, 4, 5, 2, 1])[0], hw=6.0)
for k in range(6):
    park((60, 600), (160, 600), k / 6 + 0.05, 1, rng.choice(["microbus", "microbus", "camion", "taxi_break"]), hw=8.0)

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
clear = []
for o in objects:
    if o["type"] == "batiment":
        w, d = CAT[o["model"]]
        clear.append({"x": o["x"], "z": o["z"], "r": round(0.5 * math.hypot(w, d) + 3.0, 1)})
    elif o["type"] == "parcelle":
        clear.append({"x": o["x"], "z": o["z"], "r": round(0.5 * math.hypot(o["largeur"], o["profondeur"]) + 1.0, 1)})
    elif o["type"] == "place" and o.get("rayon", 0) > 0:
        clear.append({"x": o["x"], "z": o["z"], "r": o["rayon"] + 4})
clear.append({"x": 520, "z": 600, "r": 260})

plan = {
    "nom": "Goma (zone 4) : quartiers inventés, janvier-février 2025",
    "taille_m": [SIZE, SIZE],
    "note": "Nord-Kivu, chef-lieu. Interprétation ORIGINALE : ne reproduit pas le plan réel de Goma. Hôpital, école Saint-Joseph, hôtel de ville, marché : lieux fictifs. Lac Kivu au sud, volcan au nord.",
    "convention": "Coordonnées Godot (x, z). Image : -z en haut, +x à droite.",
    "relief": {"rive_lac_z": SHORE_Z, "volcan": "cône au nord, hors carte"},
    "route": {"points": [[round(x, 1), round(z, 1)] for x, z in ROAD], "largeur_m": ROAD_W},
    "rues": STREETS,
    "lac": {"rive_z": SHORE_Z + 30.0},
    "objets": objects,
    "clairieres_foret": clear,
}
json.dump(plan, open(OUT + "/zone_goma_plan.json", "w"), ensure_ascii=False, indent=1)
counts = {}
for o in objects:
    k = o["type"] if o["type"] != "batiment" else ("immeuble" if "immeuble" in o["model"] else ("equipement" if "ville/" in o["model"] else "maison"))
    counts[k] = counts.get(k, 0) + 1
print(counts)

try:
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (SIZE, SIZE), (48, 47, 44))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, SHORE_Z, SIZE, SIZE], fill=(50, 90, 120))
    for s in STREETS:
        dr.line([tuple(p) for p in s["points"]], fill=(30, 30, 30) if s["revetement"] == "goudron" else (95, 85, 75), width=int(s["largeur_m"]))
    dr.line(ROAD, fill=(30, 30, 30), width=int(ROAD_W))
    for o in objects:
        x, z = o["x"], o["z"]
        if o["type"] in ("batiment", "parcelle"):
            w, d = (CAT[o["model"]] if o["type"] == "batiment" else (o["largeur"], o["profondeur"]))
            a = math.radians(o["yaw"])
            pts = [(x + u * math.cos(a) + v * math.sin(a), z - u * math.sin(a) + v * math.cos(a)) for (u, v) in [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]]
            if o["type"] == "parcelle":
                dr.polygon(pts, outline=(120, 60, 40))
            else:
                col = (230, 200, 90) if "immeuble" in o["model"] else ((235, 235, 235) if "ville/" in o["model"] else (190, 120, 90))
                dr.polygon(pts, fill=col, outline=(30, 30, 30))
        elif o["type"] == "etal":
            dr.rectangle([x - 2, z - 1.5, x + 2, z + 1.5], fill=(40, 90, 200))
        elif o["type"] == "depart":
            dr.ellipse([x - 5, z - 5, x + 5, z + 5], fill=(255, 0, 0))
    fp = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    font, small = ImageFont.truetype(fp, 20), ImageFont.truetype(fp, 13)
    for (tx, tz, txt, f) in [(440, 160, "GOMA (interprétation)", font), (350, 445, "Marché central", small), (690, 455, "Hôpital", small),
                             (260, 785, "École Saint-Joseph", small), (600, 775, "Hôtel de ville", small), (60, 570, "Gare routière", small),
                             (20, 660, "← route de Sake (zone 3)", small), (440, 960, "Lac Kivu", font), (430, 20, "↑ volcan (horizon)", small),
                             (30, 1000, "Plan 1024 x 1024 m, vue de dessus (-z en haut). Quartiers et lieux nommés fictifs.", small)]:
        dr.text((tx, tz), txt, fill=(255, 255, 255), font=f, stroke_width=2, stroke_fill=(0, 0, 0))
    im.save(OUT + "/zone_goma_plan.png")
except ImportError:
    pass
