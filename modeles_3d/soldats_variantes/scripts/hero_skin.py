# Peau du héros : les mains/bras/cou ressortent rouge bordeaux dans la texture Hyper3D -> teinte brun foncé naturelle
import sys,io; sys.path.insert(0,'/tmp/w/s')
from glbedit import *
from PIL import Image
src,dst,png=sys.argv[1:4]
g=GLB(src)
i=[x for x in g.js['images'] if x.get('name')=='texture_diffuse'][0]
bv=g.js['bufferViews'][i['bufferView']]
im=Image.open(io.BytesIO(bytes(g.bin[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']]))).convert('RGB')
hsv=np.asarray(im.convert('HSV')).astype(np.float32)
h,s,v=hsv[...,0]*360/255,hsv[...,1]/255,hsv[...,2]/255
m=(((h>335)|(h<16))&(s>0.38)&(v>0.08)).astype(np.float32)
from PIL import ImageFilter
m=np.asarray(Image.fromarray((m*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))).astype(np.float32)/255
h2=np.where(m>0,22.0,h); s2=s*(1-m)+np.clip(s*0.72,0,0.62)*m; v2=v*(1-m)+v*0.88*m
out=Image.fromarray(np.stack([(h2%360)/360*255,s2*255,v2*255],-1).astype(np.uint8),'HSV').convert('RGB')
out.save(png,quality=90) if png.endswith('.jpg') else out.save(png,optimize=True); print('pixels peau', int((m>0.5).sum()))
