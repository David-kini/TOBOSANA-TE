#!/usr/bin/env python3
"""Pack 01 (maisons B à G) : une seule texture en plus de celles de la maison A, decors/commun/mur_terre.png (256x256).
  moitié haute : mur de terre sur clayonnage, 2,4 m de large (se répète) x 2,6 m de haut
  moitié basse : planche (REGIONS2) ; « fissure » est le même morceau de mur que mur_brique.png, fissuré : il se pose sans raccord visible"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from textures_maison_a import SORTIE as SORTIE_A, bruit, mel, pas, blocs, planches, finir, K
COMMUN = os.path.join(os.path.dirname(SORTIE_A), 'commun')
REGIONS2 = {'fissure': (0, 128, 128, 256), 'bois_brule': (132, 132, 254, 160), 'suie': (132, 166, 254, 190), 'tranche': (132, 196, 190, 254), 'gravats': (196, 196, 254, 254)}
FISSURE_U = (64 / 256 * 2.4, 192 / 256 * 2.4); FISSURE_Y = (2.8 - 174 / 256 * 2.8, 2.8 - 46 / 256 * 2.8)   # place du morceau dans le mur (m)

def terre():
    H, W = 128 * K, 256 * K; r = np.random.default_rng(4); fin = bruit(H, W, 128, 64, 1, 3); gros = bruit(H, W, 7, 5, 2); y = np.arange(H)[:, None] / H * 2.6; hm = 2.6 - y
    im = np.ones((H, W, 3), np.float32) * (176, 120, 76); im = mel(im, (148, 94, 58), pas(gros, 0.42, 0.7) * 0.7); im = mel(im, (200, 152, 104), pas(bruit(H, W, 9, 6, 3), 0.55, 0.8) * 0.6)
    im *= (0.74 + 0.52 * fin)[..., None]
    trou = pas(bruit(H, W, 5, 3, 14, 3) + 0.10 * pas(hm, 0.2, 1.4) * (1 - pas(hm, 1.4, 2.2)), 0.755, 0.775)      # enduit tombé : on voit les branches
    lat = np.ones((H, W, 3), np.float32) * (96, 66, 44) * (0.7 + 0.5 * fin)[..., None]; ph = (np.arange(H)[:, None] + (bruit(H, W, 6, 4, 6, 2) - .5) * 30) % 44
    bois = pas(ph, 0, 5) * (1 - pas(ph, 20, 26)); lat = mel(lat, (150, 116, 80), bois * 0.9) * (1 - 0.45 * (1 - bois))[..., None]
    im = im * (1 - trou[..., None]) + lat * trou[..., None]; im *= (1 - 0.35 * pas(trou, 0.02, 0.4) * (1 - pas(trou, 0.4, 0.95)))[..., None]
    c = np.abs(bruit(H, W, 10, 6, 8, 3) - 0.5); im *= (1 - 0.45 * (1 - pas(c, 0.002, 0.012)) * pas(gros, 0.3, 0.6))[..., None]      # craquelures
    im = mel(im, (120, 64, 40), pas(0.9 - hm + (gros - .5), 0, 0.9) * 0.6); im *= (1 - 0.15 * pas(hm, 2.2, 2.6))[..., None]; return im

def ligne(d, r, x, y, ang, n, l, ep):
    for _ in range(n):
        x2 = x + l * np.cos(ang); y2 = y + l * np.sin(ang); d.line([x, y, x2, y2], fill=255, width=max(2, int(ep)))
        if r.random() < 0.3 and ep > 4: ligne(d, r, x2, y2, ang + r.choice((-1, 1)) * r.uniform(.6, 1.1), n // 3, l * .7, ep * .6)
        x, y = x2, y2; ang += r.uniform(-.7, .7); ang = ang * .8 + 1.35 * .2; ep *= .93
def fissure():
    mur = Image.open(os.path.join(SORTIE_A, 'mur_brique.png')).convert('RGB').crop((64, 46, 192, 174)); m = Image.new('L', (512, 512)); d = ImageDraw.Draw(m); r = np.random.default_rng(5)
    ligne(d, r, 210, 20, 1.2, 15, 34, 13); ligne(d, r, 380, 150, 1.9, 8, 28, 7)
    a = np.asarray(m.resize((128, 128), Image.LANCZOS), np.float32)[..., None] / 255; b = np.asarray(mur, np.float32); cl = np.roll(a, (1, 1), (0, 1))
    return Image.fromarray(np.clip(b * (1 - .82 * a) + 46 * np.clip(cl - a, 0, 1), 0, 255).astype(np.uint8))

def main():
    os.makedirs(COMMUN, exist_ok=True); A = np.ones((256 * K, 256 * K, 3), np.float32) * (60, 50, 44); A[:128 * K] = terre()
    def poser(nom, f):
        x0, y0, x1, y1 = (v * K for v in REGIONS2[nom]); m = 2 * K; A[y0 - m:y1 + m, x0 - m:min(x1 + m, 256 * K)] = np.pad(f(y1 - y0, x1 - x0), ((m, m), (m, m), (0, 0)), 'edge')[:, :min(x1 + m, 256 * K) - x0 + m][:min(y1 + m, 256 * K) - y0 + m]
    def bois(h, w): p = planches(h, w, 2, (58, 46, 40), 5, False, 0.0); return mel(p, (120, 114, 108), pas(bruit(h, w, 30, 6, 9), .62, .8) * .7)
    def suie(h, w): return np.ones((h, w, 3), np.float32) * (128, 104, 84) * (0.6 + 0.8 * bruit(h, w, 12, 3, 12, 4))[..., None]
    def tas(h, w, n, g, tons):
        r = np.random.default_rng(g); l = [(r.uniform(-20, w), r.uniform(-10, h), r.uniform(26, 62), r.uniform(18, 36), np.array(tons[r.integers(len(tons))]) * r.uniform(.8, 1.1)) for _ in range(n)]
        return blocs(h, w, l, g, np.ones((h, w, 3), np.float32) * (92, 66, 50), .4) * (0.75 + .5 * bruit(h, w, 24, 24, g, 3))[..., None]
    B = [(172, 90, 58), (150, 74, 48), (186, 120, 80), (130, 66, 46)]
    poser('bois_brule', bois); poser('suie', suie); poser('tranche', lambda h, w: tas(h, w, 90, 3, B)); poser('gravats', lambda h, w: tas(h, w, 110, 7, B + [(150, 136, 120), (120, 100, 84)]))
    im = finir(A, 'temp.png', 256, 256, 0.92); os.remove(os.path.join(SORTIE_A, 'temp.png')); im.paste(fissure(), (0, 128)); im.save(os.path.join(COMMUN, 'mur_terre.png')); return im
if __name__ == '__main__': im = main(); im.resize((768, 768), Image.NEAREST).save(sys.argv[1]) if len(sys.argv) > 1 else None
