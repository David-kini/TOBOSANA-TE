import bpy,sys,math
glb,out=sys.argv[-2:]
[bpy.data.objects.remove(o) for o in list(bpy.data.objects)]
bpy.ops.import_scene.gltf(filepath=glb)
for o in bpy.data.objects:
    pass
sc=bpy.context.scene
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co
co.location=(0.5,-1.5,0.35); co.rotation_euler=(math.radians(85),0,math.radians(20))
l=bpy.data.lights.new('s','SUN'); lo=bpy.data.objects.new('s',l); sc.collection.objects.link(lo); lo.rotation_euler=(math.radians(50),0,math.radians(150)); l.energy=3
w=bpy.data.worlds.new('w'); sc.world=w; w.color=(0.4,0.4,0.45)
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=8
sc.render.resolution_x=500; sc.render.resolution_y=700; sc.render.filepath=out
bpy.ops.render.render(write_still=True)
