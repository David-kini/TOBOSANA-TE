import sys; sys.path.insert(0,'/tmp/w/s')
from soldat_setup import *
import bpy
arm,fus,L=load_soldat(rename=False)
for a in bpy.data.actions: print(a.name, a.frame_range[:], len(a.fcurves) if hasattr(a,'fcurves') else '')
print([t.name for t in arm.animation_data.nla_tracks][:40])
print([b.name for b in arm.data.bones][:60])
