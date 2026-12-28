import sys; sys.path.insert(0,'/tmp/w/s')
from build_anims import *
arm,me=load(); ak=load_ak()
prev=None
for f in range(37):
    apply(arm,ak,'accroupi_changer_arme',f%36)
    q=Quaternion(arm.pose.bones['LeftHandMiddle1'].rotation_quaternion); l=Vector(arm.pose.bones['LeftHandIndex2'].location).length
    print("F",f,tuple(round(x,3) for x in q), round(l,4), round(prev.dot(q),3) if prev else None, flush=True); prev=q
