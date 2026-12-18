#!/usr/bin/env python3
"""Fabrique les petites textures à transparence de la carte PSP (feuillage, touffes d'herbe, ombre ronde).

Comme dans les jeux PSP de l'époque : un arbre = tronc + quelques plans croisés couverts d'une texture
« bouquet de feuilles » découpée (test alpha, sans tri ni mélange coûteux). Les feuilles et brins viennent
des textures CC0 Poly Haven déjà présentes dans ASSETS (feuilles isolées sur fond noir).

Sorties (RGBA) dans monde/ : feuilles.png (bouquet), feuilles_sombre.png (variante), touffe.png (herbe), ombre.png.
"""
import os, random, math
import numpy as np
from PIL import Image, ImageFilter, ImageEnhance

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = '/home/user/tobosana-te/ASSETS/models/vegetation/'
SORTIE = os.path.join(RACINE, 'monde')
rnd = random.Random(2012)


def decouper(chemin, seuil=28):
    """feuilles isolées sur fond noir -> liste d'images RGBA (une par feuille)"""
    im = Image.open(chemin).convert('RGB')
    a = np.asarray(im).astype(np.int32)
    masque = a.max(2) > seuil
    from scipy import ndimage
    lab, n = ndimage.label(masque)
    out = []
    for k, sl in enumerate(ndimage.find_objects(lab)):
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        if h * w < 2500:
            continue
        rgba = np.zeros((h, w, 4), np.uint8)
        rgba[..., :3] = a[sl].astype(np.uint8)
        rgba[..., 3] = np.where(lab[sl] == k + 1, 255, 0)
        out.append(Image.fromarray(rgba))
    return out


def bouquet(feuilles, taille, teinte, graine, densite=230):
    """bouquet de feuilles : forme ronde irrégulière, plus sombre au centre et en bas"""
    r = random.Random(graine)
    T = taille * 4
    can = Image.new('RGBA', (T, T), (0, 0, 0, 0))
    for i in range(densite):
        # position dans un disque irrégulier, plus dense au centre
        ang = r.uniform(0, 2 * math.pi)
        bord = 0.80 + 0.16 * math.sin(ang * 3 + graine) + 0.08 * math.sin(ang * 7)
        d = (r.random() ** 0.6) * bord * T * 0.47
        x, y = T / 2 + math.cos(ang) * d, T / 2 + math.sin(ang) * d
        f = r.choice(feuilles)
        s = r.uniform(0.16, 0.26) * T / max(f.size)
        g = f.resize((max(2, int(f.width * s)), max(2, int(f.height * s))), Image.LANCZOS).rotate(r.uniform(0, 360), expand=True, resample=Image.BICUBIC)
        # ombre interne : feuilles du centre et du bas plus sombres
        k = 0.55 + 0.45 * (d / (T * 0.47)) * 0.6 + 0.25 * (1 - y / T)
        g = ImageEnhance.Brightness(g).enhance(min(1.25, k * r.uniform(0.85, 1.1)))
        can.alpha_composite(g, (int(x - g.width / 2), int(y - g.height / 2)))
    arr = np.asarray(can).astype(np.float32)
    arr[..., :3] *= np.array(teinte)[None, None, :]
    arr = np.clip(arr, 0, 255).astype(np.uint8)
    return Image.fromarray(arr).resize((taille, taille), Image.LANCZOS)


def touffe(brins, taille, graine):
    r = random.Random(graine)
    T = taille * 4
    can = Image.new('RGBA', (T, T), (0, 0, 0, 0))
    for i in range(60):
        b = r.choice(brins)
        h = r.uniform(0.45, 0.95) * T
        s = h / b.height
        g = b.resize((max(2, int(b.width * s * 0.7)), int(h)), Image.LANCZOS).rotate(r.uniform(-18, 18), expand=True, resample=Image.BICUBIC)
        x = T / 2 + r.gauss(0, T * 0.16)
        g = ImageEnhance.Brightness(g).enhance(r.uniform(0.8, 1.2))
        can.alpha_composite(g, (int(x - g.width / 2), T - g.height))
    arr = np.asarray(can).astype(np.float32)
    # brins secs (beiges) ramenés vers le vert de la saison des pluies
    gris = arr[..., :3].mean(2, keepdims=True)
    arr[..., :3] = gris * np.array([0.62, 0.92, 0.42])[None, None, :] * 1.05
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).resize((taille, taille), Image.LANCZOS)


def ombre(taille):
    y, x = np.mgrid[0:taille, 0:taille] / (taille - 1) * 2 - 1
    d = np.sqrt(x * x + y * y)
    t = np.clip((1 - d) / 0.4, 0, 1)          # plein au centre, bord doux sur 40 % du rayon
    a = (t * t * (3 - 2 * t)) * 255
    rgba = np.zeros((taille, taille, 4), np.uint8); rgba[..., 3] = a.astype(np.uint8)
    return Image.fromarray(rgba)


if __name__ == '__main__':
    fe = decouper(A + 'island_tree_01/textures/island_tree_01_leaves_diff_1k.jpg')
    print(len(fe), 'feuilles découpées')
    bouquet(fe, 256, (0.95, 1.05, 0.85), 1).save(os.path.join(SORTIE, 'feuilles.png'))
    bouquet(fe, 256, (0.78, 0.92, 0.62), 2).save(os.path.join(SORTIE, 'feuilles_sombre.png'))
    br = [b for b in decouper(A + 'grass_medium_02/textures/grass_medium_02_diff_1k.jpg', 20) if b.height > 3 * b.width]
    print(len(br), 'brins découpés')
    touffe(br, 128, 3).save(os.path.join(SORTIE, 'touffe.png'))
    ombre(32).save(os.path.join(SORTIE, 'ombre.png'))
