"""Places des arbres isolés, autour du plateau et dans la brume de la vallée.
Usage : python arbres_places.py ARBRES.bin      (lit ARBRES.bin.tex et ARBRES.bin.cotes.npy écrits par arbres_blender.py)"""
import sys, os, math, struct, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from carte import altitude, bord, fbm, lisse
sortie = sys.argv[1]; tex = open(sortie + '.tex', 'rb').read(); cotes = np.load(sortie + '.cotes.npy')
r = np.random.default_rng(31); L = []; q = np.arange(20, 110, 1.0); essais = 0
while len(L) < 520 and essais < 60000:
    essais += 1; a = r.uniform(-180, 180); d = 14 + 390 * r.random() ** .72; x0, y0 = math.sin(math.radians(a)), math.cos(math.radians(a)); R0 = q[np.argmax(bord(x0 * q, -11 + y0 * q) > 0)]
    x, y = x0 * (R0 + d), -11 + y0 * (R0 + d); az = math.degrees(math.atan2(x, y)); rr = math.hypot(x, y)
    if fbm(x / 46, y / 46, 140, 3) < .50 - .06 * float(lisse(70, 250, d)): continue          # bosquets
    if 4 < az < 30 and (rr > 200 or r.random() < .90): continue                               # la falaise et le champ de l'image restent dégagés
    if 30 <= az < 100 and rr > 200: continue                                                  # derrière : la forêt du plateau voisin
    if d < 24 and r.random() < .55: continue
    z = float(altitude(x, y)) if abs(x) < 92 and -80 < y < 60 else -31.0; z = max(z, -31.5); e = r.uniform(.70, 1.20) * (.62 if d < 34 else 1)
    if z + 12 * e > -2.5: e *= .6
    if any((x - p[0]) ** 2 + (y - p[1]) ** 2 < 6.5 ** 2 for p in L): continue
    A = az % 360; k = int(r.integers(0, 4)); mi = 0                                            # image selon le côté d'où vient le soleil
    if 225 < A < 315: k = 4 + int(r.integers(0, 2)); mi = int(r.integers(0, 2))
    elif 45 < A < 135: k = 6 + int(r.integers(0, 2)); mi = int(r.integers(0, 2))
    elif 135 <= A <= 225: mi = 1
    L.append((x, y, z, cotes[k] * e, k, mi, r.uniform(.72, 1.0)))
b = b''
for x, y, z, c, k, mi, v in L: g = int(255 * v); b += struct.pack('<5f4BI', x, z - 1.2, -y, c, c, k, mi, 0, 0, 0xff000000 | g << 16 | g << 8 | g)
open(sortie, 'wb').write(struct.pack('<II', len(tex), len(L)) + tex + b); d = np.hypot([p[0] for p in L], [p[1] for p in L]); print('arbres placés', len(L), 'texture', len(tex), 'distance', np.percentile(d, [5, 50, 95]).round())
