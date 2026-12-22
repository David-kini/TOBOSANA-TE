"""Boîte à outils des maisons de Kivunda (pack 01). Une maison = une instance de Maison, à laquelle on ajoute murs, ouvertures, toit, bois, gravats.
Repère : x vers la droite, y vers le haut, z vers la façade (celui du jeu). Un « cadre » F(s, y, d) suit un mur vu de dehors :
s vers la droite, y la hauteur, d la distance devant le mur. Les règles des modèles sont dans maison_a.py (elles valent pour tout le pack)."""
import bpy, json, math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from textures_maison_a import REGIONS, SORTIE as _A
from textures_pack01 import REGIONS2, FISSURE_U, FISSURE_Y, COMMUN
DECORS = os.path.dirname(_A); MONDE = os.path.join(os.path.dirname(DECORS), 'monde')
TEXTURES = {'mur_brique': _A, 'toit_tole': _A, 'menuiserie': _A, 'mur_terre': COMMUN, 'touffe': MONDE, 'feuillages': os.path.join(DECORS, 'vegetation', 'textures'), 'plantes': os.path.join(DECORS, 'vegetation', 'textures')}
RET, SOUB, HT = 0.18, 0.36, 2.8      # retrait des ouvertures, hauteur du soubassement, hauteur couverte par mur_brique.png
RANG = (1 - SOUB / HT) / 21
BRULE = (.62, .56, .54)

def reg(nom, u, v):
    p2 = nom in REGIONS2; x0, y0, x1, y1 = (REGIONS2 if p2 else REGIONS)[nom]
    return ((x0 + .5 + (x1 - x0 - 1) * u) / 256, 1 - (y0 + .5 + (y1 - y0 - 1) * v) / 256)
def mat_reg(nom): return 'mur_terre' if nom in REGIONS2 else 'menuiserie'
def vbrique(y):                       # hauteur -> v ; au-dessus de 2,8 m la texture reprend 12 rangs plus bas (briques alignées)
    return max(0.004, min(0.998, y / HT))

class Maison:
    def __init__(self, nom, w, d, h, graine=1, mur='mur_brique', teinte=(1, 1, 1)):
        self.nom, self.w, self.d, self.h, self.mur, self.teinte = nom, w, d, h, mur, teinte; self.R = random.Random(graine)
        self.objets = {}; self.boites = [(0, 0, w / 2, d / 2, h + 1.4)]; self.cercles = []; self.pied = [-w / 2, w / 2, -d / 2, d / 2]; self.suie = None; self.infos = None; self.places = {}
        X, Z = w / 2, d / 2
        self.av = lambda s, y, e=0: (s, y, Z + e); self.ar = lambda s, y, e=0: (-s, y, -Z - e)
        self.dr = lambda s, y, e=0: (X + e, y, -s); self.ga = lambda s, y, e=0: (-X - e, y, s)
    # ---- faces
    def face(self, ob, pts, uvs, mat, vers=None, col=None):
        """polygone ; vers = direction de la normale (sinon l'ordre des points est déjà bon, vu de face dans le sens inverse des aiguilles)"""
        pts, uvs = list(pts), list(uvs); cols = list(col) if isinstance(col, list) else [col or (1, 1, 1)] * len(pts)
        if vers is not None:
            a, b, c = pts[0], pts[1], pts[2]; u = [b[i] - a[i] for i in range(3)]; v = [c[i] - a[i] for i in range(3)]
            n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            if sum(n[i] * vers[i] for i in range(3)) < 0: pts, uvs, cols = (l[:1] + l[:0:-1] for l in (pts, uvs, cols))      # même diagonale dessus et dessous
        self.objets.setdefault(ob, []).append((pts, uvs, mat, cols))
    def quad(self, ob, p, nom, vers=None, u=(0, 1), v=(0, 1), col=None):   # bas-gauche, bas-droite, haut-droite, haut-gauche
        self.face(ob, p, [reg(nom, u[0], v[1]), reg(nom, u[1], v[1]), reg(nom, u[1], v[0]), reg(nom, u[0], v[0])], mat_reg(nom), vers, col)
    def pave(self, ob, F, s0, s1, y0, y1, e0, e1, nom='bois', faces='agdhb', col=None):
        """pavé dans un cadre : a avant, v arrière, g, d, h haut, b bas ; le fil du bois suit la longueur"""
        C = lambda s, y, e: F(s, y, e)
        T = {'a': [(s0, y0, e1), (s1, y0, e1), (s1, y1, e1), (s0, y1, e1)], 'v': [(s1, y0, e0), (s0, y0, e0), (s0, y1, e0), (s1, y1, e0)], 'g': [(s0, y0, e0), (s0, y0, e1), (s0, y1, e1), (s0, y1, e0)],
             'd': [(s1, y0, e1), (s1, y0, e0), (s1, y1, e0), (s1, y1, e1)], 'h': [(s0, y1, e1), (s1, y1, e1), (s1, y1, e0), (s0, y1, e0)], 'b': [(s0, y0, e0), (s1, y0, e0), (s1, y0, e1), (s0, y0, e1)]}
        for f in faces:
            p = T[f]; l1, l2 = math.dist(p[0], p[1]), math.dist(p[1], p[2]); u0 = self.R.uniform(0, .3); k = min(1, u0 + max(l1, l2) / 2.4)
            uv = [reg(nom, u0, 1), reg(nom, k, 1), reg(nom, k, 0), reg(nom, u0, 0)]
            if l2 > l1: uv = uv[1:] + uv[:1]
            self.face(ob, [C(*q) for q in p], uv, mat_reg(nom), None, col)
    def poutre(self, ob, a, b, r, nom='bois', col=None, bouts=True):
        """poutre carrée de a à b (4 faces, bouts en option)"""
        L = math.dist(a, b); t = [(b[i] - a[i]) / L for i in range(3)]; h = (0, 1, 0) if abs(t[1]) < .9 else (1, 0, 0)
        cr = lambda p, q: (p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0]); u = cr(h, t); l = math.hypot(*u); u = [c / l for c in u]; v = cr(t, u)
        c4 = [(-r, -r), (r, -r), (r, r), (-r, r)]; P = lambda o, c: tuple(o[i] + u[i] * c[0] + v[i] * c[1] for i in range(3))
        for k in range(4):
            c, d = c4[k], c4[(k + 1) % 4]; n = [u[i] * (c[0] + d[0]) + v[i] * (c[1] + d[1]) for i in range(3)]
            self.face(ob, [P(a, c), P(b, c), P(b, d), P(a, d)], [reg(nom, 0, k / 4), reg(nom, min(1, L / 2.4), k / 4), reg(nom, min(1, L / 2.4), (k + 1) / 4), reg(nom, 0, (k + 1) / 4)], mat_reg(nom), n, col)
        if bouts:
            for o, s in ((a, -1), (b, 1)): self.face(ob, [P(o, c) for c in c4], [reg(nom, .05 * (i in (1, 2)), .2 * (i > 1)) for i in range(4)], mat_reg(nom), [s * x for x in t], col)
    # ---- murs
    def _uvmur(self, s, y, du, mat):
        if mat == 'mur_terre': return (s / 2.4 + du, 1 - .5 * min(.995, max(.004, 1 - y / 2.6)))
        return (s / 2.4 + du, vbrique(y))
    def mur_face(self, F, s0, s1, trous=(), haut=None, du=0.0, y0=SOUB, lignes=(), cols=(), dedans=False, mat=None, fissures=(), ob='murs', teinte=None):
        """mur découpé en panneaux autour des ouvertures (s0, s1, y0, y1) ; haut = [(s, y)...] profil du sommet (cassé, en pente) ; pas de sommet orphelin"""
        mat = mat or self.mur; prof = haut or [(s0, self.h), (s1, self.h)]; ymax = max(y for _, y in prof)
        S = sorted({round(v, 4) for v in [s0, s1, *cols, *[p[0] for p in prof], *[c for t in trous for c in t[:2]], *[c for t in fissures for c in (t, t + 1.2)]] if s0 - 1e-6 <= v <= s1 + 1e-6})
        Y = sorted({round(v, 4) for v in [y0, ymax, *lignes, *[c for t in trous for c in t[2:]], *(FISSURE_Y if fissures else ())] if y0 - 1e-6 <= v <= ymax + 1e-6})
        def sommet(s, cote):
            for k in range(len(prof) - 1):
                (a, ya), (b, yb) = prof[k], prof[k + 1]
                if b - a > 1e-6 and a - 1e-6 <= s <= b + 1e-6 and not (cote > 0 and abs(s - b) < 1e-6) and not (cote < 0 and abs(s - a) < 1e-6): return ya + (yb - ya) * (s - a) / (b - a)
            return prof[-1][1]
        for i in range(len(S) - 1):
            a, b = S[i], S[i + 1]; ha, hb = sommet(a, 1), sommet(b, -1)
            for j in range(len(Y) - 1):
                c, d = Y[j], Y[j + 1]; m = ((a + b) / 2, (c + d) / 2)
                if any(t[0] < m[0] < t[1] and t[2] < m[1] < t[3] for t in trous): continue
                p = [(a, c), (b, c), (b, d), (a, d)]; q = []                      # découpe par le profil du sommet
                f = lambda pt: (ha + (hb - ha) * (pt[0] - a) / (b - a)) - pt[1]
                for k in range(4):
                    A, B = p[k], p[(k + 1) % 4]; fa, fb = f(A), f(B)
                    if fa >= -1e-6: q.append(A)
                    if (fa > 1e-6 and fb < -1e-6) or (fa < -1e-6 and fb > 1e-6): t = fa / (fa - fb); q.append((A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t))
                if len(q) < 3: continue
                fi = next((x for x in fissures if x - 1e-3 < m[0] < x + 1.2 and FISSURE_Y[0] < m[1] < FISSURE_Y[1]), None)
                if fi is not None: uv = [reg('fissure', (s - fi) / 1.2, 1 - (y - FISSURE_Y[0]) / (FISSURE_Y[1] - FISSURE_Y[0])) for s, y in q]; mt = 'mur_terre'
                elif mat == 'suie': uv = [reg('suie', (s * .4) % 1 if False else (s - s0) / (s1 - s0), 1 - y / ymax) for s, y in q]; mt = 'mur_terre'
                else:
                    dec = 12 * RANG if mat == 'mur_brique' and m[1] > HT else 0
                    uv = [((s / 2.4 + du), y / HT - dec) if dec else self._uvmur(s, y, du, mat) for s, y in q]; mt = mat
                    if fissures and mt == 'mur_brique': uv = [(s / 2.4 + (FISSURE_U[0] - fissures[0]) / 2.4, v) for (s, _), (_, v) in zip(q, uv)]   # joints alignés avec le morceau fissuré
                tt = teinte or self.teinte; col = [tuple(x * z for x, z in zip(tt, self.suie(s, y, trous, dedans) if self.suie else (1, 1, 1))) for s, y in q]
                self.face(ob, [F(s, y, 0) for s, y in (q[::-1] if dedans else q)], uv[::-1] if dedans else uv, mt, None, col[::-1] if dedans else col)
    def soubassement(self, F, s0, s1, h=SOUB, bas=-.7, vide=None, e=.07, col=None, bout=None):
        """pierres de lave en saillie + dessus en ciment ; vide = (s0, s1) laissé libre devant la porte"""
        col = col or self.teinte
        for a, b in ([(s0 - e, s1 + e)] if not vide else [(s0 - e, vide[0]), (vide[1], s1 + e)]):
            n = max(1, round((b - a) / 2.3))
            for k in range(n):
                p, q = a + (b - a) * k / n, a + (b - a) * (k + 1) / n; U = lambda s: s / 2.4
                self.face('murs', [F(p, 0, e), F(q, 0, e), F(q, h, e), F(p, h, e)], [(U(p), .004), (U(q), .004), (U(q), SOUB / HT - .004), (U(p), SOUB / HT - .004)], 'mur_brique', None, col)
            self.quad('murs', [F(a, h, e), F(b, h, e), F(b, h, 0), F(a, h, 0)], 'ciment', None, v=(0, .3), col=col)
        if bout: s = s1 + e if bout > 0 else s0 - e; self.face('murs', [F(s, 0, e), F(s, 0, -.24), F(s, h, -.24), F(s, h, e)], [(0, .004), (.13, .004), (.13, .124), (0, .124)], 'mur_brique', [bout * (F(1, 0)[i] - F(0, 0)[i]) for i in range(3)], col); t = s - bout * e; self.quad('murs', [F(s, h, 0), F(s, h, -.24), F(t, h, -.24), F(t, h, 0)], 'ciment', (0, 1, 0), v=(0, .3), col=col)
        self.face('murs', [F(s0 - e, bas, e), F(s1 + e, bas, e), F(s1 + e, 0, e), F(s0 - e, 0, e)], [(0, .12), (2, .12), (2, .004), (0, .004)], 'mur_brique', None, col)
    # ---- ouvertures
    def baie(self, F, t, nom, ferme=True, linteau=True, appui=True, col=None, bois='bois', mat=None, ret=RET, soub=True):
        """ouverture (s0, s1, y0, y1) : fond en retrait, embrasures, linteau, appui de fenêtre ou seuil"""
        s0, s1, y0, y1 = t; o = 'ouvertures'; mt = mat or self.mur; tt = self.teinte
        if ferme: self.quad(o, [F(s0, y0, -ret), F(s1, y0, -ret), F(s1, y1, -ret), F(s0, y1, -ret)], nom, None, col=col)
        for s, g in ((s0, 1), (s1, -1)):
            for a, b, e in ((y0, SOUB, .07), (SOUB, y1, 0)) if y0 < SOUB and soub else ((y0, y1, 0),):
                p = [F(s, a, -ret), F(s, a, e), F(s, b, e), F(s, b, -ret)]; uv = [self._uvmur(x, y, 0, mt) for x, y in ((0, a), (.22, a), (.22, b), (0, b))]
                self.face(o, p if g < 0 else p[::-1], uv if g < 0 else uv[::-1], mt, None, tt)
        self.quad(o, [F(s0, y1, 0), F(s0, y1, -ret), F(s1, y1, -ret), F(s1, y1, 0)], bois, None, col=col)
        if linteau: self.pave(o, F, s0 - .2, s1 + .2, y1, y1 + .16, 0, .045, bois, 'agdhb', col)
        if appui and y0 > SOUB: self.pave(o, F, s0 - .07, s1 + .07, y0 - .08, y0 + .01, -ret, .09, 'ciment', 'agdhb' if ferme else 'avgdhb', tt)
        if not appui and y0 > SOUB: self.quad(o, [F(s0, y0, 0), F(s1, y0, 0), F(s1, y0, -ret), F(s0, y0, -ret)], 'ciment', None, v=(0, .4), col=tt)
        if y0 < SOUB: self.pave(o, F, s0 - .2, s1 + .2, -.5, .07, -ret, .42, 'ciment', 'agdh', tt)
    def volet(self, F, s, y0, y1, cote, angle, larg=.5, nom='volet', col=None, tombe=0.0, base=.05):
        """panneau mince accroché en s ; cote -1 gauche, +1 droite ; angle depuis le mur ; tombe = penché (gond cassé)"""
        t = math.radians(angle); c, sn = math.cos(t), math.sin(t); ep = .03; ct, st = math.cos(tombe), math.sin(tombe)
        def P(l, y, e):   # l le long du panneau, y hauteur depuis le bas
            l2, yy = l * ct - y * st, l * st + y * ct; return F(s + cote * (l2 * c) - cote * sn * e, y0 + yy, base + l2 * sn + c * e)
        h = y1 - y0; av = [P(0, 0, ep), P(larg, 0, ep), P(larg, h, ep), P(0, h, ep)]; ar = [P(0, 0, 0), P(larg, 0, 0), P(larg, h, 0), P(0, h, 0)]; f = lambda q: q if cote > 0 else q[::-1]
        for q, sens in ((av, 1), (ar, -1)):
            p = q if sens * cote > 0 else [q[1], q[0], q[3], q[2]]; self.quad('ouvertures', p, nom, None, col=col)
        self.quad('volets_pres', f([av[1], ar[1], ar[2], av[2]]), 'bois', None, u=(0, .1), col=col); self.quad('volets_pres', f([av[3], av[2], ar[2], ar[3]]), 'bois', None, v=(0, .2), col=col)
        self.quad('volets_pres', f([ar[0], av[0], av[3], ar[3]]), 'bois', None, u=(0, .1), col=col)
    # ---- toit
    def pan(self, bg, bd, hd, hg, u0=0.0, col=None, dessous=True, tranche=True, coins=None, v=(0, 1), ob='toit', bords='', ferme=False):
        """travée de tôle : bas-gauche, bas-droite, haut-droite, haut-gauche, vue du dessus ; u suit la largeur, v toute la pente"""
        L = math.dist(bg, bd); uv = [(u0, 1 - v[1] + .004), (u0 + L / 2.4, 1 - v[1] + .004), (u0 + L / 2.4, 1 - v[0] - .004), (u0, 1 - v[0] - .004)]; ep = .05
        if coins: uv = [(u0 + a / 2.4, min(.996, max(.004, b))) for a, b in coins]
        p = [bg, bd, hd, hg]; ids = [0, 1, 2, 3] if math.dist(hd, hg) > .01 else [0, 1, 2]
        self.face(ob, [p[i] for i in ids], [uv[i] for i in ids], 'toit_tole', (0, 1, 0), col or self.teinte); q = [(x, y - ep, z) for x, y, z in p]
        if dessous: self.face(ob, [q[i] for i in ids], [[reg('dessous', 0, 1), reg('dessous', 1, 1), reg('dessous', 1, 0), reg('dessous', 0, 0)][i] for i in ids], 'menuiserie', (0, -1, 0), col or self.teinte)
        if tranche: self.quad(ob, [q[0], q[1], bd, bg], 'metal', ((bg[0] + bd[0] - hd[0] - hg[0]), 0, (bg[2] + bd[2] - hd[2] - hg[2])), v=(0, .5), col=col or self.teinte)
        for b, i, j in (('g', 0, 3), ('d', 1, 2)):                                     # bords visibles d'une travée voisine d'un trou, ou d'une tôle tombée
            if b in bords or ferme: k = 1 - i; self.quad(ob, [q[i], q[j], p[j], p[i]], 'metal', [p[i][n] - p[k][n] for n in range(3)], v=(0, .5), col=col or self.teinte)
        if ferme: self.quad(ob, [q[3], q[2], p[2], p[3]], 'metal', [p[3][n] - p[0][n] for n in range(3)], v=(0, .5), col=col or self.teinte)
    def faitiere(self, a, b, da, db, col=None):   # da, db : vers le bas des deux pans
        for d in (da, db): self.quad('toit', [tuple(a[i] + d[i] for i in range(3)), tuple(b[i] + d[i] for i in range(3)), (b[0], b[1] + .05, b[2]), (a[0], a[1] + .05, a[2])], 'metal', (0, 1, 0), col=col or self.teinte)
    def rive(self, bas, haut, vers, nom='bois', col=None):   # planche de rive des deux côtés
        q = lambda p, dy, e=0: (p[0] - vers[0] * e, p[1] + dy, p[2] - vers[2] * e); m = (-vers[0], -.4, -vers[2])
        self.quad('toit', [q(bas, -.15), q(haut, -.15), q(haut, 0), q(bas, 0)], nom, vers, col=col); self.quad('toit', [q(bas, -.15), q(haut, -.15), q(haut, -.005, .04), q(bas, -.005, .04)], nom, m, col=col)
    def pierre(self, x, y, z, r, ob='pierres_pres', nom='pierre', col=None):
        a0 = self.R.uniform(0, 1.5); b = [(x + r * math.cos(a0 + k * 1.571), y, z + r * .8 * math.sin(a0 + k * 1.571)) for k in range(4)]; h = (x + r * .1, y + r * .9, z)
        for k in range(4): p = [b[k], b[(k + 1) % 4], h]; self.face(ob, p, [reg(nom, .1 + .2 * k, 1), reg(nom, .3 + .2 * k, 1), reg(nom, .2 + .2 * k, 0)], mat_reg(nom), ((p[0][0] + p[1][0]) / 2 - x, .3, (p[0][2] + p[1][2]) / 2 - z), col)
    def tas(self, x, z, rx, rz, h, n=7, col=None):
        """tas de gravats bas, au contour irrégulier"""
        b = [(x + rx * self.R.uniform(.8, 1.15) * math.cos(6.283 * k / n), -.08, z + rz * self.R.uniform(.8, 1.15) * math.sin(6.283 * k / n)) for k in range(n)]; m = [(x + (p[0] - x) * .5 + self.R.uniform(-.1, .1), h * self.R.uniform(.55, .9), z + (p[2] - z) * .5) for p in b]; c = (x, h, z)
        U = lambda p: reg('gravats', min(1, max(0, .5 + (p[0] - x) / rx * .42)), min(1, max(0, .5 + (p[2] - z) / rz * .42)))
        for k in range(n): j = (k + 1) % n; self.face('gravats', [b[k], b[j], m[j], m[k]], [U(q) for q in (b[k], b[j], m[j], m[k])], 'mur_terre', (0, 1, 0), col); self.face('gravats', [m[k], m[j], c], [U(q) for q in (m[k], m[j], c)], 'mur_terre', (0, 1, 0), col)
    def touffe(self, x, z, l, h):
        a = self.R.uniform(0, 3.14)
        for k in range(2): dx, dz = math.cos(a + k * 1.57) * l, math.sin(a + k * 1.57) * l; self.face('herbes_pres', [(x - dx, -.06, z - dz), (x + dx, -.06, z + dz), (x + dx, h, z + dz), (x - dx, h, z - dz)], [(0.02, .02), (.98, .02), (.98, .98), (.02, .98)], 'touffe')
    # ---- fin
    def tourner(self):
        """la droite (+x) devient la façade (+z)"""
        t = lambda p: (-p[2], p[1], p[0])
        for fs in self.objets.values():
            for i, (p, u, m, c) in enumerate(fs): fs[i] = ([t(q) for q in p], u, m, c)
        self.boites = [(-z, x, hz, hx, h) for x, z, hx, hz, h in self.boites]; self.cercles = [(-z, x, r) for x, z, r in self.cercles]; x0, x1, z0, z1 = self.pied; self.pied = [-z1, -z0, x0, x1]
    def exporter(self):
        d = os.path.join(DECORS, self.nom); base = os.path.basename(self.nom); os.makedirs(d, exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True); mats = {}; total = {}
        utiles = [n for n in TEXTURES if any(f[2] == n for fs in self.objets.values() for f in fs)]
        for n in utiles:
            m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 1; t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEXTURES[n], n + '.png'))
            vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Teinte'; mx = nt.nodes.new('ShaderNodeVectorMath'); mx.operation = 'MULTIPLY'; nt.links.new(t.outputs['Color'], mx.inputs[0]); nt.links.new(vc.outputs['Color'], mx.inputs[1]); nt.links.new(mx.outputs[0], b.inputs['Base Color'])
            if n in ('touffe', 'feuillages', 'plantes'): nt.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
            mats[n] = m
        for nom, fs in self.objets.items():
            vs, idx, polys = [], {}, []
            for p, *_ in fs:
                q = []
                for v in p:
                    k = tuple(round(c, 4) for c in v)
                    if k not in idx: idx[k] = len(vs); vs.append((v[0], -v[2], v[1]))
                    q.append(idx[k])
                polys.append(q); total[nom] = total.get(nom, 0) + len(p) - 2
            me = bpy.data.meshes.new(nom); me.from_pydata(vs, [], polys); assert len(me.polygons) == len(fs), nom
            for n in utiles: me.materials.append(mats[n])
            me.uv_layers.new(name='UVMap'); me.color_attributes.new('Teinte', 'FLOAT_COLOR', 'CORNER'); uv, ca = me.uv_layers['UVMap'], me.color_attributes['Teinte']   # relus après création : l'ajout d'une couche déplace les autres
            for po, (p, u, mt, cs) in zip(me.polygons, fs):
                po.material_index = utiles.index(mt)
                for li, c, k in zip(po.loop_indices, u, cs): uv.data[li].uv = c; ca.data[li].color = (*(max(0, x) ** 2.2 for x in k), 1)      # le format .glb garde des teintes linéaires
            ob = bpy.data.objects.new(nom, me); ob.location = self.places.get(nom, (0, 0, 0)); bpy.context.scene.collection.objects.link(ob)
        bpy.ops.export_scene.gltf(filepath=os.path.join(d, base + '.glb'), export_format='GLB', export_yup=True, export_image_format='NONE', export_animations=False, export_vertex_color='ACTIVE')
        bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(d, base + '.blend'), compress=True)
        json.dump(self.infos or {'boites': self.boites, 'cercles': self.cercles, 'pied': self.pied, 'triangles': sum(total.values())}, open(os.path.join(d, base + '.json'), 'w'))
        print('MAISON', self.nom, sum(total.values()), 'triangles', total, flush=True)
