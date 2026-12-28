import sys; sys.path.insert(0,'/tmp/pnj/s')
import bpy, lib, math
blend,out=sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=blend)
for o in list(bpy.data.objects):
    if o.type in ('LIGHT','CAMERA'): bpy.data.objects.remove(o)
arm=bpy.data.objects['Squelette']
H=max((o.matrix_world@v.co).z for o in bpy.data.objects if o.type=='MESH' and o.name=='Corps' for v in o.data.vertices)
before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath='/mnt/project-files/modeles_3d/soldat_complet_anims_armees/soldat_complet_anims_armees.glb')
for o in set(bpy.data.objects)-before: bpy.data.objects.remove(o,do_unlink=True)
SH=1.80
POSES=[('Walk',0.3),('Run',0.25),('CrouchIdle',0.5),('Hide',0.5),('HitReaction',0.3)]
lib.setup_render((560,800),16)
sc=bpy.context.scene
ad=arm.animation_data_create()
import os
for name,t in POSES:
    act=bpy.data.actions[name]
    ad.action=act
    try: ad.action_slot=act.slots[0]
    except Exception as e: pass
    # échelle des translations du bassin selon la taille
    for pb in arm.pose.bones: pb.rotation_mode='QUATERNION'
    fr=act.frame_range; f=int(fr[0]+(fr[1]-fr[0])*t); sc.frame_set(f)
    arm.pose.bones['Hips'].location=arm.pose.bones['Hips'].location*(H/SH)
    bpy.context.view_layer.update()
    for vi,(nm,ang) in enumerate((('a',30),)):
        a=math.radians(ang); d=H*2.4
        lib.cam((d*math.sin(a),-d*math.cos(a),H*0.5),(0,0,H*0.45),50); lib.render(f'{out}_anim_{name}.png')
