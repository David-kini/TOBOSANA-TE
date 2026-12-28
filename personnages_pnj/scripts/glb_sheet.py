# planche de poses extrêmes rendue depuis un .glb exporté (ce que le jeu reçoit vraiment)
import sys; sys.path.insert(0,'/tmp/pnj/s')
import bpy, lib
from PIL import Image
a=sys.argv[sys.argv.index('--')+1:]; glb,out=a[0],a[1]
POSES=[('Pleurer_genoux',0.5),('Courir',0.25),('Assis_sol',0.5),('Se_cacher',0.5),('Ramper',0.3),('Panique',0.3)]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
lib.setup_render((360,460),10); sc=bpy.context.scene; ad=arm.animation_data_create(); ims=[]
for nm,t in POSES:
    acts=[x for x in bpy.data.actions if x.name==nm or x.name.startswith(nm+'_') and not x.name.startswith(nm+'_2')]
    if not acts: continue
    act=acts[0]; ad.action=act
    try: ad.action_slot=act.slots[0]
    except Exception: pass
    f0,f1=act.frame_range; sc.frame_set(int(f0+(f1-f0)*t)); bpy.context.view_layer.update()
    hp=arm.matrix_world@arm.pose.bones['Hips'].head
    lib.cam((hp.x+1.5,hp.y-2.0,hp.z+0.3),(hp.x,hp.y,hp.z-0.1),42)
    p=f'/tmp/pnj/out/gs_{out.split("/")[-1]}_{nm}.png'; lib.render(p); ims.append(Image.open(p).convert('RGB'))
S=Image.new('RGB',(360*len(ims),460))
for i,im in enumerate(ims): S.paste(im,(360*i,0))
S.save(out,quality=82)
