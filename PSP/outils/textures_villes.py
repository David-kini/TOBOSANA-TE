#!/usr/bin/env python3
"""Textures peintes de la rive du lac, de Mabila, de Pinga et des camps (25/12) -> decors/villes/*.png. Tout est calculé ici, aucune image extérieure.
   crepi      256x256 : murs blanchis à la chaux, coulures, éclats qui montrent la brique de terre ; clair, le sommet donne la couleur ; 5 m
   pise       256x256 : mur de terre et de paille, fissures, pans tombés sur les perches ; 3,6 m
   bache      256x256 : bâche de tente : plis, coutures, oeillets, pièce recousue ; 4 m
   ouvertures 256x256 : comme à Goma, avec les enseignes de la rive du lac"""
import os
import numpy as np
from PIL import Image
import textures_goma as G
from textures_goma import bruit, _s, _raccord, _fin
K = G.K; T = 256 * K
DOS = os.path.join(os.path.dirname(G.DOS), 'villes')

def _traits(graine, nb, pas, larg, var=.45, haut=(9, 22), descend=False):
    def f(d, dx, dy):
        q = np.random.default_rng(graine)
        for _ in range(nb):
            x, y, a = q.uniform(0, T), q.uniform(0, T), q.uniform(1.0, 2.1) if descend else q.uniform(0, 6.28)
            for _ in range(q.integers(*haut)): a += q.normal(0, var); n = (x + np.cos(a) * pas, y + np.sin(a) * pas); d.line([(x + dx, y + dy), (n[0] + dx, n[1] + dy)], fill=220, width=int(q.integers(*larg))); x, y = n
    return _raccord(f, T)

def crepi():
    r = np.random.default_rng(61); m = T / 5.0; py, px = np.arange(T)[:, None] / m, np.arange(T)[None] / m
    g = 222 + 24 * (bruit(T, T, 300, r) - .5) + 26 * (bruit(T, T, 90, r) - .5) + 12 * (bruit(T, T, 12, r) - .5) + 4 * r.standard_normal((T, T))
    g = g + 7 * np.where(bruit(T, T, (10, 120), r) > .62, 1, 0)                                       # coups de brosse de la chaux
    g = g * (1 - .20 * _s(bruit(T, T, (520, 15), r) * .6 + bruit(T, T, 170, r) * .4, .54, .78))       # coulures
    c = np.stack([g, g * .985, g * .95], -1)
    # chaux partie : enduit de terre ; plus profond : briques de terre crue
    z = bruit(T, T, 120, r) * .80 + bruit(T, T, 22, r) * .20; terre = _s(z, .775, .80); nu = z > .845
    ct = (190 + 34 * (bruit(T, T, 16, r) - .5))[..., None] * np.array([1.0, .86, .72]); c = c * (1 - terre[..., None]) + ct * terre[..., None]
    rg = np.floor(py / .125); u, v = (px + (rg % 2) * .125) % .25, py % .125; joint = (u < .016) | (v < .016); num = (np.floor((px + (rg % 2) * .125) / .25) * 7 + rg * 13).astype(int) % 9
    br = np.where(joint, 116, 164 + (num - 4) * 6)[..., None] * np.array([1.0, .76, .60]); c = np.where(nu[..., None], br, c)
    for masque, k in ((z > .775, .80), (nu, .76)): bord = masque & ~np.roll(masque, (6, 4), (0, 1)); c = np.where(bord[..., None], c * k, c)      # épaisseur de l'éclat, ombre en haut à gauche
    c *= 1 - .42 * _traits(5, 7, 17, (2, 5), descend=True)[..., None]
    return _fin(c, 256, 256, 'crepi')

def pise():
    r = np.random.default_rng(83); g = 216 + 30 * (bruit(T, T, 200, r) - .5) + 40 * (bruit(T, T, 60, r) - .5) + 26 * (bruit(T, T, 10, r) - .5) + 7 * r.standard_normal((T, T))
    lit = (np.arange(T)[:, None] + 26 * (bruit(T, T, 130, r) - .5)) % (T / 5); g = g * (1 - .20 * np.exp(-(lit / 7) ** 2)) * (1 + .05 * np.exp(-((lit - 18) / 10) ** 2))      # couches de terre posées l'une sur l'autre
    c = np.stack([g, g * .97, g * .92], -1)
    def paille(d, dx, dy, dec=0, f=255):
        q = np.random.default_rng(4)
        for _ in range(520): x, y, a, l = q.uniform(0, T), q.uniform(0, T), q.normal(0, .8), q.uniform(10, 34); d.line([(x + dx + dec, y + dy + dec), (x + np.cos(a) * l + dx + dec, y + np.sin(a) * l + dy + dec)], fill=f, width=3)
    c *= 1 - .22 * _raccord(lambda d, x, y: paille(d, x, y, 4), T)[..., None]; p = _raccord(paille, T)[..., None]; c = c * (1 - p * .7) + np.array([244, 226, 178]) * p * .7
    # pans tombés : clayonnage de perches et de roseaux
    z = bruit(T, T, 105, r) * .8 + bruit(T, T, 20, r) * .2; nu = z > .955; x, y = np.arange(T)[None].repeat(T, 0), np.arange(T)[:, None].repeat(T, 1)
    f = np.full((T, T), 62.0); u = (y + 6 * np.sin(x / 60)) % 46; f = np.where(u < 24, 150 - 5 * np.abs(u - 9), f); v = (x + 5 * np.sin(y / 70)) % 128; f = np.where(v < 34, 176 - 5 * np.abs(v - 14), f)
    c = np.where(nu[..., None], f[..., None] * np.array([1.0, .84, .64]), c); bord = nu & ~np.roll(nu, (9, 5), (0, 1)); c = np.where(bord[..., None], c * .55, c); bord = ~nu & np.roll(nu, (-6, -3), (0, 1)); c = np.where(bord[..., None], c * 1.10, c)
    c *= 1 - .50 * _traits(8, 16, 15, (2, 6), .6, (7, 18))[..., None]
    return _fin(c, 256, 256, 'pise')

def bache():
    r = np.random.default_rng(29); x, y = np.arange(T)[None].repeat(T, 0), np.arange(T)[:, None].repeat(T, 1)
    g = 214 + 18 * (bruit(T, T, 200, r) - .5) + 5 * r.standard_normal((T, T)) + 5 * (((x // 5) + (y // 5)) % 2)         # toile tissée
    for ech, k in (((150, 26), 46), ((30, 170), 34), ((60, 60), 22)): b = bruit(T, T, ech, r); g = g + k * ((np.roll(b, 7, 1) - b) * 5 + (np.roll(b, 7, 0) - b) * 5)       # plis : pente du tissu face à la lumière
    for a in (T // 4, 3 * T // 4): g[:, a - 3:a + 3] *= .80; g[:, a + 3:a + 9] *= 1.07                 # marques du pliage
    g[T // 2 - 3:T // 2 + 3] *= .84; g[T // 2 + 3:T // 2 + 9] *= 1.06
    c = np.stack([g, g, g * .985], -1); sale = _s(bruit(T, T, 130, r) * .6 + bruit(T, T, 34, r) * .4, .52, .78)[..., None]; c = c * (1 - .42 * sale) + np.array([150, 118, 88]) * .42 * sale      # poussière et boue séchée
    # couture entre deux laizes (tous les 2 m), points clairs, oeillets
    for x0 in (0, T // 2):
        c[:, x0:x0 + 5] *= .58; c[:, x0 + 5:x0 + 30] *= 1.05; c[:, x0 + 30:x0 + 34] *= .72
        for k in range(0, T, 32): c[k:k + 18, x0 + 15:x0 + 19] = 238
        for k in range(64, T, 256): d = np.hypot(x - x0 - 52, y - k); c = np.where((d < 15)[..., None], (206, 200, 186), c); c = np.where((d < 8)[..., None], (40, 38, 36), c)
    # pièce recousue
    a, b, l, h = 640, 180, 190, 150; c[b:b + h, a:a + l] = c[b:b + h, a:a + l] * .5 + np.array([176, 170, 150]) * .5
    for k in range(0, l, 24): c[b - 4:b + 14, a + k:a + k + 5] = 60; c[b + h - 14:b + h + 4, a + k:a + k + 5] = 60
    for k in range(0, h, 24): c[b + k:b + k + 5, a - 4:a + 14] = 60; c[b + k:b + k + 5, a + l - 14:a + l + 4] = 60
    return _fin(c, 256, 256, 'bache')

ENSEIGNES_LAC = (('e_alim', 'ALIMENTATION', (178, 46, 38), (246, 230, 180)), ('e_pharma', 'POISSON FRAIS', (30, 104, 140), (244, 240, 220)), ('e_coiffure', 'COIFFURE', (226, 222, 208), (150, 44, 60)), ('e_quinc', 'BOUTIQUE', (222, 178, 52), (54, 38, 24)))
if __name__ == '__main__':
    os.makedirs(DOS, exist_ok=True); G.DOS = DOS
    ims = [crepi(), pise(), bache(), G.ouvertures(ENSEIGNES_LAC)]
    o = Image.new('RGB', (2080, 520), (200, 60, 200))
    for i, im in enumerate(ims): o.paste(im.resize((512, 512), Image.LANCZOS), (i * 520, 0))
    o.save('/tmp/tex_villes.png')
