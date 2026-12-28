import sys; sys.path.insert(0,'/tmp/pnj/s')
import npc, characters
name=sys.argv[-1]; cfg,f=characters.CHARS[name]
import faces
cfg=dict(cfg); IMP=('creole','djessi','merdi','yvon','eve','dola','brunella','joel','cynthia','francine')
cfg['morph']=faces.face(name,cfg['morph'],force=0.95 if name in IMP else 0.85,lo=0.45 if name in IMP else 0.35,keep_hand=name not in IMP,cap=True); print('VISAGE',cfg['morph'])
C=npc.body(cfg); print('SANS_POIDS',C.nz)
f(C); npc.finish('/tmp/pnj/out/'+name); print('DONE',name)
