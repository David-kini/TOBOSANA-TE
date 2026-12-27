"""Outils partagés de fabrication des personnages : maillages numpy, corps, poids, normales, distances.
Repère Blender partout : x = gauche du personnage, -y = devant, z = haut. Unités : mètres."""
import os, time
import numpy as np
from scipy.spatial import cKDTree
T0 = time.time()
TRAV = os.environ.get('TRAVAIL', '/tmp/pj/w'); os.makedirs(TRAV, exist_ok=True)
SRC = os.environ.get('SOURCES', '/tmp/pj')         # corps.npz, anim.npz, h-afro.jpg...


def dire(*x): print('[%.0fs]' % (time.time() - T0), *x, flush=True)
def liss(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def unit(v): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def gl_bl(M):
    """matrices 4x4 glTF (y haut, z devant) -> Blender (z haut, -y devant)"""
    C = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1.]]); return C @ M @ C.T


class Maille:
    """P sommets, F triangles, W poids (n x 54), et attributs par sommet"""
    def __init__(s, P, F, W=None, **a): s.P = np.asarray(P, float); s.F = np.asarray(F, int).reshape(-1, 3); s.W = W; s.a = a
    def garder(s, m):
        ids = np.nonzero(m)[0]; inv = np.full(len(s.P), -1); inv[ids] = np.arange(len(ids)); F = inv[s.F[m[s.F].all(1)]]
        return Maille(s.P[ids], F, None if s.W is None else s.W[ids], **{k: v[ids] for k, v in s.a.items()}), ids


def normales(P, F):
    n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); N = np.zeros_like(P)
    for k in range(3): np.add.at(N, F[:, k], n)
    return unit(N)


def aretes(F):
    """arêtes uniques, arêtes de bord"""
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); U, c = np.unique(E, axis=0, return_counts=True); return U, U[c == 1]


def lisser(X, E, n, f=.5, fixe=None, poids=None):
    X = np.array(X, float); m = len(X); deg = np.bincount(E.ravel(), minlength=m).clip(1); d = deg.reshape(-1, *[1] * (X.ndim - 1))
    from scipy.sparse import coo_matrix
    A = coo_matrix((np.ones(2 * len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (m, m)).tocsr()
    for _ in range(n):
        k = ((A @ X.reshape(m, -1)).reshape(X.shape) / d - X) * f
        if poids is not None: k *= poids.reshape(-1, *[1] * (X.ndim - 1))
        if fixe is not None: k[fixe] = 0
        X += k
    return X


def boucles(Eb):
    v = {}
    for x, y in Eb: v.setdefault(int(x), []).append(int(y)); v.setdefault(int(y), []).append(int(x))
    out = []; vus = set()
    for s0 in v:
        if s0 in vus: continue
        L = [s0]; vus.add(s0); c = s0
        while True:
            s = [y for y in v[c] if y not in vus]
            if not s: break
            c = s[0]; vus.add(c); L.append(c)
        out.append(np.array(L))
    return out


def grand_ilot(F, n, mini=200):
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]]]); _, l = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (n, n)), False)
    c = np.bincount(l[F[:, 0]], minlength=l.max() + 1); return F[c[l[F[:, 0]]] >= mini]


def bruit(P, ech, graine=0, oct=6):
    r = np.random.default_rng(graine); s = np.zeros(len(P))
    for k in range(oct): s += np.sin(P @ (r.normal(size=P.shape[1]) * ech) + r.uniform(0, 6.28))
    return s / oct ** .5


class Corps:
    """corps nu dans la pose de repos du squelette, morphes appliqués"""
    def __init__(s, **morphes):
        C = np.load(SRC + '/corps.npz'); s.noms = list(C['noms']); s.i = {n: k for k, n in enumerate(s.noms)}; mn = list(C['mn']); md = C['md']
        s.P = C['base'].astype(float).copy()
        for k, v in morphes.items(): s.P += md[mn.index(k.replace('__', '-'))] * v
        s.F = C['F']; s.FU = C['FU']; W = C['W'].astype(float); s.souder = np.arange(len(s.P)); u, i, r = np.unique(np.round(C['base'] / 2e-5).astype(np.int64), axis=0, return_index=True, return_inverse=True); s.souder = i[r.ravel()]; s.F = s.souder[s.F]
        W[W < .01] = 0; s.W = W / W.sum(1, keepdims=True); s.N = normales(s.P, s.F)      # (les sommets doublés du modèle d'origine sont soudés)
        A = np.load(SRC + '/anim.npz'); s.lie = gl_bl(A['lie']); s.P0 = gl_bl(A['P0']); s.J = {n: s.lie[k, :3, 3] for n, k in s.i.items()}; s.J0 = {n: s.P0[k, :3, 3] for n, k in s.i.items()}; s.pere = A['pere']
        bras = [n for n in s.noms if any(x in n for x in ('UpperArm', 'LowerArm', 'Hand', 'Thumb', 'Index', 'Middle', 'Ring', 'Little'))]; s.bras = s.ws(*bras) > .5
        # position le long du bras (0 épaule, 1 poignet, plus que 1 : main)
        s.ap = np.full(len(s.P), -1.)
        for c in ('Left', 'Right'):
            a, b, d = s.J[c + 'UpperArm'], s.J[c + 'LowerArm'], s.J[c + 'Hand']; L1 = np.linalg.norm(b - a); L2 = np.linalg.norm(d - b); m = s.bras & (np.sign(s.P[:, 0]) == np.sign(a[0]))
            u1 = (s.P - a) @ (b - a) / L1; u2 = (s.P - b) @ (d - b) / L2; s.ap[m] = np.where(u1 < L1, u1, L1 + u2)[m] / (L1 + L2)
    def ws(s, *n): return s.W[:, [s.i[x] for x in n if x in s.i]].sum(1)
    def M0(s): return s.P0 @ np.linalg.inv(s.lie)       # matrices de peau : repos -> pose de modelage
    def poids(s, P, k=4, src=None):
        if not hasattr(s, 'kd'): s.kd = cKDTree(s.P)
        d, i = s.kd.query(P, k=k); w = 1 / np.maximum(d, 1e-5); w /= w.sum(1, keepdims=True); return (s.W[i] * w[..., None]).sum(1)


def poser(P, W, M):
    """peau : P (n,3), W (n,54), M (54,4,4)"""
    B = np.einsum('nb,bij->nij', W, M); return np.einsum('nij,nj->ni', B[:, :3, :3], P) + B[:, :3, 3]
