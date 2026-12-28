import bpy,sys
from mathutils import Matrix
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/tmp/w/out/heros_13.glb')
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; ad=arm.animation_data
e=bpy.data.objects['PriseArme']
print("E basis",e.matrix_basis.to_scale(), e.matrix_parent_inverse.to_scale(), e.matrix_basis.translation)
for t in ad.nla_tracks: t.mute=True
a=bpy.data.actions['accroupi_arme']; ad.action=a; ad.action_slot=a.slots[0]
bpy.context.scene.frame_set(0)
for n in ('RightHand','RightHandIndex1','RightHandIndex2','LeftHand'):
    pb=arm.pose.bones[n]; print("P",n,tuple(round(x,3) for x in pb.matrix.translation), tuple(round(x,3) for x in pb.scale))
print("E world",e.matrix_world.translation,e.matrix_world.to_scale())
fcs=[]
for l in a.layers:
    for s in l.strips:
        for cb in s.channelbags: fcs+=list(cb.fcurves)
print("NFC",len(fcs), sorted(set(f.data_path.split('.')[-1] for f in fcs)))
sc=[f for f in fcs if f.data_path.endswith('scale')][:3]
for f in sc: print("SC",f.data_path,f.array_index,[round(k.co[1],3) for k in f.keyframe_points][:5])
