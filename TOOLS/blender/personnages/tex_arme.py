import sys,numpy as np
from PIL import Image,ImageFilter
out=sys.argv[1];N=1024;rng=np.random.default_rng(3)
# bois : veines longitudinales
y=np.linspace(0,1,N)[:,None];x=np.linspace(0,1,N)[None,:]
n=np.array(Image.fromarray((rng.random((64,8))*255).astype(np.uint8)).resize((N,N),Image.BICUBIC)).astype(np.float32)/255
g=np.sin((x*40+n*6)*np.pi)*0.5+0.5
base=np.array([96,52,26],np.float32);dark=np.array([58,30,14],np.float32)
w=base*(1-g[...,None]*0.45)+dark*(g[...,None]*0.45)
w+=(rng.random((N,N,1))*16-8)
Image.fromarray(np.clip(w,0,255).astype(np.uint8)).save(out+'/bois.jpg',quality=90)
# métal : bruit fin + usure
m=np.array(Image.fromarray((rng.random((N,N))*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32)/255
big=np.array(Image.fromarray((rng.random((32,32))*255).astype(np.uint8)).resize((N,N),Image.BICUBIC)).astype(np.float32)/255
v=38+m*16+np.clip(big-0.7,0,1)*70
Image.fromarray(np.clip(np.stack([v,v,v*1.04],-1),0,255).astype(np.uint8)).save(out+'/metal.jpg',quality=90)
