import sys,glob
from PIL import Image, ImageDraw
d,v,poses,out=sys.argv[1],sys.argv[2],sys.argv[3].split(','),sys.argv[4]
J=['epaule_d','epaule_g','aisselle_d','aisselle_g','coude_d','coude_g','genou_d','genou_g','bassin_dos']
w,h=213,120
W=Image.new('RGB',(w*len(J),h*len(poses)),(40,40,40)); dr=ImageDraw.Draw(W)
for r,p in enumerate(poses):
    for c,j in enumerate(J):
        f=glob.glob(f'{d}/v{v}_{p}_{j}.png')
        if f: W.paste(Image.open(f[0]).crop((0,0,640,340)).resize((w,h-7)),(c*w,r*h))
    dr.text((3,r*h+2),p,fill=(255,255,0))
W.save(out)
