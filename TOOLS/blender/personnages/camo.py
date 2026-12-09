import sys,numpy as np
from PIL import Image,ImageFilter
rng=np.random.default_rng(7);N=1024
img=np.zeros((N,N,3),np.uint8);base=np.array([88,92,62]);img[:]=base
cols=[(60,66,42),(112,104,72),(40,42,30)]
for c in cols:
    m=Image.new('L',(N,N),0);a=np.zeros((N,N),np.float32)
    noise=rng.random((N//32,N//32)).astype(np.float32)
    big=np.array(Image.fromarray((noise*255).astype(np.uint8)).resize((N,N),Image.BICUBIC).filter(ImageFilter.GaussianBlur(10)))/255.
    mask=big>0.62
    img[mask]=c
fab=(rng.random((N,N))*14-7)[...,None]
out=np.clip(img.astype(np.float32)+fab,0,255).astype(np.uint8)
Image.fromarray(out).save(sys.argv[1],quality=90)
