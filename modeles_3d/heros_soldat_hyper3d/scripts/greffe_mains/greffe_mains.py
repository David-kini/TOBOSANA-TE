# Greffe des mains Human ZBuilder sur une COPIE de Patrick (héros 55k). L'original n'est jamais écrit.
import bpy, bmesh, sys, os, numpy as np
from mathutils import Vector, Matrix
SRC_P = '/tmp/w/v12/projet/models/heros_complet_peau_corrigee.glb'
SRC_Z = '/mnt/project-files/modeles_3d/human_zbuilder_v1/rig/humain_rig.glb'
OUT = sys.argv[sys.argv.index('--') + 1]
CUT = float(os.environ.get('CUT', '-0.012'))  # plan de coupe : 1,2 cm avant l'articulation du poignet, côté avant-bras
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC_P)
PA = bpy.data.objects['Armature']; P = bpy.data.objects['model']
ico = [o for o in bpy.data.objects if o.name.startswith('Icosphere')]
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=SRC_Z)
ZA = bpy.data.objects['Squelette']; Z = bpy.data.objects['Humain']
for o in bpy.data.objects:
    if o not in before and o not in (ZA, Z): bpy.data.objects.remove(o)
DOIGT = {'Index': 'Index', 'Middle': 'Middle', 'Ring': 'Ring', 'Little': 'Pinky'}
SEG = {'Proximal': 1, 'Intermediate': 2, 'Distal': 3}
TH = {'Metacarpal': 1, 'Proximal': 2, 'Distal': 3}
def nomP(zn):
    for S in ('Left', 'Right'):
        if not zn.startswith(S): continue
        r = zn[len(S):]
        if r == 'Hand': return S + 'Hand'
        if r == 'LowerArm': return S + 'ForeArm'
        if r == 'UpperArm': return S + 'Arm'
        for d, dp in DOIGT.items():
            for sg, k in SEG.items():
                if r == d + sg: return f'{S}Hand{dp}{k}'
        for sg, k in TH.items():
            if r == 'Thumb' + sg: return f'{S}HandThumb{k}'
    return None
def bones_main(S): return [b.name for b in PA.data.bones if b.name.startswith(S + 'Hand')]
def hand_frame(arm, S, names):
    B = arm.data.bones; M = arm.matrix_world
    w = M @ B[names['hand']].head_local
    ax = (M @ B[names['mid']].head_local - w).normalized()
    lat = (M @ B[names['idx']].head_local) - (M @ B[names['lit']].head_local)
    lat = (lat - ax * lat.dot(ax)).normalized()
    nrm = ax.cross(lat).normalized()
    return w, Matrix((ax, lat, nrm)).transposed()  # colonnes = axes
def poids(obj):
    gi = {g.index: g.name for g in obj.vertex_groups}
    return [{gi[g.group]: g.weight for g in v.groups} for v in obj.data.vertices]
WP = poids(P); WZ = poids(Z)
def dominant_main(wd, S, prefz):
    s = sum(w for n, w in wd.items() if n.startswith(prefz))
    return s
rapport = []
nouvelles_pos = {}
for S in ('Right', 'Left'):
    wP, RP = hand_frame(PA, S, {'hand': S + 'Hand', 'mid': S + 'HandMiddle1', 'idx': S + 'HandIndex1', 'lit': S + 'HandPinky1'})
    wZ, RZ = hand_frame(ZA, S, {'hand': S + 'Hand', 'mid': S + 'MiddleProximal', 'idx': S + 'IndexProximal', 'lit': S + 'LittleProximal'})
    axP = RP.col[0]; axZ = RZ.col[0]
    # longueur de la main (poignet → bout des doigts) mesurée sur chaque maillage
    vP = [P.matrix_world @ v.co for i, v in enumerate(P.data.vertices) if dominant_main(WP[i], S, S + 'Hand') > 0.5]
    vZ = [Z.matrix_world @ v.co for i, v in enumerate(Z.data.vertices) if sum(w for n, w in WZ[i].items() if n.startswith(S) and (n.endswith('Hand') or any(n.startswith(S + d) for d in list(DOIGT) + ['Thumb']))) > 0.5]
    LP = max((v - wP).dot(axP) for v in vP); LZ = max((v - wZ).dot(axZ) for v in vZ)
    s = LP / LZ
    R = RP @ RZ.transposed()
    T = Matrix.Translation(wP) @ R.to_4x4() @ Matrix.Scale(s, 4) @ Matrix.Translation(-wZ)
    rapport.append(f'{S}: longueur main Patrick {LP:.3f} m, ZBuilder {LZ:.3f} m, échelle {s:.3f}, sommets main Patrick {len(vP)}, ZBuilder {len(vZ)}')
    # nouvelles positions des os des doigts = articulations ZBuilder transformées
    for b in ZA.data.bones:
        n = nomP(b.name)
        if n and n.startswith(S + 'Hand') and n != S + 'Hand':
            nouvelles_pos[n] = T @ (ZA.matrix_world @ b.head_local)
            nouvelles_pos['_tail_' + n] = T @ (ZA.matrix_world @ b.tail_local)
    nouvelles_pos['_T_' + S] = T; nouvelles_pos['_w_' + S] = (wP, axP)
print('\n'.join(rapport))
# 1) déplacer les os des doigts de Patrick (translation pure : orientation et roulis conservés)
bpy.context.view_layer.objects.active = PA; bpy.ops.object.mode_set(mode='EDIT')
eb = PA.data.edit_bones
for n in [b.name for b in eb if b.name.startswith(('RightHand', 'LeftHand')) and b.name not in ('RightHand', 'LeftHand')]:
    eb[n].use_connect = False
# axe Z d'origine (côté paume : une rotation +X plie le doigt vers Z) mémorisé avant de toucher aux os
zorig = {n: eb[n].z_axis.copy() for n in nouvelles_pos if not n.startswith('_')}
inv = PA.matrix_world.inverted()
for n, p in nouvelles_pos.items():
    if n.startswith('_'): continue
    b = eb[n]; hp = inv @ p
    # queue = articulation suivante de la même chaîne (ou bout de l'os ZBuilder pour la dernière phalange)
    k = int(n[-1]); suiv = n[:-1] + str(k + 1)
    tp = inv @ (nouvelles_pos[suiv] if suiv in nouvelles_pos else nouvelles_pos['_tail_' + n])
    b.head = hp; b.tail = tp
    if os.environ.get('ROLL', '1') == '1':
        z = zorig[n] - b.y_axis * zorig[n].dot(b.y_axis)
        b.align_roll(z.normalized())
bpy.ops.object.mode_set(mode='OBJECT')
# 2) préparer la main ZBuilder : copie, transformée, poids renommés, coupée au poignet
def couper(bm, w, ax, garder_avant, rayon=0.13, filtre=None):
    geom = [f for f in bm.faces if (f.calc_center_median() - w).length < rayon and (filtre is None or all(filtre(v) for v in f.verts))]
    edges = list({e for f in geom for e in f.edges}); verts = list({v for f in geom for v in f.verts})
    res = bmesh.ops.bisect_plane(bm, geom=geom + edges + verts, plane_co=w + ax * CUT, plane_no=ax)
    dele = [f for f in bm.faces if (f.calc_center_median() - w).length < rayon + 0.05 and (filtre is None or all(filtre(v) for v in f.verts)) and ((f.calc_center_median() - (w + ax * CUT)).dot(ax) > 0) == garder_avant]
    bmesh.ops.delete(bm, geom=dele, context='FACES')
uvP = P.data.uv_layers.active.name
mains = []
for S in ('Right', 'Left'):
    T = nouvelles_pos['_T_' + S]; wP, axP = nouvelles_pos['_w_' + S]
    H = Z.copy(); H.data = Z.data.copy(); bpy.context.collection.objects.link(H)
    H.modifiers.clear(); H.parent = None; H.matrix_world = Matrix.Identity(4)
    H.data.transform(T @ Z.matrix_world)
    # ne garder que la main : sommets pondérés main/doigts/avant-bras proche
    bm = bmesh.new(); bm.from_mesh(H.data)
    dl = bm.verts.layers.deform.verify()
    gi = {g.index: g.name for g in H.vertex_groups}
    keep = set()
    for v in bm.verts:
        d = v[dl]; s = sum(w for g, w in d.items() if gi[g].startswith(S) and (gi[g].endswith(('Hand', 'LowerArm')) or any(gi[g].startswith(S + x) for x in ['Index', 'Middle', 'Ring', 'Little', 'Thumb'])))
        if s > 0.3 and (v.co - wP).length < 0.35: keep.add(v)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v not in keep], context='VERTS')
    bm.to_mesh(H.data); bm.free()
    # allègement (budget ~+3 000 triangles au total) avant la coupe, pour que le bord reste dans le plan
    RATIO = float(os.environ.get('RATIO', '0.4'))
    if H.data.shape_keys: H.shape_key_clear()
    if RATIO < 1:
        md = H.modifiers.new('dec', 'DECIMATE'); md.ratio = RATIO; md.use_collapse_triangulate = False
        bpy.context.view_layer.objects.active = H; bpy.ops.object.modifier_apply(modifier='dec')
    bm = bmesh.new(); bm.from_mesh(H.data)
    couper(bm, wP, axP, garder_avant=False)  # garde la partie au-delà du poignet (côté doigts)
    bm.to_mesh(H.data); bm.free()
    # renommer les groupes vers les os de Patrick
    for g in list(H.vertex_groups):
        n = nomP(g.name)
        if n: g.name = n
        else: H.vertex_groups.remove(g)
    if H.data.uv_layers: H.data.uv_layers[0].name = uvP
    mains.append(H)
# 3) couper la main d'origine de Patrick au même plan
bm = bmesh.new(); bm.from_mesh(P.data)
dlP = bm.verts.layers.deform.verify(); giP = {g.index: g.name for g in P.vertex_groups}
for S in ('Right', 'Left'):
    wP, axP = nouvelles_pos['_w_' + S]
    # seulement la peau du bras/de la main (jamais le pantalon ou le gilet voisins)
    def du_bras(v, S=S):
        return sum(wt for g, wt in v[dlP].items() if giP[g].startswith(S + 'Hand') or giP[g] == S + 'ForeArm') > 0.5
    couper(bm, wP, axP, garder_avant=True, rayon=0.26, filtre=du_bras)
bm.to_mesh(P.data); bm.free()
# 4) couleur de peau : gain par canal entre l'avant-bras de Patrick et la main ZBuilder
def moy_couleur(obj, sel):
    me = obj.data; img = None
    for n in obj.active_material.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image and 'normal' not in n.image.name and 'metal' not in n.image.name: img = n.image; break
    W, Hh = img.size; px = np.array(img.pixels[:]).reshape(Hh, W, 4)
    uv = me.uv_layers.active.data; cols = []
    for poly in me.polygons:
        if not sel(poly): continue
        for li in poly.loop_indices:
            u, v = uv[li].uv; cols.append(px[min(Hh - 1, max(0, int(v * Hh))), min(W - 1, max(0, int(u * W))), :3])
    return np.mean(cols, axis=0), img, len(cols)
cP = []; 
for S in ('Right', 'Left'):
    wP, axP = nouvelles_pos['_w_' + S]
    c, imgP, n = moy_couleur(P, lambda p: -0.06 < (P.matrix_world @ p.center - wP).dot(axP) - CUT < -0.005 and (P.matrix_world @ p.center - wP).length < 0.09)
    cP.append(c)
cP = np.mean(cP, axis=0)
cZ = np.mean([moy_couleur(H, lambda p: True)[0] for H in mains], axis=0)
gain = cP / cZ
print('couleur avant-bras Patrick', cP.round(3), 'main ZBuilder', cZ.round(3), 'gain', gain.round(3))
imgZ = moy_couleur(mains[0], lambda p: True)[1]
nimg = bpy.data.images.new('peau_mains_patrick', imgZ.size[0], imgZ.size[1])
px = np.array(imgZ.pixels[:]).reshape(-1, 4); px[:, :3] = np.clip(px[:, :3] * gain, 0, 1); nimg.pixels = px.ravel().tolist()
nimg.filepath_raw = '/tmp/pg/peau_mains_patrick.png'; nimg.file_format = 'PNG'; nimg.save()
mat = bpy.data.materials.new('peau_mains'); mat.use_nodes = True
bsdf = mat.node_tree.nodes['Principled BSDF']; tex = mat.node_tree.nodes.new('ShaderNodeTexImage'); tex.image = nimg
mat.node_tree.links.new(tex.outputs['Color'], bsdf.inputs['Base Color']); bsdf.inputs['Roughness'].default_value = 0.55
for H in mains: H.data.materials.clear(); H.data.materials.append(mat)
# 5) joindre et souder les poignets (pont entre les deux boucles du plan de coupe)
bpy.ops.object.select_all(action='DESELECT')
for H in mains: H.select_set(True)
P.select_set(True); bpy.context.view_layer.objects.active = P
bpy.ops.object.join()
bm = bmesh.new(); bm.from_mesh(P.data)
idx_peau = [i for i, m in enumerate(P.data.materials) if m.name == 'peau_mains'][0]
for S in ('Right', 'Left'):
    wP, axP = nouvelles_pos['_w_' + S]; pc = wP + axP * CUT
    bord = [e for e in bm.edges if e.is_boundary and all(abs((v.co - pc).dot(axP)) < 1e-4 and (v.co - pc).length < 0.08 for v in e.verts)]
    r = bmesh.ops.bridge_loops(bm, edges=bord)
    # pont : matériau et UV de l'avant-bras (peau de Patrick) pour éviter un anneau de couleur au poignet
    uvl = bm.loops.layers.uv.active
    idx_model = [i for i, m in enumerate(P.data.materials) if m.name != 'peau_mains'][0]
    nf = set(r['faces'])
    def uv_patrick(v):
        for l in v.link_loops:
            if l.face not in nf and l.face.material_index == idx_model: return l[uvl].uv.copy()
        return None
    bordP = [v for f in nf for v in f.verts if uv_patrick(v) is not None]
    for f in nf:
        f.material_index = idx_model; f.smooth = True
        for l in f.loops:
            uv = uv_patrick(l.vert)
            if uv is None:
                vp = min(bordP, key=lambda q: (q.co - l.vert.co).length); uv = uv_patrick(vp)
            l[uvl].uv = uv
    print(S, 'pont : arêtes de bord', len(bord), 'faces créées', len(r['faces']))
bm.to_mesh(P.data); bm.free()
# poids des sommets du pont déjà portés par les deux côtés ; normales lissées
# normales au poignet : moyenne géométrique des deux côtés de la soudure (les autres normales d'origine sont gardées)
me = P.data
cn = [c.vector.copy() for c in me.corner_normals]
vn = [v.normal.copy() for v in me.vertices]
seam = set()
for S in ('Right', 'Left'):
    wP, axP = nouvelles_pos['_w_' + S]; pc = wP + axP * CUT
    for v in me.vertices:
        co = P.matrix_world @ v.co
        if abs((co - pc).dot(axP)) < 0.02 and (co - pc).length < 0.09: seam.add(v.index)
for li, l in enumerate(me.loops):
    if l.vertex_index in seam: cn[li] = vn[l.vertex_index]
me.normals_split_custom_set(cn)
print('normales lissées au poignet :', len(seam), 'sommets')
# 6) épaules / gilet : la clavicule ne pilote plus le buste (poids reportés sur Spine2 au centre du torse)
gi = {g.name: g for g in P.vertex_groups}
sp2 = gi['Spine2']
for v in P.data.vertices:
    co = P.matrix_world @ v.co
    ax = abs(co.x)
    f = 1.0 if ax < 0.10 else (0.0 if ax > 0.17 else (0.17 - ax) / 0.07)  # milieu du buste → 100 %, épaule → 0 %
    if f <= 0 or co.z < 0.15 or co.z > 0.62: continue
    for S in ('Left', 'Right'):
        g = gi[S + 'Shoulder']
        try: w = g.weight(v.index)
        except RuntimeError: continue
        if w <= 0: continue
        moved = w * f
        g.add([v.index], w - moved, 'REPLACE')
        try: w2 = sp2.weight(v.index)
        except RuntimeError: w2 = 0
        sp2.add([v.index], w2 + moved, 'REPLACE')
# 7) export (animations conservées : actions d'origine)
for o in list(bpy.data.objects):
    if o.name in ('Squelette', 'Humain'): bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=True, export_animation_mode='ACTIONS', export_apply=False, export_yup=True)
print('EXPORT', OUT)
