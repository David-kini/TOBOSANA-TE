# Peint un t-shirt olive sous la veste dans la texture de peau (le col dentelé de la veste ne montre plus la peau nue)
import bpy,sys
from PIL import Image, ImageDraw, ImageFilter
glb,src,dst=sys.argv[-3:]
bpy.ops.import_scene.gltf(filepath=glb)
o=bpy.data.objects['Humain']; me=o.data
uv=me.uv_layers.active.data
im=Image.open(src).convert('RGB'); W,H=im.size
mask=Image.new('L',(W,H),0); dr=ImageDraw.Draw(mask)
M=o.matrix_world
n=0
for p in me.polygons:
    ws=[M@me.vertices[v].co for v in p.vertices]
    cz=sum(w.z for w in ws)/len(ws); cx=sum(w.x for w in ws)/len(ws); cy=sum(w.y for w in ws)/len(ws)
    # glTF +Z (avant) -> Blender -Y : avant = cy<0
    neck=1.405 - (0.035 if cy < -0.03 else 0.0) + (0.07 if cy > 0.02 else 0.0) + (0.05 if (abs(cx) > 0.06 and cy > -0.03) else 0.0)
    if 0.95 < cz < neck and abs(cx) < 0.235:
        pts=[(uv[li].uv[0]*W,(1-uv[li].uv[1])*H) for li in p.loop_indices]
        dr.polygon(pts,fill=255); n+=1
mask=mask.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(2))
import numpy as np
a=np.asarray(im).astype(float); m=np.asarray(mask)[...,None]/255.0
lum=a.mean(2,keepdims=True)/max(1,a.mean())
shirt=np.array([62,68,44.0])*(0.85+0.3*np.clip(lum,0,2)/2)
out=a*(1-m)+shirt*m
Image.fromarray(out.clip(0,255).astype(np.uint8)).save(dst,quality=92); print('faces',n)
