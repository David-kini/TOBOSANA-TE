import bpy, sys, os, math, mathutils
out=sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=os.path.join(out,"machette_tmp.blend"))
o=bpy.data.objects["Machete"]; o.name="Machette"; o.data.name="Machette"
zmin=min(v.co.z for v in o.data.vertices)
grip=mathutils.Vector((0,0,zmin+0.075))
for v in o.data.vertices: v.co-=grip
o.data.transform(mathutils.Matrix.Rotation(math.radians(-90),4,'X'))
o.data.update()
me=o.data; me.calc_loop_triangles()
print("DIMS", tuple(round(x,3) for x in o.dimensions), "TRIS", len(me.loop_triangles))
bpy.ops.export_scene.gltf(filepath=os.path.join(out,"machette.glb"), export_format='GLB', use_selection=False, export_apply=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out,"machette.blend"))
# rendu (ignore si NO_RENDER=1, par ex. en CI)
if os.environ.get('NO_RENDER')=='1': sys.exit(0)
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=48; sc.cycles.device='CPU'
sc.render.resolution_x=1280; sc.render.resolution_y=720
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(0.42,0.45,0.5,1); w.node_tree.nodes["Background"].inputs[1].default_value=0.6
bpy.ops.mesh.primitive_plane_add(size=4, location=(0,0,-0.02)); pl=bpy.context.object
pm=bpy.data.materials.new("sol"); pm.use_nodes=True; pm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(0.25,0.17,0.11,1); pl.data.materials.append(pm)
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(40),0,math.radians(30))); bpy.context.object.data.energy=3.5
bpy.ops.object.light_add(type='AREA', location=(0,-0.6,0.8)); bpy.context.object.data.energy=60; bpy.context.object.data.size=1
# regle de 10 cm
for i in range(6):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0.12, 0.05+i*0.1 -0.0, -0.015)); c=bpy.context.object; c.scale=(0.02,0.1,0.005)
    m=bpy.data.materials.new("r%d"%i); m.use_nodes=True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=((0.9,0.9,0.9,1) if i%2==0 else (0.05,0.05,0.05,1)); c.data.materials.append(m)
cam=bpy.data.cameras.new("c"); co=bpy.data.objects.new("c",cam); sc.collection.objects.link(co); sc.camera=co
def shot(name, loc, target, lens=50):
    co.location=loc; d=mathutils.Vector(target)-mathutils.Vector(loc); co.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); cam.lens=lens
    sc.render.filepath=os.path.join(out,name); bpy.ops.render.render(write_still=True)
co.location=(0.06,0.225,1.0); co.rotation_euler=(0,0,math.pi/2); cam.lens=50; sc.render.filepath=os.path.join(out,"1_machette_dessus.png"); bpy.ops.render.render(write_still=True)


