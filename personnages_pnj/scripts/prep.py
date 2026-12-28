import sys; sys.path.insert(0,'/tmp/pnj/s')
import bpy, bmesh, numpy as np
def load_scene(name):
    base='/tmp/pnj/out/'+name
    bpy.ops.wm.open_mainfile(filepath=base+'_scene.blend')
    b=bpy.data.objects['Corps']; cover=np.load(base+'_cover.npy'); me=b.data
    ed=np.array([e.vertices[:] for e in me.edges]); c=cover.copy()
    for it in range(3):
        bad=~c; nb=np.zeros_like(c); nb[ed[bad[ed[:,0]],1]]=True; nb[ed[bad[ed[:,1]],0]]=True; c&=~nb
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm,geom=[f for f in bm.faces if all(c[v.index] for v in f.verts)],context='FACES'); bm.to_mesh(me); bm.free()
    for o in list(bpy.data.objects):
        if o.type in ('LIGHT','CAMERA'): bpy.data.objects.remove(o)
    return b,bpy.data.objects['Squelette']
def add_anims(name,arm,body,only=None):
    import anims_civils, guerre
    acts=[]
    if only is None:
        H=max(v.co.z for v in body.data.vertices)
        acts+=anims_civils.make(arm,H,soldier_actions=name in ('brunella','joel'))
    acts+=guerre.build(arm,only=only)
    return acts
def add_jupe(arm,body,acts):
    import jupe
    done=[]
    for sk in jupe.long_skirts(arm):
        names=jupe.setup(arm,sk); jupe.bake(arm,names,body,acts); done.append(sk.name)
    return done
