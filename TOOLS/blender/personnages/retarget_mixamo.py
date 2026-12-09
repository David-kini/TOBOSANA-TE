import bpy,sys,math,os
from mathutils import Matrix,Vector,Quaternion
args=sys.argv[sys.argv.index('--')+1:]
src_blend,out_blend=args[0],args[1];jobs=[a.split('|') for a in args[2:]]   # fichier.fbx|NomAnim|inplace(0/1)
bpy.ops.wm.open_mainfile(filepath=src_blend)
tgt=bpy.data.objects['Squelette'];TP=tgt.pose.bones;TB=tgt.data.bones
M={'Hips':'Hips','Spine':'Spine','Spine1':'Chest','Spine2':'UpperChest','Neck':'Neck','Head':'Head'}
for s in ('Left','Right'):
    M.update({s+'Shoulder':s+'Shoulder',s+'Arm':s+'UpperArm',s+'ForeArm':s+'LowerArm',s+'Hand':s+'Hand',
              s+'UpLeg':s+'UpperLeg',s+'Leg':s+'LowerLeg',s+'Foot':s+'Foot',s+'ToeBase':s+'Toes',
              s+'HandThumb1':s+'ThumbMetacarpal',s+'HandThumb2':s+'ThumbProximal',s+'HandThumb3':s+'ThumbDistal'})
    for mf,tf in (('Index','Index'),('Middle','Middle'),('Ring','Ring'),('Pinky','Little')):
        for i,seg in ((1,'Proximal'),(2,'Intermediate'),(3,'Distal')): M[f'{s}Hand{mf}{i}']=s+tf+seg
order=[b.name for b in TB]  # parents avant enfants
REST={n:TB[n].matrix_local.copy() for n in order}
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'grips.py')).read())
def gun_from_hands(Mt):
    R=Mt['RightHand'];L=Mt['LeftHand']
    def palm(m,side):
        d=(m.to_3x3()@Vector((0,1,0))).normalized();return m.to_translation()+d*0.07
    pr=palm(R,'R');pl=palm(L,'L');f=(pl-pr).normalized()   # vers la bouche du canon
    y=-f;up=Vector((0,0,1));x=y.cross(up).normalized();z=x.cross(y).normalized()
    # repère du fusil : -Y = canon, +Z = haut  => colonnes (x, y, z)
    Rg=Matrix((x,y,z)).transposed()
    t=R.to_translation()-Rg@GRIP_R['pos']
    return Matrix.Translation(t)@Rg.to_4x4()
PALM={'Left':REST['LeftHand'].to_3x3().inverted()@Vector((-1,0,0)),'Right':REST['RightHand'].to_3x3().inverted()@Vector((1,0,0))}
FING={s:[n for n in order if n.startswith(s) and any(k in n for k in ('Thumb','Index','Middle','Ring','Little'))] for s in ('Left','Right')}
def hand_rot(d,palm,palm_l):
    y=d.normalized();p=(palm-y*palm.dot(y)).normalized();z=y.cross(p)
    yl=Vector((0,1,0));pl=(palm_l-yl*palm_l.dot(yl)).normalized();zl=yl.cross(pl)
    return Matrix((y,p,z)).transposed()@Matrix((yl,pl,zl))
def fix_arm(Mt,side,W,Rh):
    ua,la,ha=side+'UpperArm',side+'LowerArm',side+'Hand'
    S=Mt[ua].to_translation();E0=Mt[la].to_translation();H0=Mt[ha].to_translation()
    l1=TB[ua].length;l2=TB[la].length
    d=min((W-S).length,l1+l2-1e-4);u=(W-S).normalized()
    a=(l1*l1-l2*l2+d*d)/(2*d);h=math.sqrt(max(l1*l1-a*a,0))
    pv=(E0-S);pv=(pv-u*pv.dot(u));pv=pv.normalized() if pv.length>1e-5 else Vector((0,0,-1))
    E=S+u*a+pv*h
    q1=(E0-S).rotation_difference(E-S);Mt[ua]=Matrix.Translation(S)@(q1.to_matrix()@Mt[ua].to_3x3()).to_4x4()
    dl=q1@(H0-E0);Hn=S+u*d;q2=dl.rotation_difference(Hn-E)
    Mt[la]=Matrix.Translation(E)@((q2@q1).to_matrix()@Mt[la].to_3x3()).to_4x4()
    old=Mt[ha].copy();new=Matrix.Translation(Hn)@Rh.to_4x4();Mt[ha]=new
    D=new@old.inverted()
    for f in FING[side]: Mt[f]=D@Mt[f]
def fix_arms(Mt,G):
    R3=G.to_3x3()
    for side,gr in (('Right',GRIP_R),('Left',GRIP_L)):
        fix_arm(Mt,side,G@gr['pos'],hand_rot(R3@gr['d'],R3@gr['palm'],PALM[side]))
for fbx,name,inplace in jobs:
    before=set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=fbx,automatic_bone_orientation=False)
    new=[o for o in bpy.data.objects if o not in before];src=[o for o in new if o.type=='ARMATURE'][0]
    SP=src.pose.bones;SB=src.data.bones;sw=src.matrix_world.copy()
    act=src.animation_data.action;f0,f1=[int(x) for x in act.frame_range]
    s_hips_rest=(sw@SB['mixamorig:Hips'].head_local)
    ratio=REST['Hips'].to_translation().z/s_hips_rest.z
    # l'avant du personnage source : -Y attendu ; vérification
    lh=(sw@SB['mixamorig:LeftHand'].head_local).x
    print('SRC',name,f0,f1,'ratio',round(ratio,3),'main gauche x',round(lh,3))
    srest={}
    for sn in M: srest[sn]=(sw@SB['mixamorig:'+sn].matrix_local).to_quaternion()
    frames=[];sc=bpy.context.scene;rel=None
    for f in range(f0,f1+1):
        sc.frame_set(f)
        Mt={}
        for tn in order:
            if tn in ('Root','Arme'):continue
            sn=[k for k,v in M.items() if v==tn]
            par=TB[tn].parent.name if TB[tn].parent else None
            # position de la tête de l'os = parent posé * décalage au repos
            if par in Mt: head=(Mt[par]@REST[par].inverted()@REST[tn]).to_translation()
            else: head=REST[tn].to_translation()
            if sn:
                sn=sn[0];q=(sw@SP['mixamorig:'+sn].matrix).to_quaternion()
                D=q@srest[sn].inverted();rot=(D@REST[tn].to_quaternion()).to_matrix()
            else:
                rot=(Mt[par].to_3x3()@REST[par].to_3x3().inverted()@REST[tn].to_3x3()) if par in Mt else REST[tn].to_3x3()
            if tn=='Hips':
                hp=(sw@SP['mixamorig:Hips'].head)
                d=(hp-s_hips_rest)*ratio
                if inplace=='1': d.x=0;d.y=0
                head=REST['Hips'].to_translation()+d
            Mt[tn]=Matrix.Translation(head)@rot.to_4x4()
        dist=(Mt['RightHand'].to_translation()-Mt['LeftHand'].to_translation()).length
        if dist<0.55:
            G=gun_from_hands(Mt);fix_arms(Mt,G);rel=Mt['RightHand'].inverted()@G
        else:
            G=Mt['RightHand']@rel
        Mt['Arme']=G@REST['Arme']
        frames.append((f-f0+1,Mt))
        if os.environ.get('DUMP_FINGERS') and f==f0+60 and name=='Idle':
            import json
            dd={}
            for s in ('Left','Right'):
                Hm=Mt[s+'Hand']
                for fb in FING[s]: dd[fb]=[list(row) for row in (Hm.inverted()@Mt[fb])]
            json.dump(dd,open(os.environ['DUMP_FINGERS'],'w'));print('FINGERS DUMPED')
    # conversion en matrix_basis + images clés
    tgt.animation_data_create();ad=tgt.animation_data
    for t in list(ad.nla_tracks):
        if t.name==name: ad.nla_tracks.remove(t)
    if name in bpy.data.actions: bpy.data.actions[name].name=name+'_procedural'
    newact=bpy.data.actions.new(name);newact.use_fake_user=True;ad.action=newact
    prev={}
    for fr,Mt in frames:
        for tn in order:
            pb=TP[tn]
            if tn=='Root':
                pb.matrix_basis=Matrix()
            else:
                par=TB[tn].parent.name if TB[tn].parent else None
                PM=Mt.get(par,REST.get(par)) if par else None
                Mb=Mt[tn]
                basis=(REST[tn].inverted()@Mb) if par is None else ((PM@REST[par].inverted()@REST[tn]).inverted()@Mb)
                pb.matrix_basis=basis
            q=pb.rotation_quaternion.copy()
            if tn in prev and prev[tn].dot(q)<0:q.negate();pb.rotation_quaternion=q
            prev[tn]=q
            if tn not in ('Hips','Arme'): pb.location=(0,0,0)
            pb.keyframe_insert('rotation_quaternion',frame=fr);pb.keyframe_insert('location',frame=fr)
    tr=ad.nla_tracks.new();tr.name=name;tr.strips.new(name,1,newact);ad.action=None
    for o in new: bpy.data.objects.remove(o,do_unlink=True)
    print('RETARGET',name,len(frames))
bpy.ops.wm.save_as_mainfile(filepath=out_blend)
print('DONE')
