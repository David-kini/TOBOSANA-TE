# v10 : bouche plus discrète (consigne de dev : pas besoin d'animer la bouche, juste parler/rire naturellement)
# réduit l'ouverture de la mâchoire dans toutes les animations d'un .glb
import sys; sys.path.insert(0,'/tmp/pnj/s')
import bpy
from mathutils import Quaternion
a=sys.argv[sys.argv.index('--')+1:]; src,dst,k=a[0],a[1],float(a[2])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; J=arm.pose.bones['Jaw']; J.rotation_mode='QUATERNION'
ad=arm.animation_data_create(); n=0
for act in bpy.data.actions:
    ad.action=act
    try: ad.action_slot=act.slots[0]
    except Exception: pass
    f0,f1=map(int,act.frame_range); keys=[]
    for f in range(f0,f1+1):
        bpy.context.scene.frame_set(f); q=J.rotation_quaternion.copy(); keys.append((f,Quaternion().slerp(q,k)))
    for f,q in keys:
        J.rotation_quaternion=q; J.keyframe_insert('rotation_quaternion',frame=f); n+=1
print('JAW SCALE',n)
bpy.ops.export_scene.gltf(filepath=dst,export_format='GLB',export_skins=True,export_animations=True,export_animation_mode='ACTIONS',
    export_force_sampling=True,export_morph=False,export_image_format='JPEG',export_jpeg_quality=85,export_apply=False)
