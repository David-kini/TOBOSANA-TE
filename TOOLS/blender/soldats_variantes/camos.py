# Textures de treillis variées (bruit filtré par FFT => texture raccordable)
import numpy as np
from PIL import Image, ImageFilter
N=1024; rng=np.random.default_rng(7)
def noise(scale, aniso=(1,1), seed=0):
    r=np.random.default_rng(seed); w=r.standard_normal((N,N))
    fx=np.fft.fftfreq(N)[:,None]*aniso[0]; fy=np.fft.fftfreq(N)[None,:]*aniso[1]
    f=np.exp(-(fx**2+fy**2)*(N/scale)**2)
    n=np.real(np.fft.ifft2(np.fft.fft2(w)*f)); return (n-n.mean())/n.std()
def layers(cols, ths, scales, aniso=(1,1), seed=1):
    img=np.zeros((N,N,3)); img[:]=cols[0]
    for i,(c,t,s) in enumerate(zip(cols[1:],ths,scales)):
        m=noise(s,aniso,seed+i)>t; img[m]=c
    return img
def grain(img,amt=0.05,seed=9):
    g=noise(400,(1,1),seed)*amt+np.random.default_rng(seed).standard_normal((N,N))*amt*0.4
    return np.clip(img*(1+g[...,None]),0,255)
def fabric(img):
    y=np.arange(N); weave=(np.sin(y[:,None]*np.pi*0.9)*np.sin(y[None,:]*np.pi*0.9))*4
    return np.clip(img+weave[...,None],0,255)
def save(name,img):
    Image.fromarray(fabric(grain(img)).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)).save('/tmp/w/var/camo_%s.jpg'%name,quality=90)
C=lambda *v:np.array(v,float)
# 1 forêt sombre (vert foncé / brun / noir)
save('foret_sombre',layers([C(62,74,48),C(88,96,58),C(70,52,36),C(24,24,20)],[0.2,0.5,0.9],[16,13,11],seed=10))
# 2 tigre (bandes horizontales)
save('tigre',layers([C(104,108,72),C(54,70,40),C(70,54,36),C(22,24,18)],[0.0,0.6,0.8],[10,8,7],aniso=(1,4),seed=20))
# 3 olive uni
save('olive',layers([C(78,84,52),C(72,78,48)],[0.3],[20],seed=30))
# 4 désert / brun (savane sèche)
save('savane',layers([C(160,138,98),C(122,98,66),C(96,104,70),C(70,54,40)],[0.2,0.6,0.9],[16,13,11],seed=40))
# 5 léopard / taches vert clair
save('vert_clair',layers([C(110,124,78),C(70,92,52),C(96,80,52),C(40,46,30)],[0.1,0.7,1.0],[13,11,9],seed=50))
