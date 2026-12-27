"""Écussons des groupes pour l'écran de choix -> data/emblemes.bin (une texture 256 x 64 : FARDC, M23, terroristes, Patrick).
Les deux premiers sont ceux cousus sur les manches ; le troisième : deux fusils croisés, sans aucun signe religieux. Usage : emblemes.py sortie.bin [aperçu.png]"""
import sys, os
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [ICI, os.path.dirname(ICI)]
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import psptex
TRAV = os.environ.get('TRAVAIL', '/tmp/pj/w')
L, H = 480, 576                                              # dessin en grand, réduit à la fin


def contour(m=18):
    """même forme que les écussons brodés : haut arrondi, pointe en bas"""
    r = 36; p = [(m + r - r * np.cos(a), m + r - r * np.sin(a)) for a in np.linspace(0, np.pi / 2, 10)] + [(L - m - r + r * np.sin(a), m + r - r * np.cos(a)) for a in np.linspace(0, np.pi / 2, 10)]
    return p + [(L - m - 2, .72 * H), (L / 2, H - m), (m + 2, .72 * H)]


def fusil(longueur):
    """silhouette du fusil du jeu, vue de côté"""
    q = np.load(TRAV + '/psp/fusil_ak.npz'); P, F = q['P'], q['F']; c = P - P.mean(0); a = np.linalg.svd(c, full_matrices=False)[2]; u, v = c @ a[0], c @ a[1]
    if (np.abs(v[u > u.max() * .55]).mean() > np.abs(v[u < u.min() * .55]).mean()): u = -u           # bouche du canon (la partie fine) à droite
    if np.abs(v.min()) > np.abs(v.max()): v = -v                                                    # chargeur vers le bas de l'image
    e = longueur / np.ptp(u); X = np.stack([(u - u.min()) * e, (v - v.min()) * e], 1); im = Image.new('L', (longueur + 2, int(np.ptp(v) * e) + 2)); d = ImageDraw.Draw(im)
    for f in F: d.polygon([tuple(X[i] + 1) for i in f], fill=255)
    return im.filter(ImageFilter.MaxFilter(5))


def terroristes():
    im = Image.new('RGBA', (L, H)); d = ImageDraw.Draw(im); d.polygon(contour(), fill=(20, 20, 22, 255)); f = fusil(430); g = Image.new('L', (L, H))
    for s in (1, -1):
        r = (f if s > 0 else f.transpose(Image.FLIP_LEFT_RIGHT)).rotate(48 * s, expand=True, resample=Image.BICUBIC); c = Image.new('L', (L, H)); c.paste(r, (L // 2 - r.size[0] // 2, int(H * .43) - r.size[1] // 2)); h = c.filter(ImageFilter.MaxFilter(13)); g = Image.composite(Image.new('L', (L, H), 0), g, h); g = Image.composite(c, g, c.point(lambda x: 255 if x > 90 else 0))
    im = Image.composite(Image.new('RGBA', (L, H), (226, 226, 222, 255)), im, g); m = Image.new('L', (L, H)); ImageDraw.Draw(m).polygon(contour(), fill=255); im.putalpha(m); ImageDraw.Draw(im).line(contour() + contour()[:2], fill=(150, 150, 150, 255), width=9, joint='curve'); return im


def brode(nom):
    """écusson des manches, découpé à sa forme"""
    im = Image.open(TRAV + '/mat/%s.png' % nom).convert('RGB').resize((L, H), Image.LANCZOS).convert('RGBA'); m = Image.new('L', (L, H)); ImageDraw.Draw(m).polygon(contour(14), fill=255); im.putalpha(m); return im


def drapeau():
    im = Image.new('RGBA', (L, H)); f = Image.open(TRAV + '/mat/drapeau.png').convert('RGBA').resize((L - 20, int((L - 20) * .75)), Image.LANCZOS); im.paste(f, (10, (H - f.size[1]) // 2)); return im


T = Image.new('RGBA', (1024 * 2, 256 * 2))
for i, e in enumerate((brode('ecu_fardc'), brode('ecu_m23'), terroristes(), drapeau())): T.paste(e.resize((400, 480), Image.LANCZOS), (512 * i + 56, 16))
a = np.asarray(T, float) / 255; a[..., :3] *= a[..., 3:]; a = a.reshape(64, 8, 256, 8, 4).mean((1, 3)); nv = psptex.niveaux(a, 3); pal = psptex.palette(np.concatenate([n.reshape(-1, 4) for n in nv]), 256, 16)
with open(sys.argv[1], 'wb') as f: psptex.ecrire_t8(f, nv, pal, 1., .008)
if len(sys.argv) > 2: Image.alpha_composite(Image.new('RGBA', T.size, (120, 90, 90, 255)), T).convert('RGB').save(sys.argv[2])
