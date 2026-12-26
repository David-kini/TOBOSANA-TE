#!/usr/bin/env python3
"""Carte des missions 14 et 15 (26/12, demande de dev : des barques, une grotte, des endroits étroits, la nuit, la pluie) : la rive d'un lac, une colline et la grotte qui la traverse.
   Écrit monde/plan_passage.json, monde/passage_terrain.json et src/route_passage.h (les mêmes tracés pour le moteur).
   Puis : MAKILA_ZONE=passage python3 outils/construire_monde.py (écrit data/passage.mkw). Grotte, falaises et rochers : outils/decor_passage.py."""
import json, math, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); C = 160.0; N, PAS = 81, 4.0; EAU = 11.8; SOL = 13.4
S = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(max(0.0, min(1.0, (x - a) / (b - a))))
def bruit(x, z, f, g):
    h = lambda i, j: ((i * 73856093) ^ (j * 19349663) ^ (g * 83492791)) % 1000 / 1000.0
    xf, zf = x * f, z * f; i, j = math.floor(xf), math.floor(zf); u, v = xf - i, zf - j; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v)
    return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v
def pas_egal(l, p):
    out = [l[0]]; reste = p
    for (ax, az), (bx, bz) in zip(l, l[1:]):
        L = math.hypot(bx - ax, bz - az); s = reste
        while s <= L: out.append((ax + (bx - ax) * s / L, az + (bz - az) * s / L)); s += p
        reste = s - L
    return out
def adoucir(pts, tours, p):
    fin = pas_egal(pts, 1.0)
    for _ in range(tours): fin = [fin[0]] + [tuple((fin[i - 1][k] + 2 * fin[i][k] + fin[i + 1][k]) / 4 for k in (0, 1)) for i in range(1, len(fin) - 1)] + [fin[-1]]
    return pas_egal(fin, p)
# --- la grotte : de la falaise du sud (60, -20) à la clairière du nord-ouest (-127, -108)
GROTTE = adoucir([(60, -18), (60, -34), (48, -46), (30, -50), (16, -60), (4, -76), (-12, -84), (-30, -78), (-44, -68), (-64, -72), (-78, -88), (-92, -102), (-108, -108), (-130, -108)], 14, 1.6)
SALLES = [(30, -50, 5.2), (-64, -72, 5.6)]                                    # deux salles : centre, demi-largeur
def demi_largeur(k):                                                         # de 1,7 à 2,3 m, plus large dans les salles et aux deux entrées
    x, z = GROTTE[k]; w = 2.0 + .32 * math.sin(k * .37) + .18 * math.sin(k * .91 + 1)
    for sx, sz, r in SALLES: w += (r - 2.0) * (1 - S(math.hypot(x - sx, z - sz), 2.0, 11.0))
    return w + .7 * (1 - S(min(k, len(GROTTE) - 1 - k), 0, 5))
# --- la traversée du lac : un S entre les îles
BARQUES = adoucir([(-128, 27), (-126, 50), (-112, 78), (-84, 98), (-48, 102), (-18, 86), (6, 66), (32, 62), (58, 80), (86, 94), (114, 86), (127, 62), (118, 42), (107, 29)], 16, 5.0)
ILES = [(-64, 70, 9), (-20, 122, 9), (28, 94, 9), (88, 66, 10), (-150, 104, 9)]
# --- la clairière de la sortie et le sentier
SENTIER = adoucir([(-128, -108), (-141, -106), (-147, -92), (-143, -74), (-138, -58), (-142, -44)], 12, 3.0)
dist = lambda l, x, z: min(math.hypot(x - a, z - b) for a, b in l)
rive = lambda x: 21 + 3.5 * math.sin(x / 27.0) + 2 * math.sin(x / 11.0)
FALAISE = -20.0
def hauteur(x, z):
    t = z - rive(x)
    if t > 0:
        h = EAU - 3.6 * S(t, 0, 26) - 8.2 * S(t, 95, 125) - .25
        for a, b, r in ILES:
            if math.hypot(x - a, z - b) < r * 1.9: h = max(h, EAU + 1.5 - 5.5 * S(math.hypot(x - a, z - b), r * .55, r * 1.9))   # au large le fond descend à 0 : le constructeur ramène le point le plus bas à 0
        return max(0.0, h)
    h = EAU - .25 + (SOL - EAU + .25) * S(-t, 0, 9) + (bruit(x, z, .05, 9) - .5) * .7 * S(-t, 8, 16)
    dv = dist(SENTIER, x, z); dg = dist(GROTTE, x, z); k = min(range(len(GROTTE)), key=lambda q: math.hypot(x - GROTTE[q][0], z - GROTTE[q][1]))
    m = S(FALAISE - z, 1.5, 9) * S(dv, 13, 22) * (S(dg, demi_largeur(k) + 5.8, demi_largeur(k) + 10.5) if dg < 40 else 1)
    return h + m * (10.5 + 5 * bruit(x, z, .025, 5) + 2 * bruit(x, z, .09, 6))
if __name__ == '__main__':
    H, SOLS = [], []
    for j in range(N):
        for i in range(N):
            x, z = i * PAS - C, j * PAS - C; H.append(round(hauteur(x, z), 3)); dg, dv = dist(GROTTE, x, z), dist(SENTIER, x, z)
            v = 1 - S(dv, 1.8, 3.2); t = .22 + .45 * S(bruit(x, z, .05, 12), .4, .8) + .5 * S(z, -14, 10)
            if dg < 9 and z < FALAISE: t = 1.0
            t = min(1.0, t); SOLS.append([0.0, round(t, 2), round(1 - t, 2), 0.0, round(v, 2)])
    clair = [{'x': C + a, 'z': C + b, 'r': 11} for a, b in GROTTE[::5]] + [{'x': C + a, 'z': C + b, 'r': 6} for a, b in SENTIER[::2]]
    clair += [{'x': C + a, 'z': C + b, 'r': r} for a, b, r in [(-126, 14, 15), (104, 14, 20), (60, -8, 17), (-6, -2, 9), (-40, 2, 9), (-76, 0, 9), (-100, 4, 9), (82, 4, 14), (-139, -106, 13), (-142, -46, 12)]]
    route = [[round(C + a, 2), round(C + b, 2)] for a, b in SENTIER]
    json.dump({'nom': 'Le lac et la grotte (missions 14 et 15)', 'taille_m': [320, 320], 'relief': {}, 'route': {'points': route, 'largeur_m': 3.0}, 'rues': [], 'riviere': {'points': [], 'largeur_m': 0, 'profondeur_m': 0},
               'objets': [{'type': 'depart', 'x': C - 6, 'z': C - 2, 'yaw': -90.0}, {'type': 'place', 'x': C + 104, 'z': C + 16, 'yaw': 0, 'rayon': 8, 'nom': 'La plage'}],
               'clairieres_foret': clair, 'spawns': {'m23': [], 'civils': []}, 'volcans': False}, open(os.path.join(R, 'monde', 'plan_passage.json'), 'w'), ensure_ascii=False)
    json.dump({'n': N, 'pas': PAS, 'x0': 0.0, 'z0': 0.0, 'taille': 320.0, 'hauteurs': H, 'sols': SOLS, 'arbres': []}, open(os.path.join(R, 'monde', 'passage_terrain.json'), 'w'))
    with open(os.path.join(R, 'src', 'route_passage.h'), 'w') as f:
        f.write('/* tracés des missions 14 et 15, écrits par outils/plan_passage.py : ne pas modifier à la main */\n')
        for nom, l in (('BARQUES', BARQUES), ('GROTTE', GROTTE), ('SENTIER', SENTIER)):
            f.write('#define N_%s %d\nstatic const float %s[N_%s][2] = {' % (nom, len(l), nom, nom) + ', '.join('{%.1ff, %.1ff}' % p for p in l) + '};\n')
    print('grotte %.0f m, traversée %.0f m, sentier %.0f m, sol de %.1f à %.1f' % (1.6 * len(GROTTE), 5 * len(BARQUES), 3 * len(SENTIER), min(H), max(H)))
