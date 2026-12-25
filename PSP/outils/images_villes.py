#!/usr/bin/env python3
"""images_villes.py : images de l'écran « Choisir la ville » (jeu en ligne) -> data/villes_images.bin
Sources : decors/villes/vues/*.png, vues de 480 x 272 prises dans le jeu. Quand une ville change, refaire sa vue puis relancer ce script.
Format : 'VIMG', nombre n, puis n + 1 tailles (u32), puis n JPEG de 480 x 256 (une ville chacun) et un JPEG de 512 x 64 (les n vignettes de 73 x 56 côte à côte)."""
import io, os, struct
from PIL import Image, ImageEnhance
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VILLES = [('goma', .60), ('kivunda', .33), ('mabila', .50), ('mabila_ruines', .48), ('camps', .75), ('pinga', .25), ('sud_kivu', .55)]   # même ordre que src/villes_en_ligne.h ; centre de la vignette (0 à 1)
LV, HV = 73, 56

def jpeg(im, q):
    b = io.BytesIO(); im.save(b, 'JPEG', quality=q, optimize=True, subsampling=0 if q > 92 else 2); return b.getvalue()

morceaux = []; bande = Image.new('RGB', (512, 64))
for i, (nom, centre) in enumerate(VILLES):
    im = Image.open(os.path.join(R, 'decors', 'villes', 'vues', nom + '.png')).convert('RGB'); assert im.size == (480, 272), nom
    im = ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.12)).enhance(1.1)
    morceaux.append(jpeg(im.crop((0, 16, 480, 272)), 88))
    h = 170; l = h * LV // HV; x = max(0, min(480 - l, int(centre * 480 - l / 2)))
    bande.paste(im.crop((x, 50, x + l, 50 + h)).resize((LV, HV), Image.LANCZOS), (i * LV, 0))
morceaux.append(jpeg(bande, 94))
with open(os.path.join(R, 'data', 'villes_images.bin'), 'wb') as f:
    f.write(b'VIMG' + struct.pack('<I', len(VILLES)) + b''.join(struct.pack('<I', len(m)) for m in morceaux) + b''.join(morceaux))
print('data/villes_images.bin', sum(map(len, morceaux)) // 1024, 'Ko')
