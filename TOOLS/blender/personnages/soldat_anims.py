import bpy,sys,math
from mathutils import Vector,Matrix,Euler,Quaternion
src,out=sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=src)
arm=bpy.data.objects['Squelette'];gun=bpy.data.objects['Fusil'];body=bpy.data.objects['Humain']
sc=bpy.context.scene;sc.render.fps=30
# --- os de l'arme ---
bpy.context.view_layer.objects.active=arm;bpy.ops.object.mode_set(mode='EDIT')
eb=arm.data.edit_bones;b=eb.new('Arme');b.head=(0,0,0);b.tail=(0,-0.2,0);b.parent=eb['Root'];b.use_deform=False
bpy.ops.object.mode_set(mode='OBJECT')
gun.parent=arm;gun.parent_type='BONE';gun.parent_bone='Arme'
bpy.context.view_layer.update();gun.matrix_world=Matrix();bpy.context.view_layer.update()
P=arm.pose.bones;B=arm.data.bones
def upd(): bpy.context.view_layer.update()
REST={n:(B[n].matrix_local.copy()) for n in B.keys()}
HIP0=REST['Hips'].to_translation()
def V(*a): return Vector(a)
def rot_about(name,q,pivot=None):
    pb=P[name];upd();M=pb.matrix.copy();h=pivot if pivot is not None else M.to_translation()
    pb.matrix=Matrix.Translation(h)@q.to_matrix().to_4x4()@Matrix.Translation(-h)@M;upd()
def rot(name,axis,deg):
    if abs(deg)>1e-6: rot_about(name,Quaternion(Vector(axis).normalized(),math.radians(deg)))
def aim(name,target):
    pb=P[name];upd();h=pb.head.copy();cur=(pb.tail-pb.head);des=(Vector(target)-h)
    if des.length<1e-6: return
    rot_about(name,cur.rotation_difference(des))
def orient(name,d,palm,palm_local):
    pb=P[name];upd();h=pb.matrix.to_translation()
    y=Vector(d).normalized();p=(Vector(palm)-y*Vector(palm).dot(y)).normalized();z=y.cross(p)
    yl=Vector((0,1,0));pl=(palm_local-yl*palm_local.dot(yl)).normalized();zl=yl.cross(pl)
    Bw=Matrix((y,p,z)).transposed();Al=Matrix((yl,pl,zl)).transposed()
    R=Bw@Al.transposed();pb.matrix=Matrix.Translation(h)@R.to_4x4();upd()
def rot_local(name,deg,axis=(1,0,0)):
    pb=P[name];upd();ax=(pb.matrix.to_3x3()@Vector(axis)).normalized();rot(name,ax,deg)
def two_bone(up,lo,target,pole):
    upd();S=P[up].head.copy();l1=B[up].length;l2=B[lo].length;T=Vector(target)
    d=min((T-S).length,l1+l2-1e-4);d=max(d,abs(l1-l2)+1e-3);u=(T-S).normalized()
    a=(l1*l1-l2*l2+d*d)/(2*d);h=math.sqrt(max(l1*l1-a*a,0))
    pv=(Vector(pole)-S);pv=(pv-u*pv.dot(u)).normalized()
    E=S+u*a+pv*h;aim(up,E);aim(lo,S+u*d)
# paume au repos (bras en A, paumes vers le corps)
PALM_L=REST['LeftHand'].to_3x3().inverted()@V(-1,0,0)
PALM_R=REST['RightHand'].to_3x3().inverted()@V(1,0,0)
FOOT_VEC={s:(REST[s+'Toes'].to_translation()-REST[s+'Foot'].to_translation()) for s in ('Left','Right')}
ANK0={s:REST[s+'Foot'].to_translation() for s in ('Left','Right')}
# prises sur le fusil (repère du fusil: crosse à l'origine, canon vers -Y, haut +Z)
import os as _os
exec(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'grips.py')).read())
def fingers(side,amt,trigger=False):
    k=1 if side=='Left' else -1
    for f in ['Index','Middle','Ring','Little']:
        a=amt*(0.25 if (trigger and f=='Index') else 1.0)
        for seg,d in [('Proximal',75),('Intermediate',85),('Distal',55)]: rot_local(side+f+seg,-d*a*k)
    rot_local(side+'ThumbProximal',-22*amt*k);rot_local(side+'ThumbDistal',-25*amt*k)
import json as _json
GRIPF={k:Matrix(v) for k,v in _json.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'doigts_mixamo.json'))).items()} if _os.path.exists(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'doigts_mixamo.json')) else {}
def reset():
    for pb in P: pb.rotation_mode='QUATERNION';pb.matrix_basis=Matrix()
    upd()
def eul(r): return Euler((math.radians(r[0]),math.radians(r[1]),math.radians(r[2])),'ZXY').to_matrix()
def pose(hips=(0,0,0),hrot=(0,0,0),spine=(0,0,0),head=(0,0,0),feet=None,legsfk=None,
         gun=None,gunR=False,hands=('gun','gun'),armsfk=None,fing=None,crouch_pole=1.0):
    reset()
    R=eul(hrot);pos=HIP0+Vector(hips)
    BF=Matrix.Translation(pos)@R.to_4x4()@Matrix.Translation(-HIP0)   # repère du corps
    P['Hips'].matrix=Matrix.Translation(pos)@(R@REST['Hips'].to_3x3()).to_4x4();upd()
    X=R@V(1,0,0);Y=R@V(0,1,0);Z=R@V(0,0,1)
    b,t,s=spine
    for n,f in [('Spine',0.4),('Chest',0.35),('UpperChest',0.25)]:
        rot(n,X,b*f);rot(n,Z,t*f);rot(n,Y,s*f)
    rot('Neck',X,head[0]*0.4);rot('Head',X,head[0]*0.6);rot('Neck',Z,head[1]*0.4);rot('Head',Z,head[1]*0.6);rot('Head',Y,head[2])
    # jambes
    for side,k in (('Left',1),('Right',-1)):
        if feet and side in feet:
            fx,fy,fz,pitch,yaw=feet[side]
            A=V(fx,fy,fz)
            pole=A+V(k*0.05,-0.5,0.35)
            two_bone(side+'UpperLeg',side+'LowerLeg',A,pole)
            fv=Quaternion(V(0,0,1),math.radians(yaw))@(Quaternion(V(1,0,0),math.radians(pitch))@FOOT_VEC[side])
            upd();aim(side+'Foot',P[side+'Foot'].head+fv)
        elif legsfk and side in legsfk:
            th,kn,fo=legsfk[side]
            rot(side+'UpperLeg',X,-th);rot(side+'LowerLeg',X,kn);rot(side+'Foot',X,fo)
    # arme
    G=None
    if gun is not None:
        gp,gr=gun[0],gun[1];L=Matrix.Translation(gp)@eul(gr).to_4x4();G=L if (len(gun)>2 and gun[2]=='world') else BF@L
    if G is not None and hands[1]=='gun':
        upd();S=P['LeftUpperArm'].head;reach=(B['LeftUpperArm'].length+B['LeftLowerArm'].length)*0.96
        for _ in range(12):
            exc=(G@GRIP_L['pos']-S).length-reach
            if exc<=0.002: break
            back=(G.to_3x3()@V(0,1,0)).normalized()   # vers la crosse
            G=Matrix.Translation(back*min(exc,0.04)+V(0,0,0.01))@G
    for side,k,grip,palm_l in (('Right',-1,GRIP_R,PALM_R),('Left',1,GRIP_L,PALM_L)):
        mode=hands[0] if side=='Right' else hands[1]
        upd()
        if mode=='gun' and G is not None:
            W=G@grip['pos'];d=G.to_3x3()@grip['d'];palm=G.to_3x3()@grip['palm']
            sh=P[side+'UpperArm'].head
            pole=sh+X*(k*0.35)+Y*0.35+Z*(-0.45)
            two_bone(side+'UpperArm',side+'LowerArm',W,pole)
            orient(side+'Hand',d,palm,palm_l)
        elif isinstance(mode,tuple):   # cible de main dans le repère du corps : (point, pole, dir, paume)
            pt,pl,dd,pa=mode;W=BF@Vector(pt)
            two_bone(side+'UpperArm',side+'LowerArm',W,BF@Vector(pl))
            if dd is not None: orient(side+'Hand',R@Vector(dd),R@Vector(pa),palm_l)
        elif armsfk and side in armsfk:
            down,fwd,inw,elb=armsfk[side]
            rot(side+'UpperArm',Y,k*down);rot(side+'UpperArm',X,-fwd);rot(side+'UpperArm',Z,-k*inw);rot(side+'LowerArm',X,-elb)
    fg=fing or {}
    for side,hm in (('Right',hands[0]),('Left',hands[1])):
        if hm=='gun' and G is not None and GRIPF and side not in fg:
            upd();Hm=P[side+'Hand'].matrix.copy()
            for fb in [n for n in GRIPF if n.startswith(side)]:
                P[fb].matrix=Hm@GRIPF[fb];upd()
        else:
            fingers(side,fg.get(side,0.3))
    if gunR:  # l'arme suit la main droite
        upd();H=P['RightHand'].matrix
        # matrice de prise : repère main -> repère fusil
        y=GRIP_R['d'].normalized();p=(GRIP_R['palm']-y*GRIP_R['palm'].dot(y)).normalized();z=y.cross(p)
        Bg=Matrix((y,p,z)).transposed();yl=V(0,1,0);pl=(PALM_R-yl*PALM_R.dot(yl)).normalized();zl=yl.cross(pl);Al=Matrix((yl,pl,zl)).transposed()
        Rh_in_g=Bg@Al.transposed();Mh_in_g=Matrix.Translation(GRIP_R['pos'])@Rh_in_g.to_4x4()
        G=H@Mh_in_g.inverted()
    if G is None: G=Matrix.Translation((0,0,-5))   # rangée hors champ
    P['Arme'].matrix=G@REST['Arme'];upd()
def snapshot(): return {pb.name:(pb.rotation_quaternion.copy(),pb.location.copy()) for pb in P}
TRACKS=[]
def make(name,keys):
    arm.animation_data_create();ad=arm.animation_data;ad.action=None
    for t in ad.nla_tracks: t.mute=True
    snaps=[]
    for f,kw in keys: pose(**kw);snaps.append((f,snapshot()))
    act=bpy.data.actions.new(name);act.use_fake_user=True;ad.action=act;prev={}
    for f,sn in snaps:
        for pb in P:
            q,l=sn[pb.name];q=q.copy()
            if pb.name in prev and prev[pb.name].dot(q)<0:q.negate()
            prev[pb.name]=q;pb.rotation_quaternion=q;pb.location=l
            pb.keyframe_insert('rotation_quaternion',frame=f);pb.keyframe_insert('location',frame=f)
    tr=ad.nla_tracks.new();tr.name=name;tr.strips.new(name,1,act);ad.action=None;TRACKS.append(name)
    print('ANIM',name,f)
exec(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'soldat_poses.py')).read())
for t in arm.animation_data.nla_tracks: t.mute=False
reset()
bpy.ops.wm.save_as_mainfile(filepath=out+'.blend')
print('DONE')
