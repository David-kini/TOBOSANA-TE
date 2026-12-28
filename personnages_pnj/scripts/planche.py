import sys
from PIL import Image
p=sys.argv[1]
ims=[Image.open(f'{p}_{k}.png').convert('RGB') for k in ('face','34','dos')]
t=Image.open(f'{p}_tete.png').convert('RGB').resize((700,700))
c=Image.new('RGB',(2800,1000),(200,200,200)); [c.paste(i,(700*n,0)) for n,i in enumerate(ims)]; c.paste(t,(2100,150)); c.save(f'{p}_planche.jpg',quality=86)
