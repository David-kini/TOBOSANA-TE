import sys; sys.path.insert(0,'/tmp/w/s')
from build_anims import *
arm,me=load(); ak=load_ak()
for i in range(3):
    apply(arm,ak,'accroupi_tir',0); print("Q",tuple(round(x,3) for x in arm.pose.bones['LeftHand'].rotation_quaternion), tuple(round(x,3) for x in arm.pose.bones['LeftHand'].matrix.translation))
    apply(arm,ak,'accroupi_tir',3)
