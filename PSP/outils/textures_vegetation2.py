#!/usr/bin/env python3
"""Pack 02 (végétation de Kivunda) : deux planches 256x256 à transparence, partagées par toutes les plantes.
  feuillages.png : 4 bouquets de 128x128 : clair, sombre (manguier), fin (petites feuilles rondes), sec
  plantes.png    : feuille de bananier saine et déchirée, herbes, manioc, haricots, tronc de bananier, écorce
Peint 4 fois plus grand puis réduit. Les couleurs débordent sous la transparence pour éviter un liseré noir de loin."""
import math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
SORTIE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'decors', 'vegetation', 'textures'); K = 4
CASES = {'clair': ('feuillages', 0, 0, 128, 128), 'sombre': ('feuillages', 128, 0, 256, 128), 'fin': ('feuillages', 0, 128, 128, 256), 'sec': ('feuillages', 128, 128, 256, 256),
         'bananier': ('plantes', 0, 0, 256, 64), 'bananier_sec': ('plantes', 0, 64, 256, 128), 'herbe': ('plantes', 0, 128, 64, 192), 'herbe_seche': ('plantes', 0, 192, 64, 256), 'herbe_haute': ('plantes', 64, 128, 128, 256),
         'manioc': ('plantes', 128, 128, 192, 192), 'haricot': ('plantes', 128, 192, 192, 256), 'tronc_bananier': ('plantes', 192, 128, 224, 256), 'ecorce': ('plantes', 224, 128, 256, 256)}
c3 = lambda c, k: tuple(int(max(0, min(255, v * k))) for v in c)
def melange(a, b, t): return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))

def feuille(d, x, y, ang, L, l, col, k=1.0, rond=False):
    """une feuille : deux moitiés de teintes différentes et une nervure"""
    ca, sa = math.cos(ang), math.sin(ang); P = lambda u, v: (x + ca * u * L - sa * v * l, y + sa * u * L + ca * v * l)
    prof = [(0, 0), (.12, .55), (.35, .95), (.6, .9), (.85, .55), (1, .08)] if rond else [(0, 0), (.15, .5), (.38, .5), (.65, .4), (.86, .2), (1, 0)]
    for s, kk in ((1, 1.10), (-1, .84)): d.polygon([P(u, s * v) for u, v in prof] + [P(1, 0), P(0, 0)], fill=c3(col, k * kk) + (255,))
    d.line([P(0, 0), P(.92, 0)], fill=c3(melange(col, (190, 190, 120), .35), k) + (255,), width=max(2, int(l * .12)))

def bouquet(graine, tons, n, L, l, rond=False, trous=.0, brindilles=8):
    T = 128 * K; im = Image.new('RGBA', (T, T), (0, 0, 0, 0)); d = ImageDraw.Draw(im); r = random.Random(graine); c = T / 2
    lobes = [(c + math.cos(a) * T * .21, c + math.sin(a) * T * .19, T * r.uniform(.17, .23)) for a in [k * 6.283 / 5 + r.uniform(-.3, .3) for k in range(5)]] + [(c, c, T * .2)]
    for k in range(brindilles):
        a = r.uniform(0, 6.283); q = r.uniform(.36, .46) * T; d.line([(c, c), (c + math.cos(a) * q * .55 + r.uniform(-20, 20), c + math.sin(a) * q * .55), (c + math.cos(a) * q, c + math.sin(a) * q)], fill=(84, 66, 46, 255), width=int(K * 1.6))
    for i in range(n):
        t = i / n; lx, ly, lr = lobes[r.randrange(6)]; a = r.uniform(0, 6.283); q = lr * math.sqrt(r.random()) * (1.12 if t < .5 else .92); x, y = lx + math.cos(a) * q, ly + math.sin(a) * q
        if r.random() < trous: continue
        ang = math.atan2(y - c * 1.1, x - c) + r.uniform(-.8, .8); k = (.50 + .62 * t) * r.uniform(.88, 1.12) * (1.12 - .30 * y / T); e = r.uniform(.8, 1.15)
        x = min(max(x, L * .75), T - L * .75); y = min(max(y, L * .75), T - L * .75)
        feuille(d, x - math.cos(ang) * L * e / 2, y - math.sin(ang) * L * e / 2, ang, L * e, l * e, tons[r.randrange(len(tons))], k, rond)
    return im

def feuille_bananier(graine, sec):
    W, H = 256 * K, 64 * K; r = np.random.default_rng(graine); u = (np.arange(W) + .5) / W; v = ((np.arange(H) + .5) / H * 2 - 1)[:, None]; av = np.abs(v); cote = (v[:, 0] > 0).astype(int)
    prof = np.interp(u, [0, .07, .12, .22, .40, .65, .82, .93, 1], [.035, .04, .30, .72, .92, .90, .68, .36, .0])
    ond = np.interp(u, np.linspace(0, 1, 40), r.uniform(-.05, .05, 40)); larg = np.stack([prof + ond, prof + ond[::-1]])[cote]     # bord irrégulier, différent de chaque côté
    larg = np.where(u < .1, prof, larg); dedans = av < larg
    for s in (0, 1):                                              # déchirures : fentes qui partent du bord, inclinées vers la pointe
        for _ in range(9 if not sec else 22):
            u0 = r.uniform(.2, .93); p = r.uniform(.35, .75) if not sec else r.uniform(.15, .6); ep = r.uniform(.0025, .006) * (1 if not sec else 2.2)
            um = u0 + (av - .5) * .10; f = (np.abs(u - um) < ep * np.clip((av - p) / .25, 0, 1.6)) & (av > p) & (cote[:, None] == s); dedans &= ~f
        if sec:
            for _ in range(5): u0 = r.uniform(.3, .95); p = r.uniform(.35, .7); dedans &= ~((np.abs(u - u0 - (av - .5) * .12 - .012 * np.sin(av * 19 + u0 * 50)) < r.uniform(.010, .026) * np.clip((av - p) / .3, 0, 1)) & (cote[:, None] == s))     # morceaux perdus
    nerv = .5 + .5 * np.sin((u - av * .10) * 6.283 * 46); large = .5 + .5 * np.sin((u - av * .10) * 6.283 * 9 + 1.3)
    vert = np.array([98, 132, 50.]); fonce = np.array([62, 96, 38.]); jaune = np.array([164, 146, 62.]); brun = np.array([116, 82, 46.])
    im = fonce + (vert - fonce) * (np.clip(.25 + .5 * nerv + .35 * large, 0, 1))[..., None]; im = im * (np.where(v > 0, 1.06, .92))[..., None] * (1 - .16 * np.clip(1 - av * 6, 0, 1))[..., None]
    b = np.asarray(Image.fromarray((r.random((8, 32)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
    use = np.clip((av / np.maximum(larg, .05) - (.93 if not sec else .55) + (b - .5) * (.10 if not sec else 1.0)) / .15, 0, 1); im = im + (jaune - im) * use[..., None]
    use2 = np.clip((av / np.maximum(larg, .05) - (.99 if not sec else .82) + (b - .5) * (.06 if not sec else 1.1)) / .12, 0, 1); im = im + (brun - im) * use2[..., None]
    cote_ = np.clip(1.5 - av / np.maximum(.05 * (1.15 - u), .012), 0, 1)[..., None]; im = im + (np.array([172, 180, 96.]) - im) * cote_ * .85
    a = np.where(dedans, 255, 0)[..., None]; return Image.fromarray(np.concatenate([np.clip(im, 0, 255), a], 2).astype(np.uint8), 'RGBA')

def brins(w, h, graine, n, tons, haut, epi=False):
    im = Image.new('RGBA', (w * K, h * K), (0, 0, 0, 0)); d = ImageDraw.Draw(im); r = random.Random(graine); W, H = w * K, h * K
    for i in range(n):
        t = i / n; x = W * (r.gauss(.5, .19) if h > 100 else r.uniform(.24, .76)); x = min(max(x, W * .12), W * .88); L = H * r.uniform(*haut) * (1 - .9 * abs(x / W - .5)); pen = (x / W - .5) * (.9 if h > 100 else 1.6) + r.uniform(-.5, .5); l = r.uniform(1.0, 1.9) * K * (1.35 if h < 100 else 1); col = c3(tons[r.randrange(len(tons))], .62 + .5 * t)
        g, dr = [], []
        for k in range(7):
            q = k / 6; px = x + pen * W * .42 * q * q; py = H - L * (q - .10 * abs(pen) * q * q); e = l * (1 - q) ** .7; g.append((min(max(px - e, 1), W - 2), py)); dr.append((min(max(px + e, 1), W - 2), py))
        d.polygon(g + dr[::-1], fill=col + (255,)); d.line(g, fill=c3(col, 1.18) + (255,), width=2)
        if epi and r.random() < .3: px, py = g[-1]; d.ellipse([px - 5, py - 6, px + 5, py + 26], fill=(158, 138, 84, 255))
    return im

def manioc():
    T = 64 * K; im = Image.new('RGBA', (T, T), (0, 0, 0, 0)); d = ImageDraw.Draw(im); r = random.Random(8)
    for i in range(9):
        a = i * 2.4; q = T * .27 * math.sqrt((i + .3) / 9) * 1.1; x, y = T / 2 + math.cos(a) * q, T / 2 + math.sin(a) * q; d.line([(T / 2, T * .75), (x, y)], fill=(120, 74, 52, 255), width=5); a0 = r.uniform(0, 6.28); k = .62 + .055 * i
        for f in range(7): feuille(d, x, y, a0 + f * 6.283 / 7.6, T * .20, T * .075, (92, 122, 50), k * r.uniform(.92, 1.1))
    return im
def haricot():
    T = 64 * K; im = Image.new('RGBA', (T, T), (0, 0, 0, 0)); d = ImageDraw.Draw(im); r = random.Random(12)
    for i in range(34):
        t = i / 34; x = T * r.uniform(.2, .8); y = T * (r.uniform(.22, .85)); feuille(d, x, y, r.uniform(-2.6, -.5), T * .19, T * .085, ((96, 126, 52), (80, 112, 46), (112, 134, 60))[i % 3], (.55 + .5 * t) * (1.2 - .4 * y / T), True)
    for _ in range(5): x, y = T * r.uniform(.25, .75), T * r.uniform(.2, .6); d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(206, 176, 176, 255))
    return im
def bande(graine, clair, fonce, fibres, taches, anneaux=0):
    W, H = 32 * K, 128 * K; r = np.random.default_rng(graine); B = lambda a, b: np.asarray(Image.fromarray((r.random((a, b)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32)[..., None] / 255
    im = np.array(fonce, float) + (np.array(clair, float) - fonce) * np.clip(B(5, fibres) * .75 + B(60, 24) * .35, 0, 1); im = im * (.86 + .28 * B(14, 6)); m = np.clip((B(9, 5) - .62) / .1, 0, 1); im = im + (np.array(taches, float) - im) * m * .8
    if anneaux:                                                   # gaines superposées du faux tronc
        y = np.arange(H)[:, None, None] / H + .05 * np.sin(np.arange(W) / W * 6.283)[None, :, None]; im = im * (1 - .30 * np.clip(1 - ((y * anneaux) % 1) / .12, 0, 1))
    return Image.fromarray(np.concatenate([np.clip(im, 0, 255), np.full((H, W, 1), 255.)], 2).astype(np.uint8), 'RGBA')

def reduire(im):
    """réduction ; alpha net ; la couleur des feuilles déborde sous le transparent"""
    w, h = im.width // K, im.height // K; a = np.asarray(im, np.float32); al = a[..., 3:] / 255; pm = Image.fromarray((a[..., :3] * al).astype(np.uint8)).resize((w, h), Image.BOX); al2 = np.asarray(Image.fromarray(a[..., 3].astype(np.uint8)).resize((w, h), Image.BOX), np.float32) / 255
    c = np.asarray(pm, np.float32) / np.maximum(al2, .02)[..., None]; ok = al2 > .2; moy = c[ok].mean(0)
    flou = c * ok[..., None]; p = ok.astype(np.float32)
    f = lambda x, s: np.asarray(Image.fromarray(x).filter(ImageFilter.GaussianBlur(s)), np.float32)
    P = f((p * 255).astype(np.uint8), 5) / 255; F = np.stack([f(np.clip(flou[..., i], 0, 255).astype(np.uint8), 5) for i in range(3)], -1) / np.maximum(P, .02)[..., None]; F = np.where(P[..., None] > .05, F, moy)
    return Image.fromarray(np.concatenate([np.clip(np.where(ok[..., None], c, F), 0, 255), (al2 * 255)[..., None]], 2).astype(np.uint8), 'RGBA')

def main():
    os.makedirs(SORTIE, exist_ok=True); pl = {n: Image.new('RGBA', (256, 256), (0, 0, 0, 0)) for n in ('feuillages', 'plantes')}
    V = [(118, 142, 62), (102, 132, 56), (136, 152, 74), (92, 118, 52)]; S = [(78, 108, 50), (66, 96, 46), (92, 118, 56), (108, 120, 58)]
    herbe = [(96, 118, 50), (80, 106, 44), (116, 126, 60), (70, 92, 40)]; seche = [(152, 136, 78), (134, 116, 66), (164, 150, 94), (110, 112, 58)]
    P = {'clair': bouquet(3, V, 250, 68, 34), 'sombre': bouquet(5, S, 300, 84, 24), 'fin': bouquet(9, [(116, 138, 68), (98, 124, 60), (134, 146, 76)], 330, 40, 20, True, .04, 14), 'sec': bouquet(12, [(140, 116, 62), (118, 92, 52), (98, 106, 50), (156, 134, 76)], 190, 58, 24, False, .1, 18),
         'bananier': feuille_bananier(1, False), 'bananier_sec': feuille_bananier(7, True), 'herbe': brins(64, 64, 2, 46, herbe, (.45, .95)), 'herbe_seche': brins(64, 64, 4, 42, seche, (.45, .95)), 'herbe_haute': brins(64, 128, 6, 50, herbe + [(136, 132, 72)], (.5, .97), True),
         'manioc': manioc(), 'haricot': haricot(), 'tronc_bananier': bande(3, (138, 134, 78), (86, 78, 48), 14, (98, 70, 44), 6), 'ecorce': bande(8, (134, 116, 92), (74, 60, 46), 12, (112, 112, 92))}
    for n, im in P.items(): f, x0, y0, x1, y1 = CASES[n]; pl[f].paste(reduire(im), (x0, y0))
    for n, im in pl.items(): im.save(os.path.join(SORTIE, n + '.png'))
    if len(sys.argv) > 1:
        o = Image.new('RGB', (1560, 780), (150, 150, 160)); [o.paste(pl[n].resize((768, 768), Image.NEAREST), (5 + 775 * i, 6), pl[n].resize((768, 768), Image.NEAREST)) for i, n in enumerate(pl)]; o.save(sys.argv[1])
if __name__ == '__main__': main()
