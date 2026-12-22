"""Pack 02 : plantes de Kivunda. /tmp/bpyenv/bin/python outils/blender/vegetation.py [bananiers grands_arbres petits_arbres buissons herbes plantes bords_routes]
Un fichier .blend et .glb par famille (decors/vegetation/<famille>/), un objet par modèle et par distance : « bananier_adulte__1 ».
  __1 : à moins de 48 m ; __2 : de loin ; __3 : à moins de 20 m seulement (petites herbes) ; __0 : toujours. 1 unité = 1 m, pied à l'origine.
Les teintes (attribut « Teinte ») portent la lumière : clair en haut et dehors, sombre en bas et au cœur. Nouvelle variante : copier une fonction, changer graine et tailles."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from maison_outils import Maison
from textures_vegetation2 import CASES
def add(a, b, k=1): return tuple(a[i] + b[i] * k for i in range(3))
def croix(p, q): return (p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0])
def unit(v): l = math.sqrt(sum(c * c for c in v)) or 1; return tuple(c / l for c in v)
def uv(case, u, v): _, x0, y0, x1, y1 = CASES[case]; return ((x0 + .6 + (x1 - x0 - 1.2) * u) / 256, 1 - (y0 + .6 + (y1 - y0 - 1.2) * v) / 256)
gris = lambda k, t=(1, 1, 1): tuple(max(.05, min(1, k * c)) for c in t)

class Famille(Maison):
    def __init__(self, nom, graine): super().__init__('vegetation/' + nom, 1, 1, 1, graine); self.infos = {}; self.n = 0; self.ob = None
    def modele(self, nom, rayon=0.0, ombre=0.0, lod=1):
        """nouveau modèle (ou autre distance du même) ; rayon = tronc qui arrête le joueur, ombre = rayon de l'ombre au sol"""
        if nom not in self.infos: self.infos[nom] = {'rayon': rayon, 'ombre': ombre, 'triangles': {}}; self.n += 1
        self.ob = '%s__%d' % (nom, lod); self.places[self.ob] = ((self.n - 1) * 5.0, 8.0 if lod == 2 else 0, 0); self.objets[self.ob] = []; self.nom_, self.lod_ = nom, lod
    def q(self, p, case, c, u=(0, 1), v=(0, 1)):          # bas-gauche, bas-droite, haut-droite, haut-gauche ; c = teinte ou 4 teintes
        self.face(self.ob, p, [uv(case, u[0], v[1]), uv(case, u[1], v[1]), uv(case, u[1], v[0]), uv(case, u[0], v[0])], CASES[case][0], None, c if isinstance(c, list) else [c] * 4)
        t = self.infos[self.nom_]['triangles']; t[self.lod_] = t.get(self.lod_, 0) + 2
    def tronc(self, pts, rayons, n, case='ecorce', k=(.62, 1.0), t=(1, 1, 1)):
        """tube qui suit les points ; l'écorce fait le tour une fois"""
        L = [0]; [L.append(L[-1] + math.dist(a, b)) for a, b in zip(pts, pts[1:])]; an = []
        for i, p in enumerate(pts):
            d = unit(add(pts[min(i + 1, len(pts) - 1)], pts[max(i - 1, 0)], -1)); x = unit(croix((0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0), d)); z = croix(x, d)
            an.append([add(add(p, x, rayons[i] * math.cos(6.2832 * j / n)), z, rayons[i] * math.sin(6.2832 * j / n)) for j in range(n)])
        for i in range(len(pts) - 1):
            for j in range(n):
                m = (j + 1) % n; f = lambda y, j: gris((k[0] + (k[1] - k[0]) * y / L[-1]) * (.86 + .14 * math.cos(6.2832 * j / n - .8)), t)
                self.q([an[i][m], an[i][j], an[i + 1][j], an[i + 1][m]], case, [f(L[i], j + 1), f(L[i], j), f(L[i + 1], j), f(L[i + 1], j + 1)], ((j + 1) / n, j / n), (1 - L[i + 1] / L[-1], 1 - L[i] / L[-1]))
    def carte(self, c, nor, w, h, case, teinte, roulis=0.0):
        """plan de feuillage ; teinte(point) donne la lumière de chaque coin"""
        nor = unit(nor); a = unit(croix((0, 1, 0), nor)) if abs(nor[1]) < .95 else (1, 0, 0); b = croix(nor, a); cr, sr = math.cos(roulis), math.sin(roulis)
        a, b = add(tuple(x * cr for x in a), b, sr), add(tuple(x * cr for x in b), a, -sr); P = [add(add(c, a, sx * w), b, sy * h) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; self.q(P, case, [teinte(p) for p in P])
    def houppier(self, masses, cartes, taille, case, sombre=.50, clair=1.0, t=(1, 1, 1), bas=-.35):
        """couronne faite de plusieurs masses (x, y, z, rx, ry, rz) ; les plans sont posés sur leur surface, un peu en désordre"""
        R = self.R; y0 = min(m[1] - m[4] for m in masses); y1 = max(m[1] + m[4] for m in masses); aire = [m[3] * m[4] + m[3] * m[5] for m in masses]; tot = sum(aire); cx = sum(m[0] for m in masses) / len(masses); cz = sum(m[2] for m in masses) / len(masses); rt = max(math.hypot(m[0] - cx, m[2] - cz) + m[3] for m in masses)
        def lum(p): h = (p[1] - y0) / (y1 - y0); e = math.hypot(p[0] - cx, p[2] - cz) / rt; return gris((sombre + (clair - sombre) * max(0, min(1, .72 * h + .30 * e))) * R.uniform(.93, 1.05), t)
        for m, a in zip(masses, aire):
            n = max(3, round(cartes * a / tot)); a0 = R.uniform(0, 6.28)
            for i in range(n):
                y = bas + (.97 - bas) * (i + .5) / n; r = math.sqrt(1 - y * y); th = a0 + i * 2.39996; d = (r * math.cos(th), y, r * math.sin(th)); e = R.uniform(.62, .86); c = (m[0] + d[0] * m[3] * e, m[1] + d[1] * m[4] * e, m[2] + d[2] * m[5] * e)
                nor = add(d, (R.uniform(-.7, .7), R.uniform(-.2, .7), R.uniform(-.7, .7))); s = taille * R.uniform(.85, 1.2); self.carte(c, nor, s, s * R.uniform(.8, 1), case if isinstance(case, str) else R.choice(case), lum, R.uniform(-.5, .5))
    def palme(self, o, az, el, L, larg, courbe, nseg, case, k=1.0, t=(1, 1, 1), pli=.38, torsion=0.0):
        """grande feuille arquée (bananier, taro, maïs) : deux moitiés pliées le long de la nervure"""
        R = self.R; dx, dz = math.cos(az), math.sin(az); cote = (-dz, 0, dx); p = o; pts = [o]; e = el; angles = [el]
        for i in range(nseg): p = add(p, (dx * math.cos(e), math.sin(e), dz * math.cos(e)), L / nseg); pts.append(p); e -= courbe / nseg * (.6 + .8 * (i + 1) / nseg); angles.append(e)
        def bord(i, s):
            e = angles[i]; h = (-dx * math.sin(e), math.cos(e), -dz * math.sin(e)); to = torsion * i / nseg; return add(add(pts[i], cote, s * larg * math.cos(pli + s * to)), h, larg * math.sin(pli + s * to))
        for i in range(nseg):
            u0, u1 = i / nseg, (i + 1) / nseg; f = lambda u, m: gris(k * (.62 + .42 * min(1, u * 1.8)) * m, t)
            self.demi(pts[i], pts[i + 1], bord(i + 1, 1), bord(i, 1), case, u0, u1, 1, f)
            self.demi(pts[i], pts[i + 1], bord(i + 1, -1), bord(i, -1), case, u0, u1, 0, f)
    def demi(self, a, b, c, d, case, u0, u1, v, f):
        self.face(self.ob, [a, b, c, d], [uv(case, u0, .5), uv(case, u1, .5), uv(case, u1, v), uv(case, u0, v)], CASES[case][0], None, [f(u0, .9), f(u1, .9), f(u1, 1.06 if v else .94), f(u0, 1.0 if v else .9)]); t = self.infos[self.nom_]['triangles']; t[self.lod_] = t.get(self.lod_, 0) + 2
    def touffe(self, l, h, n, case, k=1.0, t=(1, 1, 1), x=0, z=0, penche=.12):
        a = self.R.uniform(0, 3.14)
        for i in range(n):
            a += 3.1416 / n; dx, dz = math.cos(a) * l, math.sin(a) * l; px, pz = self.R.uniform(-penche, penche) * h, self.R.uniform(-penche, penche) * h
            self.q([(x - dx, -.05, z - dz), (x + dx, -.05, z + dz), (x + dx + px, h, z + dz + pz), (x - dx + px, h, z - dz + pz)], case, [gris(.70 * k, t)] * 2 + [gris(k, t)] * 2)

def bananiers():
    F = Famille('bananiers', 11); R = F.R
    def pied(nom, h, r, feuilles, L, larg, nseg, sec=0, mortes=0, penche=.05, k=1.0, regime=False, loin=6):
        F.modele(nom, r + .05, L * .8); az0 = R.uniform(0, 6.28); som = (h * penche, h, h * penche * .5); F.tronc([(0, -.2, 0), (h * penche * .3, h * .5, 0), som], [r * 1.25, r, r * .62], 5, 'tronc_bananier', (.7, 1.0)); garde = []
        for i in range(feuilles):
            q = i / max(1, feuilles - 1); el = 1.36 - 1.02 * q + R.uniform(-.10, .10); az = az0 + i * 2.39996; l = L * (R.uniform(.88, 1.08) if i else .8); co = .75 + 1.35 * q + R.uniform(-.15, .2); s = i >= feuilles - sec
            a = (add(som, (0, -.12 - .30 * q * r * 4, 0)), az, el, l, larg * R.uniform(.88, 1.08), co, nseg, 'bananier_sec' if s else 'bananier', k * (1.0 - .20 * q) * R.uniform(.92, 1.05), (1, 1, 1), .36, R.uniform(-.25, .25)); garde.append(a); F.palme(*a)
        for i in range(mortes): F.palme(add(som, (0, -.3 - .15 * i, 0)), az0 + 1.3 + i * 2.6, -.75, L * .62, larg * .6, .75, 2, 'bananier_sec', .78, (.86, .76, .62), .75)
        if regime: a = az0 + .9; ca, sa = math.cos(a), math.sin(a); F.tronc([som, add(som, (ca * .55, .02, sa * .55)), add(som, (ca * .75, -.85, sa * .75))], [.05, .11, .15], 3, 'tronc_bananier', (.75, 1.0), (.80, 1.0, .52))
        F.modele(nom, lod=2); F.tronc([(0, -.2, 0), som], [r * 1.2, r * .7], 3, 'tronc_bananier', (.7, 1.0))
        for a in garde[:loin]: F.palme(*a[:6], 2, *a[7:])
    pied('bananier_jeune', .85, .075, 5, 1.45, .29, 2, k=1.04, loin=4)
    pied('bananier_adulte', 2.5, .15, 8, 2.85, .50, 3, sec=1, mortes=1)
    pied('bananier_dense', 2.9, .17, 11, 3.05, .52, 3, sec=1, mortes=2, penche=-.04, regime=True, loin=7)
    pied('bananier_abime', 2.2, .15, 6, 2.5, .46, 3, sec=5, mortes=3, penche=.13, k=.94, loin=5)
    return F

def grands_arbres():
    F = Famille('grands_arbres', 23); R = F.R
    def arbre(nom, tronc, rayons, branches, masses, cartes, taille, case, t=(1, 1, 1), loin=9, tl=1.0, sombre=.48, ombre=None):
        F.modele(nom, rayons[0], ombre or max(math.hypot(m[0], m[2]) + m[3] for m in masses) * .9); F.tronc(tronc, rayons, 5)
        for p, q, r in branches: m = add(add(p, q), (0, 0, 0)); m = tuple(c / 2 for c in m); F.tronc([p, (m[0], m[1] - .15 * math.dist(p, q) * .5, m[2]), q], [r, r * .75, r * .4], 3, k=(.72, .8))
        F.houppier(masses, cartes, taille, case, sombre, t=t); F.modele(nom, lod=2); F.tronc([tronc[0], tronc[-1]], [rayons[0], rayons[-1]], 3); F.houppier(masses, loin, taille * 1.75 * tl, case, sombre, .96, t)
    arbre('arbre_large', [(0, -.3, 0), (.1, 1.4, .05), (.05, 3.2, 0)], [.50, .36, .30], [((.05, 2.9, 0), (2.7, 5.0, .8), .20), ((.05, 3.0, 0), (-2.5, 5.2, 1.2), .19), ((.05, 3.1, 0), (.4, 5.4, -2.6), .18), ((.05, 2.6, 0), (.2, 4.6, 2.6), .16)],
          [(0, 6.2, 0, 2.7, 1.7, 2.7), (2.9, 5.3, .8, 2.1, 1.3, 2.0), (-2.8, 5.5, 1.3, 2.1, 1.35, 2.0), (.4, 5.5, -2.8, 2.1, 1.3, 2.0), (.3, 5.0, 2.7, 1.8, 1.1, 1.8)], 50, 1.30, 'sombre', loin=11)
    arbre('arbre_rond', [(0, -.3, 0), (.05, 1.6, 0), (0, 3.6, .05)], [.32, .25, .18], [((0, 2.5, 0), (1.3, 3.9, .5), .11), ((0, 2.8, 0), (-1.1, 4.2, .7), .10), ((0, 3.0, 0), (.1, 4.4, -1.2), .10)],
          [(0, 5.2, 0, 2.2, 1.9, 2.2), (.9, 4.2, .6, 1.6, 1.2, 1.6), (-1.0, 4.4, -.4, 1.6, 1.2, 1.6)], 42, 1.12, 'clair', loin=9)
    arbre('arbre_eleve', [(0, -.3, 0), (.12, 3.2, 0), (-.08, 6.4, .1), (.05, 8.6, 0)], [.36, .27, .20, .10], [((-.05, 5.8, .1), (1.4, 7.0, .4), .09), ((-.05, 6.4, .1), (-1.3, 7.7, -.4), .08), ((0, 7.2, 0), (.3, 8.6, 1.1), .07)],
          [(1.2, 7.1, .4, 1.35, .9, 1.35), (-1.1, 7.9, -.4, 1.4, 1.0, 1.4), (.3, 8.8, .8, 1.4, 1.0, 1.4), (0, 10.0, 0, 1.3, 1.3, 1.3)], 40, .98, 'fin', loin=9)
    arbre('arbre_irregulier', [(0, -.3, 0), (.35, 1.3, .1), (1.05, 2.7, .1), (1.3, 3.8, -.1)], [.34, .27, .22, .15], [((.7, 2.0, .1), (-1.3, 4.0, .5), .14), ((1.05, 2.7, .1), (3.1, 4.3, .5), .13), ((1.25, 3.5, 0), (1.6, 5.4, -1.0), .11)],
          [(-1.6, 4.5, .6, 1.5, .95, 1.4), (3.2, 4.7, .5, 1.5, .9, 1.4), (1.5, 6.0, -.7, 1.9, 1.25, 1.8), (.7, 5.0, 1.0, 1.1, .7, 1.1)], 42, 1.05, ('clair', 'clair', 'fin'), (1, .97, .88), loin=9)
    return F

def petits_arbres():
    F = Famille('petits_arbres', 31)
    def petit(nom, tronc, rayons, masses, cartes, taille, case, t=(1, 1, 1), br=(), loin=4, ombre=.9, tuteur=False):
        F.modele(nom, rayons[0] + .04, ombre); F.tronc(tronc, rayons, 4); [F.tronc([a, b], [.05, .025], 3, k=(.7, .8)) for a, b in br]; F.houppier(masses, cartes, taille, case, .55, t=t)
        if tuteur: F.tronc([(.22, -.2, .05), (.16, 1.25, .05)], [.03, .025], 3, k=(.9, 1))
        F.modele(nom, lod=2); F.tronc([tronc[0], tronc[-1]], [rayons[0], rayons[-1]], 3); F.houppier([masses[0]], loin, taille * 1.45, case, .55, .96, t)
    petit('arbre_jeune', [(0, -.2, 0), (.05, 1.0, 0), (0, 2.1, .05)], [.07, .055, .03], [(0, 2.5, 0, .75, .8, .75), (.3, 1.9, .2, .5, .4, .5)], 13, .55, 'clair', ombre=.8)
    petit('arbre_fruitier', [(0, -.2, 0), (.06, .8, 0), (0, 1.5, 0)], [.15, .12, .09], [(0, 2.4, 0, 1.35, 1.0, 1.35), (.7, 2.0, .4, .9, .65, .9), (-.7, 2.1, -.3, .9, .7, .9)], 22, .82, 'sombre', (1.0, 1.0, .92), [((0, 1.2, 0), (.8, 2.0, .3)), ((0, 1.3, 0), (-.7, 2.1, -.2))], 5, 1.4)
    petit('arbre_plante', [(0, -.2, 0), (0, 1.35, 0)], [.035, .02], [(0, 1.55, 0, .42, .5, .42)], 8, .38, 'fin', ombre=.45, tuteur=True, loin=3)
    petit('arbre_sauvage', [(0, -.2, 0), (.18, .9, .05), (.10, 1.9, .2)], [.09, .07, .04], [(.2, 2.6, .3, .85, .7, .8), (-.7, 1.8, 0, .65, .45, .6), (.9, 1.9, -.2, .6, .4, .6)], 18, .62, ('fin', 'fin', 'sec'), (1, .98, .88), [((.15, .8, 0), (-.6, 1.7, 0)), ((.17, 1.0, .05), (.85, 1.8, -.15))], ombre=1.0)
    return F

def buissons():
    F = Famille('buissons', 41)
    def b(nom, masses, cartes, taille, case, t=(1, 1, 1), br=(), ombre=.9, sombre=.46):
        F.modele(nom, 0, ombre); [F.tronc([(0, -.1, 0), a], [.035, .015], 3, k=(.65, .85)) for a in br]; F.houppier(masses, cartes, taille, case, sombre, t=t, bas=-.1); F.modele(nom, lod=2); F.houppier([masses[0]], 3, taille * 1.5, case, sombre, .95, t, bas=0)
    b('buisson_rond', [(0, .45, 0, .55, .5, .55), (.3, .35, .2, .35, .3, .35)], 10, .45, 'clair', ombre=.8)
    b('buisson_bas', [(0, .30, 0, .9, .32, .8), (.7, .25, .3, .55, .25, .5), (-.7, .28, -.2, .55, .28, .5)], 13, .52, 'sombre', ombre=1.3)
    b('buisson_dense', [(0, .75, 0, .85, .75, .8), (.7, .5, .35, .6, .5, .55), (-.55, .55, -.4, .6, .55, .6)], 18, .62, ('sombre', 'clair'), ombre=1.25)
    b('buisson_sauvage', [(.15, 1.0, 0, .75, .5, .7), (-.5, .75, .35, .45, .35, .45), (.55, .65, -.4, .4, .3, .4)], 12, .50, 'fin', (1, 1, .92), [(.55, 1.15, .1), (-.6, .95, .4), (.1, 1.3, -.45), (.6, .75, -.45)], 1.0)
    b('buisson_sec', [(0, .5, 0, .6, .45, .6), (.4, .4, -.2, .4, .3, .4)], 10, .45, ('sec', 'sec', 'fin'), (1, .95, .85), [(.4, .8, .2), (-.45, .7, -.2)], .8)
    return F

def herbes():
    F = Famille('herbes', 53)
    for nom, l, h, n, case, k, t, lod in (('herbe_courte', .34, .26, 2, 'herbe', .95, (1, 1, 1), 3), ('herbe_touffe', .42, .46, 3, 'herbe', .95, (.97, 1, .92), 3), ('herbe_jaune', .38, .38, 2, 'herbe', 1.0, (1.0, .92, .62), 3), ('herbe_seche', .40, .42, 3, 'herbe_seche', .98, (1, 1, 1), 3),
                                          ('herbe_haute', .50, 1.15, 3, 'herbe_haute', .95, (1, 1, 1), 1), ('herbe_haute_seche', .45, 1.0, 3, 'herbe_haute', 1.0, (1.0, .86, .60), 1)):
        F.modele(nom, lod=lod); F.touffe(l, h, n, case, k, t)
    F.modele('herbe_massif'); [F.touffe(.5, h, 2, 'herbe_haute', k, t, x, z) for x, z, h, k, t in ((0, 0, 1.4, .95, (1, 1, .95)), (.55, .25, 1.1, .88, (1, .97, .85)), (-.45, .35, 1.0, .92, (.95, 1, .9)))]; F.touffe(.45, .45, 2, 'herbe', .85, (1, 1, 1), .1, -.45)
    F.modele('herbe_ecrasee', lod=3)
    for i in range(4): a = i * 1.571 + .3; dx, dz = math.cos(a), math.sin(a); F.q([(-dz * .28, .02, dx * .28), (dz * .28, .02, -dx * .28), (dx * .55 + dz * .34, .10, dz * .55 - dx * .34), (dx * .55 - dz * .34, .10, dz * .55 + dx * .34)], 'herbe' if i % 2 else 'herbe_seche', [gris(.6)] * 2 + [gris(.9, (1, .95, .8))] * 2)
    return F

def plantes():
    F = Famille('plantes', 67); R = F.R
    F.modele('taro'); [F.palme((0, .02, 0), i * 2.4, 1.15 - .12 * i, .72, .20, 1.5, 2, 'bananier', .95 - .05 * i, (.92, 1, .95), .30) for i in range(5)]
    F.modele('mais'); F.tronc([(0, -.05, 0), (.03, 1.75, 0)], [.03, .015], 3, 'tronc_bananier', (.8, 1), (.95, 1, .8)); [F.palme((.01, .35 + .27 * i, 0), i * 3.0 + .2, .95, .85, .075, 1.9, 2, 'bananier', .95, (1, 1, .85), .5) for i in range(5)]; F.q([(-.13, 1.6, 0), (.17, 1.6, 0), (.17, 2.0, 0), (-.13, 2.0, 0)], 'herbe_seche', gris(1))
    F.modele('manioc'); F.tronc([(0, -.05, 0), (.06, 1.0, .03)], [.03, .018], 3, k=(.7, .9)); [F.carte((.06 + .22 * math.cos(i * 2.1), 1.05 + .16 * (i % 2) - .08 * i, .22 * math.sin(i * 2.1)), (math.cos(i * 2.1) * .6, 1, math.sin(i * 2.1) * .6), .42, .42, 'manioc', lambda p: gris(.72 + .28 * min(1, p[1] / 1.3)), i) for i in range(5)]
    F.modele('haricots'); [F.touffe(.30, .42, 2, 'haricot', .95, (1, 1, 1), x, 0) for x in (-.55, 0, .55)]
    F.modele('fleurs'); F.houppier([(0, .34, 0, .32, .32, .32)], 6, .28, 'haricot', .55, bas=0)
    F.modele('plante_mur'); [F.carte((x, h, .06), (.15 * x, .25, 1), w, h, c, lambda p: gris(.55 + .42 * min(1, p[1])), 0) for x, h, w, c in ((-.45, .32, .36, 'haricot'), (.05, .42, .42, 'fin'), (.5, .30, .34, 'haricot'))]; F.touffe(.34, .34, 2, 'herbe', .85, (1, 1, 1), .1, .28)
    F.modele('plante_large'); [F.palme((0, .02, 0), i * 1.9, .95 - .06 * i, .55, .13, 1.7, 2, 'bananier', 1.0 - .05 * i, (1, .98, .80), .35) for i in range(6)]
    return F

def bords_routes():
    F = Famille('bords_routes', 71)
    F.modele('bord_herbes'); [F.touffe(l, h, 2, c, k, t, x, z) for x, z, l, h, c, k, t in ((-1.0, .1, .42, .40, 'herbe', .9, (1, 1, 1)), (-.3, -.15, .46, .75, 'herbe_haute', .9, (1, .95, .8)), (.45, .12, .40, .34, 'herbe_seche', .95, (1, 1, 1)), (1.05, -.1, .42, .50, 'herbe', .92, (1, .95, .75)))]
    F.modele('bord_fourre'); F.touffe(.5, .95, 2, 'herbe_haute', .9, (1, .96, .82), -.7, .1); F.houppier([(.1, .42, 0, .55, .42, .5)], 7, .45, 'fin', .48, t=(1, 1, .92), bas=0); F.touffe(.42, .45, 2, 'herbe', .88, (1, 1, 1), .85, .2)
    F.modele('branche_tombee'); F.tronc([(-.95, .05, 0), (-.1, .09, .10), (.8, .05, -.05)], [.055, .045, .02], 3, k=(.8, .9)); F.tronc([(-.1, .08, .1), (.45, .22, .55)], [.03, .012], 3, k=(.8, .9)); F.carte((.75, .10, 0), (.1, 1, .05), .42, .34, 'sec', lambda p: gris(.85), .4); F.carte((.45, .2, .55), (.3, 1, .2), .34, .30, 'sec', lambda p: gris(.9), 1.4)
    F.modele('pousse'); F.tronc([(0, -.05, 0), (.03, .55, 0)], [.018, .01], 3); F.houppier([(.03, .62, 0, .22, .25, .22)], 5, .24, 'fin', .6, bas=0); F.touffe(.28, .26, 2, 'herbe', .9)
    return F
TOUTES = {f.__name__: f for f in (bananiers, grands_arbres, petits_arbres, buissons, herbes, plantes, bords_routes)}
if __name__ == '__main__':
    for k in (sys.argv[1:] or list(TOUTES)):
        F = TOUTES[k](); F.exporter(); print('\n'.join('  %-20s %s' % (n, i['triangles']) for n, i in F.infos.items()))
