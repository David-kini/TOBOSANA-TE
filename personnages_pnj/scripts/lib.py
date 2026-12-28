import bpy, math
from mathutils import Vector
FBX='/mnt/project-files/modeles_3d/human_zbuilder_v1/Human_ZBuilder_morphs.fbx'
TEX='/mnt/project-files/modeles_3d/human_zbuilder_v1/TEXTURES/'
def load_body(w, keep=()):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=FBX)
    b=bpy.data.objects['Human_Builder']
    for o in list(bpy.data.objects):
        if o is not b: bpy.data.objects.remove(o,do_unlink=True)
    b.animation_data_clear()
    if b.data.shape_keys: b.data.shape_keys.animation_data_clear()
    mw=b.matrix_world.copy(); b.parent=None; b.matrix_world=mw
    for k in b.data.shape_keys.key_blocks: k.value=w.get(k.name,0.0)
    bpy.context.view_layer.objects.active=b; b.select_set(True)
    # bake mix into basis
    b.shape_key_add(name='MIX',from_mix=True)
    kb=b.data.shape_keys.key_blocks
    co=[v.co.copy() for v in kb['MIX'].data]
    b.shape_key_clear()
    for v,c in zip(b.data.vertices,co): v.co=c
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    b.name='Corps'
    for p in b.data.polygons: p.use_smooth=True
    return b
def skin_mat(name='Peau', dark=0.75, tex='h-afro.jpg'):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree
    bs=nt.nodes['Principled BSDF']; im=nt.nodes.new('ShaderNodeTexImage')
    im.image=bpy.data.images.load(TEX+tex)
    mul=nt.nodes.new('ShaderNodeMix'); mul.data_type='RGBA'; mul.blend_type='MULTIPLY'
    mul.inputs[0].default_value=1.0; mul.inputs[7].default_value=(dark,dark*0.93,dark*0.88,1)
    nt.links.new(im.outputs['Color'],mul.inputs[6]); nt.links.new(mul.outputs[2],bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value=0.55
    return m
def flat_mat(name,col,rough=0.8):
    m=bpy.data.materials.new(name); m.use_nodes=True
    bs=m.node_tree.nodes['Principled BSDF']; bs.inputs['Base Color'].default_value=(*col,1); bs.inputs['Roughness'].default_value=rough
    return m
def setup_render(res=(900,1200),samples=24):
    sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=samples
    sc.render.resolution_x,sc.render.resolution_y=res; sc.render.film_transparent=False
    w=bpy.data.worlds.new('W'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.75,0.78,0.82,1); w.node_tree.nodes['Background'].inputs[1].default_value=0.6
    for n,rot,e in (('Key',(50,0,30),3.5),('Fill',(60,0,-60),1.2),('Back',(60,0,170),2.0)):
        l=bpy.data.lights.new(n,'SUN'); l.energy=e; o=bpy.data.objects.new(n,l); o.rotation_euler=[math.radians(a) for a in rot]; sc.collection.objects.link(o)
def cam(loc,target,lens=50,name='Cam'):
    c=bpy.data.cameras.new(name); c.lens=lens; o=bpy.data.objects.new(name,c); bpy.context.scene.collection.objects.link(o)
    o.location=loc; d=Vector(target)-Vector(loc); o.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); bpy.context.scene.camera=o; return o
def render(path):
    bpy.context.scene.render.filepath=path; bpy.ops.render.render(write_still=True)
