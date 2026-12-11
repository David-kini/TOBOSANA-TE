import bpy, math, mathutils, json, os, sys
from mathutils import Vector, Matrix, Quaternion
D=math.radians
HERO='/mnt/project-files/modeles_3d/heros_soldat_hyper3d/heros_soldat_rig_10anims.glb'
AK='/mnt/project-files/modeles_3d/fusil/fusil_ak_detaille.glb'
GROUND=-0.9505
PALM_THUMB=False   # True : paume calculée par le pouce (squelette du soldat)
FOOT_DZ=0.0


def load():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=HERO)
    sc=bpy.context.scene
    for o in list(sc.objects):
        if o.name.startswith('Icosphere'): o.hide_render=True; o.hide_viewport=True
    arm=bpy.data.objects['Armature']; me=bpy.data.objects['model']
    ad=arm.animation_data
    for t in ad.nla_tracks: t.mute=True
    ad.action=None
    for pb in arm.pose.bones:
        pb.rotation_mode='QUATERNION'; pb.location=(0,0,0); pb.rotation_quaternion=(1,0,0,0); pb.scale=(1,1,1)
    upd()
    return arm, me

def load_ak(name='AK'):
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=AK)
    o=[x for x in bpy.data.objects if x not in before][0]; o.name=name
    return o

def upd(): bpy.context.view_layer.update()
def M(arm,n): return arm.pose.bones[n].matrix.copy()
def head(arm,n): return arm.pose.bones[n].matrix.translation.copy()
def blen(arm,n): return arm.data.bones[n].length
def tail(arm,n):
    m=M(arm,n); return m.translation + m.col[1].xyz.normalized()*blen(arm,n)

def setm(arm,n,m): arm.pose.bones[n].matrix=m; upd()
def rot_world(arm,n,axis,deg,pivot=None):
    m=M(arm,n); p=m.translation if pivot is None else pivot
    R=Matrix.Rotation(D(deg),4,Vector(axis))
    setm(arm,n, Matrix.Translation(p)@R@Matrix.Translation(-p)@m)
def translate(arm,n,v):
    m=M(arm,n); m.translation=m.translation+Vector(v); setm(arm,n,m)
def aim(arm,n,target):
    m=M(arm,n); y=m.col[1].xyz.normalized(); d=(Vector(target)-m.translation).normalized()
    q=y.rotation_difference(d); r=q.to_matrix()@m.to_3x3()
    nm=r.to_4x4(); nm.translation=m.translation; setm(arm,n,nm)
def set_rot(arm,n,R3):
    m=M(arm,n); nm=R3.to_4x4(); nm.translation=m.translation; setm(arm,n,nm)

def two_bone(arm,up,low,target,pole):
    S=head(arm,up); a=blen(arm,up); b=blen(arm,low); T=Vector(target)
    d=min((T-S).length, a+b-1e-4); u=(T-S).normalized()
    cosA=max(-1,min(1,(a*a+d*d-b*b)/(2*a*d))); sinA=math.sqrt(1-cosA*cosA)
    v=Vector(pole)-S; v=(v-v.dot(u)*u).normalized()
    E=S+a*(cosA*u+sinA*v)
    aim(arm,up,E); aim(arm,low,T)
    return (T-S).length-(a+b)

def frame_from(ydir,zdir):
    y=Vector(ydir).normalized(); z=Vector(zdir); z=(z-z.dot(y)*y).normalized(); x=y.cross(z)
    return Matrix((x,y,z)).transposed()
def palm_rest(arm,n):
    R0=arm.data.bones[n].matrix_local.to_3x3()
    if not PALM_THUMB: return R0.col[2].xyz
    side='Right' if n.startswith('Right') else 'Left'
    b=arm.data.bones
    sd=(b[side+'HandIndex1'].head_local-b[side+'HandPinky1'].head_local).normalized(); f=R0.col[1].xyz.normalized()
    return (sd.cross(f) if side=='Right' else f.cross(sd)).normalized()
def hand_rot(arm,n,fingers_dir,palm_dir):
    # bone local: Y = wrist->fingers ; paume : axe Z (héros) ou calculée par le pouce (soldat)
    R0=arm.data.bones[n].matrix_local.to_3x3()
    Lf=frame_from(R0.col[1],palm_rest(arm,n))  # rest frame expressed by its own axes (orthonormalised)
    Df=frame_from(fingers_dir,palm_dir)
    return Df@Lf.inverted()@R0

CURL_SIGN={}
def curl_finger(arm,hand,chain,angles):
    # sens de flexion déterminé une fois pour toutes sur la pose de repos (pas de bascule d'une image à l'autre)
    for n,a in zip(chain,angles):
        if n not in CURL_SIGN:
            b=arm.data.bones[n]; hb=arm.data.bones[hand]
            palm=palm_rest(arm,hand).normalized(); x=b.matrix_local.col[0].xyz.normalized(); y=b.matrix_local.col[1].xyz
            CURL_SIGN[n]=max((1,-1),key=lambda s:(Matrix.Rotation(D(40*s),3,x)@y).normalized().dot(palm))
        m=M(arm,n); x=m.col[0].xyz.normalized()
        rot_world(arm,n,x,a*CURL_SIGN[n])

def scene_setup(res=(900,1100),samples=24):
    sc=bpy.context.scene
    sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=samples
    try: sc.cycles.use_denoising=True
    except Exception: pass
    sc.render.resolution_x,sc.render.resolution_y=res
    w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True
    bg=w.node_tree.nodes['Background']; bg.inputs[0].default_value=(0.62,0.66,0.7,1); bg.inputs[1].default_value=0.7
    sun=bpy.data.objects.new("sun",bpy.data.lights.new("sun",'SUN')); sc.collection.objects.link(sun)
    sun.data.energy=3.2; sun.rotation_euler=(D(50),0,D(-35)); sun.data.angle=D(3)
    bpy.ops.mesh.primitive_plane_add(size=8,location=(0,0,GROUND))
    g=bpy.context.object; mat=bpy.data.materials.new("sol"); mat.use_nodes=True
    mat.node_tree.nodes['Principled BSDF'].inputs[0].default_value=(0.42,0.33,0.22,1); g.data.materials.append(mat)
    cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera=cam
    return cam

def shoot(cam,path,eye,target,lens=50):
    cam.data.lens=lens; cam.location=Vector(eye)
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.scene.render.filepath=path; bpy.ops.render.render(write_still=True)
