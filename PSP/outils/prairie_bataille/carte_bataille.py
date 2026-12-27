"""La prairie au crépuscule agrandie pour la mission 19 (27/12, demande de dev : « on met celui de la prairie »).
Même relief, même lumière et même crête au-dessus de la vallée que prairie/outils/carte.py ; le plateau continue vers le sud, avec une piste, des buttes, des cratères
et une aire où l'hélicoptère se pose. Les places sont en repère du jeu (x, z ; z = sud) et recopiées dans src/bataille.c. Les fichiers de prairie/ ne changent pas."""
import os, sys, math, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'prairie', 'outils'))
import carte as K
from carte import lisse, fbm
AY_SUD = 108.0                          # le plateau va jusqu'à z = 119 (57 dans la petite zone)
X0, X1, Y0, Y1 = -96.0, 96.0, -144.0, 64.0
K.X0, K.X1, K.Y0, K.Y1 = X0, X1, Y0, Y1
ROUTE = [(1, 150), (3, 118), (3, 103), (0, 86), (-3, 67), (0, 33), (4, 6), (9, -12), (10, -28), (6, -46), (4, -64)]      # piste des camions, du sud vers la vallée ; elle contourne l'aire de l'hélicoptère
PISTE = [(5, 0), (30, -4), (52, 0), (72, 6), (96, 8)]                                                                    # par où arrivent les voitures du M23
PISTE_O = [(-1, 24), (-24, 34), (-50, 38), (-72, 34), (-96, 30)]
BUTTES = [(54, -15, 2.7, 5, 17), (26, -27, 2.0, 5, 14), (-51, -5, 2.3, 5, 17)]      # x, z, hauteur, rayon du sommet, rayon du pied : tireurs (2), mortier
CRATERES = [(-14, 53, 2.6), (12, 45, 3.0), (-24, 35, 2.4), (23, 21, 2.8), (-13, 1, 2.8), (18, -7, 2.6), (34, 7, 2.4), (40, 49, 2.6), (-42, 51, 2.8), (-30, -12, 2.6)]
AIRE = (0, -18, 6.5)                    # l'hélicoptère se pose
SACS = [(-37, 78, 6), (-28.5, 77, 6), (-19, 77.5, 7), (-9.5, 76.5, 5.4), (8.5, 76.5, 5.4), (18, 77.5, 7), (28, 77, 6), (37, 78.5, 6)]
ABRIS = [(-15, 56, 12, 3.6), (13, 49, -8, 3.6), (-9, 39, 4, 3.0), (9.5, 34, 8, 3.4), (-20, 24, 10, 3.2), (17, 16, -12, 3.2), (-9, 6, 0, 3.2), (13, 1, 6, 3.4), (-38, 33, 14, 3.2), (36, 29, -10, 3.2)]
POSTES = [(-17, -16, 4, 3.6), (19, -18, -6, 3.6), (-30, -22, 10, 3.4), (-9, -31, 0, 3.4)]
EPAVES = [(-26, 51, 38, False), (27, 36, 115, True), (-33, 3, 70, True), (33, -10, 20, False), (46, 61, 200, False)]

def _droite(p, pas=4.0):
    o = []
    for (a, b), (c, d) in zip(p, p[1:]): n = max(1, int(math.hypot(c - a, d - b) / pas)); o += [(a + (c - a) * k / n, b + (d - b) * k / n) for k in range(n)]
    return np.array(o + [p[-1]], float)
_L = [_droite(p) for p in (ROUTE, PISTE, PISTE_O)]
def distance(x, y, q=None):
    """distance à la piste la plus proche (q : numéro) ; x, y en repère de travail (y = nord)"""
    x = np.asarray(x, float); z = -np.asarray(y, float); d = np.full(np.broadcast(x, z).shape, 1e9)
    for i, P in enumerate(_L):
        if q is not None and i != q: continue
        for (a, b), (c, e) in zip(P, P[1:]):
            ux, uz = c - a, e - b; t = np.clip(((x - a) * ux + (z - b) * uz) / (ux * ux + uz * uz), 0, 1); d = np.minimum(d, np.hypot(x - a - ux * t, z - b - uz * t))
    return d
def bord(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float); v0 = y - K.CENTRE[1]; ay = np.where(v0 < 0, AY_SUD, K.AY); u = (x - K.CENTRE[0]) / K.AX; v = v0 / ay
    r = (np.abs(u) ** 2.6 + np.abs(v) ** 2.6) ** (1 / 2.6); th = np.arctan2(v, u)
    ond = .055 * np.sin(3 * th + .8) + .035 * np.sin(5 * th + 2.1) + .022 * np.sin(9 * th + .3) + .012 * np.sin(17 * th)
    return (r - 1 - (.5 + .5 * lisse(-34, -4, v0)) * ond) * np.hypot(np.cos(th) * K.AX, np.sin(th) * ay)
_altitude0 = K.altitude
def _plateau(x, y): return _altitude0(x, y)
def altitude(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float); z = -y; h = _altitude0(x, y); D = bord(x, y)
    for a, b, H, r0, r1 in BUTTES: h = h + H * (1 - lisse(r0, r1, np.hypot(x - a, z - b)))
    # la piste : nivelée dans la largeur, et en pente douce là où elle quitte le plateau (les camions sortent de la brume)
    for q in range(3):
        d = distance(x, y, q); k = 1 - lisse(2.2, 9.0, d); rampe = -.9 - .30 * np.maximum(D - 1, 0); h = np.where(D > -6, np.maximum(h, h + (np.maximum(rampe, h) - h) * k * lisse(-6, 3, D)), h)
        h = h - .10 * (1 - lisse(1.4, 3.0, d))
    a, b, r = AIRE; k = 1 - lisse(r, r + 7, np.hypot(x - a, z - b)); h = h + (float(_altitude0(a, -b)) + .15 - h) * k
    for a, b, r in CRATERES:
        e = np.hypot(x - a, z - b) / r; h = h - .85 * (1 - lisse(.25, 1.1, e)) + .22 * lisse(.75, 1.1, e) * (1 - lisse(1.1, 1.7, e))
    return h
K.bord = bord; K.altitude = altitude
_ombre0, _brune0, _hauteur0 = K.ombre_avant, K.zone_brune, K.hauteur_herbe
def ombre_avant(x, y):      # l'ombre du soir couvre l'ancien avant-plan ; plus au sud, le soleil revient par larges bandes
    y = np.asarray(y, float); return _ombre0(x, y) * (1 - .72 * lisse(-46, -60, y + 9 * (fbm(np.asarray(x, float) / 15, y / 15, 48, 3) - .5)) * lisse(.36, .60, fbm(np.asarray(x, float) / 26, y / 19, 49, 2)))
def terre(x, y):            # 1 : terre nue (piste, cratères, aire)
    x = np.asarray(x, float); y = np.asarray(y, float); z = -y; n = (fbm(x / 1.9, y / 1.9, 78, 3) - .5) * 1.3; d = distance(x, y) + n; s = 1 - lisse(1.5, 2.9, d)
    s = np.maximum(s, 0) * (1 - .45 * (1 - lisse(.10, .55, np.abs(d))))      # un peu d'herbe entre les roues
    for a, b, r in CRATERES: s = np.maximum(s, 1 - lisse(.9, 1.6, np.hypot(x - a, z - b) / r + .35 * n))
    return s
def zone_brune(x, y): return np.clip(np.maximum(_brune0(x, y), np.maximum(terre(x, y), .8 * (1 - lisse(2.5, 6.0, distance(x, y))))), 0, 1)
def pietine(x, y):          # herbe basse : ligne des FARDC, abris, aire, bords de piste
    x = np.asarray(x, float); y = np.asarray(y, float); z = -y; n = fbm(x / 1.7, y / 1.7, 77, 3) - .5; s = .75 * (1 - lisse(2.6, 4.6, distance(x, y) + 2 * n))
    for a, b, l in SACS: s = np.maximum(s, .95 * (1 - lisse(.7, 1.5, np.hypot((x - a) / (l / 2 + 1.4), (z - b - .6) / 2.4) + .5 * n)))
    for a, b, _, l in ABRIS + POSTES: s = np.maximum(s, .92 * (1 - lisse(.6, 1.4, np.hypot((x - a) / (l / 2 + 1.2), (z - b) / 1.9) + .5 * n)))
    s = np.maximum(s, .85 * (1 - lisse(.75, 1.4, np.hypot(x - AIRE[0], z - AIRE[1]) / AIRE[2] + .5 * n)))
    for a, b, *_ in BUTTES: s = np.maximum(s, .80 * (1 - lisse(2.6, 5.2, np.hypot(x - a, z - b) + 2 * n)))
    for a, b, _, c in EPAVES: s = np.maximum(s, .9 * (1 - lisse(2.0, 4.2, np.hypot(x - a, z - b) + 2 * n)))
    for a, b, l in ((-9, 41.5, 5), (17, 18.6, 5)): s = np.maximum(s, .84 * (1 - lisse(.7, 1.35, np.hypot(x - a, (z - b) / 1.25) / l + .5 * n)))      # les deux postes submergés : on doit voir la scène
    return s
def rase(x, y): return np.maximum(pietine(x, y), terre(x, y))
def hauteur_herbe(x, y):    # là où l'on se bat, l'herbe s'arrête au genou : elle ne cache personne et Patrick voit venir le M23 de loin
    x = np.asarray(x, float); y = np.asarray(y, float); h = _hauteur0(x, y); c = (1 - lisse(40, 58, np.abs(x))) * lisse(30, 22, y); return h * (1 - .46 * c)
def clairiere(x, y): return np.zeros(np.broadcast(np.asarray(x, float), np.asarray(y, float)).shape)
def nu(x, y): return .96 * lisse(.35, .8, terre(x, y))      # part des touffes retirées
def densite(cx, cy):        # touffes par m² : pleine densité dans le couloir de la bataille et sur la crête, moins sur les côtés et derrière la ligne
    d = max(0, abs(cx) - 36); k = float(1 - .55 * lisse(0, 14, d)) * float(1 - .72 * lisse(84, 98, -cy)); return dict(C=4.1 * k, B=2.9 * (.25 + .75 * k), S=1.15)
PENTE = dict(C=7, B=11, S=15); SERRE = dict(C=1.7, B=1.2)      # personne ne descend dans la pente : peu de touffes ; mémoire de la PSP
K.ombre_avant, K.zone_brune, K.rase, K.hauteur_herbe, K.clairiere = ombre_avant, zone_brune, rase, hauteur_herbe, clairiere
CENTRE = K.CENTRE; AX, AY = K.AX, K.AY; SOLEIL = K.SOLEIL
eclairage, normale, zone_sombre = K.eclairage, K.normale, K.zone_sombre
if __name__ == '__main__':
    from PIL import Image
    xs = np.arange(X0, X1, .5); ys = np.arange(Y1, Y0, -.5); X, Y = np.meshgrid(xs, ys); H = altitude(X, Y); D = bord(X, Y); L = eclairage(X, Y) * (1 - .74 * ombre_avant(X, Y)); B = zone_brune(X, Y); T = terre(X, Y); HH = hauteur_herbe(X, Y)
    print('plateau %.2f à %.2f m, bas %.1f, surface %.0f m²' % (H[D < 0].min(), H[D < 0].max(), H.min(), (D < 0).mean() * (X1 - X0) * (Y1 - Y0))); dy, dx = np.gradient(H, .5); P = np.hypot(dx, dy)
    for n, p in (('route', ROUTE), ('piste', PISTE), ('piste ouest', PISTE_O)): q = _droite(p); a = altitude(q[:, 0], -q[:, 1]); print(n, 'pente max %.2f' % np.abs(np.diff(a) / np.hypot(np.diff(q[:, 0]), np.diff(q[:, 1]))).max(), 'altitudes', a[::4].round(1))
    a = np.stack([L, L * .9, L * .6], -1) * .8 + .1; a[..., 0] += B * .25; a[T > .5] = (.5, .3, .2); a[D > 0] *= .5; b = np.stack([np.clip((H + 6) / 9, 0, 1)] * 3, -1); c = np.stack([HH] * 3, -1); d = np.stack([np.clip(P, 0, 1)] * 3, -1)
    Image.fromarray((np.clip(np.concatenate([a, b, c, d], 1), 0, 1) * 255).astype(np.uint8)).save(sys.argv[1])
