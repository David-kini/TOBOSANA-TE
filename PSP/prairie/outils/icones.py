"""Image et fond du menu de la PSP, tirés de captures de la zone. Usage : python icones.py CAPTURE_ICONE CAPTURE_FOND DOSSIER_SRC"""
import sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../PORTABLE/polices/'); a, b, src = sys.argv[1:4]
def texte(im, xy, t, police, taille, couleur, gras=None):
    f = ImageFont.truetype(F + police, taille)
    if gras: f.set_variation_by_axes([gras])
    o = Image.new('L', im.size); ImageDraw.Draw(o).text((xy[0], xy[1] + 1), t, font=f, fill=255); o = o.filter(ImageFilter.GaussianBlur(1.6)).point(lambda v: min(255, v * 2)); im.paste((10, 8, 8), (0, 0), o); ImageDraw.Draw(im).text(xy, t, font=f, fill=couleur)
i = Image.open(a).convert('RGB'); l, h = i.size; ch = int(h * .74); cl = int(ch * 144 / 80); x = int(min(max(l * .345 - cl / 2, 0), l - cl)); y = int(h * .16); i = i.crop((x, y, x + cl, y + ch)).resize((144, 80), Image.LANCZOS).point(lambda v: min(255, int(v * 1.12)))
texte(i, (6, 53), 'PRAIRIE', 'Oswald-Variable.ttf', 18, (246, 226, 198), 600); i.save(os.path.join(src, 'ICON0.PNG'))
p = Image.open(b).convert('RGB').resize((480, 272), Image.LANCZOS); p.save(os.path.join(src, 'PIC1.PNG')); print(i.size, p.size)
