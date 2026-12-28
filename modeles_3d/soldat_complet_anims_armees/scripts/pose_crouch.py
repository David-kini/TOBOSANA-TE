import sys; sys.path.insert(0,'/tmp/w/s')
from pose_lib import *
P=dict(drop=0.47, back=0.05, hip_yaw=-30, spine_yaw=-12, lean1=10, lean2=6, head_yaw=30, head_pitch=6,
       pitch=-10, pocket=(-0.135,-0.115,0.455),
       lfoot=(0.17,-0.33,-0.806), rfoot=(-0.21,0.36,-0.74), rknee_pole=(-0.2,-0.6,-1.4), lknee_pole=(0.35,-1.0,0.0))

P_ORIG=dict(P)
def pose(arm, ak, t=0.0, P=P, roff=None, lh=None, aimv=0.0, recoil=0.0):
    for pb in arm.pose.bones: pb.location=(0,0,0); pb.rotation_quaternion=(1,0,0,0)
    upd()
    br=math.sin(2*math.pi*t)
    # bassin
    translate(arm,'Hips',(0,P['back'],-P['drop']+0.004*br+P.get('bob',0)))
    rot_world(arm,'Hips',(0,0,1),P['hip_yaw'])
    rot_world(arm,'Hips',(1,0,0),4)
    rot_world(arm,'Spine',(1,0,0),P['lean1']*0.5)
    rot_world(arm,'Spine1',(0,0,1),P['spine_yaw']); rot_world(arm,'Spine1',(1,0,0),P['lean1']*0.5)
    rot_world(arm,'Spine2',(1,0,0),P['lean2']+0.8*br-2.5*recoil)
    rot_world(arm,'Neck',(0,0,1),P['head_yaw']*0.5); rot_world(arm,'Head',(0,0,1),P['head_yaw']*0.5)
    rot_world(arm,'Head',(1,0,0),P['head_pitch']+10*aimv)
    rot_world(arm,'LeftShoulder',(0,0,1),-14); rot_world(arm,'RightShoulder',(0,0,1),-4)
    # fusil : crosse dans le creux de l'épaule droite (repère du torse), canon vers l'avant
    rest_s2=arm.data.bones['Spine2'].matrix_local; s2=M(arm,'Spine2')
    pocket=(s2@rest_s2.inverted())@(Vector(P['pocket'])+Vector((0.02,0,0.045))*aimv)
    fwd=Matrix.Rotation(D(-(P['pitch']*(1-aimv)+3.5*recoil)),3,Vector((1,0,0)))@Vector((0,-1,0))
    up=Vector((0,0,1))
    Rg=frame_from(fwd,up)       # local Y = canon, Z = haut
    butt=Vector((0,-0.265,0.04)) # crosse dans le repère du fusil
    origin=pocket-Rg@butt+Rg@Vector((0,-0.03*recoil,0))
    if roff is not None:
        Rg=roff[1]@Rg; origin=origin+roff[0]   # rotation autour de la poignée
    W=Rg.to_4x4(); W.translation=origin; ak.matrix_world=W
    Xg,Yg,Zg=Rg.col[0],Rg.col[1],Rg.col[2]
    # jambes
    import pose_lib as _pl; DZ=Vector((0,0,_pl.FOOT_DZ))
    two_bone(arm,'LeftUpLeg','LeftLeg',Vector(P['lfoot'])+DZ,Vector(P['lknee_pole'])+DZ)
    set_rot(arm,'LeftFoot',Matrix.Rotation(D(P.get('lpitch',0)),3,'X')@Matrix.Rotation(D(P.get('lyaw',-10)),3,'Z')@arm.data.bones['LeftFoot'].matrix_local.to_3x3())
    set_rot(arm,'LeftToeBase',arm.data.bones['LeftToeBase'].matrix_local.to_3x3())
    two_bone(arm,'RightUpLeg','RightLeg',Vector(P['rfoot'])+DZ,Vector(P['rknee_pole'])+DZ)
    # pied droit : sur la pointe, orteils à plat
    fr=arm.data.bones['RightFoot'].matrix_local.to_3x3()
    if P.get('rflat'):
        set_rot(arm,'RightFoot',Matrix.Rotation(D(P.get('rpitch',0)),3,'X')@fr)
    else:
        d=Vector((0,-0.25,-1)).normalized()
        q=fr.col[1].normalized().rotation_difference(d); set_rot(arm,'RightFoot',q.to_matrix()@fr)
    set_rot(arm,'RightToeBase',arm.data.bones['RightToeBase'].matrix_local.to_3x3())
    # main droite sur la poignée
    grip=origin+Rg@Vector((0,-0.005,-0.005))
    fr_d=(Yg*0.94-Zg*0.34).normalized()      # perpendiculaire à la poignée inclinée
    palm_r=-Xg
    wr=grip-fr_d*0.075+Xg*0.032+Zg*0.01
    err_r=two_bone(arm,'RightArm','RightForeArm',wr,head(arm,'RightArm')+Vector((-0.5,0.3,-0.4)))
    set_rot(arm,'RightHand',hand_rot(arm,'RightHand',fr_d,palm_r))
    # main gauche sous le garde-main
    hg=origin+Rg@Vector((0.0,0.27,0.065))
    palm_l=(Zg*0.85+Xg*0.5).normalized()
    fl=(Yg*0.45+Xg*0.85-Zg*0.3)
    wl=hg-fl.normalized()*0.07-palm_l*0.028
    Rl=hand_rot(arm,'LeftHand',fl,palm_l)
    if lh is not None:   # main gauche ailleurs (genou) : mélange w
        w,pos,R=lh
        wl=wl.lerp(pos,w); Rl=Rl.to_quaternion().slerp(R.to_quaternion(),w).to_matrix()
    err_l=two_bone(arm,'LeftArm','LeftForeArm',wl,head(arm,'LeftArm')+Vector((0.4,-0.2,-0.6)))
    set_rot(arm,'LeftHand',Rl)
    for side,ang in (('Right',(55,70,50)),('Left',(45,55,45) if lh is None or lh[0]<0.5 else (15,20,15))):
        for f in ('Index','Middle','Ring','Pinky'):
            a=ang if not (side=='Right' and f=='Index') else (20,45,30)  # index droit sur la détente
            curl_finger(arm,side+'Hand',[f'{side}Hand{f}{i}' for i in (1,2,3)],a)
        curl_finger(arm,side+'Hand',[f'{side}HandThumb{i}' for i in (1,2,3)],(15,25,20))
    return dict(err_r=err_r,err_l=err_l,origin=origin,Rg=Rg)

def close(cam,info,out):
    g=info['origin']; R=info['Rg']; X,Y,Z=R.col[0],R.col[1],R.col[2]
    c=g+Y*0.13+Z*0.02
    shoot(cam,f"{out}/gros_droite.png",c+X*0.6,c,45)
    shoot(cam,f"{out}/gros_gauche.png",c-X*0.6+Z*0.05,c,45)
    shoot(cam,f"{out}/gros_dessous.png",c-Z*0.5-X*0.25+Y*0.1,c,45)

if __name__=='__main__':
    out=sys.argv[-1]; os.makedirs(out,exist_ok=True)
    arm,me=load(); ak=load_ak()
    info=pose(arm,ak)
    print("ERR",info['err_r'],info['err_l'])
    for n in ('Hips','RightLeg','RightFoot','RightToeBase','LeftLeg','LeftFoot','RightHand','LeftHand'):
        print("J",n,tuple(round(c,3) for c in head(arm,n)), tuple(round(c,3) for c in tail(arm,n)))
    cam=scene_setup((800,900),20)
    c=Vector((0,-0.1,-0.35))
    views=[('34',(1.4,-2.0,0.1)),('cote_droit',(-2.4,-0.2,-0.2)),('face',(0.1,-2.5,-0.1)),('dos',(0.6,2.4,0.3))]
    for nm,e in views: shoot(cam,f"{out}/{nm}.png",e,c,45)
    close(cam,info,out)

