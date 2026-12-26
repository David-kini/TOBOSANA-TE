"""Icône 3D de la sauvegarde (carte mémoire de la PS2) : un cube qui porte l'affiche du jeu. icone.py affiche.png sortie.icn"""
import struct, sys
from PIL import Image
im = Image.open(sys.argv[1]).convert('RGB'); c = min(im.size); im = im.crop(((im.width - c) // 2, (im.height - c) // 2, (im.width + c) // 2, (im.height + c) // 2)).resize((128, 128), Image.LANCZOS)
tex = b''.join(struct.pack('<H', r >> 3 | g >> 3 << 5 | b >> 3 << 10 | 0x8000) for r, g, b in im.getdata())
v = []
def face(o, u, w, n):
    p = [[o[i] + a * u[i] + b * w[i] for i in range(3)] for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]; t = ((0, 0), (1, 0), (1, 1), (0, 1))
    for k in (0, 1, 2, 0, 2, 3): v.append((p[k], n, t[k]))
s, h = 1.6, 4.0
face((-s, -h, -s), (2 * s, 0, 0), (0, 2 * s, 0), (0, 0, -1)); face((s, -h, s), (-2 * s, 0, 0), (0, 2 * s, 0), (0, 0, 1)); face((-s, -h, s), (0, 0, -2 * s), (0, 2 * s, 0), (-1, 0, 0))
face((s, -h, -s), (0, 0, 2 * s), (0, 2 * s, 0), (1, 0, 0)); face((-s, -h, s), (2 * s, 0, 0), (0, 0, -2 * s), (0, -1, 0)); face((-s, -h + 2 * s, -s), (2 * s, 0, 0), (0, 0, 2 * s), (0, 1, 0))
f = lambda x: int(x * 4096)
o = struct.pack('<IIIfI', 0x10000, 1, 7, 1.0, len(v))
for p, n, t in v: o += struct.pack('<4h', *(max(-32768, min(32767, f(q))) for q in p), 1024) + struct.pack('<4h', *(int(q * 4095) for q in n), 0) + struct.pack('<2h', int(t[0] * 4095), int(t[1] * 4095)) + struct.pack('<I', 0x80808080)
o += struct.pack('<IIfII', 1, 1, 1.0, 0, 1) + struct.pack('<IIff', 0, 1, 0.0, 1.0)
open(sys.argv[2], 'wb').write(o + tex)
