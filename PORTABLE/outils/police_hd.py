#!/usr/bin/env python3
"""police_hd.py DOSSIER_SORTIE : les lettres de PSP/outils/police_hud.py, quatre fois plus fines, mêmes hauteurs et presque mêmes largeurs.
Écrit PORTABLE/src/police_hd.h (mesures, en points de la console) et DOSSIER_SORTIE/police_hd.bin (atlas 1024 x 1024, un octet d'opacité par point)."""
import os, sys
from PIL import Image, ImageDraw, ImageFont
ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); F = os.path.join(ICI, 'polices'); K, T = 4, 1024
CARS = [chr(c) for c in range(32, 127)] + list('àâäçéèêëîïôöùûüÀÂÇÉÈÊÎÔÙÛœŒ’…«»°')
atlas = Image.new('L', (T, T), 0); x = y = 2; ligne = 0; tables = []
for nom, fich, taille in (('petite', 'Barlow-SemiBold.ttf', 12), ('grande', 'Oswald-Variable.ttf', 22)):
    f = ImageFont.truetype(os.path.join(F, fich), taille * K)
    if 'Oswald' in fich: f.set_variation_by_name('Bold')
    g = []
    for ch in CARS:
        av = f.getlength(ch) / K
        if ch == ' ': g.append((0, 0, 0, 0, 0, 0, av)); continue
        l, t, r, b = f.getbbox(ch); l -= 1; t -= 1; r += 1; b += 1; w, h = r - l, b - t
        if x + w + 3 > T: x = 2; y += ligne + 3; ligne = 0
        im = Image.new('L', (w, h), 0); ImageDraw.Draw(im).text((-l, -t), ch, font=f, fill=255); atlas.paste(im, (x, y))
        g.append((x, y, w, h, l / K, t / K, av)); x += w + 3; ligne = max(ligne, h)
    tables.append((nom, g)); x = 2; y += ligne + 3; ligne = 0
assert y < T, 'atlas trop petit'
o = ['/* Généré par outils/police_hd.py : Barlow SemiBold et Oswald (SIL Open Font License) */', '#define POLICE_NB %d' % len(CARS), '#define POLICE_FIN %d' % K, '#define POLICE_ATLAS %d' % T,
     'static const unsigned short police_codes[POLICE_NB] = {%s};' % ','.join(str(ord(c)) for c in CARS), 'typedef struct { unsigned short x, y, l, h; float dx, dy, av; } Glyphe;']
for nom, g in tables: o.append('static const Glyphe police_%s[POLICE_NB] = {%s};' % (nom, ','.join('{%d,%d,%d,%d,%.2ff,%.2ff,%.3ff}' % v for v in g)))
open(os.path.join(ICI, 'src', 'police_hd.h'), 'w').write('\n'.join(o) + '\n'); open(os.path.join(sys.argv[1], 'police_hd.bin'), 'wb').write(atlas.tobytes()); print('atlas utilisé jusqu\'à', y)
