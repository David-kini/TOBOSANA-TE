import sys; sys.path.insert(0,'/tmp/pnj/s')
import bpy, bmesh, numpy as np
name=sys.argv[-1]; base='/tmp/pnj/out/'+name
def load():
    bpy.ops.wm.open_mainfile(filepath=base+'_scene.blend')
    b=bpy.data.objects['Corps']; cover=np.load(base+'_cover.npy')
    # éroder la zone couverte (2 anneaux) pour ne pas ouvrir de trous au bord des vêtements
    me=b.data; ed=np.array([e.vertices[:] for e in me.edges])
    c=cover.copy()
    for it in range(3):
        bad=~c; nb=np.zeros_like(c); nb[ed[bad[ed[:,0]],1]]=True; nb[ed[bad[ed[:,1]],0]]=True; c&=~nb
    bm=bmesh.new(); bm.from_mesh(me)
    dele=[f for f in bm.faces if all(c[v.index] for v in f.verts)]
    bmesh.ops.delete(bm,geom=dele,context='FACES'); bm.to_mesh(me); bm.free()
    return b
def tris():
    return sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in bpy.data.objects if o.type=='MESH')
def export(path):
    bpy.ops.export_scene.gltf(filepath=path,export_format='GLB',export_skins=True,export_animations=True,export_animation_mode='ACTIONS',export_force_sampling=True,export_morph=False,export_image_format='JPEG',export_jpeg_quality=88,export_apply=False)
b=load(); t_full=tris()
import anims_civils
H=max(v.co.z for v in b.data.vertices) if len(b.data.vertices) else 1.7
import json
MIL=name in ('brunella','joel')
acts=anims_civils.make(bpy.data.objects['Squelette'],H,soldier_actions=MIL)
print('ANIMS',[a.name for a in acts])
export(base+'_complet.glb')
# version allégée : décimation (visage protégé)
target=15000
for o in bpy.data.objects:
    if o.type!='MESH': continue
    n=sum(len(p.vertices)-2 for p in o.data.polygons)
    if n<400: continue
    m=o.modifiers.new('dec','DECIMATE')
    ratio=target/t_full
    if o.name=='Corps':
        g=o.vertex_groups.get('Head')
        m.ratio=ratio*1.1
        if g: m.vertex_group='Head'; m.invert_vertex_group=True; m.vertex_group_factor=0.6
    else: m.ratio=max(ratio*1.0,0.05)
    m.use_collapse_triangulate=True
    bpy.context.view_layer.objects.active=o
    # le décimateur doit passer AVANT l'armature
    o.modifiers.move(len(o.modifiers)-1,0)
    bpy.ops.object.modifier_apply(modifier='dec')
t_light=tris()
# textures réduites
for im in bpy.data.images:
    if im.size[0]>1024: im.scale(1024,1024)
export(base+'_leger.glb')
print('TRIS',name,t_full,t_light)
