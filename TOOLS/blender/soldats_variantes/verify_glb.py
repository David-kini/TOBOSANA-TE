import sys; sys.path.insert(0,'/tmp/w/s')
from pose_lib import *
glb,out=sys.argv[-2],sys.argv[-1]; os.makedirs(out,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
e=[o for o in bpy.data.objects if o.name.startswith('PriseArme')][0]
print("PARENT",e.parent and e.parent.name,e.parent_type,e.parent_bone)
ak=load_ak()
ak.parent=e; ak.matrix_parent_inverse=Matrix.Identity(4); ak.matrix_basis=Matrix.Identity(4)
ad=arm.animation_data
for t in ad.nla_tracks: t.mute=True
print("ACTIONS",[a.name for a in bpy.data.actions])
cam=scene_setup((560,640),16)
c=Vector((0,-0.1,-0.35))
for name,f in (('accroupi_arme',0),('accroupi_tir',1),('accroupi_changer_arme',9),('accroupi_changer_arme',18)):
    a=bpy.data.actions[name]; ad.action=a
    try: ad.action_slot=a.slots[0]
    except Exception as ex: print(ex)
    bpy.context.scene.frame_set(f)
    shoot(cam,f"{out}/{name}_{f}.png",(1.3,-1.9,0.15),c,45)
