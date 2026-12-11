import sys; sys.path.insert(0,'/tmp/w/s')
import bpy, pose_lib, pose_crouch
from mathutils import Vector, Matrix
SOLDAT='/home/user/tobosana-te/ASSETS/models/characters/soldat/soldat.glb'
MAP={'Chest':'Spine1','UpperChest':'Spine2','LeftUpperLeg':'LeftUpLeg','LeftLowerLeg':'LeftLeg','LeftToes':'LeftToeBase',
     'RightUpperLeg':'RightUpLeg','RightLowerLeg':'RightLeg','RightToes':'RightToeBase'}
for s in ('Left','Right'):
    MAP[s+'UpperArm']=s+'Arm'; MAP[s+'LowerArm']=s+'ForeArm'
    for a,b in (('Metacarpal','1'),('Proximal','2'),('Distal','3')): MAP[f'{s}Thumb{a}']=f'{s}HandThumb{b}'
    for f,g in (('Index','Index'),('Middle','Middle'),('Ring','Ring'),('Little','Pinky')):
        for a,b in (('Proximal','1'),('Intermediate','2'),('Distal','3')): MAP[f'{s}{f}{a}']=f'{s}Hand{g}{b}'
INV={v:k for k,v in MAP.items()}

def configure():
    pose_lib.PALM_THUMB=True
    pose_lib.FOOT_DZ=0.891
    pose_lib.GROUND=-0.016
    pose_crouch.P_ORIG['pocket']=(-0.13,-0.085,1.35)
    pose_crouch.P['pocket']=(-0.13,-0.085,1.35)

def load_soldat(rename=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=SOLDAT)
    for o in bpy.data.objects:
        if o.name.startswith('Icosphere'): o.hide_render=True
    arm=bpy.data.objects['Squelette']
    ad=arm.animation_data
    for t in ad.nla_tracks: t.mute=True
    ad.action=None
    for pb in arm.pose.bones:
        pb.rotation_mode='QUATERNION'; pb.location=(0,0,0); pb.rotation_quaternion=(1,0,0,0); pb.scale=(1,1,1)
    pose_lib.upd()
    # relation repos : os Arme -> objet Fusil
    fus=bpy.data.objects['Fusil']
    L=arm.pose.bones['Arme'].matrix.inverted()@fus.matrix_world
    if rename:
        for b in arm.data.bones:
            if b.name in MAP: b.name=MAP[b.name]
    configure()
    return arm, fus, L

def place_arme(arm, ak, L):
    # le fusil d'origine (os Arme) suit le repère du fusil posé : canon = Y du repère, haut = Z, origine = poignée
    W=ak.matrix_world; Rg=W.to_3x3(); grip=W.translation
    Frot=Rg@Matrix.Rotation(3.14159265,3,'Z')
    F=Frot.to_4x4(); F.translation=grip-Frot@Vector((0,-0.178,-0.058))
    arm.pose.bones['Arme'].matrix=F@L.inverted(); pose_lib.upd()
