import sys, json; sys.path.insert(0,'/tmp/w/s')
from soldat_setup import *
import build_anims
from pose_lib import *
name,outp=sys.argv[-2],sys.argv[-1]
arm,fus,L=load_soldat(); ak=load_ak()
n=build_anims.frames(name); rec={}
for f in range(n+1):
    build_anims.apply(arm,ak,name,f if f<n else 0)
    place_arme(arm,ak,L)
    for pb in arm.pose.bones:
        q=Quaternion(pb.rotation_quaternion); q.normalize()
        if rec.get(pb.name) and Quaternion(rec[pb.name][-1][1]).dot(q)<0: q.negate()
        loc=list(pb.location) if pb.name in ('Hips','Arme') else [0,0,0]
        rec.setdefault(INV.get(pb.name,pb.name),[]).append((loc,list(q)))
json.dump({'rec':rec},open(outp,'w'))
print("REC",name,n,flush=True)
