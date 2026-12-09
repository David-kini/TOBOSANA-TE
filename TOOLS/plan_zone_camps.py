"""Plan de la carte zone 3 « Sites de déplacés de l'ouest de Goma, vers Sake » (chapitre 2, « Le dernier départ »).

Interprétation ORIGINALE : la route Goma–Sake (goudron) longe le lac Kivu au sud ; au nord de la route, deux sites de
déplacés FICTIFS (inspirés de ce que les rapports décrivent : abris de perches et de bâches serrés sur un sol de lave
noire, allées, points d'eau, latrines, grande tente de distribution, poste de santé). Un petit village le long de la
route (maisons en briques et tôle, marché). Volcan à l'horizon nord. Les sites n'ont pas de nom réel.

Écrit PLANS/zone_camps_plan.json et .png (même format que zone_kivunda_plan.json). x = est, z = sud (Godot).
Usage : python plan_zone_camps.py [dossier_sortie]
"""
import json
import math
import random
import sys

OUT = sys.argv[1] if len(sys.argv) > 1 else "PLANS"
SIZE = 1024
rng = random.Random(20240503)

# route Goma (est) – Sake (ouest), goudronnée, le long du lac (sud)
ROAD = [(-30, 800), (120, 795), (260, 782), (400, 778), (520, 770), (650, 762), (780, 760), (900, 752), (1060, 745)]
ROAD_W = 9.0
SHORE_Z = 905.0   # rive du lac (le lac occupe le sud de la carte)

STREETS = []


def street(name, pts, w, surface="terre"):
    STREETS.append({"name": name, "points": [[round(x, 1), round(z, 1)] for x, z in pts], "largeur_m": w, "revetement": surface})


# sites : (centre x, z, demi-largeur, demi-profondeur, nom)
SITES = [(300, 520, 170, 150, "Site de déplacés ouest (fictif)"), (730, 470, 160, 170, "Site de déplacés est (fictif)")]
for (cx, cz, hx, hz, name) in SITES:
    # accès depuis la route, allée centrale nord-sud et allées est-ouest
    street("Accès " + name, [(cx, 785), (cx, cz + hz + 5)], 7.0)
    street("Allée centrale " + name, [(cx, cz + hz + 5), (cx, cz - hz)], 6.0)
    for k, zz in enumerate(range(int(cz - hz + 35), int(cz + hz), 60)):
        street("Allée %d " % k + name, [(cx - hx, zz), (cx + hx, zz)], 4.0)

CAT = {
    "camp/abri_bache_01": (4.6, 3.8), "camp/abri_bache_02_rapiece": (5.0, 4.0), "camp/abri_bache_03_murs": (4.2, 3.8),
    "camp/abri_herbe_bache": (4.0, 4.0), "camp/tente_familiale": (5.0, 4.2), "camp/latrines_bloc": (5.2, 2.6),
    "camp/point_eau_reservoirs": (5.0, 4.5), "camp/grande_tente": (11.0, 7.5),
    "ville/centre_sante": (23.0, 11.5),
    "maison_03_briques_tole": (8.0, 7.0), "maison_06_boutique": (12.0, 7.0), "maison_09_peinte_barreaux": (8.0, 7.0),
    "maison_04_crepie_veranda": (9.0, 9.0), "maison_05_planches_appentis": (8.0, 7.0), "maison_12_boutique_etage": (8.5, 8.5),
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
    if z > SHORE_Z - 25 - r:
        return False
    if any(math.hypot(x - px, z - pz) < pr + r for (px, pz, pr) in placed):
        return False
    return 15 < x < SIZE - 15 and 15 < z < SIZE - 15


def place_building(model, x, z, yaw, check_streets=True, tight=0.82, **kw):
    w, d = CAT[model]
    r = 0.5 * math.hypot(w, d) * tight
    if not free(x, z, r):
        return None
    if check_streets and not street_clear(x, z, 0.5 * min(w, d) + 0.6):
        return None
    placed.append((x, z, r))
    return add("batiment", x, z, yaw, model=model, **kw)


def nearest_street_yaw(x, z):
    """yaw (degrés) pour tourner la façade vers l'allée la plus proche."""
    best, by = 1e9, 0.0
    for a, b, hw in SEGS:
        d = seg_dist(x, z, a, b)
        if d < best:
            ax, az = a
            bx_, bz = b
            dx, dz = bx_ - ax, bz - az
            L2 = dx * dx + dz * dz
            t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / L2))
            px, pz = ax + dx * t, az + dz * t
            best, by = d, math.degrees(math.atan2(px - x, pz - z))
    return by


add("depart", 300, 790, 0.0, note="sur la route Goma–Sake, devant l'accès du site ouest : regard vers le nord (abris, volcan)")
SHELTERS = ["camp/abri_bache_01", "camp/abri_bache_01", "camp/abri_bache_02_rapiece", "camp/abri_bache_03_murs", "camp/abri_bache_01",
            "camp/abri_herbe_bache", "camp/tente_familiale", "camp/abri_bache_02_rapiece"]

for (cx, cz, hx, hz, name) in SITES:
    # équipements : grande tente de distribution, poste de santé, points d'eau, latrines en lisière
    place_building("camp/grande_tente", cx + 25, cz + hz - 20, 0.0, check_streets=False, nom="Distribution")
    place_building("camp/grande_tente", cx - 30, cz + hz - 22, 0.0, check_streets=False, nom="Poste de santé (tente)")
    add("place", cx, cz + hz - 45, 0.0, rayon=14, nom="Place de distribution")
    placed.append((cx, cz + hz - 45, 14))
    for k in range(4):
        zz = cz - hz + 40 + k * (2 * hz - 70) / 3
        place_building("camp/point_eau_reservoirs", cx + rng.choice((-1, 1)) * 12, zz, 90.0, check_streets=False)
    for k in range(5):
        place_building("camp/latrines_bloc", cx - hx + 8, cz - hz + 30 + k * (2 * hz - 50) / 4, 90.0, check_streets=False)
        place_building("camp/latrines_bloc", cx + hx - 8, cz - hz + 30 + k * (2 * hz - 50) / 4, -90.0, check_streets=False)
    if "est" in name:
        # site spontané : abris posés au hasard (pas de rangées), serrés autour des allées et des points d'eau
        for k in range(9000):
            a = rng.uniform(0, 2 * math.pi)
            rr = math.sqrt(rng.random()) * 1.15
            lim = 1.05 + 0.16 * math.sin(3 * a + cx) + 0.09 * math.sin(7 * a + cz)
            if rr > lim:
                continue
            xx, zz = cx + math.cos(a) * rr * hx, cz + math.sin(a) * rr * hz
            place_building(rng.choice(SHELTERS), xx, zz, rng.uniform(0, 360), tight=0.74)
        add("site", cx, cz, 0.0, nom=name, demi=[hx, hz])
        continue
    # site planifié : abris serrés, en rangées un peu désordonnées
    z = cz - hz * 1.2
    while z < cz + hz - 8:
        x = cx - hx * 1.2
        while x < cx + hx * 1.2:
            # contour irrégulier (le site s'étend au gré des arrivées) au lieu d'un rectangle
            ang = math.atan2(z - cz, x - cx)
            rr = math.hypot((x - cx) / hx, (z - cz) / hz)
            lim = 1.05 + 0.16 * math.sin(3 * ang + cx) + 0.09 * math.sin(7 * ang + cz)
            if rr < lim - 0.04 or (rr < lim + 0.04 and rng.random() < 0.5):
                m = rng.choice(SHELTERS)
                xx, zz = x + rng.uniform(-1.2, 1.2), z + rng.uniform(-1.0, 1.0)
                place_building(m, xx, zz, nearest_street_yaw(xx, zz) + rng.uniform(-12, 12))
            x += rng.uniform(5.4, 7.0)
        z += rng.uniform(5.6, 7.0)
    add("site", cx, cz, 0.0, nom=name, demi=[hx, hz])

# village le long de la route : boutiques, maisons, centre de santé
for i in range(len(ROAD) - 1):
    a, b = ROAD[i], ROAD[i + 1]
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    ux, uz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    for side in (-1, 1):
        nx, nz = -uz * side, ux * side
        t = rng.uniform(4, 12)
        while t < L - 6:
            if rng.random() < 0.6:
                x, z = a[0] + ux * t + nx * 12.5, a[1] + uz * t + nz * 12.5
                place_building(rng.choice(["maison_03_briques_tole", "maison_06_boutique", "maison_09_peinte_barreaux", "maison_05_planches_appentis", "maison_12_boutique_etage", "maison_04_crepie_veranda"]),
                               x, z, math.degrees(math.atan2(-nx, -nz)) + rng.uniform(-3, 3))
            t += rng.uniform(11, 20)
place_building("ville/centre_sante", 520, 735, 180.0, check_streets=False, nom="Centre de santé")

# véhicules : 4x4 blancs et camion d'aide (sans logo), motos, pick-up
for (x, z, yaw, m) in [(288, 776, 92, "vehicule_4x4_blanc"), (312, 774, 92, "vehicule_4x4_blanc"), (742, 754, 88, "camion"), (700, 760, 90, "pickup_gris"),
                       (460, 784, 270, "moto_125"), (466, 784, 265, "moto_125"), (600, 774, 268, "microbus"), (850, 762, 90, "moto_125")]:
    add("vehicule", x, z, yaw, model=m)

for o in objects:
    if o["type"] == "batiment":
        o["emprise"] = list(CAT[o["model"]])

clear = []
for o in objects:
    if o["type"] == "batiment":
        w, d = CAT[o["model"]]
        clear.append({"x": o["x"], "z": o["z"], "r": round(0.5 * math.hypot(w, d) + 2.0, 1)})
    elif o["type"] == "place":
        clear.append({"x": o["x"], "z": o["z"], "r": o["rayon"] + 4})
for (cx, cz, hx, hz, name) in SITES:
    clear.append({"x": cx, "z": cz, "r": max(hx, hz) + 30})

plan = {
    "nom": "Sites de déplacés de l'ouest de Goma, vers Sake (zone 3)",
    "taille_m": [SIZE, SIZE],
    "note": "Nord-Kivu, entre Goma et Sake, le long du lac Kivu. Interprétation originale ; les deux sites sont FICTIFS (pas de plan réel de Mugunga, Lac Vert, Bulengo ou Lushagala).",
    "convention": "Coordonnées Godot (x, z). Image : -z en haut, +x à droite.",
    "relief": {"rive_lac_z": SHORE_Z, "volcan": "cône au nord, hors carte"},
    "route": {"points": [[round(x, 1), round(z, 1)] for x, z in ROAD], "largeur_m": ROAD_W},
    "rues": STREETS,
    "lac": {"rive_z": SHORE_Z},
    "objets": objects,
    "clairieres_foret": clear,
}
json.dump(plan, open(OUT + "/zone_camps_plan.json", "w"), ensure_ascii=False, indent=1)
counts = {}
for o in objects:
    k = o["type"] if o["type"] != "batiment" else o["model"].split("/")[0]
    counts[k] = counts.get(k, 0) + 1
print(counts)

try:
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (SIZE, SIZE), (45, 45, 42))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, SHORE_Z, SIZE, SIZE], fill=(50, 90, 120))
    for s in STREETS:
        dr.line([tuple(p) for p in s["points"]], fill=(90, 80, 70), width=int(s["largeur_m"]))
    dr.line(ROAD, fill=(30, 30, 30), width=int(ROAD_W + 2))
    for o in objects:
        if o["type"] == "batiment":
            x, z = o["x"], o["z"]
            w, d = CAT[o["model"]]
            a = math.radians(o["yaw"])
            pts = [(x + u * math.cos(a) + v * math.sin(a), z - u * math.sin(a) + v * math.cos(a)) for (u, v) in [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]]
            col = (225, 225, 220) if o["model"].startswith("camp/") else (190, 120, 90)
            if "bleu" in o["model"] or "latrines" in o["model"]:
                col = (110, 140, 200)
            dr.polygon(pts, fill=col)
        elif o["type"] == "depart":
            dr.ellipse([o["x"] - 5, o["z"] - 5, o["x"] + 5, o["z"] + 5], fill=(255, 0, 0))
    fp = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    font, small = ImageFont.truetype(fp, 18), ImageFont.truetype(fp, 13)
    for (tx, tz, txt, f) in [(150, 340, "SITE OUEST (fictif)", font), (600, 270, "SITE EST (fictif)", font), (30, 810, "← vers Sake", small),
                             (900, 720, "vers Goma →", small), (400, 950, "Lac Kivu", font), (430, 20, "↑ volcan (horizon)", small),
                             (30, 1000, "Plan 1024 x 1024 m, vue de dessus (-z en haut). Sites fictifs, sol de lave noire.", small)]:
        dr.text((tx, tz), txt, fill=(255, 255, 255), font=f, stroke_width=2, stroke_fill=(0, 0, 0))
    im.save(OUT + "/zone_camps_plan.png")
except ImportError:
    pass
