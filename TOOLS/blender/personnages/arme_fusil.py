## Fusil d'assaut générique (aucune marque), pour le jeu. Crosse à l'origine, canon vers -Y, haut +Z, unités m.
import bpy,bmesh,math,sys
from mathutils import Vector,Matrix
texdir,out=sys.argv[-2:]
bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(name,img,metal,rough):
    m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF']
    t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(img);m.node_tree.links.new(t.outputs['Color'],b.inputs['Base Color'])
    b.inputs['Metallic'].default_value=metal;b.inputs['Roughness'].default_value=rough;return m
MW=mat('ArmeMetal',texdir+'/metal.jpg',0.85,0.42);WD=mat('ArmeBois',texdir+'/bois.jpg',0.0,0.55)
parts=[]
def fin(o,m,bevel=0.003,seg=2):
    o.data.materials.append(m)
    if bevel>0:
        b=o.modifiers.new('bv','BEVEL');b.width=bevel;b.segments=seg;b.limit_method='ANGLE'
    parts.append(o);return o
def box(size,loc,m,rot=(0,0,0),bevel=0.003):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc,rotation=[math.radians(a) for a in rot]);o=bpy.context.object;o.scale=size
    bpy.ops.object.transform_apply(scale=True);return fin(o,m,bevel)
def cyl(r,y0,y1,z,m,x=0.0,v=16,bevel=0.0015):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v,radius=r,depth=abs(y1-y0),location=(x,(y0+y1)/2,z),rotation=(math.pi/2,0,0));o=bpy.context.object
    return fin(o,m,bevel)
def profile(pts,thick,m,x=0.0,bevel=0.004):
    """polygone dans le plan Y-Z extrudé en X"""
    me=bpy.data.meshes.new('p');bm=bmesh.new()
    vs=[bm.verts.new((x-thick/2,y,z)) for y,z in pts];f=bm.faces.new(vs)
    r=bmesh.ops.extrude_face_region(bm,geom=[f]);ve=[e for e in r['geom'] if isinstance(e,bmesh.types.BMVert)]
    bmesh.ops.translate(bm,vec=(thick,0,0),verts=ve);bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    bm.to_mesh(me);o=bpy.data.objects.new('p',me);bpy.context.collection.objects.link(o);return fin(o,m,bevel,3)
# crosse en bois (profil)
profile([(0,-0.075),(0,0.035),(-0.06,0.032),(-0.20,0.022),(-0.235,0.02),(-0.235,-0.03),(-0.20,-0.035),(-0.12,-0.05),(-0.04,-0.07)],0.042,WD)
box((0.046,0.012,0.112),(0,-0.003,-0.02),MW,bevel=0.002)                 # plaque de couche
# boîtier + couvercle
box((0.046,0.245,0.062),(0,-0.355,0.0),MW)
bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=0.023,depth=0.235,location=(0,-0.355,0.03),rotation=(math.pi/2,0,0));o=bpy.context.object;o.scale=(1.0,1.0,0.55);bpy.ops.object.transform_apply(scale=True);fin(o,MW,0.001)
box((0.006,0.012,0.012),(-0.027,-0.43,0.022),MW,bevel=0.001)            # levier d'armement
box((0.003,0.09,0.014),(-0.0245,-0.33,0.008),MW,bevel=0.0008)           # sélecteur
# poignée pistolet
profile([(-0.255,-0.03),(-0.29,-0.03),(-0.275,-0.125),(-0.245,-0.128),(-0.232,-0.045)],0.032,WD,bevel=0.005)
# pontet + détente
bpy.ops.mesh.primitive_torus_add(major_radius=0.03,minor_radius=0.0035,location=(0,-0.33,-0.04),rotation=(0,math.pi/2,0));o=bpy.context.object;o.scale=(1,1.25,0.7);bpy.ops.object.transform_apply(scale=True)
bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.z>-0.002],context='VERTS');bm.to_mesh(o.data);bm.free();fin(o,MW,0)
box((0.005,0.006,0.026),(0,-0.33,-0.045),MW,rot=(-15,0,0),bevel=0.001)
# chargeur courbe (profil extrudé)
def qb(p0,p1,p2,t): return tuple((1-t)**2*p0[i]+2*(1-t)*t*p1[i]+t*t*p2[i] for i in range(2))
front=[qb((-0.425,-0.03),(-0.43,-0.15),(-0.505,-0.235),i/8) for i in range(9)]
back=[qb((-0.352,-0.03),(-0.36,-0.16),(-0.44,-0.255),i/8) for i in range(9)]
profile(back+front[::-1],0.027,MW,bevel=0.003)
# garde-main inférieur et supérieur (bois)
bpy.ops.mesh.primitive_cylinder_add(vertices=20,radius=0.03,depth=0.2,location=(0,-0.575,-0.005),rotation=(math.pi/2,0,0));o=bpy.context.object;o.scale=(0.75,1,1.0);bpy.ops.object.transform_apply(scale=True);fin(o,WD,0.006)
bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=0.017,depth=0.18,location=(0,-0.57,0.038),rotation=(math.pi/2,0,0));o=bpy.context.object;o.scale=(1.1,1,0.9);bpy.ops.object.transform_apply(scale=True);fin(o,WD,0.004)
box((0.05,0.012,0.07),(0,-0.68,0.0),MW,bevel=0.002)                       # bague avant du garde-main
# canon, tube de gaz, bloc, guidon, hausse, cache-flamme, baguette
cyl(0.0105,-0.47,-0.99,0.0,MW)
cyl(0.009,-0.66,-0.76,0.036,MW)
box((0.03,0.03,0.055),(0,-0.765,0.018),MW,bevel=0.003)
box((0.022,0.02,0.05),(0,-0.905,0.025),MW,bevel=0.002)
box((0.004,0.006,0.03),(0,-0.905,0.058),MW,bevel=0.0008)
box((0.034,0.05,0.026),(0,-0.485,0.045),MW,bevel=0.002)
cyl(0.0145,-0.965,-1.025,0.0,MW,v=12)
cyl(0.0035,-0.69,-0.95,-0.018,MW,v=8)
# anneaux de bretelle
for yy,zz in ((-0.09,-0.055),(-0.70,-0.03)):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.012,minor_radius=0.0025,location=(0.0,yy,zz-0.012),rotation=(0,math.pi/2,0));fin(bpy.context.object,MW,0)
# fusion
for o in bpy.context.scene.objects:o.select_set(False)
for o in parts:o.select_set(True)
bpy.context.view_layer.objects.active=parts[0]
for o in parts:
    bpy.context.view_layer.objects.active=o
    for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
bpy.context.view_layer.objects.active=parts[0];bpy.ops.object.join();gun=bpy.context.object;gun.name='Fusil'
for p in gun.data.polygons:p.use_smooth=True
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=math.radians(60),island_margin=0.01);bpy.ops.object.mode_set(mode='OBJECT')
mod=gun.modifiers.new('ws','WEIGHTED_NORMAL') if hasattr(bpy.types,'WeightedNormalModifier') else None
muz=bpy.data.objects.new('BoucheCanon',None);bpy.context.collection.objects.link(muz);muz.location=(0,-1.03,0.0);muz.parent=gun
print('TRIS',sum(len(p.vertices)-2 for p in gun.data.polygons))
bpy.ops.wm.save_as_mainfile(filepath=out)
print('DONE')
