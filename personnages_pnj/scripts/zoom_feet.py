import sys; sys.path.insert(0,'/tmp/pnj/s')
import bpy,lib
a=sys.argv[sys.argv.index('--')+1:]; glb,actn,t,out=a[0],a[1],float(a[2]),a[3]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
act=bpy.data.actions[actn]; ad=arm.animation_data_create(); ad.action=act
try: ad.action_slot=act.slots[0]
except Exception: pass
f0,f1=act.frame_range; bpy.context.scene.frame_set(int(f0+(f1-f0)*t))
fp=arm.matrix_world@arm.pose.bones['LeftFoot'].head
lib.setup_render((500,400),12); lib.cam((fp.x+0.45,fp.y-0.55,fp.z+0.35),(fp.x,fp.y,fp.z-0.03),40); lib.render(out)
