import sys, json; sys.path.insert(0,'/tmp/w/s')
from soldat_setup import *
from pose_lib import upd
out=sys.argv[-1]; names=sys.argv[-2].split(',')
arm,fus,L=load_soldat(rename=False); ad=arm.animation_data
for name in names:
    R=json.load(open(f'/tmp/w/out/srec/{name}.json'))['rec']
    act=bpy.data.actions.new(name); act.use_fake_user=True; ad.action=act
    for bn,vals in R.items():
        for path,k,cnt in (('location',0,3),('rotation_quaternion',1,4)):
            for i in range(cnt):
                fc=act.fcurve_ensure_for_datablock(arm,f'pose.bones["{bn}"].{path}',index=i,group_name=bn)
                fc.keyframe_points.add(len(vals)); co=[]
                for f,v in enumerate(vals): co+=[f,v[k][i]]
                fc.keyframe_points.foreach_set('co',co)
                for kp in fc.keyframe_points: kp.interpolation='LINEAR'
                fc.update()
    ad.action=None
for pb in arm.pose.bones: pb.location=(0,0,0); pb.rotation_quaternion=(1,0,0,0)
upd()
for o in bpy.context.scene.objects: o.select_set(not o.name.startswith('Icosphere'))
bpy.context.view_layer.objects.active=arm
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_animations=True, export_morph=True, export_morph_normal=False,
    export_skins=True, export_animation_mode='ACTIONS', export_force_sampling=False, export_optimize_animation_size=False, export_image_format='JPEG')
print("EXPORTED",out,flush=True)
