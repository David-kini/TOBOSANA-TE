#!/usr/bin/env python3
"""audit_carte.py : vue de dessus + statistiques de la carte (collisions, routes, vide) à partir de MAKILA_AUDIT=fichier.json (construire_monde.py).
Usage : audit_carte.py audit.json sortie.png [plan.json]"""
import json, sys, math
import numpy as np
from PIL import Image, ImageDraw
A = json.load(open(sys.argv[1])); sortie = sys.argv[2]
plan = json.load(open(sys.argv[3] if len(sys.argv) > 3 else '/home/user/tobosana-te/PLANS/zone_kivunda_plan.json'))
import os
T = json.load(open('/home/user/tobosana-te/PSP/monde/%s_terrain.json' % os.environ.get('MAKILA_ZONE', 'kivunda')))
CX = T['x0'] + T['taille'] / 2; CZ = T['z0'] + T['taille'] / 2; D = A['demi']; S = 4   # 4 px par mètre
W = int(2 * (D + 2) * S)
im = Image.new('RGB', (W, W), (40, 60, 40)); d = ImageDraw.Draw(im)
def P(x, z): return ((x + D + 2) * S, (z + D + 2) * S)
d.rectangle([P(-D, -D), P(D, D)], outline=(255, 255, 0))
for r in plan['rues']:
    pts = [P(x - CX, z - CZ) for x, z in r['points']]
    d.line(pts, fill=(150, 110, 80), width=int(r['largeur_m'] * S))
pts = [P(x - CX, z - CZ) for x, z in plan['route']['points']]; d.line(pts, fill=(150, 110, 80), width=int(plan['route']['largeur_m'] * S))
for r in A.get('rues_x', []):
    d.line([P(*q) for q in r[:-1]], fill=(150, 110, 80), width=int(r[-1] * S))
for c in A['cercles']: x, z, r = c; d.ellipse([P(x - r, z - r), P(x + r, z + r)], fill=(20, 90, 20))
for b in A['boites']:
    cx, cz, hx, hz, c, s, h = b
    pts = [P(cx + c * a - s * bb, cz + s * a + c * bb) for a, bb in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz))]
    d.polygon(pts, fill=(200, 200, 200) if h > 2.2 else (230, 140, 40), outline=(0, 0, 0))
for t, x, z, a in A['points']:
    col = {0: (0, 255, 255), 1: (255, 0, 0), 2: (0, 120, 255)}.get(int(t), (255, 0, 255))
    d.ellipse([P(x - 1.5, z - 1.5), P(x + 1.5, z + 1.5)], fill=col)
im.save(sortie)
# statistiques : bande de bord (20 m) et vide (cellules de 10 m sans boîte ni cercle à moins de 8 m)
obj = [(b[0], b[1]) for b in A['boites']] + [(c[0], c[1]) for c in A['cercles']]
O = np.array(obj)
def densite(x0, x1, z0, z1): return int(((O[:, 0] >= x0) & (O[:, 0] < x1) & (O[:, 1] >= z0) & (O[:, 1] < z1)).sum())
print('limites X,Z : +/-%.0f m' % D, ' objets de collision', len(obj))
for nom, r in (('ouest', (-D, -D + 20, -D, D)), ('est', (D - 20, D, -D, D)), ('nord', (-D, D, -D, -D + 20)), ('sud', (-D, D, D - 20, D))):
    print('bande', nom, 'objets', densite(*r))
vide = []
for gz in range(-int(D), int(D), 10):
    for gx in range(-int(D), int(D), 10):
        c = np.array([gx + 5, gz + 5]); dm = np.min(np.hypot(O[:, 0] - c[0], O[:, 1] - c[1]))
        if dm > 9: vide.append((gx + 5, gz + 5, round(float(dm), 1)))
print('cellules vides (> 9 m de tout obstacle) :', len(vide), vide[:40])
