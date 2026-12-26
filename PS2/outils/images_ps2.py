#!/usr/bin/env python3
"""images_ps2.py DOSSIER_POLICES DOSSIER_SORTIE : lettres et grandes images à la finesse exacte de l'écran de la PS2 (640 x 448).
Écrit src/police_ps2.h et DOSSIER_SORTIE/{menu_fond,photo_feu,logo}.bin (640 x 448, palette de 256 couleurs), pris à la place de ceux de PSP/data."""
import os, struct, sys
from PIL import Image, ImageDraw, ImageFont
ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PSP = os.path.join(ICI, '..', 'PSP'); POL, SORTIE = sys.argv[1:3]
SX, SY, F, T = 640 / 480 * .94, 448 / 272 * .94, 8, (512, 256)   # .94 : zone_sure de gu_ps2.c ; F : suréchantillonnage
CARS = [chr(c) for c in range(32, 127)] + list('àâäçéèêëîïôöùûüÀÂÇÉÈÊÎÔÙÛœŒ’…«»°')
atlas = Image.new('L', T, 0); tables = []; tous = []
for nom, fich, taille in (('petite', 'Barlow-SemiBold.ttf', 12), ('grande', 'Oswald-Variable.ttf', 22)):
    f = ImageFont.truetype(os.path.join(POL, fich), taille * F)
    if 'Oswald' in fich: f.set_variation_by_name('Bold')
    g = []
    for ch in CARS:
        av = f.getlength(ch) / F + (.5 if ch == ' ' else 0); l, t, r, b = f.getbbox(ch); m = 16 * F
        if ch == ' ': g.append([0, 0, 0, 0, 0, 0, av]); continue
        X0, Y0, X1, Y1 = int(l / F * SX // 1), int(t / F * SY // 1), int(-(-r / F * SX // 1)), int(-(-b / F * SY // 1))
        c = Image.new('L', (r + 2 * m, b + 2 * m), 0); ImageDraw.Draw(c).text((m, m), ch, font=f, fill=255)
        im = c.resize((X1 - X0, Y1 - Y0), Image.BOX, box=(m + X0 / SX * F, m + Y0 / SY * F, m + X1 / SX * F, m + Y1 / SY * F)).point(lambda v: int(255 * (v / 255) ** .85 + .5))
        g.append([0, 0, X1 - X0, Y1 - Y0, X0 / SX, Y0 / SY, av]); tous.append((Y1 - Y0, im, g[-1]))
    tables.append((nom, g))
x = y = ligne = 0
for h, im, e in sorted(tous, key=lambda q: -q[0]):
    if x + im.width + 1 > T[0]: x = 0; y += ligne + 1; ligne = 0
    assert y + h <= T[1], 'atlas trop petit'
    atlas.paste(im, (x, y)); e[0], e[1] = x, y; x += im.width + 1; ligne = max(ligne, h)
o = ['/* Généré par outils/images_ps2.py : Barlow SemiBold et Oswald (SIL Open Font License), un point de lettre = un point d\'écran */', '#define POLICE_NB %d' % len(CARS), '#define POLICE_ECH_X %.6ff' % (1 / SX), '#define POLICE_ECH_Y %.6ff' % (1 / SY),
     'static const unsigned short police_codes[POLICE_NB] = {%s};' % ','.join(str(ord(c)) for c in CARS), 'typedef struct { unsigned short x, y, l, h; float dx, dy, av; } Glyphe;']
for nom, g in tables: o.append('static const Glyphe police_%s[POLICE_NB] = {%s};' % (nom, ','.join('{%d,%d,%d,%d,%.4ff,%.4ff,%.4ff}' % tuple(v) for v in g)))
px = atlas.tobytes(); o.append('static const unsigned char police_atlas[%d] __attribute__((aligned(64))) = {' % len(px)); o += [','.join(map(str, px[i:i + 64])) + ',' for i in range(0, len(px), 64)] + ['};']
open(os.path.join(ICI, 'src', 'police_ps2.h'), 'w').write('\n'.join(o) + '\n'); print('lettres : hauteur', y + ligne)
def image(im, nom):
    q = im.resize((640, 448), Image.LANCZOS).quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG); p = q.getpalette()[:768]
    open(os.path.join(SORTIE, nom), 'wb').write(b'LOGO' + struct.pack('<HH', 640, 448) + b''.join(struct.pack('<I', 0xff000000 | p[3 * i + 2] << 16 | p[3 * i + 1] << 8 | p[3 * i]) for i in range(256)) + q.tobytes())
M = os.path.join(PSP, 'monde')
im = Image.open(os.path.join(M, 'affiche_guerre_rdc.png')).convert('RGB'); w, h = im.size; image(im.crop((0, int(h * .06), w, h)), 'menu_fond.bin')
image(Image.open(os.path.join(M, 'photo_village_feu.png')).convert('RGB'), 'photo_feu.bin')
im = Image.open(os.path.join(M, 'logo_makila_affiche.jpg')).convert('RGB'); w, h = im.size; y0 = int(h * 300 / 1402); image(im.crop((0, y0, w, y0 + int(w * 272 / 480))), 'logo.bin')
