import sys; sys.path.insert(0,'/tmp/pnj/s')
import bpy,lib
a=sys.argv[sys.argv.index('--')+1:]; glb,actn,f,out=a[0],a[1],int(a[2]),a[3]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
act=bpy.data.actions[actn]; ad=arm.animation_data_create(); ad.action=act
try: ad.action_slot=act.slots[0]
except Exception: pass
bpy.context.scene.frame_set(f)
hb=arm.pose.bones['Head']; M=arm.matrix_world@hb.matrix; hp=M@hb.bone.tail_local*0 if False else arm.matrix_world@((hb.head+hb.tail)/2)
import mathutils
fwd=(M.to_3x3()@mathutils.Vector((0,1,0))).normalized()  # direction de l'os
lib.setup_render((500,500),12)
# caméra devant le visage : -Y du monde tourné avec la tête (approx. via axe Z de l'os)
d=(M.to_3x3()@mathutils.Vector((0,0,1))).normalized()
cam=hp+d*0.32+(M.to_3x3()@mathutils.Vector((1,0,0))).normalized()*0.15
lib.cam(tuple(cam),tuple(hp),40); lib.render(out)
