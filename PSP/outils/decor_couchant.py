"""Décor du quartier « au couchant », exécuté dans construire_monde.py (mêmes fonctions : Geo, boite, palmier...).
   Référence : /mnt/project-files/reference/village_coucher_soleil_PS2.png (ambiance et langage visuel, géométrie originale)."""
from PIL import Image as _Im, ImageDraw as _Dr

# ---- tuiles de terre cuite : texture faite ici (rangs de tuiles demi-rondes)
def _tuiles(chemin):
    R_ = random.Random(9); im = _Im.new('RGB', (256, 256), (58, 44, 36)); d = _Dr.Draw(im)
    for r in range(8):
        for k in range(-1, 9):
            x = k * 32 + (16 if r % 2 else 0); y = r * 32; v = R_.uniform(0.82, 1.14)
            d.rounded_rectangle([x + 2, y - 6, x + 30, y + 28], 12, fill=tuple(int(min(255, c * v)) for c in (132, 104, 82)))
            d.line([x + 9, y, x + 9, y + 22], fill=tuple(int(min(255, c * v)) for c in (172, 140, 108)), width=5)
            d.line([x + 3, y + 29, x + 29, y + 29], fill=(38, 28, 22), width=4)
    im.save(chemin)
_tuiles(os.path.join(RACINE, 'monde', 'couchant_tuile.png'))
MATERIAUX.append(('tuile', os.path.join(RACINE, 'monde', 'couchant_tuile.png'), 'couleur', 128, 2.0))
MAT_ID['tuile'] = len(MATERIAUX); MAT_INFO['tuile'] = MATERIAUX[-1]

MUR_BOIS = (128, 98, 70); BOIS_F = (92, 60, 38); CHAUX = (214, 208, 188); FAITE = (74, 40, 30); BACHE = (118, 112, 70); KAKI = (84, 90, 52); ORANGE_C = (214, 128, 34)

def _pan(g, a, b, c, d, metres=2.0):
    """pan de toit a-b (bas) c-d (haut) : tuiles en rangs parallèles à l'égout, visible des deux côtés"""
    a, b, c, d = (np.array(v, float) for v in (a, b, c, d))
    U = b - a; U /= max(1e-6, np.linalg.norm(U))
    n = np.cross(b - a, d - a); n /= max(1e-9, np.linalg.norm(n))
    if n[1] < 0: n = -n
    V = np.cross(n, U)
    if V[1] > 0: V = -V
    def uv(p): return (float(np.dot(p - a, U)) / metres, float(np.dot(p - a, V)) / metres)
    ch = abgr(eclaire((222, 210, 196), n)); ba = abgr(eclaire((84, 62, 46), -n))
    for t in ((a, b, c), (a, c, d)):
        t = list(t)
        if np.dot(np.cross(t[1] - t[0], t[2] - t[0]), n) < 0: t = [t[0], t[2], t[1]]
        g.tri_uv(t, [uv(p) for p in t], (ch,) * 3, 'tuile')
        dessous = [t[0] - n * 0.05, t[2] - n * 0.05, t[1] - n * 0.05]
        g.tri_uv(dessous, [uv(p) for p in dessous], (ba,) * 3, 'tuile')

def toit_tuiles(g, P, w, d, y, hf, deb=0.8, releve=0.28):
    """toit à quatre pans à égouts retroussés : une bande basse presque plate dont les coins remontent, puis le pan raide"""
    X, Z = w / 2 + deb, d / 2 + deb; xm, zm = w / 2 + 0.1, d / 2 + 0.1; ym = y + 0.28
    r = max(0.3, (w - d) / 2)
    E = [(-X, y + releve, Z), (0, y, Z), (X, y + releve, Z), (X, y, 0), (X, y + releve, -Z), (0, y, -Z), (-X, y + releve, -Z), (-X, y, 0)]
    M = [(-xm, ym, zm), (0, ym, zm), (xm, ym, zm), (xm, ym, 0), (xm, ym, -zm), (0, ym, -zm), (-xm, ym, -zm), (-xm, ym, 0)]
    for k in range(8):
        k2 = (k + 1) % 8
        _pan(g, P(*E[k]), P(*E[k2]), P(*M[k2]), P(*M[k]))
    A, B = (-r, y + hf, 0), (r, y + hf, 0)
    _pan(g, P(-xm, ym, zm), P(xm, ym, zm), P(*B), P(*A))
    _pan(g, P(xm, ym, -zm), P(-xm, ym, -zm), P(*A), P(*B))
    _pan(g, P(xm, ym, zm), P(xm, ym, -zm), P(*B), P(*B))
    _pan(g, P(-xm, ym, -zm), P(-xm, ym, zm), P(*A), P(*A))
    poutre(g, P, (-r - 0.25, y + hf + 0.1, 0), (r + 0.25, y + hf + 0.1, 0), 0.12, FAITE)
    anc = g.lod; g.lod = 1
    for p, q in ((A, (-X, y + releve, Z)), (A, (-X, y + releve, -Z)), (B, (X, y + releve, Z)), (B, (X, y + releve, -Z))):
        coin = (xm if q[0] > 0 else -xm, ym + 0.08, zm if q[2] > 0 else -zm)
        poutre(g, P, (p[0], p[1] + 0.07, p[2]), coin, 0.085, FAITE); poutre(g, P, coin, (q[0], q[1] + 0.07, q[2]), 0.075, FAITE)
    g.lod = anc

def _ouvertures(g, P, w, d, y0, n_av, porte, cadre, volet, rez):
    """fenêtres à croisillons sur les quatre faces ; porte sur la façade au rez-de-chaussée"""
    def face(k):   # repère local d'une face : (u le long du mur, y, sortie)
        if k == 0: return (lambda u, y, e: P(u, y, d / 2 + e)), w
        if k == 1: return (lambda u, y, e: P(-u, y, -d / 2 - e)), w
        if k == 2: return (lambda u, y, e: P(w / 2 + e, y, -u)), d
        return (lambda u, y, e: P(-w / 2 - e, y, u)), d
    def rect(F, u0, u1, a, b, e, col): g.quad(F(u0, a, e), F(u1, a, e), F(u1, b, e), F(u0, b, e), col, mat=None)
    for k in range(4):
        F, L = face(k); n = n_av if k < 2 else max(1, n_av - 1)
        for i in range(n + (1 if (porte and k == 0) else 0)):
            m = n + (1 if (porte and k == 0) else 0); u = -L / 2 + L * (i + 0.5) / m
            if porte and k == 0 and i == m // 2:
                rect(F, u - 0.66, u + 0.66, 0.0, 2.25, 0.03, cadre); rect(F, u - 0.52, u + 0.52, 0.0, 2.12, 0.05, (58, 36, 24))
                anc = g.lod; g.lod = 1; rect(F, u - 0.02, u + 0.02, 0.0, 2.12, 0.065, cadre); g.lod = anc
                continue
            a, b = y0 + 0.95, y0 + 2.05
            rect(F, u - 0.55, u + 0.55, a - 0.1, b + 0.1, 0.03, cadre); rect(F, u - 0.44, u + 0.44, a, b, 0.05, (52, 40, 34))
            anc = g.lod; g.lod = 1
            rect(F, u - 0.025, u + 0.025, a, b, 0.065, cadre); rect(F, u - 0.44, u + 0.44, (a + b) / 2 - 0.02, (a + b) / 2 + 0.02, 0.065, cadre)
            rect(F, u - 0.92, u - 0.56, a - 0.05, b + 0.05, 0.04, volet); rect(F, u + 0.56, u + 0.92, a - 0.05, b + 0.05, 0.04, volet)
            boite(g, F_rep(F), u - 0.62, u + 0.62, a - 0.17, a - 0.09, 0.0, 0.16, BOIS_F, mat=None)
            g.lod = anc
def F_rep(F):
    return lambda x, y, z: F(x, y, z)

def _emprise(o, w, d, h, ombre=True):
    x, z = o['x'] - CX, o['z'] - CZ; th = math.radians(o.get('yaw', 0.0)); cs, sn = math.cos(th), math.sin(th)
    pied = [(x + a * cs + b * sn, z - a * sn + b * cs) for a, b in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
    if ombre: ombre_portee(objets, pied, min(h, 8.0) * 0.8, force=0.6, pas_m=1.6)
    boites.append((x, z, w / 2, d / 2, cs, sn, h)); emprises.append((x, z, 0.5 * math.hypot(w, d) + 1.5))

def _repere_objet(o, marge=0.0):
    x, z = o['x'] - CX, o['z'] - CZ
    return repere(x, z, o.get('yaw', 0.0), y_pose(x, z, o.get('w', 2.0) / 2, o.get('d', 2.0) / 2, o.get('yaw', 0.0)) + marge)

def mb_etages(o):
    """maison de planches à étages : galerie couverte, auvent de tuiles entre les niveaux, grand toit retroussé"""
    g = objets; DEFAUT[0] = None; P = _repere_objet(o); w, d, n = o['w'], o['d'], o.get('niveaux', 2); H = 2.9
    boite(g, P, -w / 2 - 0.15, w / 2 + 0.15, -1.2, 0.25, -d / 2 - 0.15, d / 2 + 0.15, (150, 132, 108), mat='enduit')
    for k in range(n):
        y = 0.25 + k * H; ww, dd = w - k * 1.1, d - k * 0.9
        boite(g, P, -ww / 2, ww / 2, y, y + H, -dd / 2, dd / 2, MUR_BOIS if k % 2 == 0 else (146, 116, 84), haut=False, mat='bois')
        for sx in (-ww / 2, ww / 2):
            for sz in (-dd / 2, dd / 2): boite(g, P, sx - 0.11, sx + 0.11, y, y + H, sz - 0.11, sz + 0.11, BOIS_F, haut=False, mat='bois')
        boite(g, P, -ww / 2 - 0.05, ww / 2 + 0.05, y + H - 0.16, y + H, -dd / 2 - 0.05, dd / 2 + 0.05, BOIS_F, mat=None)
        _ouvertures(g, P, ww, dd, y, 2 if ww < 8.5 else 3, k == 0, (214, 190, 146), (112, 58, 38), k == 0)
        if k < n - 1:   # auvent de tuiles autour du niveau
            X, Z, x_, z_ = ww / 2 + 0.95, dd / 2 + 0.95, ww / 2 - 0.55, dd / 2 - 0.45; yb, yh = y + H - 0.12, y + H + 0.5
            for a, b, c, e in (((-X, yb, Z), (X, yb, Z), (x_, yh, z_), (-x_, yh, z_)), ((X, yb, -Z), (-X, yb, -Z), (-x_, yh, -z_), (x_, yh, -z_)),
                               ((X, yb, Z), (X, yb, -Z), (x_, yh, -z_), (x_, yh, z_)), ((-X, yb, -Z), (-X, yb, Z), (-x_, yh, z_), (-x_, yh, -z_))):
                _pan(g, P(*a), P(*b), P(*c), P(*e))
            if k == 0:
                for i in range(4):
                    px = -ww / 2 - 0.7 + (ww + 1.4) * i / 3
                    boite(g, P, px - 0.08, px + 0.08, -0.2, yb, dd / 2 + 0.72, dd / 2 + 0.88, BOIS_F, haut=False, mat='bois')
    top = 0.25 + n * H; ww, dd = w - (n - 1) * 1.1, d - (n - 1) * 0.9
    toit_tuiles(g, P, ww, dd, top, 2.0 if ww > 7 else 1.7)
    _emprise(o, w, d, top + 1.5)

def mb_blanche(o):
    """maison basse à la chaux, colombages bruns, toit de tuiles retroussé"""
    g = objets; DEFAUT[0] = 'enduit'; P = _repere_objet(o); w, d = o['w'], o['d']
    boite(g, P, -w / 2 - 0.06, w / 2 + 0.06, -1.2, 0.45, -d / 2 - 0.06, d / 2 + 0.06, (138, 104, 76), mat='enduit')
    boite(g, P, -w / 2, w / 2, 0.45, 2.85, -d / 2, d / 2, CHAUX, haut=False, mat='enduit')
    for i in range(4):
        px = -w / 2 + w * i / 3
        for sz in (-d / 2, d / 2): boite(g, P, px - 0.07, px + 0.07, 0.45, 2.85, sz - 0.04, sz + 0.04, BOIS_F, haut=False, mat=None)
    for sx in (-w / 2, w / 2): boite(g, P, sx - 0.04, sx + 0.04, 0.45, 2.85, -0.07, 0.07, BOIS_F, haut=False, mat=None)
    boite(g, P, -w / 2 - 0.07, w / 2 + 0.07, 2.68, 2.85, -d / 2 - 0.07, d / 2 + 0.07, BOIS_F, mat=None)
    _ouvertures(g, P, w, d, 0.25, 2, True, BOIS_F, (96, 112, 92), True)
    toit_tuiles(g, P, w, d, 2.85, 1.9)
    _emprise(o, w, d, 4.2)

def mb_pilotis(o):
    """cabane de planches sur pilotis : véranda à poteaux, garde-corps, escalier, toit de tuiles"""
    g = objets; DEFAUT[0] = None; P = _repere_objet(o); w, d = o['w'], o['d']; sol_h = 1.15
    boite(g, P, -w / 2, w / 2, sol_h - 0.16, sol_h, -d / 2, d / 2 + 1.7, (128, 88, 52), bas=True, mat='bois')
    for i in range(4):
        for z in (-d / 2 + 0.1, d / 2, d / 2 + 1.6):
            px = -w / 2 + 0.1 + (w - 0.2) * i / 3
            boite(g, P, px - 0.09, px + 0.09, -0.9, sol_h, z - 0.09, z + 0.09, BOIS_F, haut=False, mat='bois')
    boite(g, P, -w / 2 + 0.2, w / 2 - 0.2, sol_h, sol_h + 2.3, -d / 2, d / 2, (156, 108, 62), haut=False, mat='bois')
    _ouvertures(g, P, w - 0.4, d, sol_h - 0.2, 2, False, BOIS_F, (120, 84, 50), True)
    g.quad(P(-0.5, sol_h, d / 2 + 0.06), P(0.5, sol_h, d / 2 + 0.06), P(0.5, sol_h + 1.95, d / 2 + 0.06), P(-0.5, sol_h + 1.95, d / 2 + 0.06), (50, 32, 22), mat=None)
    for i in range(4):
        px = -w / 2 + 0.1 + (w - 0.2) * i / 3
        boite(g, P, px - 0.07, px + 0.07, sol_h, sol_h + 2.3, d / 2 + 1.53, d / 2 + 1.67, BOIS_F, haut=False, mat='bois')
    for a, b in ((-w / 2 + 0.1, -0.9), (0.9, w / 2 - 0.1)):   # garde-corps de part et d'autre de l'escalier
        for h in (0.45, 0.9): boite(g, P, a, b, sol_h + h, sol_h + h + 0.07, d / 2 + 1.56, d / 2 + 1.64, BOIS_F, mat=None)
        anc = g.lod; g.lod = 1
        for i in range(1, int((b - a) / 0.3)):
            boite(g, P, a + i * 0.3 - 0.025, a + i * 0.3 + 0.025, sol_h, sol_h + 0.9, d / 2 + 1.58, d / 2 + 1.62, BOIS_F, haut=False, mat=None)
        g.lod = anc
    for k in range(4):
        boite(g, P, -0.75, 0.75, sol_h - 0.3 * (k + 1), sol_h - 0.3 * (k + 1) + 0.1, d / 2 + 1.7 + 0.3 * k, d / 2 + 2.05 + 0.3 * k, (128, 88, 52), mat='bois')
    def Q(x, y, z): return P(x, y, z + 0.8)
    toit_tuiles(g, Q, w, d + 1.7, sol_h + 2.3, 1.5, deb=0.55, releve=0.18)
    _emprise(dict(o), w, d + 3.0, sol_h + 3.5)

def _roue(g, P, x, z, r, larg):
    n = 10; s = 1 if x > 0 else -1
    pts = [(math.cos(2 * math.pi * k / n) * r, math.sin(2 * math.pi * k / n) * r) for k in range(n)]
    for k in range(n):
        (a, b), (c, e) = pts[k], pts[(k + 1) % n]
        g.quad(P(x, r + b, z + a), P(x + s * larg, r + b, z + a), P(x + s * larg, r + e, z + c), P(x, r + e, z + c), (38, 34, 30), True, mat=None)
        g.tri(P(x + s * larg, r, z), P(x + s * larg, r + e, z + c), P(x + s * larg, r + b, z + a), (46, 40, 34), True, mat=None)
        g.tri(P(x + s * (larg + 0.02), r, z), P(x + s * (larg + 0.02), r + e * 0.45, z + c * 0.45), P(x + s * (larg + 0.02), r + b * 0.45, z + a * 0.45), (130, 120, 92), True, mat=None)

def _pave(g, P, q, col):
    """volume à 8 coins (bas 0-3, haut 4-7) : cabines et capots à pans inclinés"""
    for f in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)):
        g.quad(*[P(*q[i]) for i in f], col, True, mat=None)

def mb_camion(o):
    """camion militaire à capot (avant vers +z) : bâché vert olive, ou plateau orange chargé de caisses"""
    g = objets; DEFAUT[0] = None; o = dict(o, w=2.4, d=6.4); P = _repere_objet(o)
    bache = o.get('genre') == 'bache'; c = KAKI if bache else ORANGE_C; cf = tuple(int(v * 0.7) for v in c)
    boite(g, P, -0.55, 0.55, 0.62, 0.92, -3.0, 2.7, (44, 40, 34), bas=True, mat=None)          # châssis
    _pave(g, P, [(-0.78, 0.9, 1.75), (0.78, 0.9, 1.75), (0.78, 0.9, 3.05), (-0.78, 0.9, 3.05), (-0.72, 1.82, 1.75), (0.72, 1.82, 1.75), (0.66, 1.62, 3.0), (-0.66, 1.62, 3.0)], c)   # capot
    _pave(g, P, [(-1.12, 0.92, 0.35), (1.12, 0.92, 0.35), (1.12, 0.92, 1.75), (-1.12, 0.92, 1.75), (-1.12, 1.85, 0.35), (1.12, 1.85, 0.35), (1.12, 1.85, 1.75), (-1.12, 1.85, 1.75)], c)
    _pave(g, P, [(-1.10, 1.85, 0.35), (1.10, 1.85, 0.35), (1.10, 1.85, 1.72), (-1.10, 1.85, 1.72), (-1.0, 2.6, 0.42), (1.0, 2.6, 0.42), (1.0, 2.6, 1.42), (-1.0, 2.6, 1.42)], c)
    vit = (64, 82, 96)
    g.quad(P(-0.93, 1.95, 1.72), P(0.93, 1.95, 1.72), P(0.88, 2.48, 1.50), P(-0.88, 2.48, 1.50), vit, True, mat=None)
    g.quad(P(-0.02, 1.95, 1.73), P(0.02, 1.95, 1.73), P(0.02, 2.48, 1.51), P(-0.02, 2.48, 1.51), c, True, mat=None)
    for s in (-1, 1):
        g.quad(P(s * 1.125, 1.95, 0.55), P(s * 1.105, 1.95, 1.55), P(s * 1.05, 2.45, 1.35), P(s * 1.06, 2.45, 0.6), vit, True, mat=None)
        boite(g, P, s * 1.12 - 0.3, s * 1.12 + 0.02, 1.2, 1.35, 1.9, 3.1, cf, mat=None) if s > 0 else boite(g, P, s * 1.12 - 0.02, s * 1.12 + 0.3, 1.2, 1.35, 1.9, 3.1, cf, mat=None)   # ailes
        boite(g, P, s * 0.72 - 0.12, s * 0.72 + 0.12, 1.12, 1.34, 3.04, 3.1, (222, 208, 160), mat=None)   # phares
    boite(g, P, -1.2, 1.2, 0.72, 0.98, 3.05, 3.25, (52, 48, 40), mat=None)                      # pare-chocs
    anc = g.lod; g.lod = 1
    for k in range(5): boite(g, P, -0.5 + k * 0.23, -0.42 + k * 0.23, 1.05, 1.55, 3.035, 3.06, (40, 38, 28), mat=None)   # calandre
    g.lod = anc
    boite(g, P, -1.18, 1.18, 0.95, 1.18, -3.1, 0.2, cf, bas=True, mat=None)                    # plancher de la benne
    for s in (-1, 1): boite(g, P, s * 1.14 - 0.05, s * 1.14 + 0.05, 1.18, 1.7, -3.1, 0.2, c, mat=None)
    for z in (-3.1, 0.15): boite(g, P, -1.18, 1.18, 1.18, 1.7, z, z + 0.08, c, mat=None)
    if bache:
        prof = [(-1.18, 1.68), (-1.14, 2.45), (-0.78, 2.9), (0, 3.02), (0.78, 2.9), (1.14, 2.45), (1.18, 1.68)]
        zs = [-3.08, -2.0, -0.9, 0.18]
        for i in range(3):
            v = (1.0, 0.9, 1.04)[i]; col = tuple(int(q * v) for q in BACHE)
            for (x0, y0), (x1, y1) in zip(prof, prof[1:]):
                g.quad(P(x0, y0, zs[i]), P(x1, y1, zs[i]), P(x1, y1, zs[i + 1]), P(x0, y0, zs[i + 1]), col, True, mat=None)
        for z in (-3.08, 0.18):
            for (x0, y0), (x1, y1) in zip(prof[1:], prof[2:]):
                g.tri(P(prof[0][0], 1.68, z), P(x0, y0, z), P(x1, y1, z), tuple(int(q * (0.62 if z < 0 else 0.9)) for q in BACHE), True, mat=None)
    else:
        for x, z, t in ((-0.55, -2.4, 0.55), (0.45, -2.3, 0.7), (-0.3, -1.1, 0.65), (0.55, -0.55, 0.45)):
            boite(g, P, x - t / 2, x + t / 2, 1.18, 1.18 + t * 1.1, z - t / 2, z + t / 2, (150, 108, 60), mat='bois')
    for x in (-1.02, 1.02):
        for z in (2.35, -1.25, -2.45): _roue(g, P, x - 0.2 if x > 0 else x + 0.2, z, 0.56, 0.34)
    boite(g, P, -1.19, -1.16, 1.2, 1.4, -1.6, -1.3, (200, 190, 150), mat=None)
    _emprise(o, 2.5, 6.4, 2.8)

def mb_champ(o):
    """champ labouré : billons de terre (deux faces, l'une au soleil) et jeunes plants sur une partie"""
    g = objets; DEFAUT[0] = None; x, z = o['x'] - CX, o['z'] - CZ; w, d = o['w'], o['d']; R_ = random.Random(17)
    n = int(w / 2.0); m = int(d / 3.0)
    for i in range(n):
        xc = x - w / 2 + (i + 0.5) * w / n
        for j in range(m):
            za, zb = z - d / 2 + d * j / m, z - d / 2 + d * (j + 1) / m
            def p(px, pz, h): return (px, sol(px, pz) + h, pz)
            k = R_.uniform(0.9, 1.1); cr = lambda c: tuple(int(v * k) for v in c)
            # sillon sombre, versant éclairé (côté soleil, -x), crête claire, versant à l'ombre
            g.quad(p(xc - 1.0, za, 0.05), p(xc - 0.55, za, 0.05), p(xc - 0.55, zb, 0.05), p(xc - 1.0, zb, 0.05), cr((66, 44, 32)), True, mat=None)
            g.quad(p(xc - 0.55, za, 0.05), p(xc - 0.05, za, 0.42), p(xc - 0.05, zb, 0.42), p(xc - 0.55, zb, 0.05), cr((132, 86, 52)), True, mat='sol')
            g.quad(p(xc - 0.05, za, 0.42), p(xc + 0.3, za, 0.34), p(xc + 0.3, zb, 0.34), p(xc - 0.05, zb, 0.42), cr((146, 100, 62)), True, mat='sol')
            g.quad(p(xc + 0.3, za, 0.34), p(xc + 1.0, za, 0.05), p(xc + 1.0, zb, 0.05), p(xc + 0.3, zb, 0.34), cr((66, 40, 32)), True, mat=None)
        if i > n * 0.55:
            anc = g.lod; g.lod = 1
            zz = z - d / 2 + 0.8
            while zz < z + d / 2 - 0.6:
                y = sol(xc, zz) + 0.3; a = R_.uniform(0, 3.1); h = R_.uniform(0.3, 0.55)
                col = abgr(eclaire((196, 210, 130), np.array([0.0, 1.0, 0.0])))
                for q in (a, a + 1.57):
                    dx, dz = math.cos(q) * 0.3, math.sin(q) * 0.3
                    g.carte(((xc - dx, y, zz - dz), (xc + dx, y, zz + dz), (xc + dx, y + h, zz + dz), (xc - dx, y + h, zz - dz)), (col,) * 4, 'touffe')
                zz += 1.3
            g.lod = anc
    emprises.append((x, z, max(w, d) * 0.55))

def mb_haie(o):
    ax, az, bx, bz = o['x'] - CX, o['z'] - CZ, o['x2'] - CX, o['z2'] - CZ
    L = math.hypot(bx - ax, bz - az); n = max(1, int(L / 2.3)); R_ = random.Random(int(ax * 7 + az * 13) & 0xffff)
    for k in range(n + 1):
        x, z = ax + (bx - ax) * k / n + R_.uniform(-0.25, 0.25), az + (bz - az) * k / n + R_.uniform(-0.25, 0.25)
        s = R_.uniform(0.9, 1.25); y = sol(x, z)
        boule(objets, (x, y + 0.75 * s, z), 1.0 * s, 0.9 * s, 1.0 * s, (92, 120, 52), 0.3, 'feuilles')
        ombre_sol(objets, x + 0.8, z + 0.2, 1.4 * s, 1.2 * s, force=0.55, pas_m=2.0, mat='ombre_douce')
        cercles.append((x, z, 0.8)); emprises.append((x, z, 1.4))

def mb_herbes(o):
    """massif de hautes herbes et jeunes roseaux : plans croisés découpés, plusieurs tailles"""
    x, z = o['x'] - CX, o['z'] - CZ; R_ = random.Random(int(x * 31 + z * 17) & 0xffff)
    for k in range(o.get('n', 7)):
        px, pz = x + R_.uniform(-1.1, 1.1), z + R_.uniform(-1.6, 1.6); y = sol(px, pz); h = R_.uniform(0.6, 1.45); w = h * 0.55; a = R_.uniform(0, 3.1)
        haut = abgr(eclaire((176, 190, 96), np.array([0.0, 1.0, 0.0]))); bas = abgr(eclaire((84, 96, 48), np.array([0.0, 1.0, 0.0])))
        for q in (a, a + 1.57):
            dx, dz = math.cos(q) * w, math.sin(q) * w
            objets.carte(((px - dx, y - 0.05, pz - dz), (px + dx, y - 0.05, pz + dz), (px + dx, y + h, pz + dz), (px - dx, y + h, pz - dz)), (bas, bas, haut, haut), 'touffe')
    ombre_sol(objets, x + 0.7, z, 1.8, 2.0, force=0.45, pas_m=2.0, mat='ombre_douce')

def mb_palmier(o):
    x, z = o['x'] - CX, o['z'] - CZ; DEFAUT[0] = 'ecorce'
    r = palmier(objets, x, z, sol(x, z), o['s']); cercles.append((x, z, r)); emprises.append((x, z, 2.0))

def mb_poteau(o):
    x, z = o['x'] - CX, o['z'] - CZ; DEFAUT[0] = None; y = sol(x, z); P = repere(x, z, 0, y)
    cylindre(objets, P, 0.13, -0.3, 7.6, 5, (112, 82, 56))
    for h in (7.3, 6.8): boite(objets, P, -0.75, 0.75, h, h + 0.09, -0.05, 0.05, (90, 66, 46), mat=None)
    cercles.append((x, z, 0.2)); emprises.append((x, z, 1.0))
    prec = DETAILS.get('poteau')
    if prec:
        x2, z2 = prec; y2 = sol(x2, z2)
        for dx in (-0.65, 0.65):
            def pt(t): return (x + dx + (x2 - x) * t, y + (y2 - y) * t + 7.35 - 2.4 * t * (1 - t), z + (z2 - z) * t)
            for k in range(6):
                a, b = pt(k / 6), pt((k + 1) / 6)
                objets.quad(a, b, (b[0], b[1] + 0.035, b[2]), (a[0], a[1] + 0.035, a[2]), (36, 30, 26), rv=True, mat=None)
    DETAILS['poteau'] = (x, z)

def mb_objet(o):
    x, z = o['x'] - CX, o['z'] - CZ; DEFAUT[0] = None; P = repere(x, z, (x * 37) % 90, sol(x, z)); g = objets
    if o['genre'] == 'fut':
        cylindre(g, P, 0.32, 0, 0.92, 9, (70, 86, 54) if int(z) % 2 else (150, 62, 40), haut=True)
        for h in (0.28, 0.62): cylindre(g, P, 0.34, h, h + 0.05, 9, (50, 40, 32))
        r = 0.34
    elif o['genre'] == 'caisse':
        boite(g, P, -0.4, 0.4, 0, 0.7, -0.4, 0.4, (158, 112, 62), mat='bois'); r = 0.45
    else:
        for i, (dx, h) in enumerate(((-0.4, 0), (0.4, 0), (0, 0.3))):
            boite(g, P, dx - 0.38, dx + 0.38, h, h + 0.3, -0.26, 0.26, (196, 170, 122), mat='enduit')
        r = 0.7
    ombre_sol(g, x + 0.3, z, r * 1.7, r * 1.4, force=0.6, pas_m=1.0, mat='ombre_douce')
    cercles.append((x, z, r)); emprises.append((x, z, r + 0.3))

OBJETS_SPECIAUX = {f.__name__: f for f in (mb_etages, mb_blanche, mb_pilotis, mb_camion, mb_champ, mb_haie, mb_palmier, mb_poteau, mb_objet, mb_herbes)}

def ciel_couchant():
    """dôme : bleu au zénith, or et orange vers le soleil, nuages éclairés par dessous ; disque du soleil ; collines boisées"""
    horizon = []; RD = 430.0; ELEV = [0, 3, 6, 10, 14, 19, 24, 30, 36, 43, 50, 58, 66, 76, 90]; NAZ = 120
    AZ_S = math.atan2(0.80, -0.55); EL_S = 17.0
    def mel(a, b, k): k = max(0.0, min(1.0, k)); return a * (1 - k) + b * k
    def couleur(az, el):
        d = abs((az - AZ_S + math.pi) % (2 * math.pi) - math.pi)
        pres = max(0.0, 1 - d / 2.0) ** 1.5
        bas = mel(np.array([150.0, 138, 132]), np.array([255.0, 182, 70]), pres)
        c = mel(bas, mel(np.array([104.0, 134, 172]), np.array([196.0, 184, 160]), pres * 0.7), el / 14.0)
        c = mel(c, np.array([40.0, 74, 128]), (el - 8) / 30.0)
        t = el / 90.0; px, pz = math.cos(az) * (1 - t), math.sin(az) * (1 - t)
        nu = 0.62 * bruit(px * 6 + 12, pz * 6 + 31, 1.0, 51) + 0.38 * bruit(px * 17 + 3, pz * 17 + 9, 1.0, 52)
        nu = max(0.0, min(1.0, (nu - 0.44) * 4.5)) * max(0.0, min(1.0, (el - 3) / 8.0)) * max(0.25, 1 - max(0.0, el - 45) / 45.0)
        ventre = bruit(px * 13 + 40, pz * 13 + 2, 1.0, 53)
        lum = mel(mel(np.array([70.0, 78, 100]), np.array([206.0, 196, 180]), (ventre - 0.3) * 2.2), np.array([255.0, 196, 100]), pres * 1.2 - (el - EL_S) / 40.0)
        c = mel(c, lum, nu)
        halo = max(0.0, 1 - math.hypot(d * math.cos(math.radians(el)), math.radians(el - EL_S)) / 0.5)
        c = mel(c, np.array([255.0, 236, 176]), halo ** 2)
        return abgr(tuple(int(max(0, min(255, v))) for v in c))
    def pt(az, el, r=RD):
        e = math.radians(el); return (math.cos(az) * r * math.cos(e), r * math.sin(e), math.sin(az) * r * math.cos(e))
    for i in range(len(ELEV) - 1):
        for k in range(NAZ):
            a0, a1 = 2 * math.pi * k / NAZ, 2 * math.pi * (k + 1) / NAZ
            V = lambda a, e: (couleur(a, e),) + pt(a, e)
            horizon += [V(a0, ELEV[i]), V(a1, ELEV[i]), V(a1, ELEV[i + 1]), V(a0, ELEV[i]), V(a1, ELEV[i + 1]), V(a0, ELEV[i + 1])]
    u = np.array((-math.sin(AZ_S), 0.0, math.cos(AZ_S))); c0 = np.array(pt(AZ_S, EL_S, 425.0)); v = np.cross(c0 / np.linalg.norm(c0), u)
    for k in range(16):
        a, b = 2 * math.pi * k / 16, 2 * math.pi * (k + 1) / 16
        p, q = c0 + (u * math.cos(a) + v * math.sin(a)) * 13, c0 + (u * math.cos(b) + v * math.sin(b)) * 13
        col = abgr((255, 246, 208))
        horizon += [(col, *c0), (col, *p), (col, *q)]
    nseg = 72; R = 415.0
    for (hb, amp, col_h, col_b) in ((15, 30, (86, 90, 104), (140, 116, 100)), (7, 17, (46, 50, 34), (104, 86, 64))):
        cr = [(math.cos(2 * math.pi * k / nseg) * R, hb + amp * bruit((k % nseg) * 7.0, hb, 0.11, 61), math.sin(2 * math.pi * k / nseg) * R) for k in range(nseg + 1)]
        for k in range(nseg):
            a, b = cr[k], cr[k + 1]
            A0, B0, A1, B1 = (abgr(col_b), a[0], -20.0, a[2]), (abgr(col_b), b[0], -20.0, b[2]), (abgr(col_h), *a), (abgr(col_h), *b)
            horizon += [A0, A1, B1, A0, B1, B0]
        R -= 4
    return horizon
