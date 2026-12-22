#!/usr/bin/env python3
"""Quartier d'essai du pack 03 : le quartier du pack 02 (mêmes maisons, mêmes plantes, mêmes routes), avec les nouveaux sols.
   Écrit monde/plan_pack03.json (clé « sols » : routes, chemins, taches ; objets : pierres et débris) et monde/pack03_terrain.json (relief à 2 m).
   Puis : MAKILA_ZONE=pack03 python3 outils/construire_monde.py. Pour comparer : MAKILA_ZONE=pack02."""
import contextlib, heapq, io, json, math, os, random, runpy
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with contextlib.redirect_stdout(io.StringIO()): P2 = runpy.run_path(os.path.join(R, 'outils', 'plan_pack02.py'))
C, rue, MAISONS, local, monde = (P2[k] for k in ('C', 'rue', 'MAISONS', 'local', 'monde')); plan = P2['plan']; T1 = json.load(open(os.path.join(R, 'monde', 'pack02_terrain.json'))); rnd = random.Random(2003); DEMI = T1['taille'] / 2
S = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(max(0.0, min(1.0, (x - a) / (b - a))))
def bruit(x, z, f, g):
    h = lambda i, j: ((i * 73856093) ^ (j * 19349663) ^ (g * 83492791)) % 1000 / 1000.0
    xf, zf = x * f, z * f; i, j = math.floor(xf), math.floor(zf); u, v = xf - i, zf - j; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v)
    return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v
# --- route : tracé existant, sans changement ; un seul ruban qui tourne au carrefour (arc de 6 m)
R0 = 6.0; ROUTE = [(x / 2, rue(x / 2)) for x in range(160, -40, -1)]; zc = ROUTE[-1][1] + R0; ROUTE += [(-20 - R0 * math.sin(a * math.pi / 24), zc - R0 * math.cos(a * math.pi / 24)) for a in range(1, 13)] + [(-26, z / 2) for z in range(int(zc * 2) + 1, 161)]
def dist_ligne(l, x, z):
    b = (1e9, 0.0, 0.0); s = 0.0
    for (ax, az), (bx, bz) in zip(l, l[1:]):
        dx, dz = bx - ax, bz - az; L2 = dx * dx + dz * dz; L = math.sqrt(L2); t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / L2)); d = math.hypot(x - ax - dx * t, z - az - dz * t)
        if d < b[0]: b = (d, s + t * L, 0.0)
        s += L
    return b
# --- chemins : le plus court passage entre deux points, qui évite murs, troncs et massifs
G = .5; NG = int(2 * 66 / G); gene = {}
for M in MAISONS:
    x0, x1, z0, z1 = M[4]
    for a in range(int((x0 - 1) / G), int((x1 + 1) / G) + 1):
        for b in range(int((z0 - 1) / G), int((z1 + 1) / G) + 1): X, Z = monde(M, a * G, b * G); k = (round(X / G), round(Z / G)); gene[k] = 1e6 if x0 - .5 < a * G < x1 + .5 and z0 - .5 < b * G < z1 + .3 else max(gene.get(k, 0), 3)
for o in plan['objets']:
    if o['type'] != 'plante': continue
    x, z = o['x'] - C, o['z'] - C; m = o['modele']; r, p = (1.5, 30) if m.startswith(('arbre', 'bananier')) else (1.0, 5) if m.startswith(('buisson', 'herbe_haute', 'herbe_massif', 'mais', 'manioc', 'haricot', 'taro', 'plante', 'fleurs')) else (0, 0)
    for i in range(int((x - r) / G), int((x + r) / G) + 2):
        for j in range(int((z - r) / G), int((z + r) / G) + 2):
            if math.hypot(i * G - x, j * G - z) < r: gene[i, j] = max(gene.get((i, j), 0), p)
def trouver(pts):
    out = []
    for a, b in zip(pts, pts[1:]):
        A, B = (round(a[0] / G), round(a[1] / G)), (round(b[0] / G), round(b[1] / G)); tas = [(0, A)]; vu = {A: (0, None)}
        while tas:
            _, n = heapq.heappop(tas)
            if n == B: break
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                m = (n[0] + di, n[1] + dj); g = gene.get(m, 0)
                if g >= 1e6 and m != B or max(abs(m[0]), abs(m[1])) > NG / 2: continue
                c = vu[n][0] + math.hypot(di, dj) * (1 + g + .8 * bruit(m[0] * G, m[1] * G, .25, 77))
                if m not in vu or c < vu[m][0]: vu[m] = (c, n); heapq.heappush(tas, (c + math.hypot(m[0] - B[0], m[1] - B[1]), m))
        l = []; n = B
        while n: l.append((n[0] * G, n[1] * G)); n = vu[n][1]
        out += l[::-1][1 if out else 0:]
    out[0], out[-1] = pts[0], pts[-1]
    for _ in range(14): out = [out[0]] + [tuple((out[i - 1][k] + 2 * out[i][k] + out[i + 1][k]) / 4 for k in (0, 1)) for i in range(1, len(out) - 1)] + [out[-1]]
    r_ = [out[0]]; [r_.append(p) for p in out[1:] if math.hypot(p[0] - r_[-1][0], p[1] - r_[-1][1]) > .9]; r_[-1] = out[-1]; return r_
porte = {M[0]: monde(M, 0, M[4][3] + .1) for M in MAISONS}; bx = lambda x, d=-2.9: (x, rue(x) + d)
CHEMINS = [('maison', [porte['maison_a'], bx(-7.4)]), ('maison', [porte['maison_b'], (-20, 3), bx(-17.5)]), ('maison', [porte['maison_c'], bx(8.2)]), ('maison', [porte['maison_d'], bx(20.4)]),
           ('jardin', [bx(13.6), (13.4, -1), (13.6, -9.5), (7.5, -11.2)]), ('jardin', [(22.6, .6), (25.6, 1.5), (26.0, -3.4)]), ('foret', [(-14.4, 6.6), (-14.6, -2), (-13.6, -12), (-10, -24), (-6, -40), (-4, -58)]),
           ('boueux', [bx(8.8, 2.9), (10.5, 18), (15, 31), (13, 46), (18, 60)]), ('abandonne', [(-28.6, 30.6), (-38, 30.8), (-47, 34), (-62, 32)]), ('traces', [bx(-1.5, -2.4), (-.6, 1.6), (.4, -5)]), ('traces', [(-24.6, 27), (-19, 30), (-12, 30.5), (-4, 30), (4, rue(4) + 3)])]
CHEMINS = [(v, trouver(p)) for v, p in CHEMINS]
# --- boue et flaques : là où la route se creuse ; cours devant les maisons ; terre retournée, gravier, feuilles
TACHES, CREUX = [], []
def tache(t, x, z, l, L=None, yaw=None, dans=0.0, k=1.0): TACHES.append({'type': t, 'x': round(x, 2), 'z': round(z, 2), 'l': l, 'L': L or l, 'yaw': round(rnd.uniform(0, 360) if yaw is None else yaw, 1), 'k': k}); CREUX.append((x, z, max(l, L or l) * .62, dans)) if dans else None
for x, dz, l, L in ((-12, -.7, 5.2, 4.2), (11.5, .5, 5.5, 4.4), (33, 0, 6, 4.6), (52, .3, 6, 4.5)): tache('boue', x, rue(x) + dz, l, L, 90 + rnd.uniform(-8, 8))
for z, dx, l, L in ((29, .4, 4.4, 5.4), (52, -.3, 4.6, 6)): tache('boue', -26 + dx, z, l, L, rnd.uniform(-8, 8))
for x, z, l, L, t in ((-11.3, rue(-11.3) - .95, 1.5, 3.2, 'flaque'), (-13.9, rue(-13.9) + .8, 1.1, 2.0, 'flaque2'), (12.4, rue(12.4) + .9, 1.7, 3.4, 'flaque'), (9.8, rue(9.8) - .8, 1.0, 1.9, 'flaque2'), (33.5, rue(33.5) - .8, 1.8, 3.6, 'flaque')): tache(t, x, z, l, L, 90 + rnd.uniform(-6, 6), .07)
for x, z, l, L, t in ((-25.1, 29.6, 1.6, 3.4, 'flaque'), (-27, 26.8, 1.0, 2.0, 'flaque2'), (-26.9, 52.5, 1.6, 3.2, 'flaque')): tache(t, x, z, l, L, rnd.uniform(-8, 8), .07)
q = CHEMINS[7][1]
for i, (l, L, t) in ((7, (1.5, 2.4, 'flaque')), (15, (1.1, 1.7, 'flaque2')), (24, (1.7, 2.8, 'flaque'))): (ax, az), (cx, cz) = q[i], q[i + 1]; tache(t, ax + .3, az, l, L, math.degrees(math.atan2(cx - ax, cz - az)), .08)
def pres(M, t, a, b, l, L=None, yaw=None, k=1.0): x, z = monde(M, a, b); tache(t, x, z, l, L, yaw, 0, k)
for M in MAISONS:
    n = M[0]; x0, x1, z0, z1 = M[4]; deg = math.degrees(M[3])
    if n in ('maison_a', 'maison_c'): pres(M, 'cour', -1.8, z1 + 1.5, 7.2, 4.4, deg + 4); pres(M, 'cour', 2.6, z1 + 1.8, 5.6, 4.2, deg + 176)
    if n == 'maison_b': pres(M, 'cour', .8, z1 + 1.3, 5.6, 3.8, deg + 90); pres(M, 'gravier', -2.6, z1 + 1.2, 2.2)
    if n == 'maison_d': pres(M, 'cour', -.6, z1 + 1.4, 6.2, 4.4, deg + 3); pres(M, 'gravats', 3.0, z1 + 1.6, 2.4)
    if n == 'maison_e': pres(M, 'cour', .2, z1 + 1.0, 4.4, 2.8, deg, .85); pres(M, 'feuilles', -2.6, z1 + 1.0, 2.6); pres(M, 'feuilles', 2.9, z1 + .8, 2.2); pres(M, 'gravier', 1.9, z1 + .9, 2.0)
    if n == 'maison_f': pres(M, 'gravats', 3.2, z1 + .9, 4.2); pres(M, 'gravats', -1.6, z1 + 1.6, 3.4); pres(M, 'cour', .4, z1 + 1.2, 5.8, 3.6, deg, .9); pres(M, 'gravier', 4.9, 0, 2.6)
    if n == 'maison_g': pres(M, 'cour', 0, z1 + .9, 7.0, 3.8, deg, .42); pres(M, 'gravats', -2.4, z1 + 1.2, 3.4, None, None, .6); pres(M, 'gravats', 2.9, z1 + 1.3, 2.8, None, None, .6)
for v, p in CHEMINS:
    if v == 'foret':
        for i in range(9, len(p) - 1, 4): tache('feuilles', p[i][0] + rnd.uniform(-1.4, 1.4), p[i][1] + rnd.uniform(-.8, .8), rnd.uniform(1.8, 3.0))
for o in plan['objets']:
    if o['type'] == 'plante' and o['modele'].startswith(('arbre_large', 'arbre_rond', 'arbre_fruitier')): x, z = o['x'] - C + rnd.uniform(-1, 1), o['z'] - C + rnd.uniform(-1, 1); (dist_ligne(ROUTE, x, z)[0] > 4) and tache('feuilles', x, z, rnd.uniform(2.4, 3.6))
for i in range(16): x = rnd.uniform(-20, 60); s = rnd.choice((-1, 1)); tache('gravier', x, rue(x) + s * rnd.uniform(2.6, 3.6), rnd.uniform(1.4, 2.6))
# --- pierres et débris : petits groupes au bord des routes et des chemins, contre les murs, dans les prés ; jamais au milieu du passage
obj = []
def libre(x, z, m=.3):
    if max(abs(x), abs(z)) > 72 or gene.get((round(x / G), round(z / G)), 0) > 20: return False
    for M in MAISONS:
        a, b = local(M, x, z); x0, x1, z0, z1 = M[4]
        if x0 - m < a < x1 + m and z0 - m < b < z1 + m or abs(a) < 1.0 and 0 < b < 11: return False
    return True
def pierre(m, x, z, s=1.0, force=False):
    if force or libre(x, z): obj.append({'type': 'plante', 'modele': m, 'x': round(C + x, 2), 'z': round(C + z, 2), 'yaw': round(rnd.uniform(0, 360), 1), 's': round(s * rnd.uniform(.75, 1.3), 2), 't': round(rnd.uniform(.82, 1.08), 2)})
def amas(x, z, n, r=.9):
    pierre(rnd.choice(('pierre_moyenne', 'pierre_plate', 'pierre_enterree')), x, z)
    for _ in range(n): a = rnd.uniform(0, 6.28); d = r * rnd.uniform(.35, 1); pierre(rnd.choice(('pierre_petite', 'pierre_petite', 'cailloux', 'pierre_plate')), x + math.cos(a) * d, z + math.sin(a) * d)
s = 3.0
while s < 176:                                                                             # le long de la route, écarts irréguliers
    s += rnd.choice((2.2, 4.5, 7.0, 11.0)) * rnd.uniform(.7, 1.3); i = min(range(len(ROUTE) - 1), key=lambda k: abs(k * .5 - s)); (ax, az), (cx, cz) = ROUTE[i], ROUTE[i + 1]; L = math.hypot(cx - ax, cz - az); e = rnd.choice((-1, 1)) * rnd.uniform(3.1, 4.6); x, z = ax - (cz - az) / L * e, az + (cx - ax) / L * e
    if rnd.random() < .35: amas(x, z, rnd.randint(1, 3))
    else: pierre(rnd.choice(('cailloux', 'cailloux', 'pierre_petite', 'gravier_amas', 'pierre_enterree')), x, z)
for v, p in CHEMINS:
    if v == 'traces': continue
    for i in range(2, len(p) - 2):
        if rnd.random() < {'maison': .30, 'jardin': .16, 'foret': .42, 'boueux': .30, 'abandonne': .22}[v]: (ax, az), (cx, cz) = p[i], p[i + 1]; L = math.hypot(cx - ax, cz - az) or 1; e = rnd.choice((-1, 1)) * rnd.uniform(.85, 1.35); pierre(rnd.choice(('pierre_petite', 'cailloux', 'pierre_enterree') + (('racines', 'racines', 'brindilles', 'pierre_moyenne') if v == 'foret' else ('brindilles',) if v == 'abandonne' else ())), ax - (cz - az) / L * e, az + (cx - ax) / L * e)
for M in MAISONS:
    n = M[0]; x0, x1, z0, z1 = M[4]
    for _ in range(3 if n < 'maison_e' else 5): a = rnd.choice((x0 - rnd.uniform(.3, .9), x1 + rnd.uniform(.3, .9))); x, z = monde(M, a, rnd.uniform(z0, z1)); pierre(rnd.choice(('pierre_petite', 'cailloux', 'pierre_plate')), x, z)
    if n in ('maison_e', 'maison_f', 'maison_g'):
        for _ in range({'maison_e': 3, 'maison_f': 8, 'maison_g': 5}[n]): x, z = monde(M, rnd.choice((-1, 1)) * rnd.uniform(1.5, 5.0), z1 + rnd.uniform(.5, 2.6)); pierre(rnd.choice(('briques', 'briques', 'brindilles', 'cailloux')), x, z)
for _ in range(26):
    x, z = rnd.uniform(-52, 46), rnd.uniform(-30, 50)
    if dist_ligne(ROUTE, x, z)[0] > 5.5: amas(x, z, rnd.randint(0, 2)) if rnd.random() < .5 else pierre(rnd.choice(('pierre_enterree', 'pierre_petite', 'brindilles')), x, z)
for o in plan['objets']:
    if o['type'] == 'plante' and o['modele'].startswith(('arbre_large', 'arbre_rond', 'arbre_irr')): pierre('racines', o['x'] - C, o['z'] - C, 1.25, True)
# --- relief : ancien sol + petites différences, nulles sous et autour des maisons
n1, p1, h1 = T1['n'], T1['pas'], T1['hauteurs']; N, PAS = (n1 - 1) * 2 + 1, p1 / 2
def ancien(x, z):
    fx, fz = (x + DEMI) / p1, (z + DEMI) / p1; i, j = min(int(fx), n1 - 2), min(int(fz), n1 - 2); u, v = fx - i, fz - j; a, b, c, d = h1[j * n1 + i], h1[j * n1 + i + 1], h1[(j + 1) * n1 + i], h1[(j + 1) * n1 + i + 1]
    return a + (b - a) * u + (c - a) * v if u + v <= 1 else d + (c - d) * (1 - u) + (b - d) * (1 - v)
BOSSES = [(27, 27, 7, .62), (-6, 41, 8, .55), (40, 17, 6, .45), (-52, 22, 6, .5), (-12, -27, 7, .5), (20, -30, 8, .6), (-40, -14, 6, .42), (44, -14, 7, .5), (2, 25, 4.5, -.22), (-17, 45, 5, .4), (33, 42, 7, .55), (-58, -2, 7, .5)]
def relief(x, z):
    m = 1.0
    for M in MAISONS: a, b = local(M, x, z); x0, x1, z0, z1 = M[4]; e = math.hypot(max(x0 - a, 0, a - x1), max(z0 - b, 0, b - z1)); m = min(m, S(e, 2.9, 5.5))     # 2,9 m : aucune maille touchée sous les murs
    d = dist_ligne(ROUTE, x, z)[0]; h = (bruit(x, z, .16, 5) - .5) * .20 * S(d, 3.5, 7) + (bruit(x, z, .30, 6) - .5) * .06                                         # prés bosselés, route presque lisse
    h += -.07 * (1 - S(d, 1.6, 3.6)) + S(d, 3.4, 5.0) * (1 - S(d, 5.4, 8.0)) * (.04 + .34 * S(bruit(x, z, .12, 8), .35, .8))                                           # route un peu creusée, talus irrégulier
    for cx, cz, r, k in BOSSES: h += k * (1 - S(math.hypot(x - cx, z - cz), 0, r)) * S(d, 4.5, 8)
    for cx, cz, r, k in CREUX: h -= k * (1 - S(math.hypot(x - cx, z - cz), r * .4, r + 1.4))
    return h * m
H = [ancien(i * PAS - DEMI, j * PAS - DEMI) + relief(i * PAS - DEMI, j * PAS - DEMI) for j in range(N) for i in range(N)]
for j in range(N):                                                                          # bords des morceaux de 32 m : droits entre deux mailles de 4 m, pour raccorder sol de près et sol de loin
    for i in range(N):
        if i % 16 == 0 and j % 2: H[j * N + i] = (H[(j - 1) * N + i] + H[(j + 1) * N + i]) / 2
        if j % 16 == 0 and i % 2: H[j * N + i] = (H[j * N + i - 1] + H[j * N + i + 1]) / 2
json.dump({'n': N, 'pas': PAS, 'x0': 0.0, 'z0': 0.0, 'taille': T1['taille'], 'hauteurs': [round(h, 4) for h in H], 'sols': [0] * (N * N * 5), 'arbres': []}, open(os.path.join(R, 'monde', 'pack03_terrain.json'), 'w'))
plan['nom'] = 'Essai pack 03'; plan['objets'] += obj; ar = lambda l: [[round(a, 3), round(b, 3)] for a, b in l]
plan['sols'] = {'routes': [ar(ROUTE)], 'chemins': [{'type': v, 'points': ar(p)} for v, p in CHEMINS], 'taches': TACHES}
json.dump(plan, open(os.path.join(R, 'monde', 'plan_pack03.json'), 'w'), ensure_ascii=False); pe = [abs(H[j * N + i + 1] - H[j * N + i]) / PAS for j in range(N) for i in range(N - 1) if max(abs(i * PAS - DEMI), abs(j * PAS - DEMI)) < 48]
print(len(obj), 'pierres et débris,', len(CHEMINS), 'chemins,', len(TACHES), 'taches ; pente la plus forte du quartier %.0f %%' % (100 * max(pe)))
