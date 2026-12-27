#!/usr/bin/env python3
"""Textures de la plaine de Kibati (27/12), dessinées ici : grandes herbes sèches et dorées (image de référence de dev) et toile de jute des sacs de sable.
   Écrit decors/kibati/herbe_or.png (256 x 256, découpée) et decors/kibati/sac.png (128 x 128)."""
import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'decors', 'kibati'); os.makedirs(D, exist_ok=True); rnd = random.Random(2708)
E = 4; W = 256 * E
im = Image.new('RGBA', (W, W), (176, 146, 84, 0)); d = ImageDraw.Draw(im)
def brin(x, y, h, courbe, l, c, epi):
    """une tige courbée, plus fine en haut ; epi : panache clair au bout"""
    n = 12; g, dr = [], []
    for k in range(n + 1): t = k / n; cx = x + courbe * t * t; cy = y - h * t; e = l * (1 - .82 * t); g.append((cx - e, cy)); dr.append((cx + e, cy))
    for k in range(n): f = .62 + .42 * k / n; d.polygon([g[k], dr[k], dr[k + 1], g[k + 1]], fill=tuple(int(min(255, v * f)) for v in c) + (255,))
    if epi:
        hx, hy = x + courbe, y - h
        for k in range(9): t = k / 8; r = (1 - abs(t - .35) * 1.1) * epi * l; px = hx + courbe * .10 * (t - .5); py = hy + h * .20 * (1 - t) - h * .06 * t; d.ellipse([px - r, py - r * 2.8, px + r, py + r * 2.8], fill=(int(214 + 26 * t), int(188 + 30 * t), int(128 + 40 * t), 255))
OR = [(206, 172, 98), (188, 152, 84), (222, 190, 118), (170, 138, 76), (196, 168, 104), (154, 134, 74)]
def touffe(x0, x1, y, haut, nb, epis, larg):
    m = (x0 + x1) / 2; w = (x1 - x0) / 2
    for k in range(nb): u = rnd.uniform(-1, 1); h = haut * rnd.uniform(.55, 1.0) * (1 - .30 * abs(u)); brin((m + u * w * .60) * E, y * E, h * E, u * w * .42 * E * rnd.uniform(.4, 1.1), larg * E * rnd.uniform(.7, 1.2), rnd.choice(OR), rnd.uniform(.75, 1.15) if rnd.random() < epis else 0)
touffe(0, 256, 128, 122, 260, .30, 1.45)      # rangée haute, large : 0,0 - 256,128
touffe(0, 128, 256, 118, 110, .28, 1.4)       # touffe haute : 0,128 - 128,256
touffe(128, 256, 256, 84, 130, .10, 1.4)      # touffe basse, sans épis : 128,176 - 256,256
im = im.resize((256, 256), Image.BOX); a = np.asarray(im).copy(); a[..., 3] = np.where(a[..., 3] > 96, 255, 0); a[126:130, :, 3] = np.where(np.arange(4)[:, None] >= 2, 0, a[126:130, :, 3]); Image.fromarray(a).save(os.path.join(D, 'herbe_or.png'))
# toile de jute : trame, plis dans la longueur, poussière, coutures sombres aux deux bouts
n = 128; r = np.random.RandomState(5); y, x = np.mgrid[0:n, 0:n].astype(float)
def doux(s, g): q = np.random.RandomState(g).rand(n, n); f = np.fft.fft2(q); k = np.hypot(*np.meshgrid(np.fft.fftfreq(n), np.fft.fftfreq(n))); q = np.fft.ifft2(f * np.exp(-(k * s) ** 2)).real; return (q - q.mean()) / q.std()
v = 1 + .055 * np.sin(x * math.pi) + .05 * np.sin(y * math.pi) + .05 * r.randn(n, n) + .035 * doux(14, 1) + .02 * doux(5, 2)
v += .05 * np.sin(y / n * 2 * math.pi * 3 + .8 * doux(16, 3))
bord = np.minimum(x, n - 1 - x); v *= .70 + .30 * np.clip(bord / 9, 0, 1); v *= 1 - .22 * ((np.abs(bord - 6) < 1) & (y % 5 < 3))
c = np.array([196, 174, 132.])[None, None] * v[..., None]; c = c * (1 - np.clip(doux(20, 4) * .10, 0, .25))[..., None] + np.array([150, 118, 82.]) * np.clip(doux(20, 4) * .10, 0, .25)[..., None]
Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).save(os.path.join(D, 'sac.png'))
