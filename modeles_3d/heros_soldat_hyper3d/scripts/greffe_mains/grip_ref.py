import sys; sys.path.insert(0,'/tmp/w/s')
from pose_crouch import *
import json
arm,me=load(); ak=load_ak()
pose(arm,ak,0.0)
RH=arm.matrix_world@arm.pose.bones['RightHand'].matrix
G=RH.inverted()@ak.matrix_world
json.dump({'grip':[list(r) for r in G],'hips':list(arm.matrix_world@arm.pose.bones['Hips'].head)},open('/tmp/pg/grip_ref.json','w'))
print('OK',G)
