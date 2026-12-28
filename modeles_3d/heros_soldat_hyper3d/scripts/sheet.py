import sys,os
from PIL import Image, ImageDraw
d,out=sys.argv[1],sys.argv[2]
names={'human_000107':'Idle fusil','human_000111':'Marche fusil','human_000008':'Marche furtive','human_000073':'Accroupi','human_000036':'Rampe','human_000108':'Tir','human_000106':'Course-arret','human_000060':'Mort cote','human_000026':'Impact tete','human_000105':'Course-mort'}
rows=list(names)
W,H=200,250
img=Image.new('RGB',(W*4+130,H*len(rows)),(40,40,40))
dr=ImageDraw.Draw(img)
for r,n in enumerate(rows):
    dr.text((5,r*H+H//2),names[n],fill=(255,255,255))
    for k in range(4):
        p=f"{d}/{n}_{k}.png"
        if os.path.exists(p): img.paste(Image.open(p).resize((W,H)),(130+k*W,r*H))
img.save(out)
