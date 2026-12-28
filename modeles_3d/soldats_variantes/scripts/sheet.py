import sys
from PIL import Image
d=sys.argv[1]; names=sys.argv[2].split(','); out=sys.argv[3]; cols=int(sys.argv[4]) if len(sys.argv)>4 else 3
ims=[Image.open(f"{d}/{n}.png").convert('RGB') for n in names]
w,h=ims[0].size; rows=(len(ims)+cols-1)//cols
W=Image.new('RGB',(w*cols,h*rows),(30,30,30))
for i,im in enumerate(ims): W.paste(im.resize((w,h)),((i%cols)*w,(i//cols)*h))
s=1800/W.size[0]; W.resize((int(W.size[0]*s),int(W.size[1]*s))).save(out,quality=88)
