# planche de visages : python3 face_grid.py DOSSIER suffixe sortie.jpg colonnes [noms...]
import sys,os
from PIL import Image,ImageDraw,ImageFont
d,suf,out,cols=sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[4]); names=sys.argv[5:] or open('/tmp/pnj/names.txt').read().split()
try: F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',17)
except Exception: F=ImageFont.load_default()
W,H=240,272; rows=(len(names)+cols-1)//cols
S=Image.new('RGB',(W*cols,(H+26)*rows),(40,40,44)); dr=ImageDraw.Draw(S)
for i,n in enumerate(names):
    p=f'{d}/{n}_{suf}.png'
    if not os.path.exists(p): continue
    im=Image.open(p).convert('RGB').resize((W,H)); x,y=(i%cols)*W,(i//cols)*(H+26)
    S.paste(im,(x,y)); dr.text((x+6,y+H+3),n.replace('_',' '),fill=(235,235,235),font=F)
S.save(out,quality=85); print(out,S.size)
