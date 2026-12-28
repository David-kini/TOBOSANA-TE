# Recalage (retarget) de captures CMU (BVH) sur le squelette 52 os des PNJ MAKILA.
# Méthode : rotations monde relatives à la pose en T (source) appliquées à la pose en T de la cible.
import bpy, math, numpy as np
from mathutils import Matrix, Vector, Quaternion
MAP={'Hips':'Hips','Spine':'LowerBack','Chest':'Spine','UpperChest':'Spine1','Neck':'Neck','Head':'Head'}
for s,c in (('Left','Left'),('Right','Right')):
    MAP.update({s+'UpperArm':c+'Arm',s+'LowerArm':c+'ForeArm',
                s+'UpperLeg':c+'UpLeg',s+'LowerLeg':c+'Leg',s+'Foot':c+'Foot',s+'Toes':c+'ToeBase'})
ALIGN={'LeftShoulder','RightShoulder','LeftUpperArm','RightUpperArm','LeftLowerArm','RightLowerArm','LeftHand','RightHand',
       'LeftUpperLeg','RightUpperLeg','LeftLowerLeg','RightLowerLeg','LeftFoot','RightFoot','LeftToes','RightToes'}
FINGER_CURL={'Proximal':22,'Intermediate':28,'Distal':16}

def yaw_of(L):  # yaw (rad) du vecteur avant = L x up
    f=Vector((L.x,L.y,0)).normalized().cross(Vector((0,0,1)))
    return math.atan2(f.y,f.x)

class Target:
    def __init__(self,arm):
        self.arm=arm; B=arm.data.bones
        self.order=[b.name for b in B]  # bones are listed parents first
        self.rest={b.name:b.matrix_local.copy() for b in B}
        self.par={b.name:(b.parent.name if b.parent else None) for b in B}
        self.rel={n:(self.rest[p].inverted()@self.rest[n] if p else self.rest[n]) for n,p in self.par.items()}
        self.dir={b.name:(b.tail_local-b.head_local).normalized() for b in B}
        self.hip_h=B['Hips'].head_local.z

def load_src(path):
    before=set(bpy.data.objects)
    bpy.ops.import_anim.bvh(filepath=path,update_scene_fps=False,update_scene_duration=False,global_scale=1.0)
    src=[o for o in set(bpy.data.objects)-before if o.type=='ARMATURE'][0]
    return src

def src_world(src,f):
    bpy.context.scene.frame_set(f)
    mw=src.matrix_world
    R={};P={}
    for pb in src.pose.bones:
        M=mw@pb.matrix; R[pb.name]=M.to_quaternion().normalized(); P[pb.name]=M.translation.copy()
        P[pb.name+'_tail']=(mw@pb.tail).copy()
    return R,P

def retarget(tgt,bvh,f0,f1,name,step=4,loop=True,cycle=None,inplace='trend',face=True,xfade=10,override=None,hips_scale=None,extra_drop=0.0,write=True,yaw_extra=0.0):
    arm=tgt.arm
    src=load_src(bvh)
    RT,PT=src_world(src,1)   # pose en T
    Ls=PT['LeftUpLeg']-PT['RightUpLeg']; yaw_src_T=yaw_of(Ls)
    # pose en T idéale : bras horizontaux sur le côté, jambes verticales (certains sujets CMU ont une pose T imparfaite)
    lat=Vector((Ls.x,Ls.y,0)).normalized()
    IDEAL={'LeftArm':lat,'LeftForeArm':lat,'RightArm':-lat,'RightForeArm':-lat,
           'LeftUpLeg':Vector((0,0,-1)),'LeftLeg':Vector((0,0,-1)),'RightUpLeg':Vector((0,0,-1)),'RightLeg':Vector((0,0,-1))}
    for sb,dv in IDEAL.items():
        d0=(PT[sb+'_tail']-PT[sb]).normalized()
        RT[sb]=(d0.rotation_difference(dv)@RT[sb]).normalized()
        L0=(PT[sb+'_tail']-PT[sb]).length; PT[sb+'_tail']=PT[sb]+dv*L0
    yaw_tgt=-math.pi/2       # avant = -Y
    W=Quaternion((0,0,1),yaw_tgt-yaw_src_T)
    s_h=PT['Hips'].z-min(PT['LeftFoot'].z,PT['RightFoot'].z)
    t_h=tgt.hip_h-tgt.rest['LeftFoot'].translation.z
    k=hips_scale or (t_h/max(s_h,1e-6))
    # pose en T de la cible (rotations monde)
    RTt={}
    for b in tgt.order:
        Rr=tgt.rest[b].to_quaternion()
        if b in ALIGN and b in MAP:
            sb=MAP[b]; ds=(W@(PT[sb+'_tail']-PT[sb])).normalized()
            RTt[b]=(tgt.dir[b].rotation_difference(ds))@Rr
        else: RTt[b]=Rr
    frames=list(range(f0,f1+1,step))
    samples=[src_world(src,f) for f in frames]
    # orientation moyenne du segment -> face à la caméra
    Y=Quaternion()
    if face:
        yaws=[yaw_of(P['LeftUpLeg']-P['RightUpLeg']) for R,P in samples]
        c=np.mean(np.cos(yaws)); s=np.mean(np.sin(yaws)); ya=math.atan2(s,c)
        Y=Quaternion((0,0,1),yaw_src_T-ya+math.radians(yaw_extra))
    Wi=W.inverted()
    if not face: Wi=W.inverted()
    Q=W@Y
    # positions du bassin
    hp=np.array([ (Q@((P['Hips']-PT['Hips'])))[:] for R,P in samples])*k
    if inplace=='trend':
        n=len(hp); t=np.arange(n)
        for ax in (0,1):
            a,b=np.polyfit(t,hp[:,ax],1); hp[:,ax]-=a*t+b
    elif inplace=='start':
        hp[:,0]-=hp[0,0]; hp[:,1]-=hp[0,1]
    hp[:,2]-=extra_drop
    out=[]
    for (R,P),h in zip(samples,hp):
        Pw={}; basis={}
        for b in tgt.order:
            p=tgt.par[b]; parentM=Pw[p] if p else Matrix()
            base=parentM@tgt.rel[b]
            if b in MAP:
                sb=MAP[b]; D=R[sb]@RT[sb].inverted()
                G=(W@Y@D@Wi)@RTt[b]
                loc=base.translation.copy() if b!='Hips' else tgt.rest['Hips'].translation+Vector(h)
                M=Matrix.LocRotScale(loc,G,Vector((1,1,1)))
                basis[b]=base.inverted()@M
            else:
                q=Quaternion()
                for seg,a in FINGER_CURL.items():
                    if b.endswith(seg) and 'Thumb' not in b: q=Quaternion((1,0,0),math.radians(a))
                basis[b]=Matrix.LocRotScale(Vector(),q,Vector((1,1,1)))
            Pw[b]=base@basis[b]
        out.append(basis)
    if override: out=[override(i,bs,tgt) for i,bs in enumerate(out)]
    # cycle : couper au meilleur retour vers la pose de départ
    if cycle:
        lo,hi=cycle
        def dist(a,b_): return sum(1-abs(a[n].to_quaternion().dot(b_[n].to_quaternion())) for n in MAP)
        best=min(range(lo,min(hi,len(out))),key=lambda i:dist(out[0],out[i]))
        out=out[:best]
    if loop and xfade and len(out)>2*xfade:
        n=len(out)
        for j in range(xfade):
            i=n-xfade+j; w=(j+1)/(xfade+1)
            for b in out[i]:
                qa=out[i][b].to_quaternion(); qb=out[j][b].to_quaternion() if False else out[0][b].to_quaternion()
                la=out[i][b].translation; lb=out[0][b].translation
                q=qa.slerp(qb,w); l=la.lerp(lb,w)
                out[i][b]=Matrix.LocRotScale(l,q,Vector((1,1,1)))
    for o in list(bpy.data.objects):
        if o==src: bpy.data.objects.remove(o,do_unlink=True)
    for a in list(bpy.data.actions):
        if a.users==0 and not a.use_fake_user: bpy.data.actions.remove(a)
    if not write: return out
    return write_action(tgt,out,name)

def write_action(tgt,out,name):
    arm=tgt.arm
    ad=arm.animation_data_create(); ad.action=None
    act=bpy.data.actions.new(name); ad.action=act
    for pb in arm.pose.bones: pb.rotation_mode='QUATERNION'
    prev={}
    for i,bs in enumerate(out):
        f=i+1
        for b,M in bs.items():
            pb=arm.pose.bones[b]; q=M.to_quaternion()
            if b in prev and prev[b].dot(q)<0: q.negate()
            prev[b]=q.copy()
            pb.rotation_quaternion=q; pb.keyframe_insert('rotation_quaternion',frame=f,group=b)
            if b=='Hips':
                pb.location=M.translation; pb.keyframe_insert('location',frame=f,group=b)
    act.use_fake_user=True; ad.action=None
    return act,len(out)

UPPER=['Spine','Chest','UpperChest','Neck','Head']+[s+b for s in ('Left','Right') for b in ('Shoulder','UpperArm','LowerArm','Hand')]
def merge(tgt,lower,upper,upper_bones=None):
    ub=set(upper_bones or UPPER)
    n=min(len(lower),len(upper)); res=[]
    for i in range(n):
        d=dict(lower[i])
        for b in ub: d[b]=upper[i][b]
        res.append(d)
    return res

