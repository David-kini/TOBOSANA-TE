import sys,os; sys.path.insert(0,'/tmp/pnj/s')
import bpy,lib,mathutils
a=sys.argv[sys.argv.index('--')+1:]; glb,actn,f,out=a[0],a[1],int(a[2]),a[3]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
act=bpy.data.actions[actn]; ad=arm.animation_data_create(); ad.action=act
try: ad.action_slot=act.slots[0]
except Exception: pass
bpy.context.scene.frame_set(f)
hide=os.environ.get('HIDE','').split(',')
for o in bpy.data.objects:
    if o.type=='MESH' and o.name in hide: o.hide_render=True
hb=arm.pose.bones['Head']; M=arm.matrix_world@hb.matrix; hp=arm.matrix_world@((hb.head+hb.tail)/2)
d=(M.to_3x3()@mathutils.Vector((0,0,1))).normalized(); x=(M.to_3x3()@mathutils.Vector((1,0,0))).normalized()
lib.setup_render((500,500),12); import os
if os.environ.get('NOSHADOW'):
    [setattr(l,'use_shadow',False) for l in bpy.data.lights]
lib.cam(tuple(hp+d*0.32+x*0.15),tuple(hp),40); lib.render(out)
