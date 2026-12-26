#!/usr/bin/env python3
"""Carte des missions 17 et 18 (26/12, demande de dev) : un vrai camp de guerre des FARDC, clôturé, plein de réfugiés, avec quatre portes.
   Écrit monde/plan_camp_siege.json et monde/camp_siege_terrain.json. Puis : MAKILA_ZONE=camp_siege python3 outils/construire_monde.py (écrit data/camp_siege.mkw).
   La clôture, les portes, les miradors et le matériel sont dans outils/decor_camp_siege.py. Les mêmes mesures sont dans src/partie_camp.c (CS_X, CS_Z)."""
import json, math, os, random
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); C = 160.0; N, PAS = 81, 4.0; rnd = random.Random(20120802)
CS_X, CS_Z, PORTE = 55.0, 45.0, 3.6                                          # demi-longueurs de la clôture, demi-largeur d'une porte
S = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(max(0.0, min(1.0, (x - a) / (b - a))))
def bruit(x, z, f, g):
    h = lambda i, j: ((i * 73856093) ^ (j * 19349663) ^ (g * 83492791)) % 1000 / 1000.0
    xf, zf = x * f, z * f; i, j = math.floor(xf), math.floor(zf); u, v = xf - i, zf - j; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v)
    return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v
dehors = lambda x, z: math.hypot(max(0, abs(x) - CS_X), max(0, abs(z) - CS_Z))
hauteur = lambda x, z: 2.2 + (bruit(x, z, .02, 3) - .5) * 5.0 * S(dehors(x, z), 10, 60) + (bruit(x, z, .06, 4) - .5) * 1.1 * S(dehors(x, z), 6, 25)
ROUTES = [('Route du sud', [(0, 0), (0, 45), (0, 80), (6, 118), (4, 160)], 5.6), ('Route du nord', [(0, 0), (0, -45), (0, -78), (-10, -115), (-8, -160)], 4.8),
          ("Route de l'est", [(0, 0), (55, 0), (92, 0), (125, 9), (160, 8)], 4.8), ("Route de l'ouest", [(0, 0), (-55, 0), (-92, 0), (-124, -10), (-160, -8)], 4.8)]
def droite(p):                                                               # points tous les 8 m : les rues du jeu PC sont faites de segments courts
    out = []
    for (a, b), (c, d) in zip(p, p[1:]): n = max(1, int(math.hypot(c - a, d - b) / 8)); out += [(a + (c - a) * k / n, b + (d - b) * k / n) for k in range(n)]
    return out + [p[-1]]
def distance_route(x, z): return min(math.hypot(x - a, z - b) for _, p, _ in ROUTES for a, b in droite(p))
if __name__ == '__main__':
    tente = lambda x, z, yaw, e=(5.0, 4.0), nom=None: dict({'type': 'batiment', 'x': C + x, 'z': C + z, 'yaw': yaw, 'model': 'tente_makila', 'emprise': list(e)}, **({'nom': nom} if nom else {}))
    objets = [tente(-19, 15, 90, (11.0, 7.5), 'Poste de santé'), tente(-19, 31, 90, (11.0, 7.5), 'Tente des blessés'), tente(20, -15, 0, (11.0, 7.5), 'Commandement'), tente(-19, -30, 0, (11.0, 7.5), 'Tente des soldats'), tente(-37, -30, 0, (11.0, 7.5))]
    for x in (13.5, 23, 32.5, 42):                                          # quartier des réfugiés, au sud-est
        for z in (13, 21.5, 30): objets.append(tente(x + rnd.uniform(-.7, .7), z + rnd.uniform(-.5, .5), rnd.choice((0, 180)) + rnd.uniform(-7, 7), rnd.choice(((5.0, 4.0), (4.6, 3.8), (5.0, 4.2)))))
    for x in (34, 43.5):
        for z in (-14, -23, -32): objets.append(tente(x + rnd.uniform(-.7, .7), z + rnd.uniform(-.5, .5), rnd.choice((0, 180)) + rnd.uniform(-7, 7), (5.0, 4.0)))
    for x in (13, 23): objets.append(tente(x, -32, 180, (5.0, 4.0)))
    for z in (12, 21, 30): objets.append(tente(-45, z, 90 + rnd.uniform(-5, 5), (5.0, 4.0)))
    objets += [{'type': 'place', 'x': C, 'z': C, 'yaw': 0, 'rayon': 12, 'nom': 'Place du drapeau'}, {'type': 'depart', 'x': C, 'z': C + 80, 'yaw': 180.0}]
    H, SOLS = [], []
    for j in range(N):
        for i in range(N):
            x, z = i * PAS - C, j * PAS - C; H.append(round(hauteur(x, z), 3)); d = dehors(x, z); v = 1 - S(distance_route(x, z), 2.4, 4.2)
            t = max(1 - S(d, 3, 22), .30 + .4 * S(bruit(x, z, .05, 12), .45, .8)); SOLS.append([0.0, round(t, 2), round(1 - t, 2), 0.0, round(v, 2)])
    clair = [{'x': C, 'z': C, 'r': 100}, {'x': C + 28, 'z': C, 'r': 92}, {'x': C - 28, 'z': C, 'r': 92}]
    rues = [{'name': n, 'points': [[round(C + a, 2), round(C + b, 2)] for a, b in droite(p)], 'largeur_m': l} for n, p, l in ROUTES]
    json.dump({'nom': 'Le camp des FARDC (missions 17 et 18)', 'taille_m': [320, 320], 'relief': {}, 'route': {'points': rues[0]['points'], 'largeur_m': 5.6}, 'rues': rues[1:], 'riviere': {'points': [], 'largeur_m': 0, 'profondeur_m': 0},
               'objets': objets, 'clairieres_foret': clair, 'spawns': {'m23': [], 'civils': []}, 'volcans': True}, open(os.path.join(R, 'monde', 'plan_camp_siege.json'), 'w'), ensure_ascii=False)
    arbres = [[C + x, 0.0, C + z] for x, z in ((72, 34), (-78, -38), (66, -58), (-70, 62), (30, 84), (-34, 90), (92, -34), (-96, 30), (24, -88), (-46, -84), (84, 62), (-88, -62))]
    json.dump({'n': N, 'pas': PAS, 'x0': 0.0, 'z0': 0.0, 'taille': 320.0, 'hauteurs': H, 'sols': SOLS, 'arbres': arbres}, open(os.path.join(R, 'monde', 'camp_siege_terrain.json'), 'w'))
    print(len(objets), 'objets')
