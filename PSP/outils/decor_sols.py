"""Pack 03 : sols de Kivunda. Exécuté dans construire_monde.py après decor_vegetation.py (cartes MKW4, voir outils/plan_pack03.py).
   Route, chemins et taches sont découpés sur les triangles du terrain : ils épousent le relief et ne scintillent pas.
   Trois textures à bords transparents (outils/textures_sols.py), matériaux « route », « chemins », « taches », mode « sol » (drapeau 4 du moteur)."""
import sys as _sys; _sys.path.insert(0, os.path.join(RACINE, 'outils'))
from textures_sols import BANDES, CASES_SOL, LONG_ROUTE, LARG_ROUTE, LONG_CHEMIN
_ds = os.path.join(RACINE, 'decors', 'sols')
MATERIAUX[:] = [m for m in MATERIAUX if PACKS or m[0] not in ('enduit', 'bois')] + [(n, os.path.join(_ds, 'textures', n + '.png'), 'sol', (256, 256), 1.0) for n in ('route', 'chemins', 'taches')]   # enduit et bois : inutilisés dans cette scène
MAT_ID.clear(); MAT_INFO.clear(); MAT_ID.update({m[0]: i + 1 for i, m in enumerate(MATERIAUX)}); MAT_INFO.update({m[0]: m for m in MATERIAUX}); assert len(MATERIAUX) <= NB_TEX_MAX
if PACKS: _N4, _P4, SOLS4 = N_S, PAS_S, SOLS      # vraie carte : la grille de 4 m d'origine
else: _T4 = json.load(open(os.path.join(RACINE, 'monde', 'pack02_terrain.json'))); _N4, _P4 = _T4['n'], _T4['pas']; SOLS4 = np.array(_T4['sols'], np.float32).reshape(_N4, _N4, 5)
def rue03(x, z): i, j = int(round((x - X0) / _P4)), int(round((z - Z0) / _P4)); return SOLS4[j, i, 4] if 0 <= i < _N4 and 0 <= j < _N4 else 0.0

def texture_sol(chemin):
    """256 couleurs avec transparence progressive (la palette de la PSP porte aussi l'opacité) ; niveaux réduits sur la même palette"""
    from PIL import Image
    im = np.asarray(Image.open(chemin).convert('RGBA'), np.float32); h, w = im.shape[:2]; pm = im.copy(); pm[..., :3] *= im[..., 3:] / 255; nv = [im]
    for _ in range(3): p = pm.reshape(pm.shape[0] // 2, 2, pm.shape[1] // 2, 2, 4).mean((1, 3)); q = p.copy(); q[..., :3] = p[..., :3] / np.maximum(p[..., 3:], 1) * 255; m = p[..., 3] < 4; q[m, :3] = im[im[..., 3] > 120][:, :3].mean(0); nv.append(np.clip(q, 0, 255)); pm = p
    poids = lambda a: np.concatenate([a[..., :3] * (.25 + .75 * a[..., 3:] / 255), a[..., 3:] * .9], -1).reshape(-1, 4); X = poids(im); r = np.random.default_rng(1); ech = X[r.choice(len(X), 14000, replace=False)]; brut = im.reshape(-1, 4)
    pq = Image.fromarray(im[..., :3].astype(np.uint8)).quantize(224, method=Image.Quantize.MEDIANCUT); K = ech[r.choice(len(ech), 256, replace=False)].copy()
    def proche(A, K): return np.concatenate([((a[:, None] - K[None]) ** 2).sum(-1).argmin(1) for a in np.array_split(A, max(1, len(A) // 4096))])
    for _ in range(14):
        k = proche(ech, K)
        for c in range(256): v = ech[k == c]; K[c] = v.mean(0) if len(v) else ech[r.integers(len(ech))]
    k = proche(X, K); pal = np.array([brut[k == c].mean(0) if (k == c).any() else (0, 0, 0, 0) for c in range(256)]); K = poids(pal[None])
    return w, [proche(poids(a), K).reshape(a.shape[:2]).astype(np.uint8) for a in nv], [int(p[3] + .5) << 24 | int(p[2]) << 16 | int(p[1]) << 8 | int(p[0]) for p in pal]

# ---- pierres et débris modélisés (outils/blender/pierres.py) : posés comme les plantes, sans collision
INFO_PLANTES.update(json.load(open(os.path.join(_ds, 'pierres', 'pierres.json')))); _l = {}
for _p, _uv, _m, _nom, _te in lire_glb(os.path.join(_ds, 'pierres', 'pierres.glb'), True): _l.setdefault((_nom.split('.')[0], _m), []).append((_p, _uv, _te))
for (_nom, _m), _t in _l.items(): _n, _lod = _nom.rsplit('__', 1); PLANTES.setdefault(_n, []).append((int(_lod), _m, *(np.array([q[k] for q in _t]) for k in range(3))))

# ---- rubans et taches posés sur les triangles du terrain
def _couper_uv(poly, k, borne, sens):
    out = []
    for (P, Q) in zip(poly, poly[1:] + poly[:1]):
        a, b = sens * (P[k] - borne), sens * (Q[k] - borne)
        if a >= 0: out.append(P)
        if (a > 0 > b) or (a < 0 < b): t = a / (a - b); out.append(tuple(P[i] + (Q[i] - P[i]) * t for i in range(len(P))))
    return out
def hauteur_maille(i, j): return float(H[j, i])
NB_SOL = {}
def poser_sol(mat, bbox, uv, atlas, lum, lods, bornes_v=None, finesse=1, garde=None):
    """uv(x, z) -> (u 0-1 en travers, v en long, opacité) ; atlas(u, v) -> coordonnées de texture ; lum(x, z) -> teinte.
    lods : 3 = sur le sol de près (2 m), 4 et 2 = sur le sol de loin (4 m)"""
    anc = objets.lod
    for pas, dest in ((1, [l for l in lods if l == 3]), (2, [l for l in lods if l != 3])):
        if not dest: continue
        P = pas * PAS; i0, i1 = max(0, int((bbox[0] - X0) / P)), min((N - 1) // pas - 1, int((bbox[1] - X0) / P)); j0, j1 = max(0, int((bbox[2] - Z0) / P)), min((N - 1) // pas - 1, int((bbox[3] - Z0) / P)); f = finesse if pas == 1 else 1
        for j in range(j0, j1 + 1):
            for i in range(i0, i1 + 1):
                if garde and not any(garde(X0 + (i + a) * P, Z0 + (j + b) * P) for a in (.25, .75) for b in (.25, .75)): continue
                q = [(X0 + (i + a) * P, Z0 + (j + b) * P, hauteur_maille((i + a) * pas, (j + b) * pas)) for a, b in ((0, 0), (1, 0), (0, 1), (1, 1))]
                for tri in ((q[0], q[2], q[1]), (q[3], q[1], q[2])):
                    pts = lambda a, b: tuple(tri[0][k] + (tri[1][k] - tri[0][k]) * a / f + (tri[2][k] - tri[0][k]) * b / f for k in range(3))
                    for a in range(f):
                        for b in range(f - a):
                            for sous in ([(a, b), (a + 1, b), (a, b + 1)], [(a + 1, b), (a + 1, b + 1), (a, b + 1)] if a + b < f - 1 else None):
                                if not sous: continue
                                poly = []
                                for s in sous: x, z, y = pts(*s); poly.append((x, z, y, *uv(x, z)))
                                if all(p[3] <= 0 for p in poly) or all(p[3] >= 1 for p in poly) or all(p[5] <= 0 for p in poly): continue
                                if max(p[4] for p in poly) - min(p[4] for p in poly) > 3: continue                     # virage serré : ruban replié
                                poly = _couper_uv(_couper_uv(poly, 3, 0, 1), 3, 1, -1)
                                if bornes_v and poly: poly = _couper_uv(_couper_uv(poly, 4, bornes_v[0], 1), 4, bornes_v[1], -1)
                                if len(poly) < 3: continue
                                S_ = [((p[0], p[2] + .03, p[1]), atlas(p[3], p[4]), (int(max(0, min(1, p[5])) * 255) << 24) | (abgr(lum(p[0], p[1])) & 0xffffff)) for p in poly]
                                for k in range(1, len(S_) - 1):
                                    t = (S_[0], S_[k], S_[k + 1])
                                    for objets.lod in dest: objets.tri_uv([s[0] for s in t], [s[1] for s in t], [s[2] for s in t], mat); NB_SOL[mat, objets.lod] = NB_SOL.get((mat, objets.lod), 0) + 1
    objets.lod = anc
def _ligne(pts): P = np.array(pts, float); D = P[1:] - P[:-1]; L = np.hypot(*D.T); return P[:-1], D, L, np.concatenate([[0], np.cumsum(L)])
def reperer(l, x, z):
    """distance signée à la ligne et longueur parcourue ; au-delà des bouts, la longueur continue"""
    P, D, L, S0 = l; e = np.array([x, z]) - P; t0 = (e * D).sum(1) / L ** 2; t = np.clip(t0, 0, 1); d = np.hypot(*(e - D * t[:, None]).T); k = int(d.argmin()); lib = t0[k] if (k == 0 and t0[k] < 0) or (k == len(L) - 1 and t0[k] > 1) else t[k]
    cote = (D[k, 0] * e[k, 1] - D[k, 1] * e[k, 0]) / L[k]; return (cote if lib != t[k] or 0 < t0[k] < 1 else math.copysign(d[k], cote)), S0[k] + lib * L[k]
plan.setdefault('sols', {'routes': [], 'chemins': [], 'taches': []})
ROUTES03 = [_ligne(r) for r in plan['sols']['routes']]; CHEMINS03 = [(c['type'], _ligne(c['points'])) for c in plan['sols']['chemins']]; BOUES03 = [t for t in plan['sols']['taches'] if t['type'] in ('boue', 'flaque', 'flaque2')]
MAISONS03 = [(o['model'], o['x'] - CX, o['z'] - CZ, math.radians(o['yaw']), json.load(open(os.path.join(RACINE, 'decors', o['model'], o['model'] + '.json')))['pied'] if os.path.exists(os.path.join(RACINE, 'decors', o['model'], o['model'] + '.json')) else [-3.6, 3.6, -3.15, 4.25]) for o in plan['objets'] if o['type'] == 'maison_glb']
def dist_maison(x, z):
    b = (1e9, None)
    for n, mx, mz, th, (x0, x1, z0, z1) in MAISONS03: u, v = x - mx, z - mz; a, c = u * math.cos(th) - v * math.sin(th), u * math.sin(th) + v * math.cos(th); b = min(b, (math.hypot(max(x0 - a, 0, a - x1), max(z0 - c, 0, c - z1) * .75), n))
    return b
_s = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(max(0.0, min(1.0, (x - a) / (b - a))))
def humidite(x, z): return max([0.0] + [1 - _s(math.hypot(x - t['x'], z - t['z']), .3 * max(t['l'], t['L']), .85 * max(t['l'], t['L']) + 1) for t in BOUES03])
def nuance(x, z):
    """terre claire et sèche, foncée, humide près de la boue : grandes plages qui cassent la répétition des textures"""
    k = .90 + .22 * bruit(x, z, .06, 31) + .08 * bruit(x, z, .25, 32); h = humidite(x, z); return np.array([1.0, .985, .97]) * k * (1 - .26 * h)
def lum03(x, z): i, j = min(N - 1, max(0, int(round((x - X0) / PAS)))), min(N - 1, max(0, int(round((z - Z0) / PAS)))); return eclaire(tuple(int(min(255, 232 * v)) for v in nuance(x, z)), normale(i, j))
def couleur_sol03(i, j):
    """couleur du terrain sous les textures posées, et part d'herbe"""
    x, z = X0 + i * PAS, Z0 + j * PAS; d = min(abs(reperer(r, x, z)[0]) for r in ROUTES03); dm, nom = dist_maison(x, z); b1, b2, b3 = bruit(x, z, .07, 7), bruit(x, z, .19, 21), bruit(x, z, .42, 9)
    vert = np.array([97, 101, 50.]) * (.86 + .26 * b1); vert = vert + (np.array([134, 116, 64.]) - vert) * _s(b2 * .6 + b1 * .4, .44, .78) * .75; vert = vert + (np.array([74, 84, 44.]) - vert) * _s(bruit(x, z, .11, 14), .55, .85) * .6      # herbe verte, jaunie, sombre
    terre = np.array([146, 90, 60.]); terre = terre + (np.array([174, 120, 84.]) - terre) * _s(b2, .45, .8) * .7; terre = terre + (np.array([112, 78, 54.]) - terre) * _s(b1, .5, .8) * .6
    larg = {'maison_a': 2.0, 'maison_b': 1.7, 'maison_c': 2.2, 'maison_d': 2.0, 'maison_e': .6, 'maison_f': 2.0, 'maison_g': 2.4}[nom]; cour = 1 - _s(dm + (b3 - .5) * 2.4 + (b2 - .5) * 2.2, larg - .9, larg + 1.6)
    if nom == 'maison_g': terre = terre + (np.array([72, 62, 56.]) - terre) * (1 - _s(dm, .8, 5.0)) * .85      # cendre autour de la maison brûlée
    route = 1 - _s(d + (b3 - .5) * .8, 2.3, 3.9); usee = _s(b2 * .55 + b3 * .45, .60, .78) * .55; t = max(route, cour, usee * (1 if d > 5 else .5))
    if max(abs(x), abs(z)) > 52: t = max(t, _s(b1, .55, .8) * .45); terre = terre * .5 + np.array([104, 84, 56.]) * .5                                       # sous-bois brun
    c = vert * (1 - t) + terre * nuance(x, z) * t; return c, 1 - t
CELL_HERBE = None
def index_sol03(mi, mj):
    """index du morceau : terre puis herbe à 2 m, terre puis herbe à 4 m"""
    global CELL_HERBE
    if CELL_HERBE is None: CELL_HERBE = (HERBE_P[:-1, :-1] + HERBE_P[1:, :-1] + HERBE_P[:-1, 1:] + HERBE_P[1:, 1:]) / 4 > .5
    L = TAILLE_M + 1; lots = [[], [], [], []]
    for p, dec in ((1, 0), (2, 2)):
        for j in range(0, TAILLE_M, p):
            for i in range(0, TAILLE_M, p):
                h = bool(CELL_HERBE[mj * TAILLE_M + j:mj * TAILLE_M + j + p, mi * TAILLE_M + i:mi * TAILLE_M + i + p].mean() > .5); a = j * L + i; b, c, d = a + p, a + p * L, a + p * L + p; lots[dec + h] += [a, c, b, d, b, c]
    return sum(lots, []), [len(l) for l in lots]
def poser_les_sols():
    ligne_bbox = lambda l, m: (l[0][:, 0].min() - m, l[0][:, 0].max() + m, l[0][:, 1].min() - m, l[0][:, 1].max() + m)
    for r in ROUTES03:
        def uv(x, z): d, s = reperer(r, x, z); return d / LARG_ROUTE + .5, s / LONG_ROUTE, 1.0
        poser_sol('route', (X0, -X0, Z0, -Z0), uv, lambda u, v: (u, v), lum03, (3, 4, 2))
    for typ, l in CHEMINS03:
        x0, x1, W = BANDES[typ]; tot = l[3][-1]; k = {'traces': .62}.get(typ, 1.0); fin = {'maison': (.2, .9), 'traces': (1.5, 2.5)}.get(typ, (1.2, 2.5)); dec = bruit(l[0][0][0], l[0][0][1], .9, 3)
        def uv(x, z): d, s = reperer(l, x, z); return d / W + .5, s / LONG_CHEMIN + dec, k * min(_s(s, -.3, fin[0]), _s(tot + .3 - s, 0, fin[1]))
        poser_sol('chemins', ligne_bbox(l, 3), uv, lambda u, v: ((x0 + .5 + (x1 - x0 - 1) * u) / 256, v), lum03, (3, 4) if typ != 'traces' else (3,), ((-.3) / LONG_CHEMIN + dec, (tot + .3) / LONG_CHEMIN + dec), finesse=2)
    ordre = {'cour': 0, 'boue': 1, 'feuilles': 2, 'gravier': 3, 'gravats': 4, 'flaque': 5, 'flaque2': 5}
    for t in sorted(plan['sols']['taches'], key=lambda t: ordre[t['type']]):
        a, b, c, d = CASES_SOL[t['type']]; th = math.radians(t['yaw']); cs, sn = math.cos(th), math.sin(th); x, z = t['x'], t['z']; R_ = math.hypot(t['l'], t['L']) / 2; g = .42 if t['k'] < .5 else 1.0; op = min(1.0, t['k'] / g * .95)
        def uv(px, pz): u, v = px - x, pz - z; return (u * cs - v * sn) / t['l'] + .5, (u * sn + v * cs) / t['L'] + .5, op
        poser_sol('taches', (x - R_, x + R_, z - R_, z + R_), uv, lambda u, v: ((a + .5 + (c - a - 1) * u) / 256, (b + .5 + (d - b - 1) * v) / 256), (lambda px, pz: tuple(int(q * g) for q in lum03(px, pz))) if g < 1 else (lambda px, pz: eclaire((236, 236, 236), np.array([0, 1.0, 0]))) if t['type'].startswith('flaque') else lum03, (3, 4) if t['type'] in ('cour', 'boue') or t['type'].startswith('flaque') and t['l'] > 1.3 else (3,), (0, 1))
    print('sols posés (matériau, distance) :', NB_SOL)
