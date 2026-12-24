#!/usr/bin/env python3
"""Carte de la mission 6 (24/12, demande de dev) : une longue route de forêt où Patrick conduit, puis un hameau avec son église et la forêt derrière.
   Écrit monde/plan_fuite.json, monde/fuite_terrain.json et src/route_fuite.h (le même tracé pour le moteur).
   Puis : MAKILA_ZONE=fuite python3 outils/construire_monde.py (écrit data/fuite.mkw). Sols, plantes et maisons : packs 01 à 03."""
import json, math, os, random
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); C = 160.0; N, PAS = 81, 4.0; rnd = random.Random(20120727)
S = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(max(0.0, min(1.0, (x - a) / (b - a))))
def bruit(x, z, f, g):
    h = lambda i, j: ((i * 73856093) ^ (j * 19349663) ^ (g * 83492791)) % 1000 / 1000.0
    xf, zf = x * f, z * f; i, j = math.floor(xf), math.floor(zf); u, v = xf - i, zf - j; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v)
    return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v

# --- la route : six longueurs sinueuses reliées par cinq grands virages (demi-tours), puis la montée vers l'église
# (24/12, dev : « fais en sorte que la poursuite dure » ; avant : quatre longueurs, 1 152 m)
XB, ZL, RV = 112.0, (-139.0, -106.0, -73.0, -40.0, -7.0, 26.0), 16.5
def longueur(k, x0, x1):
    pts = []; n = int(abs(x1 - x0) / 3)
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n; bord = S(XB - abs(x), 0, 30) if k else S(XB - x, 0, 30)
        pts.append((x, ZL[k] + bord * (5.2 * math.sin(x / 19.0 + k * .5) + 1.6 * math.sin(x / 8.5 + k))))
    return pts
def virage(k, cote):
    zc = (ZL[k] + ZL[k + 1]) / 2
    return [(cote * (XB + RV * math.sin(a * math.pi / 16)), zc - RV * math.cos(a * math.pi / 16)) for a in range(1, 16)]
brut = longueur(0, -146, XB) + virage(0, 1) + longueur(1, XB, -XB) + virage(1, -1) + longueur(2, -XB, XB) + virage(2, 1) + longueur(3, XB, -XB) + virage(3, -1) + longueur(4, -XB, XB) + virage(4, 1) + longueur(5, XB, -24) + [(-34, 30), (-46, 37), (-57, 48), (-64, 60), (-67, 72)]
def pas_egal(l, p):
    out = [l[0]]; reste = p
    for (ax, az), (bx, bz) in zip(l, l[1:]):
        L = math.hypot(bx - ax, bz - az); s = reste
        while s <= L: out.append((ax + (bx - ax) * s / L, az + (bz - az) * s / L)); s += p
        reste = s - L
    return out
fin = pas_egal(brut, 1.0)
for _ in range(30): fin = [fin[0]] + [tuple((fin[i - 1][k] + 2 * fin[i][k] + fin[i + 1][k]) / 4 for k in (0, 1)) for i in range(1, len(fin) - 1)] + [fin[-1]]
ROUTE = pas_egal(fin, 6.0); LONG = 6.0 * (len(ROUTE) - 1)
def dist_route(x, z): return min(math.hypot(x - a, z - b) for a, b in FINE)
FINE = pas_egal(fin, 2.0)

# --- le hameau : l'église au bout de la route, la porte vers la place, la forêt juste derrière
EGLISE = (-70.0, 97.0)
maison = lambda x, z, yaw, m, e=(9.0, 8.0): {'type': 'batiment', 'x': C + x, 'z': C + z, 'yaw': yaw, 'model': m, 'emprise': list(e)}
objets = [dict(maison(*EGLISE, 180.0, 'ville/eglise_interieur', (17.0, 27.0)), nom="Église de la forêt"),
          maison(-102, 62, 90, 'maison_03_briques_tole'), maison(-106, 86, 80, 'maison_05_planches_appentis'), maison(-38, 66, -90, 'maison_04_crepie_veranda'), maison(-34, 90, -100, 'maison_10_endommagee'),
          maison(-8, 52, 200, 'maison_08_cuisine_exterieure'), maison(-94, 40, 30, 'maison_01_pise_chaume'), maison(14, 62, 190, 'maison_03_briques_tole'), maison(-118, 44, 70, 'maison_02_case_ronde', (7.0, 7.0)),
          {'type': 'place', 'x': C - 68, 'z': C + 72, 'yaw': 0, 'rayon': 13, 'nom': "Place de l'église"},
          {'type': 'depart', 'x': C + ROUTE[4][0], 'z': C + ROUTE[4][1], 'yaw': 90.0}]
MAISONS = [(o['x'] - C, o['z'] - C, max(o['emprise']) / 2) for o in objets if o['type'] == 'batiment']
plat = lambda x, z: min([1.0] + [S(math.hypot(x - a, z - b), r + 3, r + 16) for a, b, r in MAISONS])

# --- relief : longues ondulations ; la route garde une pente douce, la forêt monte et descend autour d'elle
relief = lambda x, z: 7.0 * bruit(x, z, .011, 3) + 2.4 * bruit(x, z, .03, 4)
def hauteur(x, z):
    d = dist_route(x, z); h = relief(x, z); k = S(d, 5, 17); talus = (bruit(x, z, .05, 9) - .35) * 3.2 * k
    he = relief(*EGLISE); m = S(math.hypot(x + 70, (z - 80) * .9), 24, 58)
    return (h + talus * plat(x, z)) * m + he * (1 - m)
H, SOLS = [], []
for j in range(N):
    for i in range(N):
        x, z = i * PAS - C, j * PAS - C; d = dist_route(x, z); H.append(round(hauteur(x, z), 3)); v = 1 - S(d, 5.0, 6.4); t = .10 + .35 * S(bruit(x, z, .05, 12), .5, .9)
        p = 1 - S(math.hypot(x + 68, z - 72), 9, 17); SOLS.append([round(.35 * p, 2), round(t * (1 - p) + .5 * p, 2), round((1 - t) * (1 - p) + .15 * p, 2), 0.0, round(v, 2)])
# --- arbres au bord de la route : un couloir de forêt, irrégulier ; jamais à moins de 6,5 m de l'axe (le camion peut mordre sur le bas-côté)
arbres = []
for i in range(6, len(FINE) - 14):
    (ax, az), (bx, bz) = FINE[i], FINE[i + 1]; L = math.hypot(bx - ax, bz - az) or 1
    for s in (-1, 1):
        if rnd.random() > .26: continue
        e = s * rnd.uniform(7.0, 11.0); x, z = ax - (bz - az) / L * e, az + (bx - ax) / L * e
        if dist_route(x, z) < 6.6 or max(abs(x), abs(z)) > 152 or any(math.hypot(x - a, z - b) < r + 5 for a, b, r in MAISONS) or any(math.hypot(x - q[0] + C, z - q[2] + C) < 3.4 for q in arbres): continue
        arbres.append([round(C + x, 2), 0.0, round(C + z, 2)])
clair = [{'x': C - 68, 'z': C + 72, 'r': 22}, {'x': C - 70, 'z': C + 97, 'r': 20}] + [{'x': C + a, 'z': C + b, 'r': r + 6} for a, b, r in MAISONS[1:]]
pts = [[round(C + a, 2), round(C + b, 2)] for a, b in ROUTE]
json.dump({'nom': 'La route de la forêt (mission 6)', 'taille_m': [320, 320], 'relief': {}, 'route': {'points': pts, 'largeur_m': 6.6}, 'rues': [], 'riviere': {'points': [], 'largeur_m': 0, 'profondeur_m': 0}, 'objets': objets, 'clairieres_foret': clair, 'spawns': {'m23': [], 'civils': []}, 'volcans': False}, open(os.path.join(R, 'monde', 'plan_fuite.json'), 'w'), ensure_ascii=False)
json.dump({'n': N, 'pas': PAS, 'x0': 0.0, 'z0': 0.0, 'taille': 320.0, 'hauteurs': H, 'sols': SOLS, 'arbres': arbres}, open(os.path.join(R, 'monde', 'fuite_terrain.json'), 'w'))
with open(os.path.join(R, 'src', 'route_fuite.h'), 'w') as f:
    f.write('/* tracé de la route de la mission 6, écrit par outils/plan_fuite.py : ne pas modifier à la main */\n#define N_ROUTE_F %d\nstatic const float ROUTE_F[N_ROUTE_F][2] = {' % len(ROUTE))
    f.write(', '.join('{%.1ff, %.1ff}' % p for p in ROUTE) + '};\n')
pe = max(abs(hauteur(*FINE[i + 2]) - hauteur(*FINE[i])) / 4 for i in range(0, len(FINE) - 2))
print('route : %d points, %.0f m ; pente la plus forte %.0f %% ; %d arbres de bordure' % (len(ROUTE), LONG, pe * 100, len(arbres)))
