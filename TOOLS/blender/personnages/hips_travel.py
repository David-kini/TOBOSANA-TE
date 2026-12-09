import bpy,sys
for f in sys.argv[sys.argv.index('--')+1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=f)
    arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
    act=arm.animation_data.action
    s,e=map(int,act.frame_range)
    sc=bpy.context.scene
    pb=[p for p in arm.pose.bones if p.name.endswith('Hips')][0]
    def hp(fr):
        sc.frame_set(fr); return (arm.matrix_world@pb.head).copy()
    a,b=hp(s),hp(e)
    print('TRAVEL',f.split('/')[-1],e-s+1,'frames',[round(x,3) for x in (b-a)])
