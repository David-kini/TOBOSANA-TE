import sys; sys.path.insert(0,'/tmp/pnj/s')
import bpy, lib, math
glb,out=sys.argv[-2:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
H=1.75
lib.setup_render((480,720),12); sc=bpy.context.scene
ad=arm.animation_data_create()
print('ACTS',[a.name for a in bpy.data.actions])
for name,t in (('Attente',0.5),('Marche',0.25),('Marche',0.75),('Course',0.3),('Abri',0.6)):
    act=[a for a in bpy.data.actions if a.name.startswith(name)][0]; ad.action=act
    try: ad.action_slot=act.slots[0]
    except Exception: pass
    f0,f1=act.frame_range; sc.frame_set(int(f0+(f1-f0)*t))
    lib.cam((2.6,-3.6,1.0),(0,0,0.85),50); lib.render(f'{out}_{name}_{int(t*100)}.png')
