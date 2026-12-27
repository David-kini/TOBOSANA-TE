"""Assemble tous les personnages pour la PSP -> data/persos.bin
squelette commun de 20 os, gestes par famille d'armes (rotations locales), textures 512 en 256 couleurs avec niveaux réduits, maillages à trois finesses
découpés en morceaux de 8 os au plus et rangés en bandes de triangles ; de près, les mains ont plusieurs formes (poignée, poing, garde-main, relâchée, serrée).
Les armes sont à part : exporter_armes.py. Usage : exporter.py sortie.bin [patrick_fin.glb]"""
import sys, os, struct, math
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [ICI, os.path.dirname(ICI)]
import numpy as np, bpy
from PIL import Image
from commun import *
from leger import alleger
import psptex
D = TRAV + '/psp/'; A = np.load(SRC + '/anim.npz'); NOMS = [str(n) for n in A['noms']]; P0 = A['P0']; IB = np.linalg.inv(A['lie'])
OS = ['Hips', 'LeftUpperLeg', 'LeftLowerLeg', 'LeftFoot', 'RightUpperLeg', 'RightLowerLeg', 'RightFoot', 'Spine', 'Chest', 'UpperChest', 'LeftShoulder', 'LeftUpperArm', 'LeftLowerArm', 'LeftHand', 'RightShoulder', 'RightUpperArm', 'RightLowerArm', 'RightHand', 'Neck', 'Head']
PERE = [-1, 0, 1, 2, 0, 4, 5, 0, 7, 8, 9, 10, 11, 12, 9, 14, 15, 16, 9, 18]; I = [NOMS.index(n) for n in OS]
VERS = np.zeros(54, int)                                      # 54 os -> 20 : les doigts suivent la main (ils ne bougent jamais), les orteils le pied
for i, n in enumerate(NOMS):
    c = [k for k, o in enumerate(OS) if o == n]; s = 'Left' if n.startswith('Left') else 'Right'; VERS[i] = c[0] if c else OS.index(s + 'Foot') if 'Toes' in n else OS.index(s + 'Hand') if any(d in n for d in ('Thumb', 'Index', 'Middle', 'Ring', 'Little')) else OS.index('RightHand') if n == 'Arme' else 0
ECH = 2.0; CIBLES = {'haut': (None, 900, 300), 'gilet': (None, 330, 110), 'bas': (None, 620, 220), 'tete': (None, 560, 190), 'tenue': (None, 1500, 480), 'peau': (None, 1150, 330)}
# nom dans le jeu, geste d'origine, part du mouvement : « surveille » tourne le buste et la tête d'un côté à l'autre, « calme » respire et bouge à peine
GESTES = [(n + x, m + x, part) for x in ('', '_c', '_m', '_k') for n, m, part in [('calme', 'repos', .14), ('surveille', 'repos', .72)] + [(n, n, 1.) for n in ('marche', 'course', 'accroupi', 'acc_marche', 'vise', 'vise_marche', 'genou', 'couche', 'rampe', 'se_coucher', 'se_lever')]]      # _c armes courtes, _m machettes, _k couteaux
GESTES += [(n + x, n + ('_m' if x == '_m' else '_c'), 1.) for x in ('_m', '_k') for n in ('coup_d', 'coup_g', 'coup_h')]
FORMES = (('Right', None), ('Right', 'poing'), ('Left', None), ('Left', 'libre'), ('Left', 'serre'))      # mains de près : poignée d'arme, poing, sous le garde-main, relâchée, serrée
G = 'SOLDAT FARDC', 'SOLDAT M23', 'M23, TERRORISTE (DINGUENE)'
PERSOS = [('Patrick', '', None, None), ('Béret noir', G[0], 'fardc', 'fardc_1'), ('Béret bleu', G[0], 'fardc', 'fardc_2'), ('Casquette', G[0], 'fardc', 'fardc_3'), ('Béret rouge', G[1], 'm23', 'm23_1'), ('Béret vert', G[1], 'm23', 'm23_2'), ('Keffieh rouge', G[1], 'm23', 'm23_3'), ('Cagoule', G[2], 'cagoule', 'cagoule'), ('Keffieh noir', G[2], 'keffieh', 'keffieh'), ('Lunettes noires', G[2], 'lunettes', 'lunettes')]


def quat(M):
    """matrices de rotation (n,3,3) -> quaternions x y z w"""
    m = M; t = np.stack([1 + m[:, 0, 0] - m[:, 1, 1] - m[:, 2, 2], 1 - m[:, 0, 0] + m[:, 1, 1] - m[:, 2, 2], 1 - m[:, 0, 0] - m[:, 1, 1] + m[:, 2, 2], 1 + m[:, 0, 0] + m[:, 1, 1] + m[:, 2, 2]], 1); k = t.argmax(1); n = np.arange(len(m)); a, b, c = m[:, 2, 1], m[:, 0, 2], m[:, 1, 0]; d, e, f = m[:, 1, 2], m[:, 2, 0], m[:, 0, 1]
    T = np.stack([np.stack([t[:, 0], c + f, b + e, a - d], 1), np.stack([c + f, t[:, 1], a + d, b - e], 1), np.stack([b + e, a + d, t[:, 2], c - f], 1), np.stack([a - d, b - e, c - f, t[:, 3]], 1)], 1); return unit(T[n, k])


def bandes(F):
    """range des triangles en bandes ; rend la suite d'indices (bandes reliées par des triangles vides)"""
    ar = {}
    for t, (a, b, c) in enumerate(F.tolist()): ar.setdefault((a, b), []).append((t, c)); ar.setdefault((b, c), []).append((t, a)); ar.setdefault((c, a), []).append((t, b))
    libre = np.ones(len(F), bool); G = F.tolist(); out = []
    def suite(t, r):
        a, b, c = G[t][r:] + G[t][:r]; s = [a, b, c]; pris = {t}; u, v = b, c; impair = True
        while True:
            q = [(k, w) for k, w in ar.get((v, u) if impair else (u, v), ()) if libre[k] and k not in pris]
            if not q: return s, pris
            k, w = q[0]; pris.add(k); s.append(w); u, v = v, w; impair = not impair
    def voisins(t): a, b, c = G[t]; return sum(any(libre[k] for k, _ in ar.get(e, ())) for e in ((b, a), (c, b), (a, c)))
    reste = set(range(len(F)))
    while reste:
        c = sorted(reste, key=lambda t: (voisins(t), t))[:3]; best = max((suite(t, r) for t in c for r in range(3)), key=lambda x: len(x[1]))
        for k in best[1]: libre[k] = False
        reste -= best[1]; s = best[0]
        if out: out += [out[-1], s[0]] if len(out) % 2 == 0 else [out[-1], out[-1], s[0]]
        out += s
    return out


def morceaux(F, W):
    """groupes de triangles qui n'utilisent pas plus de 8 os"""
    E = [frozenset(np.nonzero(W[f].any(0))[0].tolist()) for f in F]; reste = {}
    for i, e in enumerate(E): reste.setdefault(e, []).append(i)
    out = []
    while reste:
        s = set(max(reste, key=lambda e: (len(e), len(reste[e])))); 
        while True:
            c = [(len(e - s), -len(l), sorted(e)) for e, l in reste.items() if not e <= s and len(s | e) <= 8]
            if not c: break
            s |= set(min(c)[2])
        k = [e for e in reste if e <= s]; f = [i for e in k for i in reste.pop(e)]; out.append((np.array(sorted(f)), sorted(s)))
    return out


def poids8(W):
    """4 os au plus par sommet, somme exacte de 128"""
    o = np.argsort(-W, 1); V = W.copy(); np.put_along_axis(V, o[:, 4:], 0, 1); V[V < .03] = 0; V /= V.sum(1, keepdims=True); Q = np.floor(V * 128 + .5).astype(int); k = Q.argmax(1); Q[np.arange(len(Q)), k] += 128 - Q.sum(1); return Q


def angles_francs(P, F, seuil=48):
    """normale par coin : moyenne des faces voisines de même orientation (pour les objets durs)"""
    k = np.round(P / 1e-5).astype(np.int64); _, so = np.unique(k, axis=0, return_inverse=True); so = so.ravel()[F]; n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); u = unit(n); v = {}
    for i, f in enumerate(so):
        for s in f: v.setdefault(int(s), []).append(i)
    c = np.cos(np.radians(seuil)); return np.array([[unit(sum(n[j] for j in v[int(s)] if u[j] @ u[i] > c)) for s in f] for i, f in enumerate(so)])


class Element:
    """P, N en repère du jeu, W sur 20 os, F, U (v vers le bas), N par sommet ou par coin ; pres : morceau en plus (P, N, W, F, U), seulement dans la version de près"""
    def __init__(s, sorte, nom, P, N, W, F, U, img, pres=None, mains=None): s.sorte, s.nom, s.P, s.N, s.W, s.F, s.U, s.img, s.pres, s.mains = sorte, nom, P, N, W, F, U, img, pres, mains


def mains(P, N, W54, F):
    """formes des mains : pour chacune, (P, N, faces à remplacer) ; seuls les doigts changent"""
    V = {None: (P, N)}; bouge = {'Left': np.zeros(len(P), bool), 'Right': np.zeros(len(P), bool)}
    for c, f in FORMES:
        if f: T = np.einsum('nb,bij->nij', W54, A['P0_' + f] @ np.linalg.inv(P0)); p = np.einsum('nij,nj->ni', T[:, :3, :3], P) + T[:, :3, 3]; V[f] = (p, unit(np.einsum('nij,nj->ni', T[:, :3, :3], N))); bouge[c] |= np.abs(p - P).max(1) > 2e-5
    return [(*V[f], bouge[c][F].any(1)) for c, f in FORMES]


def doublure(nom, img, na=12, retrait=.016):
    """fourreau sombre sous le gilet et la veste : bouche les jours qui s'ouvrent entre le gilet, le ceinturon et les manches quand le corps bouge
    (les faces cachées de la veste sont enlevées pour gagner de la place)"""
    from mathutils import Vector; from mathutils.bvhtree import BVHTree
    p, f, k = [], [], 0; bras = [i for i, n in enumerate(NOMS) if VERS[i] in (11, 12, 13, 15, 16, 17)]
    for s in ('haut', 'gilet'): q = np.load(D + '%s_%s.npz' % (s, nom)); b = q['W'][:, bras].sum(1); p.append(np.stack([q['P'][:, 0], q['P'][:, 2], -q['P'][:, 1]], 1)); f.append(q['F'][b[q['F']].max(1) < .4] + k); k += len(q['P'])
    T = BVHTree.FromPolygons(np.concatenate(p).tolist(), np.concatenate(f).tolist()); H = np.array([.925, .985, 1.04, 1.10, 1.17, 1.24, 1.31, 1.375, 1.42]); a = np.arange(na) * 2 * np.pi / na; R = np.zeros((len(H), na)); c = np.array([0, 0, -.02])
    for i, h in enumerate(H):
        for j, t in enumerate(a):                              # rayon le plus court du voisinage : le fourreau reste toujours dessous
            r = []
            for dt in (-.2, 0, .2):
                for dh in (-.02, 0, .02):
                    d = np.array([math.sin(t + dt), 0, math.cos(t + dt)]); o = c + [0, h + dh, 0] + d * .5; m = T.ray_cast(Vector(o), Vector(-d), .46)
                    if m[0] is not None: r.append(.5 - m[3])
            R[i, j] = min(r) - retrait if r else np.nan
    for i in range(len(H)): q = ~np.isnan(R[i]); R[i] = np.where(q, R[i], np.nanmin(R[i]) if q.any() else .10)
    R = np.minimum(R, np.array([1, 1, 1, 1, 1, 1, .92, .80, .62])[:, None] * R.max(1, keepdims=True)); P = np.array([[math.sin(t) * R[i, j], h, math.cos(t) * R[i, j] - .02] for i, h in enumerate(H) for j, t in enumerate(a)]); N = unit((P - np.repeat(np.c_[0 * H, H, 0 * H - .02], na, 0)) * [1, 0, 1]); F = []
    for i in range(len(H) - 1):
        for j in range(na): x, y, z, w = i * na + j, i * na + (j + 1) % na, (i + 1) * na + (j + 1) % na, (i + 1) * na + j; F += [(x, y, z), (x, z, w)]
    q = np.load(D + 'gilet_%s.npz' % nom); d = q['P'][np.unique(q['F'][q['piece'] == list(q['noms']).index('dos')])]; x1 = np.abs(d[:, 0]).max() - .014; ha = np.linspace(d[:, 2].min() + .01, d[:, 2].max() - .012, 5)      # deux cloisons derrière les bords du panneau dorsal : plus de ciel entre le panneau et le dos
    for s in (-1, 1):
        b = len(P); bord = d[np.abs(d[:, 0]) > x1 - .03]; zf = [-np.interp(h, *(lambda o: (bord[o, 2], bord[o, 1]))(np.argsort(bord[:, 2]))) + .002 for h in ha]; P = np.concatenate([P, [[s * x1, h, z] for h, zb in zip(ha, zf) for z in (-.05, zb)]]); N = np.concatenate([N, np.tile([s * 1., 0, 0], (10, 1))])
        for i in range(4): F += [(b + 2 * i, b + 2 * i + 1, b + 2 * i + 3), (b + 2 * i, b + 2 * i + 3, b + 2 * i + 2)]
    F = np.array(F); n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); F = np.where(((n * N[F[:, 0]]).sum(1) < 0)[:, None], F[:, ::-1], F); W = np.zeros((len(P), 20)); hs = [.955, 1.075, 1.205, 1.335]
    for k, o in enumerate(('Hips', 'Spine', 'Chest', 'UpperChest')): W[:, OS.index(o)] = np.interp(P[:, 1], hs, np.eye(4)[k])
    g = np.asarray(img.convert('RGB').resize((128, 128), Image.BOX), float); m = g.mean(-1); e = np.asarray(img.convert('L'), float).reshape(128, 4, 128, 4).std((1, 3)); y, x = np.unravel_index((np.abs(m - 27) + .3 * e + 1.2 * np.clip(g[..., 0] - g[..., 1], 0, None)).argmin(), m.shape)      # un point sombre et neutre de la texture
    return P, N, W, F, np.tile([(x + .5) / 128, (y + .5) / 128], (len(F), 3, 1))


def lire(sorte, nom):
    q = np.load(D + '%s_%s.npz' % (sorte, nom)); v = lambda X: np.stack([X[:, 0], X[:, 2], -X[:, 1]], 1); P, N, W = v(q['P']), v(q['N']), np.zeros((len(q['P']), 20)); np.add.at(W.T, VERS, q['W'].T); U = q['U'].copy(); U[..., 1] = 1 - U[..., 1]; F = q['F']
    img = Image.open(D + '%s_%s.png' % (sorte, nom)).convert('RGB'); return Element(sorte, nom, P, N, W, F, U, img, doublure(nom, img) if sorte == 'haut' else None, mains(P, N, q['W'], F) if sorte == 'haut' else None)


def patrick(glb):
    """modèle v13 plus fin (pose de repos) amené dans la pose commune"""
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb); arm = next(o for o in bpy.context.scene.objects if o.type == 'ARMATURE'); arm.data.pose_position = 'REST'; bpy.context.view_layer.update(); R = {}; S = P0 @ IB
    for o in [o for o in bpy.context.scene.objects if o.type == 'MESH' and o.name != 'Fusil' and o.data.materials and len(o.vertex_groups)]:
        me = o.data; M = np.array(o.matrix_world); me.calc_loop_triangles()
        P = np.array([v.co[:] for v in me.vertices]) @ M[:3, :3].T + M[:3, 3]; P = np.stack([P[:, 0], P[:, 2], -P[:, 1]], 1); F = np.array([t.vertices[:] for t in me.loop_triangles]); L = np.array([t.loops[:] for t in me.loop_triangles]); uv = np.empty(len(me.loops) * 2, 'f4'); me.uv_layers[0].data.foreach_get('uv', uv); U = uv.reshape(-1, 2)[L].astype(float); U[..., 1] = 1 - U[..., 1]
        N = np.array([c.vector[:] for c in me.corner_normals]); n = np.zeros((len(P), 3)); np.add.at(n, L.ravel() * 0 + F.ravel(), N[L.ravel()]); N = unit(n) @ M[:3, :3].T; N = unit(np.stack([N[:, 0], N[:, 2], -N[:, 1]], 1)); W = np.zeros((len(P), 54)); g = [x.name for x in o.vertex_groups]
        for v in me.vertices:
            for x in v.groups: W[v.index, NOMS.index(g[x.group])] = x.weight
        W /= W.sum(1, keepdims=True); T = np.einsum('nb,bij->nij', W, S); P = np.einsum('nij,nj->ni', T[:, :3, :3], P) + T[:, :3, 3]; N = unit(np.einsum('nij,nj->ni', T[:, :3, :3], N)); w = np.zeros((len(P), 20)); np.add.at(w.T, VERS, W.T); m = me.materials[0]; k = 'peau' if o.name in ('Tete', 'Mains') else 'tenue'
        im = next(x.image for x in m.node_tree.nodes if x.type == 'TEX_IMAGE' and any(l.to_socket.name == 'Base Color' for l in x.outputs[0].links)); a = np.empty(im.size[0] * im.size[1] * 4, 'f4'); im.pixels.foreach_get(a); a = (a.reshape(im.size[1], im.size[0], 4)[::-1, :, :3].clip(0, 1) * 255).round().astype(np.uint8); dire('Patrick', o.name, len(F), 'triangles', k, a.shape)
        q = R.setdefault(k, [[], [], [], [], [], 0, a, []]); q[7].append(W); q[0].append(P); q[1].append(N); q[2].append(w); q[3].append(F + q[5]); q[4].append(U); q[5] += len(P)
    return [Element(k, 'patrick', *(np.concatenate(x) for x in q[:5]), Image.fromarray(q[6]), None, mains(np.concatenate(q[0]), np.concatenate(q[1]), np.concatenate(q[7]), np.concatenate(q[3])) if k == 'peau' else None) for k, q in R.items()]


def finesse(e, cible):
    """version allégée d'un élément"""
    if cible is None and e.pres: a, b = (e.P, e.N, e.W, e.F + 0, e.U), e.pres; return (*(np.concatenate([a[k], b[k]]) for k in range(3)), np.concatenate([a[3], b[3] + len(e.P)]), np.concatenate([a[4], b[4]]))
    if cible is None or len(e.F) <= cible: return e.P, e.N, e.W, e.F, e.U
    p, f, u = alleger(e.P, e.F, cible, None, e.U); d, i = cKDTree(e.P).query(p, k=4); w = 1 / np.maximum(d, 1e-5) ** 2; w /= w.sum(1, keepdims=True); N = e.N if e.N.ndim == 2 else None; n = unit((N[i] * w[..., None]).sum(1) + .4 * normales(p, f)) if N is not None else angles_francs(p, f, 60); return p, n, (e.W[i] * w[..., None]).sum(1), f, u


def ecrire_maillage(f, P, N, W, F, U):
    """rend (morceaux, triangles, indices, octets)"""
    Q = poids8(W); C = np.arange(len(F) * 3).reshape(-1, 3); fp = F.reshape(-1); n = N[fp] if N.ndim == 2 else N.reshape(-1, 3); u = np.clip(np.round(U.reshape(-1, 2) * 32768), 0, 32767).astype(int); p = np.clip(np.round(P[fp] / ECH * 32768), -32767, 32767).astype(int); n = np.clip(np.round(n * 127), -127, 127).astype(int); K = np.c_[Q[fp], u, n, p]; S, inv = np.unique(K, axis=0, return_inverse=True); T = inv.ravel()[C]; T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]; M = morceaux(T, S[:, :20] > 0); f.write(struct.pack('<HH', len(M), len(T))); ni = 0; d0 = f.tell()
    for g, os_ in M:
        t = T[g]; ids = []; r = {}; b = bandes(t)
        for k in b:
            if k not in r: r[k] = len(ids); ids.append(k)
        v = S[ids]; nw = max(2, (len(os_) + 1) // 2 * 2); w = np.zeros((len(v), nw), np.uint8); w[:, :len(os_)] = v[:, os_]; assert (w.sum(1) == 128).all(); s = np.zeros(len(v), np.dtype([('w', 'u1', nw), ('u', '<i2', 2), ('n', 'i1', 4), ('p', '<i2', 3)])); s['w'] = w; s['u'] = v[:, 20:22]; s['n'][:, :3] = v[:, 22:25]; s['p'] = v[:, 25:28]; ix = np.array([r[k] for k in b], '<u2')
        f.write(struct.pack('<8B4H', *(os_ + [0] * 8)[:8], len(os_) | nw << 8, len(v), len(ix), len(g)))
        for o in (s.tobytes(), ix.tobytes()): f.write(o + b'\0' * (-len(o) % 4))
        ni += len(ix)
    return len(M), len(T), ni, f.tell() - d0


def bloc(e, sortie):
    """texture et trois maillages d'un élément, prêts à être recopiés dans persos.bin"""
    with open(sortie + '.tmp', 'wb') as f:
        im = np.asarray(e.img, float) / 255; im = np.concatenate([im, np.ones((*im.shape[:2], 1))], -1); nv = psptex.niveaux(im, 5 if im.shape[0] >= 512 else 4); px = np.concatenate([nv[0].reshape(-1, 4), nv[1].reshape(-1, 4)])
        if e.sorte == 'tete':                                  # la peau compte davantage dans les 256 couleurs : sinon un keffieh blanc et rouge prend toute la palette et le nez vire au rose
            r, g, b = px[:, 0] + 1e-4, px[:, 1], px[:, 2]; k = (g / r > .42) & (g / r < .80) & (b < g) & ((r - b) / r > .34) & (r > .10); n = int(np.clip(1.7 * len(px) / max(k.sum(), 1), 1, 14)); dire('  peau', e.nom, '%.2f' % k.mean(), 'x%d' % n); px = np.concatenate([px, np.repeat(px[k], n, 0)])
        pal = psptex.palette(px, 256, 16); psptex.ecrire_t8(f, nv, pal, 1., .010); L = []
        for c in CIBLES[e.sorte]:
            P, N, W, F, U = finesse(e, c)
            if c is None and e.mains: k = np.ones(len(F), bool); k[:len(e.F)] = ~np.any([m[2] for m in e.mains], 0); F, U = F[k], U[k]      # les mains à part
            L.append(ecrire_maillage(f, P, N, W, F, U))
        f.write(struct.pack('<I', len(e.mains or [])))
        for P, N, k in e.mains or []: L.append(ecrire_maillage(f, P, N, e.W, e.F[k], e.U[k]))
    os.replace(sortie + '.tmp', sortie); dire(e.sorte, e.nom, e.img.size, ' '.join('%d morceaux %d tri %d ind %d o' % l for l in L))


if __name__ == '__main__':
    import subprocess, time
    if sys.argv[1] == 'bloc':                                  # un seul élément (lancé en parallèle par le programme principal)
        s, n = sys.argv[2:4]
        if s == 'patrick':
            for e in patrick(n): bpy.ops.wm.read_factory_settings(use_empty=True); bloc(e, D + 'bloc_%s_patrick.bin' % e.sorte)
        else: bpy.ops.wm.read_factory_settings(use_empty=True); bloc(lire(s, n), D + 'bloc_%s_%s.bin' % (s, n))
        sys.exit()
    E = [('tenue', 'patrick'), ('peau', 'patrick')]; perso = []
    for nom, gr, t, te in PERSOS:
        l = [('tenue', 'patrick'), ('peau', 'patrick')] if t is None else [('tete', te), ('haut', t), ('gilet', t), ('bas', t)]; E += [e for e in l if e not in E]; perso.append((nom, gr, [E.index(e) for e in l]))
    code = max([os.path.getmtime(os.path.join(ICI, x)) for x in ('exporter.py', 'leger.py', '../psptex.py')] + [os.path.getmtime(SRC + '/anim.npz')]); J = []
    for s, n in E:                                             # seulement ce qui a changé depuis la dernière fois
        src = [sys.argv[2]] if n == 'patrick' else [D + '%s_%s.%s' % (s, n, x) for x in ('npz', 'png')]; b = D + 'bloc_%s_%s.bin' % (s, n)
        if not os.path.exists(b) or os.path.getmtime(b) < max([code] + [os.path.getmtime(x) for x in src]): J.append(('patrick', sys.argv[2]) if n == 'patrick' else (s, n))
    J = list(dict.fromkeys(J)); V = []
    while J or V:
        while J and len(V) < 4: V.append(subprocess.Popen([sys.executable, __file__, 'bloc', *J.pop(0)]))
        for v in [v for v in V if v.poll() is not None]:
            V.remove(v)
            if v.returncode: sys.exit('échec de la préparation')
        time.sleep(.05)
    with open(sys.argv[1], 'wb') as f:
        f.write(b'PER2' + struct.pack('<4If', len(OS), len(GESTES), len(E), len(perso), ECH))
        # squelette : parent, position locale fixe, inverse de la pose de modelage
        g = P0[I]; loc = np.array([(np.linalg.inv(g[p]) @ g[i])[:3, 3] if p >= 0 else g[i][:3, 3] for i, p in enumerate(PERE)]); inv = np.linalg.inv(g)[:, :3]; f.write(struct.pack('<20b', *PERE)); f.write(loc.astype('<f4').tobytes()); f.write(inv.astype('<f4').tobytes()); f.write(np.array([np.linalg.inv(A['prise_d'])[:3], A['prise_d'][:3], A['prise_g'][:3]], '<f4').tobytes()); n0 = f.tell()      # arme dans la main droite, mains droite et gauche sur l'arme
        for c, src, part in GESTES:
            m = A['m_' + src][:, I]; ips, bo = A['i_' + src]; q = np.zeros((len(m), 20, 4)); t = m[:, 0, :3, 3]
            for i, p in enumerate(PERE): R = m[:, i, :3, :3] if p < 0 else np.einsum('nji,njk->nik', m[:, p, :3, :3], m[:, i, :3, :3]); q[:, i] = quat(R)
            q0 = q[:1]; q = unit(q0 * (1 - part) + q * np.where((q * q0).sum(-1, keepdims=True) < 0, -part, part)); t = t[:1] * (1 - part) + t * part      # part du mouvement gardée autour de la première image
            f.write(struct.pack('<12s2Hf', c.encode(), len(m), int(bo), ips)); f.write(t.astype('<f4').tobytes()); f.write(np.round(q * 32767).astype('<i2').tobytes())
        dire('gestes', f.tell() - n0, 'octets')
        for s, n in E: f.write(open(D + 'bloc_%s_%s.bin' % (s, n), 'rb').read())
        for nom, gr, l in perso: f.write(struct.pack('<24s28sI8i', nom.encode(), gr.encode(), len(l), *(l + [-1] * 8)[:8]))
        dire('total', f.tell(), 'octets')
