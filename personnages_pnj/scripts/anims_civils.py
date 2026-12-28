# Animations civiles faites par script à partir des animations du soldat (jambes/bassin) + bras civils
import bpy, math
from mathutils import Matrix, Vector, Quaternion
SOLDAT='/mnt/project-files/modeles_3d/soldat_complet_anims_armees/soldat_complet_anims_armees.glb'
ARMB=['Shoulder','UpperArm','LowerArm','Hand']+[f+x for f in ('Thumb','Index','Middle','Ring','Little') for x in ('Metacarpal','Proximal','Intermediate','Distal')]
def upd(): bpy.context.view_layer.update()
def rot_world(arm,name,axis,deg):
    pb=arm.pose.bones[name]; upd(); M=pb.matrix.copy(); h=M.to_translation()
    pb.matrix=Matrix.Translation(h)@Matrix.Rotation(math.radians(deg),4,Vector(axis))@Matrix.Translation(-h)@M; upd()
def make(arm,H,soldier_actions=False):
    before=set(bpy.data.objects); acts_before=set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=SOLDAT)
    for o in set(bpy.data.objects)-before: bpy.data.objects.remove(o,do_unlink=True)
    SA={a.name:a for a in set(bpy.data.actions)-acts_before}
    ad=arm.animation_data_create(); sc=bpy.context.scene
    for pb in arm.pose.bones: pb.rotation_mode='QUATERNION'
    k=H/1.80
    # angle de descente des bras depuis la pose A
    rest={}
    for s,sg in (('Left',1),('Right',-1)):
        b=arm.data.bones[s+'UpperArm']; d=(b.tail_local-b.head_local).normalized()
        rest[s]=math.degrees(math.acos(max(-1,min(1,-d.z))))   # angle avec la verticale vers le bas
    def foot_y(s):
        upd(); return (arm.matrix_world@arm.pose.bones[s+'Foot'].head).y
    def bake(newname,src,swing=0.0,elbow=12,arms_down=True,frames=None,keep_arms=False):
        act=SA[src]; ad.action=act
        try: ad.action_slot=act.slots[0]
        except Exception: pass
        f0,f1=[int(x) for x in act.frame_range]
        rec=[]
        for f in range(f0,f1+1):
            sc.frame_set(f); upd()
            rec.append(({pb.name:pb.matrix_basis.copy() for pb in arm.pose.bones},foot_y('Left')-foot_y('Right')))
        amp=max(abs(r[1]) for r in rec) or 1
        ad.action=None
        new=bpy.data.actions.new(newname); ad.action=new
        for i,(bases,dy) in enumerate(rec):
            f=f0+i
            for n,M in bases.items():
                pb=arm.pose.bones[n]; pb.matrix_basis=M
            arm.pose.bones['Hips'].location=bases['Hips'].to_translation()*k
            upd()
            if not keep_arms:
                for s,sg in (('Left',1),('Right',-1)):
                    for b in ARMB:
                        if s+b in arm.pose.bones: arm.pose.bones[s+b].matrix_basis=Matrix()
                    upd()
                    ph=dy/amp*(1 if s=='Left' else -1)   # >0 : pied gauche en arrière -> bras gauche en avant
                    rot_world(arm,s+'UpperArm',(0,1,0),sg*(rest[s]-9))
                    rot_world(arm,s+'UpperArm',(1,0,0),swing*ph)
                    pb=arm.pose.bones[s+'LowerArm']; upd()
                    rot_world(arm,s+'LowerArm',(arm.pose.bones[s+'LowerArm'].matrix.to_3x3()@Vector((1,0,0))).normalized(),-(elbow+max(0,swing*ph)*0.6))
                    for fi in ('Index','Middle','Ring','Little'):
                        for seg,a in (('Proximal',18),('Intermediate',22),('Distal',12)):
                            q=Quaternion((1,0,0),math.radians(a)); arm.pose.bones[s+fi+seg].rotation_quaternion=q
            upd()
            for pb in arm.pose.bones:
                pb.keyframe_insert('rotation_quaternion',frame=f,group=pb.name)
            arm.pose.bones['Hips'].keyframe_insert('location',frame=f,group='Hips')
        try: new.use_fake_user=True
        except Exception: pass
        return new
    out=[]
    out.append(bake('Attente','Idle',swing=0,elbow=10))
    out.append(bake('Marche','Walk',swing=-32,elbow=16))
    out.append(bake('Course','Run',swing=-40,elbow=60))
    out.append(bake('Abri','Hide',keep_arms=True))
    out.append(bake('Touche','HitReaction',keep_arms=True))
    if soldier_actions:
        for n in ('Idle','Walk','Run','CrouchIdle','CrouchWalk','WeaponRest','CinematicAim'):
            out.append(bake('Soldat_'+n,n,keep_arms=True))
    ad.action=None
    for a in SA.values(): bpy.data.actions.remove(a)
    for pb in arm.pose.bones: pb.matrix_basis=Matrix()
    return out
