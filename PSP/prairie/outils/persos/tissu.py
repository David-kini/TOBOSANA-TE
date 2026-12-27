"""Vêtements plissés par simulation de tissu (Blender, sans carte graphique).
Le vêtement est coupé un peu trop grand sur le corps au repos ; le corps prend ensuite la pose de modelage (bras tenant le fusil) : le tissu se plisse
de lui-même aux coudes, aux aisselles, aux genoux et bouffe au-dessus des bottes.
Usage : python tissu.py pantalon|veste|chemise   -> TRAVAIL/tissu_<nom>.npz (P pose de modelage, R patron au repos, F, W, uv par coin de face, panneau par face)"""
import sys, os, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from commun import *
import bpy

NOM = sys.argv[1]; NI = int(os.environ.get('IMAGES', 52))
C = Corps(Male=.8, Afro=1, Skinny=.10); X, Y, Z = C.P.T; J = C.J; BRASN = [n for n in C.noms if any(x in n for x in ('UpperArm', 'LowerArm', 'Hand', 'Thumb', 'Index', 'Middle', 'Ring', 'Little'))]


def pousser_dehors(P, mini):
    d, i = cKDTree(C.P).query(P, k=6); w = 1 / np.maximum(d, 1e-4); w /= w.sum(1, keepdims=True); s = (((P[:, None] - C.P[i]) * C.N[i]).sum(-1) * w).sum(1); n = unit((C.N[i] * w[..., None]).sum(1))
    return P + n * np.maximum(mini - s, 0)[:, None]


def couper(m, n=60):
    M, ids = Maille(C.P, C.F, C.W).garder(m); F = grand_ilot(M.F, len(M.P)); u = np.unique(F); inv = np.full(len(M.P), -1); inv[u] = np.arange(len(u)); M = Maille(M.P[u], inv[F], M.W[u]); ids = ids[u]
    E, Eb = aretes(M.F); b = np.unique(Eb)
    for _ in range(30): M.P[b] = lisser(M.P, Eb, 1)[b]
    M.P = lisser(M.P, E, n, fixe=b)
    # arêtes trop courtes fusionnées (ligne du milieu du corps) : sinon le tissu s'y froisse
    import bmesh
    bm = bmesh.new(); k = bm.verts.layers.int.new('k'); V = [bm.verts.new(p) for p in M.P]; bm.verts.index_update(); [bm.faces.new([V[i] for i in f]) for f in M.F]
    for i, v in enumerate(V): v[k] = i
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=float(os.environ.get('MINI', .0040 if NOM == 'pantalon' else .0046))); bmesh.ops.dissolve_degenerate(bm, dist=.001, edges=bm.edges[:]); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.verts.index_update()
    lib = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=lib, context='VERTS'); bm.verts.index_update()
    q = np.array([v[k] for v in bm.verts]); M = Maille([v.co[:] for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], M.W[q]); ids = ids[q]; bm.free(); E, Eb = aretes(M.F)
    L = np.linalg.norm(M.P[E[:, 0]] - M.P[E[:, 1]], axis=1); dire('coupe', len(M.P), 'sommets, arêtes', np.percentile(L, [1, 10, 50, 90, 99]).round(4)); return M, ids, E, Eb

if NOM == 'pantalon':
    BAS, HAUT = .262, 1.005
    M, ids, E, Eb = couper(~C.bras & (Z > BAS) & (Z < HAUT) & (np.abs(X) < .35)); P = pousser_dehors(M.P, .004); N = normales(P, M.F); z = P[:, 2]
    P = P + N * np.interp(z, [.26, .5, .75, .88, 1.0], [.012, .014, .014, .012, .006])[:, None]
    # bassin : ni creux entre les fesses, ni reliefs du corps (contour convexe à chaque hauteur, jusqu'à l'entrejambe)
    c = np.array([0, .02]); an = np.arctan2(P[:, 1] - c[1], P[:, 0]); r = np.hypot(P[:, 0], P[:, 1] - c[1]); G = np.linspace(-np.pi, np.pi, 91)[:-1]; HZ = np.arange(.78, 1.01, .012); hull = np.zeros((len(HZ), len(G)))
    for k, h in enumerate(HZ):
        q = np.abs(z - h) < .013; sup = np.array([(r[q] * np.cos(an[q] - g)).max() for g in G]); cc = np.cos(G[:, None] - G[None]); hull[k] = np.where(cc > .3, sup[None] / np.maximum(cc, .3), 9).min(1)
    from scipy.ndimage import map_coordinates
    cib = map_coordinates(hull, [(z - HZ[0]) / .012, (an + np.pi) / (2 * np.pi / 90)], order=1, mode='nearest'); f = liss((z - .775) / .06) * .9; k = 1 + f * np.maximum(cib / np.maximum(r, 1e-3) - 1, 0); P[:, 0] *= k; P[:, 1] = c[1] + (P[:, 1] - c[1]) * k
    P = lisser(P, E, 12, fixe=np.unique(Eb))
    for sg, s in ((1, 'Left'), (-1, 'Right')):     # jambe : tube large autour de l'axe de l'os ; en bas il se replie par-dessus la tige de la botte
        q = (np.sign(P[:, 0]) == sg) & (z < .84); a = np.array([J[s + 'Foot'], J[s + 'LowerLeg'], J[s + 'UpperLeg']]); ax, ay = np.interp(z[q], a[:, 2], a[:, 0]), np.interp(z[q], a[:, 2], a[:, 1]) + np.interp(z[q], [.26, .45, .8], [.004, .002, .006])
        vx, vy = P[q, 0] - ax, P[q, 1] - ay; r = np.hypot(vx, vy); cib = np.interp(z[q], [.262, .280, .298, .320, .345, .40, .47, .55, .65, .75, .84], [.055, .064, .078, .083, .083, .079, .077, .081, .091, .101, .109]); f = liss((.84 - z[q]) / .16)
        k = 1 + f * (np.maximum(cib, r * .2 + cib * .8) / r - 1); P[q, 0] = ax + vx * k; P[q, 1] = ay + vy * k
    q = (z < .80) & (np.sign(M.P[:, 0]) * P[:, 0] < .008); P[q, 0] = np.sign(M.P[q, 0]) * .008
    P[:, 2] = np.interp(z, [.262, .272, .285, .298, .312, .345, 1.1], [.306, .284, .266, .262, .272, .322, 1.1])
    W = lisser(M.W, E, 14); R = P.copy()
    # patron : plus long que la jambe (surtout sous le genou) et plus ample
    R[:, 2] = np.interp(z, [.262, .345, .48, .62, .85, 1.005], [.172, .308, .470, .640, .915, 1.082])
    for sg in (1, -1):
        q = (np.sign(P[:, 0]) == sg) & (z < .86); ax = np.interp(z[q], [.085, .49, .9], [.198, .135, .09]) * sg; e = 1 + .075 * liss((.86 - z[q]) / .1); R[q, 0] = ax + (P[q, 0] - ax) * e; R[q, 1] = .02 + (P[q, 1] - .02) * e
    pin = np.maximum(liss((z - .955) / .035), (z < BAS + .010).astype(float)); pose1 = None
    panneau = np.where(M.P[M.F].mean(1)[:, 0] > 0, 0, 1)
    def uv(p, pan):                                # à plat : tour de jambe (m) et hauteur
        s = np.where(pan == 0, 1, -1); ax = np.interp(p[:, 2], [.085, .49, .9], [.198, .135, .09]) * s; an = np.arctan2(p[:, 1] - .02, p[:, 0] - ax); return an * .098, p[:, 2]
else:
    long_ = NOM == 'veste'; FIN = .955 if long_ else .50; BAS = .930; OURLET = .840
    M, ids, E, Eb = couper((~C.bras | ((C.ap < FIN) & (C.ap > -1))) & (Z > BAS) & (C.ws('Head') < .02) & (C.ws('Neck') < .55)); ap = C.ap[ids]; estb = C.bras[ids]
    bl = min(boucles(Eb), key=lambda b: M.P[b][:, 2].mean()); q = bl; M.P[q, 2] = BAS
    P = pousser_dehors(M.P, .004); N = normales(P, M.F); z = P[:, 2]
    bras = lisser(estb.astype(float), E, 14)
    am = np.interp(z, [.93, 1.0, 1.15, 1.35, 1.45], [.022, .018, .022, .016, .008]) * (1 - bras) + bras * (np.interp(ap, [0, .25, .5, .8, .95], [.014, .018, .020, .018, .008]) if long_ else np.interp(ap, [0, .25, .5], [.014, .022, .030]))
    P = P + N * am[:, None]; P = lisser(P, E, 70, poids=liss(bras * 1.6), fixe=np.unique(Eb)); P = P + normales(P, M.F) * (.007 * liss(bras * 1.6))[:, None]
    # le torse ne suit pas les muscles : contour convexe à chaque hauteur, puis lissage
    t = (bras < .35) & (z < 1.33); c = np.array([0, .02]); an = np.arctan2(P[:, 1] - c[1], P[:, 0]); r = np.hypot(P[:, 0], P[:, 1] - c[1]); G = np.linspace(-np.pi, np.pi, 91)[:-1]; HZ = np.arange(BAS, 1.36, .015); hull = np.zeros((len(HZ), len(G)))
    for k, h in enumerate(HZ):
        q = t & (np.abs(z - h) < .016)
        if q.sum() < 20: q = t & (np.argsort(np.argsort(np.abs(z - h) + 9 * ~t)) < 120)
        sup = np.array([(r[q] * np.cos(an[q] - g)).max() for g in G]); cc = np.cos(G[:, None] - G[None]); hull[k] = np.where(cc > .3, sup[None] / np.maximum(cc, .3), 9).min(1)
    from scipy.ndimage import map_coordinates, gaussian_filter
    hull = gaussian_filter(hull, (1.5, 1), mode=('nearest', 'wrap')); cib = map_coordinates(hull, [(z - HZ[0]) / .015, (an + np.pi) / (2 * np.pi / 90)], order=1, mode='nearest'); f = liss((1.34 - z) / .08) * (1 - liss(bras * 2.2)); k = 1 + f * .92 * np.maximum(cib / np.maximum(r, 1e-3) - 1, 0); P[:, 0] *= k; P[:, 1] = c[1] + (P[:, 1] - c[1]) * k
    P = lisser(P, E, 8, fixe=np.unique(Eb))
    # bas de veste : anneaux ajoutés sous la taille, évasés par-dessus le pantalon
    T_ = np.load(TRAV + '/tissu_pantalon.npz'); tp = T_['P'][T_['P'][:, 2] > .74]; at = np.arctan2(tp[:, 1] - .02, tp[:, 0]); rt = np.hypot(tp[:, 0], tp[:, 1] - .02)
    n0 = len(P); NR = 10; L = bl; Q, Fq, Wq = [], [], []; av = L; wh = np.zeros(54); wh[C.i['Hips']] = 1; W0 = lisser(M.W, E, 12)
    for k in range(1, NR + 1):
        h = BAS + (OURLET - BAS) * k / NR; p = P[L].copy(); a_ = np.arctan2(p[:, 1] - .02, p[:, 0]); r_ = np.hypot(p[:, 0], p[:, 1] - .02)
        rm = np.array([(rt[(np.abs(tp[:, 2] - h) < .012) & (np.cos(at - x) > .985)].max(initial=0)) for x in a_]) + .010; rr = np.maximum(r_ * (1 + .045 * k / NR), rm); m_ = len(rr); rr = np.maximum(rr, sum(np.roll(rr, d) for d in range(-9, 10)) / 19)
        Q.append(np.stack([np.cos(a_) * rr, .02 + np.sin(a_) * rr, np.full(m_, h)], 1)); Wq.append(W0[L] * (1 - k / NR * .8) + wh * k / NR * .8); cur = n0 + (k - 1) * m_ + np.arange(m_)
        Fq += [(av[i], av[(i + 1) % m_], cur[(i + 1) % m_]) for i in range(m_)] + [(av[i], cur[(i + 1) % m_], cur[i]) for i in range(m_)]; av = cur
    Fq = np.array(Fq); Q = np.vstack(Q); P = np.vstack([P, Q]); nn = np.cross(P[Fq[:, 1]] - P[Fq[:, 0]], P[Fq[:, 2]] - P[Fq[:, 0]]); 
    if (nn * ((P[Fq].mean(1) - [0, .02, 0]) * [1, 1, 0])).sum() < 0: Fq = Fq[:, ::-1]
    # raccord adouci
    P2 = P.copy(); M = Maille(np.vstack([M.P, Q]), np.vstack([M.F, Fq]), np.vstack([M.W, np.vstack(Wq)])); E, Eb = aretes(M.F); bras = np.r_[bras, np.zeros(len(Q))]; ap = np.r_[ap, np.full(len(Q), -1.)]; z = P[:, 2]
    P = lisser(P, E, 6, fixe=np.unique(Eb)); q = 1 - .05 * np.exp(-((z - 1.0) / .03) ** 2) * (1 - bras); P[:, 0] *= q; P[:, 1] = .02 + (P[:, 1] - .02) * q
    W = lisser(M.W, E, 12); R = P.copy()
    for s, sg in (('Left', 1), ('Right', -1)):     # patron des manches : plus long que le bras, un peu plus large
        a, b, d = J[s + 'UpperArm'], J[s + 'LowerArm'], J[s + 'Hand']; ax = unit(d - a); q = np.sign(P[:, 0]) == sg; u = (P[q] - a) @ ax; e = (np.interp(u, [0, .08, .45], [0, .005, .098]) if long_ else np.interp(u, [0, .08, .25], [0, .003, .030])) * liss(bras[q] * 1.5); R[q] += ax * e[:, None]
        v = (P[q] - a) - u[:, None] * ax; R[q] += v * (.09 * liss(bras[q] * 1.4))[:, None]
    R[:, 2] += np.interp(z, [.84, 1.0, 1.35], [-.014, 0, .022]) * (1 - bras); R[:, :2] *= (1 + .055 * (1 - bras))[:, None]
    bouts = np.unique(Eb); bz = P[bouts]; manche = bouts[bras[bouts] > .6]; col = bouts[(bras[bouts] < .4) & (bz[:, 2] > 1.3)]
    pin = np.zeros(len(P)); d, _ = cKDTree(P[col]).query(P); pin = np.maximum(pin, liss(1.4 - d / .03)); pin = np.maximum(pin, liss(1.6 - np.abs(z - 1.0) / .014) * (bras < .3)); d, _ = cKDTree(P[manche]).query(P); pin = np.maximum(pin, liss(1.5 - d / (.022 if long_ else .008)))
    pose1 = C.M0()
    Nf = np.cross(M.P[M.F[:, 1]] - M.P[M.F[:, 0]], M.P[M.F[:, 2]] - M.P[M.F[:, 0]]); cf = M.P[M.F].mean(1); bf = bras[M.F].mean(1); panneau = np.where(bf > .5, np.where(cf[:, 0] > 0, 2, 3), np.where(Nf[:, 1] < 0, 0, 1))
    def uv(p, pan):
        u, v = p[:, 0].copy(), p[:, 2].copy(); u = np.where(pan == 1, -u + .7, u)
        for k, s in ((2, 'Left'), (3, 'Right')):
            a, d = J[s + 'UpperArm'], J[s + 'Hand']; ax = unit(d - a); la = unit(np.cross(ax, [0, 1, 0])); q = pan == k; w = p[q] - a; u[q] = np.arctan2(w[q[q]] @ np.array([0, 1., 0]), w @ la) * .066 + 1.4 + k; v[q] = -(w @ ax)
        return u, v

UV = np.stack([np.stack(uv(R[M.F[:, k]], panneau), 1) for k in range(3)], 1)
for a, per in ((0, 2 * np.pi * (.098 if NOM == 'pantalon' else .066)),):   # la couture du tube ne coupe pas les faces
    tub = np.ones(len(M.F), bool) if NOM == 'pantalon' else panneau >= 2; e = UV[tub, :, 0]; e = np.where(e - e[:, :1] > per / 2, e - per, np.where(e - e[:, :1] < -per / 2, e + per, e)); UV[tub, :, 0] = e

# ---------------------------------------------------------------- simulation
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.frame_start = 1; sc.frame_end = NI; sc.render.fps = 25
def cree(nom, P, F):
    me = bpy.data.meshes.new(nom); me.from_pydata(P.tolist(), [], F.tolist()); me.update(); o = bpy.data.objects.new(nom, me); sc.collection.objects.link(o); return o
def cles(o, poses, images):
    """formes clés successives, passage linéaire de l'une à l'autre"""
    o.shape_key_add(name='Base')
    for k, P in enumerate(poses[1:]):
        s = o.shape_key_add(name='k%d' % k); s.data.foreach_set('co', np.asarray(P, np.float32).ravel())
        for f, v in ((images[k], 0), (images[k + 1], 1), (images[k + 2] if k + 2 < len(images) else 9999, 0 if k + 2 < len(images) else 1)): s.value = v; s.keyframe_insert('value', frame=f)
    an = o.data.shape_keys.animation_data
    if an:
        ac = an.action
        for fc in (ac.fcurves if hasattr(ac, 'fcurves') else ac.layers[0].strips[0].channelbag(ac.slots[0]).fcurves):
            for q in fc.keyframe_points: q.interpolation = 'LINEAR'
# corps : seulement la partie utile, sans les doigts
if NOM == 'pantalon': utile = ~C.bras & (Z < 1.05) & (Z > .16) & (np.abs(X) < .36)
else: utile = (Z > .70) & (C.ws('Head') < .5) & (C.ap < 1.12) & ((np.abs(X) < .36) | C.bras)
K, kid = Maille(C.P, C.F, C.W).garder(utile)
def alleger(K, ratio):
    o = cree('k', K.P, K.F); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = ratio; m.use_collapse_triangulate = True; bpy.context.view_layer.update(); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); P = np.array([v.co[:] for v in e.vertices]); F = np.array([p.vertices[:] for p in e.polygons]); i = cKDTree(K.P).query(P)[1]; bpy.data.objects.remove(o); return Maille(P, F, K.W[i])
K = alleger(K, .5)
if NOM != 'pantalon': EK, _ = aretes(K.F); pb = liss(K.W[:, [C.i[n] for n in BRASN]].sum(1) * 1.6); K.P = lisser(K.P, EK, 34, poids=pb); K.P = K.P + normales(K.P, K.F) * (.005 * pb)[:, None]
if NOM != 'pantalon':
    T_ = np.load(TRAV + '/tissu_pantalon.npz'); q, _ = Maille(T_['P'], T_['F'], T_['W']).garder(T_['P'][:, 2] > .62); q = alleger(q, .4); wh = np.zeros((len(q.P), 54)); wh[:, C.i['Hips']] = 1; hanche = K.P[:, 2] < .985; hanche &= ~(K.W[:, [C.i[n] for n in BRASN]].sum(1) > .4); K, _ = K.garder(~hanche); K = Maille(np.vstack([K.P, q.P]), np.vstack([K.F, q.F + len(K.P)]), np.vstack([K.W, wh]))
if NOM == 'pantalon':                              # botte (tige) sous le tissu, et jambes pliées puis tendues : plis du genou
    for sg, s in ((1, 'Left'), (-1, 'Right')):
        q = (np.sign(K.P[:, 0]) == sg) & (K.P[:, 2] < .30); a, b = J[s + 'Foot'], J[s + 'LowerLeg']; t = (K.P[q, 2] - a[2]) / (b[2] - a[2]); ax = a[None] + (b - a) * t[:, None]; v = (K.P[q] - ax) * [1, 1, 0]; r = np.linalg.norm(v, axis=1, keepdims=True); K.P[q] = ax * [1, 1, 0] + v / r * np.maximum(r, .054) + K.P[q] * [0, 0, 1]
    def flechir(P, W, k):
        M_ = np.tile(np.eye(4), (54, 1, 1)); i = C.i
        for s, g in (('Left', 1.0), ('Right', .55)):
            h, gn = J[s + 'UpperLeg'], J[s + 'LowerLeg']; ca = math.radians(34 * k * g); ta = math.radians(-46 * k * g)
            def R_(a, c): R = np.eye(4); R[:3, :3] = [[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]; T = np.eye(4); T[:3, 3] = c; U = np.eye(4); U[:3, 3] = -c; return T @ R @ U
            A = R_(-ca, h); B = A @ R_(-ta, gn); M_[i[s + 'UpperLeg']] = A
            for n in ('LowerLeg', 'Foot', 'Toes'): M_[i[s + n]] = B
        return poser(P, W, M_)
    etapes = [0, .5, 1, .5, 0]; im = [1, 7, 13, 22, 31]; pk = [flechir(K.P, K.W, e) for e in etapes]; pc = [flechir(P, W, e) for e in etapes]
else:
    from squelette import mat_quat, quat_mat, slerp
    et = np.linspace(0, 1, 7); im = [1 + round(5.5 * k) for k in range(7)]; lie = C.lie; ordre = []; per = C.pere
    while len(ordre) < 54: ordre += [k for k in range(54) if k not in ordre and (per[k] < 0 or per[k] in ordre)]
    inv = np.linalg.inv
    def inter(u):
        G = np.zeros((54, 4, 4))
        for k in ordre:
            a = lie[k] if per[k] < 0 else inv(lie[per[k]]) @ lie[k]; b = C.P0[k] if per[k] < 0 else inv(C.P0[per[k]]) @ C.P0[k]; m = np.eye(4); m[:3, :3] = quat_mat(slerp(mat_quat(a[:3, :3]), mat_quat(b[:3, :3]), u)); m[:3, 3] = a[:3, 3] + (b[:3, 3] - a[:3, 3]) * u; G[k] = m if per[k] < 0 else G[per[k]] @ m
        return G @ inv(lie)
    Ms = [inter(u) for u in et]; pk = [poser(K.P, K.W, m) for m in Ms]; pc = [poser(P, W, m) for m in Ms]
ob = cree('corps', pk[0], K.F); cles(ob, pk, im); ob.modifiers.new('c', 'COLLISION'); ob.collision.thickness_outer = .004; ob.collision.cloth_friction = 8; ob.collision.damping = .5
ot = cree('tissu', pc[0], M.F); cles(ot, pc, im); rk = ot.shape_key_add(name='Patron'); rk.data.foreach_set('co', R.astype(np.float32).ravel()); rk.value = 0
g = ot.vertex_groups.new(name='pin')
for i, v in enumerate(pin):
    if v > .01: g.add([i], float(v), 'REPLACE')
m = ot.modifiers.new('t', 'CLOTH'); s = m.settings; cs = m.collision_settings
s.quality = int(os.environ.get('QUALITE', 8 if NOM == 'pantalon' else 6)); s.mass = .18; s.tension_stiffness = s.compression_stiffness = 40; s.shear_stiffness = 14; s.bending_stiffness = float(os.environ.get('RAIDE', .45 if NOM == 'pantalon' else .6)); s.tension_damping = s.compression_damping = 5; s.shear_damping = 4; s.bending_damping = .5; s.air_damping = 1.5
s.vertex_group_mass = 'pin'; s.pin_stiffness = 1; s.rest_shape_key = rk; cs.distance_min = .004; cs.collision_quality = 3; cs.use_self_collision = NOM != 'pantalon' or True; cs.self_distance_min = .003; cs.self_friction = 5
s.effector_weights.gravity = .55 if NOM != 'pantalon' else .8; m.point_cache.frame_end = NI
dire(NOM, len(P), 'sommets ; corps', len(K.P))
for f in range(1, NI + 1):
    sc.frame_set(f)
    if f % 10 == 0: dire('image', f)
dg = bpy.context.evaluated_depsgraph_get(); e = ot.evaluated_get(dg).to_mesh(); Q = np.empty(len(P) * 3, np.float32); e.vertices.foreach_get('co', Q); Q = Q.reshape(-1, 3).astype(float)
eb = ob.evaluated_get(dg).to_mesh(); KB = np.empty(len(K.P) * 3, np.float32); eb.vertices.foreach_get('co', KB)
dire('étendue', Q.min(0).round(3), Q.max(0).round(3), 'NaN', np.isnan(Q).sum())
# sillon du milieu (dos, fesses) comblé
E, Eb = aretes(M.F); fx = np.unique(Eb); milieu = np.exp(-(Q[:, 0] / .016) ** 4) * (liss((Q[:, 2] - .83) / .04) if NOM == 'pantalon' else liss(1.6 - np.abs(Q[:, 2] - 1.12) / .3)); Q = lisser(Q, E, 120, poids=milieu, fixe=fx)
# rien ne reste sous la peau : sommets ramenés au-dessus du corps, puis lissage local
B0 = poser(C.P, C.W, C.M0()) if NOM != 'pantalon' else C.P; NB = normales(B0, C.F); ok = np.unique(C.F); kd = cKDTree(B0[ok]); E, Eb = aretes(M.F)
for tour in range(3):
    d, i = kd.query(Q, k=5); i = ok[i]; w = 1 / np.maximum(d, 1e-4); w /= w.sum(1, keepdims=True); h = (((Q[:, None] - B0[i]) * NB[i]).sum(-1) * w).sum(1); n = unit((NB[i] * w[..., None]).sum(1)); ici = (d[:, 0] < .06) * (1 - liss(bras * 2) if NOM != 'pantalon' else 1); pr = np.clip((.007 - h) / .006, 0, 1) * ici; Q += n * (np.clip(.007 - h, 0, .05) * ici)[:, None]
    pr = lisser(pr, E, 6); Q = lisser(Q, E, 4, poids=np.clip(pr * 2, 0, 1), fixe=np.unique(Eb))
np.savez(TRAV + '/tissu_%s.npz' % NOM, P=Q, R=R, D=pc[-1], F=M.F, W=W, uv=UV, pan=panneau, KP=KB.reshape(-1, 3), KF=K.F)
