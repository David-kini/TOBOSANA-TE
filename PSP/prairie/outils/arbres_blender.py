"""Arbres isolés de la vallée : 8 images de 512 points. Suite : arbres_images.py (textures) puis arbres_places.py (places).
Cases 0-3 : soleil à gauche (vues vers le nord ; retournées pour le sud), 4-5 : contre-jour (ouest), 6-7 : éclairés de face (est).
Usage : python arbres_blender.py SORTIE.bin [fils]      (écrit SORTIE.bin.brut.npy et SORTIE.bin.cotes.npy)"""
import bpy, sys, math, os, struct, io, time, numpy as np, mathutils
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import decor_blender as db
from carte import altitude, bord, fbm, lisse
PX = 512
def image(cle, tourne, az_soleil, fils):
    s = bpy.context.scene
    for o in list(s.collection.objects): bpy.data.objects.remove(o)
    me = db.ESPECES[cle][0]; o = bpy.data.objects.new('a', me); o.rotation_euler = (0, 0, tourne); s.collection.objects.link(o)
    v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); c, q = math.cos(tourne), math.sin(tourne); x = v[:, 0] * c - v[:, 1] * q; h = v[:, 2].max(); l = max(-x.min(), x.max()) * 2; cote = max(l, h) * 1.03
    li = bpy.data.lights.new('s', 'SUN'); li.energy = 5.4; li.color = (1, .62, .38); li.angle = .05; so = bpy.data.objects.new('s', li); s.collection.objects.link(so); a, e = math.radians(az_soleil), math.radians(13)
    so.rotation_euler = mathutils.Vector((0, 0, 1)).rotation_difference(mathutils.Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))).to_euler()
    ca = bpy.data.cameras.new('c'); ca.type = 'ORTHO'; ca.ortho_scale = cote; co = bpy.data.objects.new('c', ca); co.location = (0, -80, cote / 2 + 1.0); co.rotation_euler = (math.radians(89.3), 0, 0); ca.clip_end = 300; s.collection.objects.link(co); s.camera = co
    s.render.resolution_x = s.render.resolution_y = PX; f = '/tmp/pr/arbre_tmp.exr'; s.render.filepath = f; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(f); im.colorspace_settings.name = 'Non-Color'; r = np.array(im.pixels[:], np.float32).reshape(PX, PX, 4)[::-1].copy(); bpy.data.images.remove(im); os.remove(f); return r, cote
if __name__ == '__main__':
    sortie = sys.argv[1]; fils = int(sys.argv[2]) if len(sys.argv) > 2 else 4; bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.samples = 40; c.use_adaptive_sampling = False; c.use_denoising = False; c.max_bounces = 5; c.transparent_max_bounces = 24
    s.render.film_transparent = True; s.render.threads_mode = 'FIXED'; s.render.threads = fils; s.view_settings.view_transform = 'Raw'; s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_mode = 'RGBA'; s.render.image_settings.color_depth = '32'
    db.espece('a', 'island_tree_01', 12); db.espece('b', 'tree_small_02', 13); db.espece('c', 'island_tree_02', 10); db.espece('j', 'jacaranda_tree', 13)
    db.lumiere(); [bpy.data.objects.remove(o) for o in list(s.collection.objects)]
    brut = []; cotes = []
    for k, (cle, t, az) in enumerate((('a', .4, -80), ('b', 1.2, -80), ('c', 2.0, -80), ('j', .3, -80), ('a', 2.6, 12), ('j', 1.7, 12), ('b', 3.4, 165), ('j', 2.9, 165))):
        t0 = time.time(); r, cote = image(cle, t, az, fils); brut.append(r.astype(np.float16)); cotes.append(cote); print('arbre', k, 'côté %.1f m, %.0f s' % (cote, time.time() - t0), flush=True)
    np.save(sortie + '.brut.npy', np.stack(brut)); np.save(sortie + '.cotes.npy', np.array(cotes)); print('images des arbres prêtes ; suite : python arbres_images.py', sortie)
