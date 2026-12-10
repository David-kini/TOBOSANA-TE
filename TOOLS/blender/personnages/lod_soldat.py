# LOD léger du soldat pour téléphone : sans morphs, maillages décimés, textures 1024.
import bpy,sys
src,out=sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=src)
RATIO={'Humain':0.09,'Pantalon':0.12,'Rangers':0.15,'Veste':0.12}
for n,r in RATIO.items():
    o=bpy.data.objects[n]
    bpy.context.view_layer.objects.active=o
    for ob in bpy.data.objects: ob.select_set(ob==o)
    if o.data.shape_keys:
        bpy.ops.object.shape_key_remove(all=True)
    md=o.modifiers.new('Dec','DECIMATE');md.ratio=r;md.use_collapse_triangulate=True
    while o.modifiers[0].name!='Dec': bpy.ops.object.modifier_move_up(modifier='Dec')
    bpy.ops.object.modifier_apply(modifier='Dec')
    print('LOD',n,len(o.data.polygons))
for im in bpy.data.images:
    if im.size[0]>1024: im.scale(1024,1024*im.size[1]//im.size[0])
bpy.ops.wm.save_as_mainfile(filepath=out);print('DONE')
