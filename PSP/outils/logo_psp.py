#!/usr/bin/env python3
"""logo_psp.py : image du jeu (monde/logo_makila.png, fournie par dev) -> data/logo.bin (écran titre), src/ICON0.PNG et src/PIC1.PNG (XMB).
data/logo.bin : 'LOGO', u16 largeur, u16 hauteur, palette 256 x u32 ABGR, largeur*hauteur octets (indices). 512 x 256, tramage Floyd-Steinberg.
L'écran titre l'affiche en 480 x 240 (même rapport 2:1). Le haut de l'image (logos « PSP / PlayStation Portable ») est rogné."""
import struct, os
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AFFICHE = os.path.join(R, 'monde', 'logo_makila_affiche.jpg')   # v1.1 : nouvelle affiche portrait de dev (1122 x 1402) ; l'ancien logo_makila.png est gardé
if os.path.exists(AFFICHE):
    im = Image.open(AFFICHE).convert('RGB'); W, H = im.size
    haut = int(H * 300 / 1402); ec = im.crop((0, haut, W, haut + int(W * 272 / 480)))   # 480:272 : visages, titre MAKILA, machette et bandeau (logo « PSP » exclu) ; affiché plein écran
    ic_box = (int(W * 0.08), int(H * 0.46), int(W * 0.94), int(H * 0.46) + int((W * 0.86) * 80 / 144)); bg_y = int(H * 0.28)
else:
    im = Image.open(os.path.join(R, 'monde', 'logo_makila.png')).convert('RGB'); W, H = im.size
    haut = int(H * 190 / 1024); ec = im.crop((0, haut, W, haut + W // 2))          # 2:1, sans la bande « PSP »
    ic_box = (190, 400, 1250, 989); bg_y = None
t = ec.resize((512, 256), Image.LANCZOS)
q = t.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG)
pal = q.getpalette()[:768]
with open(os.path.join(R, 'data', 'logo.bin'), 'wb') as f:
    f.write(b'LOGO' + struct.pack('<HH', 512, 256))
    for i in range(256): f.write(struct.pack('<I', 0xff000000 | pal[3 * i + 2] << 16 | pal[3 * i + 1] << 8 | pal[3 * i]))
    f.write(q.tobytes())
print('data/logo.bin', os.path.getsize(os.path.join(R, 'data', 'logo.bin')) // 1024, 'Ko')
# icône du menu XMB : le titre « Makila »
# v1.1 : affiche 16:9 de dev (monde/affiche_icone_16x9.jpg) ; le haut (logos PSP/PlayStation, marques Sony) est rogné
AFF169 = os.path.join(R, 'monde', 'affiche_icone_16x9.jpg')
if os.path.exists(AFF169):
    a = Image.open(AFF169).convert('RGB'); aw, ah = a.size; y0a = int(ah * 0.115); hh = ah - y0a
    w1 = int(hh * 144 / 80); x1 = (aw - w1) // 2
    a.crop((x1, y0a, x1 + w1, ah)).resize((144, 80), Image.LANCZOS).save(os.path.join(R, 'src', 'ICON0.PNG'))
    w2 = int(hh * 480 / 272); x2 = (aw - w2) // 2
    a.crop((x2, y0a, x2 + w2, ah)).resize((480, 272), Image.LANCZOS).save(os.path.join(R, 'src', 'PIC1.PNG'))
    raise SystemExit(0)
ic = im.crop(ic_box).resize((144, 80), Image.LANCZOS); ic.save(os.path.join(R, 'src', 'ICON0.PNG'))
# fond du XMB : l'image entière, rognée en 480:272
h2 = int(W * 272 / 480); y0 = bg_y if bg_y is not None else max(0, (H - h2) // 2 - 20)
im.crop((0, y0, W, y0 + h2)).resize((480, 272), Image.LANCZOS).save(os.path.join(R, 'src', 'PIC1.PNG'))
