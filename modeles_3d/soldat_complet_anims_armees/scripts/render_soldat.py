import sys; sys.path.insert(0,'/tmp/w/s')
from soldat_setup import *
import build_anims
from pose_lib import *
name,out=sys.argv[-2],sys.argv[-1]; os.makedirs(out,exist_ok=True)
arm,fus,L=load_soldat(); ak=load_ak()
fr=[int(x) for x in sys.argv[-3].split(',')]
cam=scene_setup((560,640),16)
bpy.data.objects['Plane'].location.z=-0.016
c=Vector((0,-0.1,0.55)) if name.startswith('accroupi') else Vector((0,-0.1,0.9))
k=1.0 if name.startswith('accroupi') else 1.35
for f in fr:
    info=build_anims.apply(arm,ak,name,f); place_arme(arm,ak,L)
    print("F",f,"ERR",round(info['err_r'],3),round(info['err_l'],3),flush=True)
    shoot(cam,f"{out}/{name}_{f}_34.png",c+k*Vector((1.3,-1.8,0.5)),c,45)
    shoot(cam,f"{out}/{name}_{f}_cote.png",c+k*Vector((-2.3,-0.2,0.2)),c,45)
    g=info['origin']; R=info['Rg']
    shoot(cam,f"{out}/{name}_{f}_gros.png",g+R.col[0]*0.55+R.col[1]*0.15+R.col[2]*0.1,g+R.col[1]*0.13,45)
