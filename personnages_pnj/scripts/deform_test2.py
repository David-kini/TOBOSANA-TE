import sys; sys.path.insert(0,'/tmp/pnj/s')
import bpy, lib, prep
from PIL import Image
a=sys.argv[sys.argv.index('--')+1:]; name=a[0]; tag=a[1] if len(a)>1 else 'v3'; jup=(len(a)<3 or a[2]!='nojupe')
b,arm=prep.load_scene(name)
POSES=[('Pleurer_genoux',0.5),('Courir',0.25),('Assis_sol',0.5),('Ramper',0.3),('Se_cacher',0.5),('Pleurer_sol',0.5),('Consoler_genou',0.5),('Panique',0.3)]
acts=prep.add_anims(name,arm,b,only=[p[0] for p in POSES]); A={x.name:x for x in acts}
if jup: print('JUPE',prep.add_jupe(arm,b,acts))
lib.setup_render((420,520),10); sc=bpy.context.scene; ad=arm.animation_data_create(); ims=[]
for nm,t in POSES:
    ac=A[nm]; ad.action=ac
    try: ad.action_slot=ac.slots[0]
    except Exception: pass
    f0,f1=map(int,ac.frame_range); sc.frame_set(int(f0+(f1-f0)*t)); bpy.context.view_layer.update()
    hp=arm.matrix_world@arm.pose.bones['Hips'].head
    for k,(dx,dy) in enumerate(((1.5,-2.0),(-1.6,1.4))):
        lib.cam((hp.x+dx,hp.y+dy,hp.z+0.35),(hp.x,hp.y,hp.z-0.1),42)
        p=f'/tmp/pnj/out/d2_{name}_{nm}_{k}.png'; lib.render(p); ims.append(Image.open(p).convert('RGB'))
W=420;Hh=520;cols=4; rows=(len(ims)+cols-1)//cols
S=Image.new('RGB',(W*cols,Hh*rows))
for i,im in enumerate(ims): S.paste(im,(W*(i%cols),Hh*(i//cols)))
S.save(f'/tmp/pnj/out/deform2_{name}_{tag}.jpg',quality=80); print('OK')
