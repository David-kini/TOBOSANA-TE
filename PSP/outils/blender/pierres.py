"""Pack 03 : pierres et petits débris. /tmp/bpyenv/bin/python outils/blender/pierres.py -> decors/sols/pierres/pierres.blend, .glb, .json
Un objet par modèle : « pierre_petite__3 » (3 = visible à moins de 20 m du morceau, 1 = à moins de 48 m). 1 unité = 1 m ; la base passe sous le sol, rien ne flotte.
La pierre prend le grain de la texture de terre du jeu (déjà en mémoire) et sa couleur dans l'attribut « Teinte »."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import maison_outils as mo
from vegetation import Famille, gris
T = os.path.join(mo.DECORS, 'sols', 'textures'); mo.TEXTURES['sol'] = T
LAVE, LATERITE, CLAIRE = (.46, .43, .41), (.56, .41, .32), (.56, .49, .42)
class Pierres(Famille):
    def __init__(self): super().__init__('pierres', 303); self.nom = 'sols/pierres'
    def facette(self, p, mat, c, vers):
        self.face(self.ob, p, [((q[0] + q[1] * .6) / .9, (q[2] + q[1] * .6) / .9) for q in p], mat, vers, c); t = self.infos[self.nom_]['triangles']; t[self.lod_] = t.get(self.lod_, 0) + len(p) - 2
    def pierre(self, x, z, r, h, n=5, ton=LAVE, plat=.6, rz=.8, enfoui=.06):
        """bloc : pied évasé sous le sol, épaule, dessus un peu de travers ; clair dessus, sombre et rougi de terre en bas"""
        R = self.R; a0 = R.uniform(0, 6.28); P = lambda k, q, y: (x + math.cos(a0 + 6.283 * k / n) * r * q * J[k], y, z + math.sin(a0 + 6.283 * k / n) * r * rz * q * J[k]); J = [R.uniform(.78, 1.18) for _ in range(n)]
        bas = [P(k, 1.0, -enfoui) for k in range(n)]; ep = [P(k, .92 * R.uniform(.9, 1.05), h * R.uniform(.38, .62)) for k in range(n)]; ht = [P(k, plat * R.uniform(.7, 1.1), h * R.uniform(.86, 1.08)) for k in range(n)]; f = lambda k, t=(1, 1, 1): gris(k * R.uniform(.9, 1.08), tuple(a * b for a, b in zip(ton, t)))
        for k in range(n):
            m = (k + 1) % n; v = (math.cos(a0 + 6.283 * (k + .5) / n), .3, math.sin(a0 + 6.283 * (k + .5) / n)); b, e, d = f(.62, (1.18, .92, .78)), f(1.0), f(1.30); self.facette([bas[k], bas[m], ep[m], ep[k]], 'sol', [b, b, e, e], v)
            if h > .10: self.facette([ep[k], ep[m], ht[m], ht[k]], 'sol', [e, e, d, d], (v[0], 1, v[2]))
        top = ht if h > .10 else ep; self.facette(top, 'sol', [f(1.42 if ton is not CLAIRE else 1.12)] * n, (0, 1, 0))
    def brique(self, x, z, s, yaw, pen):
        c, sn, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pen), math.sin(pen); a, b, h = .11 * s, .055 * s, .06; Q = lambda u, y, w: (x + (u * cp - y * sp) * c + w * sn, .015 + u * sp + y * cp, z - (u * cp - y * sp) * sn + w * c); k = self.R.uniform(.8, 1.05)
        for p, v, e in (([Q(-a, h, b), Q(a, h, b), Q(a, h, -b), Q(-a, h, -b)], (0, 1, 0), 1.1), ([Q(-a, -.05, b), Q(a, -.05, b), Q(a, h, b), Q(-a, h, b)], (sn, 0, c), .8), ([Q(a, -.05, -b), Q(-a, -.05, -b), Q(-a, h, -b), Q(a, h, -b)], (-sn, 0, -c), .7), ([Q(a, -.05, b), Q(a, -.05, -b), Q(a, h, -b), Q(a, h, b)], (c, 0, -sn), .75), ([Q(-a, -.05, -b), Q(-a, -.05, b), Q(-a, h, b), Q(-a, h, -b)], (-c, 0, sn), .75)): self.facette(p, 'sol', [gris(k * e, (.72, .36, .25))] * 4, v)
def tout():
    F = Pierres()
    F.modele('pierre_petite', lod=3); F.pierre(0, 0, .13, .09, 5, LATERITE)
    F.modele('pierre_moyenne', lod=1); F.pierre(0, 0, .34, .30, 6, LAVE)
    F.modele('pierre_plate', lod=3); F.pierre(0, 0, .30, .09, 6, CLAIRE)
    F.modele('pierre_enterree', lod=3); F.pierre(0, 0, .30, .12, 6, LAVE, .55, .7, .10)
    F.modele('cailloux', lod=3); [F.pierre(x, z, r, r * .7, 4, t) for x, z, r, t in ((0, 0, .075, LAVE), (.24, .10, .05, CLAIRE), (-.16, .20, .06, LATERITE), (.08, -.24, .045, LAVE))]
    F.modele('gravier_amas', lod=3); F.pierre(0, 0, .42, .11, 7, LATERITE, .45, .8); [F.pierre(math.cos(a) * d, math.sin(a) * d, r, r * .8 + .05, 4, t) for a, d, r, t in ((.3, .22, .08, LAVE), (2.0, .30, .07, CLAIRE), (3.6, .18, .09, LAVE), (5.0, .42, .06, CLAIRE))]
    F.modele('briques', lod=3); [F.brique(x, z, s, y, p) for x, z, s, y, p in ((0, 0, 1.1, .3, .12), (.27, .14, .8, 1.5, -.2), (-.18, .24, .55, 2.4, .3))]
    F.modele('racines', lod=3)
    for a, l in ((.2, 1.0), (1.9, .8), (3.3, 1.15), (4.7, .75)): c, s = math.cos(a), math.sin(a); c2, s2 = math.cos(a + .35), math.sin(a + .35); F.tronc([(c * .12, .13, s * .12), (c * l * .55, .035, s * l * .55), (c2 * l, -.05, s2 * l)], [.055, .035, .012], 3, k=(.78, .95), t=(.95, .88, .80))
    F.modele('brindilles', lod=3); [F.tronc([(x, .015, z), (x + math.cos(a) * l, .03, z + math.sin(a) * l)], [.014, .007], 3, k=(.85, 1)) for x, z, a, l in ((-.3, 0, .3, .62), (.1, .2, 2.2, .45), (0, -.15, -.7, .5))]; F.carte((.12, .02, .05), (.06, 1, .04), .24, .20, 'sec', lambda p: gris(.86), .6)
    return F
if __name__ == '__main__': F = tout(); F.exporter(); print('\n'.join('  %-18s %s' % (n, i['triangles']) for n, i in F.infos.items()))
