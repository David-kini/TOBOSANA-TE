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
LIEUX = {'kivunda': dict(base=9, collines=[(-215, 960, 240, 860, 600), (700, 1500, 250, 760, 620), (-1250, 1050, 270, 800, 640), (-1350, -350, 210, 760, 700), (350, -1350, 190, 820, 640), (-700, -1500, 240, 760, 620), (1500, -500, 170, 700, 760)], monts=(900, 6000), vallon=0.0, foret=.42, volcans=[(-15500, 11500, 2700, 7200), (-19500, 3500, 3100, 7800)], soleil=(.50, .74, -.45), semis=(9000, 24000), graine=5),
         # forêt dense, collines proches et boisées de tous côtés (image « Forêt de Mabila »)
         'mabila': dict(base=5, oeil=11, collines=[(420, 900, 250, 700, 560), (-500, 1000, 210, 640, 520), (-1000, 250, 230, 640, 700), (1050, 100, 200, 620, 720), (250, -1050, 220, 760, 560), (-750, -950, 260, 720, 600), (1300, 1200, 330, 800, 700)], monts=(900, 6000), vallon=2.6, foret=.93, campagne=(10, 2600), volcans=[(-14500, 9500, 2600, 7000)], soleil=(.45, .80, .40), semis=(260, 52000), arbre=(4.5, 9.5), graine=11),
         # hauteurs de Pinga : le village est sur une pente tournée vers le sud ; crêtes hautes au nord, vallée profonde au sud
         'pinga': dict(base=30, oeil=41, collines=[(-250, -900, 230, 900, 560), (900, -700, 210, 700, 620), (-1150, -200, 200, 640, 700), (1250, 500, 190, 640, 640), (-900, 1300, 170, 760, 600), (500, 1900, 260, 900, 700)], monts=(900, 6000), vallon=1.571, creux=34, foret=.62, campagne=(120, 1700), volcans=[(-13500, 8500, 2800, 7400), (-17500, 1500, 3000, 7600)], soleil=(.45, .80, .40), semis=(1700, 38000), arbre=(4, 8.5), graine=17),
         # rive du lac Kivu : eau au sud (niveau 11,8 comme dans le jeu), presqu'îles, montagnes de l'autre rive
         'sud_kivu': dict(base=19, oeil=18, collines=[(-300, -950, 220, 780, 560), (700, -900, 250, 740, 600), (-1200, -350, 230, 680, 560), (1350, -300, 210, 640, 560)], monts=(900, 6000), vallon=1.571, foret=.45, volcans=[(-9500, -9000, 2700, 7000)], lac=(11.8, 96), soleil=(.45, .80, .40), semis=(6500, 24000), graine=23),
         # plaine des camps : terre plate, volcan au nord-ouest, collines basses au loin
         'camps': dict(base=3, oeil=6, collines=[(-1500, 1500, 150, 760, 620), (1900, 900, 170, 900, 760), (900, -2100, 190, 1000, 760), (-2000, -700, 160, 800, 760)], monts=(1500, 6500), vallon=.8, creux=3, foret=.22, campagne=(160, 700), volcans=[(-6800, -5200, 2750, 5600), (-12500, -2500, 2900, 7000)], soleil=(.45, .80, .40), cratere=1, semis=(3600, 11000), graine=29)}
LIEUX['fuite'] = dict(LIEUX['mabila'], graine=12, base=4, oeil=5, vallon=-1.2); LIEUX['mabila_ruines'] = LIEUX['mabila']
def altitude(lieu):
    L = LIEUX[lieu]; g = L['graine']
    def alt(x, z):
        x, z = np.asarray(x, float), np.asarray(z, float); d = np.hypot(x, z); a = L['base'] + lisse(d, 220, 1500) * 70 * (fbm(x, z, 1 / 700, g, 4) - .28); v = np.maximum(0, np.cos(np.arctan2(z, x) - L['vallon'])) ** 3; a = a - v * lisse(d, 160, 900) * L.get('creux', 14)
        for cx, cz, h, rx, rz in L['collines']:
            q = np.hypot((x - cx) / rx, (z - cz) / rz); th = np.arctan2(z - cz, x - cx); rav = crete(np.cos(th) * 300, np.sin(th) * 300, 1 / 130, g + 21, 3); p = np.clip(1 - q, 0, 1); c = h * (p * p * (3 - 2 * p)) ** .92 * (1 - .20 * (1 - rav) * np.sin(np.pi * np.clip(q, 0, 1))) * (.90 + .2 * fbm(x, z, 1 / 160, g + 5, 3)); a = np.maximum(a, L['base'] * .6 + c) + .15 * np.minimum(a, c)
        r0, h0 = L['monts']; a = a + lisse(d, r0 * 1.6, h0) * 780 * crete(x, z, 1 / 3600, g + 8) ** 1.6 * (.35 + fbm(x, z, 1 / 7000, g + 9, 2)) * (1 - .55 * v)
        for cx, cz, h, r in L['volcans']: q = np.hypot(x - cx, z - cz) / r; p = np.clip(1 - q, 0, 1); p = np.minimum(p * (1 - .10 * crete(np.arctan2(z - cz, x - cx) * 900, q * 260, 1 / 170, g + 60, 3) * (q > .1)), .885 + .02 * fbm(x, z, 1 / 300, g + 61, 2)) if L.get('cratere') else p; a = np.maximum(a, h * (p ** 1.8 * .82 + p * .18) + a * .2 * (q < 1))
        if 'lac' in L:                                                          # le lac Kivu : rivage irrégulier au sud, rive d'en face à 12 km
            niv, z0 = L['lac']; s = z - z0 - np.maximum(0, np.abs(x) - 180) * .10 - 420 * (fbm(x, x * 0 + 5, 1 / 1500, g + 40, 3) - .5) * np.clip((np.abs(x) - 160) / 900, 0, 1); a = np.where(s < 0, niv + (np.maximum(a, niv + 2) - niv) * lisse(-s, 0, 420) + .8, niv - 9); th = np.arctan2(z, x)
            iles = 70 * np.clip(1 - np.hypot((x + 1500) / 620, (z - 2300) / 260), 0, 1) + 90 * np.clip(1 - np.hypot((x - 2300) / 700, (z - 3300) / 300), 0, 1); a = np.where((s > 0) & (iles > 1), niv + iles * (.6 + .8 * fbm(x, z, 1 / 180, g + 44, 3)), a)
            a = np.where((s > 0) & (d > 11500), niv + lisse(d, 11500, 16000) * (420 + 900 * crete(x, z, 1 / 5200, g + 50) ** 1.5), a)
        return a
    return alt
