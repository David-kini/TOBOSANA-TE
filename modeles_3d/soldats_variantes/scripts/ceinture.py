# Peint un ceinturon (sangle kaki foncé + boucle) sur la texture du corps, à la taille, visible entre veste et pantalon.
# python ceinture.py src.glb dst.glb
import sys,io;sys.path.insert(0,'/tmp/w/s')
import numpy as np
from glbedit import GLB, displayed
from PIL import Image, ImageDraw, ImageFilter
g=GLB(sys.argv[1]); p=g.prim('Humain'); H=displayed(g,'Humain'); UV=g.acc(p['attributes']['TEXCOORD_0'])
I=g.acc(p['indices']).reshape(-1,3)
j=g.js; im=j['images'][0]; bv=j['bufferViews'][im['bufferView']]
off=bv.get('byteOffset',0); img=Image.open(io.BytesIO(bytes(g.bin[off:off+bv['byteLength']]))).convert('RGB')
S=img.size[0]
def paint(sel,col):
    m=Image.new('L',(S,S),0); d=ImageDraw.Draw(m)
    for t in I:
        if sel[t].sum()>=2: d.polygon([(UV[k,0]*S,UV[k,1]*S) for k in t],fill=255)
    m=m.filter(ImageFilter.GaussianBlur(1.2))
    a=np.asarray(img).astype(float); mm=np.asarray(m)[...,None]/255.
    noise=np.random.default_rng(1).normal(0,4,a.shape)
    return Image.fromarray(np.clip(a*(1-mm)+(np.array(col)+noise)*mm,0,255).astype(np.uint8))
y=H[:,1]; ax=np.abs(H[:,0])
under=(y>0.90)&(y<1.10)&(ax<0.24)            # zone sous la taille : t-shirt olive (déjà) assombri
img=paint(under,(52,56,38))
belt=(y>0.955)&(y<1.012)&(ax<0.24)
img=paint(belt,(38,36,26))
for yy in (0.958,1.009):
    img=paint((np.abs(y-yy)<0.0035)&(ax<0.24),(58,55,40))   # coutures
buckle=(y>0.958)&(y<1.010)&(ax<0.028)&(H[:,2]>0)
img=paint(buckle,(95,92,80))
b=io.BytesIO(); img.save(b,'JPEG',quality=92); data=b.getvalue()
# remplace l'image (ajout en fin de buffer)
while len(g.bin)%4: g.bin.append(0)
o=len(g.bin); g.bin+=data
j['bufferViews'].append({'buffer':0,'byteOffset':o,'byteLength':len(data)}); im['bufferView']=len(j['bufferViews'])-1
j['buffers'][0]['byteLength']=len(g.bin)+((4-len(g.bin)%4)%4)
g.save(sys.argv[2]); img.save('/tmp/sv3/peau_ceinture.jpg'); print('ok')
