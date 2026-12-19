#!/usr/bin/env python3
"""fond_menu.py : photo d'ambiance des menus intérieurs (options, crédits, confirmations) -> data/menu_fond.bin (même format que data/logo.bin : 512 x 256, 256 couleurs, tramage).
Source : monde/photo_village_feu.png (image de référence fournie par dev : village en feu)."""
import struct, os
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
im = Image.open(os.path.join(R, 'monde', 'photo_village_feu.png')).convert('RGB').resize((512, 256), Image.LANCZOS)
q = im.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG)
pal = q.getpalette()[:768]
with open(os.path.join(R, 'data', 'menu_fond.bin'), 'wb') as f:
    f.write(b'LOGO' + struct.pack('<HH', 512, 256))
    for i in range(256): f.write(struct.pack('<I', 0xff000000 | pal[3 * i + 2] << 16 | pal[3 * i + 1] << 8 | pal[3 * i]))
    f.write(q.tobytes())
print('data/menu_fond.bin', os.path.getsize(os.path.join(R, 'data', 'menu_fond.bin')) // 1024, 'Ko')
