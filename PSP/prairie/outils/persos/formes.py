"""Formes de base des équipements : chaque forme existe en version détaillée (pour cuire la texture) et en version légère (pour la PSP)."""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from commun import unit, liss, normales


def grille(nu, nv, ferme=False, inverse=False):
    """triangles d'une grille nu x nv (indices i * nv + j) ; ferme : la direction v se referme"""
    F = []
    for i in range(nu - 1):
        for j in range(nv if ferme else nv - 1):
            a, b = i * nv + j, i * nv + (j + 1) % nv; c, d = a + nv, b + nv; F += [(a, b, d), (a, d, c)] if not inverse else [(a, d, b), (a, c, d)]
    return np.array(F)


def orienter(P, F, dehors=None):
    """tourne les triangles vers l'extérieur (par rapport au centre, ou selon des directions données par sommet)"""
    n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); c = P[F].mean(1); d = (c - P.mean(0)) if dehors is None else dehors[F].mean(1); return F[:, ::-1].copy() if ((n * d).sum(1) * np.linalg.norm(n, axis=1)).sum() < 0 else F


def boite(l, h, e, r=.006, n=10, bombe=0., creux=0., bas=(2, 2, 1)):
    """boîte arrondie posée sur le plan z = 0 (x largeur, y hauteur, z épaisseur). Rend (détaillée, légère)."""
    def faces(nx, ny, nz):
        P, F, m = [], [], 0
        for ax, sg in ((2, 1), (0, 1), (0, -1), (1, 1), (1, -1)):          # pas de fond : il touche le support
            u, v = [k for k in range(3) if k != ax]; nn = (nx, ny, nz); gu, gv = np.meshgrid(np.linspace(-1, 1, nn[u] + 1), np.linspace(-1, 1, nn[v] + 1), indexing='ij'); q = np.zeros((gu.size, 3)); q[:, ax] = sg; q[:, u] = gu.ravel(); q[:, v] = gv.ravel()
            f = grille(nn[u] + 1, nn[v] + 1); a = np.cross(q[f[0, 1]] - q[f[0, 0]], q[f[0, 2]] - q[f[0, 0]])[ax] * sg; F.append((f if a > 0 else f[:, ::-1]) + m); P.append(q); m += len(q)
        return np.concatenate(P), np.concatenate(F)
    H = np.array([l / 2, h / 2, e / 2])
    def arrondir(q, r):
        p = q * H; r = min(r, H.min() * .98); lim = H - r; c = np.clip(p, -lim, lim); d = p - c; k = np.linalg.norm(d, axis=1, keepdims=True); p = np.where(k > 1e-9, c + d / np.maximum(k, 1e-9) * r, p); w = (1 - np.clip(q[:, 0], -1, 1) ** 2) * (1 - np.clip(q[:, 1], -1, 1) ** 2); p[:, 2] += H[2] + np.where(q[:, 2] > 0, bombe * w, 0); return p
    Q, F = faces(n * 2, n * 2, max(4, n // 2)); q, f = faces(*bas); p = q * H * [1, 1, 1]; p[:, 2] += H[2]; dv = q[:, 2] > .5; p[dv, :2] *= 1 - min(r / l, .10); w = (1 - q[:, 0] ** 2) * (1 - q[:, 1] ** 2); p[:, 2] += np.where(dv, bombe * w, 0)
    from scipy.spatial import cKDTree                                       # sommets confondus soudés
    def souder(P, F): k = np.round(P / 1e-5).astype(np.int64); u, i = np.unique(k, axis=0, return_inverse=True); i = i.ravel(); R = np.zeros((len(u), 3)); R[i] = P; G = i[F]; return R, G[(G[:, 0] != G[:, 1]) & (G[:, 1] != G[:, 2]) & (G[:, 0] != G[:, 2])]
    return souder(arrondir(Q, r), F), souder(p, f)


def repere(c, n, haut=(0, 0, 1)):
    """repère local d'une pièce posée : colonnes x (vers la gauche du personnage quand on lui fait face), y (haut), z (dehors)"""
    z = unit(n); y = np.asarray(haut, float); y = unit(y - z * (y @ z)); x = np.cross(y, z); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, c; return M


def placer(M, P): return P @ M[:3, :3].T + M[:3, 3]


def chemin(pts, n, ferme=False):
    """courbe douce (Catmull-Rom) échantillonnée à pas égal"""
    p = np.asarray(pts, float); p = np.vstack([p[-1:], p, p[:2]]) if ferme else np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []
    for i in range(1, len(p) - 2):
        t = np.linspace(0, 1, 24, endpoint=False)[:, None]; a, b, c, d = p[i - 1:i + 3]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    out = np.vstack(out + [p[-2][None]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))]; g = np.linspace(0, s[-1], n + 1)[:-1] if ferme else np.linspace(0, s[-1], n); return np.stack([np.interp(g, s, out[:, k]) for k in range(3)], 1)


def ruban(C, N, larg, ep, detail=True, ferme=False, arrondi=.35, bouts=True):
    """sangle : C centre (n,3), N normale dehors (n,3), larg et ep constants ou par point. Section rectangulaire à bords arrondis."""
    n = len(C); T = np.roll(C, -1, 0) - np.roll(C, 1, 0)
    if not ferme: T[0] = C[1] - C[0]; T[-1] = C[-1] - C[-2]
    T = unit(T); N = unit(N - T * (N * T).sum(1, keepdims=True)); B = np.cross(N, T); L = np.broadcast_to(np.asarray(larg, float), n)[:, None]; E = np.broadcast_to(np.asarray(ep, float), n)[:, None]
    if detail: s = [(-.5, 0), (-.5, 1 - arrondi), (-.47, .9), (-.42, 1), (-.2, 1.02), (0, 1.03), (.2, 1.02), (.42, 1), (.47, .9), (.5, 1 - arrondi), (.5, 0)]
    else: s = [(-.5, 0), (-.48, 1), (.48, 1), (.5, 0)]
    P = np.stack([C + B * L * u + N * E * v for u, v in s], 1).reshape(-1, 3); m = len(s); F = grille(n + (1 if ferme else 0), m)
    if ferme: F = F % (n * m)
    F = orienter(P, F, np.repeat(N, m, 0)) if n * m else F
    if bouts and not ferme:
        for i, sg in ((0, 1), (n - 1, -1)):
            b = i * m; f = np.array([(b, b + k, b + k + 1) for k in range(1, m - 1)]); nn = np.cross(P[f[0, 1]] - P[f[0, 0]], P[f[0, 2]] - P[f[0, 0]]); F = np.vstack([F, f if nn @ T[i] * sg < 0 else f[:, ::-1]])
    return P, F


def tube(C, r, m=8, ferme=False):
    C = np.asarray(C, float); n = len(C); T = np.roll(C, -1, 0) - np.roll(C, 1, 0)
    if not ferme: T[0] = C[1] - C[0]; T[-1] = C[-1] - C[-2]
    T = unit(T); a = np.array([.3, .2, .93]); U = unit(np.cross(T, a)); V = np.cross(T, U); t = np.arange(m) * 2 * np.pi / m; R = np.broadcast_to(np.asarray(r, float), n)
    P = (C[:, None] + R[:, None, None] * (np.cos(t)[None, :, None] * U[:, None] + np.sin(t)[None, :, None] * V[:, None])).reshape(-1, 3); F = grille(n + (1 if ferme else 0), m, True) % (n * m)
    if not ferme: F = np.vstack([F, [(0, k + 1, k) for k in range(1, m - 1)], [((n - 1) * m, (n - 1) * m + k, (n - 1) * m + k + 1) for k in range(1, m - 1)]])
    return P, orienter(P, F, P - np.repeat(C, m, 0))


class Surface:
    """maillage sur lequel on pose des pièces"""
    def __init__(s, P, F): s.P, s.F = P, F; s.b = BVHTree.FromPolygons(P.tolist(), F.tolist()); s.N = normales(P, F)
    def rayon(s, o, d, m=2.):
        h = s.b.ray_cast(Vector(o), Vector(d), m); return None if h[0] is None else (np.array(h[0]), np.array(h[1]), h[3])
    def proche(s, p): h = s.b.find_nearest(Vector(p)); return np.array(h[0]), np.array(h[1]), h[3]
    def normale_douce(s, p, ray=.03):
        d = np.linalg.norm(s.P - p, axis=1); w = np.exp(-(d / ray) ** 2); return unit((s.N * w[:, None]).sum(0))


def fusion(*Q):
    P, F, n = [], [], 0
    for p, f in Q: P.append(np.asarray(p, float)); F.append(np.asarray(f, int) + n); n += len(p)
    return np.concatenate(P), np.concatenate(F)
