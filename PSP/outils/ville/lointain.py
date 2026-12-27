"""lointain.py : assemble data/goma_loin.bin, le décor sans collision autour de Goma (lu par src/lointain.c).
   - panorama : 8 images de 512 x 256 (volcan, collines, lac, nuages bas), cylindre centré sur la caméra
   - faubourgs : terrain en pente douce, maisons et arbres en volume de 160 à 560 m, fixes dans le monde
   - lac : plan d'eau à -0,45 m, texture de vaguelettes qui glisse
   Usage : lointain.py SORTIE.bin        (demande $RENDUS/pano.npy, decors/ville/arbres.png et fac_populaire.png)"""
import sys, os, struct, math, random
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from textures_ville import bruit, lisse, DST, REN, PLANCHES
r = np.random.default_rng(31); R = random.Random(5)
BRUME = np.array([.46, .66, .90]); SOL = np.array([.45, .80, .40]); SOL /= np.linalg.norm(SOL)
def gaussian_filter(t, s):
    n = int(3 * s + 1); k = np.exp(-np.arange(-n, n + 1) ** 2 / (2 * s * s)).astype(np.float32); k /= k.sum()
    for ax in (0, 1):
        p = np.pad(t, [(n, n) if a == ax else (0, 0) for a in (0, 1)], mode='edge'); L = t.shape[ax]; t = sum(k[i] * np.take(p, np.arange(i, i + L), ax) for i in range(2 * n + 1))
    return t
def srgb(c): return np.clip(c, 0, 1) ** (1 / 2.2) * 255
# ---------------------------------------------------------------- nuages : cumulus en boules éclairées, puis bords mangés par le bruit
def nuages(W=4096, H=256):
    """rend couleur (0-255) et opacité ; 11,4 points par degré, bas de l'image à -2 degrés"""
    k = 2; w, h = W * k, H * k; coul = np.zeros((h, w, 3), np.float32); al = np.zeros((h, w), np.float32); pd = w / 360
    ligne = lambda el: h - (el + 2) * pd
    for _ in range(34):
        az = r.uniform(0, 360); el = r.uniform(5.5, 16); L = r.uniform(4, 15) * (.6 + el / 22); hh = L * r.uniform(.22, .36); nb = int(34 + L * 9); cx0 = az * pd; base = ligne(el); boules = []
        tours = [(r.uniform(-.34, .34), r.uniform(.6, 1.0), r.uniform(.10, .22)) for _ in range(r.integers(2, 5))]
        for _b in range(nb):
            u = r.uniform(-.5, .5); env = max([.16] + [a * math.exp(-((u - c) / s) ** 2) for c, a, s in tours]) * (1 - (2 * abs(u)) ** 3); v = r.uniform(0, 1) * env; boules.append((cx0 + u * L * pd, base - v * hh * pd, (.035 + .075 * env * r.uniform(.6, 1.2)) * L * pd, v))
        boules.sort(key=lambda b: -b[1] * 0 + r.random())
        x0 = int(min(b[0] - b[2] for b in boules)) - 8; x1 = int(max(b[0] + b[2] for b in boules)) + 8; y0 = max(0, int(min(b[1] - b[2] for b in boules)) - 8); y1 = min(h, int(base + 10)); 
        if y1 <= y0: continue
        zc = np.full((y1 - y0, x1 - x0), -1e9, np.float32); lum = np.zeros_like(zc); yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); nn = bruit(yy.shape[0], yy.shape[1], 7, r) - .5; n2 = bruit(yy.shape[0], yy.shape[1], 3, r) - .5; xx = xx + nn * 26 + n2 * 10; yy2 = yy + n2 * 16 + nn * 12
        for cx, cy, q, v in boules:
            dx, dy = (xx - cx) / q, (yy2 - cy) / q; d2 = dx * dx + dy * dy; m = d2 < 1; z = np.where(m, np.sqrt(np.clip(1 - d2, 0, 1)) * q, -1e9); pl = z > zc; l = .60 + .30 * (-dy) + .10 * (z / q) + .14 * v; zc = np.where(pl, z, zc); lum = np.where(pl, l, lum)
        a = (zc > -1e8).astype(np.float32); fond = np.clip((base - yy) / (4 + 5 * r.random()) / k, 0, 1); a = a * fond; lum = np.clip(lum + n2 * .18 - .16 * (1 - np.clip((base - yy) / (hh * pd * .5), 0, 1)), .35, 1.05)
        fl = lambda t, s: gaussian_filter(t.astype(np.float32), s); a = lisse(fl(a, 3.0), .25, .85) * .97; lum = fl(lum * (zc > -1e8), 1.6) / np.maximum(fl((zc > -1e8).astype(np.float32), 1.6), .05); c = np.array([150, 170, 198]) * (1 - np.clip((lum[..., None] - .45) / .5, 0, 1)) + np.array([255, 254, 250]) * np.clip((lum[..., None] - .45) / .5, 0, 1); voile = np.clip(1 - (el - 3) / 16, 0, .55); c = c * (1 - voile) + np.array([196, 214, 236]) * voile
        ix = np.arange(x0, x1) % w; A_ = al[y0:y1][:, ix]; C_ = coul[y0:y1][:, ix]; na = a + A_ * (1 - a); nc = (c * a[..., None] + C_ * (A_ * (1 - a))[..., None]) / np.maximum(na[..., None], 1e-3); al[y0:y1, ix] = na; coul[y0:y1, ix] = nc
    al2 = al.reshape(H, k, W, k).mean((1, 3)); c2 = (coul * al[..., None]).reshape(H, k, W, k, 3).mean((1, 3)) / np.maximum(al2[..., None], 1e-3); return c2, al2
def panorama(nom='pano.npy'):
    a = np.load(os.path.join(REN, nom)).astype(np.float32); al = a[..., 3]; c = a[..., :3] / np.maximum(al[..., None], 1e-3); d = a[..., 4:5]; f = 1 - np.exp(-(d / 10500) ** .9); c = c * 1.05; c = srgb(c * (1 - f * .66) + BRUME * np.array([.72, .86, 1.0]) * f * .66); cn, an = nuages(); A_ = al + an * (1 - al); C = (c * al[..., None] + cn * (an * (1 - al))[..., None]) / np.maximum(A_[..., None], 1e-3)
    H = C.shape[0]; el = 20.5 - (np.arange(H) + .5) * 22.5 / H; A_ = A_ * np.clip((20.3 - el) / 1.5, 0, 1)[:, None]
    C[A_ < .02] = (190, 212, 236); return np.concatenate([C, A_[..., None] * 255], -1)
def palettiser(im, n=256):
    """RGBA -> indices et palette à opacité (k-moyennes)"""
    X = im.reshape(-1, 4) * (1, 1, 1, .8); q = np.random.default_rng(1); ech = X[q.choice(len(X), 16000, replace=False)]; vis = ech[(ech[:, 3] > 6) & (ech[:, 3] < 198)]; ech = np.concatenate([ech, vis[:4000]]); K = ech[q.choice(len(ech), n, replace=False)].copy()
    def proche(A, K): return np.concatenate([(-2 * a @ K.T + (K * K).sum(1)).argmin(1) for a in np.array_split(A, max(1, len(A) // 16384))])
    for _ in range(12):
        k = proche(ech, K); nb = np.bincount(k, minlength=n); s = np.stack([np.bincount(k, ech[:, c], n) for c in range(4)], 1); K = np.where(nb[:, None] > 0, s / np.maximum(nb, 1)[:, None], ech[q.integers(len(ech), size=n)])
    pal = K / (1, 1, 1, .8); h, w = im.shape[:2]; X2 = X.reshape(h, w, 4) + (q.random((h, w, 1)) - .5) * 5 * (im[..., 3:] > 250); idx = proche(X2.reshape(-1, 4), K).reshape(h, w).astype(np.uint8); return idx, [int(np.clip(p[3], 0, 255) + .5) << 24 | int(np.clip(p[2], 0, 255)) << 16 | int(np.clip(p[1], 0, 255)) << 8 | int(np.clip(p[0], 0, 255)) for p in pal]
TEX = []; LOTS = []
def tex(im, niv, drapeau):
    """drapeau : 0 opaque, 1 découpée, 2 mélangée ; niveaux réduits par moyenne"""
    im = im.astype(np.float32); idx, pal = palettiser(im); out = [idx]; K = np.array([[p & 255, p >> 8 & 255, p >> 16 & 255, p >> 24] for p in pal], np.float32) * (1, 1, 1, .8); b = im
    for _ in range(niv - 1): b = b.reshape(b.shape[0] // 2, 2, b.shape[1] // 2, 2, 4).mean((1, 3)); X = b.reshape(-1, 4).copy(); X[:, 3] = X[:, 3] if drapeau != 1 else np.clip(X[:, 3] * 1.5, 0, 255); X = X * (1, 1, 1, .8); out.append(np.concatenate([(-2 * a @ K.T + (K * K).sum(1)).argmin(1) for a in np.array_split(X, max(1, len(X) // 16384))]).reshape(b.shape[:2]).astype(np.uint8))
    TEX.append((out, pal, drapeau)); return len(TEX) - 1
def ab(c, a=255): return int(a) << 24 | int(min(255, c[2])) << 16 | int(min(255, c[1])) << 8 | int(min(255, c[0]))
def lot(t, genre, S):
    """genre : 0 centré sur la caméra, 1 fixe avec brume, 2 eau"""
    if S: P = np.array([v[3:] for v in S]); c = (P.max(0) + P.min(0)) / 2; LOTS.append((t, genre, S, c, float(np.linalg.norm(P - c, axis=1).max())))
def ecl(c, n): k = .66 * (.80 + .24 * n[1]) + .78 * max(0, float(np.dot(n, SOL))); return [v * k * t for v, t in zip(c, (1.05, 1.0, .95))]

# ---------------------------------------------------------------- faubourgs
bn = {}
def br(x, z, e, g):
    if (e, g) not in bn: bn[e, g] = bruit(256, 256, 9, np.random.default_rng(g))
    return float(bn[e, g][int(z / e) % 256, int(x / e) % 256])
def rive(x): return 153 + max(0, abs(x) - 175) * .20 + (max(0, x - 400) * .5)
def haut(x, z):
    d = max(abs(x), abs(z)); 
    if z > rive(x) - 6: return -.2 - max(0, z - rive(x) + 6) * .12
    return max(0, d - 172) * .035 * (.6 + .8 * br(x, z, 5, 3)) * min(1, (rive(x) - 6 - z) / 60)
def faubourgs():
    # sol
    X = np.concatenate([np.arange(-600, -160, 40), [-160], np.arange(-144, 160, 16), [160], np.arange(200, 601, 40)]).astype(float); Z = X.copy(); par = {}
    def coul(x, z):
        t = br(x, z, 3.1, 7); g = br(x, z, 1.7, 8); c = np.array([150, 116, 80]) * (.85 + .3 * g); h = min(1, max(0, (t - .36) * 4)); c = c * (1 - h) + np.array([92, 104, 52]) * (.8 + .4 * g) * h
        if z > rive(x) - 14: s = min(1, (z - rive(x) + 14) / 8); c = c * (1 - s) + np.array([160, 140, 104]) * s
        return c
    for i in range(len(X) - 1):
        for j in range(len(Z) - 1):
            x0, x1, z0, z1 = X[i], X[i + 1], Z[j], Z[j + 1]
            if x0 >= -160 and x1 <= 160 and z0 >= -160 and z1 <= 160: continue
            if min(z0, z1) > rive((x0 + x1) / 2) + 26: continue
            n = np.array([0, 1.0, 0]); q = [(x, haut(x, z) - (.02 if max(abs(x), abs(z)) <= 160 else 0), z) for x, z in ((x0, z1), (x1, z1), (x1, z0), (x0, z0))]; S = [(0, 0, ab(ecl(coul(p[0], p[2]), n)), *p) for p in q]; k = (0 if (x0 + x1) < 0 else 1) + (0 if (z0 + z1) < 0 else 2); par.setdefault(k, []).extend([S[0], S[1], S[2], S[0], S[2], S[3]])
    for S in par.values(): lot(-1, 1, S)
    atlas = Image.new('RGBA', (512, 512), (110, 100, 90, 255)); f = Image.open(DST + '/fac_populaire.png').convert('RGBA'); fm = Image.open(DST + '/fac_moderne.png').convert('RGBA'); atlas.paste(f.resize((256, 256), Image.LANCZOS), (0, 0)); atlas.paste(fm.resize((256, 256), Image.LANCZOS), (256, 0)); atlas.paste(Image.open(DST + '/tole_rouille.png').convert('RGBA').resize((128, 128)), (0, 256)); atlas.paste(Image.open(DST + '/brique.png').convert('RGBA').resize((128, 128)), (128, 256)); atlas.paste(Image.open(DST + '/parpaing.png').convert('RGBA').resize((128, 128)), (0, 384)); atlas.paste(Image.open(DST + '/tole.png').convert('RGBA').resize((128, 128)), (128, 384))
    ar = Image.open(DST + '/arbres.png').convert('RGBA'); a_ = np.asarray(ar).copy(); a_[a_[..., 3] < 8, :3] = (44, 78, 26); ar = Image.fromarray(a_); atlas.paste((0, 0, 0, 0), (256, 256, 512, 512)); atlas.paste(ar.crop((0, 0, 256, 256)), (256, 256)); t = tex(np.asarray(atlas), 4, 1)
    cel = {}; cle = lambda x, z: (int(math.floor(math.atan2(z, x) / (math.pi / 6))))
    def quad(S, q, uv, c, rv=False):
        q = [np.array(p, float) for p in q]; n = np.cross(q[1] - q[0], q[2] - q[0]); n /= max(1e-9, np.linalg.norm(n)); k = ab(ecl(c, n)); u0, v0, u1, v1 = [v / 512 for v in uv]; U = [(u0, v1), (u1, v1), (u1, v0), (u0, v0)]; S += [(*U[i], k, *q[i]) for i in (0, 1, 2, 0, 2, 3)]
    nb = na = 0; pris = []
    for _ in range(9000):
        d = 172 + 380 * R.random() ** 1.5; a = R.uniform(0, 2 * math.pi); x, z = d * math.cos(a) * 1.15, d * math.sin(a) * 1.15; m = max(abs(x), abs(z))
        if m < 170 or m > 580 or z > rive(x) - 14: continue
        if min(abs(abs(x) - 40), abs(abs(x) - 120)) < 7 and abs(z) > 160 or min(abs(z - 10), abs(z + 70), abs(z - 90)) < 9 and abs(x) > 160: continue   # les rues continuent
        S = cel.setdefault(cle(x, z), []); y = haut(x, z)
        if nb < 330 and R.random() < .5:
            if any((x - p[0]) ** 2 + (z - p[1]) ** 2 < 14 ** 2 for p in pris): continue
            pris.append((x, z)); nb += 1; et = R.choice([1, 1, 1, 2, 3]) if m < 380 else R.choice([1, 1, 2]); w, l = (R.uniform(8, 11), R.uniform(6, 8)) if et == 1 else (R.uniform(11, 17), R.uniform(9, 12)); h = 3.1 * et; th = R.choice([0, 1, 2, 3]) * math.pi / 2 + R.uniform(-.1, .1); cs, sn = math.cos(th), math.sin(th); P = lambda u, v, k: (x + u * cs + v * sn, y + k, z - u * sn + v * cs); c = R.choice([(255, 248, 234), (250, 226, 190), (220, 234, 236), (240, 214, 196), (236, 232, 222)])
            for k_, (W, F) in enumerate(((w, lambda u, k: P(u, l / 2, k)), (l, lambda u, k: P(w / 2, -u, k)), (w, lambda u, k: P(-u, -l / 2, k)), (l, lambda u, k: P(-w / 2, u, k)))):
                if et == 1: quad(S, [F(-W / 2, -2), F(W / 2, -2), F(W / 2, h), F(-W / 2, h)], (128, 256, 256, 330) if nb % 3 == 0 else (0, 384, 128, 458) if nb % 3 == 1 else (4, 68, 60, 122), c); [quad(S, [F(u - .6, 1), F(u + .6, 1), F(u + .6, 2.1), F(u - .6, 2.1)], (150, 14, 172, 34), (255, 255, 255)) for u in (-W / 4, W / 4)] if m < 260 else None
                else: n = 2 if W < 12 else 3; col = 256 if nb % 2 else 0; [quad(S, [F(-W / 2 + W * i / n, 3.1 * e - (2 if e == 0 else 0)), F(-W / 2 + W * (i + 1) / n, 3.1 * e - (2 if e == 0 else 0)), F(-W / 2 + W * (i + 1) / n, 3.1 * (e + 1)), F(-W / 2 + W * i / n, 3.1 * (e + 1))], ((col + 64 * ((i + k_) % 2) + 1, 1 if e else 129, col + 64 * ((i + k_) % 2) + 63, 63 if e else 191)), c) for e in range(et) for i in range(n)]
            if et == 1:
                q = 1.5; b = .6; tl = (0, 256, 128, 384) if R.random() < .7 else (128, 384, 256, 512)
                for s in (1, -1): quad(S, [P(-s * (w / 2 + b), s * (l / 2 + b), h - .3), P(s * (w / 2 + b), s * (l / 2 + b), h - .3), P(s * (w / 2 + b), 0, h + q), P(-s * (w / 2 + b), 0, h + q)], tl, (250, 246, 240)); quad(S, [P(s * w / 2, s * l / 2, h), P(s * w / 2, -s * l / 2, h), P(s * w / 2, 0, h + q), P(s * w / 2, 0, h + q)], (0, 384, 128, 400), c)
            else: quad(S, [P(-w / 2, l / 2, h), P(w / 2, l / 2, h), P(w / 2, -l / 2, h), P(-w / 2, -l / 2, h)], (6, 70, 58, 120), (220, 214, 204))
        elif na < 1050:
            if any((x - p[0]) ** 2 + (z - p[1]) ** 2 < 8 ** 2 for p in pris): continue
            na += 1; s = R.uniform(5, 9.5); l = R.uniform(.72, 1.02); a0 = R.uniform(0, 3.14)
            for k in range(2):
                b = a0 + k * 1.571; dx, dz = math.cos(b) * s / 2, math.sin(b) * s / 2; q = [(x - dx, y - .5, z - dz), (x + dx, y - .5, z + dz), (x + dx, y + s * .92, z + dz), (x - dx, y + s * .92, z - dz)]; c1, c0 = ab([v * l for v in (250, 252, 224)]), ab([v * l * .62 for v in (236, 246, 220)]); U = [(258 / 512, 510 / 512), (510 / 512, 510 / 512), (510 / 512, 258 / 512), (258 / 512, 258 / 512)]; C = (c0, c0, c1, c1); S += [(*U[i], C[i], *q[i]) for i in (0, 1, 2, 0, 2, 3)]
    for S in cel.values(): lot(t, 1, S)
    print('faubourgs : %d maisons, %d arbres' % (nb, na))
def lac(pano):
    # texture de vaguelettes (grise), teintée par le sommet ; couleur au loin prise dans le panorama
    n = bruit(256, 256, (5, 13), r) * .6 + bruit(256, 256, (2.4, 6), r) * .4; n = 196 + (n - .5) * 190 + lisse(n, .62, .8) * 40; im = np.stack([n, n, n, np.full_like(n, 255)], -1); t = tex(im, 4, 0); H, W = pano.shape[:2]
    def loin(x, z): az = (math.atan2(z, x) / (2 * math.pi) + .5) % 1; return pano[int(H * (20.5 + .8) / 22.5), int(az * W) % W, :3]
    S = []; Xs = np.linspace(-590, 590, 41); Zs = [148, 154, 162, 174, 190, 220, 270, 350, 460, 590]
    def som(x, z):
        k = min(1, max(0, (z - 155) / 260)); pr = np.array([66, 112, 134]); bord = max(0, 1 - max(0, z - rive(x)) / 9); pr = pr * (1 - .5 * bord) + np.array([150, 150, 118]) * .5 * bord; c = pr * (1 - k) + loin(x, z) * k; c = c * 255 / 200; return (x / 9.0, z / 5.0, ab(c), x, -.45, z)
    fin = np.linspace(-590, 590, 161)                                            # carreaux de 7 m près de la rive : la PSP écarte les grands triangles qui passent derrière l'œil
    for i, j, Xs in [(i, j, Xs) for i in range(40) for j in range(4, len(Zs) - 1)] + [(i, j, fin) for i in range(160) if abs(fin[i]) < 215 for j in range(4)] + [(i, j, Xs) for i in range(40) if abs(Xs[i]) > 210 for j in range(4)]:
        if True:
            if Zs[j + 1] < rive((Xs[i] + Xs[i + 1]) / 2) - 40: continue
            q = [som(Xs[i], Zs[j + 1]), som(Xs[i + 1], Zs[j + 1]), som(Xs[i + 1], Zs[j]), som(Xs[i], Zs[j])]; S += [q[0], q[1], q[2], q[0], q[2], q[3]]
    lot(t, 2, S)
def az_(k, a, NS): return ((k + a / NS) / 8 - .5) * 2 * math.pi
def poser_panorama(p):
    H, W = p.shape[:2]; RAY = 520.0; p = p.copy(); d_ = np.concatenate([p[-6]] * 3); d_ = np.stack([np.convolve(d_[:, k], np.ones(161) / 161, 'same') for k in range(4)], 1)[W:2 * W]; p[-3:] = d_   # dernières lignes fondues : prolongées vers le bas sans rayures
    for k in range(8):
        t = tex(p[:, W * k // 8:W * (k + 1) // 8], 1, 2); S = []; NS, NV = 6, 4
        for i in range(NS):
            for j in range(NV):
                q = []
                for a, b in ((i, j + 1), (i + 1, j + 1), (i + 1, j), (i, j)): az = ((k + a / NS) / 8 - .5) * 2 * math.pi; el = math.radians(20.5 - 22.5 * b / NV); q.append((min(.999, max(.001, a / NS)), min(.998, max(.002, b / NV)), 0xffffffff, math.cos(az) * RAY, math.tan(el) * RAY, math.sin(az) * RAY))
                S += [q[0], q[1], q[2], q[0], q[2], q[3]]
            q = [(min(.999, max(.001, a / NS)), .998, 0xffffffff, math.cos(az_(k, a, NS)) * RAY, math.tan(math.radians(e)) * RAY, math.sin(az_(k, a, NS)) * RAY) for a, e in ((i, -16), (i + 1, -16), (i + 1, -1.99), (i, -1.99))]; S += [q[0], q[1], q[2], q[0], q[2], q[3]]   # sous l'image : sa dernière ligne prolongée (vues plongeantes)
        lot(t, 0, S)
def ecrire(out):
    with open(out, 'wb') as f:
        f.write(b'LOI1' + struct.pack('<2I', len(TEX), len(LOTS)))
        for niv, pal, dr in TEX: f.write(struct.pack('<4H', niv[0].shape[1], niv[0].shape[0], len(niv), dr) + struct.pack('<256I', *pal)); [f.write(a.tobytes()) for a in niv]
        for t, g, S, c, ra in LOTS: f.write(struct.pack('<2iI4f', t, g, len(S), *c, ra)); f.write(b''.join(struct.pack('<2fI3f', *v) for v in S))
    print(out, os.path.getsize(out) // 1024, 'Ko', sum(len(l[2]) for l in LOTS) // 3, 'triangles', len(LOTS), 'lots')
if __name__ == '__main__':
    p = panorama(); Image.fromarray(np.clip(p, 0, 255).astype(np.uint8), 'RGBA').save('/tmp/pano_final.png'); poser_panorama(p); faubourgs(); lac(p); ecrire(sys.argv[1])
