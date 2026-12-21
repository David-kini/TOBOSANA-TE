"""MAKILA PSP - aperçu d'un modèle .mkm (MKM2/MKM3) tel que le jeu le chargera (contrôle après conversion).
Relit le fichier, pose le squelette avec les matrices du clip (comme la GU : somme des poids x matrices 3x4),
reconstruit les petites textures 8 bits (CLUT) et rend une image PNG (Cycles CPU, sans GPU).
Les faces vues DE DOS (que la PSP écarte : GU_CCW + GU_CULL_FACE) sont peintes en MAGENTA : un modèle juste n'en montre aucune.
Usage : python apercu_mkm.py -- modele.mkm sortie.png [clip|-] [image] [vue] [largeur] [hauteur] [+autre.mkm:x,y,z[:rot_y]]
  vue : 34 (trois-quarts avant, défaut), face, dos, cote, cote_g, dessus, 34ar (trois-quarts arrière), tete, tete_dos, tete_cote
  (repère MKM : Y en haut, avant vers +Z ; une grille de 1 m est posée au sol, origine marquée d'une croix rouge)"""
import bpy, sys, struct, math
import numpy as np
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:]
F, OUT = a[0], a[1]
CLIP = a[2] if len(a) > 2 and a[2] != '-' else None
IMG = int(a[3]) if len(a) > 3 else 0
VUE = a[4] if len(a) > 4 else '34'
RX = int(a[5]) if len(a) > 5 else 640
RY = int(a[6]) if len(a) > 6 else 480
# modèles ajoutés : +fichier.mkm:x,y,z[:rot_y_degrés] (repère MKM du premier ; ex. tourelle du char à 0,1.75,0)
PLUS = [x[1:] for x in a if x.startswith('+')]

def lire(F, CLIP, IMG):
    b = open(F, 'rb').read(); o = 4
    tag = b[:4]; m3 = tag == b'MKM3'
    npart, nos, ncl, ntex = struct.unpack_from('<4I', b, o); o += 16
    tex = []
    for i in range(ntex if m3 else 0):
        w, h, niv, _ = struct.unpack_from('<4H', b, o); o += 8
        clut = np.frombuffer(b, '<u4', 256, o); o += 1024
        px = np.frombuffer(b, np.uint8, w * w, o)
        for l in range(niv): o += (w >> l) * (w >> l)
        rgba = np.stack([(clut >> s) & 255 for s in (0, 8, 16, 24)], 1).astype(np.float32) / 255.0
        tex.append((w, rgba[px].reshape(w, w, 4)))
    tv = 44 if m3 else 36
    parties = []
    for i in range(npart):
        os_ = struct.unpack_from('<8B', b, o); o += 8
        nb_os, ns, ni, t = struct.unpack_from('<HHHh', b, o); o += 8
        S = b[o:o + tv * ns]; o += tv * ns
        I = np.frombuffer(b, '<u2', ni, o).astype(int); o += 2 * ni + (2 if ni & 1 else 0)
        if m3:
            dt = np.dtype([('w', 'u1', 8), ('uv', '<f4', 2), ('c', '<u4'), ('n', '<f4', 3), ('p', '<f4', 3)])
        else:
            dt = np.dtype([('w', 'u1', 8), ('c', '<u4'), ('n', '<f4', 3), ('p', '<f4', 3)])
        V = np.frombuffer(S, dt, ns)
        parties.append((os_, nb_os, V, I, t if m3 else -1))
    clips = []
    for i in range(ncl):
        nom = b[o:o + 16].split(b'\0')[0].decode('latin-1'); o += 16
        nb, ips, boucle, _ = struct.unpack_from('<4H', b, o); o += 8
        M = np.frombuffer(b, '<f4', nb * nos * 12, o).reshape(nb, nos, 3, 4); o += 48 * nos * nb
        clips.append((nom, nb, ips, M))
    ci = 0
    if CLIP:
        noms = [c[0] for c in clips]
        ci = noms.index(CLIP[:15]) if CLIP[:15] in noms else int(CLIP) if CLIP.isdigit() else 0
    nom, nb, ips, M = clips[ci]
    fi = min(IMG, nb - 1)
    print('clip', nom, 'image', fi, '/', nb)

    return tex, parties, clips, ci, fi, m3

tex, parties, clips, ci, fi, m3 = lire(F, CLIP, IMG)
nom, nb, ips, M = clips[ci]
MODELES = [(tex, parties, M, fi, m3, (0.0, 0.0, 0.0), 0.0)]
for p in PLUS:
    champs = p.split(':')
    t2, p2, c2, ci2, fi2, m32 = lire(champs[0], CLIP, IMG)
    off = tuple(float(x) for x in champs[1].split(',')) if len(champs) > 1 else (0.0, 0.0, 0.0)
    MODELES.append((t2, p2, c2[ci2][3], fi2, m32, off, float(champs[2]) if len(champs) > 2 else 0.0))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
P_all = []; F_all = []; UV_all = []; C_all = []; T_all = []; TEX = []
base = 0
for (tex_m, parties_m, M_m, fi_m, m3_m, off, roty) in MODELES:
    c, s_ = math.cos(math.radians(roty)), math.sin(math.radians(roty))
    Ry = np.array([[c, 0, s_], [0, 1, 0], [-s_, 0, c]], np.float32)
    for os_, nb_os, V, I, t in parties_m:
        W = V['w'].astype(np.float32) / 128.0
        P = np.zeros((len(V), 3), np.float32)
        ph = np.concatenate([V['p'], np.ones((len(V), 1), np.float32)], 1)
        for j in range(nb_os):
            P += W[:, j:j + 1] * (ph @ M_m[fi_m, os_[j]].T)
        P = P @ Ry.T + np.array(off, np.float32)
        P_all.append(P)
        tris = I.reshape(-1, 3) + base
        F_all.append(tris); T_all += [t + len(TEX) if t >= 0 else -1] * len(tris)
        UV_all.append(V['uv'] if m3_m else np.zeros((len(V), 2), np.float32))
        cc = V['c']
        C_all.append(np.stack([(cc >> k) & 255 for k in (0, 8, 16, 24)], 1).astype(np.float32) / 255.0)
        base += len(V)
    TEX += tex_m
tex = TEX
P = np.concatenate(P_all); Fc = np.concatenate(F_all); UV = np.concatenate(UV_all); C = np.concatenate(C_all)
mn, mx = P.min(0), P.max(0)
print('boite MKM (x,y,z) min', np.round(mn, 3), 'max', np.round(mx, 3), 'triangles', len(Fc))
PB = np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1)   # Y en haut -> Z en haut de Blender (rotation : l'ordre des sommets est conservé)
me = bpy.data.meshes.new('mkm')
me.from_pydata(PB.tolist(), [], Fc.tolist())
me.update()
uvl = me.uv_layers.new(name='UV')
lv = np.array([l.vertex_index for l in me.loops])
uvb = UV[lv].copy(); uvb[:, 1] = 1 - uvb[:, 1]
uvl.data.foreach_set('uv', uvb.ravel())
ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
lin = np.where(C[:, :3] <= 0.04045, C[:, :3] / 12.92, ((C[:, :3] + 0.055) / 1.055) ** 2.4)
ca.data.foreach_set('color', np.concatenate([lin, np.ones((len(C), 1))], 1).ravel().astype(np.float32))
ob = bpy.data.objects.new('mkm', me); sc.collection.objects.link(ob)

def materiau(ti):
    m = bpy.data.materials.new('m%d' % ti); m.use_nodes = True; nt = m.node_tree; N = nt.nodes
    bsdf = N['Principled BSDF']; bsdf.inputs['Roughness'].default_value = 0.8
    col = N.new('ShaderNodeVertexColor'); col.layer_name = 'Col'
    sortie = col.outputs['Color']
    if ti >= 0:
        w, arr = tex[ti]
        im = bpy.data.images.new('t%d' % ti, w, w, alpha=True)
        im.pixels.foreach_set(arr[::-1].ravel().astype(np.float32))
        it = N.new('ShaderNodeTexImage'); it.image = im; it.interpolation = 'Closest'
        mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
        nt.links.new(col.outputs['Color'], mul.inputs[6]); nt.links.new(it.outputs['Color'], mul.inputs[7]); sortie = mul.outputs[2]
    geo = N.new('ShaderNodeNewGeometry')
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    if not __import__('os').environ.get('DEUX_FACES'): nt.links.new(geo.outputs['Backfacing'], mix.inputs['Factor'])
    else: mix.inputs['Factor'].default_value = 0   # véhicules : dessinés recto-verso par le jeu
    nt.links.new(sortie, mix.inputs[6]); mix.inputs[7].default_value = (1, 0, 1, 1)
    nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    return m
idx = {}
for ti in sorted(set(T_all)):
    idx[ti] = len(me.materials); me.materials.append(materiau(ti))
me.polygons.foreach_set('material_index', [idx[t] for t in T_all])
me.polygons.foreach_set('use_smooth', [True] * len(Fc))
# sol : grille de 1 m + croix rouge à l'origine
def ajouter(nomo, verts, faces, rgb):
    m2 = bpy.data.meshes.new(nomo); m2.from_pydata(verts, [], faces)
    mt = bpy.data.materials.new(nomo); mt.use_nodes = True; mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*rgb, 1)
    m2.materials.append(mt); o2 = bpy.data.objects.new(nomo, m2); sc.collection.objects.link(o2)
R = int(max(abs(mn).max(), abs(mx).max()) + 2)
vs, fs = [], []
for k in range(-R, R + 1):
    for (x0, y0, x1, y1) in ((k - 0.01, -R, k + 0.01, R), (-R, k - 0.01, R, k + 0.01)):
        n0 = len(vs); vs += [(x0, y0, 0.001), (x1, y0, 0.001), (x1, y1, 0.001), (x0, y1, 0.001)]; fs.append((n0, n0 + 1, n0 + 2, n0 + 3))
ajouter('grille', vs, fs, (0.05, 0.05, 0.05))
ajouter('sol', [(-R, -R, 0), (R, -R, 0), (R, R, 0), (-R, R, 0)], [(0, 1, 2, 3)], (0.42, 0.36, 0.28))
ajouter('origine', [(-0.25, -0.03, 0.003), (0.25, -0.03, 0.003), (0.25, 0.03, 0.003), (-0.25, 0.03, 0.003), (-0.03, -0.25, 0.004), (0.03, -0.25, 0.004), (0.03, 0.25, 0.004), (-0.03, 0.25, 0.004)],
        [(0, 1, 2, 3), (4, 5, 6, 7)], (0.9, 0.0, 0.0))

ctr = Vector(((mn[0] + mx[0]) / 2, -(mn[2] + mx[2]) / 2, (mn[1] + mx[1]) / 2))
H = mx[1] - mn[1]; L = max(mx[0] - mn[0], mx[2] - mn[2], H)
if VUE.startswith('tete'):   # gros plan sur la tête (tete, tete_dos, tete_cote)
    hh = PB[PB[:, 2] > mx[1] - 0.28]; ctr = Vector(((hh[:, 0].min() + hh[:, 0].max()) / 2, (hh[:, 1].min() + hh[:, 1].max()) / 2, mx[1] - 0.13)); L = 0.3
    VUE = {'tete': '34', 'tete_dos': '34ar', 'tete_cote': 'cote'}.get(VUE, '34')
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 50
# avant du modèle = +Z MKM = -Y Blender
az = {'34': 35, 'face': 0, 'dos': 180, 'cote': 90, 'dessus': 30, '34ar': 145, 'cote_g': -90}.get(VUE, 35)
el = {'dessus': 60, 'bas': 5}.get(VUE, 14)
if VUE == 'bas': az = 20
if VUE == 'bas_d': az, el = -20, 5
d = Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)), -math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el))))
cam.location = ctr + d * L * float(__import__('os').environ.get('RECUL', '2.1'))
cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
for noml, rot, e in (('soleil', (50, 10, -30), 3.2), ('ciel', (60, 0, 150), 1.0)):
    l = bpy.data.objects.new(noml, bpy.data.lights.new(noml, 'SUN')); l.data.energy = e; l.rotation_euler = [math.radians(x) for x in rot]; sc.collection.objects.link(l)
wd = bpy.data.worlds.new('w'); wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.6, 0.66, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 0.7; sc.world = wd
sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = False
sc.render.resolution_x, sc.render.resolution_y = RX, RY
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print('écrit', OUT)
