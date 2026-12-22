#!/usr/bin/env python3
"""data/nuages.bin : une seule couche de nuages pour tous les climats (src/climat.c). 512 x 256, 8 bits, 180 degrés d'azimut (répétée deux fois), 0 à 72 degrés d'élévation.
Chaque texel : densité (5 bits de poids fort) et éclairement (3 bits) ; la palette calculée au chargement décide de la quantité de ciel couvert et des couleurs.
    python3 outils/nuages.py [apercu.png]"""
import os, sys, numpy as np
L, H, ELEV = 512, 256, 72.0
rs = np.random.default_rng(2012); GR = rs.uniform(0, 2 * np.pi, (256, 256)); GX, GY = np.cos(GR), np.sin(GR)

def perlin(x, y, k):
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int); u, v = x - xi, y - yi
    def g(a, b): i, j = (xi + a + 37 * k) & 255, (yi + b + 91 * k) & 255; return GX[j, i] * (u - a) + GY[j, i] * (v - b)
    s, t = u * u * u * (u * (u * 6 - 15) + 10), v * v * v * (v * (v * 6 - 15) + 10)
    return (g(0, 0) * (1 - s) + g(1, 0) * s) * (1 - t) + (g(0, 1) * (1 - s) + g(1, 1) * s) * t
def champ(x, y):
    """amas arrondis : grandes masses, puis bourrelets de plus en plus fins"""
    dx, dy = perlin(x * .8, y * .8, 9) * .5, perlin(x * .8 + 7, y * .8 + 3, 10) * .5; x, y = x + dx, y + dy
    d = perlin(x * .62, y * .62, 1) * 1.25 + perlin(x * 1.3, y * 1.3, 8) * .7
    for o, a in enumerate((.34, .22, .12, .05)): f = 1.15 * 2 ** o; d = d + a * (1 - 2.4 * np.abs(perlin(x * f, y * f, 2 + o)))
    return d
def ciel(az, el):
    """nuages posés sur un plan au-dessus du village : plus petits et plus serrés vers l'horizon"""
    def q(a, s=0.0):
        r = np.cos(el) / (np.sin(el) + .24); x, y = np.cos(a) * r * 1.9, np.sin(a) * r * 1.9; n = 1.0 / np.maximum(r, .4)
        d = champ(x + 20, y + 20); return d, d - champ(x + 20 + .10 * .75, y + 20 + .10 * .66)     # densité, puis pente vers le soleil
    d0, l0 = q(az); d1, l1 = q(az + np.pi); k = np.clip((np.pi - az) / .7, 0, 1); k = k * k * (3 - 2 * k)       # raccord à 180 degrés
    # au bord droit, on retrouve le bord gauche de la répétition suivante
    d2, l2 = q(az - np.pi); return d0 * k + d2 * (1 - k), l0 * k + l2 * (1 - k)

def main():
    az = (np.arange(L) + .5) / L * np.pi; el = np.radians((H - .5 - np.arange(H)) / H * ELEV)
    A, E = np.meshgrid(az, el); d, l = ciel(A, E)
    rang = np.zeros_like(d); b = 24                # par bandes d'élévation qui se recouvrent : autant de nuages en haut qu'en bas
    for y in range(H): t = np.sort(d[max(0, y - b * 2):y + b * 2].ravel()); rang[y] = np.searchsorted(t, d[y]) / t.size
               # densité uniforme : le seuil du climat est directement la part de ciel bleu
    ec = np.clip(.62 + l * 1.5 - .55 * np.clip(rang - .72, 0, 1), 0, 1)
    tr = rs.random(d.shape) - .5                                                                                  # tramage : pas de paliers visibles
    ix = (np.clip(np.round(rang * 31 + tr * .9), 0, 31).astype(np.uint8) << 3) | np.clip(np.round(ec * 7 + tr[::-1] * .9), 0, 7).astype(np.uint8)
    sortie = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'nuages.bin'); open(sortie, 'wb').write(ix.tobytes())
    if len(sys.argv) > 1:
        from PIL import Image
        ims = []
        for lo, hi, am in ((.66, .95, .85), (.30, .75, .9)):
            a = np.clip(((ix >> 3) / 31 - lo) / (hi - lo), 0, 1); a = (a * a * (3 - 2 * a) * am)[..., None]; s = ((ix & 7) / 7.0)[..., None]
            t = np.linspace(0, 1, H)[:, None, None]; fond = np.array([84, 128, 178]) * (1 - t) + np.array([190, 208, 220]) * t
            ims.append(fond * (1 - a) + a * (np.array([150, 158, 170]) * (1 - s) + np.array([246, 246, 242]) * s))
        Image.fromarray(np.vstack(ims).astype(np.uint8)).resize((L * 2, H * 4), Image.BILINEAR).save(sys.argv[1])
if __name__ == '__main__': main()
