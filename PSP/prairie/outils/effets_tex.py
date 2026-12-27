"""Images des effets : halo rond (étincelles, lueur du soleil) et volutes de poussière. Usage : python effets_tex.py SORTIE.bin"""
import sys, os, io; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from psptex import *
from carte import fbm, lisse
n = 64; y, x = np.mgrid[0:n, 0:n]; r = np.hypot(x - 31.5, y - 31.5) / 31.5
h = np.clip(1.25 * (1 - lisse(.16, .30, r)) + .55 * np.exp(-(r / .30) ** 2) + .22 * np.exp(-(r / .55) ** 2), 0, 1) * (1 - lisse(.80, .99, r))
l = np.clip(np.exp(-(r / .30) ** 1.15) - .03, 0, 1) / .97 * (1 - lisse(.60, .98, r)); lueur = np.stack([l] * 3 + [np.ones_like(l)], -1).astype(np.float32)      # voile du soleil : aucun bord visible
halo = np.stack([h] * 3 + [np.ones_like(h)], -1).astype(np.float32); pal = np.stack([np.arange(256) / 255] * 3 + [np.ones(256)], -1).astype(np.float32)
def fumee(g):
    n = 128; y, x = np.mgrid[0:n, 0:n] / n; d = np.hypot((x - .5) * 1.0, (y - .53) * 1.08); w = fbm(x * 3.2 + g * 7, y * 3.2 + g * 3, 500 + g, 5, .56) - .5; w2 = fbm(x * 7 + 1.5 * w + g, y * 7 + 1.5 * w, 520 + g, 4, .55) - .5
    a = lisse(.50, .10, d + .34 * w + .14 * w2) * (.45 + .9 * np.clip(.5 + 1.3 * w2 + .6 * w, 0, 1)); a *= lisse(.5, .43, np.maximum(abs(x - .5), abs(y - .5))); return np.clip(a, 0, 1), np.clip(.80 + .55 * w2 + .25 * (.5 - y), 0, 1)
at = np.zeros((256, 256, 4), np.float32)
for k in range(4):
    a, l = fumee(k + 1); i, j = k // 2 * 128, k % 2 * 128; at[i:i + 128, j:j + 128] = np.concatenate([(l * a)[..., None]] * 3 + [a[..., None]], -1)
with open(sys.argv[1], 'wb') as f:
    ecrire_t8(f, niveaux(halo, 3), pal); niv = niveaux(at, 4); v = np.concatenate([q.reshape(-1, 4) for q in niv]); p2 = palette(v[v[:, 3] > .004], 256, 14, fixe=[[0, 0, 0, 0]]); b = io.BytesIO(); ecrire_t8(b, niv, p2); b = bytearray(b.getvalue()); b[16:20] = b'\xcc\xcc\xcc\x00'; f.write(b); ecrire_t8(f, niveaux(lueur, 1), pal)
print('effets', os.path.getsize(sys.argv[1]))
fond = np.array([.35, .30, .25]); Image.fromarray((np.clip(at[..., :3] * np.array([.75, .5, .4]) + (1 - at[..., 3:]) * fond, 0, 1) * 255).astype(np.uint8)).resize((768, 768)).save('/tmp/pr/essais/fumee.png')
