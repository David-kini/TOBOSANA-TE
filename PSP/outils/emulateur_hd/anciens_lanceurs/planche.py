# planche.py SORTIE LARGEUR_COLONNES image...  : assemble des captures avec leur nom
import sys
from PIL import Image, ImageDraw
sortie, col = sys.argv[1], int(sys.argv[2]); fs = sys.argv[3:]
ims=[Image.open(f).convert('RGB') for f in fs]
w,h=ims[0].size; n=len(ims); lig=(n+col-1)//col
p=Image.new('RGB',(col*(w+4),lig*(h+16)),(20,20,20)); d=ImageDraw.Draw(p)
for i,(f,im) in enumerate(zip(fs,ims)):
    x=(i%col)*(w+4); y=(i//col)*(h+16); p.paste(im,(x,y+14)); d.text((x+2,y+1),'/'.join(f.split('/')[-2:]),fill=(255,220,80))
p.save(sortie)
