# Gros plans de poses extrêmes sur le modèle tel qu'exporté (corps caché sous les vêtements retiré)
import sys; sys.path.insert(0,'/tmp/pnj/s')
import bpy, bmesh, numpy as np, lib, guerre
from PIL import Image
a=sys.argv[sys.argv.index('--')+1:]; name=a[0]; tag=a[1] if len(a)>1 else 'd'
base='/tmp/pnj/out/'+name
bpy.ops.wm.open_mainfile(filepath=base+'_scene.blend')
b=bpy.data.objects['Corps']; cover=np.load(base+'_cover.npy'); me=b.data
ed=np.array([e.vertices[:] for e in me.edges]); c=cover.copy()
for it in range(3):
    bad=~c; nb=np.zeros_like(c); nb[ed[bad[ed[:,0]],1]]=True; nb[ed[bad[ed[:,1]],0]]=True; c&=~nb
bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm,geom=[f for f in bm.faces if all(c[v.index] for v in f.verts)],context='FACES'); bm.to_mesh(me); bm.free()
for o in list(bpy.data.objects):
    if o.type in ('LIGHT','CAMERA'): bpy.data.objects.remove(o)
arm=bpy.data.objects['Squelette']
POSES=[('Panique',0.3),('Faire_signe',0.5),('Se_cacher',0.5),('Pleurer_genoux',0.5),('Assis_sol',0.5),('Ramper',0.3),('Courir',0.25),('Consoler_genou',0.5)]
acts={x.name:x for x in guerre.build(arm,only=[p[0] for p in POSES])}
lib.setup_render((420,520),10); sc=bpy.context.scene; ad=arm.animation_data_create()
H=max((b.matrix_world@v.co).z for v in b.data.vertices)
ims=[]
for nm,t in POSES:
    ac=acts[nm]; ad.action=ac
    try: ad.action_slot=ac.slots[0]
    except Exception: pass
    f0,f1=map(int,ac.frame_range); sc.frame_set(int(f0+(f1-f0)*t)); bpy.context.view_layer.update()
    hp=arm.matrix_world@arm.pose.bones['Hips'].head
    for k,(dx,dy) in enumerate(((1.5,-2.0),(-1.6,1.4))):
        lib.cam((hp.x+dx,hp.y+dy,hp.z+0.35),(hp.x,hp.y,hp.z),42)
        p=f'/tmp/pnj/out/df_{name}_{nm}_{k}.png'; lib.render(p); ims.append(Image.open(p).convert('RGB'))
W=420;Hh=520;cols=4; rows=(len(ims)+cols-1)//cols
S=Image.new('RGB',(W*cols,Hh*rows))
for i,im in enumerate(ims): S.paste(im,(W*(i%cols),Hh*(i//cols)))
S.save(f'/tmp/pnj/out/deform_{name}_{tag}.jpg',quality=80)
print('OK',name)
