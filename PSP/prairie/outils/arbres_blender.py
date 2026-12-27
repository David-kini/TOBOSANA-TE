"""Arbres isolés de la vallée : 8 images (512 x 256 points, 4 x 2 cases). Leurs places sont choisies par arbres_places.py.
Cases 0-3 : soleil à gauche (vues vers le nord ; retournées pour le sud), 4-5 : contre-jour (ouest), 6-7 : éclairés de face (est).
Usage : python arbres_blender.py SORTIE.bin [fils]"""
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
    from psptex import srgb, niveaux, palette, ecrire_t8, Image
    at = np.zeros((256, 512, 4), np.float32); cotes = []
    for k, (cle, t, az) in enumerate((('a', .4, -80), ('b', 1.2, -80), ('c', 2.0, -80), ('j', .3, -80), ('a', 2.6, 12), ('j', 1.7, 12), ('b', 3.4, 165), ('j', 2.9, 165))):
        t0 = time.time(); r, cote = image(cle, t, az, fils); q = np.stack([np.asarray(Image.fromarray(r[..., i]).resize((128, 128), Image.BOX)) for i in range(4)], -1); al = np.clip(q[..., 3:], 0, 1); co = srgb(np.clip(q[..., :3] / np.maximum(al, 1e-3) * 1.5, 0, 1)); g = co.mean(-1, keepdims=True); co = np.clip(g + (co - g) * .9, 0, 1)
        al = np.clip(al * 1.25, 0, 1) * np.clip((127.5 - np.arange(128)) / 34, 0, 1)[:, None, None] ** .8        # le pied se perd dans la brume
        f = np.clip((np.minimum(np.arange(128), 127 - np.arange(128)) + .2) / 3, 0, 1); al = al * f[None, :, None] * np.clip((np.arange(128) - .5) / 3, 0, 1)[:, None, None]; at[(k // 4) * 128:(k // 4 + 1) * 128, (k % 4) * 128:(k % 4 + 1) * 128] = np.concatenate([co * al, al], -1); cotes.append(cote); print('arbre', k, 'côté %.1f m, %.0f s' % (cote, time.time() - t0), flush=True)
    niv = niveaux(at, 5); v = np.concatenate([n.reshape(-1, 4) for n in niv[:3]]); v = v[v[:, 3] > .01]; pal = palette(v, 256, 14, fixe=[[0, 0, 0, 0]]); f = io.BytesIO(); ecrire_t8(f, niv, pal); tex = bytearray(f.getvalue()); m = v[:, :3].sum(0) / v[:, 3].sum(); m = (m * 255).astype(int); tex[16:20] = struct.pack('<I', int(m[2]) << 16 | int(m[1]) << 8 | int(m[0]))
    fond = np.array([.55, .49, .47]); Image.fromarray((np.clip(at[..., :3] + (1 - at[..., 3:]) * fond, 0, 1) * 255).astype(np.uint8)).resize((1024, 512)).save('/tmp/pr/essais/arbres_atlas.png')
    open(sortie + '.tex', 'wb').write(bytes(tex)); np.save(sortie + '.cotes.npy', np.array(cotes)); print('images des arbres prêtes ; suite : python arbres_places.py', sortie)
