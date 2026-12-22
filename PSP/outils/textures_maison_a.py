#!/usr/bin/env python3
"""Maison A (prototype low-poly, 22/12) : peint ses 3 textures dans decors/maison_a/. Tout est dessiné ici (aucune source externe).
  mur_brique.png  256x256 : 2,4 m de large (se répète), toute la hauteur du mur (2,8 m) : pierres de lave en bas, briques d'argile, coulures sous le toit
  toit_tole.png   256x128 : 2,4 m de large (se répète) = 3 feuilles de tôle ondulée ; hauteur = tout le pan, du faîte à l'égout
  menuiserie.png  256x256 : planche (« atlas ») : porte, volet, fenêtre, bois, dessous de toit, ciment, métal ; voir REGIONS
Peint 4 fois plus grand puis réduit : les briques restent nettes à la taille de la PSP."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
SORTIE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'decors', 'maison_a')
K = 4
# régions de menuiserie.png en pixels (x0, y0, x1, y1), utilisées aussi par outils/blender/maison_a.py
REGIONS = {'porte': (2, 2, 98, 210), 'volet': (104, 2, 152, 102), 'fenetre': (158, 2, 254, 102), 'bois': (104, 108, 254, 132),
           'dessous': (104, 138, 254, 202), 'ciment': (104, 208, 254, 254), 'metal': (2, 216, 98, 232), 'pierre': (2, 238, 98, 254)}

def bruit(h, w, nx, ny, graine, oct_=4):
    """bruit lissé qui se raccorde sur les bords"""
    r = np.random.default_rng(graine); out = np.zeros((h, w), np.float32); amp = tot = 0; amp = 1.0
    for _ in range(oct_):
        g = r.random((ny, nx), np.float32); y = np.arange(h) * ny / h; x = np.arange(w) * nx / w
        j, i = y.astype(int), x.astype(int); fy, fx = (y - j)[:, None], (x - i)[None]; fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
        a, b, c, d = g[j][:, i], g[j][:, (i + 1) % nx], g[(j + 1) % ny][:, i], g[(j + 1) % ny][:, (i + 1) % nx]
        out += amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy); tot += amp; amp *= 0.55; nx *= 2; ny *= 2
    return out / tot
def mel(a, b, k): return a * (1 - k[..., None]) + np.array(b, np.float32) * k[..., None]
def pas(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def finir(a, nom, w, h, clair=1.0):
    a = 255 * (1 - np.exp(-np.clip(a, 0, None) * clair / 255 * 1.25)) / (1 - np.exp(-1.25))   # éclaircit sans brûler les blancs : la lumière cuite du jeu ne fait qu'assombrir
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((w, h), Image.LANCZOS).filter(ImageFilter.UnsharpMask(0.8, 70, 0))
    im.save(os.path.join(SORTIE, nom)); return im

def blocs(H, W, liste, graine, fond, relief):
    """pose des blocs (x, y, l, h, couleur) au bord irrégulier ; éclairés en haut, ombrés en bas ; se raccorde en x"""
    n1 = bruit(H, W, 48, 48, graine, 3) - 0.5; n2 = bruit(H, W, 48, 48, graine + 1, 3) - 0.5
    img = fond.copy(); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); xx += n1 * 14; yy += n2 * 12
    for (x, y, l, h, c) in liste:
        for dx in (-W, 0, W):
            if x + dx > W + 20 or x + dx + l < -20: continue
            X0, X1 = max(0, int(x + dx) - 16), min(W, int(x + dx + l) + 16); Y0, Y1 = max(0, int(y) - 16), min(H, int(y + h) + 16)
            if X0 >= X1 or Y0 >= Y1: continue
            px, py = xx[Y0:Y1, X0:X1] - x - dx, yy[Y0:Y1, X0:X1] - y
            d = np.minimum(np.minimum(px, l - px), np.minimum(py, h - py))
            m = pas(d, -0.5, 2.5)
            t = 1 + relief * (pas(6 - py, 0, 5) * 0.8 - pas(py - (h - 8), 0, 7)) - relief * 0.4 * pas(px - (l - 6), 0, 5)
            img[Y0:Y1, X0:X1] = img[Y0:Y1, X0:X1] * (1 - m[..., None]) + np.array(c, np.float32) * t[..., None] * m[..., None]
    return img

def mur():
    W = H = 256 * K; r = np.random.default_rng(3); PX = H / 2.8   # pixels par mètre en hauteur
    fin = bruit(H, W, 128, 128, 5, 3); gros = bruit(H, W, 5, 5, 6)
    fond = np.ones((H, W, 3), np.float32) * (138, 110, 86) * (0.70 + 0.5 * fin[..., None])
    rangs = 21; bas = int(0.36 * PX); hr = (H - bas) / rangs; briques = []
    tons = [(168, 84, 50), (152, 72, 44), (182, 98, 58), (136, 64, 42), (188, 118, 76), (160, 92, 58), (106, 56, 44)]; poids = [.24, .2, .18, .12, .1, .12, .04]
    for k in range(rangs):
        n = 10; l = W / n; dec = (k % 2) * l / 2
        for i in range(n):
            c = np.array(tons[r.choice(len(tons), p=poids)]) * r.uniform(0.92, 1.07)
            briques.append((i * l + dec + r.uniform(-4, 4) + 3, k * hr + r.uniform(-2, 2) + 3, l - 8 + r.uniform(-5, 2), hr - 8 + r.uniform(-2, 1), c))
    im = blocs(H, W, briques, 11, fond, 0.26)
    pierres = []; y = H - bas + 2
    for rang, hp in enumerate((bas * 0.5, bas * 0.5)):   # soubassement : pierres de lave (région des Virunga) jointoyées
        x = rang * 60.0; fin_x = x + W - 30
        while x < fin_x:
            l = min(r.uniform(90, 170), fin_x + 30 - x); g = r.uniform(74, 116); pierres.append((x + 4, y + 3, l - 9, hp - 8, np.array((g * 1.03, g * 0.98, g * 0.95)))); x += l
        y += hp
    im[H - bas:] = np.array((134, 118, 102), np.float32) * (0.75 + 0.4 * fin[H - bas:, :, None])
    im = blocs(H, W, pierres, 21, im, 0.34)
    im *= (0.80 + 0.40 * fin)[..., None] * (0.90 + 0.2 * gros)[..., None]
    y = np.arange(H, dtype=np.float32)[:, None] / H * 2.8; hm = 2.8 - y                       # hauteur au-dessus du sol (m)
    im = mel(im, (134, 68, 40), np.clip(pas(1.0 - hm + (gros - 0.5) * 1.1, 0.1, 0.95) * (0.30 + 0.26 * pas(hm, 0.3, 0.42)), 0, 1))      # terre rouge projetée par la pluie
    coul = bruit(H, W, 40, 2, 9, 2); im *= (1 - 0.20 * pas(coul, 0.55, 0.8) * pas(hm, 1.0, 2.6))[..., None]   # coulures sous le toit
    im *= (1 - 0.10 * pas(hm, 2.4, 2.8))[..., None]                                          # l'ombre de l'avant-toit est calculée à la conversion
    return finir(im, 'mur_brique.png', 256, 256, 0.92)

def tole():
    W, H = 256 * K, 128 * K; r = np.random.default_rng(8); x = np.arange(W, dtype=np.float32); y = np.arange(H, dtype=np.float32)[:, None]
    onde = np.sin(x / W * 24 * 2 * np.pi)[None]                                              # 24 ondes sur 2,4 m
    fin = bruit(H, W, 160, 40, 1, 3); gros = bruit(H, W, 6, 3, 2); stries = bruit(H, W, 72, 3, 3, 3)
    im = np.ones((H, W, 3), np.float32) * (134, 133, 128)
    f = (x // (W / 3)).astype(int)
    teinte = np.array([(1.0, 1.0, 1.0), (0.86, 0.84, 0.82), (1.07, 1.06, 1.03)], np.float32)[f % 3][None]; im = im * teinte
    rouille_f = np.array([0.02, 0.12, -0.05], np.float32)[f % 3][None]
    v = y / H; joint = 0.52                                                                  # deux feuilles par pan, recouvrement au milieu
    dist = np.where(v < joint, joint - v, 1 - v)                                             # distance au bas de la feuille
    q = 0.50 * gros + 0.50 * stries + rouille_f + 0.22 * np.exp(-dist * 9) + 0.10 * np.exp(-np.where(v < joint, v, v - joint) * 14)
    im = mel(im, (128, 78, 50), pas(q, 0.50, 0.72) * 0.85); im = mel(im, (92, 50, 34), pas(q, 0.68, 0.92) * 0.8)
    im *= (0.84 + 0.32 * fin)[..., None]
    im *= (1 + 0.27 * onde)[..., None]                                                       # relief des ondes
    for j in (joint,): im *= (1 - 0.5 * pas(v, j - 0.002, j + 0.006) * (1 - pas(v, j + 0.006, j + 0.04)))[..., None]   # ombre du recouvrement
    for k in range(3): dx = np.abs(x - k * W / 3 - 5)[None]; im *= (1 - 0.42 * np.clip(1 - dx / 7, 0, 1))[..., None]
    for rang in (0.06, 0.47, 0.57, 0.93):                                                    # rangées de clous : tête sombre + coulure de rouille
        for k in range(0, 24, 3):
            cx = int((k + 0.25) * W / 24); cy = int(rang * H); L = int(r.uniform(16, 60))
            tr = im[cy:cy + L, max(0, cx - 4):cx + 5]; al = np.linspace(0.75, 0, tr.shape[0])[:, None, None]; tr[:] = tr * (1 - al) + np.array((104, 56, 36)) * al
            im[max(0, cy - 4):cy + 4, max(0, cx - 4):cx + 4] = (62, 48, 42)
    return finir(im, 'toit_tole.png', 256, 128, 0.72)

def planches(h, w, n, c, graine, vertical=True, usure=0.5):
    """planches de bois ancien ; c = couleur ; usure = bois gris qui réapparaît"""
    if not vertical: return planches(w, h, n, c, graine, True, usure).transpose(1, 0, 2)
    r = np.random.default_rng(graine); g = bruit(h, w, max(4, w // 8), max(2, h // 160), graine, 3); g2 = bruit(h, w, 5, 6, graine + 1)
    im = np.ones((h, w, 3), np.float32) * c; lp = w / n; x = np.arange(w); k = np.minimum((x // lp).astype(int), n - 1)
    im *= r.uniform(0.86, 1.10, n)[k][None, :, None]; im = mel(im, (134, 120, 102), pas(g * 0.5 + g2 * 0.5, 0.62 - 0.18 * usure, 0.86 - 0.12 * usure) * usure)
    im *= (0.68 + 0.62 * g)[..., None]; d = np.minimum(x - k * lp, (k + 1) * lp - x); return im * (0.32 + 0.68 * pas(d, 0, 6))[None, :, None]

def menuiserie():
    A = np.ones((256 * K, 256 * K, 3), np.float32) * (70, 58, 48)
    def poser(nom, im):
        x0, y0, x1, y1 = (v * K for v in REGIONS[nom]); m = 2 * K                              # bord étalé : pas de liseré sur les niveaux réduits
        A[y0 - m:y1 + m, x0 - m:x1 + m] = np.pad(im, ((m, m), (m, m), (0, 0)), 'edge')
    def t(nom): x0, y0, x1, y1 = REGIONS[nom]; return (y1 - y0) * K, (x1 - x0) * K
    VERT = (74, 112, 104); BOIS = (122, 88, 58)
    def barre(im, y0, y1, c, g):   # traverse horizontale en relief
        h, w = y1 - y0, im.shape[1]; b = planches(h, w, 1, c, g, False, 0.5); im[y0:y1] = b; im[y1:y1 + 10] *= 0.55; im[y0:y0 + 4] *= 1.2
    h, w = t('porte'); p = planches(h, w, 5, VERT, 31, usure=0.75)
    for y in (0.10, 0.48, 0.84): barre(p, int(y * h), int(y * h) + 44, tuple(v * 0.9 for v in VERT), 32)
    p[int(.55 * h):int(.55 * h) + 36, w - 60:w - 36] = (52, 46, 42); p[int(.55 * h) + 8:int(.55 * h) + 18, w - 56:w - 40] = (150, 140, 118)
    s = pas(np.arange(h) / h, 0.78, 1.0)[:, None] * np.ones((1, w)); p = mel(p, (138, 84, 56), s * 0.55); p *= (1 - 0.35 * pas(-np.arange(h) / h, -0.10, 0))[:, None, None]
    poser('porte', p)
    h, w = t('volet'); p = planches(h, w, 3, VERT, 41, usure=0.8)
    for y in (0.14, 0.76): barre(p, int(y * h), int(y * h) + 36, tuple(v * 0.88 for v in VERT), 42)
    poser('volet', p)
    h, w = t('fenetre'); p = np.ones((h, w, 3), np.float32) * (30, 27, 26); yy = np.arange(h)[:, None] / h; xx = np.arange(w)[None] / w
    p = p * (0.7 + 0.8 * yy)[..., None] + np.array((26, 30, 32)) * np.clip(1 - np.abs(xx - yy * 0.6 - 0.15) * 7, 0, 1)[..., None]   # vitre sombre, un reflet
    e = 26; b = planches(h, w, 1, BOIS, 51, usure=0.6); bh = planches(h, w, 1, BOIS, 52, False, 0.6)
    for k in range(1, 4): x = int(w * k / 4); p[:, x - 5:x + 5] = (92, 88, 82); p[:, x + 5:x + 9] *= 0.5                         # barreaux de fer
    p[h // 2 - 9:h // 2 + 9] = bh[h // 2 - 9:h // 2 + 9]; p[h // 2 + 9:h // 2 + 16] *= 0.5
    p[:, :e], p[:, -e:], p[:e], p[-e:] = b[:, :e], b[:, -e:], bh[:e], bh[-e:]; p[e:e + 14, e:-e] *= 0.45; poser('fenetre', p)
    h, w = t('bois'); poser('bois', planches(h, w, 1, BOIS, 61, False, 0.7))
    h, w = t('dessous'); x = np.arange(w)[None]; p = np.ones((h, w, 3), np.float32) * (104, 90, 78) * (1 + 0.22 * np.sin(x / w * 15 * 2 * np.pi))[..., None]
    p = mel(p, (98, 60, 42), pas(bruit(h, w, 12, 4, 71), 0.5, 0.75) * 0.7)
    for y in (0.18, 0.62): barre(p, int(y * h), int(y * h) + 34, (84, 62, 44), 72)
    poser('dessous', p)
    h, w = t('ciment'); f = bruit(h, w, 40, 14, 81, 3); g = bruit(h, w, 5, 3, 82); p = np.ones((h, w, 3), np.float32) * (146, 136, 122) * (0.72 + 0.56 * f)[..., None]
    poser('ciment', mel(p, (142, 92, 64), pas(g, 0.42, 0.75) * 0.6))
    h, w = t('metal'); g = bruit(h, w, 24, 4, 91, 3); p = np.ones((h, w, 3), np.float32) * (132, 128, 122) * (0.75 + 0.5 * g)[..., None]; poser('metal', mel(p, (116, 66, 42), pas(g, 0.4, 0.62) * 0.8))
    h, w = t('pierre'); g = bruit(h, w, 20, 5, 95, 3); poser('pierre', np.ones((h, w, 3), np.float32) * (98, 93, 90) * (0.6 + 0.8 * g)[..., None])
    return finir(A, 'menuiserie.png', 256, 256, 0.88)

if __name__ == '__main__':
    os.makedirs(SORTIE, exist_ok=True); a = [mur(), tole(), menuiserie()]
    if len(sys.argv) > 1:
        o = Image.new('RGB', (1560, 512), (20, 20, 20))
        for i, im in enumerate(a): o.paste(im.resize((im.width * 2, im.height * 2), Image.NEAREST), (i * 520, 0))
        o.save(sys.argv[1])
