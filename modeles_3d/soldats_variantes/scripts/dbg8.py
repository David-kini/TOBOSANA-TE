import sys; sys.path.insert(0,'/tmp/w/s')
from build_anims import *
arm,me=load(); ak=load_ak()
apply(arm,ak,'accroupi_arme',0)
for pb in arm.pose.bones:
    l=Vector(pb.location).length; s=Vector(pb.scale)
    if l>1e-4 or abs(s.x-1)+abs(s.y-1)+abs(s.z-1)>1e-4: print("B",pb.name,round(l,4),tuple(round(x,4) for x in s),arm.data.bones[pb.name].use_connect,flush=True)
