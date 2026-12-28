import bpy,sys,json
from mathutils import Vector
glb=sys.argv[-1]; ref=json.load(open(glb+'.ref.json'))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; ad=arm.animation_data
for t in ad.nla_tracks: t.mute=True
for name,r in ref.items():
    a=bpy.data.actions[name]; ad.action=a; ad.action_slot=a.slots[0]; bpy.context.scene.frame_set(0); bpy.context.view_layer.update()
    for n,v in r.items():
        if n=='AK': continue
        print("CHK",name,n,round((arm.matrix_world@arm.pose.bones[n].head-Vector(v)).length,4),flush=True)
