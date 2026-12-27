"""Place l'herbe et le sol de la petite zone : écrit data/terrain.bin et data/herbe.bin.
Usage : python placer.py DATA ATLAS.bin SOL.bin (PRAIRIE_CARTE=nom : une autre carte que carte.py, voir outils/prairie_bataille)"""
import numpy as np, sys, os, struct, math, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_c = importlib.import_module(os.environ.get('PRAIRIE_CARTE', 'carte')); globals().update({k: v for k, v in vars(_c).items() if not k.startswith('__')})
DATA, ATLAS, SOL = sys.argv[1:4]
R = np.random.default_rng(20)
BLOC = 8.0; ECH = 8.0          # blocs de 8 m ; positions 16 bits : 1.0 = 8 m autour du centre du bloc
DENS = dict(C=4.6, B=3.6, S=1.15)
densite = globals().get('densite') or (lambda cx, cy: DENS); nu = globals().get('nu'); PENTE = globals().get('PENTE', dict(C=20, B=20, S=15)); SERRE = globals().get('SERRE', dict(C=2.7, B=1.5))   # cartes par mètre carré : près, milieu, bandes lointaines de 3 m
SAUT = np.array([0, 0, 0, 0], float)

def teintes(x, y, r, v=None, loin=False, eclat=None):
    """teinte (haut, bas) et lumière d'une touffe : bandes dorées, creux sombres, zone brune"""
    n = len(x); L = eclairage(x, y); B = zone_brune(x, y); S = zone_sombre(x, y) * (0 if loin else 1); D = bord(x, y)
    L = L * (1 - .74 * ombre_avant(x, y))
    L = np.clip(L * (1 - .36 * S) + .22 * lisse(-16, -2, D) * (1 - S), 0, 1)       # la crête prend toujours un peu de soleil
    CL = clairiere(x, y); L = np.maximum(L, CL * (.52 + .30 * fbm(x / 2.6, y / 2.6, 81, 2)))      # la clairière garde un peu de soleil : on y voit les pieds
    if eclat is not None: L = np.where(eclat, np.maximum(L, r.uniform(.45, 1, n) * (1 - .42 * ombre_avant(x, y))), L)      # même dans l'ombre
    g = fbm(x / 14, y / 14, 90, 3) - .5; g2 = fbm(x / 3.2, y / 3.2, 95, 2) - .5
    if v is None: v = r.uniform(.86, 1.12, n)
    # au soleil : or olive ; à l'ombre : vert profond, un peu bleuté par le ciel
    clair = np.stack([.84 + .18 * g, .81 + .04 * g, .64 - .10 * g], 1); ombre = np.stack([.46 + .10 * g, .56 + .02 * g, .48 - .04 * g], 1)
    c = ombre * (1 - L[:, None]) + clair * L[:, None]
    brun = np.stack([.96 + 0 * g, .74 + .04 * g, .60 + 0 * g], 1) * (.50 + .45 * L[:, None])
    c = c * (1 - .74 * B[:, None]) + brun * .74 * B[:, None]
    c *= (1 - .17 * S[:, None]) * (v * (1 + (.12 if loin else .35) * g2))[:, None]
    # dans la pente qui descend vers la vallée : plus sombre
    c *= (1 - .45 * lisse(1, 10, D))[:, None]
    if eclat is not None: c = np.where(eclat[:, None], c * np.array([1.18, 1.14, 1.20]), c)
    haut = np.clip(c, 0, 1); bas = np.clip(c * np.array([.43, .44, .45]), 0, 1); return haut, bas, L, B, S, D

def semer(cx, cy, dens, r):
    """points répartis sans amas : grille décalée"""
    n = max(1, int(round(math.sqrt(dens * BLOC * BLOC)))); p = BLOC / n
    gx, gy = np.meshgrid(np.arange(n), np.arange(n)); x = cx - BLOC / 2 + (gx.ravel() + r.random(n * n)) * p; y = cy - BLOC / 2 + (gy.ravel() + r.random(n * n)) * p
    return x, y

def cartes(x, y, classe, r):
    """sommets (4 par touffe : bas gauche, bas droit, haut droit, haut gauche) en repère du jeu"""
    n = len(x); long_ = classe == 'S'; eclat = (r.random(n) < .035 + .29 * lisse(.44, .64, fbm(x / 7, y / 7, 60, 2))) & (not long_);      # grands brins clairs, par plaques, qui dépassent et attrapent le dernier soleil
    haut, bas, L, B, S, D = teintes(x, y, r, eclat=eclat); hh = hauteur_herbe(x, y) * np.where(eclat, 1.24, 1)
    if long_: vb_ = r.uniform(.94, 1.06, n)
    larg = np.where(long_, 3.0, 1.5) * r.uniform(.88, 1.14, n)
    H = hh * r.uniform(.84, 1.22, n) * (1.0 if not long_ else 1.04) / .94     # .94 : hauteur utile de l'image
    # orientation : 2 touffes sur 3 face au sud (le vent et le soleil viennent de l'ouest), les autres en travers
    face = r.random(n) < (.62 if not long_ else .80)
    ang = np.where(face, r.normal(0, .42, n), math.pi / 2 + r.normal(0, .50, n))
    miroir = ~face & (r.random(n) < .5)
    if long_:      # bandes lointaines : posées en travers du regard, qui vient presque toujours du milieu du plateau (jamais vues par la tranche)
        u_, v_ = (x - CENTRE[0]) / AX, (y - CENTRE[1]) / AY; rel = np.hypot(u_, v_); rond = r.random(n) < .88 * lisse(.22, .62, rel)
        ang = np.where(rond, np.arctan2(y - CENTRE[1], x - CENTRE[0]) + math.pi / 2 + r.normal(0, .30, n), ang)
    # choix de l'image
    soleil = r.random(n) < (.80 if not long_ else 1) * lisse(.18, .66, L + r.normal(0, .10, n))
    sec = (r.random(n) < .06 + .62 * B) if not long_ else np.zeros(n, bool); sombre = (r.random(n) < .74 * S) if not long_ else np.zeros(n, bool)
    case = np.where(eclat, 2, np.where(soleil, r.choice([0, 1, 2], n, p=[.47, .43, .10]), r.choice([3, 4], n)))
    if long_: case = np.where(soleil, 6, 7)
    u0 = (case % 2) * .5; v0 = (case // 2) * .25; du = np.full(n, .5)
    sec &= ~eclat; sombre &= ~eclat; demi = sec | sombre
    u0 = np.where(sombre, .5, np.where(sec, .75, u0)); v0 = np.where(demi, .5, v0); du = np.where(demi, .25, du)
    larg = np.where(demi, larg * .55, larg); H = np.where(sombre, H * 1.12, H)
    if not long_: larg = larg * np.clip(H / .52, .30, 1)      # herbe rase : petites touffes
    e = 1.5 / 512; ua, ub = u0 + e, u0 + du - e; ua, ub = np.where(miroir, ub, ua), np.where(miroir, ua, ub); va = v0 + 11 / 512; vb = v0 + .25 - .003
    cx = np.cos(ang) * larg / 2; cy = np.sin(ang) * larg / 2
    # penché : un peu avec le vent, surtout en travers de la carte (l'herbe couvre le sol vue d'en haut)
    tr = r.normal(0, .30, n) * H; px = -np.sin(ang) * tr + r.uniform(.02, .16, n) * H; py = np.cos(ang) * tr
    ec = r.uniform(.96, 1.12, n)
    creux = r.uniform(0, .24, (2, n)) if long_ else np.zeros((2, n))      # bandes lointaines : bouts à des hauteurs différentes, pas de lignes parallèles
    P = np.zeros((n, 4, 3))
    for k, (s, h) in enumerate(((-1, 0), (1, 0), (1, 1), (-1, 1))):
        X = x + s * cx * (ec if h else 1) + h * px; Y = y + s * cy * (ec if h else 1) + h * py
        zb = altitude(x + s * cx, y + s * cy) - .05 - creux[0 if s < 0 else 1]
        P[:, k] = np.stack([X, zb + h * H, -Y], 1)
    UV = np.zeros((n, 4, 2)); UV[:, 0] = np.stack([ua, vb], 1); UV[:, 1] = np.stack([ub, vb], 1); UV[:, 2] = np.stack([ub, va], 1); UV[:, 3] = np.stack([ua, va], 1)
    if long_:      # bandes lointaines : teinte prise à chaque bout, pour des dégradés continus
        g_ = teintes(x - cx, y - cy, r, vb_, True)[0]; d_ = teintes(x + cx, y + cy, r, vb_, True)[0]; C = np.stack([g_ * .78, d_ * .78, d_, g_], 1)
    else: C = np.stack([bas, bas, haut, haut], 1)
    return P, UV, C, H, haut

blocs = []; tot = dict(C=0, B=0, S=0)
nx = int((X1 - X0) / BLOC); ny = int((Y1 - Y0) / BLOC)
for j in range(ny):
    for i in range(nx):
        cx = X0 + (i + .5) * BLOC; cy = Y0 + (j + .5) * BLOC
        if bord(cx, cy) > 25: continue
        r = np.random.default_rng(1000 + j * 100 + i); lots = []; DENS = densite(cx, cy)
        for cl in 'CBS':
            x, y = semer(cx, cy, DENS[cl], r); d = bord(x, y)
            garde = d < PENTE[cl]      # l'herbe descend dans la pente : pas de talus nu vu du bord
            garde &= r.random(len(x)) > .58 * lisse(2, 18, d)
            if nu: garde &= r.random(len(x)) > nu(x, y)           # terre nue
            ra = rase(x, y)
            if cl == 'S': garde &= ra < .4                        # pas de longue bande en travers d'une clairière
            x, y = x[garde], y[garde]
            if cl != 'S' and ra.max() > .3:                      # herbe rase : des touffes plus petites, mais plus serrées
                a, b = semer(cx, cy, DENS[cl] * SERRE[cl], r); k = (rase(a, b) > .45) & (r.random(len(a)) > nu(a, b) if nu else True); x, y = np.r_[x, a[k]], np.r_[y, b[k]]
            lots.append(cartes(x, y, cl, r) if len(x) else None); tot[cl] += len(x)
        n = [0 if l is None else len(l[0]) for l in lots]
        if sum(n) == 0: continue
        ref = np.array([cx, float(altitude(cx, cy)), -cy]); V = np.zeros(sum(n) * 4, dtype=[('w', 'u1', 8), ('t', '<i2', 2), ('c', '<u4'), ('p', '<i2', 3), ('_', '<i2')]); o = 0
        for k, l in enumerate(lots):
            if l is None: continue
            P, UV, C, H, _ = l; m = len(P); q = (P - ref) / ECH
            if np.abs(q).max() >= 1: print('hors bloc', np.abs(q).max()); q = np.clip(q, -.999, .999)
            W = np.zeros((m, 4, 8)); souple = np.clip(H / 1.0, .4, 1.15) * r.uniform(.75, 1.1, m)
            # os 0 : fixe ; 1-4 : vent aux 4 coins du bloc ; 5 : frémissement ; 6 : touffes C (et bandes S) ; 7 : touffes B
            bx = np.clip((P[:, 0, 0] + P[:, 1, 0]) / 2 - (cx - BLOC / 2), 0, BLOC) / BLOC; bz = np.clip((P[:, 0, 2] + P[:, 1, 2]) / 2 - (-cy - BLOC / 2), 0, BLOC) / BLOC
            bx = np.clip(bx + r.normal(0, .07, m), 0, 1); bz = np.clip(bz + r.normal(0, .07, m), 0, 1)
            vent = .24 * souple; fre = .08 * r.random(m); lod = np.clip((H + .20) / 2.6, 0, .52)     # le jeu multiplie : vent x 1, repli x -2,6 m (la touffe entière descend sous terre)
            for s in (2, 3):
                W[:, s, 1] = vent * (1 - bx) * (1 - bz); W[:, s, 2] = vent * bx * (1 - bz); W[:, s, 3] = vent * (1 - bx) * bz; W[:, s, 4] = vent * bx * bz
                W[:, s, 5] = fre
            W[:, :, 7 if k == 1 else 6] = lod[:, None]
            w = np.round(W * 128).astype(int); w[..., 0] = 128 - w[..., 1:].sum(-1); assert w.min() >= 0
            v = V[o:o + m * 4]; v['w'] = w.reshape(-1, 8); v['t'] = np.round(UV * 32767).astype(int).reshape(-1, 2)
            c = np.clip(np.round(C * 255), 0, 255).astype(np.uint32).reshape(-1, 3); v['c'] = 0xff000000 | c[:, 2] << 16 | c[:, 1] << 8 | c[:, 0]
            v['p'] = np.round(q * 32767).astype(int).reshape(-1, 3); o += m * 4
        blocs.append((ref, n, V.tobytes()))
with open(os.path.join(DATA, 'herbe.bin'), 'wb') as f:
    f.write(b'HER1' + struct.pack('<Iff', len(blocs), BLOC, ECH)); f.write(open(ATLAS, 'rb').read())
    for ref, n, v in blocs: f.write(struct.pack('<3f3HH', *ref, *n, 0) + b'\0' * 12); f.write(v)
print('herbe :', len(blocs), 'blocs, cartes', tot, 'total', sum(tot.values()), '%.1f Mo' % (os.path.getsize(os.path.join(DATA, 'herbe.bin')) / 1e6))

# --- sol
PAS = 2.0; PER = 3.2; xs = np.arange(X0, X1 + .01, PAS); ys = np.arange(Y1, Y0 - .01, -PAS); X, Y = np.meshgrid(xs, ys); H = altitude(X, Y)
h, b, L, B, S, D = teintes(X.ravel(), Y.ravel(), np.random.default_rng(1)); sh = X.shape
nz = normale(X, Y)[2]
c = (h * .80 * (1 - .30 * S[:, None]) * (.80 + .35 * L[:, None]))
c = c * (1 - lisse(2, 16, D))[:, None] + np.array([.44, .42, .36]) * lisse(2, 16, D)[:, None]      # pentes : buissons et herbe dans l'ombre
c = np.clip(np.round(c * 255), 0, 255).astype(np.uint32); lum = np.clip(np.round(L * 255), 0, 255).astype(np.uint32); col = (lum << 24 | c[:, 2] << 16 | c[:, 1] << 8 | c[:, 0]).astype('<u4').reshape(sh)      # transparence = part de soleil reçue (éclaire Patrick)
with open(os.path.join(DATA, 'terrain.bin'), 'wb') as f:
    f.write(b'TER1' + struct.pack('<II4f', len(xs), len(ys), X0, -Y1, PAS, PER)); f.write(b'\0' * 4); f.write(open(SOL, 'rb').read())
    f.write(H.astype('<f4').tobytes()); f.write(D.reshape(sh).astype('<f4').tobytes() if D.shape == sh else D.astype('<f4').tobytes()); f.write(col.tobytes())
print('sol :', len(xs), 'x', len(ys))
