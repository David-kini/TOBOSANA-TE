# Animations de guerre (captures CMU recalées) pour n'importe quel squelette PNJ
import sys; sys.path.insert(0,'/tmp/pnj/s')
import bpy, retarget as R
D='/home/user/una-dinosauria/cmu-mocap/data/'
JOBS=[
 ('Courir','009/09_01.bvh',20,149,dict(cycle=(14,40))),
 ('Courir_2','016/16_55.bvh',20,182,dict(cycle=(14,40))),
 ('Marche_peur','091/91_32.bvh',700,1450,dict(cycle=(28,60))),
 ('Marche_triste','082/82_10.bvh',250,565,dict(cycle=(28,70))),
 ('Marche_prudente','091/91_18.bvh',600,1350,dict(cycle=(28,80))),
 ('Boiter','091/91_16.bvh',480,880,dict(cycle=(28,80))),
 ('Blesse_ventre','091/91_26.bvh',520,980,dict(cycle=(28,80))),
 ('Fuir_bagage','070/70_03.bvh',400,1200,dict(cycle=(25,60))),
 ('Ramper','111/111_03.bvh',480,1200,dict(cycle=(30,120))),
 ('Pleurer_debout','079/79_72.bvh',200,700,{}),
 ('Pleurer_2','080/80_45.bvh',300,1100,{}),
 ('Peur','079/79_73.bvh',100,700,{}),
 ('Panique','142/142_16.bvh',1440,2200,{}),
 ('Triste','079/79_71.bvh',150,800,{}),
 ('Parler','018/18_08.bvh',300,1150,{}),
 ('Parler_agite','080/80_48.bvh',200,950,{}),
 ('Dispute','018/18_10.bvh',1290,1560,{}),
 ('Faire_signe','013/13_26.bvh',700,1500,{}),
 ('Appeler','141/141_16.bvh',40,300,{}),
 ('Se_baisser','077/77_09.bvh',200,470,dict(loop=False,xfade=0,inplace='start')),
 ('Se_cacher','077/77_09.bvh',640,850,dict(inplace='start')),
 ('Assis_sol','082/82_05.bvh',300,1100,dict(inplace='start')),
 ('Consoler_genou','023/23_03.bvh',170,500,dict(inplace='start')),
 ('Chute_face','090/90_16.bvh',250,600,dict(loop=False,xfade=0,inplace='start')),
 ('Se_relever','111/111_06.bvh',140,1225,dict(loop=False,xfade=0,inplace='start')),
]
MERGES=[('Pleurer_genoux',('023/23_03.bvh',200,460,dict(inplace='start')),('079/79_72.bvh',300,560,{})),
        ('Pleurer_sol',('082/82_05.bvh',400,800,dict(inplace='start')),('022/22_03.bvh',200,600,{}))]
NAMES=[j[0] for j in JOBS]+[m[0] for m in MERGES]
def build(arm,only=None,prefix=''):
    T=R.Target(arm); acts=[]
    for name,bvh,f0,f1,kw in JOBS:
        if only and name not in only: continue
        a,n=R.retarget(T,D+bvh,f0,f1,prefix+name,**kw); acts.append(a)
    for name,lo,up in MERGES:
        if only and name not in only: continue
        low=R.retarget(T,D+lo[0],lo[1],lo[2],'x',write=False,**lo[3])
        upp=R.retarget(T,D+up[0],up[1],up[2],'x',write=False,**up[3])
        a,n=R.write_action(T,R.merge(T,low,upp),prefix+name); acts.append(a)
    return acts
