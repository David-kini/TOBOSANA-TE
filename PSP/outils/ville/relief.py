"""relief.py : le relief non jouable autour des villages, en repère du jeu (x = est, z = sud ; mètres). Même fonction pour le panorama (Blender) et pour le terrain proche (lointain_collines.py) :
   les deux se raccordent sans marche. Un village = une entrée de LIEUX."""
import numpy as np
def bruit2(x, y, f, g):
    x, y = x * f + g * 17.3, y * f - g * 9.1; i, j = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64); u, v = x - i, y - j; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v)
    h = lambda a, b: (np.sin(a * 127.1 + b * 311.7 + g * 74.7) * 43758.5453) % 1.0
    return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v
def fbm(x, y, f, g, o=5): return sum(bruit2(x, y, f * 2 ** k, g + k) * .5 ** k for k in range(o)) / sum(.5 ** k for k in range(o))
def crete(x, y, f, g, o=5): return sum((1 - np.abs(2 * bruit2(x, y, f * 2 ** k, g + k) - 1)) * .5 ** k for k in range(o)) / sum(.5 ** k for k in range(o))
def lisse(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
# collines : (x, z, hauteur, demi-largeur en x, en z) ; base : niveau du plateau ; vallon : direction (radians, 0 = +x) où le terrain descend ; foret : part de forêt 0 à 1 ; volcan : (x, z, hauteur, rayon)
LIEUX = {'kivunda': dict(base=9, collines=[(-215, 960, 240, 860, 600), (700, 1500, 250, 760, 620), (-1250, 1050, 270, 800, 640), (-1350, -350, 210, 760, 700), (350, -1350, 190, 820, 640), (-700, -1500, 240, 760, 620), (1500, -500, 170, 700, 760)], monts=(900, 6000), vallon=0.0, foret=.42, volcans=[(-15500, 11500, 2700, 7200), (-19500, 3500, 3100, 7800)], soleil=(.50, .74, -.45), semis=(9000, 24000), graine=5)}
def altitude(lieu):
    L = LIEUX[lieu]; g = L['graine']
    def alt(x, z):
        x, z = np.asarray(x, float), np.asarray(z, float); d = np.hypot(x, z); a = L['base'] + lisse(d, 220, 1500) * 70 * (fbm(x, z, 1 / 700, g, 4) - .28); v = np.maximum(0, np.cos(np.arctan2(z, x) - L['vallon'])) ** 3; a = a - v * lisse(d, 160, 900) * 14
        for cx, cz, h, rx, rz in L['collines']:
            q = np.hypot((x - cx) / rx, (z - cz) / rz); th = np.arctan2(z - cz, x - cx); rav = crete(np.cos(th) * 300, np.sin(th) * 300, 1 / 130, g + 21, 3); p = np.clip(1 - q, 0, 1); c = h * (p * p * (3 - 2 * p)) ** .92 * (1 - .20 * (1 - rav) * np.sin(np.pi * np.clip(q, 0, 1))) * (.90 + .2 * fbm(x, z, 1 / 160, g + 5, 3)); a = np.maximum(a, L['base'] * .6 + c) + .15 * np.minimum(a, c)
        r0, h0 = L['monts']; a = a + lisse(d, r0 * 1.6, h0) * 780 * crete(x, z, 1 / 3600, g + 8) ** 1.6 * (.35 + fbm(x, z, 1 / 7000, g + 9, 2)) * (1 - .55 * v)
        for cx, cz, h, r in L['volcans']: q = np.hypot(x - cx, z - cz) / r; p = np.clip(1 - q, 0, 1); a = np.maximum(a, h * (p ** 1.8 * .82 + p * .18) + a * .2 * (q < 1))
        return a
    return alt
