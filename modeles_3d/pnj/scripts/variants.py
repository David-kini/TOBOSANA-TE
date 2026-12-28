import sys; sys.path.insert(0,'/tmp/pnj/s')
import bpy, lib
V={'a':{'Female':1,'Afro':1},'b':{'Female':1,'Afro':0.7,'Young':0.3,'Skinny':0.2},'c':{'Female':1,'Afro':1,'Heavy':0.25,'Young':0.15}}
k=sys.argv[-1]; b=lib.load_body(V[k]); b.data.materials.append(lib.skin_mat())
import mathutils
bb=[b.matrix_world@mathutils.Vector(c) for c in b.bound_box]; print('H',max(p.z for p in bb), min(p.z for p in bb), min(p.y for p in bb))
lib.setup_render((600,900),16)
lib.cam((0,-4.2,0.95),(0,0,0.88),50); lib.render(f'/tmp/pnj/out/var_{k}_corps.png')
H=max(p.z for p in bb)
lib.cam((0.15,-0.9,H-0.11),(0,0,H-0.12),85); lib.render(f'/tmp/pnj/out/var_{k}_visage.png')
