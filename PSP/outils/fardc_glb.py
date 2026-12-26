#!/usr/bin/env python3
"""MAKILA PSP - missions « Kivunda 2012 » : soldat des FARDC (armée congolaise) tiré du soldat M23 (soldat.glb).

Même squelette, mêmes animations que data/m23.mkm (le jeu réutilise les numéros de clips du M23) ;
ce qui change, pour qu'on le distingue du M23 sur le petit écran :
  - treillis camouflage « feuilles » vert FARDC (ASSETS/textures/soldats/fardc_feuilles*.jpg) à la place du camo M23
  - BÉRET ROUGE (bandeau noir, insigne doré à gauche) à la place du casque ; pas de gilet tactique (veste seule)
  - peau noire (texture d'origine du soldat)
Le glb d'origine n'est jamais modifié : on écrit une copie (glTF modifié directement, sans Blender, pour garder
les 68 animations et l'ordre des os tels quels).
Usage : fardc_glb.py soldat.glb sortie.glb --textures-dir ASSETS/textures/soldats [--recadrage 0.5]
  --recadrage k : on ne garde que k x k de l'image de camouflage (taches plus grosses, lisibles en 128 px)"""
import json, struct, io, argparse, math
import numpy as np
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument('entree'); ap.add_argument('sortie')
ap.add_argument('--textures-dir', required=True)
ap.add_argument('--recadrage', type=float, default=0.5)
ap.add_argument('--beret', default='0.50,0.04,0.04', help='couleur du béret (facteurs 0-1, comme les autres persos)')
ap.add_argument('--pro', action='store_true', help='soldat professionnel (mission 19) : casque et gilet verts gardés, drapeau de la RDC dans le dos, pas de béret')
a = ap.parse_args()

b = open(a.entree, 'rb').read()
lj = struct.unpack('<I', b[12:16])[0]
J = json.loads(b[20:20 + lj])
bin_ = bytearray(b[20 + lj + 8:])
CT = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}

def acc(i):
    x = J['accessors'][i]; bv = J['bufferViews'][x['bufferView']]
    dt = np.dtype(CT[x['componentType']]); n = NC[x['type']]
    off = bv.get('byteOffset', 0) + x.get('byteOffset', 0); st = bv.get('byteStride', 0) or dt.itemsize * n
    arr = np.stack([np.frombuffer(bytes(bin_[off + k * st: off + k * st + dt.itemsize * n]), dt) for k in range(x['count'])]).astype(np.float32)
    if x.get('normalized'):
        arr = arr / {'u1': 255.0, '<u2': 65535.0, 'i1': 127.0, '<i2': 32767.0}[CT[x['componentType']]]
    return arr

def ajouter_vue(data, cible=None):
    while len(bin_) % 4: bin_.append(0)
    bv = {'buffer': 0, 'byteOffset': len(bin_), 'byteLength': len(data)}
    if cible: bv['target'] = cible
    bin_.extend(data); J['bufferViews'].append(bv); return len(J['bufferViews']) - 1

def ajouter_acc(arr, type_, ct, cible=None, minmax=False):
    arr = np.ascontiguousarray(arr)
    v = ajouter_vue(arr.tobytes(), cible)
    x = {'bufferView': v, 'componentType': ct, 'count': len(arr), 'type': type_}
    if minmax: x['min'] = arr.min(0).tolist(); x['max'] = arr.max(0).tolist()
    J['accessors'].append(x); return len(J['accessors']) - 1

noeud = {n['name']: i for i, n in enumerate(J['nodes'])}

# --- 1. tenue : on retire casque et gilets (le gilet tactique et le casque sont la marque du M23 dans le jeu)
for nom in ('GiletSimple',) if a.pro else ('Casque', 'Gilet', 'GiletSimple'):
    if nom in noeud: J['nodes'][noeud[nom]].pop('mesh', None)

# --- 2. camouflage FARDC à la place du camo M23 (même image partagée par Veste, VesteTorse et Pantalon)
mat_treillis = [m['name'] for m in J['materials']].index('Treillis')
img_idx = J['textures'][J['materials'][mat_treillis]['pbrMetallicRoughness']['baseColorTexture']['index']]['source']
def camo(fichier):
    im = Image.open(a.textures_dir + '/' + fichier).convert('RGB')
    w, h = im.size; k = a.recadrage
    im = im.crop((int(w * 0.25), int(h * 0.25), int(w * 0.25 + w * k), int(h * 0.25 + h * k))).resize((512, 512), Image.LANCZOS)
    f = io.BytesIO(); im.save(f, 'JPEG', quality=92); return f.getvalue()
J['images'][img_idx] = {'name': 'fardc_feuilles', 'mimeType': 'image/jpeg', 'bufferView': ajouter_vue(camo('fardc_feuilles.jpg'))}

def ecrire():
    J['buffers'][0]['byteLength'] = len(bin_)
    js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * ((4 - len(js) % 4) % 4)
    while len(bin_) % 4: bin_.append(0)
    with open(a.sortie, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(js) + 8 + len(bin_)))
        f.write(struct.pack('<I4s', len(js), b'JSON') + js)
        f.write(struct.pack('<I4s', len(bin_), b'BIN\0') + bytes(bin_))
    print('écrit', a.sortie)

def soldat_pro():
    """casque et gilet vert FARDC (couleurs unies : pas de texture de plus), drapeau de la RDC rigide, cousu dans le dos du gilet"""
    def uni(nom, col):
        J['materials'].append({'name': nom, 'pbrMetallicRoughness': {'baseColorFactor': [*col, 1], 'metallicFactor': 0, 'roughnessFactor': .9}}); return len(J['materials']) - 1
    for nom, col in (('Casque', (.17, .20, .10)), ('Gilet', (.21, .24, .14))):
        m = uni('Pro' + nom, col)
        for pr in J['meshes'][J['nodes'][noeud[nom]]['mesh']]['primitives']: pr['material'] = m
    skin = J['skins'][J['nodes'][noeud['Gilet']]['skin']]; ibm = acc(skin['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1); os_ = noeud['UpperChest']
    G = ibm[skin['joints'].index(os_)]
    P = np.concatenate([acc(p['attributes']['POSITION']) for p in J['meshes'][J['nodes'][noeud['Gilet']]['mesh']]['primitives']])
    D = P[P[:, 2] < np.median(P[:, 2])]; X, Y0, HT = .165, 1.16, .225                      # demi-largeur, bas, hauteur (m) : lisible à 10 m sur le petit écran
    zone = D[(np.abs(D[:, 0]) < X) & (D[:, 1] > Y0) & (D[:, 1] < Y0 + HT)]; cour = np.polyfit(zone[:, 1], zone[:, 2], 1); recul = (zone[:, 2] - np.polyval(cour, zone[:, 1])).min() - .012
    print('dos du gilet : %d sommets, z %.3f à %.3f' % (len(zone), zone[:, 2].min(), zone[:, 2].max()))
    # u : 0 (hampe) -> 1 ; vu de dos, la hampe est à gauche, donc du côté +X -> l'avant du soldat est +Z, sa gauche +X : vu de dos la gauche de l'image est sa gauche
    pt = lambda u, v, d: (X - 2 * X * u, Y0 + HT * v, float(np.polyval(cour, Y0 + HT * v)) + recul - d)
    prims = []
    def ajouter(polys, m, d):
        V = []; I = []
        for p in polys:
            b0 = len(V); V += [pt(u, v, d) for u, v in p]
            for k in range(1, len(p) - 1): I += [b0, b0 + k, b0 + k + 1]
        V = np.array(V, np.float32); I = np.array(I, np.uint16).reshape(-1, 3); g = np.cross(V[I[:, 1]] - V[I[:, 0]], V[I[:, 2]] - V[I[:, 0]]); I[g[:, 2] > 0] = I[g[:, 2] > 0][:, [0, 2, 1]]
        N = np.tile(np.array([[0, .1, -.995]], np.float32), (len(V), 1))
        prims.append({'attributes': {'POSITION': ajouter_acc(V, 'VEC3', 5126, 34962, True), 'NORMAL': ajouter_acc(N, 'VEC3', 5126, 34962)}, 'indices': ajouter_acc(I.ravel(), 'SCALAR', 5123, 34963), 'material': m})
    def bande(l): return [[(0, 0), (l, 0), (1, 1 - l), (1, 1), (1 - l, 1), (0, l)]]                     # la diagonale, du bas de la hampe au haut du bout
    etoile = [[(.2, .74)] + [(.2 + r * .68 * math.cos(math.pi / 2 + k * 2 * math.pi / 5 + t), .74 + r * math.sin(math.pi / 2 + k * 2 * math.pi / 5 + t)) for r, t in ((.09, -.63), (.22, 0), (.09, .63))] for k in range(5)]
    ajouter([[(0, 0), (1, 0), (1, 1), (0, 1)]], uni('DrapeauBleu', (.02, .30, .92)), 0)
    jaune = uni('DrapeauJaune', (.95, .76, .06)); ajouter(bande(.30), jaune, .004); ajouter(etoile, jaune, .004); ajouter(bande(.20), uni('DrapeauRouge', (.72, .02, .05)), .008)
    J['meshes'].append({'name': 'Drapeau', 'primitives': prims}); J['nodes'].append({'name': 'Drapeau', 'mesh': len(J['meshes']) - 1, 'matrix': G.T.ravel().tolist()})
    J['nodes'][os_].setdefault('children', []).append(len(J['nodes']) - 1)
if a.pro: soldat_pro(); ecrire(); raise SystemExit

# --- 3. béret : maillage rigide rattaché à l'os de la tête (le convertisseur le suit comme le casque)
skin = J['skins'][0]; joints = skin['joints']
ibm = acc(skin['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
jh = joints.index(noeud['Head'])
B_tete = np.linalg.inv(ibm[jh])          # repère de liaison de la tête (espace « monde » de liaison)
# sommets de la tête : peau (Humain) liée surtout à l'os Head
hum = J['meshes'][J['nodes'][noeud['Tete' if 'Tete' in noeud else 'Humain']]['mesh']]['primitives'][0]['attributes']   # m23_v10 : tête à part
P = acc(hum['POSITION']); JJ = acc(hum['JOINTS_0']).astype(int); WW = acc(hum['WEIGHTS_0'])
wt = (WW * (JJ == jh)).sum(1)
T = P[wt > 0.6]
print('sommets de la tête', len(T))
c = (T.min(0) + T.max(0)) / 2; haut = T[:, 1].max(); r_x = (T[:, 0].max() - T[:, 0].min()) / 2; r_z = (T[:, 2].max() - T[:, 2].min()) / 2
# l'avant du soldat : +Z (nez = z max) ; sa droite = -X
print('tête : centre', c.round(3), 'sommet %.3f' % haut, 'demi-largeur %.3f profondeur %.3f' % (r_x, r_z))
yb = haut - 0.085                          # hauteur du bandeau (au-dessus des sourcils)
anneau = T[np.abs(T[:, 1] - yb) < 0.02]
cx, cz = (anneau[:, 0].max() + anneau[:, 0].min()) / 2, (anneau[:, 2].max() + anneau[:, 2].min()) / 2
rbx = (anneau[:, 0].max() - anneau[:, 0].min()) / 2 + 0.012; rbz = (anneau[:, 2].max() - anneau[:, 2].min()) / 2 + 0.012
V, N, I, M = [], [], [], []
def tri(i0, i1, i2, mat): I.append((i0, i1, i2)); M.append(mat)
SEG = 14
# bandeau : anneau étroit (cuir noir) autour du front
base = len(V)
for k in range(SEG):
    t = 2 * math.pi * k / SEG
    for dy in (-0.010, 0.012):
        V.append((cx + math.cos(t) * rbx, yb + dy, cz + math.sin(t) * rbz)); N.append((math.cos(t), 0.0, math.sin(t)))
for k in range(SEG):
    k2 = (k + 1) % SEG
    a0, a1, b0, b1 = base + 2 * k, base + 2 * k + 1, base + 2 * k2, base + 2 * k2 + 1
    tri(a0, a1, b1, 1); tri(a0, b1, b0, 1)
# calotte : profil de béret (déborde du bandeau, dessus presque plat au-dessus du crâne),
# tirée vers la droite du soldat (-X) où elle retombe sur l'oreille
PROFIL = [(1.0, 0.012), (1.20, 0.040), (1.27, 0.068), (1.14, 0.092), (0.80, 0.106), (0.40, 0.111)]
base_c = len(V)
for r, (fr, hy) in enumerate(PROFIL):
    for k in range(SEG):
        t = 2 * math.pi * k / SEG
        dx, dz = math.cos(t), math.sin(t)
        rx, rz = rbx * fr, rbz * fr * 0.97
        y = yb + hy
        if r > 0:
            d = max(0.0, -dx) * (fr / 1.27)
            rx *= 1 + 0.16 * d; y -= 0.026 * d * (1 - r / len(PROFIL)) + 0.004 * d
            y += 0.010 * max(0.0, dx) * (fr / 1.27)
        V.append((cx - (0.014 if r else 0) + dx * rx, y, cz + dz * rz))
        nh = (fr - (PROFIL[r - 1][0] if r else 1.0))
        N.append((dx * (0.6 if r < 3 else 0.3), 0.2 + 0.2 * r, dz * (0.6 if r < 3 else 0.3)))
ANN = len(PROFIL) - 1
centre = len(V); V.append((cx - 0.016, yb + 0.112, cz)); N.append((0, 1, 0))
for r in range(ANN):
    for k in range(SEG):
        k2 = (k + 1) % SEG
        a0, b0 = base_c + r * SEG + k, base_c + r * SEG + k2
        a1, b1 = a0 + SEG, b0 + SEG
        tri(a0, a1, b1, 0); tri(a0, b1, b0, 0)
for k in range(SEG):
    tri(base_c + ANN * SEG + k, centre, base_c + ANN * SEG + (k + 1) % SEG, 0)
# dessous du rebord (visible quand le béret retombe sur l'oreille) : sommets propres, normales vers le bas
sd = len(V)
for k in range(SEG):
    for src in (base + 2 * k + 1, base_c + 2 * SEG + k):
        V.append(V[src]); t = 2 * math.pi * k / SEG; N.append((0.3 * math.cos(t), -1.0, 0.3 * math.sin(t)))
for k in range(SEG):
    k2 = (k + 1) % SEG
    tri(sd + 2 * k, sd + 2 * k + 1, sd + 2 * k2 + 1, 0); tri(sd + 2 * k, sd + 2 * k2 + 1, sd + 2 * k2, 0)
# insigne doré sur le devant gauche (+X, +Z) : petit losange en relief
t0 = math.radians(62)
px, pz = cx + math.cos(t0) * rbx * 1.0, cz + math.sin(t0) * rbz * 1.0
nx, nz = math.cos(t0), math.sin(t0); tx, tz = -nz, nx
s = len(V)
for (du, dv) in ((0, 0.024), (0.016, 0.006), (0, -0.012), (-0.016, 0.006)):
    V.append((px + tx * du + nx * 0.003, yb + 0.012 + dv, pz + tz * du + nz * 0.003)); N.append((nx, 0.1, nz))
tri(s, s + 1, s + 2, 2); tri(s, s + 2, s + 3, 2)
V = np.array(V, np.float32); N = np.array(N, np.float32); N /= np.linalg.norm(N, axis=1)[:, None]
I = np.array(I, np.int64); M = np.array(M)
# orientation : chaque triangle tourné vers l'extérieur (comparé à la normale de ses sommets)
g = np.cross(V[I[:, 1]] - V[I[:, 0]], V[I[:, 2]] - V[I[:, 0]])
inv = (g * N[I].sum(1)).sum(1) < 0
I[inv] = I[inv][:, [0, 2, 1]]
print('béret : %d triangles (%d retournés)' % (len(I), inv.sum()))
r, gg, bb = [float(x) for x in a.beret.split(',')]
mats = []
for nom, col in (('Beret', [r, gg, bb, 1]), ('BeretBandeau', [0.05, 0.04, 0.04, 1]), ('BeretInsigne', [0.85, 0.66, 0.2, 1])):
    J['materials'].append({'name': nom, 'pbrMetallicRoughness': {'baseColorFactor': col, 'metallicFactor': 0, 'roughnessFactor': 0.9}})
    mats.append(len(J['materials']) - 1)
ap_ = ajouter_acc(V, 'VEC3', 5126, 34962, True); an = ajouter_acc(N, 'VEC3', 5126, 34962)
prims = []
for k in range(3):
    ii = I[M == k].astype('<u2').ravel()
    prims.append({'attributes': {'POSITION': ap_, 'NORMAL': an}, 'indices': ajouter_acc(ii, 'SCALAR', 5123, 34963), 'material': mats[k]})
J['meshes'].append({'name': 'Beret', 'primitives': prims})
# nœud enfant de la tête : sa matrice ramène l'espace de liaison (où sont donnés les sommets) dans le repère de l'os
G = np.linalg.inv(B_tete)
J['nodes'].append({'name': 'Beret', 'mesh': len(J['meshes']) - 1, 'matrix': G.T.ravel().tolist()})
J['nodes'][noeud['Head']].setdefault('children', []).append(len(J['nodes']) - 1)

ecrire()
