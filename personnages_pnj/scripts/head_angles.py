import sys,bpy,math
a=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; P=arm.pose.bones
def ang(x,y):
    A=P[x].matrix.to_3x3(); B=P[y].matrix.to_3x3(); R=A.inverted()@B
    Ar=arm.data.bones[x].matrix_local.to_3x3(); Br=arm.data.bones[y].matrix_local.to_3x3(); R0=Ar.inverted()@Br
    return math.degrees((R0.inverted()@R).to_quaternion().angle)
ad=arm.animation_data_create()
for act in sorted(bpy.data.actions,key=lambda x:x.name):
    ad.action=act
    try: ad.action_slot=act.slots[0]
    except Exception: pass
    f0,f1=map(int,act.frame_range); mh=mn=0
    for f in range(f0,f1+1,3):
        bpy.context.scene.frame_set(f); mh=max(mh,ang('Neck','Head')); mn=max(mn,ang('UpperChest','Neck'))
    print(f'ANG {act.name:18s} tete/cou {mh:5.1f}  cou/poitrine {mn:5.1f}')
