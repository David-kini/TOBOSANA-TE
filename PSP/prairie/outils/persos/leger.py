"""Versions légères : allègement, faces cachées, dépliage en îlots, rangement dans l'atlas."""
import math
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
from commun import *


def alleger(P, F, cible, garder=None, uv=None):
    """allègement de Blender ; garder : 0..1 par sommet (1 = garder les détails). Rend P, F, uv par coin"""
    if len(F) <= cible: return P.copy(), F.copy(), None if uv is None else uv.copy()
    me = bpy.data.meshes.new('a'); me.from_pydata(P.tolist(), [], F.tolist())
    if uv is not None: me.uv_layers.new(name='u').data.foreach_set('uv', uv.reshape(-1).astype('f4'))
    me.update(); o = bpy.data.objects.new('a', me); bpy.context.scene.collection.objects.link(o); m = o.modifiers.new('d', 'DECIMATE'); m.use_collapse_triangulate = True
    if garder is not None:
        g = o.vertex_groups.new(name='g'); q = (np.clip(garder, 0, 1) * 40).round().astype(int)
        for v in np.unique(q): g.add(np.nonzero(q == v)[0].tolist(), float(v / 40), 'REPLACE')
        m.vertex_group = 'g'; m.vertex_group_factor = 1.0; m.invert_vertex_group = True
    r = cible / len(F)
    for _ in range(4):
        m.ratio = r; bpy.context.view_layer.update(); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); n = len(e.polygons)
        if abs(n - cible) < cible * .03: break
        r = min(1, r * cible / max(n, 1))
    n = len(e.vertices); Q = np.empty(n * 3, 'f4'); e.vertices.foreach_get('co', Q); G = np.array([p.vertices[:] for p in e.polygons]); U = None
    if uv is not None: U = np.empty(len(e.loops) * 2, 'f4'); e.uv_layers[0].data.foreach_get('uv', U); U = U.reshape(-1, 3, 2).astype(float)
    bpy.data.objects.remove(o); return nettoyer(Q.reshape(-1, 3).astype(float), G, U)


def nettoyer(P, F, U=None):
    a = np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1); k = (a > 1e-9) & (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2]); F = F[k]; U = None if U is None else U[k]; u = np.unique(F); inv = np.full(len(P), -1); inv[u] = np.arange(len(u)); return P[u], inv[F], U


def visibles(P, F, obst, n=26, portee=.14, anneaux=2, mini=.14, N=None, points=None):
    """faces qui ne sont pas recouvertes par les autres pièces : part des rayons (dans un cône autour de la normale lissée) qui s'échappent. obst : [(P, F)]"""
    p, f, k = [], [], 0
    for a, b in obst: p.append(a); f.append(b + k); k += len(a)
    T = BVHTree.FromPolygons(np.concatenate(p).tolist(), np.concatenate(f).tolist()); E, _ = aretes(F)
    if N is None: N = normales(lisser(P, E, 30), F)
    g = np.arange(n) + .5; z = 1 - g / n * .72; r = np.sqrt(1 - z * z); t = g * 2.39996; D = np.stack([r * np.cos(t), r * np.sin(t), z], 1); X, Y = [], []
    def libre(o, nn):
        x = unit(np.cross(nn, [0, 0, 1.] if abs(nn[2]) < .9 else [1., 0, 0])); d = D @ np.array([x, np.cross(nn, x), nn]); o = Vector(o + nn * .002); s = 0
        for v in d: s += T.ray_cast(o, Vector(v), portee)[0] is None
        return s / n
    if points == 'faces':        # version légère : centre et milieux de chaque face
        q = P[F]; fn = unit(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])); return np.array([max(libre(o, fn[i]) for o in (q[i].mean(0), *(q[i].mean(0) * .25 + q[i][k] * .75 for k in range(3)))) >= mini for i in range(len(F))])
    vu = np.array([libre(P[i], N[i]) for i in range(len(P))]) >= mini
    for _ in range(anneaux): w = vu.copy(); w[E[vu[E[:, 0]], 1]] = True; w[E[vu[E[:, 1]], 0]] = True; vu = w
    return vu[F].any(1)


# ---------------------------------------------------------------- îlots
def cartes(P, F, angle=50):
    """groupes de faces voisines à peu près dans le même plan, projetées à plat. Rend [(faces, uv (n,3,2) en mètres)]"""
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); A = np.linalg.norm(fn, axis=1) / 2; fn = unit(fn); v = {}
    k = np.round(P / 1e-5).astype(np.int64); _, so = np.unique(k, axis=0, return_inverse=True); so = so.ravel(); G = so[F]
    for i, f in enumerate(G):
        for a, b in ((0, 1), (1, 2), (2, 0)): v.setdefault((min(f[a], f[b]), max(f[a], f[b])), []).append(i)
    vo = [[] for _ in F]
    for l in v.values():
        for a in l:
            for b in l:
                if a != b: vo[a].append(b)
    lab = np.full(len(F), -1); out = []; c = math.cos(math.radians(angle))
    for s in np.argsort(-A):
        if lab[s] >= 0: continue
        n = len(out); lab[s] = n; g = [s]; m = fn[s] * A[s]; file = [s]
        while file:
            x = file.pop(0)
            for y in vo[x]:
                if lab[y] < 0 and fn[y] @ unit(m) > c: lab[y] = n; g.append(y); m = m + fn[y] * A[y]; file.append(y)
        out.append(np.array(g))
    R = []
    for g in out:
        m = unit((fn[g] * A[g, None]).sum(0)); a = np.array([0, 0, 1.]) if abs(m[2]) < .9 else np.array([0, -1., 0]); y = unit(a - m * (a @ m)); x = np.cross(y, m); q = P[F[g]]; R.append((g, np.stack([q @ x, q @ y], -1)))
    return R


def ilots(F, U, tol=1e-4):
    """îlots d'un dépliage existant (coins partageant la même coordonnée)"""
    k = np.round(U.reshape(-1, 2) / tol).astype(np.int64); _, c = np.unique(np.c_[F.reshape(-1), k], axis=0, return_inverse=True); c = c.ravel().reshape(-1, 3)
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    E = np.concatenate([c[:, [0, 1]], c[:, [1, 2]]]); n = c.max() + 1; _, l = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (n, n)), False); lf = l[c[:, 0]]; return [np.nonzero(lf == x)[0] for x in np.unique(lf)]


def decouper(P, F, ilots, seuil=.50, prof=4, mini=.0004):
    """coupe en deux les îlots qui remplissent mal leur rectangle (anneaux, formes en L)"""
    out = []
    def rec(g, u, n):
        a = np.abs(np.cross(u[:, 1] - u[:, 0], u[:, 2] - u[:, 0])).sum() / 2; q = u.reshape(-1, 2); best = None
        for t in np.radians(np.arange(0, 90, 10)):
            c, s = math.cos(t), math.sin(t); v = q @ np.array([[c, -s], [s, c]]); e = v.max(0) - v.min(0)
            if best is None or e[0] * e[1] < best[0]: best = (e[0] * e[1], t, e)
        if n == 0 or len(g) < 4 or best[0] < mini or a / max(best[0], 1e-12) > seuil: out.append((g, u)); return
        c, s = math.cos(best[1]), math.sin(best[1]); m = u.mean(1) @ np.array([[c, -s], [s, c]]); k = int(best[2][1] > best[2][0]); lo, hi = m[:, k].min(), m[:, k].max(); b = m[:, k] > (lo + hi) / 2
        for w in (b, ~b):
            i = np.nonzero(w)[0]
            if len(i):
                for h in morceaux(F[g[i]]): rec(g[i[h]], u[i[h]], n - 1)
    for g, u in ilots: rec(np.asarray(g), u, prof)
    return out


def morceaux(G):
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    u, i = np.unique(G, return_inverse=True); i = i.reshape(-1, 3); E = np.concatenate([i[:, [0, 1]], i[:, [1, 2]]]); _, l = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (len(u), len(u))), False); l = l[i[:, 0]]; return [np.nonzero(l == x)[0] for x in np.unique(l)]


def ranger(tailles, marge=.006, fixe=None):
    """place des rectangles (l, h en mètres) dans le carré unité ; rend échelle, [(x, y, tourné)]"""
    T = np.asarray(tailles, float); o = np.argsort(-T.max(1) * 1.0 - T.min(1) * .2)
    def essai(e):
        sil = [(0., 0., 1.)]; R = [None] * len(T)         # ligne d'horizon : (x, y, largeur)
        for i in o:
            best = None
            for t in (0, 1):
                w, h = (T[i] if not t else T[i][::-1]) * e + marge
                if w > 1 or h > 1: continue
                for k in range(len(sil)):
                    x = sil[k][0]
                    if x + w > 1 + 1e-9: break
                    y = 0; j = k; r = w; perte = 0
                    while r > 1e-9 and j < len(sil): y = max(y, sil[j][1]); r -= sil[j][2]; j += 1
                    if y + h > 1 + 1e-9: continue
                    r = w; j = k
                    while r > 1e-9 and j < len(sil): l = min(r, sil[j][2]); perte += (y - sil[j][1]) * l; r -= sil[j][2]; j += 1
                    c = (y + h + perte * 1.5, y, x)
                    if best is None or c < best[0]: best = (c, x, y, w, h, t)
            if best is None: return None
            _, x, y, w, h, t = best; R[i] = (x + marge / 2, y + marge / 2, t); n = []
            for a, b, l in sil:
                if a + l <= x + 1e-9 or a >= x + w - 1e-9: n.append((a, b, l)); continue
                if a < x: n.append((a, b, x - a))
                if a + l > x + w: n.append((x + w, b, a + l - x - w))
            n.append((x, y + h, w)); n.sort(); sil = []
            for a, b, l in n:
                if sil and abs(sil[-1][1] - b) < 1e-9: sil[-1] = (sil[-1][0], b, sil[-1][2] + l)
                else: sil.append((a, b, l))
        return R
    a, b = .05, 20.; R = None
    if fixe: r = essai(fixe); return fixe, r
    for _ in range(26):
        m = (a * b) ** .5; r = essai(m)
        if r: a, R = m, r
        else: b = m
    return a, R
