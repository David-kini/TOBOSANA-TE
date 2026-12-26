#!/usr/bin/env python3
"""Carte de la mission 19, jouée en premier (26/12, demande de dev) : la plaine de Kibati, au nord de Goma, au soleil couchant.
   Une plaine ouverte, de petits arbres épars, la ligne des FARDC au sud, le M23 au nord, trois buttes pour ses tireurs et son mortier.
   Écrit monde/plan_kibati.json et monde/kibati_terrain.json. Puis : MAKILA_ZONE=kibati python3 outils/construire_monde.py (écrit data/kibati.mkw).
   Tranchées, sacs, cratères et épaves : outils/decor_kibati.py. Les places utiles au scénario sont recopiées dans src/bataille.c."""
import json, math, os, random
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); C = 160.0; N, PAS = 81, 4.0; rnd = random.Random(20130828)
S = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(max(0.0, min(1.0, (x - a) / (b - a))))
def bruit(x, z, f, g):
    h = lambda i, j: ((i * 73856093) ^ (j * 19349663) ^ (g * 83492791)) % 1000 / 1000.0
    xf, zf = x * f, z * f; i, j = math.floor(xf), math.floor(zf); u, v = xf - i, zf - j; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v)
    return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v
BUTTES = [(-62, -34, 6.2, 11, 30), (60, -48, 6.8, 10, 30), (20, -86, 4.6, 8, 26)]   # x, z, hauteur, rayon du sommet, rayon du pied
CRATERES = [(-14, 26, 2.6), (12, 18, 3.0), (-24, 8, 2.4), (22, -6, 2.8), (-12, -26, 2.8), (16, -34, 2.6), (-30, -52, 3.0), (34, -20, 2.4), (-6, -62, 2.8), (40, 22, 2.6), (-42, 24, 2.8), (8, -104, 2.8)]
ROUTE = [(0, 160), (3, 118), (0, 76), (-3, 40), (0, 6), (4, -30), (2, -66), (-4, -104), (-2, -160)]
def droite(p):
    out = []
    for (a, b), (c, d) in zip(p, p[1:]): n = max(1, int(math.hypot(c - a, d - b) / 8)); out += [(a + (c - a) * k / n, b + (d - b) * k / n) for k in range(n)]
    return out + [p[-1]]
PR = droite(ROUTE); PISTE = droite([(4, -30), (34, -40), (86, -30), (160, -44)])
def distance(x, z, p=PR): return min(math.hypot(x - a, z - b) for a, b in p)
def hauteur(x, z):
    h = 3.0 + (bruit(x, z, .013, 3) - .5) * 3.4 + (bruit(x, z, .05, 4) - .5) * .9
    h += 9.0 * S(-z, 96, 158) * (.55 + .9 * bruit(x, z, .02, 9)) + 5.0 * S(abs(x), 112, 158) * bruit(x, z, .025, 11)
    for a, b, H, r0, r1 in BUTTES: h += H * (1 - S(math.hypot(x - a, z - b), r0, r1))
    k = 1 - S(distance(x, z), 3, 11); h += (3.0 + (bruit(x, z, .013, 3) - .5) * 3.4 - h) * k * S(z, -110, -90)
    for a, b, r in CRATERES: h -= .75 * (1 - S(math.hypot(x - a, z - b), r * .3, r * 1.3))
    return h
if __name__ == '__main__':
    H, SOLS = [], []
    for j in range(N):
        for i in range(N):
            x, z = i * PAS - C, j * PAS - C; H.append(round(hauteur(x, z), 3)); v = 1 - S(min(distance(x, z), distance(x, z, PISTE) + .8), 2.2, 4.0)
            t = .16 + .55 * S(bruit(x, z, .045, 12), .45, .8) + .5 * (1 - S(min(math.hypot(x - a, z - b) / r for a, b, r in CRATERES), .8, 2.2)) + .25 * (1 - S(abs(z - 50), 3, 12)); t = min(t, 1)
            SOLS.append([0.0, round(t, 2), round(1 - t, 2), 0.0, round(v, 2)])
    arbres = []                                                              # petits arbres épars, jamais sur la route, les buttes ni devant la ligne
    for _ in range(4000):
        if len(arbres) >= 58: break
        x, z = rnd.uniform(-150, 150), rnd.uniform(-150, 150)
        if distance(x, z) < 8 or distance(x, z, PISTE) < 6 or min(math.hypot(x - a, z - b) for a, b, *_ in BUTTES) < 16 or min(math.hypot(x - a, z - b) for a, b, _ in CRATERES) < 6: continue
        if abs(z - 50) < 9 and abs(x) < 50 or any(math.hypot(x - a, z - b) < 13 for a, b in arbres) or math.hypot(x, z + 60) < 17: continue
        arbres.append((x, z))
    rues = [{'name': 'Route de Kibumba', 'points': [[round(C + a, 2), round(C + b, 2)] for a, b in PR], 'largeur_m': 5.4}, {'name': 'Piste des collines', 'points': [[round(C + a, 2), round(C + b, 2)] for a, b in PISTE], 'largeur_m': 3.6}]
    json.dump({'nom': 'La plaine de Kibati (mission 19, première du jeu)', 'taille_m': [320, 320], 'relief': {}, 'route': {'points': rues[0]['points'], 'largeur_m': 5.4}, 'rues': rues[1:], 'riviere': {'points': [], 'largeur_m': 0, 'profondeur_m': 0},
               'objets': [{'type': 'depart', 'x': C, 'z': C + 56, 'yaw': 180.0}], 'clairieres_foret': [{'x': C + a, 'z': C + b, 'r': 120} for a in (-60, 0, 60) for b in (-60, 0, 60)], 'spawns': {'m23': [], 'civils': []}, 'volcans': True}, open(os.path.join(R, 'monde', 'plan_kibati.json'), 'w'), ensure_ascii=False)
    json.dump({'n': N, 'pas': PAS, 'x0': 0.0, 'z0': 0.0, 'taille': 320.0, 'hauteurs': H, 'sols': SOLS, 'arbres': [[C + x, 0.0, C + z] for x, z in arbres]}, open(os.path.join(R, 'monde', 'kibati_terrain.json'), 'w'))
    print(len(arbres), 'arbres')
