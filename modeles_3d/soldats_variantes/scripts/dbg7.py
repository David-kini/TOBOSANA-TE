import sys; sys.path.insert(0,'/tmp/w/s')
from build_anims import *
arm,me=load(); ak=load_ak(); ad=arm.animation_data
name='accroupi_tir'; n=frames(name); rec={}
for f in range(n+1):
    apply(arm,ak,name,f if f<n else 0)
    for pb in arm.pose.bones: rec.setdefault(pb.name,[]).append((tuple(pb.location),tuple(pb.rotation_quaternion)))
act=bpy.data.actions.new(name); ad.action=act
for bn,vals in rec.items():
    for path,k,cnt in (('location',0,3),('rotation_quaternion',1,4)):
        for i in range(cnt):
            fc=act.fcurve_ensure_for_datablock(arm,f'pose.bones["{bn}"].{path}',index=i,group_name=bn)
            fc.keyframe_points.add(len(vals)); co=[]
            for f,v in enumerate(vals): co+=[f,v[k][i]]
            fc.keyframe_points.foreach_set('co',co)
            for kp in fc.keyframe_points: kp.interpolation='LINEAR'
            fc.update()
for f in (0,1,3):
    bpy.context.scene.frame_set(f); upd()
    bad=[(pb.name,round(max(abs(a-b) for a,b in zip(pb.rotation_quaternion,rec[pb.name][f][1])),3)) for pb in arm.pose.bones if max(abs(a-b) for a,b in zip(pb.rotation_quaternion,rec[pb.name][f][1]))>1e-3]
    print("F",f,len(bad),bad[:6])
fc=act.fcurve_ensure_for_datablock(arm,'pose.bones["RightHand"].rotation_quaternion',index=0)
print("KP",[tuple(round(c,3) for c in k.co) for k in fc.keyframe_points])
print("REC",[round(v[1][0],3) for v in rec['RightHand']])
