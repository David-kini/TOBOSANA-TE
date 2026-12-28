import bpy, sys, math, mathutils
glb, outdir = sys.argv[-2], sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
me=objs[0]
print("TRIS", sum(len(p.vertices)-2 for p in me.data.polygons), "VERTS", len(me.data.vertices))
bb=[me.matrix_world @ mathutils.Vector(c) for c in me.bound_box]
zmin=min(v.z for v in bb); zmax=max(v.z for v in bb); h=zmax-zmin
print("HEIGHT", h, [ (min(v[i] for v in bb), max(v[i] for v in bb)) for i in range(3)])
sc=bpy.context.scene
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=48; sc.cycles.use_denoising=False
sc.render.resolution_x=900; sc.render.resolution_y=1200
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True
w.node_tree.nodes['Background'].inputs[0].default_value=(0.55,0.58,0.6,1); w.node_tree.nodes['Background'].inputs[1].default_value=0.6
sun=bpy.data.objects.new("sun",bpy.data.lights.new("sun",'SUN')); sc.collection.objects.link(sun)
sun.data.energy=3.5; sun.rotation_euler=(math.radians(50),0,math.radians(30))
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera=cam
cam.data.lens=60
cz=(zmin+zmax)/2
for name,ang,dist,zoff,tz in [("face",0,3.4*h/1.9,0,cz),("dos",180,3.4*h/1.9,0,cz),("trois_quarts",35,3.4*h/1.9,0.2,cz),("visage",15,1.1*h/1.9,0,zmax-0.13*h)]:
    a=math.radians(ang)
    # front assumed -Y
    cam.location=(dist*math.sin(a),-dist*math.cos(a),tz+zoff)
    d=mathutils.Vector((0,0,tz))-cam.location
    cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=f"{outdir}/{name}.png"
    bpy.ops.render.render(write_still=True)
