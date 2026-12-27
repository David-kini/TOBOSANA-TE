"""Petites images des armes pour le menu et l'écran de jeu -> data/icones.bin : une planche 256 x 256 (3 colonnes de 85 points, 5 rangées de 42), en gris, vues de profil.
Usage : python icones_armes.py SORTIE.bin [apercu.png]"""
import sys, os
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(ICI)]
from psptex import *
D = '/tmp/pj/w/psp/'; ORDRE = 'machette panga serpe combat m9 boucher ak m4 g3 pkp svd vss pompe scorpion pistolet'.split(); AXE = np.array([0, .287, .958]); FIL = np.array([0, .958, -.287]); L, H, S = 84, 41, 8

def dessiner(nom, lame):
    q = np.load(D + 'arme_%s.npz' % nom); P, F, U = q['P'], q['F'], q['U']; tx = np.asarray(Image.open(D + 'arme_%s.png' % nom).convert('L'), float) / 255; p = np.c_[P @ AXE, P @ FIL] if lame else np.c_[P[:, 1], -P[:, 2]]; prof = P[:, 0]
    a, b = p.min(0), p.max(0); d = b - a; e = min((L - 5) / d[0], (H - 5) / d[1]); e = min(e, 62 * (.30 / d[0]) ** .55 / .30 if d[0] < .5 else 1e9); p = ((p - (a + b) / 2) * e + [L / 2, H / 2]) * S; im = np.zeros((H * S, L * S)); z = np.full(im.shape, -1e9); couv = np.zeros_like(im)
    for t, u in zip(F, U):
        q = p[t]; x0, y0 = np.floor(q.min(0)).astype(int); x1, y1 = np.ceil(q.max(0)).astype(int) + 1; x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, L * S), min(y1, H * S)
        if x1 <= x0 or y1 <= y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5); d = (q[1, 0] - q[0, 0]) * (q[2, 1] - q[0, 1]) - (q[2, 0] - q[0, 0]) * (q[1, 1] - q[0, 1])
        if abs(d) < 1e-9: continue
        b = ((X - q[0, 0]) * (q[2, 1] - q[0, 1]) - (q[2, 0] - q[0, 0]) * (Y - q[0, 1])) / d; c = ((q[1, 0] - q[0, 0]) * (Y - q[0, 1]) - (X - q[0, 0]) * (q[1, 1] - q[0, 1])) / d; a = 1 - b - c; ok = (a >= -.02) & (b >= -.02) & (c >= -.02); zz = a * prof[t[0]] + b * prof[t[1]] + c * prof[t[2]]; m = ok & (zz > z[y0:y1, x0:x1])
        if not m.any(): continue
        n = np.cross(P[t[1]] - P[t[0]], P[t[2]] - P[t[0]]); n /= np.linalg.norm(n) + 1e-12; haut = -(n @ FIL) if lame else n[2]; uu = a[..., None] * u[0] + b[..., None] * u[1] + c[..., None] * u[2]; ix = np.clip((uu[..., 0] % 1 * tx.shape[1]).astype(int), 0, tx.shape[1] - 1); iy = np.clip(((1 - uu[..., 1]) % 1 * tx.shape[0]).astype(int), 0, tx.shape[0] - 1); g = tx[iy, ix] ** .55 * (.62 + .30 * abs(n[0]) + .22 * haut)
        z[y0:y1, x0:x1][m] = zz[m]; im[y0:y1, x0:x1][m] = g[m]; couv[y0:y1, x0:x1][m] = 1
    v = im[couv > 0]; lo, hi = np.percentile(v, (4, 97)); im = np.clip((im - lo) / (hi - lo), 0, 1) * .62 + .38; r = lambda k: k.reshape(H, S, L, S).mean((1, 3)); al = r(couv); return r(im * couv), al      # gris prémultiplié, opacité

at = np.zeros((256, 256, 4), np.float32)
for i, n in enumerate(ORDRE): g, a = dessiner(n, i < 6); y, x = i // 3 * 42, i % 3 * 85; at[y:y + H, x:x + L] = np.stack([g, g, g, a], -1)
v = at.reshape(-1, 4)
with open(sys.argv[1], 'wb') as f: ecrire_t8(f, [at], palette(v[v[:, 3] > .004], 256, 14, fixe=[[0, 0, 0, 0]]))
print('icones', os.path.getsize(sys.argv[1]), 'octets')
if len(sys.argv) > 2: Image.fromarray((np.clip(at[..., :3] * [.95, .92, .86] + (1 - at[..., 3:]) * np.array([.20, .15, .14]), 0, 1) * 255).astype(np.uint8)).resize((1024, 1024), Image.LANCZOS).save(sys.argv[2])
