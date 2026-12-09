"""Plan de la zone 2 : forêts de Walikale, axe de Buleusa (ex-« Forêt de Mabila ») : génère PLANS/zone_mabila_plan.json et .png. Mètres, x = est, z = nord."""
import json, math, sys
from PIL import Image, ImageDraw, ImageFont

OUT = sys.argv[1] if len(sys.argv) > 1 else "PLANS"
SIZE, SIZE_Z, PX = 1024, 1536, 1.5

road = [(300,0),(315,110),(370,220),(340,330),(400,430),(450,535),(500,640),(560,740),(640,850),(700,960),(720,1024),(740,1130),(760,1240),(760,1360),(750,1480),(745,1536)]
river = [(0,450),(150,500),(300,480),(450,540),(600,520),(760,580),(900,540),(1024,600)]
trail = [(585,735),(570,680),(555,610),(540,570)]

def on_road(t):
    """point à l'abscisse curviligne t (0..1) + tangente"""
    segs = [(road[i], road[i+1]) for i in range(len(road)-1)]
    L = [math.dist(a, b) for a, b in segs]
    d = t * sum(L)
    for (a, b), l in zip(segs, L):
        if d <= l:
            u = d / l
            return (a[0]+(b[0]-a[0])*u, a[1]+(b[1]-a[1])*u), math.degrees(math.atan2(b[0]-a[0], b[1]-a[1]))
        d -= l
    return road[-1], 0.0

objects = []
def add(kind, name, x, z, yaw=0, **kw):
    objects.append({"type": kind, "name": name, "x": round(x), "z": round(z), "yaw": round(yaw), **kw})

add("depart", "Départ du joueur", 308, 30, 0, note="face au nord, sur la route")
add("vehicule", "Convoi civil : minibus", 330, 150, 5, model="microbus (fourni par dev)")
add("vehicule", "Convoi civil : camion", 342, 185, 12, model="camion (assets-vehicules-militaires)")
add("poste", "Poste de contrôle fictif", 350, 300, 0, contient=["barrière", "sacs de sable", "2 cases", "drapeau"], rayon_degage=28)
add("mirador", "Mirador (drapeau RDC)", 395, 312, 0, hauteur_m=9)
add("pont", "Pont en bois sur la rivière", 452, 538, 25, longueur_m=18, largeur_m=5, hauteur_tablier_m=2.5)
add("mirador", "Mirador du pont", 498, 575, 0, hauteur_m=7)
def station_for_z(zt):
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if on_road(mid)[0][1] < zt: lo = mid
        else: hi = mid
    return hi
t0, t1 = station_for_z(640), station_for_z(900)
N_HOUSES = 12
for i in range(N_HOUSES):
    t = t0 + (t1 - t0) * i / (N_HOUSES - 1)
    (px, pz), phi = on_road(t)
    side = 1 if i % 2 == 0 else -1            # 1 = droite de la route (est), -1 = gauche
    lat = side * (15 + 4 * ((i * 7) % 3))
    r = math.radians(phi)
    x, z = px + math.cos(r) * lat, pz - math.sin(r) * lat
    add("maison", "Maison %d" % (i + 1), x, z, phi - 90 * side)
names = ["maison_01_pise_chaume","maison_02_case_ronde","maison_11_etage_balcon","maison_04_crepie_veranda","maison_05_planches_appentis",
         "maison_06_boutique","maison_07_longue_adobe","maison_12_boutique_etage","maison_09_peinte_balcon" if False else "maison_09_peinte_barreaux","maison_03_briques_tole","maison_08_cuisine_exterieure","maison_10_endommagee"]
for o, m in zip([o for o in objects if o["type"] == "maison"], names):
    o["model"] = m
(mx, mz), mphi = on_road((t0 + t1) / 2)
add("place", "Place du village (étal de marché)", mx + 32, mz, 0, rayon_degage=22)
add("champ", "Plantation de bananiers (à venir)", 740, 800, 0, taille=[90, 70], note="bananiers mis de côté : espace réservé")
add("sentier", "Sentier du village à la rivière", 560, 640, 0, points=trail)
add("civils", "Groupe de civils à protéger A", mx + 28, mz + 6, 0, nombre=5)
add("civils", "Groupe de civils à protéger B", 540, 655, 0, nombre=3)
add("civils", "Famille près du pont", 470, 600, 0, nombre=4)
# ---------------- Cité de Buleusa (interprétation, ex-« Mulinga ») (le long de la route, au nord) et hameaux ----------------
town_models = ["maison_11_etage_balcon","maison_12_boutique_etage","maison_06_boutique","maison_04_crepie_veranda","maison_03_briques_tole",
               "maison_11_etage_balcon","maison_09_peinte_barreaux","maison_12_boutique_etage","maison_05_planches_appentis","maison_07_longue_adobe",
               "maison_01_pise_chaume","maison_08_cuisine_exterieure","maison_02_case_ronde","maison_10_endommagee"]
tz0, tz1 = station_for_z(1170), station_for_z(1500)
n_st = 13
k = 0
for i in range(n_st):
    t = tz0 + (tz1 - tz0) * i / (n_st - 1)
    (px, pz), phi = on_road(t)
    r = math.radians(phi)
    for side in (1, -1):
        rows = [14 + 2 * ((i + k) % 3)] + ([48 + 2 * (k % 3)] if (i + (side > 0)) % 2 == 0 else [])
        for lat0 in rows:
            lat = side * lat0
            x, z = px + math.cos(r) * lat, pz - math.sin(r) * lat
            add("maison", "Ville %d" % (k + 1), x, z, phi - 90 * side, model=town_models[(k * 5 + i) % len(town_models)], zone_ville="Buleusa")
            k += 1
(tmx, tmz), tphi = on_road((tz0 + tz1) / 2)
add("place", "Marché de Buleusa", tmx + 70, tmz, 0, rayon_degage=34)
for j in range(8):
    add("etal", "Étal %d" % (j + 1), tmx + 70 + (-12 + 8 * (j % 4)), tmz + (-8 if j < 4 else 8), 0)
add("civils", "Foule du marché", tmx + 70, tmz, 0, nombre=12)
for n_, (hx, hz) in enumerate([(300, 660), (640, 360)]):
    for j in range(5):
        ang = 2 * math.pi * j / 5 + n_
        add("maison", "Hameau %d-%d" % (n_ + 1, j + 1), hx + 24 * math.cos(ang), hz + 24 * math.sin(ang), math.degrees(ang) + 180, model=["maison_01_pise_chaume","maison_02_case_ronde","maison_05_planches_appentis","maison_08_cuisine_exterieure","maison_07_longue_adobe"][(j + n_) % 5], hameau=n_ + 1)
    add("plateforme", "Plateforme du hameau %d" % (n_ + 1), hx, hz, 0, rayon=38)
for zz in range(1180, 1520, 55):
    (qx, qz), _ = on_road(station_for_z(zz))
    add("plateforme", "Plateforme de la ville", qx, qz, 0, rayon=42)
add("fin", "Sortie de zone (carrefour nord)", 748, 1520, 0)

clearings = [{"x": o["x"], "z": o["z"], "r": o.get("rayon_degage", 0)} for o in objects if o.get("rayon_degage")]
clearings += [{"x": o["x"], "z": o["z"], "r": 13} for o in objects if o["type"] == "maison"]
clearings += [{"x": o["x"], "z": o["z"], "r": o["rayon"] + 4} for o in objects if o["type"] == "plateforme"]
clearings += [{"x": 452, "z": 538, "r": 24}, {"x": 740, "z": 800, "r": 60}, {"x": round(mx + 10), "z": round(mz), "r": 85}]

plan = {"zone": "Forêts de Walikale, axe Buleusa - Zone 2", "taille_m": SIZE, "taille_z_m": SIZE_Z, "cachettes": 45, "tuiles_512": [[0,0],[1,0],[0,1],[1,1]], "cellule_streaming_m": 128,
        "route": {"largeur_m": 7, "points": road}, "riviere": {"nom": "rivière (sans nom)", "largeur_m": 14, "profondeur_m": 2.5, "points": river},
        "objets": objects, "clairieres_foret": clearings}
import os
os.makedirs(OUT, exist_ok=True)
json.dump(plan, open(OUT + "/zone_mabila_plan.json", "w"), ensure_ascii=False, indent=1)

# ---------- dessin ----------
W = int(SIZE * PX)
H = int(SIZE_Z * PX)
im = Image.new("RGB", (W + 520, H), (34, 62, 32))
d = ImageDraw.Draw(im)
try:
    F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22)
    FB = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 26)
    FS = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 17)
except OSError:
    F = FB = FS = ImageFont.load_default()
P = lambda x, z: (x * PX, H - z * PX)
for c in clearings:
    x, y = P(c["x"], c["z"]); r = c["r"] * PX
    d.ellipse((x-r, y-r, x+r, y+r), fill=(70, 98, 52))
for v in range(0, SIZE_Z + 1, 128):
    w = 3 if v % 512 == 0 else 1
    if v <= SIZE:
        d.line([P(v, 0), P(v, SIZE_Z)], fill=(90, 120, 90), width=w)
    d.line([P(0, v), P(SIZE, v)], fill=(90, 120, 90), width=w)
d.line([P(*p) for p in river], fill=(60, 120, 190), width=int(14 * PX), joint="curve")
d.line([P(*p) for p in road], fill=(176, 84, 48), width=int(7 * PX), joint="curve")
d.line([P(*p) for p in trail], fill=(150, 110, 70), width=int(3 * PX), joint="curve")
col = {"etal": (230, 160, 60), "plateforme": (0, 0, 0), "maison": (235, 225, 190), "poste": (200, 60, 60), "mirador": (240, 200, 40), "pont": (110, 70, 30), "vehicule": (80, 80, 200),
       "civils": (255, 150, 220), "depart": (60, 220, 90), "fin": (255, 255, 255), "place": (200, 170, 120), "champ": (170, 200, 80), "sentier": (0, 0, 0)}
for o in objects:
    x, y = P(o["x"], o["z"]); t = o["type"]
    if t in ("sentier", "plateforme"):
        continue
    if t == "champ":
        w, h = o["taille"]; d.rectangle((x-w*PX/2, y-h*PX/2, x+w*PX/2, y+h*PX/2), fill=col[t], outline=(255, 255, 255), width=2)
    elif t == "maison":
        d.rectangle((x-9*PX/2, y-7*PX/2, x+9*PX/2, y+7*PX/2), fill=col[t], outline=(0, 0, 0), width=2)
    elif t == "pont":
        d.rectangle((x-14, y-14, x+14, y+14), fill=col[t], outline=(255, 255, 255), width=3)
    elif t == "mirador":
        d.polygon([(x, y-16), (x-14, y+12), (x+14, y+12)], fill=col[t], outline=(0, 0, 0))
    elif t == "poste":
        d.rectangle((x-14, y-14, x+14, y+14), fill=col[t], outline=(255, 255, 255), width=3)
    else:
        d.ellipse((x-10, y-10, x+10, y+10), fill=col[t], outline=(0, 0, 0), width=2)
labels = {"Départ du joueur": (14, -12), "Poste de contrôle fictif": (-300, -12), "Pont en bois sur la rivière": (-470, 18),
          "Mirador (drapeau RDC)": (18, -14), "Mirador du pont": (18, -10), "Place du village (étal de marché)": (30, 24),
          "Plantation de bananiers (à venir)": (-110, 52), "Sortie de zone (carrefour nord)": (-420, 8), "Convoi civil : microbus": (0, 0)}
for n, (dx, dy) in labels.items():
    for o in objects:
        if o["name"] == n:
            x, y = P(o["x"], o["z"]); d.text((x+dx, y+dy), n, fill=(255, 255, 255), font=FS, stroke_width=3, stroke_fill=(0, 0, 0))
d.text(P(40, 440), "Rivière (14 m)", fill=(190, 225, 255), font=F, stroke_width=3, stroke_fill=(0, 0, 0))
d.text(P(470, 150), "Route de terre rouge (7 m)", fill=(255, 210, 180), font=F, stroke_width=3, stroke_fill=(0, 0, 0))
d.text(P(470, 905), "VILLAGE (12 maisons)", fill=(255, 255, 255), font=FB, stroke_width=3, stroke_fill=(0, 0, 0))
d.text((20, 14), "Zone de référence : plan 1 km x 1,5 km (grille 128 m) : route, rivière, village, cité de Buleusa, hameaux", fill=(255, 255, 255), font=FB, stroke_width=3, stroke_fill=(0, 0, 0))
d.text(P(500, 1500), "VILLE MULINGA", fill=(255, 255, 255), font=FB, stroke_width=3, stroke_fill=(0, 0, 0))
x0 = W + 24
d.text((x0, 20), "LÉGENDE", fill=(255, 255, 255), font=FB)
leg = [("depart", "Départ du joueur"), ("vehicule", "Véhicules du convoi"), ("poste", "Poste de contrôle"), ("mirador", "Mirador"), ("pont", "Pont en bois"),
       ("maison", "Maison (12 modèles)"), ("civils", "Civils à protéger"), ("champ", "Plantation (réservée)"), ("fin", "Sortie de zone")]
for i, (k, t) in enumerate(leg):
    y = 80 + i * 44
    d.rectangle((x0, y, x0 + 26, y + 26), fill=col[k], outline=(255, 255, 255))
    d.text((x0 + 42, y), t, fill=(255, 255, 255), font=F)
d.text((x0, 520), "Cercles vert clair :\nclairières sans arbres", fill=(255, 255, 255), font=F)
d.text((x0, 600), "Lecture : nord en haut,\nroute du sud (départ)\nvers le nord (sortie).", fill=(255, 255, 255), font=F)
im.save(OUT + "/zone_mabila_plan.png")
print(len(objects), "objets,", len(clearings), "clairières")
