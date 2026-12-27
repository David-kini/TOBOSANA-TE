"""La petite zone « prairie au crépuscule » : relief, bord du plateau, lumière rasante, teintes.
Repère de travail (mètres) : x = est, y = nord (sens de l'image de référence), z = altitude.
Repère du jeu PSP : X = x, Y = z, Z = -y."""
import numpy as np, math

SOLEIL_AZ = -78.0      # azimut du soleil, en degrés depuis le nord (négatif = vers l'ouest)
SOLEIL_EL = 8.5        # hauteur du soleil
SOLEIL = np.array([math.sin(math.radians(SOLEIL_AZ)) * math.cos(math.radians(SOLEIL_EL)),
                   math.cos(math.radians(SOLEIL_AZ)) * math.cos(math.radians(SOLEIL_EL)), math.sin(math.radians(SOLEIL_EL))])
CENTRE = (0.0, -11.0)
AX, AY = 66.0, 46.0    # demi-axes du plateau
X0, X1, Y0, Y1 = -96.0, 96.0, -84.0, 64.0     # emprise du maillage (pentes comprises)

# --- bruit de valeur lissé, répétable
def _h(ix, iy, g):
    n = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + g * 982451653) & 0x7fffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0x7fffffff
    return ((n ^ (n >> 16)) & 0xffff) / 65535.0
def bruit(x, y, g=0):
    x = np.asarray(x, float); y = np.asarray(y, float); ix = np.floor(x); iy = np.floor(y); fx = x - ix; fy = y - iy
    fx = fx * fx * fx * (fx * (fx * 6 - 15) + 10); fy = fy * fy * fy * (fy * (fy * 6 - 15) + 10)
    a = _h(ix, iy, g); b = _h(ix + 1, iy, g); c = _h(ix, iy + 1, g); d = _h(ix + 1, iy + 1, g)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy
def fbm(x, y, g=0, o=4, gain=.5):
    s = 0; a = 1; t = 0
    for k in range(o): s = s + a * bruit(np.asarray(x) * 2 ** k + 17.3 * k, np.asarray(y) * 2 ** k - 9.1 * k, g + k); t += a; a *= gain
    return s / t
def lisse(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def bord(x, y):
    """distance signée approchée au bord du plateau (négative à l'intérieur), en mètres"""
    x = np.asarray(x, float); y = np.asarray(y, float); u = (x - CENTRE[0]) / AX; v = (y - CENTRE[1]) / AY
    r = (np.abs(u) ** 2.6 + np.abs(v) ** 2.6) ** (1 / 2.6); th = np.arctan2(v, u)
    ond = .055 * np.sin(3 * th + .8) + .035 * np.sin(5 * th + 2.1) + .022 * np.sin(9 * th + .3) + .012 * np.sin(17 * th)
    rayon = np.hypot(np.cos(th) * AX, np.sin(th) * AY)
    return (r - 1 - ond) * rayon
def altitude(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float); d = bord(x, y)
    # grandes ondulations (elles font les bandes de lumière), puis petites bosses
    h = .74 * np.sin((x * .92 + y * .38) * 2 * math.pi / 33 + .6) * (.55 + .45 * np.sin(y * 2 * math.pi / 58 + 1.1))
    h = h + .55 * np.sin((x * .45 - y * .89) * 2 * math.pi / 41 + 2.0)
    h = h + .85 * (fbm(x / 21, y / 21, 5, 3) - .5) + .22 * (fbm(x / 6, y / 6, 11, 2) - .5)
    q = y + 12.0; h = h - .020 * (q + np.sqrt(q * q + 64)) / 2      # le plateau s'incline un peu vers la vallée : on la voit par-dessus la crête
    # le bord : arrondi, puis pente vers la vallée
    e = np.maximum(d + 3.0, 0); chute = np.where(e < 9, .030 * e * e, .030 * 81 + (e - 9) * .54)
    n = (fbm(x / 13, y / 13, 23, 3) - .5) * 5.0 * lisse(4, 22, d)
    return h * (1 - .75 * lisse(0, 14, d)) - chute + n
def normale(x, y, e=.6):
    dx = (altitude(x + e, y) - altitude(x - e, y)) / (2 * e); dy = (altitude(x, y + e) - altitude(x, y - e)) / (2 * e)
    l = np.sqrt(dx * dx + dy * dy + 1); return -dx / l, -dy / l, 1 / l
def eclairage(x, y):
    """0 = à l'ombre d'une bosse, 1 = pente douce tournée vers le soleil (herbe dorée)"""
    nx, ny, nz = normale(x, y, 1.6); ns = nx * SOLEIL[0] + ny * SOLEIL[1] + nz * SOLEIL[2]
    ombre = 1.0
    hz = altitude(x, y) + .55; pas = np.array([2, 4, 6.5, 10, 14, 19, 25, 32, 40.])
    hd = np.hypot(SOLEIL[0], SOLEIL[1])
    for p in pas:
        b = altitude(np.asarray(x) + SOLEIL[0] / hd * p, np.asarray(y) + SOLEIL[1] / hd * p) + .45 - (hz + p * SOLEIL[2] / hd)
        ombre = ombre * (1 - lisse(-.10, .42, b))
    return np.clip(lisse(.02, .27, ns) * (.12 + .88 * ombre), 0, 1)

# --- zones de couleur (d'après l'image de référence)
def zone_brune(x, y):   # à droite : herbe sèche, foulée, couverte de poussière
    x = np.asarray(x, float); y = np.asarray(y, float)
    d = np.hypot((x - 23) / 17, (y + 10) / 13) + (fbm(x / 8, y / 8, 41, 3) - .5) * 1.3
    e = np.hypot((x + 34) / 13, (y - 14) / 8) + (fbm(x / 7, y / 7, 43, 3) - .5) * .9
    return np.clip(np.maximum(1 - lisse(.55, 1.15, d), .75 * (1 - lisse(.5, 1.1, e))), 0, 1)
_g = np.random.default_rng(31)
TOUFFES_SOMBRES = [(-8.5, -9, 2.0), (-6.4, -10.6, 1.3), (-3.6, -21.5, 1.5), (3.2, -16.5, 1.9), (4.9, -15.6, 1.2), (-20, -2, 1.9), (11, 5, 1.6), (-14, -27, 1.8), (-12.2, -28.2, 1.2)] + [(float(_g.uniform(-58, 58)), float(_g.uniform(-52, 30)), float(_g.uniform(.9, 2.0))) for _ in range(46)]
def zone_sombre(x, y):  # grandes touffes vert foncé
    x = np.asarray(x, float); y = np.asarray(y, float); s = np.zeros(np.broadcast(x, y).shape)
    n = (fbm(x / 1.3, y / 1.3, 61, 2) - .5) * 1.1
    for a, b, r in TOUFFES_SOMBRES: s = np.maximum(s, 1 - lisse(.45, 1.15, np.hypot((x - a) / r, (y - b) / (r * .80)) + n))
    return s
def ombre_avant(x, y):  # au sud et à l'ouest, l'herbe est déjà dans l'ombre du soir (l'avant-plan de l'image)
    x = np.asarray(x, float); y = np.asarray(y, float); return lisse(-5, -20, y + .12 * x + 7 * (fbm(x / 13, y / 13, 46, 3) - .5)) * (1 - .55 * lisse(8, 40, x))
CLAIRIERE = (0.0, -47.3, 10.6, 3.5)      # herbe rase où les personnages s'alignent dans l'écran de choix (centre, demi-largeurs), derrière le point de vue de l'image
# herbe foulée aux postes où un soldat pose le genou : on le voit en entier (x, y, rayon)
FOULEES = [(6.6, -11.0, 1.9), (3.4, -13.2, 1.3), (-26, .7, 1.9), (-31, 9.2, 1.7), (-19, 12.2, 1.7), (25.4, -.4, 1.9), (22.2, -4.6, 1.4), (-21.4, -1.3, 1.3)]
def clairiere(x, y):
    a, b, l, h = CLAIRIERE; n = fbm(np.asarray(x, float) / 1.7, np.asarray(y, float) / 1.7, 77, 3) - .5
    return 1 - lisse(.86, 1.16, (np.abs((np.asarray(x, float) - a) / l) ** 4 + np.abs((np.asarray(y, float) - b) / h) ** 4) ** .25 + .34 * n)
def rase(x, y):
    """1 où l'herbe est rase"""
    x = np.asarray(x, float); y = np.asarray(y, float); n = fbm(x / 1.7, y / 1.7, 77, 3) - .5; s = clairiere(x, y)
    for a, b, r in FOULEES: s = np.maximum(s, .82 * (1 - lisse(.62, 1.15, np.hypot(x - a, y - b) / r + .5 * n)))
    return s
def hauteur_herbe(x, y):
    """hauteur moyenne de l'herbe, en mètres"""
    n = fbm(np.asarray(x, float) / 11, np.asarray(y, float) / 11, 71, 3); h = .68 + .34 * (n - .5) * 2
    h = h * (1 + .42 * lisse(-12, -2, bord(x, y)))          # plus haute sur la crête, où personne ne marche : ses pointes se découpent sur la vallée
    h = np.clip(h * (1 - .34 * zone_brune(x, y)) + .20 * zone_sombre(x, y), .38, 1.12); r = rase(x, y); return h * (1 - r) + .13 * r

if __name__ == '__main__':
    from PIL import Image
    xs = np.arange(X0, X1, .25); ys = np.arange(Y1, Y0, -.25); X, Y = np.meshgrid(xs, ys)
    H = altitude(X, Y); D = bord(X, Y); L = eclairage(X, Y); B = zone_brune(X, Y); S = zone_sombre(X, Y); HH = hauteur_herbe(X, Y)
    dans = D < 0
    print('altitude dans le plateau : %.2f à %.2f' % (H[dans].min(), H[dans].max()), ' bas des pentes %.1f' % H.min(), ' surface %.0f m²' % (dans.mean() * (X1 - X0) * (Y1 - Y0)))
    print('éclairage : moyenne %.2f, quartiles' % L[dans].mean(), np.percentile(L[dans], [10, 25, 50, 75, 90]).round(2))
    a = np.stack([L, L * .9, L * .6], -1) * .8 + .1; a[..., 0] += B * .25; a[S > .5] *= .4; a[D > 0] *= .5
    b = np.stack([(H + 6) / 9] * 3, -1); c = np.stack([HH] * 3, -1)
    im = np.concatenate([a, np.clip(b, 0, 1), np.clip(c, 0, 1)], 1); Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)).resize((im.shape[1] * 2 // 3, im.shape[0] * 2 // 3)).save('/tmp/pr/essais/carte.png')
