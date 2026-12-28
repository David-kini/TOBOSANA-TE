import sys; sys.path.insert(0,'/tmp/pnj/s')
import bpy, lib, faces
from PIL import Image
ims=[]
for i,n in enumerate(['a','b','c','d','e','f','g','h']):
    w=faces.face(n,{'Afro':0.9,'Male':0.2} if i%2==0 else {'Afro':0.85,'Female':1.0},force=0.8)
    b=lib.load_body(w); b.data.materials.append(lib.skin_mat(dark=0.62))
    lib.setup_render((300,360),8)
    zt=max(v.co.z for v in b.data.vertices)
    lib.cam((0.25,-0.75,zt-0.11),(0,0,zt-0.13),70); p=f'/tmp/pnj/out/ft_{n}.png'; lib.render(p); ims.append(Image.open(p).convert('RGB'))
    print(n,w)
S=Image.new('RGB',(300*8,360))
for i,im in enumerate(ims): S.paste(im,(300*i,0))
S.save('/tmp/pnj/out/face_test.jpg')
