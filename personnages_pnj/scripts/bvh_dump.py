import bpy, sys, numpy as np, glob, os
files=[f for f in sorted(glob.glob('/home/user/una-dinosauria/cmu-mocap/data/*/*.bvh')) if not os.path.exists('/tmp/mocap/dump/'+os.path.basename(f)[:-4]+'.npz')]
J=['Hips','LeftUpLeg','LeftLeg','LeftFoot','LeftToeBase','RightUpLeg','RightLeg','RightFoot','RightToeBase','Spine','Spine1','Neck','Head','LeftArm','LeftForeArm','LeftHand','RightArm','RightForeArm','RightHand']
for f in files:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_anim.bvh(filepath=f,update_scene_fps=False,update_scene_duration=True,global_scale=1.0)
    a=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
    act=a.animation_data.action; f0,f1=map(int,act.frame_range)
    P=[];fr=[]
    for t in range(f0,f1+1,6):
        bpy.context.scene.frame_set(t)
        P.append([(a.matrix_world@a.pose.bones[j].head)[:] for j in J]); fr.append(t)
    np.savez('/tmp/mocap/dump/'+os.path.basename(f)[:-4]+'.npz',P=np.array(P),fr=np.array(fr),scale=a.dimensions[:])
    print('OK',os.path.basename(f),f0,f1,np.array(P)[0,:,2].max())
