# v10 : animations de parole (récits des drames passés) : captures CMU recibles + pistes de mâchoire (bouche.py)
import sys; sys.path.insert(0,'/tmp/pnj/s')
import bpy, math, random
from mathutils import Quaternion, Matrix
import retarget as R, bouche
D='/home/user/una-dinosauria/cmu-mocap/data/'
# nom, fichier, début, fin, options, type de bouche
JOBS=[
 ('Raconter','019/19_08.bvh',1130,1700,{},'raconter'),
 ('Parler_assis','086/86_15.bvh',3000,4400,dict(inplace='start'),'assis'),
 ('Ecouter_assis','086/86_15.bvh',2150,2750,dict(inplace='start'),'ecouter'),
 ('Parler_emu','080/80_46.bvh',150,1100,{},'emu'),
 ('Crier','019/19_10.bvh',300,900,{},'crier'),
 ('Rire','079/79_70.bvh',90,700,{},'rire'),
]
# bouche des animations déjà existantes
EXIST={'Parler':'parler','Parler_agite':'parler','Dispute':'crier','Appeler':'crier','Panique':'crier',
       'Pleurer_debout':'emu','Pleurer_2':'emu','Pleurer_genoux':'emu','Pleurer_sol':'emu','Ecouter':'ecouter'}
NAMES=[j[0] for j in JOBS]+['Ecouter']

def ecouter(arm,src,name='Ecouter',seed=3):
    """écouter debout : l'attente + de petits hochements de tête de temps en temps"""
    a=src.copy(); a.name=name
    ad=arm.animation_data_create(); old=ad.action; ad.action=a
    try: ad.action_slot=a.slots[0]
    except Exception: pass
    P=arm.pose.bones['Head']; P.rotation_mode='QUATERNION'
    f0,f1=map(int,a.frame_range); rnd=random.Random(seed); nods=[]; f=f0+20
    while f<f1-20: nods.append(f); f+=rnd.randint(55,120)
    for fr in range(f0,f1+1):
        ang=0.0
        for n in nods:
            t=(fr-n)/14.0
            if 0<=t<=1: ang+=math.radians(7)*math.sin(math.pi*t)*(1 if t<0.5 else 0.8)
        bpy.context.scene.frame_set(fr)
        q=P.rotation_quaternion.copy()
        P.rotation_quaternion=q@Quaternion((1,0,0),ang); P.keyframe_insert('rotation_quaternion',frame=fr)
    ad.action=old; return a

def build(arm,acts):
    T=R.Target(arm); out=[]
    for name,bvh,f0,f1,kw,_ in JOBS:
        a,n=R.retarget(T,D+bvh,f0,f1,name,**kw); out.append(a)
    att=[a for a in acts if a.name=='Attente']
    if att: out.append(ecouter(arm,att[0]))
    return out

def mouths(arm,acts):
    """pistes de mâchoire : parole pour les animations qui parlent, bouche fermée pour toutes les autres
       (pour qu'une animation ne laisse jamais la bouche ouverte en passant à la suivante)"""
    if 'Jaw' not in arm.pose.bones: print('PAS DE JAW'); return
    th=float(arm.get('jaw_theta',0.35))
    kinds={j[0]:j[5] for j in JOBS}; kinds.update(EXIST)
    for i,a in enumerate(acts):
        k=kinds.get(a.name,'ferme')
        bouche.jaw_track(arm,a,k,seed=i*7+1,theta=th)
    print('BOUCHE pistes',len(acts),'theta',round(math.degrees(th),1))
