import sys; sys.path.insert(0,'/tmp/w/s')
from build_anims import *
out=sys.argv[-1]
arm,me=load(); ak=load_ak()
ad=arm.animation_data
NAMES=['accroupi_arme','accroupi_tir','accroupi_changer_arme']
for name in NAMES:
    ad.action=None
    n=frames(name); rec={}
    for f in range(n+1):
        apply(arm,ak,name,f if f<n else 0)
        for pb in arm.pose.bones:
            q=Quaternion(pb.rotation_quaternion)
            if rec.get(pb.name) and Quaternion(rec[pb.name][-1][1]).dot(q)<0: q.negate()
            rec.setdefault(pb.name,[]).append((tuple(pb.location),tuple(q)))
    act=bpy.data.actions.new(name); act.use_fake_user=True
    ad.action=act
    for bn,vals in rec.items():
        for path,k,cnt in (('location',0,3),('rotation_quaternion',1,4)):
            for i in range(cnt):
                fc=act.fcurve_ensure_for_datablock(arm,f'pose.bones["{bn}"].{path}',index=i,group_name=bn)
                fc.keyframe_points.add(len(vals))
                co=[]
                for f,v in enumerate(vals): co+= [f, v[k][i]]
                fc.keyframe_points.foreach_set('co',co)
                for kp in fc.keyframe_points: kp.interpolation='LINEAR'
                fc.update()
    ad.action=None
    print("BAKED",name,n)
# référence pour vérifier l'export : main droite et index (image 0 de chaque anim)
import json
ref={}
for name in NAMES:
    ad.action=None; apply(arm,ak,name,0)
    ref[name]={n:list(head(arm,n)) for n in ('RightHand','RightHandIndex3','LeftHand','LeftHandMiddle3','Head')}
    ref[name]['AK']=[list(r) for r in ak.matrix_world]
json.dump(ref,open(out+'.ref.json','w'))
ad.action=None
for pb in arm.pose.bones: pb.location=(0,0,0); pb.rotation_quaternion=(1,0,0,0)
upd()
for o in bpy.context.scene.objects: o.select_set(o in (arm,me))
bpy.context.view_layer.objects.active=arm
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True,
    export_animations=True, export_animation_mode='ACTIONS', export_force_sampling=False,
    export_optimize_animation_size=True, export_image_format='AUTO')
print("EXPORTED",out)
