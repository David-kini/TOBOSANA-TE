#!/usr/bin/env python3
"""Fabrique src/police_hud.h : deux polices lissées (anticrénelées) pour le HUD de la PSP.

  petite : Barlow SemiBold 12 px (texte, messages)      - SIL Open Font License (ASSETS/fonts du jeu PC)
  grande : Oswald 22 px (compteurs, titres)              - SIL Open Font License
Atlas 256 x 256 en niveaux d'alpha (8 bits) + table des glyphes (x, y, l, h, décalage x, décalage y, avance).
"""
import os
from PIL import Image, ImageDraw, ImageFont

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = '/home/user/tobosana-te/ASSETS/fonts/'
CARS = [chr(c) for c in range(32, 127)] + list('àâäçéèêëîïôöùûüÀÂÇÉÈÊÎÔÙÛœŒ’…«»°')
POLICES = [('petite', F + 'Barlow-SemiBold.ttf', 12), ('grande', F + 'Oswald-Variable.ttf', 22)]
T = 256

atlas = Image.new('L', (T, T), 0)
x = y = 1; ligne = 0
tables = []
for nom, chemin, taille in POLICES:
    f = ImageFont.truetype(chemin, taille)
    if 'Oswald' in chemin:
        try: f.set_variation_by_name('Bold')
        except Exception: pass
    asc, desc = f.getmetrics()
    glyphes = []
    for ch in CARS:
        l, t, r, b = f.getbbox(ch)
        w, h = max(1, r - l), max(1, b - t)
        av = int(round(f.getlength(ch)))
        if ch == ' ':
            glyphes.append((0, 0, 0, 0, 0, 0, av)); continue
        if x + w + 1 > T:
            x = 1; y += ligne + 1; ligne = 0
        im = Image.new('L', (w, h), 0)
        ImageDraw.Draw(im).text((-l, -t), ch, font=f, fill=255)
        atlas.paste(im, (x, y))
        glyphes.append((x, y, w, h, l, t, av))
        x += w + 1; ligne = max(ligne, h)
    tables.append((nom, asc + desc, glyphes))
    x = 1; y += ligne + 2; ligne = 0
assert y < T, 'atlas trop petit'

o = ['/* Généré par outils/police_hud.py : polices Barlow SemiBold 12 px et Oswald 22 px (SIL Open Font License). */',
     '#ifndef POLICE_HUD_H', '#define POLICE_HUD_H',
     '#define POLICE_NB %d' % len(CARS),
     'static const unsigned short police_codes[POLICE_NB] = {%s};' % ','.join(str(ord(c)) for c in CARS),
     'typedef struct { unsigned char x, y, l, h; signed char dx, dy, av, _p; } Glyphe;']
for nom, hauteur, g in tables:
    o.append('#define POLICE_%s_HAUTEUR %d' % (nom.upper(), hauteur))
    o.append('static const Glyphe police_%s[POLICE_NB] = {%s};' % (nom, ','.join('{%d,%d,%d,%d,%d,%d,%d,0}' % v for v in g)))
px = atlas.tobytes()
o.append('static const unsigned char police_atlas[%d] __attribute__((aligned(16))) = {' % len(px))
for i in range(0, len(px), 64):
    o.append(','.join(str(b) for b in px[i:i + 64]) + ',')
o.append('};')
o.append('#endif')
open(os.path.join(RACINE, 'src', 'police_hud.h'), 'w').write('\n'.join(o) + '\n')
atlas.save(os.path.join(RACINE, 'monde', 'police_hud_apercu.png'))
print('atlas utilisé jusqu\'à y =', y)
