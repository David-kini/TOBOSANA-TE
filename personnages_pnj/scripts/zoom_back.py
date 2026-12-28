import sys; sys.path.insert(0,'/tmp/pnj/s')
import bpy,lib
a=sys.argv[sys.argv.index('--')+1:]; glb,actn,t,out=a[0],a[1],float(a[2]),a[3]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
act=bpy.data.actions[actn]; ad=arm.animation_data_create(); ad.action=act
try: ad.action_slot=act.slots[0]
except Exception: pass
f0,f1=act.frame_range; bpy.context.scene.frame_set(int(f0+(f1-f0)*t))
hp=arm.matrix_world@arm.pose.bones['Hips'].head
lib.setup_render((500,500),12); lib.cam((hp.x-0.9,hp.y+1.3,hp.z+0.2),(hp.x,hp.y,hp.z-0.15),40); lib.render(out)
