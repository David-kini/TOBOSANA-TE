import bpy, sys, mathutils
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=sys.argv[-1])
me=bpy.data.objects['model']
vs=[v.co for v in me.data.vertices]
print("ZMIN",min(v.z for v in vs),"ZMAX",max(v.z for v in vs))
for z in (0.55,0.5,0.45,0.4,0.3,0.2,0.1):
    sl=[v for v in vs if abs(v.z-z)<0.01 and abs(v.x)<0.15]
    print("Z",z,"front y",round(min(v.y for v in sl),3),"back y",round(max(v.y for v in sl),3))
# right shoulder front at x=-0.15
for z in (0.5,0.45,0.4):
    sl=[v for v in vs if abs(v.z-z)<0.01 and abs(v.x+0.14)<0.03]
    print("RS z",z,round(min(v.y for v in sl),3))
arm=bpy.data.objects['Armature']
for n in ('RightHand','LeftHand','RightFoot','LeftFoot','RightHandIndex1','RightHandMiddle1'):
    b=arm.data.bones[n]; m=b.matrix_local.to_3x3()
    print("AX",n,[tuple(round(c,2) for c in m.col[i]) for i in range(3)])
print("ANIMDATA", arm.animation_data.action.name if arm.animation_data and arm.animation_data.action else None, len(arm.animation_data.nla_tracks) if arm.animation_data else 0)
