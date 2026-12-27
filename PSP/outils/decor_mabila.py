"""Mabila d'après l'image « Forêt de Mabila » de dev (27/12) : ruisseau encaissé, pont de bois sur la route, mirador et palissade à l'entrée du village, grands arbres.
   Exécuté deux fois : dans construire_monde.py juste après la lecture du terrain (creuser le lit : hauteurs du sol seulement, la bande de la route garde les siennes),
   puis par decor_village2.py (dessins). Aucune collision ajoutée ni déplacée ; l'eau arrive au genou."""
RUISSEAU = [(-175, 16), (-160, 14), (-130, 8), (-100, -4), (-80, -6), (-62, -18), (-49, -26), (-36, -34), (-20, -50), (8, -62), (40, -70), (75, -76), (112, -70), (140, -62), (160, -60), (175, -60)]
NIVEAU_EAU = [4.7, 4.7, 4.7, 4.65, 4.6, 4.55, 4.5, 4.45, 4.1, 3.7, 3.0, 2.6, 1.3, 1.2, 1.15, 1.1]
def _lisser(P, n=8):
    """courbe qui passe par les points (Catmull-Rom)"""
    P = np.array(P, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); S = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        for k in range(n): t = k / n; S.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(S + [Q[-2]])
_r = _lisser([(x, z, w) for (x, z), w in zip(RUISSEAU, NIVEAU_EAU)]); _r[:, 2] = np.minimum.accumulate(_r[:, 2]); _d = np.hypot(*np.diff(_r[:, :2], axis=0).T); _s = np.concatenate([[0], np.cumsum(_d)]); _t = np.arange(0, _s[-1], 1.5)
RIV = np.stack([np.interp(_t, _s, _r[:, k]) for k in range(3)], 1)              # x, z, niveau de l'eau, tous les 1,5 m
RIV_L = 2.9 + .8 * np.sin(_t * .11) + .5 * np.sin(_t * .29 + 1)                 # demi-largeur de l'eau
ROUTE_M = [(x - CX, z - CZ) for x, z in plan['route']['points']]
def _pres_segment(x, z, a, b): ab_ = np.subtract(b, a); t = np.clip(((x - a[0]) * ab_[0] + (z - a[1]) * ab_[1]) / (ab_ @ ab_), 0, 1); return np.hypot(x - a[0] - ab_[0] * t, z - a[1] - ab_[1] * t)
def _route_d(x, z): return np.minimum(_pres_segment(x, z, ROUTE_M[0], ROUTE_M[1]), _pres_segment(x, z, ROUTE_M[1], ROUTE_M[2]))
def creuser(H):
    g = np.arange(N) * PAS + X0; xx, zz = np.meshgrid(g, g); d = np.full(H.shape, 1e9); w = np.zeros(H.shape); l = np.ones(H.shape)
    for (x, z, e), r in zip(RIV, RIV_L): q = np.hypot(xx - x, zz - z); m = q < d; d[m] = q[m]; w[m] = e; l[m] = r
    fond = w - .45 - .25 * np.clip(1 - d / l, 0, 1); berge = np.clip(H - fond, 0, 9); t = np.clip((d - l) / (1.6 + berge * 1.15), 0, 1); t = t * t * (3 - 2 * t); creuse = np.where(d < l + 14, np.minimum(H, fond + berge * t), H)
    k = np.clip((_route_d(xx, zz) - 3.0) / 1.2, 0, 1); return (H * (1 - k) + creuse * k).astype(np.float32), d - l

def roc_mousse(g, x, z, r, h, R, enf=.3, loin=True):
    """rocher moussu : boule cabossée, plus claire dessus"""
    y0 = sol(x, z) - enf * h; anc = g.lod; a0 = R.uniform(0, 6.28); al = R.uniform(.75, 1.3)
    for lod, nu, el in ((1, 8, (0, .30, .72, 1)), (2, 5, (0, .6, 1))) if loin else ((1, 6, (0, .55, 1)),):
        g.lod = lod; RR = random.Random(int(x * 77 + z * 13)); P_ = []
        for e in el: q = math.sqrt(max(0, 1 - e ** 2.3)); P_.append([np.array([x + math.cos(a0 + k * 6.283 / nu) * r * al * q * (1 + RR.uniform(-.16, .16)), y0 + h * (1 + enf) * e * (1 + RR.uniform(-.08, .08)), z + math.sin(a0 + k * 6.283 / nu) * r / al * q * (1 + RR.uniform(-.16, .16))]) for k in range(nu)])
        for i in range(len(el) - 1):
            for k in range(nu):
                a, b, c, d = P_[i][(k + 1) % nu], P_[i][k], P_[i + 1][k], P_[i + 1][(k + 1) % nu]
                for t in ((a, b, c), (a, c, d)):
                    n = np.cross(t[1] - t[0], t[2] - t[0]); l = np.linalg.norm(n)
                    if l < 1e-6: continue
                    n = n / l; cc = [_coul(tuple(v * (.62 + .5 * min(1, max(0, (p[1] - y0 - enf * h) / h))) for v in (214, 208, 196)), .55 * n + .45 * (p - (x, y0, z)) / max(.01, np.linalg.norm(p - (x, y0, z)))) for p in t]; g.tri_uv(t, [((p[0] + p[2] * .5) / 2.2, (p[1] + p[2] * .4) / 2.2) for p in t], cc, 'roche')
    g.lod = anc
def hibiscus(g, x, z, s, R):
    y = sol(x, z); anc = g.lod; g.lod = 0
    for k in range(3): a = R.uniform(0, 6.28); bouquet(g, (x + math.cos(a) * .22 * s, y + (.52 + .2 * k) * s, z + math.sin(a) * .22 * s), (1.25 * s, 1.15 * s), 'jacaranda2', (math.cos(a), .35, math.sin(a)), 1.0, (255, 252, 246), 0)
    g.lod = anc
def pont(g, R):
    """tablier de planches posé sur la bande de la route (hauteur du sol inchangée), poutres, pieux et garde-corps de rondins"""
    A, B = np.array(ROUTE_M[0]), np.array(ROUTE_M[1]); u = (B - A) / np.linalg.norm(B - A); v = np.array([-u[1], u[0]]); L = np.linalg.norm(B - A)
    s = min(np.arange(0, L, .25), key=lambda t: np.min(np.hypot(RIV[:, 0] - (A + u * t)[0], RIV[:, 1] - (A + u * t)[1]))); C = A + u * s; eau = float(RIV[np.argmin(np.hypot(RIV[:, 0] - C[0], RIV[:, 1] - C[1])), 2]); D = 7.5; W = 4.05; bois = (206, 176, 142)
    def h(t): return max(sol(*(C + u * t + v * q)) for q in (-2.6, -1.2, 0, 1.2, 2.6)) + .07
    ts = np.linspace(-D, D, 13); hs = [h(t) for t in ts]; H_ = lambda t: float(np.interp(t, ts, hs)); P = lambda t, q, y: (C[0] + u[0] * t + v[0] * q, y, C[1] + u[1] * t + v[1] * q); x0, y0, x1, y1 = uvc('divers', 'planches'); anc = g.lod
    for i in range(12):                                                         # planches en travers
        for q0, q1 in ((-W, 0), (0, W)):
            q_ = [P(ts[i], q0, hs[i]), P(ts[i], q1, hs[i]), P(ts[i + 1], q1, hs[i + 1]), P(ts[i + 1], q0, hs[i + 1])]; k = R.uniform(.88, 1.08); g.lod = 0
            n = np.cross(np.subtract(q_[1], q_[0]), np.subtract(q_[2], q_[0])); q_ = q_ if n[1] > 0 else q_[::-1]; q_ = q_[1:] + q_[:1]; carre(g, q_, 'divers', (x0, y0, x1, y1) if R.random() < .5 else (x1, y0, x0, y1), tuple(int(c * k) for c in (252, 236, 214)))
    for sg in (-1, 1):
        for i in range(12):                                                     # poutre de rive, ombre sous le tablier
            a, b = ts[i], ts[i + 1]; g.lod = 0; F = lambda t, y, e: P(t, sg * (W + e), y); q_ = [F(a, H_(a) - .42, 0), F(b, H_(b) - .42, 0), F(b, H_(b), 0), F(a, H_(a), 0)]; q_ = q_ if sg > 0 else [q_[1], q_[0], q_[3], q_[2]]; carre(g, q_[::-1] if np.dot(np.cross(np.subtract(q_[1], q_[0]), np.subtract(q_[2], q_[0]))[[0, 2]], v * sg) < 0 else q_, 'divers', uvc('divers', 'poteau'), (190, 164, 138), True)
            y_ = [min(sol(*(C + u * t + v * sg * (W + .5))), H_(t) - .4) - .2 for t in (a, b)]; g.quad(F(a, y_[0], -.35), F(b, y_[1], -.35), F(b, H_(b) - .3, -.35), F(a, H_(a) - .3, -.35), (30, 26, 22), True, mat=None)
        for t in np.linspace(-D + 1.6, D - 1.6, 5):                              # pieux et croix de Saint-André
            pied = C + u * t + v * sg * (W + .15); tige(g, P(t, sg * (W + .15), sol(*pied) - .5), P(t, sg * (W + .15), H_(t) + 1.12), .13, .11, 6, 'ecorce', bois)
        pq = [np.array(P(t, sg * (W + .15), 0)) for t in np.linspace(-D - .6, D + .6, 9)]
        for t in np.linspace(-D - .6, D + .6, 9): tige(g, P(t, sg * (W - .02), H_(t) - .3), P(t, sg * (W - .02), H_(t) + 1.08), .075, .065, 5, 'ecorce', bois)
        for y_ in (.52, 1.0):
            for t0, t1 in zip(np.linspace(-D - .8, D + .4, 5)[:-1], np.linspace(-D - .8, D + .4, 5)[1:]): tige(g, P(t0, sg * (W - .02), H_(t0) + y_ + R.uniform(-.03, .03)), P(t1 + .3, sg * (W - .02), H_(t1) + y_ + R.uniform(-.03, .03)), .06, .055, 5, 'ecorce', bois)
        for t in (-D + .5, -D + 2.2, D - 2.2, D - .5, -1.5, 1.2): c = C + u * t + v * sg * (W + R.uniform(1.0, 2.0)); roc_mousse(g, *c, R.uniform(.55, 1.0), R.uniform(.5, .9), R)
    g.lod = anc; return C, u, v
def palissade(g, a, b, R):
    """piquets verticaux taillés en pointe, deux lisses ; de loin : un panneau de planches"""
    L = math.dist(a, b); anc = g.lod; g.lod = 1; d = np.subtract(b, a) / L; t = 0; c0 = (200, 172, 138)
    while t < L:
        x, z = np.add(a, d * t); y = sol(x, z); h = R.uniform(1.55, 1.95); r = R.uniform(.055, .08); c = tuple(int(v * R.uniform(.8, 1.1)) for v in c0); tige(g, (x, y - .2, z), (x + R.uniform(-.04, .04), y + h, z + R.uniform(-.04, .04)), r, r * .45, 3, 'ecorce', c); t += R.uniform(.17, .24)
    n = max(1, int(L / 2.5))
    for k in range(n):
        p, q = np.add(a, d * L * k / n), np.add(a, d * L * (k + 1) / n); yp, yq = sol(*p), sol(*q); g.lod = 1
        for h in (.5, 1.25): tige(g, (p[0], yp + h, p[1]), (q[0], yq + h, q[1]), .05, .05, 3, 'ecorce', c0)
        g.lod = 2; carre(g, [(p[0], yp, p[1]), (q[0], yq, q[1]), (q[0], yq + 1.7, q[1]), (p[0], yp + 1.7, p[1])], 'divers', uvc('divers', 'planches'), (190, 160, 128), True)
    g.lod = anc
def decor_ruisseau():
    g = objets; R = random.Random(63); anc = g.lod; g.lod = 0; n = len(RIV); pente = -np.gradient(RIV[:, 2], 1.5)
    dehors = lambda x, z: max(abs(x), abs(z)) > -X0 - .3
    T_ = np.gradient(RIV[:, :2], axis=0); T_ /= np.linalg.norm(T_, axis=1)[:, None]; NO = np.stack([-T_[:, 1], T_[:, 0]], 1); S = 4
    for i in range(0, n - S, S):                                                # eau : bandes de 6 m, courant vers l'aval
        a, b = RIV[i], RIV[i + S]
        if dehors(a[0], a[1]) or dehors(b[0], b[1]): continue
        vif = pente[i:i + S].mean() > .022 or min(np.hypot(a[0] + 49, a[1] + 26), np.hypot(b[0] + 49, b[1] + 26)) < 3; u0, u1 = (.52, .98) if vif else (.02, .48); la, lb = RIV_L[i] + .8, RIV_L[i + S] + .8; ea, eb = (a[2], b[2])
        for k in range(2):
            q0, q1 = (-1, 0) if k == 0 else (0, 1); m0, m1 = u0 + (u1 - u0) * (q0 + 1) / 2, u0 + (u1 - u0) * (q1 + 1) / 2; pt = lambda p, no, l, q, e: np.array([p[0] + no[0] * l * q, e + (.05 if q == 0 else 0), p[1] + no[1] * l * q])
            Q = [(pt(a, NO[i], la, q0, ea), (m0, 0)), (pt(b, NO[i + S], lb, q0, eb), (m0, 1)), (pt(b, NO[i + S], lb, q1, eb), (m1, 1)), (pt(a, NO[i], la, q1, ea), (m1, 0))]
            if np.cross(Q[1][0] - Q[0][0], Q[2][0] - Q[0][0])[1] < 0: Q = Q[::-1]
            c = _coul((226, 232, 232), np.array([0, 1.0, 0]))
            for t in ((0, 1, 2), (0, 2, 3)): g.tri_uv([Q[j][0] for j in t], [Q[j][1] for j in t], [c] * 3, 'eau')
    nb = 0
    for i in range(0, n, 1):                                                    # rochers dans l'eau et sur les berges, plantes
        x, z = RIV[i, :2]; no = NO[i]; l = RIV_L[i]
        if max(abs(x), abs(z)) > DEMI - 6: continue
        rd = float(_route_d(x, z)); pres = math.hypot(x + 49, z + 26) < 45
        for sg in (-1, 1):
            if R.random() < (.62 if pres else .30): q = sg * (l + R.uniform(-.7, 1.6)); c = (x + no[0] * q, z + no[1] * q); _route_d(*c) > 5.2 and roc_mousse(g, *c, R.uniform(.35, 1.15), R.uniform(.30, .75), R); nb += 1
            if R.random() < .22: q = sg * R.uniform(0, l * .8); c = (x + no[0] * q, z + no[1] * q); _route_d(*c) > 5.2 and roc_mousse(g, *c, R.uniform(.4, .9), R.uniform(.55, .95), R, .1); nb += 1
            for _ in range(3 if pres else 2):
                q = sg * (l + R.uniform(1.0, 5.5)); c = (x + no[0] * q, z + no[1] * q); k = R.random()
                if _route_d(*c) < 5 or not permis(*c, .3, False): continue
                if k < .30: touffe2(g, *c, R.uniform(.5, .9), R.uniform(.9, 1.5), 'fougere', R, 1, planche='arbres')
                elif k < .72: touffe2(g, *c, R.uniform(.6, 1.2), R.uniform(.5, .9), 'haute' if k < .55 else 'herbe', R, 1)
                elif k < .82: s = R.uniform(1.3, 2.2); g.lod = 0; bouquet(g, (c[0], sol(*c) + s * .36, c[1]), (s * 1.5, s), 'haie', (R.uniform(-1, 1), .4, R.uniform(-1, 1)), .82, (236, 244, 214)); g.lod = 0
                elif k < .87 and pres: hibiscus(g, *c, R.uniform(.8, 1.2), R)
    C, u, v = pont(g, R); g.lod = 0
    # entrée du village : mirador à droite du pont, palissade, drapeau ; gros rocher moussu, hibiscus et bananiers à gauche avant le pont
    M = C + u * 12.5 + v * 9.0 if permis(*(C + u * 12.5 + v * 9.0), 2, False) else C + u * 12.5 - v * 9.0; sg = 1 if np.dot(M - C, v) > 0 else -1; print('pont', C, 'mirador', M, 'côté', sg)
    nb_b = len(boites); mirador(g, M[0], M[1], math.degrees(math.atan2(-u[0], -u[1])), sol(*M)); del boites[nb_b:]; g.lod = 0; pts = [C + u * 10.2 + v * sg * q for q in (5.2, 7.2)] , [C + u * 10.4 + v * sg * q for q in (11.2, 23)]
    for a, b in pts: palissade(g, a, b, R)
    a = C + u * 10.2 - v * sg * 5.4; palissade(g, a, a - v * sg * 9 + u * 1.5, R); g.lod = 0
    h_ = np.array([M[0] + v[0] * 1.5, sol(*M) + 7.9, M[1] + v[1] * 1.5]); tige(g, h_ - (0, 1.6, 0), h_ + (0, 2.0, 0), .04, .03, 4, None, (180, 176, 168)); uv = uvc('panneaux', 'drapeau')
    for k in range(3): w = [math.sin(t * 5) * .12 for t in (k / 3, (k + 1) / 3)]; e = lambda q, j, y: h_ + np.array([v[0] * .62 * q * sg + u[0] * w[j], y, v[1] * .62 * q * sg + u[1] * w[j]]); carre(g, [e(k, 0, .75), e(k + 1, 1, .72), e(k + 1, 1, 1.95), e(k, 0, 1.98)], 'panneaux', (uv[0] + (uv[2] - uv[0]) * k / 3, uv[1], uv[0] + (uv[2] - uv[0]) * (k + 1) / 3, uv[3]), (255, 255, 255), True)
    for s2, t0 in ((-sg, -15), (sg, -13), (-sg, 14)):
        c = C + u * t0 + v * s2 * 7.2; roc_mousse(g, *c, 1.9, 1.7, R, .25); roc_mousse(g, *(c + u * 2.1 + v * s2 * .5), .8, .6, R)
        for k in range(4): q = c + u * R.uniform(-2.2, 2.6) - v * s2 * R.uniform(1.4, 2.3); permis(*q, .3, False) and (hibiscus(g, *q, R.uniform(.8, 1.15), R) if k % 2 == 0 else touffe2(g, *q, .6, 1.1, 'fougere', R, 1, planche='arbres'))
        g.lod = 0; q = c + v * s2 * 2.6; bananier2(g, q[0], sol(*q), q[1], 1.25, R)
    g.lod = anc; print('ruisseau : %d rochers' % nb)
