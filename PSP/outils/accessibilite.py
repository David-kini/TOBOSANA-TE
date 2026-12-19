#!/usr/bin/env python3
"""accessibilite.py audit.json [x z] : remplissage (flood fill) de la carte sur une grille de 0,5 m avec un joueur de rayon 0,5 m (mêmes boîtes et cercles que monde_pousser).
Affiche la surface accessible, les poches fermées, et si le joueur peut atteindre le bord de la carte (bande de 3 m)."""
import json, sys, math
import numpy as np
from collections import deque
A = json.load(open(sys.argv[1])); D = A['demi']; R = 0.5; G = 0.5
sx, sz = (float(sys.argv[2]), float(sys.argv[3])) if len(sys.argv) > 3 else (-13.0, -60.0)
n = int(2 * D / G) + 1; org = -D
xs = org + np.arange(n) * G
X, Z = np.meshgrid(xs, xs)
bloque = np.zeros((n, n), bool)
for cx, cz, hx, hz, c, s, h in A['boites']:
    r = hx + hz + R + 1
    i0, i1 = int((cx - r - org) / G), int((cx + r - org) / G) + 1; j0, j1 = int((cz - r - org) / G), int((cz + r - org) / G) + 1
    i0, j0 = max(i0, 0), max(j0, 0)
    if i0 >= n or j0 >= n: continue
    xx, zz = X[j0:j1, i0:i1] - cx, Z[j0:j1, i0:i1] - cz
    lx, lz = xx * c - zz * s, xx * s + zz * c
    qx, qz = np.clip(lx, -hx, hx), np.clip(lz, -hz, hz)
    bloque[j0:j1, i0:i1] |= (lx - qx) ** 2 + (lz - qz) ** 2 < R * R
for cx, cz, r0 in A['cercles']:
    r = r0 + R + 1
    i0, i1 = int((cx - r - org) / G), int((cx + r - org) / G) + 1; j0, j1 = int((cz - r - org) / G), int((cz + r - org) / G) + 1
    i0, j0 = max(i0, 0), max(j0, 0)
    if i0 >= n or j0 >= n: continue
    bloque[j0:j1, i0:i1] |= (X[j0:j1, i0:i1] - cx) ** 2 + (Z[j0:j1, i0:i1] - cz) ** 2 < (r0 + R) ** 2
vu = np.zeros((n, n), bool); si, sj = int((sx - org) / G), int((sz - org) / G)
if bloque[sj, si]: print('départ bloqué'); sys.exit(1)
q = deque([(si, sj)]); vu[sj, si] = True
while q:
    i, j = q.popleft()
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        a, b = i + di, j + dj
        if 0 <= a < n and 0 <= b < n and not vu[b, a] and not bloque[b, a]: vu[b, a] = True; q.append((a, b))
libre = ~bloque
bande = (np.abs(X) > D - 3) | (np.abs(Z) > D - 3)
print('cellules libres %d (%.0f m²), accessibles depuis le départ %d (%.1f %%)' % (libre.sum(), libre.sum() * G * G, vu.sum(), 100 * vu.sum() / libre.sum()))
print('cellules du bord (bande 3 m) accessibles :', int((vu & bande).sum()), 'sur', int((libre & bande).sum()))
# où sont les accès au bord : regrouper par côté
for nom, m in (('nord', Z < -D + 3), ('sud', Z > D - 3), ('ouest', X < -D + 3), ('est', X > D - 3)):
    pts = np.argwhere(vu & m)
    print('  bord', nom, ':', len(pts), 'cellules accessibles', ('(x/z de %.0f à %.0f)' % ((xs[pts[:, 1].min()], xs[pts[:, 1].max()]) if nom in ('nord', 'sud') else (xs[pts[:, 0].min()], xs[pts[:, 0].max()]))) if len(pts) else '')
if len(sys.argv) > 4:
    from PIL import Image
    im = np.zeros((n, n, 3), np.uint8); im[bloque] = (80, 80, 80); im[vu] = (60, 160, 60); im[libre & ~vu] = (200, 60, 60); Image.fromarray(im).resize((n * 2, n * 2), Image.NEAREST).save(sys.argv[4])
