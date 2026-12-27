"""Texture du sol (256 x 256, 256 couleurs, 5 niveaux). Usage : python sol_tex.py sol.npy SORTIE.bin"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from psptex import *
a = np.load(sys.argv[1]); im = np.stack([np.asarray(Image.fromarray(a[..., k]).resize((256, 256), Image.BOX)) for k in range(3)], -1)
c = np.clip(srgb(im * 3.0), 0, 1)
# grandes taches adoucies : la répétition se voit moins
f = np.fft.rfft2(c, axes=(0, 1)); ky = np.fft.fftfreq(256)[:, None] * 256; kx = np.fft.rfftfreq(256)[None] * 256; k = np.hypot(kx, ky); f *= (1 - .7 * np.exp(-(k / 5.0) ** 2) * (k > 0))[..., None]
c = np.clip(np.fft.irfft2(f, s=(256, 256), axes=(0, 1)), 0, 1)
im = np.concatenate([c, np.ones((256, 256, 1))], -1).astype(np.float32); niv = niveaux(im, 5); pal = palette(np.concatenate([n.reshape(-1, 4) for n in niv[:3]]), 256, 14)
with open(sys.argv[2], 'wb') as o: ecrire_t8(o, niv, pal)
print('sol : moyenne', (c.mean((0, 1)) * 255).round(), os.path.getsize(sys.argv[2]))
Image.fromarray((np.tile(c, (3, 3, 1)) * 255).astype(np.uint8)).save('/tmp/pr/essais/sol.png')
