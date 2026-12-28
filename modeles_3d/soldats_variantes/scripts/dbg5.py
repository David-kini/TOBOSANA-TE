import sys; sys.path.insert(0,'/tmp/w/s')
from build_anims import *
arm,me=load(); ak=load_ak(); ad=arm.animation_data
apply(arm,ak,'accroupi_arme',0)
ref={pb.name:(tuple(pb.location),tuple(pb.rotation_quaternion),tuple(pb.scale)) for pb in arm.pose.bones}
for n in ('RightHand','RightHandIndex1','RightHandIndex2'):
    print("REF",n,[tuple(round(x,3) for x in v) for v in ref[n]])
act=bpy.data.actions.new('x'); ad.action=act
for bn,(l,q,s) in ref.items():
    for path,v in (('location',l),('rotation_quaternion',q)):
        for i,x in enumerate(v):
            fc=act.fcurve_ensure_for_datablock(arm,f'pose.bones["{bn}"].{path}',index=i,group_name=bn)
            fc.keyframe_points.insert(0,x)
print("SLOT",ad.action_slot)
bpy.context.scene.frame_set(1); bpy.context.scene.frame_set(0); upd()
for n in ('RightHand','RightHandIndex1','RightHandIndex2'):
    pb=arm.pose.bones[n]; print("ACT",n,tuple(round(x,3) for x in pb.location),tuple(round(x,3) for x in pb.rotation_quaternion),tuple(round(x,3) for x in pb.scale))
