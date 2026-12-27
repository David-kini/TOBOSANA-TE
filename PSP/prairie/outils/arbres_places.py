"""Places des arbres : lisière au pied du plateau (grandes images), puis bois dans la brume de la vallée.
Usage : python arbres_places.py ARBRES.bin      (lit ARBRES.bin.tex, ARBRES.bin.tex2 et ARBRES.bin.cotes.npy ; écrit ARBRES.bin)"""
import sys, os, math, struct, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from carte import altitude, bord, fbm, lisse
sortie = sys.argv[1]; tex = open(sortie + '.tex', 'rb').read(); tex2 = open(sortie + '.tex2', 'rb').read(); cotes = np.load(sortie + '.cotes.npy'); GRANDES = (0, 3, 4, 6)
r = np.random.default_rng(31); L = []; q = np.arange(20, 110, 1.0); essais = 0; TOTAL, LISIERE = 900, 46.0; nl = 0
while len(L) < TOTAL and essais < 90000:
    essais += 1; pres = essais % 5 == 0; a = r.uniform(-180, 180); d = r.uniform(15, LISIERE) if pres else LISIERE + 360 * r.random() ** .80
    x0, y0 = math.sin(math.radians(a)), math.cos(math.radians(a)); R0 = q[np.argmax(bord(x0 * q, -11 + y0 * q) > 0)]
    x, y = x0 * (R0 + d), -11 + y0 * (R0 + d); az = math.degrees(math.atan2(x, y)); rr = math.hypot(x, y)
    if fbm(x / 46, y / 46, 140, 3) < .50 - .07 * float(lisse(70, 250, d)): continue          # bosquets
    if 30 <= az < 100 and rr > 200: continue                                                  # derrière : la forêt du plateau voisin
    z = float(altitude(x, y)) if abs(x) < 92 and -80 < y < 60 else -31.0; z = max(z, -31.5); e = r.uniform(.70, 1.20) * (.70 if d < 34 else 1)
    A = az % 360; mi = int(r.integers(0, 2)); cote = lambda k: cotes[GRANDES[k - 8]] if k > 7 else cotes[k]      # image selon le côté d'où vient le soleil
    if 225 < A < 315: k = 10 if pres else 4 + int(r.integers(0, 2))
    elif 45 < A < 135: k = 11 if pres else 6 + int(r.integers(0, 2))
    else: k = 8 + int(r.integers(0, 2)) if pres else int(r.integers(0, 4)); mi = int(135 <= A <= 225)
    haut = -3.0 if pres else -8.0
    if 3 < az < 31: haut = -15.0                                                              # la falaise et le champ de l'image restent dégagés
    if rr > 200 and 3 < az < 31: continue
    if z + .93 * cote(k) * e > haut: e = (haut - z) / cote(k) / .93
    if e < .42: continue
    if any((x - p[0]) ** 2 + (y - p[1]) ** 2 < (5.2 if pres else 6.0) ** 2 for p in L): continue
    L.append((x, y, z, cote(k) * e, k, mi, r.uniform(.72, 1.0), int(d > 18))); nl += pres
b = b''
for x, y, z, c, k, mi, v, pied in L: g = int(255 * v); b += struct.pack('<5f4BI', x, z - .5, -y, c, c, k, mi, pied, 0, 0xff000000 | g << 16 | g << 8 | g)
open(sortie, 'wb').write(struct.pack('<III', len(tex), len(tex2), len(L)) + tex + tex2 + b); d = np.hypot([p[0] for p in L], [p[1] for p in L]); print('arbres placés', len(L), 'dont lisière', nl, 'textures', len(tex), len(tex2), 'distance', np.percentile(d, [5, 50, 95]).round())
