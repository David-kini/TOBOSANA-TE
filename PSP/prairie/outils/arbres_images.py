"""Textures des arbres : 8 petites images pour le lointain (512 x 256), 4 grandes pour la lisière au pied du plateau (512 x 512).
Usage : python arbres_images.py ARBRES.bin      (lit ARBRES.bin.brut.npy, écrit ARBRES.bin.tex et ARBRES.bin.tex2)"""
import sys, os, struct, io, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from psptex import srgb, niveaux, couverture, palette, ecrire_t8, Image
sortie = sys.argv[1]; brut = np.load(sortie + '.brut.npy').astype(np.float32)
def case(r, n, pied, expo=1.5, sat=.9):
    q = np.stack([np.asarray(Image.fromarray(r[..., i]).resize((n, n), Image.BOX)) for i in range(4)], -1); al = np.clip(q[..., 3:], 0, 1); co = srgb(np.clip(q[..., :3] / np.maximum(al, 1e-3) * expo, 0, 1)); g = co.mean(-1, keepdims=True); co = np.clip(g + (co - g) * sat, 0, 1)
    al = np.clip(al * 1.25, 0, 1)
    if pied: al = al * np.clip((n - .5 - np.arange(n)) / pied, 0, 1)[:, None, None] ** .8        # le pied se perd dans la brume
    m = 3 * n // 128; f = np.clip((np.minimum(np.arange(n), n - 1 - np.arange(n)) + .2) / m, 0, 1); al = al * f[None, :, None] * np.clip((np.arange(n) - .5) / m, 0, 1)[:, None, None]; return np.concatenate([co * al, al], -1)
def ecrire(at, nom, n):
    niv = couverture(niveaux(at, n), .30, .7); v = np.concatenate([q.reshape(-1, 4) for q in niv[:3]]); v = v[v[:, 3] > .01]; pal = palette(v, 256, 14, fixe=[[0, 0, 0, 0]]); f = io.BytesIO(); ecrire_t8(f, niv, pal); tex = bytearray(f.getvalue())
    m = v[:, :3].sum(0) / v[:, 3].sum(); m = (m * 255).astype(int); tex[16:20] = struct.pack('<I', int(m[2]) << 16 | int(m[1]) << 8 | int(m[0])); open(nom, 'wb').write(bytes(tex)); return len(tex)
at = np.zeros((256, 512, 4), np.float32)
for k in range(8): at[(k // 4) * 128:(k // 4 + 1) * 128, (k % 4) * 128:(k % 4 + 1) * 128] = case(brut[k], 128, 30)
at2 = np.zeros((512, 512, 4), np.float32)
for i, k in enumerate((0, 3, 4, 6)): at2[(i // 2) * 256:(i // 2 + 1) * 256, (i % 2) * 256:(i % 2 + 1) * 256] = case(brut[k], 256, 10)
print('textures des arbres', ecrire(at, sortie + '.tex', 5), ecrire(at2, sortie + '.tex2', 6))
fond = np.array([.55, .49, .47])
for a, nom in ((at, 'arbres_atlas'), (at2, 'arbres_atlas2')): Image.fromarray((np.clip(a[..., :3] + (1 - a[..., 3:]) * fond, 0, 1) * 255).astype(np.uint8)).save('/tmp/pr/essais/%s.png' % nom)
