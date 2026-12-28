# Textures FARDC : camouflage « feuilles » clair (net, petites formes) + écussons cousus sur les manches de la veste.
import json,sys,numpy as np
from PIL import Image, ImageDraw, ImageFilter
N=2048
def noise(scale, aniso=(1,1), seed=0):
    r=np.random.default_rng(seed); w=r.standard_normal((N,N))
    fx=np.fft.fftfreq(N)[:,None]*aniso[0]; fy=np.fft.fftfreq(N)[None,:]*aniso[1]
    f=np.exp(-(fx**2+fy**2)*(N/scale)**2)
    n=np.real(np.fft.ifft2(np.fft.fft2(w)*f)); return (n-n.mean())/n.std()
C=lambda *v:np.array(v,float)
def feuilles(base,cols,seed):
    img=np.zeros((N,N,3)); img[:]=base
    # taches en forme de feuilles : bruit anisotrope (diagonales alternées) à bords nets
    specs=[(cols[0],0.55,70,(1,2.6)),(cols[1],0.95,64,(2.6,1)),(cols[2],1.15,58,(1,2.2))]
    for k,(c,t,s,an) in enumerate(specs):
        m=(noise(s,an,seed+k)+0.5*noise(s*2.5,(1,1),seed+10+k))>t
        img[m]=c
    # brindilles noires : fines lignes de contour d'un bruit
    n=noise(45,(1,1.6),seed+30)
    img[(np.abs(n)<0.06)&(noise(25,(1,1),seed+31)>0.5)]=cols[3]
    g=noise(700,(1,1),seed+40)*0.05+np.random.default_rng(seed).standard_normal((N,N))*0.025
    img=np.clip(img*(1+g[...,None]),0,255)
    y=np.arange(N); weave=(np.sin(y[:,None]*np.pi*0.9)*np.sin(y[None,:]*np.pi*0.9))*4
    return np.clip(img+weave[...,None],0,255)
def drapeau_rdc(w,h):
    im=Image.new('RGB',(w,h),(0,127,255)); d=ImageDraw.Draw(im)
    # diagonale rouge bordée de jaune, du coin bas-gauche au coin haut-droit
    t=h*0.2; ty=h*0.06
    for col,th in [((247,214,24),t+2*ty),((206,16,33),t)]:
        d.polygon([(0,h),(0,h-th*1.2),(w-th*1.2*w/h*0.0,0),(w,0),(w,th*1.2),(th*0.0,h)] if False else
                  [(0,h-th),(w-th*w/h*0.0-0, 0-0) ,(w,0),(w,th),(0+0,h+0)] ,fill=col)
    # étoile jaune en haut à gauche
    import math
    cx,cy,R=w*0.18,h*0.27,h*0.2
    pts=[(cx+R*(1 if i%2==0 else 0.4)*math.sin(i*math.pi/5),cy-R*(1 if i%2==0 else 0.4)*math.cos(i*math.pi/5)) for i in range(10)]
    d.polygon(pts,fill=(247,214,24))
    return im
def ecusson_unite(w,h):
    im=Image.new('RGB',(w,h),(58,70,40)); d=ImageDraw.Draw(im)
    d.polygon([(w*0.1,h*0.08),(w*0.9,h*0.08),(w*0.9,h*0.55),(w*0.5,h*0.95),(w*0.1,h*0.55)],fill=(20,60,30),outline=(230,200,60))
    import math
    cx,cy,R=w*0.5,h*0.42,h*0.22
    pts=[(cx+R*(1 if i%2==0 else 0.4)*math.sin(i*math.pi/5),cy-R*(1 if i%2==0 else 0.4)*math.cos(i*math.pi/5)) for i in range(10)]
    d.polygon(pts,fill=(247,214,24))
    return im
def coller(img,uvj,patch,larg_m,haut_m,miroir):
    # place « patch » sur la manche : axe vertical = vers l'épaule (-a), axe horizontal = vers l'avant (+f) à gauche de l'image
    uv0=np.array(uvj['uv0']); A=np.array([uvj['du_da'],uvj['du_df']]).T   # uv = uv0 + A @ [sa, sf]
    pw,ph=patch.size; P=np.asarray(patch).astype(float)
    H,W=img.shape[:2]
    # balayage de la zone UV couverte
    corners=[uv0+A@np.array([sa,sf]) for sa in (-haut_m/2,haut_m/2) for sf in (-larg_m/2,larg_m/2)]
    cs=np.array(corners)*[W,H]; x0,y0=np.floor(cs.min(0)).astype(int)-2; x1,y1=np.ceil(cs.max(0)).astype(int)+2
    Ai=np.linalg.inv(A)
    for py in range(y0,y1):
        for px in range(x0,x1):
            s=Ai@(np.array([(px+0.5)/W,(py+0.5)/H])-uv0); sa,sf=s
            if abs(sa)>haut_m/2 or abs(sf)>larg_m/2: continue
            u=(0.5-sf/larg_m) if not miroir else (0.5+sf/larg_m)   # avant (+f) = côté hampe (gauche du drapeau)
            v=(0.5-sa/haut_m)                                       # haut du drapeau = vers l'épaule (-a)
            bord = min(abs(abs(sa)-haut_m/2),abs(abs(sf)-larg_m/2))<0.0035
            img[py,px]= (C(40,40,30) if bord else P[min(ph-1,int(v*ph)),min(pw-1,int(u*pw))])
uvs=None
pal=dict(base=C(124,124,84),cols=[C(78,98,52),C(104,72,46),C(50,62,36),C(28,28,22)])
cam=feuilles(pal['base'],pal['cols'],seed=101)
Image.fromarray(cam.astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.5)).save('/tmp/w/fardc/fardc_feuilles_pantalon.jpg',quality=90)
veste=cam.copy()
import importlib.util
spec=importlib.util.spec_from_file_location('u2','/tmp/w/s/fardc_uv2.py'); u2=importlib.util.module_from_spec(spec); sys.argv_bak=sys.argv; spec.loader.exec_module(u2)
print('drapeau',u2.paint(veste,u2.frame('LeftUpperArm','LeftLowerArm'),drapeau_rdc(150,100),0.066,0.044,False))
print('unite',u2.paint(veste,u2.frame('RightUpperArm','RightLowerArm'),ecusson_unite(100,124),0.05,0.062,True))
Image.fromarray(veste.astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.5)).save('/tmp/w/fardc/fardc_feuilles.jpg',quality=92)
# variante usée / délavée (recrue, vieux treillis)
cam2=feuilles(C(126,128,92),[C(92,104,66),C(104,82,58),C(66,74,50),C(42,42,34)],seed=202)
Image.fromarray(cam2.astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)).save('/tmp/w/fardc/fardc_feuilles_delave.jpg',quality=90)
drapeau_rdc(300,200).save('/tmp/w/fardc/drapeau_test.png')
