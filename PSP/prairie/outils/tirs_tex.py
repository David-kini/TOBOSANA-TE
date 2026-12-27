"""Flammes des coups de feu, sur fond noir (elles s'ajoutent à l'image) : deux étoiles vues de face, deux langues vues de côté (la bouche du canon est à gauche).
Usage : python tirs_tex.py SORTIE.bin [apercu.png]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from psptex import *
from carte import fbm, lisse
N = 128; y, x = np.mgrid[0:N, 0:N].astype(float); x = (x + .5) / N; y = (y + .5) / N

def etoile(graine, branches):
    """gaz brûlants qui sortent par les fentes du cache-flamme : quelques branches inégales autour d'un coeur blanc"""
    g = np.random.default_rng(graine); u, v = x * 2 - 1, y * 2 - 1; w = fbm(x * 6 + graine, y * 6, 700 + graine, 4, .55) - .5; r = np.hypot(u, v) * (1 + .5 * w); a = np.arctan2(v, u) + .55 * (fbm(x * 3, y * 3 + graine, 720 + graine, 3, .5) - .5); e = np.zeros_like(r)
    for k in range(branches):
        t = (k + g.uniform(-.28, .28)) * 2 * np.pi / branches; l = g.uniform(.50, .95); d = (a - t + np.pi) % (2 * np.pi) - np.pi; ep = r * np.sin(np.clip(abs(d), 0, np.pi / 2)); large = .035 + .12 * r * np.clip(1 - r / l, 0, 1); e += np.where(abs(d) < 1.3, np.exp(-(ep / large) ** 2) * np.clip(1 - r / l, 0, 1) ** .8, 0)
    e = e * (.7 + .9 * (w + .5)) + 1.7 * np.exp(-(r / .20) ** 2) + .45 * np.exp(-(r / .42) ** 2); return e * (1 - lisse(.80, .98, np.hypot(u, v)))
def langue(graine):
    g = np.random.default_rng(graine); u, v = x, (y - .5) * 2; w = fbm(x * 5 - graine, y * 5 + graine, 740 + graine, 5, .58) - .5; v = v + .35 * w * u; l = .62 + .30 * g.random(); s = np.clip(u / l, 0, 1.2); large = .05 + .52 * np.sqrt(np.clip(s, 0, 1)) * np.clip(1 - s, 0, 1) ** .75; e = np.exp(-(v / large) ** 2 * 1.5) * np.clip(1.15 - s - .5 * w, 0, 1) ** .7
    e += 1.4 * np.exp(-((u - .06) / .10) ** 2 - (v / .16) ** 2); e *= .75 + .8 * (w + .3); return np.clip(e, 0, None) * lisse(0, .03, u) * (1 - lisse(.90, .995, u)) * (1 - lisse(.82, .98, abs(y - .5) * 2))
def couleur(e): e = np.clip(e, 0, 2.2)[..., None]; return np.clip(np.concatenate([e * 1.5, e ** 1.45 * .80, e ** 2.5 * .36], -1), 0, 1)      # rouge sombre, orange, jaune, blanc
at = np.zeros((256, 256, 4), np.float32); at[..., 3] = 1
for k, e in enumerate((etoile(3, 6), etoile(8, 5), langue(2), langue(5))): i, j = k // 2 * N, k % 2 * N; at[i:i + N, j:j + N, :3] = couleur(e)
niv = [q for q in niveaux(at, 4)][1:]      # 128 x 128 au plus grand : une flamme ne fait que quelques dizaines de points à l'écran
with open(sys.argv[1], 'wb') as f: ecrire_t8(f, niv, palette(np.concatenate([q.reshape(-1, 4) for q in niv]), 256, 14, fixe=[[0, 0, 0, 1]]))
print('tirs', os.path.getsize(sys.argv[1]), 'octets')
if len(sys.argv) > 2: Image.fromarray((np.clip(at[..., :3] + np.array([.16, .13, .10]), 0, 1) * 255).astype(np.uint8)).resize((768, 768)).save(sys.argv[2])
