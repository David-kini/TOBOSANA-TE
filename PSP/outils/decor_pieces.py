"""Pièces communes aux villes avancées (27/12) : outils de dessin, arbres, étals, sacs, mirador, camion garé. Exécuté par decor_goma2.py et decor_kivunda2.py, avec leurs propres listes de textures."""
def uvc(pl, n, m=.8):
    x0, y0, x1, y1 = PLANCHES[pl][n]; t = 256 if pl == 'fer' else 512; return (x0 + m) / t, (y0 + m) / t, (x1 - m) / t, (y1 - m) / t
def carre(g, q, mat, uv, c=(255, 255, 255), rv=False, k4=None):
    """quadrilatère (bas gauche, bas droite, haut droite, haut gauche vus de face) ; uv = (u0, v haut, u1, v bas) ; k4 : clarté par coin"""
    q = [np.asarray(p, float) for p in q]; n = np.cross(q[1] - q[0], q[2] - q[0]); l = np.linalg.norm(n)
    if l < 1e-9: return
    n /= l; u0, v0, u1, v1 = uv; U = [(u0, v1), (u1, v1), (u1, v0), (u0, v0)]; e = eclaire(c, n); K = [abgr(tuple(min(255, int(v * k)) for v in e)) for k in (k4 or (1, 1, 1, 1))]
    for t in ((0, 1, 2), (0, 2, 3)): g.tri_uv([q[i] for i in t], [U[i] for i in t], [K[i] for i in t], mat)
    if rv: carre(g, [q[1], q[0], q[3], q[2]], mat, (u1, v0, u0, v1), c, False, [k4[i] for i in (1, 0, 3, 2)] if k4 else None)
def pav(g, P, x0, x1, y0, y1, z0, z1, mat, uv=None, c=(255, 255, 255), faces='avdgh', rep=None):
    """pavé ; uv : case (planche, nom) étirée sur chaque face, ou rep : mètres par répétition"""
    F = {'v': ((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)), 'a': ((x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)), 'd': ((x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)), 'g': ((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)), 'h': ((x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)), 'b': ((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1))}
    for f in faces:
        q = F[f]; w = math.dist(q[0], q[1]); h = math.dist(q[1], q[2]); carre(g, [P(*p) for p in q], mat, uvc(*uv) if uv else (0, 0, w / rep, h / rep), c)
def tige(g, a, b, r0, r1, n, mat, c, uvm=1.0, bout=False):
    """tube conique de a à b (repère du monde)"""
    a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.linalg.norm(d); d /= L; u = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)); u /= np.linalg.norm(u); v = np.cross(d, u)
    pts = [(math.cos(t) * u + math.sin(t) * v) for t in np.arange(n) * 2 * math.pi / n]
    for k in range(n):
        p, q = pts[k], pts[(k + 1) % n]; Q = [a + p * r0, a + q * r0, b + q * r1, b + p * r1]; m = (p + q) / 2
        if np.dot(np.cross(Q[1] - Q[0], Q[2] - Q[0]), m) < 0: Q = [Q[1], Q[0], Q[3], Q[2]]
        if mat is None: g.quad(*Q, c, mat=None)
        else: carre(g, Q, mat, (k / n * uvm, 0, (k + 1) / n * uvm, L * uvm / 1.5), c)
def colle(x, z, l, L, nom, a=0.0, y=.045, c=(255, 255, 255), lods=(1,), pas_=3.2):
    """marque peinte ou tache posée au sol ; L le long de l'axe a (degrés, 0 = vers +z)"""
    th = math.radians(a); cs, sn = math.cos(th), math.sin(th); u0, v0, u1, v1 = uvc('marquages', nom); n = max(1, int(math.ceil(L / pas_))); anc = objets.lod
    for objets.lod in lods:
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n; q = []
            for s, t in ((-.5, t1), (.5, t1), (.5, t0), (-.5, t0)): dx, dz = s * l, (t - .5) * L; q.append((x + dx * cs + dz * sn, y, z - dx * sn + dz * cs))
            carre(objets, q, 'marquages', (u0, v0 + (v1 - v0) * t0, u1, v0 + (v1 - v0) * t1), c)
    objets.lod = anc
def boite_col(x, z, hx, hz, yaw=0.0, h=2.0): th = math.radians(yaw); boites.append((x, z, hx, hz, math.cos(th), math.sin(th), h)); emprises.append((x, z, math.hypot(hx, hz)))
def porte_fen(g, F, nom, u0, u1, y0, y1):
    """ouverture en creux : cadre de béton en relief autour de l'image"""
    anc = g.lod; ouverture(g, F, nom, u0, u1, y0, y1, .03); g.lod = 1; b = (196, 188, 172); e = .10
    for a in ((u0 - e, u0, y0, y1 + e), (u1, u1 + e, y0, y1 + e), (u0, u1, y1, y1 + e)): bloc(g, F, *a, 0, .09, b, dessous=True)
    if y0 > .2: bloc(g, F, u0 - .16, u1 + .16, y0 - .09, y0, 0, .17, b)
    g.lod = anc
def toit2(g, P, w, d, h, hf, mat, deb=.55, pignon=None):
    """deux pans de tôle à rives débordantes, planche de rive, chevrons visibles dessous"""
    x0, x1 = -w / 2 - deb * .7, w / 2 + deb * .7; zb = d / 2 + deb; yb = h - deb * hf / (d / 2); L = math.hypot(zb, hf + deb * hf / (d / 2)); R_ = 2.6
    for s in (-1, 1): a, b = (x0, x1) if s > 0 else (x1, x0); q = [P(a, yb, s * zb), P(b, yb, s * zb), P(b, h + hf, 0), P(a, h + hf, 0)]; carre(g, q, mat, (0, 0, (x1 - x0) / R_, L / R_), (246, 244, 238)); carre(g, [q[1], q[0], q[3], q[2]], 'bois', (0, 0, (x1 - x0) / 1.8, L / 1.8), (120, 108, 96)); anc = g.lod; g.lod = 1; carre(g, [P(a, yb - .13, s * zb), P(b, yb - .13, s * zb), P(b, yb + .02, s * zb), P(a, yb + .02, s * zb)], 'bois', (0, 0, 2, .08), (200, 190, 180)); g.lod = anc
    if pignon:
        mt, c, rep = pignon
        for s in (-1, 1):
            t = [P(s * w / 2, h, s * d / 2), P(s * w / 2, h, -s * d / 2), P(s * w / 2, h + hf, 0)]; n = np.cross(np.subtract(t[1], t[0]), np.subtract(t[2], t[0])); n = n / np.linalg.norm(n); k = abgr(eclaire(c, n)); g.tri_uv(t, [(0, 0), (d / rep, 0), (d / 2 / rep, -hf / rep)], (k,) * 3, mt)
VERTS = [(236, 244, 214), (214, 232, 196), (250, 248, 206), (226, 238, 200)]
def bouquet(g, c, t, nom, n_, k, col, r=None):
    """carte de feuillage centrée en c, de taille t, tournée vers n_ (vue des deux côtés) ; plus claire en haut"""
    n_ = np.array(n_, float); n_ /= np.linalg.norm(n_); u = np.cross((0, 1, 0), n_); u = u / np.linalg.norm(u) if np.linalg.norm(u) > .05 else np.array([1.0, 0, 0]); v = np.cross(n_, u); a = r or 0; u, v = u * math.cos(a) + v * math.sin(a), v * math.cos(a) - u * math.sin(a); tx, ty = t if isinstance(t, tuple) else (t, t); c = np.array(c, float); x0, y0, x1, y1 = uvc('arbres', nom, 1.5)
    q = [c - u * tx / 2 - v * ty / 2, c + u * tx / 2 - v * ty / 2, c + u * tx / 2 + v * ty / 2, c - u * tx / 2 + v * ty / 2]; cc = [abgr(tuple(min(255, int(w_ * k * (.62 + .46 * min(1, max(0, .5 + (p[1] - c[1]) / max(.1, ty)))))) for w_ in col)) for p in q]; g.carte(q, cc, 'arbres', ((x0, y1), (x1, y1), (x1, y0), (x0, y0)))
def feuillu2(g, x, y, z, s, R, large=1.0):
    H = R.uniform(2.3, 3.1) * s; rr = 2.5 * s * large; hh = 1.9 * s; col = R.choice(VERTS); cy = y + H + hh * .75; anc = g.lod; a0 = R.uniform(0, 6.28); top = np.array([x + R.uniform(-.2, .2), y + H, z + R.uniform(-.2, .2)]); br = (132, 116, 98); nom = R.choice(['touffe_a', 'touffe_b', 'touffe_a'])
    g.lod = 1; tige(g, (x, y - .2, z), (x * .6 + top[0] * .4, y + H * .4, z * .6 + top[2] * .4), .26 * s, .17 * s, 6, 'ecorce', br); tige(g, (x * .6 + top[0] * .4, y + H * .4, z * .6 + top[2] * .4), top, .17 * s, .13 * s, 6, 'ecorce', br)
    for k in range(4): a = a0 + k * 1.57 + R.uniform(-.3, .3); tige(g, top, (x + math.cos(a) * rr * .55, cy + R.uniform(-.2, .5) * s, z + math.sin(a) * rr * .55), .10 * s, .04 * s, 4, 'ecorce', br)
    nb = 18; lobes = [(R.uniform(0, 6.28), R.uniform(.12, .34)) for _ in range(3)]; b0 = R.uniform(.9, 1.1)
    for k in range(nb):                                                        # enveloppe : bouquets tournés vers l'extérieur
        e = 1 - 2 * (k + .5) / nb; e = e * .82 + .18; a = a0 + k * 2.39996; q = math.sqrt(max(0, 1 - e * e)); d_ = np.array([math.cos(a) * q, e, math.sin(a) * q]); c = np.array([x + d_[0] * rr * .62, cy + d_[1] * hh * .62, z + d_[2] * rr * .62]); lum = .62 + .40 * max(0, float(d_ @ SOLEIL)) + .10 * e; f_ = b0 * (.80 + sum(h_ * max(0, math.cos(a - w_)) ** 2 for w_, h_ in lobes)) * R.uniform(.88, 1.12); c = np.array([x, cy, z]) + (c - np.array([x, cy, z])) * np.array([f_, .75 + .3 * f_, f_])
        bouquet(g, c, (rr * R.uniform(.95, 1.15), hh * R.uniform(1.05, 1.3)), nom, d_ * (1, .55, 1) + (R.uniform(-.25, .25), 0, R.uniform(-.25, .25)), lum, col, R.uniform(-.5, .5))
    g.lod = 2; tige(g, (x, y - .2, z), (x, cy, z), .24 * s, .12 * s, 3, 'ecorce', br)
    for k in range(3): a = a0 + k * 1.047; bouquet(g, (x, cy, z), (rr * 2.15, hh * 2.1), nom, (math.cos(a), 0, math.sin(a)), .92, col)
    bouquet(g, (x, cy + .1, z), (rr * 2, rr * 2), nom, (.05, 1, .05), 1.0, col); g.lod = anc
def palmier2(g, x, y, z, s, R):
    H = R.uniform(5.6, 7.4) * s; px, pz = R.uniform(-.5, .5) * s, R.uniform(-.5, .5) * s; anc = g.lod; pt = lambda t: np.array([x + px * t * t, y - .2 + (H + .2) * t, z + pz * t * t]); n = 5; br = (150, 134, 112)
    for lod, nt, ns in ((1, 5, 7), (2, 1, 3)):
        g.lod = lod
        for k in range(nt): r = lambda t: (.21 - .09 * t + (.09 if t == 0 else 0)) * s; tige(g, pt(k / nt), pt((k + 1) / nt), r(k / nt), r((k + 1) / nt), ns, 'ecorce', br)
    c = pt(1.0); x0, y0, x1, y1 = uvc('arbres', 'palme', 1.5); nb = 17
    for lod, seg in ((1, 3), (2, 1)):
        g.lod = lod
        for k in range(nb):
            if lod == 2 and k % 2: continue
            a = k * 2.39996; e0 = 1.05 - 1.35 * k / nb; L = 2.9 * s * (.85 + .15 * math.sin(k * 7.0)); w = .62 * s * (1.35 if lod == 2 else 1); d_ = np.array([math.cos(a), 0, math.sin(a)]); u = np.array([-math.sin(a), 0, math.cos(a)]); pts = [c.copy()]; e = e0
            for q in range(seg): pts.append(pts[-1] + (d_ * math.cos(e) + np.array([0, math.sin(e), 0])) * L / seg); e -= 1.75 / seg
            for q in range(seg):
                t0, t1 = q / seg, (q + 1) / seg; b0, b1 = pts[q], pts[q + 1]; up = np.cross(u, b1 - b0); up = up / np.linalg.norm(up); up = up if up[1] > 0 else -up
                for sg in (1, -1):                                              # deux ailes en V, comme une vraie palme
                    o0 = u * sg * w * .95 - np.array([0, w * .42, 0]); lum = .80 + .25 * max(0, float(up @ SOLEIL)) - .18 * (e0 < 0); cc = [abgr(tuple(min(255, int(v * lum * f)) for v in (238, 244, 208))) for f in (1.08, 1.08, .78, .78)]; ym = y0 + (y1 - y0) * .30
                    Q = [b0, b1, b1 + o0, b0 + o0]; g.carte(Q, cc, 'arbres', ((x0 + (x1 - x0) * t0, ym), (x0 + (x1 - x0) * t1, ym), (x0 + (x1 - x0) * t1, y1 if sg > 0 else y1), (x0 + (x1 - x0) * t0, y1)))
    g.lod = anc
def bananier2(g, x, y, z, s, R):
    anc = g.lod
    for q in range(R.choice([2, 3, 3])):
        a_ = R.uniform(0, 6.28); X, Z = x + math.cos(a_) * .55 * s * (q > 0), z + math.sin(a_) * .55 * s * (q > 0); H = R.uniform(1.5, 2.4) * s; g.lod = 0; tige(g, (X, y - .1, Z), (X, y + H, Z), .15 * s, .09 * s, 5, 'ecorce', (176, 190, 116))
        for k in range(8):
            a = k * 2.39996 + q; e = 1.15 - .16 * k; L = R.uniform(1.7, 2.3) * s; w = .34 * s; d_ = np.array([math.cos(a), 0, math.sin(a)]); u = np.array([-math.sin(a), 0, math.cos(a)]); p = np.array([X, y + H - .1, Z]); lum = R.uniform(.82, 1.05); v0 = .5 if R.random() < .16 else 0
            for lod, seg in ((1, 3), (2, 1)):
                g.lod = lod; b = p.copy(); ee = e
                for i in range(seg):
                    b1 = b + (d_ * math.cos(ee) + np.array([0, math.sin(ee), 0])) * L / seg; f0, f1 = lum * (.85 + .2 * i / seg), lum * (.85 + .2 * (i + 1) / seg); cc = [abgr(tuple(min(255, int(v * f)) for v in (240, 250, 214))) for f in (f0, f1, f1, f0)]; g.carte([b - u * w, b1 - u * w, b1 + u * w, b + u * w], cc, 'plantes', ((i / seg, v0 / 2 + .245), ((i + 1) / seg, v0 / 2 + .245), ((i + 1) / seg, v0 / 2 + .005), (i / seg, v0 / 2 + .005))); b = b1; ee -= 1.5 / seg
    g.lod = anc
def touffe2(g, x, z, h, w, nom, R, lod=1, c=(236, 240, 206), planche='plantes'):
    CAS = {'herbe': (2 / 256, 134 / 256, 64 / 256, 190.5 / 256), 'seche': (2 / 256, 196 / 256, 64 / 256, 254.5 / 256), 'haute': (64 / 256, 134 / 256, 128 / 256, 254.5 / 256)}
    uv = CAS[nom] if planche == 'plantes' else uvc('arbres', nom, 1.5); y = sol(x, z) - .04; a = R.uniform(0, 3.14); anc = g.lod; g.lod = lod
    for k in range(2):
        b = a + k * 1.57; dx, dz = math.cos(b) * w / 2, math.sin(b) * w / 2; e = eclaire(c, np.array([0, 1.0, 0])); cc = [abgr(tuple(min(255, int(v * f)) for v in e)) for f in (.62, .62, 1.05, 1.05)]; g.carte([(x - dx, y, z - dz), (x + dx, y, z + dz), (x + dx, y + h, z + dz), (x - dx, y + h, z - dz)], cc, planche, ((uv[0], uv[3]), (uv[2], uv[3]), (uv[2], uv[1]), (uv[0], uv[1])))
    g.lod = anc
def etal2(g, P, R, coul=None):
    anc = g.lod; co = coul or R.choice(['parasol_bleu', 'parasol_rouge', 'parasol_multi', 'parasol_jaune'])
    pav(g, P, -1.45, 1.45, .74, .84, -.68, .68, 'divers', ('divers', 'planches'), faces='avdghb'); g.lod = 1
    for x in (-1.32, 1.32):
        for z in (-.56, .56): pav(g, P, x - .055, x + .055, 0, .74, z - .055, z + .055, 'divers', ('divers', 'poteau'), faces='avdg')
    for z in (-.56, .56): pav(g, P, -1.32, 1.32, .30, .38, z - .03, z + .03, 'divers', ('divers', 'poteau'), faces='avh')
    fr = R.sample(['fruits_1', 'fruits_2', 'fruits_3', 'fruits_1'], 3)
    for k in range(3):                                                          # tas bombés dans des cageots
        x0 = -1.38 + k * .94; x1 = x0 + .86; pav(g, P, x0, x1, .84, .97, -.58, .58, 'divers', ('divers', 'caisse'), faces='avdg'); u0, v0, u1, v1 = uvc('divers', fr[k]); N_ = 3; hz = lambda i, j: .95 + .20 * math.sin(math.pi * i / N_) ** .7 * math.sin(math.pi * j / N_) ** .7 if 0 < i < N_ and 0 < j < N_ else .95
        for i in range(N_):
            for j in range(N_): X = lambda q: x0 + (x1 - x0) * q / N_; Z = lambda q: .58 - 1.16 * q / N_; carre(g, [P(X(i), hz(i, j), Z(j)), P(X(i + 1), hz(i + 1, j), Z(j)), P(X(i + 1), hz(i + 1, j + 1), Z(j + 1)), P(X(i), hz(i, j + 1), Z(j + 1))], 'divers', (u0 + (u1 - u0) * i / N_, v0 + (v1 - v0) * (j) / N_, u0 + (u1 - u0) * (i + 1) / N_, v0 + (v1 - v0) * (j + 1) / N_))
    for k in range(R.choice([1, 2, 3])): x = R.uniform(-1.3, 1.1); z = R.choice([.95, -1.0, 1.05]); pav(g, P, x - .3, x + .3, 0, .34, z - .2, z + .2, 'divers', ('divers', R.choice(['cageot', 'caisse', 'cageot'])), faces='avdg'); q = [P(x - .28, .33, z + .18), P(x + .28, .33, z + .18), P(x + .28, .33, z - .18), P(x - .28, .33, z - .18)]; carre(g, q, 'divers', uvc('divers', R.choice(fr)))
    g.lod = anc; r, y0, y1 = 1.95, 2.12, 2.78; X, Z = R.uniform(-.2, .2), R.uniform(-.1, .1); tige(g, P(X, 0, Z), P(X, y1, Z), .03, .03, 4, None, (190, 188, 180)); u0, v0, u1, v1 = uvc('divers', co); N_ = 8
    for k in range(N_):
        a0, a1 = k * math.pi / 4, (k + 1) * math.pi / 4; um = u0 + (u1 - u0) * (k % 4) / 4 + .001; uM = u0 + (u1 - u0) * (k % 4 + 1) / 4 - .001; p = lambda a, rr, y: P(X + math.cos(a) * rr, y, Z + math.sin(a) * rr); vm = v0 + (v1 - v0) * .84
        T_ = [p(a1, r, y0), p(a0, r, y0), P(X, y1, Z)]; n = np.cross(np.subtract(T_[1], T_[0]), np.subtract(T_[2], T_[0])); n /= np.linalg.norm(n); e = abgr(eclaire((250, 250, 250), n)); s_ = abgr(tuple(int(v * .62) for v in eclaire((250, 240, 226), np.array([0, 1.0, 0])))); g.tri_uv(T_, [(uM, vm), (um, vm), ((um + uM) / 2, v0)], (e,) * 3, 'divers'); g.tri_uv([T_[1], T_[0], T_[2]], [(um, vm), (uM, vm), ((um + uM) / 2, v0)], (s_,) * 3, 'divers')
        carre(g, [p(a1, r, y0 - .17), p(a0, r, y0 - .17), p(a0, r, y0), p(a1, r, y0)], 'divers', (uM, vm + .004, um, v1), (240, 240, 240), True)
PID = lambda x, y, z: (x, y, z)
def lampadaire(g, x, z, a):
    P = repere(x, z, a, 0); c = (120, 124, 128); anc = g.lod
    for g.lod, n in ((1, 6), (2, 3)):
        tige(g, P(0, 0, 0), P(0, 6.6, 0), .09, .06, n, None, c); pts = [P(0, 6.6, 0), P(0, 7.35, .25), P(0, 7.75, .9), P(0, 7.85, 2.0)]
        for p, q in zip(pts, pts[1:]): tige(g, p, q, .05, .045, max(3, n - 2), None, c)
        boite(g, P, -.13, .13, 7.76, 7.9, 1.8, 2.6, (96, 98, 102), mat=None); g.quad(P(-.11, 7.75, 1.85), P(-.11, 7.75, 2.55), P(.11, 7.75, 2.55), P(.11, 7.75, 1.85), (250, 246, 226), True, mat=None)
    g.lod = 1; boite(g, P, -.16, .16, 0, .5, -.16, .16, (86, 88, 90), mat=None); g.lod = anc; cercles.append((x, z, .16))
def sacs(g, x, z, L, a=0.0, h=1.15, ep=.75):
    P = repere(x, z, a, 0); n = max(1, round(L / 2.4)); u0, v0, u1, v1 = uvc('divers', 'sacs')
    for k in range(n):
        x0, x1 = -L / 2 + L * k / n, -L / 2 + L * (k + 1) / n
        for s in (1, -1): q = [P(x0, -.05, ep / 2), P(x1, -.05, ep / 2), P(x1, h, ep / 2 - .12), P(x0, h, ep / 2 - .12)] if s > 0 else [P(x1, -.05, -ep / 2), P(x0, -.05, -ep / 2), P(x0, h, -ep / 2 + .12), P(x1, h, -ep / 2 + .12)]; carre(g, q, 'divers', (u0, v0, u1, v1), (246, 240, 226))
        carre(g, [P(x0, h, ep / 2 - .12), P(x1, h, ep / 2 - .12), P(x1, h, -ep / 2 + .12), P(x0, h, -ep / 2 + .12)], 'divers', (u0, v0, u1, v0 + (v1 - v0) * .42), (250, 246, 236))
    for s in (1, -1): q = [P(s * L / 2, -.05, s * ep / 2), P(s * L / 2, -.05, -s * ep / 2), P(s * L / 2, h, -s * (ep / 2 - .12)), P(s * L / 2, h, s * (ep / 2 - .12))]; carre(g, q, 'divers', (u0, v0, u0 + (u1 - u0) * .34, v1), (240, 232, 216))
    boite_col(x, z, L / 2, ep / 2, a, h)
def mirador(g, x, z, a, y=0):
    P = repere(x, z, a, y); b = ('divers', 'poteau'); pl = ('divers', 'planches'); h = 4.6
    for sx in (-1, 1):
        for sz in (-1, 1): tige(g, P(sx * 1.25, -.1, sz * 1.25), P(sx * 1.0, h + 2.5, sz * 1.0), .11, .09, 4, 'ecorce', (190, 160, 128))
    for f in range(4):
        Pf = lambda u, y, e, f=f: P(*{0: (u, y, e), 1: (e, y, -u), 2: (-u, y, -e), 3: (-e, y, u)}[f])
        for y0, y1 in ((.4, 2.4), (2.4, 4.3)):
            for s in (-1, 1): tige(g, Pf(-s * 1.18, y0, 1.18), Pf(s * 1.1, y1, 1.1), .05, .05, 4, 'ecorce', (180, 150, 120))
        carre(g, [Pf(-1.35, h, 1.35), Pf(1.35, h, 1.35), Pf(1.35, h + 1.05, 1.35), Pf(-1.35, h + 1.05, 1.35)], 'divers', uvc(*pl), (236, 226, 212), True); T_ = [Pf(-1.7, h + 2.45, 1.7), Pf(1.7, h + 2.45, 1.7), P(0, h + 3.35, 0)]; n = np.cross(np.subtract(T_[1], T_[0]), np.subtract(T_[2], T_[0])); kk = abgr(eclaire((246, 240, 232), n / np.linalg.norm(n))); g.tri_uv(T_, [(0, 0), (1.3, 0), (.65, -.7)], (kk,) * 3, 'tole_rouille'); g.tri_uv([T_[1], T_[0], T_[2]], [(1.3, 0), (0, 0), (.65, -.7)], (abgr((92, 78, 66)),) * 3, 'bois')
    pav(g, P, -1.35, 1.35, h - .1, h, -1.35, 1.35, 'divers', pl, faces='avdghb'); [pav(g, P, -.28, .28, .3 + .42 * k, .36 + .42 * k, 1.36, 1.42, 'divers', b, faces='vhb') for k in range(11)]; [tige(g, P(s * .3, 0, 1.5), P(s * .3, h + .9, 1.38), .035, .035, 4, 'ecorce', (180, 150, 120)) for s in (-1, 1)]; boite_col(x, z, 1.4, 1.4, a, 6.5)
_cam = {}
def camion_gare(g, x, z, yaw):
    """camion bâché FARDC garé (modèle déjà dans le jeu) : bâche avec sa toile, le reste en couleurs prises dans ses propres textures"""
    import mkm
    if not _cam:
        for lod, f in ((1, 'camion2_rdc'), (2, 'camion2_rdc_loin')):
            M = mkm.lire(os.path.join(RACINE, 'data', f + '.mkm')); T_ = []
            for p in M['parts']:
                P_ = mkm.pose(M, p, 0, 0); w, lv, cl = M['tex'][p['tex']]; q = cl[lv[min(2, len(lv) - 1)]]; im = np.stack([q & 255, q >> 8 & 255, q >> 16 & 255], -1).astype(np.float32); t = im.shape[0]
                for i in p['i'].reshape(-1, 3):
                    uv = p['s']['uv'][i]; m = np.floor((uv.mean(0) % 1) * t).astype(int) % t; T_.append((P_[i], uv, im[m[1], m[0]], p['s']['c'][i], p['s']['n'][i].mean(0), p['tex'] == 0))
            _cam[lod] = T_
        q = np.concatenate([t[0] for t in _cam[1]]); _cam['b'] = (q.min(0), q.max(0))
    y0, (lo, hi) = _cam['b'][0][1], _cam['b']; P = repere(x, z, yaw, sol(x, z)); O_ = np.array(P(0, 0, 0)); anc = g.lod
    for lod in (1, 2):
        g.lod = lod
        for V_, uv, rgb, c4, nm, toile in _cam[lod]:
            W = [P(float(a[0]), float(a[1] - y0), float(a[2])) for a in V_]; n = np.array(P(*[float(v) for v in nm])) - O_; n /= max(1e-6, np.linalg.norm(n)); k = [(int(v) >> 8 & 255) / 255 for v in c4]; o = (0, 1, 2) if np.cross(np.subtract(W[1], W[0]), np.subtract(W[2], W[0])) @ n > 0 else (0, 2, 1); e = eclaire((250, 250, 246) if toile else tuple(rgb * .92), n); K = [abgr(tuple(int(v * (.35 + .65 * f)) for v in e)) for f in k]
            for w in o: g.t.append((np.array(W[w], float), K[w], (MAT_ID['camion'] if toile else 0) + LOD_BASE * lod, tuple(float(v) for v in uv[w]) if toile else (0.0, 0.0)))
    g.lod = anc; boite_col(x, z, float(hi[0] - lo[0]) / 2, float(hi[2] - lo[2]) / 2, yaw, 2.8)
