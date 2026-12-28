# Bibliothèque d'animations de guerre (captures CMU recalées) sur le squelette de référence
import sys; sys.path.insert(0,'/tmp/pnj/s')
import bpy, math, retarget as R
D='/home/user/una-dinosauria/cmu-mocap/data/'
bpy.ops.wm.open_mainfile(filepath='/tmp/pnj/out/homme_scene.blend')
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
arm=bpy.data.objects['Squelette']; T=R.Target(arm)
only=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
def job(name,bvh,f0,f1,**kw):
    if only and name not in only: return
    act,n=R.retarget(T,D+bvh,f0,f1,name,**kw); print('ANIM',name,n)
# --- déplacements
job('Courir','009/09_01.bvh',20,149,cycle=(14,40))
job('Courir_2','016/016_55.bvh' if False else '016/16_55.bvh',20,182,cycle=(14,40))
job('Marche_peur','091/91_32.bvh',700,1450,cycle=(28,60))
job('Marche_triste','082/82_10.bvh',250,565,cycle=(28,70))
job('Marche_prudente','091/91_18.bvh',600,1350,cycle=(28,80))
job('Boiter','091/91_16.bvh',480,880,cycle=(28,80))
job('Blesse_ventre','091/91_26.bvh',520,980,cycle=(28,80))
job('Fuir_bagage','070/70_03.bvh',400,1200,cycle=(25,60))
job('Ramper','111/111_03.bvh',480,1200,cycle=(30,120),face=True)
# --- émotions / sur place
job('Pleurer_debout','079/79_72.bvh',200,700)
job('Pleurer_2','080/80_45.bvh',300,1100)
job('Peur','079/79_73.bvh',100,700)
job('Panique','142/142_16.bvh',1440,2200)
job('Triste','079/79_71.bvh',150,800)
job('Parler','018/18_08.bvh',300,1150)
job('Parler_agite','080/80_48.bvh',200,950)
job('Dispute','018/18_10.bvh',1290,1560)
job('Faire_signe','013/13_26.bvh',700,1500)
job('Appeler','141/141_16.bvh',40,300)
# --- se cacher / sol
job('Se_baisser','077/77_09.bvh',200,470,loop=False,xfade=0,inplace='start')
job('Se_cacher','077/77_09.bvh',640,850,inplace='start')
job('Assis_sol','082/82_05.bvh',300,1100,inplace='start')
job('Consoler_genou','023/23_03.bvh',170,500,inplace='start')
job('Chute_face','090/90_16.bvh',250,600,loop=False,xfade=0,inplace='start')
job('Se_relever','111/111_06.bvh',1,1225,loop=False,xfade=0,inplace='start')
# --- combinaisons : pleurer à genoux / assis au sol
if not only or 'Pleurer_genoux' in only:
    low=R.retarget(T,D+'023/23_03.bvh',200,460,'x',inplace='start',write=False)
    up=R.retarget(T,D+'079/79_72.bvh',300,560,'x',write=False)
    R.write_action(T,R.merge(T,low,up),'Pleurer_genoux'); print('ANIM Pleurer_genoux')
if not only or 'Pleurer_sol' in only:
    low=R.retarget(T,D+'082/82_05.bvh',400,800,'x',inplace='start',write=False)
    up=R.retarget(T,D+'022/22_03.bvh',200,600,'x',write=False)
    R.write_action(T,R.merge(T,low,up),'Pleurer_sol'); print('ANIM Pleurer_sol')
bpy.ops.wm.save_as_mainfile(filepath='/tmp/pnj/out/anims_guerre_lib.blend')
