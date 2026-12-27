"""panorama_blender.py : le lointain de Goma, vu du centre de la ville sur 360 degrés : volcan (type Nyiragongo), collines, lac Kivu, faubourgs.
   Écrit $RENDUS/pano.npy (couleur linéaire + distance). La ville du jeu : +x = est, +z = sud ; ici X = x, Y = -z. Suite : lointain.py.
   VILLE=kivunda (ou un autre lieu de relief.py) : collines habitées autour d'un village, dans $RENDUS/pano_VILLE.npy ; suite : lointain_collines.py"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from atelier import *
import numpy as np
from mathutils import Vector
neuf(); r = np.random.default_rng(12); s = bpy.context.scene
def bruit2(x, y, f, g):
    x, y = x * f + g * 17.3, y * f - g * 9.1; i, j = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64); u, v = x - i, y - j; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v)
    h = lambda a, b: (np.sin(a * 127.1 + b * 311.7 + g * 74.7) * 43758.5453) % 1.0
    return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v
def fbm(x, y, f, g, o=5): return sum(bruit2(x, y, f * 2 ** k, g + k) * .5 ** k for k in range(o)) / sum(.5 ** k for k in range(o))
def crete(x, y, f, g, o=5): return sum((1 - np.abs(2 * bruit2(x, y, f * 2 ** k, g + k) - 1)) * .5 ** k for k in range(o)) / sum(.5 ** k for k in range(o))
VX, VY, VH, VR = 9300., -1000., 2750., 6600.                                    # volcan : un peu à droite de l'est
def rivage(x): return -190 - np.maximum(0, x - 500) * .80 - np.maximum(0, -x - 700) * .30 - 260 * (fbm(x, x * 0, 1 / 900, 40, 3) - .5) * np.clip(np.abs(x) / 900, 0, 1)    # y du bord du lac ; au sud : l'eau
def alt(x, y):
    d = np.hypot(x, y); terre = np.clip((y - rivage(x)) / 900, 0, 1); a = terre * np.clip((d - 500) / 5200, 0, 1) ** 1.3 * (120 + 520 * fbm(x, y, 1 / 3800, 3)) ; a = a + terre * np.clip((d - 3800) / 5000, 0, 1) * 620 * crete(x, y, 1 / 4600, 8) ** 2
    q = np.hypot(x - VX, y - VY) / VR; th = np.arctan2(y - VY, x - VX); g = crete(np.cos(th) * 900, np.sin(th) * 900, 1 / 190, 21, 3); p = np.clip(1 - q, 0, 1); v = VH * (p ** 1.75 * .80 + p * .20) * (1 - .10 * (1 - g) * np.sin(np.pi * np.clip(q, 0, 1)) * 1.6); v = np.where(q < .055, VH * .865, np.minimum(v, VH * .885 + 90 * (fbm(x, y, 1 / 900, 5, 2) - .5))); a = np.maximum(a, v + a * .25 * (q > .1))
    for cx, cy, h, w in ((-9000, 6500, 1500, 5200), (-3500, 10500, 1900, 5600), (6000, 10800, 1700, 5200), (13500, 5500, 1500, 4800)): q = np.hypot(x - cx, y - cy) / w; a = np.maximum(a, h * np.clip(1 - q, 0, 1) ** 1.5 * (.75 + .5 * crete(x, y, 1 / 1900, 31)))   # autres volcans et montagnes
    cote = np.clip((y - rivage(x)) / (700 + .28 * d), 0, 1); a = a * cote * cote * (3 - 2 * cote)
    loin = np.clip((d - 14500) / 5000, 0, 1) * (450 + 900 * crete(x, y, 1 / 6000, 50) ** 1.5) * np.clip(1.55 - np.abs(np.arctan2(y, x) + 1.62) * .95, .0, 1.0) * np.clip((rivage(x) - y) / 5000, 0, 1) ** .6; a = np.where((y < rivage(x)) & (d > 14500), loin, a)     # rive d'en face
    return np.where((y < rivage(x)) & (d < 14500), -12, a)
VILLE = os.environ.get('VILLE', 'goma'); LIEU = None; SUF = ''
if VILLE != 'goma':                                                             # village : relief de relief.py, pas de lac ni de volcan proche
    import relief; LIEU = relief.LIEUX[VILLE]; SUF = '_' + VILLE; _alt = relief.altitude(VILLE); alt = lambda x, y: _alt(x, -y); rivage = lambda x: x * 0 - 1e9; VX = 1e9
def terrain(r0, r1, nr, na):
    R = np.geomspace(r0, r1, nr); T = np.arange(na) * 2 * np.pi / na; rr, tt = np.meshgrid(R, T, indexing='ij'); x, y = rr * np.cos(tt), rr * np.sin(tt); z = alt(x, y); V = np.stack([x, y, z], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(nr - 1), np.arange(na), indexing='ij'); a = i * na + j; b = i * na + (j + 1) % na; F = np.stack([a, a + na, b + na, b], -1).reshape(-1, 4)
    m = bpy.data.meshes.new('t'); m.from_pydata(V.tolist(), [], F.tolist()); m.shade_smooth(); o = bpy.data.objects.new('t', m); s.collection.objects.link(o)
    if LIEU: return couleurs_village(m, x, y, z, rr)
    n = fbm(x, y, 1 / 420, 60); n2 = fbm(x, y, 1 / 60, 66, 3); foret = np.array([.030, .062, .020]); champ = np.array([.115, .145, .045]); terre = np.array([.20, .13, .075]); k = np.clip((n - .45) * 5, 0, 1)[..., None]; c = foret * (1 - k) + champ * k; c = c * (.65 + .8 * n2[..., None]); q = np.hypot(x - VX, y - VY) / VR; roc = np.clip((.34 - q) * 5, 0, 1)[..., None]; c = c * (1 - roc) + np.array([.085, .075, .060]) * (.6 + .8 * n2[..., None]) * roc; pr = np.clip(1 - rr / 2600, 0, 1)[..., None] * np.clip((n2 - .5)[..., None] * 6, 0, 1); c = c * (1 - pr * .7) + terre * pr * .7
    matiere_sol(m, c)
def matiere_sol(m, c):
    at = m.color_attributes.new('c', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.concatenate([c, np.ones_like(c[..., :1])], -1).reshape(-1).astype(np.float32)); mt = bpy.data.materials.new('sol'); mt.use_nodes = True; N, L = mt.node_tree.nodes, mt.node_tree.links; a_ = N.new('ShaderNodeVertexColor'); a_.layer_name = 'c'; L.new(a_.outputs[0], N['Principled BSDF'].inputs['Base Color']); N['Principled BSDF'].inputs['Roughness'].default_value = 1; m.materials.append(mt)
def couleurs_village(m, x, y, z, rr):
    """champs en damier irrégulier, haies, terre rouge des sentiers et des parcelles, forêt sur les hauteurs"""
    e = 62.; gx, gy = x / e + 1.3 * fbm(x, y, 1 / 240, 61, 3), y / e + 1.3 * fbm(x, y, 1 / 240, 63, 3); i, j = np.floor(gx), np.floor(gy); h = lambda a: (np.sin(i * 12.9898 + j * 78.233 + a) * 43758.5453) % 1.0; b = np.minimum(np.minimum(gx - i, 1 - gx + i), np.minimum(gy - j, 1 - gy + j))
    pal = np.array([[.060, .125, .026], [.095, .165, .034], [.150, .185, .050], [.045, .100, .022], [.230, .105, .048], [.120, .150, .040]]); c = pal[(h(1.) * 6).astype(int) % 6] * (.8 + .4 * h(2.))[..., None]; n2 = fbm(x, y, 1 / 34, 66, 3)[..., None]; c = c * (.55 + .9 * n2); ha = np.clip((.09 - b) * 14, 0, 1)[..., None]; c = c * (1 - ha) + np.array([.026, .060, .016]) * ha
    f = np.clip((fbm(x, y, 1 / 520, 60) - (1 - LIEU['foret'])) * 7 + np.clip((z - 330) / 260, 0, 1), 0, 1)[..., None]; c = c * (1 - f) + np.array([.026, .064, .018]) * (.6 + .9 * n2) * f; t = np.clip((fbm(x, y, 1 / 90, 71, 3) - .60) * 8, 0, 1)[..., None] * (1 - f) * np.clip(1 - rr / 2600, 0, 1)[..., None]; c = c * (1 - t) + np.array([.25, .115, .055]) * t
    s_ = np.abs(((np.arctan2(y, x) * 9 + fbm(x, y, 1 / 300, 81, 3) * 3) % 1) - .5) * rr; s_ = np.clip((2.6 * 6 - s_ * .7) / 6, 0, 1)[..., None] * np.clip(1 - rr / 1700, 0, 1)[..., None]; c = c * (1 - s_ * .8) + np.array([.30, .135, .065]) * s_ * .8; matiere_sol(m, c)
terrain(300, 24000, 620, 2400)
eau = bpy.data.materials.new('eau'); eau.use_nodes = True; b = eau.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.018, .070, .120, 1); b.inputs['Roughness'].default_value = .22
if not LIEU or 'lac' in LIEU: ny = LIEU['lac'][0] if LIEU else -2; maille('lac', [(-26000, -26000, ny), (26000, -26000, ny), (26000, 26000, ny), (-26000, 26000, ny)], [(0, 1, 2, 3)], eau)
# faubourgs : maisons (murs clairs, toits de tôle) et bouquets d'arbres, plus rares en s'éloignant et en montant
def semer(nb, r0, r1, dens):
    t = r.uniform(0, 2 * np.pi, nb * 4); d = r0 * (r1 / r0) ** r.random(nb * 4); x, y = d * np.cos(t), d * np.sin(t); z = alt(x, y); ok = (y > rivage(x) + 25) & (z > -5) & (z < 420) & (fbm(x, y, 1 / 500, 70, 3) > dens) & (np.hypot(x - VX, y - VY) > VR * .72); return np.stack([x, y, z], -1)[ok][:nb]
if LIEU: semer = lambda nb, r0, r1, dens: semer_village(nb, r0, r1, dens)
def semer_village(nb, r0, r1, dens):
    t = r.uniform(0, 2 * np.pi, nb * 4); d = r0 * (r1 / r0) ** r.random(nb * 4); x, y = d * np.cos(t), d * np.sin(t); z = alt(x, y); return np.stack([x, y, z], -1)[(fbm(x, y, 1 / 260, 70, 3) > dens) & (z > (LIEU['lac'][0] if 'lac' in LIEU else -99) + 1)][:nb]
P = semer(*((15000, 600, 5200, .40) if not LIEU else (LIEU['semis'][0], 430, 2600, .47))); V, F, C = [], [], []; murs = np.array([[.55, .50, .42], [.62, .60, .55], [.45, .30, .20], [.50, .40, .28], [.60, .56, .46], [.36, .17, .10]]); toits = np.array([[.32, .30, .28], [.36, .17, .10], [.42, .40, .38], [.28, .13, .08], [.20, .24, .32]])
for x, y, z in P:
    w, l = r.uniform(7, 14), r.uniform(6, 11); h = r.choice([3.2, 3.2, 3.4, 6.5, 9.5]) if r.random() < .8 and not LIEU else 13 if not LIEU else 3.0; a = r.uniform(0, np.pi) if r.random() < .3 else math.atan2(y, x); cs, sn = math.cos(a), math.sin(a); q = len(V); pt = lambda u, v, k: (x + u * cs - v * sn, y + u * sn + v * cs, z + k); f = 0 if h > 5 else 1.8
    V += [pt(-w / 2, -l / 2, -3), pt(w / 2, -l / 2, -3), pt(w / 2, l / 2, -3), pt(-w / 2, l / 2, -3), pt(-w / 2, -l / 2, h), pt(w / 2, -l / 2, h), pt(w / 2, l / 2, h), pt(-w / 2, l / 2, h), pt(-w / 2, 0, h + f), pt(w / 2, 0, h + f)]; F += [(q, q + 1, q + 5, q + 4), (q + 1, q + 2, q + 6, q + 5), (q + 2, q + 3, q + 7, q + 6), (q + 3, q, q + 4, q + 7), (q + 4, q + 5, q + 9, q + 8), (q + 6, q + 7, q + 8, q + 9)]; m = murs[r.integers(len(murs))] * r.uniform(.8, 1.1); C += [m] * 4 + [toits[r.integers(len(toits))] if f else m * .9] * 2
me = bpy.data.meshes.new('m'); me.from_pydata(V, [], F); o = bpy.data.objects.new('m', me); s.collection.objects.link(o); at = me.color_attributes.new('c', 'FLOAT_COLOR', 'CORNER'); at.data.foreach_set('color', np.repeat(np.concatenate([np.array(C), np.ones((len(C), 1))], 1), 4, 0).reshape(-1).astype(np.float32)); me.materials.append(bpy.data.materials['sol'])
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1); b0 = bpy.context.object; b0.name = 'boule'; bv = np.array([v.co for v in b0.data.vertices]); bf = np.array([list(p.vertices) for p in b0.data.polygons]); bpy.data.objects.remove(b0)
A_ = semer(*((26000, 950, 7600, .30) if not LIEU else (LIEU['semis'][1], 430, 4200, .40 if LIEU['foret'] < .9 else .0)))
if LIEU:                                                                        # grands arbres isolés sur les crêtes, découpés sur le ciel : cime étalée au-dessus d'un tronc
    q = []
    for cx, cz, h, rx, rz in LIEU['collines']:
        for u in r.uniform(-.62, .62, 46):
            a_ = math.atan2(-cz, cx) + math.pi / 2; x0, y0 = cx + math.cos(a_) * u * max(rx, rz), -cz + math.sin(a_) * u * max(rx, rz); k = np.linspace(-.5, .3, 90); L_ = math.hypot(cx, cz); X, Y = x0 + cx / L_ * k * rx, y0 - cz / L_ * k * rz; Z = alt(X, Y); i = int(((Z - 12) / np.hypot(X, Y)).argmax()); q.append((X[i], Y[i], Z[i]))
    for x, y, z in q:
        h, w = r.uniform(5, 11), r.uniform(4, 7.5); mt_ = bpy.data.materials.get('tronc') or bpy.data.materials.new('tronc'); mt_.use_nodes = True; mt_.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.045, .032, .02, 1); maille('t%d' % len(bpy.data.objects), [(x - .35, y - .35, z - 2), (x + .35, y + .35, z - 2), (x + .25, y + .25, z + h), (x - .25, y - .25, z + h), (x - .35, y + .35, z - 2), (x + .35, y - .35, z - 2), (x + .25, y - .25, z + h), (x - .25, y + .25, z + h)], [(0, 1, 2, 3), (4, 5, 6, 7)], mt_)
        A_ = np.concatenate([A_, [(x + r.uniform(-.55, .55) * w, y + r.uniform(-.55, .55) * w, z + h - 3 + r.uniform(-.8, 1.2)) for _ in range(5)]])
n = len(A_); k = np.arange(n); t = r.uniform(*((3.5, 8.5) if not LIEU else LIEU.get('arbre', (3.5, 6.8))), (n, 1, 1)); jit = 1 + r.uniform(-.28, .28, (n, len(bv), 1)); VV = bv[None] * jit * t * np.array([1, 1, .85]) + A_[:, None] + np.array([0, 0, 1]) * t * .75; FF = bf[None] + (k * len(bv))[:, None, None]; me = bpy.data.meshes.new('a'); me.from_pydata(VV.reshape(-1, 3).tolist(), [], FF.reshape(-1, 3).tolist()); o = bpy.data.objects.new('a', me); s.collection.objects.link(o)
c = np.array([.036, .080, .022]) * r.uniform(.6, 1.6, (n, 1)) * np.array([1, 1, 1]) + r.uniform(0, .02, (n, 1)) * np.array([1, .6, 0]); at = me.color_attributes.new('c', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.repeat(np.concatenate([c, np.ones((n, 1))], 1), len(bv), 0).reshape(-1).astype(np.float32)); me.materials.append(bpy.data.materials['sol']); print(len(P), 'maisons', n, 'arbres', flush=True)
lumiere(.55, 4.2, (-.45, .40, -.80) if not LIEU else (-LIEU['soleil'][0], LIEU['soleil'][2], -LIEU['soleil'][1]), 1.5); s.world.node_tree.nodes['Background'].inputs[0].default_value = (.50, .70, 1, 1)
cam = bpy.data.cameras.new('c'); cam.type = 'PANO'; cam.panorama_type = 'EQUIRECTANGULAR'; cam.latitude_min = math.radians(-2); cam.latitude_max = math.radians(20.5); cam.longitude_min = -math.pi; cam.longitude_max = math.pi; cam.clip_end = 60000; o = bpy.data.objects.new('c', cam); o.location = (0, 0, LIEU.get('oeil', 13) if LIEU else 13); o.rotation_euler = (math.pi / 2, 0, -math.pi / 2); s.collection.objects.link(o); s.camera = o
s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = int(os.environ.get('ECH', 48)); s.cycles.use_denoising = False; s.cycles.max_bounces = 3; s.render.resolution_x, s.render.resolution_y = 4096, 256; s.render.resolution_percentage = int(os.environ.get('PCT', 100)); s.render.film_transparent = True; s.view_settings.view_transform = 'Raw'; bpy.context.view_layer.use_pass_z = True
s.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER' if False else 'OPEN_EXR'; s.render.image_settings.color_depth = '32'; s.render.image_settings.color_mode = 'RGBA'; s.render.filepath = SORTIE + '/pano%s.exr' % SUF; bpy.ops.render.render(write_still=True)
def lire(f): im = bpy.data.images.load(f); im.colorspace_settings.name = 'Non-Color'; w, h = im.size; return np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1].copy()
col = lire(SORTIE + '/pano%s.exr' % SUF)
# distance : second rendu, une matière qui émet la distance à la caméra
d = bpy.data.materials.new('dist'); d.use_nodes = True; N, L = d.node_tree.nodes, d.node_tree.links; N.clear(); ou = N.new('ShaderNodeOutputMaterial'); em = N.new('ShaderNodeEmission'); cd = N.new('ShaderNodeCameraData'); mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 1e-4; L.new(cd.outputs['View Distance'], mu.inputs[0]); L.new(mu.outputs[0], em.inputs['Strength']); L.new(em.outputs[0], ou.inputs[0]); bpy.context.view_layer.material_override = d; s.cycles.samples = 16; s.render.filepath = SORTIE + '/pano%s_d.exr' % SUF; bpy.ops.render.render(write_still=True)
dist = lire(SORTIE + '/pano%s_d.exr' % SUF); np.save(SORTIE + '/pano%s.npy' % SUF, np.concatenate([col, dist[..., :1] / np.maximum(dist[..., 3:], 1e-3) * 1e4], -1)); print('fait')
