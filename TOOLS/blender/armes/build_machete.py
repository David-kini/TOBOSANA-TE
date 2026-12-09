import bpy, sys, os, numpy as np, mathutils
src, out = sys.argv[-2], sys.argv[-1]
os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=os.path.join(src,"Machete.fbx"))
o=bpy.data.objects["Machete"]
# echelle reelle : 60 cm
s=0.60/max(o.dimensions)
o.scale=(s,s,s); bpy.context.view_layer.objects.active=o; o.select_set(True)
bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
# axe long Z -> Y (Godot : Y haut), poignee a l'origine
co=np.array([v.co[:] for v in o.data.vertices])
print("Z range", co[:,2].min(), co[:,2].max(), "X", co[:,0].min(), co[:,0].max(), "Y", co[:,1].min(), co[:,1].max())
# largeur (X) de chaque extremite pour trouver la lame (plus large) vs poignee
z=co[:,2]; L=z.max()-z.min()
lo=co[z<z.min()+0.15*L]; hi=co[z>z.max()-0.15*L]
print("width low end", np.ptp(lo[:,0]), "width high end", np.ptp(hi[:,0]))
# ORM : R=AO, G=rugosite=1-lissage(alpha MET), B=metal (R de MET)
from PIL import Image
ao=np.asarray(Image.open(os.path.join(src,"Machete AO.png")).convert("L"),dtype=np.float32)
met=np.asarray(Image.open(os.path.join(src,"Machete MET.png")),dtype=np.float32)
orm=np.stack([ao,255-met[:,:,3],met[:,:,0]],-1).astype(np.uint8)
Image.fromarray(orm).resize((1024,1024)).save(os.path.join(out,"machette_orm.png"))
Image.open(os.path.join(src,"Machete.png")).resize((1024,1024)).save(os.path.join(out,"machette_albedo.png"))
Image.open(os.path.join(src,"Machete NRM.png")).resize((1024,1024)).save(os.path.join(out,"machette_normal.png"))
mat=bpy.data.materials.new("Machette"); mat.use_nodes=True
nt=mat.node_tree; b=nt.nodes["Principled BSDF"]
def tex(name,cs):
    t=nt.nodes.new("ShaderNodeTexImage"); t.image=bpy.data.images.load(os.path.join(out,name)); t.image.colorspace_settings.name=cs; return t
a=tex("machette_albedo.png","sRGB"); nt.links.new(a.outputs[0],b.inputs["Base Color"])
r=tex("machette_orm.png","Non-Color"); sep=nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(r.outputs[0],sep.inputs[0])
nt.links.new(sep.outputs[1],b.inputs["Roughness"]); nt.links.new(sep.outputs[2],b.inputs["Metallic"])
n=tex("machette_normal.png","Non-Color"); nm=nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(n.outputs[0],nm.inputs[1]); nt.links.new(nm.outputs[0],b.inputs["Normal"])
# occlusion glTF
grp=bpy.data.node_groups.get("glTF Material Output") or bpy.data.node_groups.new("glTF Material Output","ShaderNodeTree")
if "Occlusion" not in [i.name for i in grp.interface.items_tree]:
    grp.interface.new_socket("Occlusion",in_out="INPUT",socket_type="NodeSocketFloat")
g=nt.nodes.new("ShaderNodeGroup"); g.node_tree=grp; nt.links.new(sep.outputs[0],g.inputs["Occlusion"])
o.data.materials.clear(); o.data.materials.append(mat)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out,"machette_tmp.blend"))
