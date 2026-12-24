#!/usr/bin/env python3
"""Textures peintes de Goma (24/12, demande de dev : Goma au niveau de Kivunda) -> decors/goma/*.png. Tout est calculé ici, aucune image extérieure.
   facade     256x256 : crépi de ciment taché par la pluie, parpaings à nu, fissures, impacts ; grise claire, le sommet donne la couleur ; 6,4 m, deux étages
   ouvertures 256x256 : fenêtres, portes, rideau de boutique, claustra, auvent, enseignes (cases dans CASES)
   tole       256x128 : tôle ondulée peinte et rouillée, teintée par le sommet
   gravier    256x256 : gravier de lave
   route      256x256 : bitume usé, bord mangé par la cendre ; u = 0 au milieu de la rue, 1 au bord (demi-largeur, dessinée en miroir)
   taches     256x256 : flaque, gravats, papiers, huile"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
DOS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'decors', 'goma')
CASES = {   # x0, y0, x1, y1 en pixels
    'f_rideau': (0, 0, 64, 64), 'f_barreaux': (64, 0, 128, 64), 'f_cassee': (128, 0, 192, 64), 'f_volets': (192, 0, 256, 64),
    'p_fer': (0, 64, 48, 160), 'p_bois': (48, 64, 96, 160), 'p_vitre': (96, 64, 144, 160), 'rideau_fer': (144, 64, 256, 160),
    'claustra': (0, 160, 128, 192), 'auvent': (128, 160, 256, 192),
    'e_alim': (0, 192, 128, 224), 'e_pharma': (128, 192, 256, 224), 'e_coiffure': (0, 224, 128, 256), 'e_quinc': (128, 224, 256, 256)}
CASES_TACHES = {'flaque': (0, 0, 128, 128), 'gravats': (128, 0, 256, 128), 'papiers': (0, 128, 128, 256), 'huile': (128, 128, 256, 256)}
K = 4   # peint 4 fois plus grand, puis réduit

def bruit(h, w, ech, r):
    """bruit doux qui se raccorde sur les bords, 0-1 ; ech = taille des taches en pixels (y, x)"""
    ey, ex = ech if isinstance(ech, tuple) else (ech, ech)
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None]
    a = np.fft.irfft2(np.fft.rfft2(r.standard_normal((h, w))) * np.exp(-((fy * ey) ** 2 + (fx * ex) ** 2) * 6), (h, w))
    a = (a - a.mean()) / a.std(); return np.clip(a * .22 + .5, 0, 1)
def _s(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def _raccord(dessin, T):
    """dessin(d, dx, dy) répété 9 fois pour se raccorder sur les bords"""
    im = Image.new('L', (T, T)); d = ImageDraw.Draw(im)
    for dx in (-T, 0, T):
        for dy in (-T, 0, T): dessin(d, dx, dy)
    return np.asarray(im, np.float32) / 255
def _fin(a, w, h, nom, mode='RGB'):
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), mode).resize((w, h), Image.LANCZOS)
    if mode == 'RGB': im = im.filter(ImageFilter.UnsharpMask(0.8, 70, 0))
    im.save(os.path.join(DOS, nom + '.png')); return im

def facade():
    T = 256 * K; r = np.random.default_rng(24); m = T / 6.4                    # m = pixels par mètre
    g = 214 + 26 * (bruit(T, T, 330, r) - .5) + 30 * (bruit(T, T, 110, r) - .5) + 14 * (bruit(T, T, 14, r) - .5) + 8 * r.standard_normal((T, T)) * .5
    y = (np.arange(T)[:, None] % (T // 2)) / m                                 # mètres sous le plancher de l'étage
    coul = bruit(T, T, (10, 9), r)[:1].repeat(T, 0) * .6 + bruit(T, T, (700, 16), r) * .4
    pluie = _s(coul, .50, .78) * (1 - _s(y, .15, 2.4)); g = g * (1 - .34 * pluie)          # coulures noires sous les planchers
    g = g * (1 - .20 * _s(y, 2.5, 3.2) * _s(bruit(T, T, (60, 90), r), .3, .7))             # humidité au pied
    c = np.stack([g, g * .985, g * .955], -1)
    # crépi tombé : parpaings gris avec leurs joints
    z = bruit(T, T, 95, r) * .75 + bruit(T, T, 22, r) * .25; nu = z > .765; bord = (z > .745) & ~nu
    py, px = np.arange(T)[:, None] / m, np.arange(T)[None] / m; rg = np.floor(py / .2); u = (px + (rg % 2) * .2) % .4; v = py % .2
    joint = (u < .022) | (v < .022); num = (np.floor((px + (rg % 2) * .2) / .4) * 7 + rg * 13).astype(int) % 11
    bloc = 150 + (num - 5) * 4 + 16 * (bruit(T, T, 8, r) - .5); bloc = np.where(joint, 104, bloc)[..., None] * np.array([1.0, .99, .96])
    c = np.where(nu[..., None], bloc, c); c = np.where(bord[..., None], c * .70, c)
    om = np.roll(nu, (5, 4), (0, 1)) & ~nu; c = np.where(om[..., None], c * 1.05, c)
    # fissures
    def fissures(d, dx, dy):
        q = np.random.default_rng(5)
        for _ in range(7):
            x, yy, a = q.uniform(0, T), q.uniform(0, T), q.uniform(1.0, 2.1)
            for i in range(q.integers(9, 22)):
                a += q.normal(0, .45); a = min(2.6, max(.5, a)); n = (x + np.cos(a) * 17, yy + np.sin(a) * 17); d.line([(x + dx, yy + dy), (n[0] + dx, n[1] + dy)], fill=200, width=int(q.integers(2, 5))); x, yy = n
    c *= 1 - .55 * _raccord(fissures, T)[..., None]
    # impacts de balles : quelques rafales
    def eclats(d, dx, dy, R=1.0, f=255):
        q = np.random.default_rng(9)
        for _ in range(4):
            x, yy = q.uniform(0, T, 2)
            for _ in range(q.integers(5, 10)): a, b, s = q.normal(x, 58), q.normal(yy, 34), q.uniform(6, 11) * R; d.ellipse([a - s + dx, b - s + dy, a + s + dx, b + s + dy], fill=f)
    e = _raccord(eclats, T); c = c * (1 - e[..., None]) + 172 * e[..., None]; e = _raccord(lambda d, x, y: eclats(d, x, y, .48), T); c *= 1 - .62 * e[..., None]
    # planchers : joint sombre et arête claire
    for y0 in (0, T // 2): c[y0:y0 + 7] *= .72; c[y0 + 7:y0 + 13] = np.minimum(c[y0 + 7:y0 + 13] * 1.06, 255)
    return _fin(c, 256, 256, 'facade')

ENSEIGNES_GOMA = (('e_alim', 'ALIMENTATION', (178, 46, 38), (246, 230, 180)), ('e_pharma', 'PHARMACIE', (232, 232, 222), (30, 120, 66)), ('e_coiffure', 'COIFFURE', (40, 92, 150), (250, 240, 210)), ('e_quinc', 'QUINCAILLERIE', (222, 178, 52), (54, 38, 28)))
def ouvertures(enseignes=ENSEIGNES_GOMA):
    r = np.random.default_rng(3); im = Image.new('RGB', (256 * K, 256 * K), (120, 116, 108)); d = ImageDraw.Draw(im)
    def cadre(n): x0, y0, x1, y1 = (q * K for q in CASES[n]); return x0, y0, x1 - 1, y1 - 1
    def deg(x0, y0, x1, y1, a, b):
        for y in range(int(y0), int(y1) + 1): t = (y - y0) / max(1, y1 - y0); d.line([(x0, y), (x1, y)], fill=tuple(int(p + (q - p) * t) for p, q in zip(a, b)))
    def rect(x0, y0, x1, y1, c): d.rectangle([x0, y0, x1, y1], fill=c)
    def vitre(x0, y0, x1, y1):
        deg(x0, y0, x1, y1, (44, 56, 64), (72, 88, 96)); w = x1 - x0
        d.polygon([(x0 + w * .15, y1), (x0 + w * .45, y0), (x0 + w * .68, y0), (x0 + w * .38, y1)], fill=(98, 116, 124)); d.polygon([(x0 + w * .50, y1), (x0 + w * .80, y0), (x0 + w * .86, y0), (x0 + w * .56, y1)], fill=(88, 106, 114))
        rect(x0, y0, x1, y0 + 12, (26, 32, 38)); rect(x0, y0, x0 + 6, y1, (30, 38, 44))   # ombre du retrait
    def tour(n, c, e=16):
        """encadrement de ciment clair puis dormant ; rend l'intérieur"""
        x0, y0, x1, y1 = cadre(n); rect(x0, y0, x1, y1, (186, 180, 168)); d.line([(x0, y1 - 2), (x1, y1 - 2)], fill=(110, 104, 96), width=6); rect(x0 + e - 4, y0 + e - 4, x1 - e + 4, y1 - e + 2, (74, 68, 60)); rect(x0 + e, y0 + e, x1 - e, y1 - e, c); return x0 + e + 8, y0 + e + 8, x1 - e - 8, y1 - e - 8
    # fenêtre coulissante avec rideau
    x0, y0, x1, y1 = tour('f_rideau', (150, 152, 150)); xm = (x0 + x1) // 2; vitre(x0, y0, xm - 5, y1); vitre(xm + 5, y0, x1, y1)
    for k in range(7): a = x0 + 6 + k * 11; d.polygon([(a, y0 + 12), (a + 11, y0 + 12), (a + 9 - k, y1), (a - 2 - k, y1)], fill=(168, 96, 74) if k % 2 else (190, 116, 88))
    rect(xm - 5, y0, xm + 5, y1, (196, 198, 194))
    # fenêtre à barreaux
    x0, y0, x1, y1 = tour('f_barreaux', (108, 70, 44)); vitre(x0, y0, x1, y1); rect((x0 + x1) // 2 - 6, y0, (x0 + x1) // 2 + 6, y1, (108, 70, 44)); rect(x0, y0 + 64, x1, y0 + 74, (108, 70, 44))
    for k in range(8): a = x0 + 4 + k * (x1 - x0 - 8) // 7; rect(a - 3, y0 - 6, a + 2, y1 + 6, (34, 34, 36)); d.line([(a - 3, y0), (a - 3, y1)], fill=(112, 112, 112), width=2)
    for yy in (y0 + 34, (y0 + y1) // 2 + 14, y1 - 34): rect(x0 - 6, yy - 3, x1 + 6, yy + 3, (40, 40, 42))
    # fenêtre cassée : intérieur noir, éclats, planche clouée
    x0, y0, x1, y1 = tour('f_cassee', (84, 60, 42)); deg(x0, y0, x1, y1, (14, 13, 14), (36, 32, 30)); q = np.random.default_rng(8)
    for k in range(9): a = x0 + k * (x1 - x0) / 9; d.polygon([(a, y1), (a + 22, y1), (a + q.uniform(0, 20), y1 - q.uniform(16, 74))], fill=(84, 100, 106)); d.polygon([(a, y0), (a + 22, y0), (a + q.uniform(0, 20), y0 + q.uniform(8, 44))], fill=(62, 74, 80))
    d.polygon([(x0 - 8, y0 + 84), (x1 + 8, y0 + 48), (x1 + 8, y0 + 78), (x0 - 8, y0 + 114)], fill=(142, 106, 70)); d.line([(x0 - 8, y0 + 114), (x1 + 8, y0 + 78)], fill=(66, 46, 30), width=5); d.line([(x0 - 4, y0 + 98), (x1 + 4, y0 + 62)], fill=(112, 82, 54), width=3)
    # volets fermés à lames
    x0, y0, x1, y1 = tour('f_volets', (50, 92, 104)); xm = (x0 + x1) // 2
    for a, b in ((x0, xm - 3), (xm + 3, x1)):
        rect(a, y0, b, y1, (72, 128, 138))
        for yy in range(int(y0) + 12, int(y1) - 12, 14): rect(a + 12, yy, b - 12, yy + 7, (88, 146, 152)); rect(a + 12, yy + 7, b - 12, yy + 12, (36, 68, 76))
    # portes : fer, bois, vitrée
    x0, y0, x1, y1 = tour('p_fer', (64, 84, 92), 12)
    for a in (y0, (y0 + y1) // 2 + 10): b = a + (y1 - y0) // 2 - 22; rect(x0 + 8, a + 8, x1 - 8, b, (82, 106, 114)); d.line([(x0 + 8, a + 8), (x1 - 8, a + 8), (x1 - 8, b)], fill=(46, 60, 66), width=5); d.line([(x0 + 8, a + 8), (x1 - 8, b)], fill=(98, 122, 130), width=6)
    rect(x1 - 18, (y0 + y1) // 2, x1 - 6, (y0 + y1) // 2 + 12, (190, 180, 140))
    x0, y0, x1, y1 = tour('p_bois', (92, 60, 38), 12); n = 6
    for k in range(n): a = x0 + (x1 - x0) * k / n; rect(a, y0, a + (x1 - x0) / n - 3, y1, tuple(int(v * q.uniform(.86, 1.12)) for v in (124, 82, 50)))
    for yy in (y0 + 30, (y0 + y1) // 2, y1 - 48): rect(x0, yy, x1, yy + 20, (104, 68, 42)); d.line([(x0, yy + 21), (x1, yy + 21)], fill=(54, 34, 22), width=4)
    x0, y0, x1, y1 = tour('p_vitre', (176, 172, 160), 12); vitre(x0 + 6, y0 + 4, x1 - 6, y0 + (y1 - y0) * .62); rect(x0 + 6, y0 + (y1 - y0) * .66, x1 - 6, y1 - 4, (150, 146, 136)); d.rectangle([x0 + 18, y0 + (y1 - y0) * .69, x1 - 18, y1 - 16], outline=(110, 106, 98), width=4)
    # rideau métallique de boutique
    x0, y0, x1, y1 = cadre('rideau_fer'); rect(x0, y0, x1, y1, (168, 162, 150)); x0 += 14; x1 -= 14; y0 += 14; rect(x0, y0, x1, y0 + 30, (70, 74, 78))
    for yy in range(y0 + 30, y1 - 12, 13): f = q.uniform(.94, 1.05); rect(x0, yy, x1, yy + 5, tuple(int(v * f) for v in (146, 152, 156))); rect(x0, yy + 5, x1, yy + 9, tuple(int(v * f) for v in (116, 122, 126))); rect(x0, yy + 9, x1, yy + 12, (62, 66, 70))
    rect(x0, y1 - 14, x1, y1, (54, 56, 60)); rect((x0 + x1) // 2 - 16, y1 - 34, (x0 + x1) // 2 + 16, y1 - 22, (36, 36, 38))
    # claustra : garde-corps de briques ajourées
    x0, y0, x1, y1 = cadre('claustra'); rect(x0, y0, x1, y1, (190, 182, 166)); rect(x0, y0 + 14, x1, y0 + 20, (120, 114, 104)); rect(x0, y1 - 8, x1, y1, (130, 124, 114))
    for k in range(10):
        a = x0 + 8 + k * 50.4
        for j in range(2): b = y0 + 26 + j * 46; rect(a, b, a + 36, b + 36, (38, 36, 36)); d.line([(a, b), (a + 36, b + 36)], fill=(176, 168, 152), width=9); d.line([(a + 36, b), (a, b + 36)], fill=(160, 152, 138), width=9)
    # auvent de tôle à bandes
    x0, y0, x1, y1 = cadre('auvent')
    for k in range(16): a = x0 + k * 32; c = (168, 60, 46) if k % 2 else (206, 198, 178); rect(a, y0, a + 32, y1, c); rect(a + 24, y0, a + 32, y1, tuple(int(v * .72) for v in c))
    rect(x0, y1 - 10, x1, y1, (90, 60, 48))
    # enseignes
    F = lambda t: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', t)
    for n, t, fond, enc in enseignes:
        x0, y0, x1, y1 = cadre(n); rect(x0, y0, x1, y1, tuple(int(v * .55) for v in fond)); rect(x0 + 8, y0 + 8, x1 - 8, y1 - 8, fond); s = 90
        while F(s).getlength(t) > x1 - x0 - 50: s -= 2
        d.text(((x0 + x1) / 2, (y0 + y1) / 2), t, font=F(s), fill=enc, anchor='mm')
    a = np.asarray(im, np.float32); T = 256 * K                                # saleté, poussière et rouille légères partout
    sale = _s(bruit(T, T, (120, 40), r), .45, .8); a = a * (1 - .20 * sale[..., None]) + np.array([96, 84, 72]) * .10 * sale[..., None]; a *= (1 + .05 * r.standard_normal((T, T)))[..., None]
    rouille = _s(bruit(T, T, (90, 14), r), .60, .82) * .5; x0, y0, x1, y1 = cadre('rideau_fer'); m = np.zeros((T, T)); m[y0:y1, x0:x1] = 1; m *= rouille; a = a * (1 - m[..., None]) + np.array([128, 78, 48]) * m[..., None]
    return _fin(a, 256, 256, 'ouvertures')

def tole():
    W, H_ = 256 * K, 128 * K; r = np.random.default_rng(12); x = np.arange(W)[None]; o = np.sin(2 * np.pi * x / (W / 26))
    g = np.repeat(196 + 44 * o - 14 * (o < -.6), H_, 0) + 18 * (bruit(H_, W, 60, r) - .5); c = np.stack([g, g, g], -1)
    f = np.repeat(r.uniform(.88, 1.06, 4).repeat(W // 4)[None], H_, 0); c *= f[..., None]                 # quatre feuilles de teintes différentes
    ro = _s(bruit(H_, W, (150, 26), r) * .7 + bruit(H_, W, 30, r) * .3, .53, .72); c = c * (1 - ro[..., None] * .8) + (np.array([146, 106, 82]) * (g / 200)[..., None]) * ro[..., None] * .8
    c[:10] *= .55; c[10:18] *= 1.08
    for k in range(4): c[:, k * W // 4:k * W // 4 + 5] *= .6
    for k in range(26): xx = int((k + .25) * W / 26); c[30:38, max(0, xx - 4):xx + 4] = 60
    return _fin(c, 256, 128, 'tole')

def gravier():
    T = 256 * K; r = np.random.default_rng(7); g = 176 + 50 * (bruit(T, T, 90, r) - .5) + 60 * (bruit(T, T, 9, r) - .5)
    def cailloux(d, dx, dy, dec=0, o=False):
        q = np.random.default_rng(17)
        for _ in range(1500):
            x, y, s, t, f = q.uniform(0, T), q.uniform(0, T), 3 + 9 * q.random() ** 3.0, q.uniform(.6, 1), int(q.uniform(120, 255))
            d.ellipse([x - s + dx + dec, y - s * t + dy + dec, x + s + dx + dec, y + s * t + dy + dec], fill=255 if o else f)
    om = _raccord(lambda d, x, y: cailloux(d, x, y, 3, True), T); g = g * (1 - .42 * om); p = _raccord(cailloux, T) * 255; g = np.where(p > 0, p * .55 + 92, g)
    return _fin(np.stack([g, g * .985, g * .96], -1), 256, 256, 'gravier')

def route():
    T = 256 * K; r = np.random.default_rng(31); u = np.arange(T)[None].repeat(T, 0) / T
    g = 112 + 24 * (bruit(T, T, 160, r) - .5) + 22 * (bruit(T, T, 40, r) - .5) + 12 * r.standard_normal((T, T)); c = np.stack([g, g * .985, g * .97], -1)
    for a, l in ((.20, .055), (.50, .05)): c *= (1 - .17 * np.exp(-((u - a - .02 * (bruit(T, T, (300, 300), r) - .5)) / l) ** 2))[..., None]     # passages de roues
    rap = bruit(T, T, (170, 100), r) > .80; c = np.where(rap[..., None], c * .74, c); b = rap ^ (np.roll(rap, 4, 0) & np.roll(rap, -4, 0) & np.roll(rap, 4, 1) & np.roll(rap, -4, 1)); c = np.where((b & rap)[..., None], c * .8, c)   # rustines
    ce = _s(bruit(T, T, 120, r) * .6 + bruit(T, T, 24, r) * .4 + .42 * _s(u, .5, .85), .62, .84); cen = (124 + 30 * (bruit(T, T, 12, r) - .5))[..., None] * np.array([1.0, .93, .85]); c = c * (1 - ce[..., None]) + cen * ce[..., None]       # cendre et poussière
    def fis(d, dx, dy):
        q = np.random.default_rng(2)
        for _ in range(13):
            x, y, a = q.uniform(0, T * .75), q.uniform(0, T), q.uniform(0, 6.28)
            for _ in range(q.integers(8, 20)): a += q.normal(0, .5); n = (x + np.cos(a) * 20, y + np.sin(a) * 20); d.line([(x, y + dy), (n[0], n[1] + dy)], fill=220, width=5); x, y = n
    c *= 1 - .5 * _raccord(lambda d, x, y: fis(d, x, y) if x == 0 else None, T)[..., None]
    nid = _s(bruit(T, T, 46, r), .86, .92) * (u < .8) * (u > .06); c = c * (1 - nid[..., None]) + np.array([92, 82, 72]) * nid[..., None]                  # nids de poule
    f = _s(u, .0, .09)[..., None]; c = c.mean((0, 1)) * .96 * (1 - f) + c * f                       # milieu de la rue uni : les deux moitiés en miroir se rejoignent sans trait
    c = c.mean(-1, keepdims=True) * .84 + np.array([5, 0, -8]) + (c - c.mean(-1, keepdims=True)) * .6     # toujours un peu chaude : le moteur prend les gris neutres posés au sol pour de l'eau (reflet du ciel)
    al = 1 - _s(u + .20 * (bruit(T, T, 70, r) - .5) + .10 * (bruit(T, T, 14, r) - .5), .78, .90)
    return _fin(np.concatenate([c, al[..., None] * 255], -1), 256, 256, 'route', 'RGBA')

def taches():
    T = 128 * K; r = np.random.default_rng(44); yy, xx = np.mgrid[:T, :T] / T * 2 - 1; R = np.hypot(xx, yy); out = np.zeros((2 * T, 2 * T, 4))
    def pose(n, c, a): x, y = (q * K for q in CASES_TACHES[n][:2]); out[y:y + T, x:x + T, :3] = c; out[y:y + T, x:x + T, 3] = a * 255
    b = bruit(T, T, 110, r) * .7 + bruit(T, T, 26, r) * .3; f = R + (b - .5) * .9
    eau = 1 - _s(f, .50, .56); boue = 1 - _s(f, .62, .84); ci = (118 + 46 * _s(bruit(T, T, (160, 200), r), .4, .7))[..., None] * np.array([.86, .95, 1.06]); c = np.array([70, 62, 54]) * (1 - eau[..., None]) + ci * eau[..., None]; pose('flaque', c, np.maximum(eau * .92, boue * .85))
    im = Image.new('RGBA', (T, T)); d = ImageDraw.Draw(im); q = np.random.default_rng(6)
    for _ in range(260):
        a, l = q.uniform(0, 6.28), abs(q.normal(0, .34)) * T; x, y, s = T / 2 + np.cos(a) * l, T / 2 + np.sin(a) * l * .9, q.uniform(5, 24); t = q.uniform(0, 6.28); n = int(q.uniform(86, 176)); p = [(x + np.cos(t + k * 1.57 + q.uniform(-.3, .3)) * s, y + np.sin(t + k * 1.57) * s * .8) for k in range(4)]
        if max(abs(x - T / 2), abs(y - T / 2)) > T * .42: continue
        d.polygon([(u + 5, v + 6) for u, v in p], fill=(34, 32, 30, 200)); d.polygon(p, fill=(n, int(n * .94), int(n * .86), 255))
    a = np.asarray(im, np.float32); pose('gravats', a[..., :3], a[..., 3] / 255)
    im = Image.new('RGBA', (T, T)); d = ImageDraw.Draw(im)
    for _ in range(34):
        x, y, s, t = q.uniform(.12, .88) * T, q.uniform(.12, .88) * T, q.uniform(5, 12), q.uniform(0, 6.28); c = [(200, 192, 172), (172, 162, 138), (60, 96, 150), (170, 58, 46), (50, 47, 44), (196, 160, 70)][q.integers(6)]
        d.polygon([(x + np.cos(t + k * 1.57) * s * (1 if k % 2 else 1.5), y + np.sin(t + k * 1.57) * s) for k in range(4)], fill=(*c, 255))
    a = np.asarray(im, np.float32); pose('papiers', a[..., :3], a[..., 3] / 255)
    f = R + (bruit(T, T, 90, r) - .5) * 1.0; pose('huile', np.ones((T, T, 3)) * np.array([34, 32, 32]), (1 - _s(f, .30, .78)) * .62)
    for n in CASES_TACHES: x, y = (v * K for v in CASES_TACHES[n][:2]); out[y:y + T, x:x + T, 3] *= (1 - _s(np.maximum(abs(xx), abs(yy)), .90, .97))
    return _fin(out, 256, 256, 'taches', 'RGBA')
if __name__ == '__main__':
    os.makedirs(DOS, exist_ok=True)
    ims = [f() for f in (facade, ouvertures, tole, gravier, route, taches)]
    o = Image.new('RGB', (1560, 1040), (200, 60, 200))
    for i, im in enumerate(ims): im = im.convert('RGBA').resize((512, 512 * im.size[1] // im.size[0]), Image.LANCZOS); o.paste(im, (i % 3 * 520, i // 3 * 520), im)
    o.save('/tmp/tex_goma.png')
