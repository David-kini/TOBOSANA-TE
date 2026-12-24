#!/usr/bin/env python3
"""Recolore une zone d'une texture d'un modèle .mkm sans toucher à la géométrie ni aux animations.
  repeindre_mkm.py ENTREE SORTIE TEXTURE X0,Y0,X1,Y1 R,V,B FORCE
  zone en fractions de la texture ; chaque pixel garde sa clarté et prend la teinte R,V,B selon FORCE (0 à 1)."""
import struct, sys
from PIL import Image
e, s, num, zone, teinte, force = sys.argv[1:]; num, force = int(num), float(force); zone = [float(v) for v in zone.split(',')]; teinte = [int(v) for v in teinte.split(',')]
d = bytearray(open(e, 'rb').read()); assert d[:4] == b'MKM3', 'modèle sans texture'; nt = struct.unpack_from('<I', d, 16)[0]; assert num < nt; o = 20
for i in range(num + 1):
    w, h, niv, _ = struct.unpack_from('<4H', d, o); pal = o + 8; px = pal + 1024; o = px + sum((w >> l) ** 2 for l in range(niv))
im = Image.frombytes('P', (w, w), bytes(d[px:px + w * w])); im.putpalette(b''.join(bytes(d[pal + 4 * k:pal + 4 * k + 3]) for k in range(256))); im = im.convert('RGB')
b = tuple(int(v * w) for v in zone); z = im.crop(b); g = z.convert('L'); m = sum(g.getdata()) / (g.width * g.height)
col = Image.merge('RGB', [g.point(lambda v, t=t: max(0, min(255, int(t * (0.35 + 0.65 * v / m))))) for t in teinte]); im.paste(Image.blend(z, col, force), b[:2])
q = im.quantize(256, method=Image.MEDIANCUT); p = (q.getpalette() + [0] * 768)[:768]
for k in range(256): d[pal + 4 * k:pal + 4 * k + 3] = bytes(p[3 * k:3 * k + 3])
o = px
for l in range(niv): n = w >> l; r = im.resize((n, n), Image.BOX).quantize(palette=q, dither=Image.NONE).tobytes(); d[o:o + n * n] = r; o += n * n
open(s, 'wb').write(d)
