import bpy, sys, math
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=sys.argv[-2])
sc=bpy.context.scene
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.008, location=(0,0,0))
for y in (0.1,0.2,0.3,0.4,-0.1,-0.2):
    bpy.ops.mesh.primitive_cube_add(size=0.006, location=(0.05,y,-0.12))
sc.render.engine='CYCLES'; sc.cycles.samples=16
sc.render.resolution_x=1200; sc.render.resolution_y=500
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.8,0.8,0.8,1)
cam=bpy.data.objects.new("c",bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera=cam
cam.data.type='ORTHO'; cam.data.ortho_scale=0.95
cam.location=(1.5,0.17,0.02); cam.rotation_euler=(math.radians(90),0,math.radians(90))
sc.render.filepath=sys.argv[-1]; bpy.ops.render.render(write_still=True)
