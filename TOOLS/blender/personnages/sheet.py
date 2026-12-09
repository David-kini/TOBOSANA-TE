import sys,glob
from PIL import Image,ImageDraw
d,out,cols=sys.argv[1],sys.argv[2],int(sys.argv[3])
fs=sorted(glob.glob(d+'/*.png'));ims=[Image.open(f) for f in fs];w,h=ims[0].size
W=Image.new('RGB',(w*cols,h*((len(ims)+cols-1)//cols)),'white')
for i,(f,im) in enumerate(zip(fs,ims)):
    ImageDraw.Draw(im).text((6,6),f.split('/')[-1][:-4],fill='black');W.paste(im,((i%cols)*w,(i//cols)*h))
W.save(out)
