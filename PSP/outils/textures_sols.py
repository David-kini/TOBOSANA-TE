#!/usr/bin/env python3
"""Pack 03 (sols de Kivunda) : trois textures 256x256 à bords transparents, posées sur le terrain par outils/decor_sols.py.
  route.png   : la route en travers (8,4 m) et en long (12 m, se répète) : terre, ornières, traces de pneus, bords irréguliers
  chemins.png : six bandes verticales qui se répètent en long (6 m) : chemins A à E et traces de véhicule
  taches.png  : flaques, boue, terre battue, gravier, feuilles mortes, terre retournée
Grain tiré des photos Poly Haven (CC0) déjà dans ASSETS ; ornières, traces, flaques et bords sont peints ici. Peint 3 fois plus grand puis réduit."""
import os, sys
import numpy as np
from PIL import Image, ImageFilter
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SORTIE = os.path.join(R, 'decors', 'sols', 'textures'); PH = os.path.join(os.path.dirname(R), 'ASSETS', 'textures', 'terrain'); K = 3
# bandes de chemins.png : nom -> (x0, x1, largeur en mètres)
BANDES = {'maison': (0, 44, 2.2), 'jardin': (44, 84, 2.0), 'foret': (84, 128, 2.2), 'boueux': (128, 172, 2.6), 'abandonne': (172, 216, 2.4), 'traces': (216, 256, 2.2)}
CASES_SOL = {'flaque': (0, 0, 128, 128), 'boue': (128, 0, 256, 128), 'cour': (0, 128, 128, 256), 'flaque2': (128, 128, 192, 192), 'gravier': (192, 128, 256, 192), 'feuilles': (128, 192, 192, 256), 'gravats': (192, 192, 256, 256)}
LONG_ROUTE, LARG_ROUTE, LONG_CHEMIN = 12.0, 8.4, 6.0
rouge, clair, fonce, brun, humide = (np.array(c, np.float32) for c in ((148, 84, 56), (184, 122, 84), (112, 62, 44), (112, 82, 56), (80, 48, 36)))

def photo(nom, h, w, mh, mw, metres):
    """grain gris (moyenne 1) d'une photo sans raccord, à l'échelle : la photo couvre `metres` (le raccord vertical tombe juste)"""
    n = max(1, round(mh / metres)); im = Image.open(os.path.join(PH, nom, nom + '_Diffuse_1k.jpg')).convert('RGB').resize((max(8, round(w * metres / mw)), max(8, round(h / n))), Image.LANCZOS)
    a = np.asarray(im, np.float32); a = np.tile(a, (n + 1, w // a.shape[1] + 2, 1))[:h, :w]; return a
def grain(*a, force=1.0): g = photo(*a).mean(-1); return 1 + (g / g.mean() - 1) * force
def bruit(r, h, w, ny, nx):
    """bruit doux 0-1 qui se raccorde en hauteur"""
    a = r.random((ny, nx + 1)).astype(np.float32); a = np.concatenate([a[-2:], a, a[:2]]); q = max(1, round(h / ny))
    b = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((w, q * (ny + 4)), Image.BICUBIC), np.float32) / 255; return np.asarray(Image.fromarray((b[2 * q:2 * q + q * ny] * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR), np.float32) / 255
def S(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mel(c, d, t): return c + (np.asarray(d, np.float32) - c) * t[..., None]
def grille(h, w, mh, mw): return ((np.arange(w) + .5) / w - .5)[None] * mw + np.zeros((h, 1), np.float32), ((np.arange(h) + .5) / h)[:, None] * mh + np.zeros((1, w), np.float32)
def onde(y, L, r, a):   # ondulation latérale qui se raccorde
    return sum(a / k * np.sin(6.2832 * k * y / L + r.uniform(0, 6.28)) for k in (1, 2, 3))

def orniere(c, x, y, L, r, x0, larg, prof, amp=.10, sculpture=0.0, usure=.5):
    """une trace de roue : creux sombre, bourrelets clairs, sculpture du pneu là où elle n'est pas effacée"""
    e = x - x0 - onde(y, L, r, amp); f = .45 + .75 * bruit(r, *x.shape, 7, 2); t = np.abs(e) / (larg / 2)
    c = c * (1 - (prof * f * S(-t, -1.05, -.55)))[..., None]; b = np.exp(-((t - 1.25) / .28) ** 2) * prof * f; c = c * (1 + b * np.where(e > 0, .75, .30))[..., None]
    if sculpture:
        n = round(L / .17); ph = (y / L * n + np.abs(e) * 3.2) % 1; vis = S(bruit(r, *x.shape, 9, 2), usure, usure + .18)
        m = (t < .82) * (np.abs(e) > .018) * vis * sculpture; c = c * (1 + m * (S(np.abs(ph - .5), .14, .30) - .55) * .85)[..., None]
    return c
def cailloux(c, a, r, n, mpp, tailles, zone=None, ton=(166, 134, 104)):
    """petites pierres peintes : ombre dessous, dessus clair"""
    h, w = a.shape; yy, xx = np.mgrid[0:h, 0:w]
    for _ in range(n):
        x, y, s = r.uniform(0, w), r.uniform(0, h), r.uniform(*tailles) / mpp
        if zone is not None and r.random() > zone[int(y), int(x)]: continue
        i0, i1, j0, j1 = int(max(0, x - 2 * s - 2)), int(min(w, x + 2 * s + 2)), int(max(0, y - 2 * s - 2)), int(min(h, y + 2 * s + 2)); X, Y = xx[j0:j1, i0:i1] - x, yy[j0:j1, i0:i1] - y; an, k = r.uniform(0, 3.14), r.uniform(.6, .95)
        U, V = X * np.cos(an) + Y * np.sin(an), (-X * np.sin(an) + Y * np.cos(an)) / k; d = np.hypot(U, V) / s; o = np.hypot(X - s * .35, Y - s * .35) / s
        z = c[j0:j1, i0:i1]; z *= (1 - .42 * (1 - S(o, .75, 1.2)))[..., None]; t = np.array(ton) * r.uniform(.72, 1.12); m = 1 - S(d, .82, 1.05); lum = (.92 - .28 * np.clip((X + Y) / (1.6 * s), -1, 1))[..., None]; z[:] = z * (1 - m[..., None]) + t * lum * m[..., None]; a[j0:j1, i0:i1] = np.maximum(a[j0:j1, i0:i1], m * .95)
def bord(r, h, w, x, demi, jeu, flou=.16, fin=(40, 28)):
    """opacité d'une bande : bord déchiqueté, quelques trous et quelques mottes près du bord"""
    e = np.abs(x) - demi + ((bruit(r, h, w, 9, 6) - .5) * 1.3 + (bruit(r, h, w, 22, 14) - .5) * .9 + (bruit(r, h, w, *fin) - .5) * .9) * jeu
    return 1 - S(e, -flou, flou)
def finir(c, a, w, h, reduire=True):
    im = np.dstack([np.clip(c, 0, 255), np.clip(a, 0, 1) * 255]); p = im[..., :3] * im[..., 3:] / 255
    f = lambda z: np.asarray(Image.fromarray(z.astype(np.float32)).resize((w, h), Image.BOX)); al = f(im[..., 3]); co = np.dstack([f(p[..., k]) for k in range(3)]) / np.maximum(al, 1)[..., None] * 255
    moy = co[al > 120].mean(0); co = np.where((al > 6)[..., None], co, moy); return np.dstack([np.clip(co, 0, 255), al]).astype(np.uint8)

def route():
    h = w = 256 * K; r = np.random.default_rng(3); x, y = grille(h, w, LONG_ROUTE, LARG_ROUTE); L = LONG_ROUTE; n1, n2, n3 = bruit(r, h, w, 5, 3), bruit(r, h, w, 13, 9), bruit(r, h, w, 34, 24)
    c = np.zeros((h, w, 3), np.float32) + rouge; c = mel(c, clair, S(n1 * .6 + n2 * .4, .48, .78) * .75); c = mel(c, fonce, S(1 - (n1 * .4 + n2 * .6), .5, .8) * .7)
    c = mel(c, clair, np.exp(-(x / .38) ** 2) * (.25 + .3 * n2)); c = mel(c, clair, S(np.abs(x), 2.3, 3.4) * .35 * n2 * 2)                       # milieu et bords secs, poussiéreux
    c *= grain('red_dirt_mud_01', h, w, L, LARG_ROUTE, 3.0, force=.75)[..., None] * (.90 + .20 * n3)[..., None]
    for x0, la, pr, sc, us in ((-.85, .42, .34, .9, .42), (.85, .42, .36, .9, .40), (-2.05, .34, .17, .5, .55), (-.30, .30, .12, .6, .60), (1.75, .36, .24, 1.0, .35), (2.45, .30, .13, .0, .5)): c = orniere(c, x, y, L, r, x0, la, pr, .16 if abs(x0) > 1.5 else .08, sc, us)
    m = np.exp(-((np.abs(x) - .85) / .55) ** 2) * S(n1, .50, .80); c = mel(c, humide * 1.15, m * .55)                                                # fond d'ornière humide par endroits
    for _ in range(20):                                                                                                                              # filets d'eau laissés par la pluie : traits clairs très fins
        x0, y0, l = r.uniform(-1.6, 1.4), r.uniform(0, L), r.uniform(.5, 1.7); dy = np.abs((y - y0 + L / 2) % L - L / 2); e = x - x0 - .05 * np.sin(y * 1.1 + x0 * 9); c = mel(c, (196, 150, 122), np.exp(-(e / .05) ** 2) * S(-dy, -l, -l * .4) * .30 * n3 * 1.6)
    a = bord(r, h, w, x, 3.25, .62) * (.80 + .12 * n2); a *= 1 - S(np.abs(x), 4.0, 4.15); z = np.clip(S(np.abs(x), 1.2, 3.2) + .12, 0, 1); cailloux(c, a, r, 330, L / h, (.025, .075), z * (np.abs(x) < 3.7)); return Image.fromarray(finir(c, a, 256, 256), 'RGBA')

def bande(nom, graine):
    x0, x1, W = BANDES[nom]; h, w = 256 * K, (x1 - x0) * K; r = np.random.default_rng(graine); L = LONG_CHEMIN; x, y = grille(h, w, L, W); n1, n2, n3 = bruit(r, h, w, 4, 2), bruit(r, h, w, 11, 4), bruit(r, h, w, 40, 16); G = lambda p, m=2.0, f=.8: grain(p, h, w, L, W, m, force=f)[..., None]; H = W / 2; Z = lambda c: np.zeros((h, w, 3), np.float32) + c
    if nom == 'maison':
        c = mel(mel(Z(rouge), clair, np.exp(-(x / .32) ** 2) * (.45 + .4 * n2)), fonce, S(1 - n1, .5, .8) * .4) * G('red_dirt_mud_01'); a = bord(r, h, w, x + onde(y, L, r, .05), H * .60, .42, .10, (36, 10)) * .9; cailloux(c, a, r, 50, L / h, (.022, .05), S(np.abs(x), .1, .7) * (a > .4))
    elif nom == 'jardin':
        c = mel(mel(Z(brun), clair, n1 * .55), rouge, n2 * .35) * G('forest_ground_06', 2.0, .9); a = bord(r, h, w, x + onde(y, L, r, .08), H * .58, .55, .12, (36, 10)) * (.88 - .80 * S(n2 * .5 + n3 * .5, .56, .70)); cailloux(c, a, r, 18, L / h, (.02, .04), a > .5)
    elif nom == 'foret':
        f = photo('dry_decay_leaves', h, w, L, W, 1.5) * .92; t = S(n2 * .55 + n3 * .45 + np.abs(x) * .18, .50, .62); c = mel(Z((98, 74, 52)) * G('forest_ground_06', 2.0, 1.1), f, t * .9); a = bord(r, h, w, x, H * .62, .55, .14, (40, 12)) * .88; cailloux(c, a, r, 34, L / h, (.03, .07), (a > .4) * 1.0, (138, 130, 118))
    elif nom == 'boueux':
        c = mel(Z(humide * 1.2), fonce, n1 * .8) * G('red_dirt_mud_01', 3.0, .7)
        for q, sc in ((-.62, 1), (.62, 1), (.12, .6)): c = orniere(c, x, y, L, r, q, .34, .34, .07, sc, .35)
        e = np.minimum(np.abs(x + .62), np.abs(x - .62)); f = S(-e, -.26, -.10) * S(n1, .56, .66); c = mel(c, (92, 92, 90), f * .85); c = mel(c, (150, 154, 156), f * S(n3, .62, .8) * .35); a = bord(r, h, w, x, H * .66, .5, .16, (36, 12)) * .92
    elif nom == 'abandonne':
        c = mel(Z(brun * 1.05), rouge, n1 * .7) * G('forest_ground_06', 2.0, .9); c = orniere(orniere(c, x, y, L, r, -.62, .36, .15, .07), x, y, L, r, .62, .36, .15, .07); e = np.minimum(np.abs(x + .62), np.abs(x - .62)) + (n2 - .5) * .42 + (n3 - .5) * .30; a = (1 - S(e, .12, .34)) * (.86 - .75 * S(n1, .60, .80)); cailloux(c, a, r, 14, L / h, (.025, .05), a > .4)
    else:                                                                                                                                             # traces seules : deux roues, sculpture nette puis à demi effacée
        c = Z(fonce * .92) * G('red_dirt_mud_01', 3.0, .6); m = np.zeros((h, w), np.float32)
        for q in (-.76, .76): e = np.abs(x - q - onde(y, L, r, .03)); ph = (y / L * 36 + e * 3.2) % 1; k = S(-e, -.155, -.11); m = np.maximum(m, k * (.42 + .5 * S(np.abs(ph - .5), .16, .28) * S(n1, .3, .5)))
        a = m * (.95 - .6 * S(n2, .55, .8))
    a *= 1 - S(np.abs(x), H * .90, H * .985); return finir(c, a, x1 - x0, 256)

def tache(nom, graine):
    x0, y0, x1, y1 = CASES_SOL[nom]; n = x1 - x0; h = w = n * K; r = np.random.default_rng(graine); x, y = grille(h, w, 2, 2); y = y - 1; q = 1 if n == 128 else .6; n1, n2, n3 = bruit(r, h, w, 4, 4), bruit(r, h, w, 9, 9), bruit(r, h, w, 26, 26); an = np.arctan2(y, x); f = sum(r.uniform(.5, 1) / k * np.cos(k * an + r.uniform(0, 6.28)) for k in (2, 3, 4, 5)); d = np.hypot(x, y); Z = lambda c: np.zeros((h, w, 3), np.float32) + c
    G = lambda p, m, k=.8: grain(p, h, w, 2, 2, m, force=k)[..., None]; e = d / (.70 + .09 * f + (n2 - .5) * .22); marge = 1 - S(np.maximum(np.abs(x), np.abs(y)), .86, .97)
    if nom.startswith('flaque'):
        c = mel(Z(humide * .95), rouge * .95, S(e, .95, 1.35)) * G('red_dirt_mud_01', 1.0, .7); c = mel(c, humide * .55, np.exp(-((e - .93) / .07) ** 2) * .7); eau = 1 - S(e, .86, .92); ciel = mel(Z((58, 50, 44)), (112, 114, 116), S(y * .5 + (n1 - .5) * .9, -.25, .65) * .7)     # reflet gris du ciel, fixe
        ciel = mel(ciel, (96, 70, 54), S(e, .45, .9) * .55); c = c * (1 - eau[..., None]) + ciel * (.97 + .06 * n3)[..., None] * eau[..., None]; a = np.maximum(eau * .95, (1 - S(e + (n3 - .5) * .35, .98, 1.42)) * .85)
    elif nom == 'boue':
        c = mel(mel(Z(humide * 1.12), fonce, n1), humide * .8, S(n2, .55, .75) * .7) * G('red_dirt_mud_01', 1.0, .9)
        for q_, sc in ((-.33, 1), (.36, 1), (.02, .7)): c = orniere(c, x * 1.0, y + 1, 2, r, q_, .15, .32, .05, 0, .4)
        for i in range(16):                                                                                                                          # empreintes de pas
            s = 1 if i % 2 else -1; px, py = .10 * s + .12 * np.sin(i * .4), -.8 + i * .105; c = c * (1 - .38 * np.exp(-(((x - px) / .035) ** 2 + ((y - py) / .062) ** 2) ** 2))[..., None]
        c = mel(c, (138, 124, 114), S(n3 * .5 + n2 * .5, .60, .72) * .28); a = (1 - S(e + (n3 - .5) * .45, .86, 1.12)) * .92
    elif nom == 'cour':
        c = mel(mel(Z(rouge * 1.04), clair, S(n1 * .5 + n2 * .5, .42, .7) * .8), fonce, S(1 - n2, .62, .85) * .4) * G('red_laterite_soil_stones', .8, 1.3); a = (1 - S(e + (n3 - .5) * .55 + (n2 - .5) * .5, .80, 1.15)) * .80; cailloux(c, a, r, 60, 2 / h, (.006, .014), a > .4)
    elif nom == 'gravier':
        c = Z(brun) * G('red_dirt_mud_01', 1.0); a = (1 - S(e + (n3 - .5) * .7, .65, 1.1)) * .55; cailloux(c, a, r, 260, 2 / h, (.025, .065), np.clip(1.25 - e, 0, 1) ** 1.5, (150, 116, 86))
    elif nom == 'feuilles':
        c = photo('dry_decay_leaves', h, w, 2, 2, 1.0) * .98; a = (1 - S(e + (n2 - .5) * .9 + (n3 - .5) * 1.0, .72, .82)) * .95
    else:
        c = mel(Z(fonce * 1.05), brun, n1) * G('red_mud_stones', 1.0, 1.1); a = (1 - S(e + (n3 - .5) * .7, .75, 1.1)) * .85; cailloux(c, a, r, 45, 2 / h, (.03, .07), a > .3, (172, 100, 72)); cailloux(c, a, r, 30, 2 / h, (.02, .05), a > .3)
    return finir(c, a * marge, n, n)

if __name__ == '__main__':
    os.makedirs(SORTIE, exist_ok=True); route().save(os.path.join(SORTIE, 'route.png'))
    o = np.zeros((256, 256, 4), np.uint8)
    for i, (n, (a, b, _)) in enumerate(BANDES.items()): o[:, a:b] = bande(n, 40 + i)
    Image.fromarray(o, 'RGBA').save(os.path.join(SORTIE, 'chemins.png')); o = np.zeros((256, 256, 4), np.uint8)
    for i, (n, (a, b, c, d)) in enumerate(CASES_SOL.items()): o[b:d, a:c] = tache(n, 60 + i)
    Image.fromarray(o, 'RGBA').save(os.path.join(SORTIE, 'taches.png'))
