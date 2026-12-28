#!/usr/bin/env python3
"""Fabrique l'affichage du jeu (HUD, trois formes) : data/hud.bin et src/hud_atlas.h.

Deux images, deux fois plus fines que l'écran de la PSP : une fois réduites, elles restent nettes sur la console et sur un téléphone.
  1. lettres, chiffres, pictogrammes et rangées de cases : 512 x 256, 16 couleurs (64 Ko). Chaque point est sur le chemin
     « rien, contour noir, blanc » ; le jeu multiplie par sa couleur : le blanc la prend, le contour reste noir.
  2. armes, camion et drapeau : 256 x 128, 256 couleurs (32 Ko).
Sources : outils/hud_formes/*.png (pictogrammes de la maquette du 28/12, 8 points par point d'écran ; armes_*.png : silhouettes de la prairie)
et les polices du jeu PC, Barlow SemiBold et Oswald (SIL Open Font License).
Usage : python3 outils/hud_formes.py [apercu.png]
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.dirname(ICI)
FONTES = os.path.join(os.path.dirname(RACINE), 'ASSETS', 'fonts'); SOURCES = os.path.join(ICI, 'hud_formes')
CONTOUR = .62          # opacité du contour noir
DEHORS, DEDANS = 4, 11  # 16 couleurs : 0 = rien, 1 à 4 = contour, 5 à 15 = du contour au blanc
CARS = [chr(c) for c in range(32, 127) if chr(c) not in '#$&*<=>@[\\]^_`{|}~'] + list('àâäçéèêëîïôöùûüÀÂÇÉÈÊÎÔÙÛœŒ’…«»°')
CHIFFRES = list('0123456789/:')
S = 4                  # finesse du calcul


def reduire(a, k):
    h, l = a.shape[0] // k * k, a.shape[1] // k * k
    return a[:h, :l].reshape(h // k, k, l // k, k, *a.shape[2:]).mean((1, 3))


def seize(blanc, contour):
    """part de blanc et part de contour (0 à 1) -> une des 16 couleurs"""
    dehors = np.rint(np.clip(contour, 0, 1) * DEHORS); dedans = np.rint(np.clip(blanc, 0, 1) * DEDANS)
    return np.where(dedans > 0, DEHORS + dedans, dehors).astype(np.uint8)


def picto(nom, k=4):
    a = np.asarray(Image.open(os.path.join(SOURCES, nom + '.png')).convert('RGBA'), np.float32) / 255
    al = a[..., 3]; bl = al * a[..., 0]; l, h = -(-a.shape[1] // k), -(-a.shape[0] // k)
    p = np.zeros((h * k, l * k, 2), np.float32); p[:a.shape[0], :a.shape[1], 0] = bl; p[:a.shape[0], :a.shape[1], 1] = al
    p = reduire(p, k); bl, al = p[..., 0], p[..., 1]
    return seize(bl, (al - bl) / np.maximum(1e-3, (1 - bl) * CONTOUR))


def police(fichier, taille, cars, graisse=None, contour=1.5):
    f = ImageFont.truetype(os.path.join(FONTES, fichier), taille * S)
    if graisse: f.set_variation_by_axes([graisse])
    e = int(round(contour * S)); r = []
    for c in cars:
        g, h, d, b = f.getbbox(c); av = f.getlength(c) / S
        if c == ' ' or d <= g: r.append((c, None, 0, 0, av)); continue
        x0, y0 = (g - e) // S - 1, (h - e) // S - 1; l, n = -(-(d + e) // S) + 1 - x0, -(-(b + e) // S) + 1 - y0   # calé sur les points de l'atlas
        im = [Image.new('L', (l * S, n * S), 0) for _ in range(2)]
        ImageDraw.Draw(im[0]).text((-x0 * S, -y0 * S), c, font=f, fill=255)
        ImageDraw.Draw(im[1]).text((-x0 * S, -y0 * S), c, font=f, fill=255, stroke_width=e, stroke_fill=255)
        a, o = (reduire(np.asarray(i, np.float32) / 255, S) for i in im); m = seize(a, o)
        ys, xs = np.nonzero(m); y1, y2, x1, x2 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        r.append((c, m[y1:y2, x1:x2], x0 + x1, y0 + y1 - f.getmetrics()[0] / S, av))   # décalages depuis la ligne d'écriture
    return r


def ranger(boites, L, H):
    """place des rectangles (l, h), un point vide autour : ligne d'horizon, du plus haut au plus bas"""
    N = len(boites); hasard = np.random.default_rng(3); ordres = [sorted(range(N), key=lambda i: (-boites[i][1], -boites[i][0])), sorted(range(N), key=lambda i: -boites[i][0] * boites[i][1])]
    if N < 20: ordres += [list(hasard.permutation(N)) for _ in range(400)]
    for ordre in ordres:
        ciel = [1] * L; places = [None] * N; bon = True
        for i in ordre:
            l, h = boites[i]; mieux = None
            for x in range(1, L - l):
                y = max(ciel[x:x + l + 1])
                if y + h + 1 <= H and (mieux is None or y < mieux[0]): mieux = (y, x)
            if mieux is None: bon = False; break
            y, x = mieux; places[i] = (x, y)
            for k in range(x, x + l + 1): ciel[k] = y + h + 1
        if bon: return places, max(ciel)
    sys.exit('atlas trop petit (%d x %d)' % (L, H))


def tresser(a):
    """ordre des octets que la puce graphique lit le plus vite : pavés de 16 octets x 8 lignes"""
    h, l = a.shape
    return a.reshape(h // 8, 8, l // 16, 16).transpose(0, 2, 1, 3).tobytes()


# ---------------------------------------------------------------- 1. lettres, chiffres, pictogrammes, cases
polices = [('TEXTE', police('Barlow-SemiBold.ttf', 25, CARS)), ('CHIFFRE', police('Oswald-Variable.ttf', 30, CHIFFRES, 600, 1.6)), ('GROS', police('Oswald-Variable.ttf', 42, CHIFFRES, 700, 1.9))]
PICTOS = ['goutte_fond', 'goutte_plein', 'personne', 'barre', 'grenade', 'bombe', 'grenade_g', 'bombe_g', 'detonateur', 'maison', 'etoile', 'losange', 'losange_p', 'carre', 'rond', 'moi', 'pointe', 'accroupi', 'couche', 'croix', 'bande', 'trait', 'cases_vie', 'cases_etape', 'balles_30', 'balles_20', 'balles_10']
images = [picto(n) for n in PICTOS]; tout = images + [g[1] for _, p in polices for g in p if g[1] is not None]
places, haut1 = ranger([(i.shape[1], i.shape[0]) for i in tout], 512, 256)
A = np.zeros((256, 512), np.uint8)
for i, (x, y) in zip(tout, places): A[y:y + i.shape[0], x:x + i.shape[1]] = i

# ---------------------------------------------------------------- 2. armes, camion, drapeau
IMAGES = ['arme_ak', 'arme_machette', 'arme_svd', 'arme_vss', 'arme_pompe', 'arme_scorpion', 'arme_pistolet', 'arme_pkp', 'camion', 'drapeau']
FICHIERS = {'camion': 'arme_camion'}
def couleur(nom):
    a = np.asarray(Image.open(os.path.join(SOURCES, FICHIERS.get(nom, nom) + '.png')).convert('RGBA'), np.float32) / 255; k = 4
    l, h = -(-a.shape[1] // k), -(-a.shape[0] // k); p = np.zeros((h * k, l * k, 4), np.float32); p[:a.shape[0], :a.shape[1]] = a; p[..., :3] *= p[..., 3:]
    p = reduire(p, k); return p   # couleurs multipliées par l'opacité
photos = [couleur(n) for n in IMAGES]
NA, NL = 15, 12        # opacités et gris des armes
pal = [(0, 0, 0, 0)] + [(g / (NL - 1),) * 3 + (o / NA,) for o in range(1, NA + 1) for g in range(NL)]
def gris(p):
    o = np.rint(p[..., 3] * NA).astype(int); g = np.rint(np.clip(p[..., 1] / np.maximum(p[..., 3], 1e-3) / .95, 0, 1) * (NL - 1)).astype(int)
    return np.where(o == 0, 0, 1 + (o - 1) * NL + g).astype(np.uint8)
def palette_drapeau(p, n):   # moyennes mobiles sur les couleurs du drapeau
    v = p.reshape(-1, 4); v = v[v[:, 3] > .03]; g = np.random.default_rng(1); c = v[g.choice(len(v), n, replace=False)]
    for _ in range(25):
        q = ((v[:, None] - c[None]) ** 2).sum(2).argmin(1)
        for k in range(n):
            if (q == k).any(): c[k] = v[q == k].mean(0)
    return c
nd = 256 - len(pal); cd = palette_drapeau(photos[-1], nd); base = len(pal); pal += [tuple(c[:3] / max(c[3], 1e-3)) + (c[3],) for c in cd]
def drapeau(p):
    q = ((p[..., None, :] - cd[None, None]) ** 2).sum(-1).argmin(-1) + base
    return np.where(p[..., 3] < .03, 0, q).astype(np.uint8)
indices = [gris(p) for p in photos[:-1]] + [drapeau(photos[-1])]
places2, haut2 = ranger([(i.shape[1], i.shape[0]) for i in indices], 256, 128)
B = np.zeros((128, 256), np.uint8)
for i, (x, y) in zip(indices, places2): B[y:y + i.shape[0], x:x + i.shape[1]] = i

# ---------------------------------------------------------------- écriture
def rgba(r, g, b, a): return bytes(int(round(min(1, max(0, v)) * 255)) for v in (r, g, b, a))
pal16 = [(0, 0, 0, 0)] + [(0, 0, 0, CONTOUR * k / DEHORS) for k in range(1, DEHORS + 1)]
for k in range(1, DEDANS + 1): f = k / DEDANS; a = f + (1 - f) * CONTOUR; pal16.append((f / a,) * 3 + (a,))
quatre = (A[:, 0::2] | A[:, 1::2] << 4).astype(np.uint8)   # deux points par octet, le premier dans les bits bas
with open(os.path.join(RACINE, 'data', 'hud.bin'), 'wb') as f:
    f.write(b'HUD1' + bytes(12) + b''.join(rgba(*c) for c in pal16) + b''.join(rgba(*c) for c in pal) + bytes(48) + tresser(quatre) + tresser(B))
o = ['/* Généré par outils/hud_formes.py (ne pas modifier à la main) : lettres, chiffres, pictogrammes et armes de l\'affichage ; les images sont dans data/hud.bin. */',
     '#ifndef HUD_ATLAS_H', '#define HUD_ATLAS_H', 'typedef struct { short u, v; unsigned char l, h; } HfImage;                 /* en points d\'atlas : deux par point d\'écran */',
     'typedef struct { unsigned short code; short u, v; unsigned char l, h; signed char dx, dy; float av; } HfGlyphe;   /* dx, dy : depuis la plume, sur la ligne d\'écriture */']
o.append('#define HF_LETTRES 1152   /* où commencent les deux images dans data/hud.bin */\n#define HF_PHOTOS %d\n#define HF_TAILLE %d' % (1152 + 65536, 1152 + 65536 + 32768))
o.append('enum { %s, HI_NB };' % ', '.join('HI_' + n.upper() for n in PICTOS))
o.append('static const HfImage hf_images[HI_NB] = {%s};' % ', '.join('{%d, %d, %d, %d}' % (x, y, i.shape[1], i.shape[0]) for i, (x, y) in zip(images, places)))
o.append('enum { %s, HP_NB };' % ', '.join('HP_' + n.upper() for n in IMAGES))
o.append('static const HfImage hf_photos[HP_NB] = {%s};' % ', '.join('{%d, %d, %d, %d}' % (x, y, i.shape[1], i.shape[0]) for i, (x, y) in zip(indices, places2)))
k = len(images)
for nom, p in polices:
    l = []
    for c, m, dx, dy, av in p:
        if m is None: l.append('{%d, 0, 0, 0, 0, 0, 0, %.3ff}' % (ord(c), av)); continue
        x, y = places[k]; k += 1; l.append('{%d, %d, %d, %d, %d, %d, %d, %.3ff}' % (ord(c), x, y, m.shape[1], m.shape[0], dx, round(dy), av))
    o.append('#define HF_%s_NB %d' % (nom, len(l))); o.append('static const HfGlyphe hf_%s[HF_%s_NB] = {%s};' % (nom.lower(), nom, ', '.join(l)))
o += ['#endif']
open(os.path.join(RACINE, 'src', 'hud_atlas.h'), 'w').write('\n'.join(o) + '\n')
print('lettres et pictogrammes : %d lignes sur 256 ; armes : %d lignes sur 128 ; hud.bin : %d octets' % (haut1, haut2, os.path.getsize(os.path.join(RACINE, 'data', 'hud.bin'))))
if len(sys.argv) > 1:   # aperçu, sur un fond de couleur
    fond = np.array([110, 120, 90], np.float32); im = []
    for a, p in ((A, pal16), (B, pal)):
        t = np.array(p, np.float32)[a]; im.append(fond * (1 - t[..., 3:]) + t[..., :3] * 255 * t[..., 3:])
    v = np.zeros((256 + 128, 512, 3), np.float32) + 40; v[:256] = im[0]; v[256:, :256] = im[1]; Image.fromarray(v.astype(np.uint8)).resize((1024, 768), Image.NEAREST).save(sys.argv[1])
