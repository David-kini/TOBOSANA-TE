"""Patrick, ses gestes, ses armes et ses bruits : recopiés de la prairie (PSP/prairie/data) dans les fichiers du jeu, sans rien recalculer.
data/heros.bin : squelette, gestes des trois familles d'armes du jeu (longue, courte, machette), coups de machette, chute ; tenue civile de Patrick.
data/heros_soldat.bin : seulement un habit de plus (scène du futur) : treillis, gilet et pantalon FARDC de la prairie, tête de Patrick et béret.
data/heros_armes.bin, heros_icones.bin, heros_tirs.bin : les huit armes du jeu, leurs silhouettes, la flamme.
data/sons.bin : les bruits de la prairie ajoutés à la suite de ceux du jeu.
Ce qui n'existe pas dans la prairie (la chute de celui qui meurt) vient des gestes des soldats du jeu (sources/chute.npz, extrait de gestes.npz, voir outils/soldats_prairie).
Usage : python exporter_heros.py"""
import os, struct, sys, numpy as np
ICI = os.path.dirname(os.path.abspath(__file__)); PSP = os.path.join(ICI, '..', '..'); PR = os.path.join(PSP, 'prairie'); SORTIE = os.path.join(PSP, 'data')
sys.path[:0] = [os.path.join(PR, 'outils')]
NB_OS = 20; ECH = 2.0
OS = 'Hips LeftUpperLeg LeftLowerLeg LeftFoot RightUpperLeg RightLowerLeg RightFoot Spine Chest UpperChest LeftShoulder LeftUpperArm LeftLowerArm LeftHand RightShoulder RightUpperArm RightLowerArm RightHand Neck Head'.split()
def lire(nom): return open(os.path.join(PR, 'data', nom), 'rb').read()
def ecrire(nom, b): open(os.path.join(SORTIE, nom), 'wb').write(b); print('%-20s %9d octets' % (nom, len(b)))

# ---- persos.bin : on garde les octets tels quels, élément par élément, geste par geste ----
D = lire('persos.bin'); assert D[:4] == b'PER2'; NG, NE, NP = struct.unpack_from('<3I', D, 8); ENTETE = 24 + NB_OS + 12 * NB_OS + 48 * NB_OS + 144
PERE = np.frombuffer(D, 'i1', NB_OS, 24); p = ENTETE; GESTES = []; vm = 0
for i in range(NG):
    nom = D[p:p + 12].split(b'\0')[0].decode(); nb, = struct.unpack_from('<H', D, p + 12); t = 20 + nb * 12 + nb * NB_OS * 8
    if nom.startswith('vise_march') and nom != 'vise_marche': nom = 'vise_march_' + 'cmk'[vm]; vm += 1      # douze lettres au plus dans le fichier : les trois familles portaient le même nom
    if nom == 'vise_marche': nom = 'vise_march'
    GESTES.append((nom, D[p + 12:p + t])); p += t
def saute_tex(p):
    l, h, niv, fmt = struct.unpack_from('<4H', D, p); p += 16 + (1024 if fmt == 0 else 0)
    for k in range(niv): p += (l >> k) * max(h >> k, 8) * (4 if fmt else 1)
    return p
def saute_maillage(p):
    nb, = struct.unpack_from('<H', D, p); p += 4
    for k in range(nb): q = struct.unpack_from('<4H', D, p + 8); p += 16 + (q[1] * ((q[0] >> 8) + 14) + 3 & ~3) + (q[2] * 2 + 3 & ~3)
    return p
ELEMENTS = []
for i in range(NE):
    a = p; p = saute_tex(p); tex = (a, p); m = []
    for k in range(3): b = p; p = saute_maillage(p); m.append((b, p))
    nf, = struct.unpack_from('<I', D, p); p += 4
    for k in range(nf): p = saute_maillage(p)
    ELEMENTS.append((a, p, tex, m, nf))
NOMS = [D[p + 88 * i:p + 88 * i + 24].split(b'\0')[0].decode() for i in range(NP)]; LISTES = [struct.unpack_from('<8i', D, p + 88 * i + 56)[:struct.unpack_from('<i', D, p + 88 * i + 52)[0]] for i in range(NP)]
assert p + 88 * NP == len(D)

def quat(M):
    """rotations 3x3 -> quaternions (x, y, z, w)"""
    q = np.zeros((len(M), 4)); t = np.trace(M, axis1=1, axis2=2)
    for i, m in enumerate(M):
        if t[i] > 0: s = np.sqrt(t[i] + 1) * 2; q[i] = [(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, .25 * s]
        else:
            a = int(np.argmax(np.diag(m))); b, c = (a + 1) % 3, (a + 2) % 3; s = np.sqrt(1 + m[a, a] - m[b, b] - m[c, c]) * 2
            q[i, a] = .25 * s; q[i, b] = (m[b, a] + m[a, b]) / s; q[i, c] = (m[c, a] + m[a, c]) / s; q[i, 3] = (m[c, b] - m[b, c]) / s
    return q / np.linalg.norm(q, axis=1, keepdims=True)
def geste_npz(A, clip, nom):
    N = [str(x) for x in A['noms']]; m = A['m_' + clip][:, [N.index(o) for o in OS]]; ips, boucle = A['i_' + clip]; Q = np.zeros((len(m), NB_OS, 4))
    for i, pe in enumerate(PERE): Q[:, i] = quat(m[:, i, :3, :3] if pe < 0 else np.einsum('nji,njk->nik', m[:, pe, :3, :3], m[:, i, :3, :3]))
    return nom, struct.pack('<2Hf', len(m), int(boucle), ips) + m[:, 0, :3, 3].astype('<f4').tobytes() + np.round(Q * 32767).astype('<i2').tobytes()
def per2(gestes, elements, persos):
    b = b'PER2' + struct.pack('<4If', NB_OS, len(gestes), len(elements), len(persos), ECH) + D[24:ENTETE]
    for nom, g in gestes: assert len(nom) <= 12, nom; b += nom.encode().ljust(12, b'\0') + g
    for e in elements: b += e
    for nom, gr, l in persos: b += struct.pack('<24s28sI8i', nom.encode(), gr.encode(), len(l), *(list(l) + [-1] * 8)[:8])
    return b

A = np.load(os.path.join(ICI, 'sources', 'chute.npz')); garder = [g for g in GESTES if not g[0].endswith('_k')] + [geste_npz(A, 'mort', 'mort'), geste_npz(A, 'm_mort', 'mort_m')]
civil = LISTES[0]; print('civil :', NOMS[0], civil, '| gestes :', ' '.join(g[0] for g in garder))
ecrire('heros.bin', per2(garder, [D[ELEMENTS[e][0]:ELEMENTS[e][1]] for e in civil], [(NOMS[0], 'civil', range(len(civil)))]))

# ---- la tenue de soldat : l'habit FARDC de la prairie, avec la tête de Patrick (la peau sans les mains, que le treillis a déjà) ----
def triangles(a):
    """rend (sommets : os, poids, uv, normale, position ; triangles) d'un maillage du fichier, bandes dépliées"""
    nb, = struct.unpack_from('<H', D, a); a += 4; V = []; T = []; n0 = 0
    for k in range(nb):
        os_ = D[a:a + 8]; no, ns, ni, nt = struct.unpack_from('<4H', D, a + 8); a += 16; nw = no >> 8; no &= 255; t = ns * (nw + 14)
        S = np.frombuffer(D, np.dtype([('w', 'u1', nw), ('u', '<i2', 2), ('n', 'i1', 4), ('p', '<i2', 3)]), ns, a); a += t + 3 & ~3; ix = np.frombuffer(D, '<u2', ni, a).astype(int); a += ni * 2 + 3 & ~3
        W = np.zeros((ns, NB_OS)); 
        for j in range(no): W[:, os_[j]] += S['w'][:, j] / 128
        V.append(np.c_[W, S['u'] / 32768, S['n'][:, :3] / 127, S['p'] / 32768 * ECH]); q = np.c_[ix[:-2], ix[1:-1], ix[2:]]; q[1::2] = q[1::2][:, [1, 0, 2]]; q = q[(q[:, 0] != q[:, 1]) & (q[:, 1] != q[:, 2]) & (q[:, 0] != q[:, 2])]; T.append(q + n0); n0 += ns
    return np.concatenate(V), np.concatenate(T)
import importlib.util, io
src = open(os.path.join(PR, 'outils', 'persos', 'exporter.py'), encoding='utf-8').read(); aide = {'np': np, 'struct': struct, 'ECH': ECH}      # les trois outils d'écriture de la prairie, repris tels quels (le reste de ce fichier demande Blender)
import re
for f in ('bandes', 'morceaux', 'poids8', 'ecrire_maillage'): exec(re.search(r'^def %s\(.*?(?=^\S)' % f, src, re.S | re.M).group(0), aide)
class Bloc(io.BytesIO): pass
def element(tex, maillages):
    f = Bloc(); f.write(tex); r = []
    for P, N, W, F, U in maillages: r.append(aide['ecrire_maillage'](f, P, N, W, F, U))
    f.write(struct.pack('<I', 0)); print('   ', ' ; '.join('%d morceaux %d triangles' % x[:2] for x in r)); return f.getvalue()
soldat = next(i for i in range(NP) if len(LISTES[i]) == 4); tete, haut, gilet, bas = LISTES[soldat]; print('soldat :', NOMS[soldat], LISTES[soldat])
peau = civil[1]; M = []; BRAS = [11, 12, 13, 15, 16, 17]
for a, b in ELEMENTS[peau][3]:
    V, T = triangles(a); garde = V[T][:, :, BRAS].sum(2).max(1) < .3; T = T[garde]; u, inv = np.unique(T, return_inverse=True); V = V[u]; T = inv.reshape(-1, 3); M.append((V[:, 25:28], V[:, 22:25], V[:, :20], T, V[T][:, :, 20:22]))
tex = ELEMENTS[peau][2]; E = [D[ELEMENTS[e][0]:ELEMENTS[e][1]] for e in (haut, gilet, bas)] + [element(D[tex[0]:tex[1]], M)]
tete1 = os.path.join(ICI, 'sources', 'tete_fardc_1')
if os.path.exists(tete1 + '.npz'):                             # le béret, pris sur la tête FARDC de la prairie
    import psptex; from PIL import Image
    B = np.load(tete1 + '.npz'); noms = [str(x) for x in B['noms']]; k = np.nonzero(B['piece'] == noms.index('beret'))[0]; F = B['F'][k]; u, inv = np.unique(F, return_inverse=True); F = inv.reshape(-1, 3); q = B['P'][u]; n = B['N'][u] if B['N'].shape[0] == len(B['P']) else None
    P = np.stack([q[:, 0], q[:, 2], -q[:, 1]], 1); n = np.stack([n[:, 0], n[:, 2], -n[:, 1]], 1); W = np.zeros((len(P), NB_OS)); W[:, 19] = 1; U = B['U'][k] * [1, -1] + [0, 1]
    c = np.array([-.005, 1.63, -.004]); P = c + (P - c) * [1.05, 1.03, 1.05]      # Patrick a le crâne un peu plus rond : le béret passe par-dessus ses cheveux
    im = Image.open(tete1 + '.png').convert('RGB'); h = im.size[1]; y0, y1 = max(0, int(U[..., 1].min() * h) - 2), min(h, int(U[..., 1].max() * h) + 3); im = im.crop((0, y0, im.size[0], y1)).resize((256, 128), Image.LANCZOS); U = np.clip((U * [1, h] - [0, y0]) / [1, y1 - y0], 0, 1)
    x = np.asarray(im, float) / 255; x = np.concatenate([x, np.ones((*x.shape[:2], 1))], -1); nv = psptex.niveaux(x, 4); f = Bloc(); psptex.ecrire_t8(f, nv, psptex.palette(np.concatenate([nv[0].reshape(-1, 4), nv[1].reshape(-1, 4)]), 256, 16), 1., .010); E.append(element(f.getvalue(), [(P, n, W, F, U)] * 3))
ecrire('heros_soldat.bin', per2([], E, [(NOMS[0], 'soldat', range(len(E)))]))

# ---- armes ----
G = lire('armes.bin'); assert G[:4] == b'ARM1'; n, = struct.unpack_from('<I', G, 4); p = 12; L = {}
for i in range(n):
    a = p; nom = G[p:p + 16].split(b'\0')[0].decode(); p += 16 + 4 + 23 * 4; l, h, niv, fmt = struct.unpack_from('<4H', G, p); p += 16 + (1024 if fmt == 0 else 0)
    for k in range(niv): p += (l >> k) * max(h >> k, 8) * (4 if fmt else 1)
    for k in range(3):
        np_, = struct.unpack_from('<I', G, p); p += 4
        for j in range(np_): q = struct.unpack_from('<4H', G, p + 4); p += 12 + (q[0] * 14 + 3 & ~3) + (q[1] * 2 + 3 & ~3)
    L[nom] = G[a:p]
assert p == len(G); choix = 'machette ak svd vss pompe scorpion pistolet'.split(); ecrire('heros_armes.bin', b'ARM1' + struct.pack('<If', len(choix), ECH) + b''.join(L[c] for c in choix))
def icones(b):   # la grenade et la bombe du jeu, dessinées dans les cases 15 et 16 de la planche (85 x 42) ; mêmes gris que les autres
    pal = np.frombuffer(b, np.uint8, 1024, 16).reshape(256, 4).astype(int); q = np.frombuffer(b, np.uint8, 65536, 1040).reshape(32, 16, 8, 16).transpose(0, 2, 1, 3).reshape(256, 256).copy(); S = 6
    def dessin(formes, cap, pas):      # pavés arrondis (centre, demi-tailles, arrondi, gris), vus de trois quarts ; S x S points par pixel
        L, H = 85 * S, 42 * S; G = np.zeros((H, L)); Z = np.full((H, L), -9.); s, c = np.sin(cap), np.cos(cap)
        for x0, y0, z0, ax, ay, az, e, g, rayures in formes:
            A = np.array([ax, ay, az])
            if e == 1: u, v = np.meshgrid(np.linspace(-np.pi / 2, np.pi / 2, 700), np.linspace(0, 2 * np.pi, 1400)); n = np.stack([np.cos(u) * np.cos(v), np.sin(u), np.cos(u) * np.sin(v)], -1).reshape(-1, 3); P = n * A; n = n / A; v = v.ravel(); y = P[:, 1] / ay
            else:      # les six faces d'un pavé, coins arrondis
                w = np.linspace(-1, 1, 420); a, b = [x.ravel() for x in np.meshgrid(w, w)]; F = np.concatenate([np.insert(np.stack([a, b], -1), k, s0, 1) for k in range(3) for s0 in (-1, 1)]) * A; r = e * A.min(); I = np.clip(F, r - A, A - r); n = F - I; n /= np.linalg.norm(n, axis=1, keepdims=True); P = I + n * r; v = y = P[:, 0] * 0
            n = n / np.linalg.norm(n, axis=-1, keepdims=True); X, Y, D = (x0 + P[:, 0]) * c - (z0 + P[:, 2]) * s, y0 + P[:, 1], (x0 + P[:, 0]) * s + (z0 + P[:, 2]) * c; lum = np.clip(-.42 * (n[:, 0] * c - n[:, 2] * s) + .62 * n[:, 1] + .55 * (n[:, 0] * s + n[:, 2] * c), 0, 1) * .62 + .40
            if rayures: lum = lum * np.where((abs((y * 3.5) % 1 - .5) > .42) | (abs((v / np.pi * 5) % 1 - .5) > .43), .62, 1)
            i, j = np.clip((H / 2 - Y * pas * S).astype(int), 0, H - 1).ravel(), np.clip((L / 2 + X * pas * S).astype(int), 0, L - 1).ravel(); o = np.argsort(D.ravel()); i, j, d, w = i[o], j[o], D.ravel()[o], (lum * g).ravel()[o]; k = d > Z[i, j]; i, j, d, w = i[k], j[k], d[k], w[k]; Z[i, j] = d; G[i, j] = w
        m = (Z > -9).astype(float); r = lambda x: x.reshape(42, S, 85, S).mean((1, 3)); A = r(m); return r(G * m) / np.maximum(A, 1e-6), A
    grenade = dessin([(0, -.012, 0, .031, .040, .031, 1, 205, 1), (0, .034, 0, .013, .012, .013, .4, 170, 0), (.018, .044, 0, .016, .004, .008, .4, 235, 0), (.034, .014, 0, .0035, .032, .008, .4, 235, 0), (-.022, .044, 0, .010, .010, .002, .7, 225, 0), (-.022, .044, .002, .0065, .0065, .002, .7, 40, 0)], .30, 330)
    bombe = dessin([(-.050, -.006, 0, .023, .044, .022, .22, 225, 0), (0, -.006, 0, .023, .044, .022, .22, 225, 0), (.050, -.006, 0, .023, .044, .022, .22, 225, 0), (0, -.030, .001, .077, .006, .026, .2, 90, 0), (0, .020, .001, .077, .006, .026, .2, 90, 0), (0, -.004, .024, .030, .021, .010, .2, 120, 0), (-.004, .001, .034, .017, .009, .002, .2, 250, 0), (.020, -.013, .034, .004, .004, .002, .8, 235, 0), (.026, .038, .022, .0022, .024, .002, .5, 235, 0)], .22, 330)
    for k, (g, a) in ((15, grenade), (16, bombe)):
        c = np.concatenate([np.repeat(g[..., None], 3, -1), a[..., None] * 255], -1); d = (((c[..., None, :] - pal) * [.6, .6, .6, 1.4]) ** 2).sum(-1); d[a < .02] = (pal[:, 3] * 9.) ** 2 + 1; q[k // 3 * 42:k // 3 * 42 + 42, k % 3 * 85:k % 3 * 85 + 85] = d.argmin(-1)
    return b[:1040] + q.reshape(32, 8, 16, 16).transpose(0, 2, 1, 3).tobytes()
ecrire('heros_icones.bin', icones(lire('icones.bin'))); ecrire('heros_tirs.bin', lire('tirs.bin'))

# ---- bruits : 65 dans le jeu, onze de la prairie à la suite (même ordre que dans src/son.h) ----
def sons(b):
    n, = struct.unpack_from('<I', b, 4); p = 8; r = []
    for i in range(n): k, = struct.unpack_from('<I', b, p); r.append(b[p:p + 4 + 2 * k]); p += 4 + 2 * k
    return r
c = os.path.join(SORTIE, 'sons.bin'); jeu = sons(open(c, 'rb').read())[:65]; pr = sons(lire('sons.bin')); assert len(jeu) == 65
jeu += [pr[i] for i in (16, 17, 18, 19, 0, 10, 11, 12, 13, 14, 15)]; ecrire('sons.bin', b'SON1' + struct.pack('<I', len(jeu)) + b''.join(jeu))
