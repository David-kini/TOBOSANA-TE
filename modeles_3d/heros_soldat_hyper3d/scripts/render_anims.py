import bpy, sys, math, mathutils, os
glb, outdir = sys.argv[-2], sys.argv[-1]
os.makedirs(outdir, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
sc=bpy.context.scene
arms=[o for o in sc.objects if o.type=='ARMATURE']
meshes=[o for o in sc.objects if o.type=='MESH' and o.name!='Icosphere']
for o in sc.objects:
    if o.name=='Icosphere': o.hide_render=True
print("ARMATURES", [(a.name, len(a.data.bones)) for a in arms])
print("BONES", [b.name for b in arms[0].data.bones] if arms else None)
print("MESHES", [(m.name, len(m.data.polygons)) for m in meshes])
acts=list(bpy.data.actions)
print("ACTIONS", [(a.name, tuple(a.frame_range)) for a in acts])
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=16; sc.cycles.use_denoising=False
sc.render.resolution_x=400; sc.render.resolution_y=500
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True
w.node_tree.nodes['Background'].inputs[0].default_value=(0.55,0.58,0.6,1); w.node_tree.nodes['Background'].inputs[1].default_value=0.7
sun=bpy.data.objects.new("sun",bpy.data.lights.new("sun",'SUN')); sc.collection.objects.link(sun)
sun.data.energy=3.5; sun.rotation_euler=(math.radians(50),0,math.radians(30))
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera=cam
cam.data.lens=40
arm=arms[0]
if arm.animation_data is None: arm.animation_data_create()
# mute NLA tracks so the active action plays alone
for t in arm.animation_data.nla_tracks: t.mute=True
for a in acts:
    arm.animation_data.action=a
    try:
        if a.slots: arm.animation_data.action_slot=a.slots[0]
    except Exception: pass
    f0,f1=int(a.frame_range[0]),int(a.frame_range[1])
    for k,f in enumerate([f0+(f1-f0)*i//3 for i in range(4)]):
        sc.frame_set(f)
        dg=bpy.context.evaluated_depsgraph_get()
        pts=[]
        for m in meshes:
            me=m.evaluated_get(dg)
            pts+= [me.matrix_world @ mathutils.Vector(c) for c in me.bound_box]
        c=sum(pts,mathutils.Vector())/len(pts)
        size=max(max(p[i] for p in pts)-min(p[i] for p in pts) for i in range(3))
        d=size*1.25+0.6
        cam.location=(c.x+d*0.6,c.y-d*0.8,c.z+d*0.25)
        cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=f"{outdir}/{a.name.replace('|','_').replace('/','_')}_{k}.png"
        bpy.ops.render.render(write_still=True)
