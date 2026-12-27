"""MAKILA PSP - véhicules téléchargés (Sketchfab CC BY 4.0, OpenGameArt CC BY 4.0) mis au format du jeu (27/12, demande de dev).
Les anciens véhicules restent à côté. Le dépliage et les textures des auteurs sont gardés ; ici : repeinture (camouflage, poussière, inscriptions et
marques effacées, drapeau de la RDC), allègement, ombrage cuit dans les sommets, roues et rotors sur des os. Avant vers +Z glTF, origine au sol au centre.
Usage : python vehicule_telecharge.py -- hilux|kamaz|mi24|uh60|cascavel ENTREE sortie.glb camo=fardc|m23 [tris=N] [tex=256]
Sources, auteurs et licences : modeles_sources/vehicules/telecharges/LISEZMOI.md"""
import bpy, sys, os, math, tempfile
import numpy as np
from mathutils import Vector, Matrix
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vehicule_libre as VL, rigide_psp as R
a = sys.argv[sys.argv.index('--') + 1:]; QUOI, ENTREE, SORTIE = a[:3]; OPT = dict(x.split('=', 1) for x in a[3:])
CAMO = OPT.get('camo', 'fardc'); TEX = int(OPT.get('tex', 256)); GRAINE = {'fardc': 11, 'm23': 29}[CAMO]
#           longueur voulue (m), triangles, avant retourné, matériaux : nom -> (fichier, traitement, taille)
FICHE = {
    'hilux':    dict(long=5.25, tris=3600, tourne=True),
    'kamaz':    dict(long=7.10, tris=4600, tourne=False),
    'mi24':     dict(long=15.4, tris=3900, tourne=False, corps='Body_lambert1_0'),
    'uh60':     dict(long=15.2, tris=5200, tourne=False, corps='Object_8', recul=2.8),
    'cascavel': dict(long=6.40, tris=900, tourne=False),
}[QUOI]
FICHE['tris'] = int(OPT.get('tris', FICHE['tris']))
lisse, bruit = VL.lisse, R.bruit
PEINTURES = {'fardc': ((92, 100, 62), (58, 72, 42), (124, 104, 68), (40, 42, 32)), 'm23': ((150, 136, 104), (118, 104, 74), (96, 92, 62), (70, 62, 48))}
def camouflage(h, w, ech=3, nom=None):
    C = [np.array(c, np.float32) / 255 for c in PEINTURES[nom or CAMO]]; p = np.broadcast_to(C[0], (h, w, 3)).copy()
    for k, (c, s) in enumerate(zip(C[1:], (.54, .60, .67))): b = bruit(h, w, ech + k, GRAINE + 11 * k); p += (c - p) * lisse(s - .015, s + .015, b)[..., None]
    f1, f2 = bruit(h, w, 26, GRAINE + 50), bruit(h, w, 70, GRAINE + 51)
    return np.clip(p * (.84 + .20 * f1 + .14 * f2)[..., None], 0, 1)
def poussiere(im, force=.35):
    h, w = im.shape[:2]; b = bruit(h, w, 7, GRAINE + 70) * .6 + bruit(h, w, 40, GRAINE + 71) * .4
    return im + (np.array((150, 120, 86)) / 255 - im) * (force * lisse(.35, .8, b))[..., None]
def sat(im): return im.max(2) - im.min(2)

def peindre(nom, im):
    """texture d'origine (h, w, 3) -> texture du jeu"""
    h, w = im.shape[:2]; L = im.mean(2)
    if QUOI == 'hilux' and nom == '126':
        im[int(h * .36):int(h * .53), int(w * .04):int(w * .32)] = .1; im[int(h * .90):int(h * .985), int(w * .47):int(w * .79)] = (.16, .15, .13); im[int(h * .84):int(h * .885), int(w * .58):int(w * .68)] = (.13, .14, .16)   # marque et plaques effacées
        L = im.mean(2)
        corps = np.zeros((h, w), bool); corps[:int(h * .795)] = True; corps[:, int(w * .945):] = True; relief = np.clip(.92 + (L - .1) * .8, .6, 1.25)
        out = im.copy(); c = poussiere(camouflage(h, w, 4) * relief[..., None], .45); out[corps] = c[corps]; bas = ~corps; out[bas] = poussiere(im * .9 + .03, .25)[bas]; return out
    if QUOI == 'hilux': return poussiere(np.where(sat(im)[..., None] > .5, im * .45, im * .85 + .04), .35)
    if QUOI == 'kamaz':
        if nom == 'Glasses': return np.clip(np.array((52, 62, 66)) / 255 * (.55 + .75 * L[..., None]) + .10 * lisse(.45, .75, L)[..., None], 0, 1)
        if nom == 'Wheels': return np.clip(im * .82, 0, 1)
        g = L[..., None] / max(L.mean(), .05); cible = {'fardc': {'Bed_Top': (112, 116, 80), 'hull': (92, 98, 60), 'material': (88, 94, 58)}, 'm23': {'Bed_Top': (128, 114, 84), 'hull': (112, 98, 70), 'material': (104, 92, 66)}}[CAMO][nom]
        t = np.clip(np.array(cible) / 255 * (.35 + .65 * g), 0, 1); r = im * 1.12 * .45 + t * .55
        if nom != 'Bed_Top': c = camouflage(h, w, 5) * (.45 + .55 * g); r = r * .55 + c * .45
        return np.clip(poussiere(r, .30), 0, 1)
    if QUOI == 'mi24':   # peinture d'hiver (blanc, gris, bleu ciel) -> deux verts et un brun ; dessous gris clair ; détails gardés
        bleu = (im[..., 2] > im[..., 0] + .06); clair = (sat(im) < .24) & (L > .30) & ~bleu; r = im * .82; k = camouflage(h, w, 4, 'fardc') * (.45 + .85 * L)[..., None]
        r[clair] = k[clair]; b2 = (np.array((116, 124, 116)) / 255) * (.55 + .7 * L)[..., None]; r[bleu] = b2[bleu]; return np.clip(poussiere(r, .14), 0, 1)
    if QUOI == 'uh60':
        from numpy.lib.stride_tricks import sliding_window_view
        y0, x0 = int(h * .05), int(w * .37); im[y0:int(h * .23), x0:int(w * .84)] = im[int(h * .03), int(w * .45)]; L = im.mean(2)   # inscriptions américaines effacées
        base = im[int(h * .5), int(w * .30)]; corps = np.abs(im - base).max(2) < .045; k = camouflage(h, w, 5, 'fardc'); r = np.clip(im * 1.7 + .03, 0, 1); r[corps] = k[corps]; return poussiere(r, .16)
    if QUOI == 'cascavel':
        g = (L / L.mean())[..., None]; k = camouflage(h, w, 5, 'fardc'); m = (L > .38)[..., None]; r = np.where(m, k * (.35 + .65 * g), im * .85); return np.clip(poussiere(r, .30), 0, 1)
    return im

DOS = tempfile.mkdtemp()
def texture(nom, fichier):
    im = Image.open(fichier).convert('RGB'); im = im.resize((min(im.width, 1024), min(im.height, 1024)), Image.LANCZOS)
    A = np.asarray(im, np.float32).copy() / 255; T = TEX if nom not in PETITES else PETITES[nom]
    B = Image.fromarray((np.clip(peindre(nom, A), 0, 1) * 255).astype(np.uint8)).resize((T, T), Image.LANCZOS); f = os.path.join(DOS, nom + '.png'); B.save(f); return f
PETITES = {'Glasses': 64, 'Wheels': 256, '128': 128}

# ------------------------------------------------------------ lecture
bpy.ops.wm.read_factory_settings(use_empty=True)
(bpy.ops.import_scene.fbx if ENTREE.endswith('.fbx') else bpy.ops.import_scene.gltf)(filepath=ENTREE); bpy.context.view_layer.update()
D = os.path.dirname(ENTREE); T = os.path.join(D, 'textures')
FICHIERS = {'hilux': {'126': T + '/Material_126_baseColor.jpeg', '128': T + '/Material_128_baseColor.jpeg'}, 'kamaz': {k: T + '/%s_baseColor.png' % k for k in ('Bed_Top', 'Glasses', 'Wheels', 'hull', 'material')},
            'mi24': {'corps': T + '/lambert1_baseColor.png'}, 'uh60': {'corps': T + '/UH60M_diffuse.png'}, 'cascavel': {'corps': D + '/BaseColor.png'}}[QUOI]
UNIS = {'noir': (34, 33, 31), 'verre': (44, 54, 60), 'metal': (92, 90, 84), 'phare': (220, 212, 180), 'interieur': (58, 56, 48), 'rouge': (120, 28, 22)}
def mat_de(o, nm):
    if QUOI == 'hilux':
        if '126' in nm: return '126'
        if '128' in nm: return '128'
        return 'verre' if '129' in nm else 'metal' if '07' in nm else 'noir'
    return nm if QUOI == 'kamaz' else 'corps'
objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']; TRI = []   # triangles : (sommets, normales, uv, matière, objet)
tot = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs); ratio = min(1, FICHE['tris'] / tot)
for o in objs:
    me = o.data.copy(); me.transform(o.matrix_world); k = ratio
    if o.matrix_world.to_3x3().determinant() < 0: me.flip_normals()
    if QUOI == 'kamaz': k = {'hull': .55, 'Wheels': .42, 'Bed_Top': 1.0, 'material': .62, 'Glasses': 1}[o.material_slots[0].material.name] * ratio / .55
    if QUOI == 'hilux' and 'Cylinder' in o.name: k = min(1, ratio * .75)
    me = VL.alleger(me, min(k, 1)) if k < .999 else me
    try: me.set_sharp_from_angle(angle=math.radians(38))
    except Exception: pass
    for p in me.polygons: p.use_smooth = True
    me.calc_loop_triangles(); ul = me.uv_layers.active.data if me.uv_layers else None; cn = me.corner_normals
    for lt in me.loop_triangles:
        nm = me.materials[lt.material_index].name if me.materials and me.materials[lt.material_index] else ''
        TRI.append(([me.vertices[i].co.copy() for i in lt.vertices], [Vector(cn[l].vector) for l in lt.loops], [tuple(ul[l].uv) if ul else (0, 0) for l in lt.loops], mat_de(o, nm), o.name))
# ------------------------------------------------------------ mise en place : avant vers -Y (Blender), longueur vraie, posé au sol
corps = [t for t in TRI if FICHE.get('corps') in (None, t[4])]; P = np.array([p[:] for t in corps for p in t[0]]); mn, mx = P.min(0), P.max(0)
ech = FICHE['long'] / (mx[1] - mn[1]); tous = np.array([p[:] for t in TRI for p in t[0]]); bas = tous[:, 2].min()
M = Matrix.Translation(Vector((0, FICHE.get('recul', 0), 0))) @ Matrix.Rotation(math.pi if FICHE['tourne'] else 0, 4, 'Z') @ Matrix.Scale(ech, 4) @ Matrix.Translation(Vector((-(mn[0] + mx[0]) / 2, -(mn[1] + mx[1]) / 2, -bas))); Mr = M.to_3x3().normalized()
TRI = [([M @ p for p in v], [(Mr @ n).normalized() for n in ns], uv, m, o) for v, ns, uv, m, o in TRI]
if QUOI == 'cascavel': TRI = [t for t in TRI if max(p.z for p in t[0]) < 3.05]   # antenne coupée court (une ligne d'un pixel qui scintille)
# ------------------------------------------------------------ os : essieux ou rotors
noms, tetes = ['Racine'], [(0, 0, 0)]
def centre(f):
    Q = np.array([p[:] for t in TRI if f(t) for p in t[0]]); return (Q.min(0) + Q.max(0)) / 2, Q
os_de = lambda t: 0
if QUOI in ('hilux', 'kamaz', 'cascavel'):
    if QUOI == 'cascavel': ess = [float(v) for v in OPT.get('essieux', '-2.0,0.1,1.7').split(',')]; rr = .62; roue = lambda t: all(abs(p.x) > .82 and p.z < 1.35 for p in t[0]) and any(math.hypot(sum(p.y for p in t[0]) / 3 - e, sum(p.z for p in t[0]) / 3 - rr) < rr * 1.04 for e in ess); ys = ess; H = [rr] * 3
    else:
        roue = (lambda t: 'Cylinder' in t[4]) if QUOI == 'hilux' else (lambda t: t[3] == 'Wheels' and all(abs(p.x) > .55 for p in t[0]))
        y = np.array([sum(p.y for p in t[0]) / 3 for t in TRI if roue(t)]); srt = np.sort(y); ys = [g for g in np.split(srt, np.where(np.diff(srt) > .16)[0] + 1) if len(g) > 40]; ys = [(g.min() + g.max()) / 2 for g in ys]; H = []
        for e in ys: q = [p.z for t in TRI if roue(t) for p in t[0] if abs(p.y - e) < .6]; H.append((min(q) + max(q)) / 2)
        if QUOI == 'kamaz' and len(ys) < 3: raise SystemExit('essieux trouvés : %s' % ys)
    for i, (e, h) in enumerate(zip(ys, H)): noms.append('Roue%d' % i); tetes.append((0, float(e), float(h)))
    print('essieux', [tuple(round(v, 2) for v in t) for t in tetes[1:]])
    os_de = lambda t: 0 if not roue(t) else 1 + int(np.argmin([abs(sum(p.y for p in t[0]) / 3 - e) for e in ys]))
else:
    gr, ar = ('Top_Rotor_lambert1_0', 'Tail_Rotor_lambert1_0') if QUOI == 'mi24' else ('Object_10', 'Object_4')
    for n, o in (('Rotor', gr), ('RotorAr', ar)):
        c, Q = centre(lambda t: t[4] == o); noms.append(n)
        if n == 'Rotor': r = np.hypot(Q[:, 0] - c[0], Q[:, 1] - c[1]); c[:2] = Q[r < 1.0][:, :2].mean(0)   # l'axe, pas le milieu des pales
        tetes.append(tuple(float(v) for v in c))
    print('rotors', [tuple(round(v, 2) for v in t) for t in tetes[1:]]); os_de = lambda t: 1 if t[4] == gr else 2 if t[4] == ar else 0
# ------------------------------------------------------------ drapeaux (axe, x, y, z, largeur, hauteur) et pièces ajoutées
class Sac: pass
A = VL.Assemblage(); A.v, A.n, A.uv, A.z, A.os = [t[0] for t in TRI], [t[1] for t in TRI], [t[2] for t in TRI], [(t[3],) for t in TRI], [os_de(t) for t in TRI]
def geo(g, z): n0 = len(A.v); A.geo(g, 0, {k: (z.get(k, 'metal'),) for k in ('acier', 'noir', 'olive_sombre', 'bois', 'toile', 'caoutchouc', 'jaune')}); return n0
if QUOI == 'hilux':   # benne : plancher de planches à la hauteur du plateau du jeu (1,05 m), caisses de munitions
    g = R.Geo(); Y = float(OPT.get('plancher', 1.05))
    for k in range(6): g.boite((-1.45, -.60 + k * .24, Y - .02), .82, .115, .02, 'bois')
    g.boite((-2.0, .5, Y + .14), .2, .16, .14, 'olive_sombre'); g.boite((-2.0, -.45, Y + .12), .17, .2, .12, 'olive_sombre'); g.transformer(Matrix.Rotation(-math.pi / 2, 4, 'Z')); geo(g, {'bois': 'bois', 'olive_sombre': 'caisse'})
if QUOI == 'uh60':    # soute : plancher, cloisons, banc
    g = R.Geo(); g.boite((.2, 0, float(OPT.get('plancher', .80)) - .06), 1.25, 1.10, .06, 'acier'); g.transformer(Matrix.Rotation(-math.pi / 2, 4, 'Z')); geo(g, {'acier': 'metal'})
UNIS.update(bois=(104, 78, 52), caisse=(74, 80, 52))
if OPT.get('logo'):
    for q in OPT['logo'].split(';'): v = q.split(','); VL.drapeau(A, [float(x) for x in v[1:4]], v[0], float(v[4]), float(v[5]), 3, 2)
# ------------------------------------------------------------ sortie : une matière par texture ; les couleurs unies partagent une petite palette avec le drapeau
pal = np.zeros((64, 64, 3), np.float32); cases = list(UNIS); pos = {}
for i, k in enumerate(cases): x, y = (i % 4) * 8, (i // 4) * 8; pal[y:y + 8, x:x + 8] = np.array(UNIS[k]) / 255 * (.92 + .16 * bruit(8, 8, 4, i)[..., None]); pos[k] = ((x + 4) / 64, (y + 4) / 64)
tmp = np.zeros((256, 256, 3), np.float32); VL.cases(tmp); x, y = VL.rect('drapeau'); pal[32:64, 32:64] = tmp[y:y + 32, x:x + 32]
Image.fromarray((np.clip(pal[::-1], 0, 1) * 255).astype(np.uint8)).save(os.path.join(DOS, 'pal.png'))
col = VL.ombrage(A, {'hilux': 1.0, 'kamaz': 1.5, 'cascavel': 1.2}.get(QUOI, .6), force=.55); n = len(A.v)
me = bpy.data.meshes.new('vehicule'); me.from_pydata([tuple(p) for t in A.v for p in t], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(n)]); ul = me.uv_layers.new(name='UVMap'); ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
mats = {}
def matiere(nom, f):
    m = bpy.data.materials.new(nom); m.use_nodes = True; it = m.node_tree.nodes.new('ShaderNodeTexImage'); it.image = bpy.data.images.load(f); it.image.pack(); m.node_tree.links.new(it.outputs['Color'], m.node_tree.nodes['Principled BSDF'].inputs['Base Color']); me.materials.append(m); mats[nom] = len(me.materials) - 1
utiles = {z[0] for z in A.z}
for nom, f in FICHIERS.items():
    if nom in utiles: matiere(nom, texture(nom, f))
matiere('palette', os.path.join(DOS, 'pal.png'))
for i in range(n):
    z = A.z[i]
    if z[0] in mats: uv = A.uv[i]; me.polygons[i].material_index = mats[z[0]]
    else:
        me.polygons[i].material_index = mats['palette']
        uv = [(.5 + (1 + 30 * q[0]) / 64, .5 + (1 + 30 * q[1]) / 64) for q in A.uv[i]] if z[0] == 'drapeau' else [pos.get(z[0], pos['metal'])] * 3
    for k in range(3): ul.data[3 * i + k].uv = uv[k]; ca.data[3 * i + k].color = (*col[i][k], 1)
for p in me.polygons: p.use_smooth = True
me.normals_split_custom_set([tuple(m) for t in A.n for m in t]); me.color_attributes.active_color = ca
for o in list(bpy.context.scene.objects): bpy.data.objects.remove(o)
ob = bpy.data.objects.new('vehicule', me); bpy.context.scene.collection.objects.link(ob); ao = R.armature(noms, tetes); gr = {o: [] for o in noms}
for i in range(n): gr[noms[A.os[i]]] += [3 * i, 3 * i + 1, 3 * i + 2]
R.lier(ob, ao, gr)
for pb in ao.pose.bones: pb.rotation_mode = 'QUATERNION'
VL.clip_repos(ao, 'Repos')
if QUOI in ('mi24', 'uh60'): VL.clip_voler(ao, 'Voler')
else: VL.clip_rouler(noms[1:])(ao, 'Rouler')
bpy.ops.export_scene.gltf(filepath=SORTIE, export_format='GLB', export_yup=True, export_animations=True, export_animation_mode='ACTIONS', export_vertex_color='ACTIVE', export_force_sampling=True)
Q = np.array([p[:] for t in A.v for p in t]); print('TRIANGLES', QUOI, CAMO, n, 'boîte', Q.min(0).round(2), Q.max(0).round(2))
