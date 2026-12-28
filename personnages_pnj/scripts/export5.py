# Export des 4 versions d'un PNJ (PC normal, PC léger, Android normal, Android léger), toutes animées.
import sys; sys.path.insert(0,'/tmp/pnj/s')
import bpy, bmesh, numpy as np, os
name=sys.argv[-1]; base='/tmp/pnj/out/'+name
OUT='/tmp/pnj/v3/'+name; os.makedirs(OUT,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=base+'_scene.blend')
b=bpy.data.objects['Corps']; cover=np.load(base+'_cover.npy'); me=b.data
ed=np.array([e.vertices[:] for e in me.edges]); c=cover.copy()
for it in range(3):
    bad=~c; nb=np.zeros_like(c); nb[ed[bad[ed[:,0]],1]]=True; nb[ed[bad[ed[:,1]],0]]=True; c&=~nb
bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm,geom=[f for f in bm.faces if all(c[v.index] for v in f.verts)],context='FACES'); bm.to_mesh(me); bm.free()
for o in list(bpy.data.objects):
    if o.type in ('LIGHT','CAMERA'): bpy.data.objects.remove(o)
def tris(): return sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in bpy.data.objects if o.type=='MESH')
def export(path):
    bpy.ops.export_scene.gltf(filepath=path,export_format='GLB',export_skins=True,export_animations=True,export_animation_mode='ACTIONS',
        export_force_sampling=True,export_morph=False,export_image_format='JPEG',export_jpeg_quality=85,export_apply=False)
import anims_civils, guerre
arm=bpy.data.objects['Squelette']
H=max(v.co.z for v in b.data.vertices)
acts=anims_civils.make(arm,H,soldier_actions=name in ('brunella','joel'))
acts+=guerre.build(arm)
import jupe
for sk in jupe.long_skirts(arm):
    nm_=jupe.setup(arm,sk); jupe.bake(arm,nm_,b,acts); print('JUPE',sk.name)
print('ANIMS',len(acts),[a.name for a in acts])
t_full=tris(); res={'pc_normal':t_full}
export(f'{OUT}/{name}_pc_normal.glb')
def decimate(target):
    cur=tris()
    for o in bpy.data.objects:
        if o.type!='MESH': continue
        n=sum(len(p.vertices)-2 for p in o.data.polygons)
        if n<300: continue
        m=o.modifiers.new('dec','DECIMATE'); ratio=target/cur
        if o.name=='Corps':
            m.ratio=min(1,ratio*1.1); g=o.vertex_groups.get('Head')
            if g: m.vertex_group='Head'; m.invert_vertex_group=True; m.vertex_group_factor=0.6
        else:
            m.ratio=max(min(1,ratio),0.04)
            # protéger les bords (ourlets, manches, col) : sinon bords déchiquetés
            bmx=bmesh.new(); bmx.from_mesh(o.data)
            bd=set(v.index for e in bmx.edges if e.is_boundary for v in e.verts); bmx.free()
            g=o.vertex_groups.get('_bord') or o.vertex_groups.new(name='_bord')
            if bd: g.add(list(bd),1.0,'REPLACE')
            m.vertex_group='_bord'; m.invert_vertex_group=True; m.vertex_group_factor=1.0
        m.use_collapse_triangulate=True
        bpy.context.view_layer.objects.active=o
        o.modifiers.move(len(o.modifiers)-1,0); bpy.ops.object.modifier_apply(modifier='dec')
def tex(sz):
    for im in bpy.data.images:
        if im.size[0]>sz: im.scale(sz,sz)
for tag,target,sz in (('pc_leger',32000,1024),('android_normal',14000,1024),('android_leger',6000,512)):
    decimate(target); tex(sz); res[tag]=tris(); export(f'{OUT}/{name}_{tag}.glb')
for o in bpy.data.objects:
    g=o.vertex_groups.get('_bord') if o.type=='MESH' else None
    if g: o.vertex_groups.remove(g)
print('TRIS',name,res)
open(f'{OUT}/triangles.txt','w').write('\n'.join(f'{k}: {v}' for k,v in res.items()))
