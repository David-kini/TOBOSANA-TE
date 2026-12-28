"""v9 : cou/tête. Les captures CMU recibles donnaient jusqu'à 65-80° de flexion de la tête SUR le cou
(bas du visage écrasé dans le cou). On garde l'orientation de la tête par rapport à la poitrine
(plafonnée à CAP°) et on la répartit : 60 % sur le cou, le reste sur la tête."""
import bpy, math
from mathutils import Matrix, Quaternion
CAP=50.0; NECKSHARE=0.6
def _sl(q,t): return Quaternion().slerp(q,t)
def fix(arm,acts,cap=CAP,share=NECKSHARE):
    P=arm.pose.bones; B=arm.data.bones
    Rc=B['UpperChest'].matrix_local.to_3x3(); Rn=B['Neck'].matrix_local.to_3x3(); Rh=B['Head'].matrix_local.to_3x3()
    mods=[]
    for o in bpy.data.objects:
        for m in getattr(o,'modifiers',[]):
            if m.type=='ARMATURE' and m.show_viewport: m.show_viewport=False; mods.append(m)
    for pb in (P['Neck'],P['Head']): pb.rotation_mode='QUATERNION'
    ad=arm.animation_data_create(); old=ad.action; maxb=maxa=0
    for act in acts:
        ad.action=act
        try: ad.action_slot=act.slots[0]
        except Exception: pass
        f0,f1=map(int,act.frame_range); new=[]
        for f in range(f0,f1+1):
            bpy.context.scene.frame_set(f)
            C=P['UpperChest'].matrix.to_3x3()@Rc.inverted()
            D=(C.inverted()@(P['Head'].matrix.to_3x3()@Rh.inverted())).to_quaternion()
            th=math.degrees(D.angle); maxb=max(maxb,th)
            Dh=_sl(D,min(1.0,cap/th)) if th>cap else D
            Dn=_sl(Dh,share)
            Nn=(C@Dn.to_matrix()@Rn); Nh=(C@Dh.to_matrix()@Rh)
            new.append((f,Nn,Nh)); maxa=max(maxa,math.degrees(Dh.angle))
        for f,Nn,Nh in new:
            bpy.context.scene.frame_set(f)
            for nm,M3 in (('Neck',Nn),('Head',Nh)):
                pb=P[nm]; M=M3.to_4x4(); M.translation=pb.matrix.translation; pb.matrix=M
                bpy.context.view_layer.update(); pb.keyframe_insert('rotation_quaternion',frame=f)
    ad.action=old
    for m in mods: m.show_viewport=True
    print('TETE/COU corrigés : max avant %.0f°, après %.0f°'%(maxb,maxa))
