"""Le lac et la grotte (missions 14 et 15, 26/12) : exécuté dans construire_monde.py après les packs, quand la carte est « passage ».
   Grotte : un tube irrégulier (parois, voûte) posé sur le terrain, éclairé par quelques lampes ; falaises autour des deux entrées et le long de la rive ; rochers. Les parois arrêtent les gens et les balles."""
sys_p = os.path.join(RACINE, 'outils')
if sys_p not in _sys.path: _sys.path.insert(0, sys_p)
import plan_passage as PP
MATERIAUX.append(('roche', PH + 'textures/terrain/mossy_rock/mossy_rock_Diffuse_1k.jpg', 'detail', 256, 3.2)); MAT_ID['roche'] = len(MATERIAUX); MAT_INFO['roche'] = MATERIAUX[-1]
assert len(MATERIAUX) <= NB_TEX_MAX
rnd_p = random.Random(1412); LAMPES = []                                      # (x, y, z) ; la flamme est faite par feu.c
ROCHE_N = (104, 96, 88)
def _pierre_tri(a, b, c, dedans=False, vers=None):
    """vers : point du côté d'où la face se voit"""
    a, b, c = (np.array(v, float) for v in (a, b, c)); n = np.cross(b - a, c - a); l = np.linalg.norm(n)
    if l < 1e-6: return
    if vers is not None and float(np.dot(n, np.array(vers) - (a + b + c) / 3)) < 0: b, c = c, b; n = -n
    n /= l; cols = []
    for p in (a, b, c):
        if dedans:                                                            # lampes : lumière chaude qui tombe avec la distance, reste sombre et froid ailleurs
            q = np.array([.46, .46, .48]) * (.8 + .35 * abs(n[1]))
            for L in LAMPES:
                v = np.array(L) - p; d = float(np.linalg.norm(v)); q = q + np.array([1.55, 1.02, .52]) * max(0, .35 + .65 * float(np.dot(n, v / max(d, .1)))) / (1 + (d / 3.4) ** 2)
            entree = max(0, 1 - min(np.linalg.norm(p[[0, 2]] - PP.GROTTE[0]), np.linalg.norm(p[[0, 2]] - PP.GROTTE[-1])) / 14); q = q + entree * np.array([.35, .40, .48])
            cols.append(abgr(tuple(min(255, int(v * k)) for v, k in zip(ROCHE_N, q)))); BRUTS.add(tuple(float(t) for t in p))
        else: k = 1 - .35 * max(0, min(1, 1 - (p[1] - sol(p[0], p[2])) / 1.6)); cols.append(abgr(eclaire(tuple(int(v * k * 1.12) for v in ROCHE_N), n)))
    objets.tri_uv((a, b, c), [uv_de(p, n, 3.2) for p in (a, b, c)], cols, 'roche')
def _pierre(a, b, c, d, dedans=False, vers=None): _pierre_tri(a, b, c, dedans, vers); _pierre_tri(a, c, d, dedans, vers)

# ================================================================ la grotte
pp_g = PP.GROTTE; pp_ng = len(pp_g)
def _repere(k):
    (ax, az), (bx, bz) = pp_g[max(0, k - 2)], pp_g[min(pp_ng - 1, k + 2)]; l = math.hypot(bx - ax, bz - az); return (bx - ax) / l, (bz - az) / l
def _haut(k): w = PP.demi_largeur(k); return 2.75 + .45 * math.sin(k * .53) + .30 * (w - 2)
for k in range(6, pp_ng, 21):                                                   # une lampe tous les 34 m, à gauche puis à droite
    dx, dz = _repere(k); s = 1 if (k // 21) % 2 else -1; w = PP.demi_largeur(k) - .28; x, z = pp_g[k][0] - dz * w * s, pp_g[k][1] + dx * w * s; y = sol(x, z) + 1.55; LAMPES.append((x, y, z))
pp_SEC = [(-1.0, -.7), (-1.10, .75), (-1.02, 1.75), (-.62, 2.0), (0, 2.0), (.62, 2.0), (1.02, 1.75), (1.10, .75), (1.0, -.7)]   # profil : côté, hauteur (2,0 = voûte)
def _anneau(k):
    dx, dz = _repere(k); w = PP.demi_largeur(k); h = _haut(k); R_ = random.Random(k * 131 + 7); x, z = pp_g[k]; out = []
    y0 = sol(x, z)
    for i, (c, v) in enumerate(pp_SEC):
        e = w * c * R_.uniform(.94, 1.10); y = y0 + (v if v < 1 else h * (.70 if v < 2 else (.95 if i in (3, 5) else 1.06)) * R_.uniform(.94, 1.07)); out.append(np.array((x - dz * e, y, z + dx * e)))
    return out
pp_A = [_anneau(k) for k in range(pp_ng)]
for k in range(pp_ng - 1):
    for i in range(len(pp_SEC) - 1): _pierre(pp_A[k][i], pp_A[k][i + 1], pp_A[k + 1][i + 1], pp_A[k + 1][i], True, ((pp_g[k][0] + pp_g[k + 1][0]) / 2, sol(*pp_g[k]) + 1.3, (pp_g[k][1] + pp_g[k + 1][1]) / 2))
for k in range(0, pp_ng - 2, 2):                                                # collisions : une boîte par côté tous les 3,2 m, épaisse de 1,6 m, derrière la paroi
    m = min(pp_ng - 1, k + 2); (ax, az), (bx, bz) = pp_g[k], pp_g[m]; l = math.hypot(bx - ax, bz - az); dx, dz = (bx - ax) / l, (bz - az) / l; w = (PP.demi_largeur(k) + PP.demi_largeur(m)) / 2 * .97 + .8
    for s in (1, -1): boites.append(((ax + bx) / 2 - dz * w * s, (az + bz) / 2 + dx * w * s, .8, l / 2 + .35, dz, dx, 3.4))
for k in range(4, pp_ng - 4):                                                   # stalactites, et pierres tombées contre les parois
    if rnd_p.random() < .42:
        dx, dz = _repere(k); e = rnd_p.uniform(-.7, .7) * PP.demi_largeur(k); x, z = pp_g[k][0] - dz * e, pp_g[k][1] + dx * e; h = sol(*pp_g[k]) + _haut(k) * .97; r, L = rnd_p.uniform(.10, .24), rnd_p.uniform(.25, .75); a0 = rnd_p.uniform(0, 6)
        q = [(x + r * math.cos(a0 + 2.094 * i), h + .1, z + r * math.sin(a0 + 2.094 * i)) for i in range(3)]
        for i in range(3): _pierre_tri(q[i], q[(i + 1) % 3], (x, h - L, z), True, (2 * q[i][0] + 2 * q[(i + 1) % 3][0] - 3 * x, h - L, 2 * q[i][2] + 2 * q[(i + 1) % 3][2] - 3 * z))
    if rnd_p.random() < .5:
        dx, dz = _repere(k); s = rnd_p.choice((-1, 1)); e = s * (PP.demi_largeur(k) - rnd_p.uniform(-.1, .25)); x, z = pp_g[k][0] - dz * e, pp_g[k][1] + dx * e; r = rnd_p.uniform(.2, .5); y = sol(x, z); a0 = rnd_p.uniform(0, 6)
        q = [(x + r * math.cos(a0 - 1.2566 * i), y - .1, z + r * math.sin(a0 - 1.2566 * i)) for i in range(5)]
        for i in range(5): _pierre_tri(q[i], q[(i + 1) % 5], (x + rnd_p.uniform(-.1, .1), y + r * rnd_p.uniform(.7, 1.2), z), True, (4 * q[i][0] - 3 * x, y + 6, 4 * q[i][2] - 3 * z))
for x, y, z in LAMPES: FEUX.append((x, y, z, .10, .30)); P_ = repere(x, z, 0, y); boite(objets, P_, -.07, .07, -.16, 0, -.07, .07, (90, 70, 40), mat=None)

# ================================================================ falaises : une bande de rochers à facettes, trois rangs, du pied jusqu'au terrain qui monte derrière
def falaise(pts, haut, cote, recul=2.4, col=True):
    """pts : ligne du pied ; cote : +1 si la colline est à gauche en avançant"""
    e = PP.pas_egal(pts, 2.6); n = len(e)
    if n < 2: return
    R_ = random.Random(int(pts[0][0] * 31 + pts[0][1] * 17)); G_ = []
    for k, (x, z) in enumerate(e):
        a, b = e[max(0, k - 1)], e[min(n - 1, k + 1)]; l = math.hypot(b[0] - a[0], b[1] - a[1]) or 1; nx, nz = -(b[1] - a[1]) / l * cote, (b[0] - a[0]) / l * cote; y = sol(x, z); h = haut * R_.uniform(.80, 1.18)
        G_.append([np.array((x + nx * r * R_.uniform(.6, 1.4) + nx * r0, y + v * h, z + nz * r * R_.uniform(.6, 1.4) + nz * r0)) for r, r0, v in ((.0, 0, -.12), (.35, .1, .28), (.5, .5, .62), (recul * .7, .6, 1.0), (recul * 1.6, 2.2, 1.12))])
    for k in range(n - 1):
        for i in range(4):
            f = G_[k][0]; _pierre(G_[k][i], G_[k][i + 1], G_[k + 1][i + 1], G_[k + 1][i], vers=(f[0] + (f[0] - G_[k][4][0]) * 6, f[1] + 9, f[2] + (f[2] - G_[k][4][2]) * 6))
        if col:
            (ax, az), (bx, bz) = e[k], e[k + 1]; l = math.hypot(bx - ax, bz - az); dx, dz = (bx - ax) / l, (bz - az) / l; nx, nz = -dz * cote, dx * cote; boites.append(((ax + bx) / 2 + nx * 1.0, (az + bz) / 2 + nz * 1.0, 1.0, l / 2 + .5, dz, dx, 5.0))
def _portail(k, sens):                                                        # l'arche de l'entrée : du bord du tube jusqu'à la falaise
    dx, dz = _repere(k); dx *= sens; dz *= sens; A = pp_A[k]; y0 = sol(*pp_g[k]); out = []
    for i, p in enumerate(A):
        t = -1 + 2 * i / (len(A) - 1); e = t * 7.5 * (1 if sens > 0 else -1); h = -.5 if i in (0, len(A) - 1) else 7.2 - 2.6 * abs(t) ** 2
        out.append(np.array((pp_g[k][0] - dz * e - dx * .9, y0 + h, pp_g[k][1] + dx * e - dz * .9)))
    for i in range(len(A) - 1):
        q = (A[i], out[i], out[i + 1], A[i + 1]); m = [(p_ + r_) / 2 for p_, r_ in zip(A, out)]; j = lambda p_, s_: p_ + np.array((dx, 0, dz)) * -.35 * math.sin(s_ * 2.7 + 1)
        for u, v in ((A, m), (m, out)): _pierre(j(u[i], i), j(v[i], i + 3), j(v[i + 1], i + 4), j(u[i + 1], i + 1), vers=(pp_g[k][0] - dx * 40, y0 + 4, pp_g[k][1] - dz * 40))
_portail(0, 1); _portail(pp_ng - 1, -1)
pp_zf = lambda x: PP.FALAISE + 1.4 * math.sin(x / 9.0) + .8 * math.sin(x / 4.1)
pp_sud = lambda a, b: [(x, pp_zf(x) if abs(x - 60) > 12 else PP.FALAISE + 1.0) for x in np.arange(a, b, 2.0)]
falaise(pp_sud(-157, 54), 5.6, -1); falaise(pp_sud(66, 158), 5.6, -1)             # la colline est au nord (z plus petit)
pp_s = PP.SENTIER; pp_nx = lambda k: (lambda a, b: ((b[1] - a[1]) / (math.hypot(b[0] - a[0], b[1] - a[1])), -(b[0] - a[0]) / (math.hypot(b[0] - a[0], b[1] - a[1]))))(pp_s[max(0, k - 1)], pp_s[min(len(pp_s) - 1, k + 1)])
pp_est = [(pp_s[k][0] - pp_nx(k)[0] * 10, pp_s[k][1] - pp_nx(k)[1] * 10) for k in range(6, len(pp_s))]
falaise([(-128.5, -101.5), (-131, -96)] + [p for p in pp_est if p[1] > -95], 5.0, 1)
falaise([(-157, -121), (-146, -123), (-134, -120), (-128.5, -114.5)], 5.0, -1)
falaise([(x, -33 + math.sin(x)) for x in np.arange(-157, -126, 2.0)], 5.0, 1)
# ================================================================ rochers sur la rive et les îles : couverts pour le combat
def rocher(x, z, r, h, colli=True):
    y = sol(x, z); a0 = rnd_p.uniform(0, 6); n = 6; b = [np.array((x + r * rnd_p.uniform(.85, 1.15) * math.cos(a0 - 6.2832 * i / n), y - .4, z + r * rnd_p.uniform(.85, 1.15) * math.sin(a0 - 6.2832 * i / n))) for i in range(n)]
    m = [np.array((x + (p[0] - x) * rnd_p.uniform(.75, .98), y + h * rnd_p.uniform(.5, .75), z + (p[2] - z) * rnd_p.uniform(.75, .98))) for p in b]; s = np.array((x + rnd_p.uniform(-.2, .2) * r, y + h, z + rnd_p.uniform(-.2, .2) * r))
    for i in range(n): j = (i + 1) % n; v_ = (b[i][0] * 5 - 4 * x, y + 1, b[i][2] * 5 - 4 * z); _pierre(b[i], b[j], m[j], m[i], vers=v_); _pierre_tri(m[i], m[j], s, vers=(x, y + 50, z))
    if colli: cercles.append((x, z, r * .9)) if h > 2 else boites.append((x, z, r * .72, r * .72, 1.0, 0.0, h * .8))
    emprises.append((x, z, r + .5))
for x, z, r, h in [(-24, 4, 1.3, 1.3), (-38, -6, 1.6, 1.5), (-52, 8, 1.2, 1.2), (-66, -4, 1.7, 1.5), (-84, 7, 1.4, 1.3), (-98, -5, 1.6, 1.4), (-112, 9, 1.2, 1.2), (96, 2, 1.5, 1.3), (110, 4, 1.6, 1.4), (88, 12, 1.2, 1.2), (74, -4, 1.4, 1.3), (118, 15, 1.4, 1.3), (52, -4, 1.4, 1.3), (68, 6, 1.3, 1.2),
                   (-134, -100, 1.3, 1.2), (-150, -96, 1.5, 1.4), (-139, -84, 1.2, 1.2), (-149, -76, 1.4, 1.3), (-133, -66, 1.3, 1.2)]: rocher(x, z, r, h)
for x, z, r in PP.ILES:
    for k in range(4): a = k * 1.7 + x; rocher(x + r * .62 * math.cos(a), z + r * .62 * math.sin(a), rnd_p.uniform(.8, 1.5), rnd_p.uniform(.8, 1.5))
print('passage : %d lampes, %d boîtes de paroi et de falaise' % (len(LAMPES), len(boites)))
