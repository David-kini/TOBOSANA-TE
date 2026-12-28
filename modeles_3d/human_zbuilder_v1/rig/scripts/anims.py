import bpy,sys,math
from mathutils import Matrix,Vector
blend,out=sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=blend)
arm=bpy.data.objects['Squelette']; P=arm.pose.bones
sc=bpy.context.scene; sc.render.fps=30
LT=0.41
def upd(): bpy.context.view_layer.update()
def rot(name,axis,deg):
    if abs(deg)<1e-6: return
    pb=P[name];upd();M=pb.matrix.copy();h=M.to_translation()
    pb.matrix=Matrix.Translation(h)@Matrix.Rotation(math.radians(deg),4,Vector(axis))@Matrix.Translation(-h)@M;upd()
def rot_local(name,deg,axis=(1,0,0)):
    pb=P[name];upd();ax=(pb.matrix.to_3x3()@Vector(axis)).normalized();rot(name,ax,deg)
def move(name,v):
    pb=P[name];upd();M=pb.matrix.copy();M.translation+=Vector(v);pb.matrix=M;upd()
def reset():
    for pb in P: pb.rotation_mode='QUATERNION';pb.matrix_basis=Matrix()
    upd()
def pose(crouch=15,stance=(14,-10),air=0.0,tuck=0.0,guard=1.0,punch=0.0,spine=8,breath=0.0,armswing=0.0):
    reset()
    # hauteur du bassin pour garder les pieds au sol
    if air==0 and tuck==0:
        L=min(LT*math.cos(math.radians(crouch+s))+LT*math.cos(math.radians(s-crouch)) for s in stance); drop=2*LT-L
    else: drop=0
    move('Hips',(0,0,-drop+air))
    rot('Spine',(1,0,0),spine+breath); rot('Spine',(0,0,1),22*punch); rot('Chest',(0,0,1),10*punch)
    rot('Head',(1,0,0),-spine*0.6); rot('Head',(0,0,1),-22*punch)
    for side,k,s in [('Left',1,stance[0]),('Right',-1,stance[1])]:
        a=crouch+s+tuck; kn=2*crouch+1.8*tuck
        rot(side+'UpperLeg',(1,0,0),-a); rot(side+'LowerLeg',(1,0,0),kn); rot(side+'Foot',(1,0,0),a-kn+(15 if tuck>0 else 0))
        # bras
        p=punch if side=='Right' else 0
        g=guard
        rot(side+'UpperArm',(0,1,0),k*(58*g+40*(1-g)))
        rot(side+'UpperArm',(1,0,0),-(40*g)-48*p+armswing)
        rot(side+'UpperArm',(0,0,1),k*(-18*g)+(-k*12*p))
        rot(side+'LowerArm',(1,0,0),-(115*g)*(1-p)-8*p)
        rot(side+'Hand',(0,0,1),0)
        for f in ['Index','Middle','Ring','Little']:
            for seg,d in [('Proximal',75),('Intermediate',85),('Distal',60)]: rot_local(side+f+seg,-d*k)
        rot_local(side+'ThumbProximal',-35*k); rot_local(side+'ThumbDistal',-40*k)
def snapshot():
    return {pb.name:(pb.rotation_quaternion.copy(),pb.location.copy()) for pb in P}
def make(name,keys,loop=False):
    arm.animation_data_create(); ad=arm.animation_data; ad.action=None
    for t in ad.nla_tracks: t.mute=True
    snaps=[]
    for f,kw in keys: pose(**kw); snaps.append((f,snapshot()))
    act=bpy.data.actions.new(name); act.use_fake_user=True
    ad.action=act
    prev={}
    for f,sn in snaps:
        for pb in P:
            q,l=sn[pb.name]; q=q.copy()
            if pb.name in prev and prev[pb.name].dot(q)<0: q.negate()
            prev[pb.name]=q
            pb.rotation_quaternion=q; pb.location=l
            pb.keyframe_insert('rotation_quaternion',frame=f)
            if pb.name in ('Hips','Root'): pb.keyframe_insert('location',frame=f)
    tr=ad.nla_tracks.new(); tr.name=name; tr.strips.new(name,1,act); ad.action=None
    print('ANIM',name,len(keys))
G=dict(crouch=15)
make('Garde',[(1,dict(crouch=15)),(20,dict(crouch=19,breath=3)),(40,dict(crouch=15))])
make('Frappe',[(1,G),(4,dict(crouch=17,punch=-0.15)),(8,dict(crouch=18,punch=1.0)),(11,dict(crouch=18,punch=1.0)),(19,dict(crouch=16,punch=0.1)),(24,G)])
make('Saut',[(1,G),(8,dict(crouch=45,guard=0.5,armswing=25,spine=25)),(12,dict(crouch=0,stance=(0,0),guard=0.4,armswing=-30,spine=0,air=0.08)),
             (20,dict(crouch=0,stance=(5,-5),air=0.45,tuck=40,guard=0.8,spine=5)),(27,dict(crouch=0,stance=(8,-5),air=0.12,tuck=5,guard=0.6,spine=5)),
             (31,dict(crouch=40,guard=0.6,spine=20)),(40,G)])
for t in arm.animation_data.nla_tracks: t.mute=False
reset()
bpy.ops.wm.save_as_mainfile(filepath=out+'.blend')
bpy.ops.export_scene.gltf(filepath=out+'.glb',export_format='GLB',export_morph=True,export_skins=True,export_animations=True,export_animation_mode='NLA_TRACKS',export_image_format='JPEG')
print('DONE')
