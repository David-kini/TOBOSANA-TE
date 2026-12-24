#!/usr/bin/env python3
"""Convertit un personnage .glb (squelette + animations) au format MKM de MAKILA PSP.

Fichier MKM (petit-boutiste) :
  'MKM1', nb_sommets u32, nb_index u32, nb_parties u32, nb_os u32, nb_textures u32, nb_clips u32
  sommets : x y z nx ny nz (6 f32), couleur u32 (ABGR), os0 os1 (2 u8), poids0 (u16 0..65535)  -> 32 octets
  (les textures du modèle d'origine sont « cuites » en couleurs de sommets : aucune texture à charger)
  index : u16
  parties : debut u32, nombre u32, texture i32 (-1 = couleur), couleur u32 (ABGR)
  textures : taille u16, taille u16, pixels RGBA4444 (u16)
  clips : nom 16 octets, nb_images u16, ips u16 (images/s), boucle u16, _ u16, puis nb_images x nb_os x 12 f32 (matrice 3x4 de peau)
Usage : glb_vers_psp.py entree.glb sortie.mkm --clips Attente,Marche --tex 64 [--variante patrick|m23] [--teinte-peau]
"""
import os
import argparse, json, struct, math
import numpy as np
from PIL import Image
import io

ap = argparse.ArgumentParser()
ap.add_argument('entree'); ap.add_argument('sortie')
ap.add_argument('--clips', required=True)
ap.add_argument('--tex', type=int, default=64)
ap.add_argument('--ips', type=int, default=10)
ap.add_argument('--variante', default='')
ap.add_argument('--col', action='store_true', help='tient le col et le haut du vêtement au buste (sinon les épaules levées le déchirent autour du cou)')
ap.add_argument('--carrure', action='store_true', help='v1.6 : ramène le haut de la veste à 2 cm de la peau (elle flottait 7 cm au-dessus : épaules de carton vues de dos)')
ap.add_argument('--col-large', type=float, default=0.09, help='v1.6 : demi-largeur (m) de la zone de veste tenue au buste')
ap.add_argument('--epaules', type=float, default=0.0, help='v1.6 : part (0..1) dont les clavicules levées redescendent vers le repos ; les bras sont recalculés pour que les mains gardent leur place sur l\'arme')
ap.add_argument('--influences', type=int, default=2, help='os par sommet (2 par défaut ; 4 = épaules, coudes et bassin plus souples, même format et même coût dans le jeu)')
ap.add_argument('--armes', action='store_true', help='24/12 : fusil et machette dans le même fichier ; numéro d\'arme (1 fusil, 2 machette) dans l\'octet haut de nb_os de chaque partie')
ap.add_argument('--sans-doigts', action='store_true', help='24/12 : version éloignée : doigts, orteils et mâchoire suivent la main, le pied et la tête (deux fois moins de parties à animer)')
ap.add_argument('--vue-fps', action='store_true', help='mains + fusil seulement, animations centrées sur la tête (vue 1re personne)')
ap.add_argument('--tex-psp', type=int, default=0, help='taille des petites textures PSP (0 = couleurs de sommets seulement, format MKM2)')
ap.add_argument('--tex-natif', action='store_true', help='--tex-psp est un maximum : les petites images ne sont pas agrandies')
ap.add_argument('--eclaircir', type=float, default=1.0, help='multiplie les couleurs (lisibilité sur le petit écran)')
ap.add_argument('--ombrage', action='store_true', help='multiplie par les couleurs de sommets du glb (COLOR_0 : ombrage cuit des véhicules)')
ap.add_argument('--textures-dir', default='')
ap.add_argument('--hauteur', type=float, default=0.0, help='mise à l\'échelle pour que le personnage fasse cette hauteur (m)')
a = ap.parse_args()

b = open(a.entree, 'rb').read()
lj = struct.unpack('<I', b[12:16])[0]
J = json.loads(b[20:20 + lj])
bin_ = b[20 + lj + 8:]
CT = {5120: 'i1', 5121: 'u1', 5122: 'i2', 5123: 'u2', 5125: 'u4', 5126: 'f4'}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}

def acc(i):
    x = J['accessors'][i]
    bv = J['bufferViews'][x['bufferView']]
    dt = np.dtype(CT[x['componentType']])
    n = NC[x['type']]
    off = bv.get('byteOffset', 0) + x.get('byteOffset', 0)
    stride = bv.get('byteStride', 0)
    cnt = x['count']
    if stride and stride != dt.itemsize * n:
        raw = np.frombuffer(bin_, dtype=np.uint8, count=stride * (cnt - 1) + dt.itemsize * n, offset=off)
        arr = np.stack([np.frombuffer(raw[k * stride:k * stride + dt.itemsize * n].tobytes(), dtype=dt) for k in range(cnt)])
    else:
        arr = np.frombuffer(bin_, dtype=dt, count=cnt * n, offset=off).reshape(cnt, n)
    arr = arr.astype(np.float32)
    if x.get('normalized'):
        arr = arr / {'u1': 255.0, 'u2': 65535.0, 'i1': 127.0, 'i2': 32767.0}[CT[x['componentType']]]
    return arr

nodes = J['nodes']
parent = [-1] * len(nodes)
for i, n in enumerate(nodes):
    for c in n.get('children', []):
        parent[c] = i

def quat_mat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]], np.float32)

def trs_mat(t, r, s):
    m = np.eye(4, dtype=np.float32)
    m[:3, :3] = quat_mat(r) * np.array(s, np.float32)[None, :]
    m[:3, 3] = t
    return m

def rest_trs(i):
    n = nodes[i]
    if 'matrix' in n:
        m = np.array(n['matrix'], np.float32).reshape(4, 4).T
        t = m[:3, 3]; s = np.linalg.norm(m[:3, :3], axis=0); rm = m[:3, :3] / s
        # matrice -> quaternion
        tr = rm.trace()
        if tr > 0:
            S = math.sqrt(tr + 1.0) * 2; w = 0.25 * S; x = (rm[2, 1] - rm[1, 2]) / S; y = (rm[0, 2] - rm[2, 0]) / S; z = (rm[1, 0] - rm[0, 1]) / S
        else:
            k = int(np.argmax([rm[0, 0], rm[1, 1], rm[2, 2]]))
            if k == 0:
                S = math.sqrt(1 + rm[0, 0] - rm[1, 1] - rm[2, 2]) * 2; w = (rm[2, 1] - rm[1, 2]) / S; x = 0.25 * S; y = (rm[0, 1] + rm[1, 0]) / S; z = (rm[0, 2] + rm[2, 0]) / S
            elif k == 1:
                S = math.sqrt(1 + rm[1, 1] - rm[0, 0] - rm[2, 2]) * 2; w = (rm[0, 2] - rm[2, 0]) / S; x = (rm[0, 1] + rm[1, 0]) / S; y = 0.25 * S; z = (rm[1, 2] + rm[2, 1]) / S
            else:
                S = math.sqrt(1 + rm[2, 2] - rm[0, 0] - rm[1, 1]) * 2; w = (rm[1, 0] - rm[0, 1]) / S; x = (rm[0, 2] + rm[2, 0]) / S; y = (rm[1, 2] + rm[2, 1]) / S; z = 0.25 * S
        return [list(t), [x, y, z, w], list(s)]
    return [list(n.get('translation', [0, 0, 0])), list(n.get('rotation', [0, 0, 0, 1])), list(n.get('scale', [1, 1, 1]))]

REST = [rest_trs(i) for i in range(len(nodes))]

def globals_for(pose):
    G = [None] * len(nodes)
    def g(i):
        if G[i] is None:
            t, r, s = pose[i]
            m = trs_mat(t, r, s)
            G[i] = m if parent[i] < 0 else g(parent[i]) @ m
        return G[i]
    for i in range(len(nodes)):
        g(i)
    return G

skin = J['skins'][0]
joints = skin['joints']
jindex = {n: k for k, n in enumerate(joints)}
ibm = acc(skin['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)

# variantes (même logique que SoldatFardc dans Godot, simplifiée)
CACHER = {'patrick': {'Casque', 'Gilet', 'GiletSimple'}, 'm23': {'GiletSimple', 'VesteTorse'}}.get(a.variante, set())
TEX_NOEUD = {}
if a.variante == 'patrick':
    TEX_NOEUD = {'Veste': 'civil_carreaux_bleu.jpg', 'VesteTorse': 'civil_carreaux_bleu.jpg', 'Pantalon': 'civil_jean.jpg'}

# images embarquées / externes
def image_pil(img_idx):
    im = J['images'][img_idx]
    if 'bufferView' in im:
        bv = J['bufferViews'][im['bufferView']]
        data = bin_[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']]
        return Image.open(io.BytesIO(data)).convert('RGBA')
    import os
    return Image.open(os.path.join(os.path.dirname(a.entree), im['uri'])).convert('RGBA')

textures = []   # (w,h,bytes)
TEXP = []       # textures PSP : (taille, niveaux, clut)
TEXP_CLE = {}
def tex_psp(cle, img):
    if cle in TEXP_CLE: return TEXP_CLE[cle]
    from PIL import ImageEnhance
    t = min(a.tex_psp, img.width) if a.tex_natif else a.tex_psp   # --tex-natif : --tex-psp devient un maximum (une image plus petite garde sa taille)
    im = ImageEnhance.Color(img.convert('RGB')).enhance(1.1).resize((t, t), Image.LANCZOS)
    pal = im.quantize(256, method=Image.Quantize.MEDIANCUT)
    niveaux = []; tt = t
    while tt >= 8 and len(niveaux) < 4:
        lv = im.resize((tt, tt), Image.BOX) if tt != t else im
        niveaux.append(np.asarray(lv.quantize(palette=pal, dither=Image.Dither.NONE), np.uint8)); tt //= 2
    pp = (pal.getpalette()[:768] + [0] * 768)[:768]
    clut = [0xff000000 | (pp[3 * i + 2] << 16) | (pp[3 * i + 1] << 8) | pp[3 * i] for i in range(256)]
    TEXP.append((t, niveaux, clut)); TEXP_CLE[cle] = len(TEXP) - 1
    return TEXP_CLE[cle]
tex_cache = {}
def tex_de(cle, pil):
    if cle in tex_cache:
        return tex_cache[cle]
    t = a.tex
    im = pil.resize((t, t), Image.LANCZOS)
    px = np.asarray(im).astype(np.uint16)
    v = ((px[..., 0] >> 4) | ((px[..., 1] >> 4) << 4) | ((px[..., 2] >> 4) << 8) | ((px[..., 3] >> 4) << 12)).astype('<u2')
    textures.append((t, t, v.tobytes()))
    tex_cache[cle] = len(textures) - 1
    return tex_cache[cle]

G0 = globals_for(REST)
verts = []; index = []; parties = []; ARME = {}; INFL = {}   # --influences > 2 : sommet -> [(os, poids), ...]
for ni, n in enumerate(nodes):
    if 'mesh' not in n or n['name'] in CACHER:
        continue
    mesh = J['meshes'][n['mesh']]
    for p in mesh['primitives']:
        at = p['attributes']
        P = acc(at['POSITION']); N = acc(at['NORMAL']); UV = acc(at['TEXCOORD_0']) if 'TEXCOORD_0' in at else np.zeros((len(P), 2), np.float32)
        if a.carrure and n['name'] == 'Veste':
            P = P.copy(); haut = np.interp(np.abs(P[:, 0]), [0.0, 0.08, 0.10, 0.13, 0.16, 0.20, 0.25, 0.32], [1.57, 1.562, 1.545, 1.517, 1.490, 1.466, 1.446, 1.430])
            P[:, 1] = np.where(P[:, 1] > haut, haut + (P[:, 1] - haut) * 0.2, P[:, 1])
        if 'JOINTS_0' in at and 'skin' in n:
            JJ = acc(at['JOINTS_0']).astype(int); WW = acc(at['WEIGHTS_0'])
            if a.sans_doigts:
                nj = [nodes[q]['name'] for q in joints]; vers = np.arange(len(nj))
                for k_, q_ in enumerate(nj):
                    cote = 'Left' if q_.startswith('Left') else 'Right' if q_.startswith('Right') else ''
                    if cote and any(d_ in q_ for d_ in ('Index', 'Little', 'Middle', 'Ring', 'Thumb')): vers[k_] = nj.index(cote + 'Hand')
                    elif cote and 'Toe' in q_: vers[k_] = nj.index(cote + 'Foot')
                JJ = vers[JJ]; WF = np.zeros((len(JJ), len(nj)), np.float32); np.add.at(WF, (np.arange(len(JJ))[:, None], JJ), WW)
                JJ = np.argsort(-WF, axis=1)[:, :4]; WW = np.take_along_axis(WF, JJ, 1)
            ordre = np.argsort(-WW, axis=1)
            j0 = np.take_along_axis(JJ, ordre[:, :1], 1)[:, 0]; j1 = np.take_along_axis(JJ, ordre[:, 1:2], 1)[:, 0]
            w0 = np.take_along_axis(WW, ordre[:, :1], 1)[:, 0]; w1 = np.take_along_axis(WW, ordre[:, 1:2], 1)[:, 0]
            tot = np.maximum(w0 + w1, 1e-6); w0 = w0 / tot
            if a.col and n['name'] in ('Veste', 'VesteTorse', 'Humain', 'Gilet', 'GiletSimple'):
                jc = next(k for k, q in enumerate(joints) if nodes[q]['name'] == 'UpperChest'); liss = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
                tete = {k for k, q in enumerate(joints) if nodes[q]['name'] in ('Neck', 'Head')}
                u = (1 - liss((np.abs(P[:, 0]) - a.col_large) / 0.12)) * liss((P[:, 1] - 1.30) / 0.10) * 0.9
                u = np.where(np.isin(j0, list(tete)), 0, u)   # la peau du cou suit le cou
                autre = np.where(j0 == jc, j1, j0); wa = np.where(j0 == jc, 1 - w0, w0); part = np.where((j0 == jc) | (j1 == jc), 1 - wa, 0)
                nu = np.maximum(u, part * (1 - u) + u); touche = u > 0.02
                j0 = np.where(touche, jc, j0); j1 = np.where(touche, autre, j1); w0 = np.where(touche, nu, w0)
        else:
            # objet rigide (fusil, casque) : rattaché à l'os parent le plus proche ; sommets ramenés dans l'espace de liaison
            k = ni
            while k >= 0 and k not in jindex:
                k = parent[k]
            jj = jindex.get(k, 0)
            M = np.linalg.inv(ibm[jj]) @ np.linalg.inv(G0[joints[jj]]) @ G0[ni]   # repère de liaison
            M = G0[ni] if k < 0 else np.linalg.inv(ibm[jj]) @ (np.linalg.inv(G0[joints[jj]]) @ G0[ni])
            P = (M[:3, :3] @ P.T).T + M[:3, 3]; N = (M[:3, :3] @ N.T).T
            j0 = np.full(len(P), jj); j1 = j0; w0 = np.ones(len(P), np.float32)
        if a.influences > 2 and 'JOINTS_0' in at and 'skin' in n:
            Wn = WW / np.maximum(WW.sum(1, keepdims=True), 1e-6)
            for k in range(len(P)):
                l = sorted(((int(q), float(v)) for q, v in zip(JJ[k], Wn[k]) if v > 0.02), key=lambda t: -t[1])[:a.influences]; st = sum(v for _, v in l); INFL[len(verts) + k] = [(q, v / st) for q, v in l]
        I = acc(p['indices']).astype(int)[:, 0]
        base = len(verts)
        mat = J['materials'][p['material']] if 'material' in p else {}
        pbr = mat.get('pbrMetallicRoughness', {})
        colf = np.array(pbr.get('baseColorFactor', [1, 1, 1, 1]), np.float32)
        img = None
        if n['name'] in TEX_NOEUD and a.textures_dir:
            img = Image.open(a.textures_dir + '/' + TEX_NOEUD[n['name']]).convert('RGBA'); colf = np.ones(4, np.float32)
        elif 'baseColorTexture' in pbr:
            img = image_pil(J['textures'][pbr['baseColorTexture']['index']]['source'])
        tid = -1
        if img is not None and a.tex_psp:
            cle = TEX_NOEUD.get(n['name']) or ('img', pbr['baseColorTexture']['index'])
            tid = tex_psp(cle, img)
            C = np.tile(colf, (len(P), 1))
        elif img is not None:
            # moyenne de la texture autour du point UV (image réduite à 32 px : couleur moyenne locale, sans bruit)
            pt = np.asarray(img.resize((32, 32), Image.BOX)).astype(np.float32) / 255.0
            uu = (np.mod(UV[:, 0], 1.0) * 31).astype(int); vv = (np.mod(UV[:, 1], 1.0) * 31).astype(int)
            C = pt[vv, uu] * colf[None, :]
        else:
            C = np.tile(colf, (len(P), 1))
        C = C.copy(); C[:, :3] *= a.eclaircir
        if a.ombrage and 'COLOR_0' in at: C[:, :3] *= acc(at['COLOR_0'])[:, :3]
        C = np.clip(C, 0, 1)
        for k in range(len(P)):
            c = (C[k] * 255).astype(int)
            abgr = (255 << 24) | (int(c[2]) << 16) | (int(c[1]) << 8) | int(c[0])
            verts.append((P[k][0], P[k][1], P[k][2], N[k][0], N[k][1], N[k][2], abgr, int(j0[k]), int(j1[k]), int(round(float(w0[k]) * 65535)), float(UV[k][0]), float(UV[k][1]), tid)); ARME[len(verts) - 1] = {'Fusil': 1, 'Machette': 2}.get(n['name'], 0) if a.armes else 0
        debut = len(index)
        index.extend((I + base).tolist())
        parties.append((debut, len(I), -1, 0xffffffff))


if a.col:   # col rabattu : bande autour du cou (ouverte devant), même tissu que la veste, tenue par le buste et le cou
    noms_j = [nodes[q]['name'] for q in joints]; jc, jn = noms_j.index('UpperChest'), noms_j.index('Neck'); iv = [k for k, n in enumerate(nodes) if n.get('name') == 'Veste' and 'mesh' in n][0]
    pv = J['meshes'][nodes[iv]['mesh']]['primitives'][0]
    zc = 0.0
    tv = TEXP_CLE.get(TEX_NOEUD.get('Veste')) if TEX_NOEUD.get('Veste') else TEXP_CLE.get(('img', J['materials'][pv['material']]['pbrMetallicRoughness']['baseColorTexture']['index']))
    rangs = [(1.425, 0.172, 0.178, 1.0), (1.492, 0.138, 0.152, 0.85), (1.552, 0.098, 0.122, 0.45), (1.540, 0.080, 0.100, 0.45)]   # hauteur, demi-largeur, demi-profondeur derrière (devant : 70 %), part du buste
    NS = 18; base = len(verts)
    for y, rx, rz, w in rangs:
        for k in range(NS + 1):
            t = math.radians(38 + 284 * k / NS)   # 0 = devant ; ouverture de 76 degrés
            nx, nz = math.sin(t), math.cos(t); verts.append((rx * nx, y - 0.018 * max(0, nz), zc + rz * nz * (0.7 if nz > 0 else 1), nx * 0.8, 0.6, nz * 0.8, 0xffffffff, jc, jn, int(w * 65535), k * 0.045, y * 2.2, tv if tv is not None else -1))
    for r in range(len(rangs) - 1):
        for k in range(NS):
            q = base + r * (NS + 1) + k; w_ = q + NS + 1
            for tri in ((q, q + 1, w_ + 1), (q, w_ + 1, w_)):
                A_, B_, C_ = (np.array(verts[i][:3]) for i in tri); index.extend(tri if np.cross(B_ - A_, C_ - A_) @ np.array(verts[tri[0]][3:6]) > 0 else tri[::-1])
if a.ombrage:   # véhicules : sommets identiques (position, normale, couleur, uv, os) fusionnés
    vu = {}; rem = []; nv = []
    for v in verts:
        k = (round(v[0], 3), round(v[1], 3), round(v[2], 3), round(v[3], 1), round(v[4], 1), round(v[5], 1), v[6] & 0xf0f0f0, v[7], round(v[10], 3), round(v[11], 3), v[12])
        if k not in vu: vu[k] = len(nv); nv.append(v)
        rem.append(vu[k])
    verts = nv; index = [rem[i] for i in index]
# --- découpage en parties de 8 os au plus : la PSP anime le personnage elle-même (GU_WEIGHTS, 8 matrices d'os)
NB_OS_PARTIE = 8
tris = [tuple(index[i:i + 3]) for i in range(0, len(index), 3)]
if a.vue_fps:
    noms = [nodes[j]['name'] for j in joints]
    garder = {k for k, n in enumerate(noms) if n == 'Arme' or 'Hand' in n or 'LowerArm' in n or any(d in n for d in ('Index', 'Little', 'Middle', 'Ring', 'Thumb'))}
    tris = [t for t in tris if all(verts[k][7] in garder for k in t)]
    print('vue fps : triangles gardés', len(tris))
def os_du_tri(t):
    s = set()
    for k in t:
        v = verts[k]
        if k in INFL: s.update(q for q, _ in INFL[k]); continue
        s.add(v[7])
        if v[9] < 65535: s.add(v[8])
    return s
# tri des triangles par os principal pour que les parties restent compactes
tris.sort(key=lambda t: (verts[t[0]][12], verts[t[0]][7], verts[t[0]][8]))
parts = []
restant = tris
while restant:
    os_p = set(); dedans = []; dehors = []
    for t in restant:
        o = os_du_tri(t)
        if not dedans: tex_p = verts[t[0]][12]; arme_p = ARME.get(t[0], 0)
        if verts[t[0]][12] == tex_p and ARME.get(t[0], 0) == arme_p and len(os_p | o) <= NB_OS_PARTIE:
            os_p |= o; dedans.append(t)
        else:
            dehors.append(t)
    parts.append((sorted(os_p), dedans, tex_p, arme_p))
    restant = dehors
out_parts = []
for os_p, ptris, tex_p, arme_p in parts:
    loc = {o: i for i, o in enumerate(os_p)}
    remap = {}; pv = []; pi = []
    for t in ptris:
        for k in t:
            if k not in remap:
                v = verts[k]
                w = [0] * 8
                w0 = v[9] / 65535.0
                if k in INFL:
                    for q, x in INFL[k]: w[loc[q]] += x
                else: w[loc[v[7]]] += w0
                if k not in INFL and v[9] < 65535: w[loc[v[8]]] += 1.0 - w0
                wb = [int(round(x * 128)) for x in w]   # 8 bits : 128 = 1.0 sur la PSP
                d = 128 - sum(wb); wb[int(np.argmax(w))] += d
                remap[k] = len(pv)
                pv.append((wb, v[6], v[3:6], v[0:3], v[10:12]))
            pi.append(remap[k])
    out_parts.append((os_p, pv, pi, tex_p, arme_p))
print('parties', len(out_parts), 'sommets', sum(len(p[1]) for p in out_parts), 'triangles', len(index) // 3)

def mat_quat(m):
    m = m / np.linalg.norm(m, axis=0); q = np.empty(4); t = m.trace()
    if t > 0: S = math.sqrt(t + 1) * 2; q[:] = ((m[2, 1] - m[1, 2]) / S, (m[0, 2] - m[2, 0]) / S, (m[1, 0] - m[0, 1]) / S, 0.25 * S)
    else:
        i = int(np.argmax(np.diag(m))); j, k = (i + 1) % 3, (i + 2) % 3; S = math.sqrt(1 + m[i, i] - m[j, j] - m[k, k]) * 2
        q[i] = 0.25 * S; q[3] = (m[k, j] - m[j, k]) / S; q[j] = (m[j, i] + m[i, j]) / S; q[k] = (m[k, i] + m[i, k]) / S
    return q
def entre(u, v):   # rotation (3x3) qui amène la direction u sur v
    u = u / np.linalg.norm(u); v = v / np.linalg.norm(v); c = float(u @ v); w = np.cross(u, v)
    K = np.array([[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)
def baisser_epaules(pose, part):
    """clavicules vers le repos, puis bras replacés (deux os) : mains et arme ne bougent pas"""
    noms = [n.get('name') for n in nodes]; G = globals_for(pose); I_ = noms.index
    for cote in ('Left', 'Right'):
        cl, ha, av, ma = (I_(cote + x) for x in ('Shoulder', 'UpperArm', 'LowerArm', 'Hand'))
        q0, q1 = np.array(pose[cl][1], float), np.array(REST[cl][1], float); q1 = q1 if q0 @ q1 >= 0 else -q1
        q = q0 * (1 - part) + q1 * part; pose[cl][1] = list(q / np.linalg.norm(q))
        cible, Rmain, coude0 = G[ma][:3, 3].astype(float), G[ma][:3, :3].astype(float), G[av][:3, 3].astype(float)
        H = globals_for(pose); A = H[ha][:3, 3].astype(float)
        L1 = np.linalg.norm(H[av][:3, 3] - H[ha][:3, 3]); L2 = np.linalg.norm(H[ma][:3, 3] - H[av][:3, 3])
        d = cible - A; D = min(np.linalg.norm(d), (L1 + L2) * 0.999); d /= np.linalg.norm(d)
        x = (L1 * L1 - L2 * L2 + D * D) / (2 * D); h = math.sqrt(max(0.0, L1 * L1 - x * x))
        p = coude0 - A; p -= d * (p @ d); p /= np.linalg.norm(p) + 1e-9   # le coude reste du même côté
        coude = A + d * x + p * h
        Rha = entre(H[av][:3, 3].astype(float) - A, coude - A) @ H[ha][:3, :3]; par = H[parent[ha]][:3, :3]
        pose[ha][1] = list(mat_quat(np.linalg.inv(par) @ Rha)); H = globals_for(pose)
        Rav = entre(H[ma][:3, 3].astype(float) - H[av][:3, 3], cible - H[av][:3, 3]) @ H[av][:3, :3]
        pose[av][1] = list(mat_quat(np.linalg.inv(H[ha][:3, :3]) @ Rav)); H = globals_for(pose)
        pose[ma][1] = list(mat_quat(np.linalg.inv(H[av][:3, :3]) @ Rmain))
    return G
ECART_MAINS = [0.0]
# animations : matrices de peau échantillonnées
clips = []
anims = {an['name']: an for an in J['animations']}
for nom in a.clips.split(','):
    if nom not in anims:
        print('clip absent :', nom); continue
    an = anims[nom]
    pistes = {}
    duree = 0.0
    for ch in an['channels']:
        s = an['samplers'][ch['sampler']]
        T = acc(s['input'])[:, 0]; V = acc(s['output'])
        duree = max(duree, float(T[-1]))
        pistes[(ch['target']['node'], ch['target']['path'])] = (T, V)
    nb = max(1, int(round(duree * a.ips)))
    images = []
    for f in range(nb):
        t = f / a.ips
        pose = [list(map(list, r)) for r in REST]
        for (node, path), (T, V) in pistes.items():
            if t <= T[0]: v = V[0]
            elif t >= T[-1]: v = V[-1]
            else:
                k = int(np.searchsorted(T, t) - 1); u = (t - T[k]) / max(T[k + 1] - T[k], 1e-6)
                if path == 'rotation':
                    q0 = V[k]; q1 = V[k + 1]
                    if np.dot(q0, q1) < 0: q1 = -q1
                    v = q0 * (1 - u) + q1 * u; v = v / np.linalg.norm(v)
                else:
                    v = V[k] * (1 - u) + V[k + 1] * u
            idx = {'translation': 0, 'rotation': 1, 'scale': 2}.get(path)
            if idx is not None:
                pose[node][idx] = list(v)
        avant = baisser_epaules(pose, a.epaules) if a.epaules > 0 and not any(x in nom for x in ('Death', 'HitReaction')) else None
        G = globals_for(pose)
        if avant:
            for c_ in ('LeftHand', 'RightHand', 'Arme'):
                k_ = [n.get('name') for n in nodes].index(c_); ECART_MAINS[0] = max(ECART_MAINS[0], float(np.linalg.norm(G[k_][:3, 3] - avant[k_][:3, 3])))
        mats = [(G[joints[k]] @ ibm[k]) for k in range(len(joints))]
        if a.vue_fps:
            tete = G[[n['name'] for n in nodes].index('Head')][:3, 3]
            if os.environ.get('POS_MAIN') and len(images) == 0:
                for nn in ('Arme', 'RightHand', 'LeftHand'):
                    print('POS', nom, nn, np.round(G[[n['name'] for n in nodes].index(nn)][:3, 3] - tete, 3))
                R = G[[n['name'] for n in nodes].index('Arme')][:3, :3]
                for dd in ([0, 0.35, 0.94], [0, 0, 1], [0, 1, 0], [1, 0, 0]): print('DIR', nom, dd, np.round(R @ np.array(dd, np.float32), 3))
            T = np.eye(4, dtype=np.float32); T[:3, 3] = -tete
            mats = [T @ m for m in mats]
        mats = [m[:3, :4] for m in mats]
        images.append(np.stack(mats))
    clips.append((nom, nb, 0 if any(x in nom for x in ('Death','Chute','HitReaction','Touche','changer')) else 1, np.stack(images).astype('<f4')))
    print('clip', nom, nb, 'images')


pos = np.array([v[:3] for v in verts], np.float32)
if a.epaules > 0: print('épaules : écart maximal des mains et de l\'arme %.4f m' % ECART_MAINS[0])
print('hauteur %.2f' % (pos[:, 1].max() - pos[:, 1].min()))
with open(a.sortie, 'wb') as o:
    m3 = a.tex_psp > 0
    o.write((b'MKM3' if m3 else b'MKM2') + struct.pack('<4I', len(out_parts), len(joints), len(clips), len(TEXP) if m3 else 0))
    if m3:
        for t, niveaux, clut in TEXP:
            o.write(struct.pack('<4H', t, t, len(niveaux), 0) + struct.pack('<256I', *clut))
            for lv in niveaux: o.write(lv.tobytes())
    for os_p, pv, pi, tex_p, arme_p in out_parts:
        ids = list(os_p) + [0] * (8 - len(os_p))
        o.write(struct.pack('<8B3H', *ids, len(os_p) | arme_p << 8, len(pv), len(pi)))
        o.write(struct.pack('<h', tex_p if m3 else -1))
        for wb, c, nn, pp, uv in pv:
            if m3: o.write(struct.pack('<8B2fI6f', *wb, uv[0], uv[1], c, *nn, *pp))
            else: o.write(struct.pack('<8BI6f', *wb, c, *nn, *pp))
        o.write(np.array(pi, '<u2').tobytes())
        if len(pi) % 2: o.write(b'\0\0')
    for nom, nb, boucle, m in clips:
        o.write(nom.encode()[:15].ljust(16, b'\0') + struct.pack('<4H', nb, a.ips, boucle, 0))
        o.write(m.tobytes())
import os
print('taille', os.path.getsize(a.sortie) // 1024, 'Ko')
