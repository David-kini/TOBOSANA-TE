# Animations « arme tenue à deux mains » construites sur les anciennes anims du soldat (Walk, Run, Jump, ProneIdle, ProneCrawl) :
# corps de l'anim source, fusil fixé au torse (crosse au creux de l'épaule), mains posées par IK sur poignée et garde-main.
# usage : python porte_arme.py NOM sortie.json
import sys, json, math; sys.path.insert(0,'/tmp/w/s')
import bpy
from mathutils import Vector, Matrix, Quaternion
import soldat_setup as ss
import pose_lib as pl
from pose_lib import *
CFG={
 'debout_marche': dict(src='Walk',  pitch=-6,  yaw=0, twist=-38, lgrip=0.23,  pocket=(-0.13,-0.085,1.35), lpole=(0.4,-0.2,-0.6), rpole=(-0.5,0.3,-0.4)),
 'debout_course': dict(src='Run',   pitch=-38, yaw=22, twist=-30, lgrip=0.22, pocket=(-0.12,-0.09,1.335),  lpole=(0.4,-0.1,-0.7), rpole=(-0.5,0.4,-0.5)),
 'debout_saut':   dict(src='Jump',  pitch=-38, yaw=22, twist=-30, lgrip=0.22, pocket=(-0.12,-0.09,1.335),  lpole=(0.4,-0.1,-0.7), rpole=(-0.5,0.4,-0.5)),
 'couche_arme':   dict(src='ProneIdle', pitch=2, yaw=0, lgrip=0.2, pocket=(-0.13,-0.085,1.35), lpole=(0.3,0.0,-1.0), rpole=(-0.4,0.0,-1.0), prone=True),
 'couche_rampe':  dict(src='ProneCrawl', sling=True, pitch=-4, yaw=8, lgrip=0.2, pocket=(-0.125,-0.085,1.34), lpole=(0.3,0.0,-1.0), rpole=(-0.4,0.0,-1.0), prone=True, crawl=True),
}
name,outp=sys.argv[-2],sys.argv[-1]; C=CFG[name]
arm,fus,L=ss.load_soldat(rename=False)
ad=arm.animation_data; act=bpy.data.actions[C['src']]
f0,f1=act.frame_range; n=int(round(f1-f0)); sc=bpy.context.scene
samples=[]
for k in range(n):
    ad.action=act; f=f0+k; sc.frame_set(int(f),subframe=f-int(f))
    samples.append({pb.name:(pb.location.copy(),pb.rotation_quaternion.copy()) for pb in arm.pose.bones})
ad.action=None
for b in arm.data.bones:
    if b.name in ss.MAP: b.name=ss.MAP[b.name]
ss.configure()
ak=load_ak()
def fwd_dir(fr):
    # direction avant du personnage : axe -Y du bassin projeté à l'horizontale (suit les rotations de l'anim)
    h=M(arm,'Hips').to_3x3(); rest=arm.data.bones['Hips'].matrix_local.to_3x3()
    d=(h@rest.inverted())@Vector((0,-1,0))
    if C.get('prone'):
        d.z=0
    else: d.z=0
    return d.normalized() if d.length>1e-3 else Vector((0,-1,0))
rec={}
for k,smp in enumerate(samples):
    t=k/n
    for pb in arm.pose.bones:
        on=ss.INV.get(pb.name,pb.name)
        if on in smp: pb.location,pb.rotation_quaternion=smp[on]
    upd()
    fw=fwd_dir(t) if not C.get('prone') else Vector((0,-1,0))
    tw=C.get('twist',0)
    if tw:
        for b_,w_ in (('Spine1',0.5),('Spine2',0.5)): rot_world(arm,b_,(0,0,1),tw*w_)
        for b_,w_ in (('Neck',0.5),('Head',0.5)): rot_world(arm,b_,(0,0,1),-tw*w_)
    yaw=C['yaw']; pitch=C['pitch']
    if C.get('crawl'):
        pitch+=4*math.sin(2*math.pi*t)
    rest_s2=arm.data.bones['Spine2'].matrix_local; s2=M(arm,'Spine2')
    if C.get('sling'):
        K=s2@rest_s2.inverted()
        fwr=Vector((0.55,0.0,0.84)).normalized(); upr=Vector((-0.84,0.0,0.55))     # canon vers le haut et la gauche, dessus du fusil vers l'arrière
        R0=frame_from(fwr,upr); Rg=K.to_3x3()@R0
        origin=K@Vector(C.get('back',(0.0,0.235,1.20)))-Rg@Vector((0,0.12,0))
        W=Rg.to_4x4(); W.translation=origin; ak.matrix_world=W
        ss.place_arme(arm,ak,L)
        for pb in arm.pose.bones:
            q=Quaternion(pb.rotation_quaternion); q.normalize()
            key=ss.INV.get(pb.name,pb.name)
            if rec.get(key) and Quaternion(rec[key][-1][1]).dot(q)<0: q.negate()
            loc=list(pb.location) if pb.name in ('Hips','Arme') else [0,0,0]
            rec.setdefault(key,[]).append((loc,list(q)))
        continue
    pocket=(s2@rest_s2.inverted())@Vector(C['pocket'])
    side=fw.cross(Vector((0,0,1))).normalized()   # droite du personnage
    f=Matrix.Rotation(math.radians(yaw),3,Vector((0,0,1)))@fw
    f=Matrix.Rotation(math.radians(pitch),3,f.cross(Vector((0,0,1))).normalized())@f
    Rg=frame_from(f,Vector((0,0,1)))
    butt=Vector((0,-0.265,0.04))
    origin=pocket-Rg@butt
    W=Rg.to_4x4(); W.translation=origin; ak.matrix_world=W
    Xg,Yg,Zg=Rg.col[0],Rg.col[1],Rg.col[2]
    grip=origin+Rg@Vector((0,-0.005,-0.005))
    fr_d=(Yg*0.94-Zg*0.34).normalized(); palm_r=-Xg
    wr=grip-fr_d*0.075+Xg*0.032+Zg*0.01
    err_r=two_bone(arm,'RightArm','RightForeArm',wr,head(arm,'RightArm')+Vector(C['rpole']))
    set_rot(arm,'RightHand',hand_rot(arm,'RightHand',fr_d,palm_r))
    hg=origin+Rg@Vector((0.0,C.get('lgrip',0.27),0.065))
    palm_l=(Zg*0.85+Xg*0.5).normalized(); fl=(Yg*0.45+Xg*0.85-Zg*0.3)
    wl=hg-fl.normalized()*0.07-palm_l*0.028
    err_l=two_bone(arm,'LeftArm','LeftForeArm',wl,head(arm,'LeftArm')+Vector(C['lpole']))
    set_rot(arm,'LeftHand',hand_rot(arm,'LeftHand',fl,palm_l))
    for side_,ang in (('Right',(55,70,50)),('Left',(45,55,45))):
        for fn in ('Index','Middle','Ring','Pinky'):
            for i in (1,2,3):
                b=f'{side_}Hand{fn}{i}'; arm.pose.bones[b].rotation_quaternion=(1,0,0,0)
            upd()
            a=ang if not (side_=='Right' and fn=='Index') else (20,45,30)
            curl_finger(arm,side_+'Hand',[f'{side_}Hand{fn}{i}' for i in (1,2,3)],a)
        for i in (1,2,3): arm.pose.bones[f'{side_}HandThumb{i}'].rotation_quaternion=(1,0,0,0)
        upd()
        curl_finger(arm,side_+'Hand',[f'{side_}HandThumb{i}' for i in (1,2,3)],(15,25,20))
    ss.place_arme(arm,ak,L)
    if k%max(1,n//4)==0: print('F',k,'err',round(err_r,3),round(err_l,3),'pocket',tuple(round(c,2) for c in pocket),'epaule',tuple(round(c,2) for c in head(arm,'RightArm')),'hips',tuple(round(c,2) for c in head(arm,'Hips')),'fw',tuple(round(c,2) for c in fw),flush=True)
    for pb in arm.pose.bones:
        q=Quaternion(pb.rotation_quaternion); q.normalize()
        key=ss.INV.get(pb.name,pb.name)
        if rec.get(key) and Quaternion(rec[key][-1][1]).dot(q)<0: q.negate()
        loc=list(pb.location) if pb.name in ('Hips','Arme') else [0,0,0]
        rec.setdefault(key,[]).append((loc,list(q)))
# boucle : 1re image répétée à la fin
for kk in rec: rec[kk].append(rec[kk][0])
json.dump({'rec':rec},open(outp,'w')); print('REC',name,n,flush=True)
