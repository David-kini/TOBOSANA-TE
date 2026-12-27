"""Textures pour la puce graphique de la PSP : quantification 256 couleurs avec transparence, niveaux réduits, rangement « swizzle »."""
import numpy as np, struct
from PIL import Image

def srgb(x): x = np.clip(x, 0, None); return np.where(x <= .0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - .055)
def lineaire(x): x = np.clip(np.asarray(x, np.float32), 0, 1); return np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)

def swizzle8(a):
    """a : (h, l) octets, l multiple de 16, h multiple de 8 -> octets rangés par blocs 16 x 8"""
    h, l = a.shape
    if h < 8: a = np.concatenate([a, np.repeat(a[-1:], 8 - h, 0)]); h = 8
    return a.reshape(h // 8, 8, l // 16, 16).transpose(0, 2, 1, 3).tobytes()
def swizzle32(a):
    """a : (h, l, 4) octets RGBA"""
    h, l, _ = a.shape; b = a.reshape(h, l * 4); return b.reshape(h // 8, 8, l * 4 // 16, 16).transpose(0, 2, 1, 3).tobytes()

def palette(px, n=256, tours=14, graine=1, poids_alpha=1.0, fixe=None):
    """k-moyennes en RGBA prémultiplié (px : N x 4, 0..1). Renvoie n couleurs prémultipliées."""
    r = np.random.default_rng(graine); px = np.asarray(px, np.float32)
    if len(px) > 60000: px = px[r.choice(len(px), 60000, replace=False)]
    e = px * np.array([1, 1, 1, poids_alpha], np.float32)
    # départ : découpe médiane simple
    boites = [e]
    while len(boites) < n:
        k = max(range(len(boites)), key=lambda i: (np.ptp(boites[i], 0).max() * len(boites[i]) ** .45) if len(boites[i]) > 1 else -1)
        b = boites.pop(k); ax = int(np.argmax(np.ptp(b, 0)))
        if np.ptp(b[:, ax]) <= 0: boites.append(b); break
        o = np.argsort(b[:, ax]); m = len(b) // 2; boites += [b[o[:m]], b[o[m:]]]
    c = np.stack([b.mean(0) for b in boites])
    if len(c) < n: c = np.concatenate([c, np.repeat(c[-1:], n - len(c), 0)])
    if fixe is not None: c[:len(fixe)] = np.asarray(fixe, np.float32) * np.array([1, 1, 1, poids_alpha], np.float32)
    f = 0 if fixe is None else len(fixe)
    from collections import defaultdict
    for _ in range(tours):
        lab = plus_proche(e, c); s = np.zeros_like(c); w = np.bincount(lab, minlength=n).astype(np.float32)
        for k in range(4): s[:, k] = np.bincount(lab, weights=e[:, k], minlength=n)
        ok = w > 0; ok[:f] = False; c[ok] = s[ok] / w[ok, None]
        vides = np.where(w == 0)[0]; vides = vides[vides >= f]
        if len(vides):
            err = ((e - c[lab]) ** 2).sum(1); c[vides] = e[np.argsort(-err)[:len(vides)]]
    return c / np.array([1, 1, 1, poids_alpha], np.float32)
def plus_proche(e, c, bloc=20000):
    out = np.empty(len(e), np.int32); cc = (c * c).sum(1)
    for i in range(0, len(e), bloc):
        q = e[i:i + bloc]; out[i:i + bloc] = np.argmin(cc[None] - 2 * q @ c.T, 1)
    return out
def indexer(im, pal, poids_alpha=1.0, trame=0.0, graine=3):
    """im : (h, l, 4) prémultiplié 0..1 -> indices ; trame : bruit ordonné (0 = aucun)"""
    h, l, _ = im.shape; e = im.reshape(-1, 4).astype(np.float32)
    if trame > 0:
        b = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16 - .47
        t = np.tile(b, (h // 4 + 1, l // 4 + 1))[:h, :l].reshape(-1, 1) * trame
        e = e.copy(); e[:, :3] += t * (e[:, 3:] > .02)
    s = np.array([1, 1, 1, poids_alpha], np.float32); return plus_proche(e * s, pal * s).reshape(h, l).astype(np.uint8)
def clut(pal):
    """couleurs prémultipliées -> CLUT 8888 (ABGR) non prémultipliée ; les cases transparentes gardent une couleur voisine (pas de liseré)"""
    a = np.clip(pal[:, 3], 0, 1); c = pal[:, :3] / np.maximum(a[:, None], 1e-3); q = np.clip(np.round(np.concatenate([np.clip(c, 0, 1), a[:, None]], 1) * 255), 0, 255).astype(np.uint32)
    return (q[:, 3] << 24 | q[:, 2] << 16 | q[:, 1] << 8 | q[:, 0]).astype('<u4')
def reduire(im):
    h, l, _ = im.shape; return im.reshape(h // 2, 2, l // 2, 2, 4).mean((1, 3))
def niveaux(im, n):
    r = [im]
    for _ in range(n - 1): r.append(reduire(r[-1]))
    return r
def couverture(nivs, seuil=.35, force=1.0):
    """garde la même part de points visibles à tous les niveaux : l'herbe ne s'éclaircit pas au loin"""
    ref = (nivs[0][..., 3] > seuil).mean(); out = [nivs[0]]
    for im in nivs[1:]:
        a, b = .5, 4.0
        for _ in range(18):
            k = (a + b) / 2
            if (np.clip(im[..., 3] * k, 0, 1) > seuil).mean() < ref: a = k
            else: b = k
        k = 1 + ((a + b) / 2 - 1) * force; al = np.clip(im[..., 3:] * k, 0, 1); out.append(np.concatenate([im[..., :3] * al / np.maximum(im[..., 3:], 1e-4), al], -1))
    return out
def ecrire_t8(f, nivs, pal, poids_alpha=1.0, trame=0.0):
    """en-tête (l, h, niveaux, format 0), CLUT, niveaux swizzlés"""
    h, l, _ = nivs[0].shape; f.write(struct.pack('<4H', l, h, len(nivs), 0) + b'\0' * 8); f.write(clut(pal).tobytes())
    idx = []
    for im in nivs:
        i = indexer(im, pal, poids_alpha, trame); idx.append(i); f.write(swizzle8(i))
    return idx
def ecrire_8888(f, im):
    h, l, _ = im.shape; f.write(struct.pack('<4H', l, h, 1, 1) + b'\0' * 8); f.write(swizzle32(np.clip(np.round(im * 255), 0, 255).astype(np.uint8)))
