"""Atlas de l'herbe : 2 x 4 cases de 256 x 128 points (512 x 512, 256 couleurs avec transparence, 6 niveaux).
Cases : 0-1 touffes au soleil, 2 = grands brins clairs, 3-4 touffes à l'ombre, 5 = touffe sombre | herbe sèche, 6-7 = bandes lointaines de 3 m (soleil, ombre)."""
import numpy as np, sys, os, struct
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from psptex import *
SRC = '/tmp/pr/herbe'
EXPO = dict(soleil=2.3, ombre=3.4, sombre=3.6, sec=2.0)
def charger(i, l, h):
    a = np.load(f'{SRC}/touffe_{i}.npy'); a = np.nan_to_num(a); a[..., :3] = np.minimum(a[..., :3], 1.2)
    a[..., 3] = np.clip(a[..., 3], 0, 1); H, L, _ = a.shape
    out = np.stack([np.asarray(Image.fromarray(a[..., k]).resize((l, h), Image.BOX)) for k in range(4)], -1)
    return out
def ton(a, e, sat=1.0, filtre=(1, 1, 1)):
    """linéaire prémultiplié -> couleur affichée prémultipliée"""
    al = np.clip(a[..., 3:], 0, 1); c = a[..., :3] / np.maximum(al, 1e-4) * e * np.asarray(filtre)
    c = c / (1 + .28 * np.maximum(c - .45, 0))                 # les reflets saturent en douceur
    c = srgb(c); g = c.mean(-1, keepdims=True); c = np.clip(g + (c - g) * sat, 0, 1)
    al = np.clip((al - .07) / .56, 0, 1); al = al * al * (3 - 2 * al) * .5 + al * .5      # brins plus nets : moins de demi-transparence
    return np.concatenate([c * al, al], -1)
LIBRE = 13             # lignes vides en haut de chaque case (les niveaux réduits ne débordent pas sur la case du dessus)
def bords(im, px=7, bas=30):
    h, l, _ = im.shape; f = np.clip((np.minimum(np.arange(l), l - 1 - np.arange(l)) + .5) / px, 0, 1)[None, :, None]
    g = np.clip((h - .5 - np.arange(h)) / bas, 0, 1)[:, None, None]; return im * f * (g * g * (3 - 2 * g))
def bas_fondu(im, px=44):
    """le bas des bandes se fond dans le sol : pas de trait horizontal au loin"""
    h = im.shape[0]; g = np.clip((h - .5 - np.arange(h)) / px, 0, 1)[:, None, None]; return im * (g * g * (3 - 2 * g))
def sur(dst, src): return src + dst * (1 - src[..., 3:])
def bande(cases, graine, n=12):
    """3 m de prairie vus de côté, raccordables à gauche et à droite"""
    r = np.random.default_rng(graine); out = np.zeros((128, 256, 4), np.float32)
    for k in range(n):
        im = cases[k % len(cases)]; h = int(r.integers(64, 126)) if k % 3 else int(r.integers(108, 126)); q = np.stack([np.asarray(Image.fromarray(im[..., c].astype(np.float32)).resize((128, h), Image.BOX)) for c in range(4)], -1)
        t = np.zeros_like(out); x = int(k * 256 / n + r.integers(-8, 8)); t[128 - h:, :128] = q; out = sur(out, np.roll(t, x, 1))
    return out
if __name__ == '__main__':
    def charger_(i): q = charger(i, 256, 128 - LIBRE); return np.concatenate([np.zeros((LIBRE, 256, 4), q.dtype), q], 0)
    s = [ton(charger_(i), EXPO['soleil']) for i in (1, 2, 3)]; o = [ton(charger_(i), EXPO['ombre'], filtre=(.86, 1.06, 1.30)) for i in (4, 5)]
    g = ton(charger_(8), 3.0, .92, (1, 1, 1.06))
    d = ton(charger_(6), EXPO['sombre'], filtre=(.80, 1.05, 1.25)); y = ton(charger_(7), EXPO['sec'])
    c5 = np.concatenate([bords(d[:, :128]), bords(y[:, 128:])], 1)
    cases = [bords(q) for q in s[:2] + [g]] + [bords(q) for q in o] + [c5, bas_fondu(bande(s, 4)), bas_fondu(bande(o, 5))]
    atlas = np.zeros((512, 512, 4), np.float32)
    for k, q in enumerate(cases): atlas[(k // 2) * 128:(k // 2 + 1) * 128, (k % 2) * 256:(k % 2 + 1) * 256] = q
    niv = couverture(niveaux(atlas, 6), .30, .8)
    # au loin, les réductions gardent le contraste entre brins éclairés et creux sombres
    for k, f in ((1, 1.18), (2, 1.36), (3, 1.50), (4, 1.55)):
        q = niv[k]; hc, lc = q.shape[0] // 4, q.shape[1] // 4
        for i in range(4):
            for j in range(4):
                w = q[i * hc:(i + 1) * hc, j * lc:(j + 1) * lc]; al = w[..., 3:]; c = w[..., :3] / np.maximum(al, 1e-3); m = (w[..., :3].sum((0, 1)) / max(al.sum(), 1e-3)); w[..., :3] = np.clip(m + (c - m) * f, .01, 1) * al
    # grands brins : ils restent visibles dans les images réduites
    for k, f in ((1, 1.25), (2, 1.55), (3, 1.75), (4, 1.6)):
        q = niv[k]; h_, l_ = q.shape[0] // 4, q.shape[1] // 2; w = q[h_:2 * h_, :l_]; al = w[..., 3:]; w *= np.clip(al * f, 0, 1) / np.maximum(al, 1e-4)
    ech = np.concatenate([n.reshape(-1, 4) for n in niv[:4]]); vus = ech[ech[:, 3] > .012]
    print('points visibles', len(vus), 'alpha moyen par case', [round(float(q[..., 3].mean()), 2) for q in cases])
    pal = palette(vus, 256, 16, poids_alpha=.75, fixe=[[0, 0, 0, 0]])
    # case transparente : couleur moyenne de l'herbe, jamais du noir
    out = sys.argv[1]
    with open(out, 'wb') as f: idx = ecrire_t8(f, niv, pal, .75)
    vue = pal[idx[0]]; err = np.sqrt(((vue - atlas) ** 2).mean()); print('erreur de palette %.4f' % err, os.path.getsize(out), 'octets')
    fond = np.array([.30, .27, .25]); im = vue[..., :3] + (1 - vue[..., 3:]) * fond
    Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)).resize((1024, 1024), Image.NEAREST).save('/tmp/pr/essais/atlas.png')
    for k, q in enumerate(cases): w = q[..., 3].sum(); m = q[:70, :, :]; print(k, 'moyenne', (q[..., :3].sum((0, 1)) / w * 255).round(), ' haut', (m[..., :3].sum((0, 1)) / m[..., 3].sum() * 255).round())
