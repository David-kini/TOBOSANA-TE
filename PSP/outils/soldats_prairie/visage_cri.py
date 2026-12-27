"""Les FARDC de la prairie vus de tout près (fins des missions 6 et 7) : le même visage, mais la bouche s'ouvre, les paupières se ferment, il pleure (28/12).
Avant, l'homme changeait de tête et de tenue dès que la caméra s'approchait (mwamba_fin.mkm, l'ancien soldat). Ici le corps vient de soldats.bin ; ce fichier
n'ajoute qu'une tête plus fine par allure, ses os du visage, des mains ouvertes et les deux gestes « mw_cri » et « mw_sol » (mêmes instants que la scène).
  1. le visage détaillé est fendu le long des lèvres ; la mâchoire suit la forme « bouche ouverte » du corps d'origine ;
  2. il est allégé la bouche entrouverte, puis ramené bouche fermée ; il garde le dépliage et la texture de la tête du jeu ;
  3. derrière les lèvres : une poche sombre, deux rangées de dents, une langue ; sur les joues : deux traces de larmes.
Usage : visage_cri.py mwamba_fin.mkm sortie.bin   (données : TRAV/psp et SRC, voir prairie/outils/persos/commun.py)
        visage_cri.py essai dossier fardc_1 ...   (les têtes seules, en .pkl, pour les regarder)"""
import sys, os, struct, math, heapq
ICI = os.path.dirname(os.path.abspath(__file__)); PR = os.path.abspath(os.path.join(ICI, '..', '..', 'prairie', 'outils', 'persos')); sys.path[:0] = [ICI, PR, os.path.dirname(PR)]
import numpy as np, bpy
from scipy.sparse import coo_matrix, diags; from scipy.sparse.linalg import spsolve
from mathutils import Vector; from mathutils.bvhtree import BVHTree
from commun import *
from leger import alleger, ilots
import tetes
from tenues import TENUES
D = TRAV + '/psp/'; Z_LEVRES = 1.5305; COINS = {'fardc_1': .0295, 'fardc_2': .0262, 'fardc_3': .0295}; OUVRE = 22.0      # degrés de la mâchoire pour la bouche grande ouverte
CIBLE_VISAGE = 2300
rx = lambda a: np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])


def detaille(nom):
    """le visage détaillé de cette tête et la version légère du jeu, avec le lien entre les deux dépliages"""
    t = tetes.TETES[nom][0]; C0 = Corps(Male=.8, Afro=1, Skinny=.10); f = TENUES[t](C0); tp = [(f.V['P'], f.V['F'])] + [(P, F) for p in f.pieces if p.nom.startswith(('bretelle', 'col', 'gilet', 'poi', 'dos')) for P, F, _, _ in p.haut[:1]]
    C, pi, _ = tetes.fabriquer(nom, tp); P, F, m, U = pi[0].haut[0]; u = np.unique(F); inv = np.full(len(P), -1); inv[u] = np.arange(len(u)); d = P[u] - tetes.NZ
    g = .10 + .55 * np.exp(-((d - [0, .015, .0]) / [.050, .050, .060]) ** 2 @ np.ones(3)) + .35 * np.exp(-((np.abs(d) - [.032, 0, 0] - [0, 0, .033]) / [.020, .05, .014]) ** 2 @ np.ones(3))      # comme cuisson.tete
    p, q, uv = alleger(P[u], inv[F], 1000 if len(F) > 9000 else 300, g, U); J = np.load(D + 'tete_%s.npz' % nom); n = int((J['piece'] == 0).sum()); assert n == len(q) and np.abs(J['P'][J['F'][:n]] - p[q]).max() < 1e-4, 'la tête du jeu ne correspond pas'
    return C, P[u], inv[F], U, u, (p, q, uv, J['U'][:n]), J


def vers_atlas(uv, lien):
    """coordonnées d'origine -> texture de la tête du jeu : une transformation par îlot"""
    p, q, uo, ua = lien; R = np.zeros_like(uv); c = uv.mean(1); I = ilots(q, uo, 1e-3); lab = np.zeros(len(q), int)
    for k, g in enumerate(I): lab[g] = k
    ck = cKDTree(uo.mean(1)); l = lab[ck.query(c)[1]]
    for k, g in enumerate(I):
        m = l == k
        if not m.any(): continue
        X = np.c_[uo[g].reshape(-1, 2), np.ones(3 * len(g))]; A, res, *_ = np.linalg.lstsq(X, ua[g].reshape(-1, 2), rcond=None); e = np.abs(X @ A - ua[g].reshape(-1, 2)).max(); assert e < 2e-3, (k, e); R[m] = (np.c_[uv[m].reshape(-1, 2), np.ones(3 * m.sum())] @ A).reshape(-1, 3, 2)
    R[..., 1] = 1 - R[..., 1]; return R                        # v vers le bas, comme dans le jeu


def fendre(P, F, xc):
    """coupe le maillage le long du creux entre les lèvres ; rend P, F, origine de chaque sommet, ligne, sommets doublés du bas"""
    E, _ = aretes(F); S = lisser(P, E, 5); N = normales(P, F); creux = ((S - P) * N).sum(1); devant = (P[:, 1] < -.06) & (np.abs(P[:, 2] - Z_LEVRES) < .009) & (np.abs(P[:, 0]) < xc + .004); v = {}
    for a, b in E:
        if devant[a] and devant[b]: v.setdefault(int(a), []).append(int(b)); v.setdefault(int(b), []).append(int(a))
    cr = np.clip(creux / np.percentile(creux[devant], 97), 0, 1); ids = np.array(list(v)); bout = [int(ids[np.argmin(np.hypot(P[ids, 0] - s * xc, P[ids, 2] - Z_LEVRES + .0005) - .0015 * cr[ids])]) for s in (-1, 1)]; dist, prec, tas = {bout[0]: 0}, {}, [(0, bout[0])]
    while tas:
        d, i = heapq.heappop(tas)
        if i == bout[1]: break
        if d > dist[i]: continue
        for j in v[i]:
            c = d + np.linalg.norm(P[i] - P[j]) * (.04 + (1 - cr[j]) ** 2)
            if c < dist.get(j, 9): dist[j] = c; prec[j] = i; heapq.heappush(tas, (c, j))
    L = [bout[1]]
    while L[-1] != bout[0]: L.append(prec[L[-1]])
    L = L[::-1]; pos = {i: k for k, i in enumerate(L)}; f2 = F.copy(); cop = {}; ar = {}
    for t, (a, b, c) in enumerate(F.tolist()):
        for x, y in ((a, b), (b, c), (c, a)): ar[(x, y)] = t
    # côté bas : faces reliées entre elles autour des sommets de la ligne sans traverser la ligne
    coupe = {(L[k], L[k + 1]) for k in range(len(L) - 1)} | {(L[k + 1], L[k]) for k in range(len(L) - 1)}; autour = [t for t in np.nonzero(np.isin(F, L[1:-1]).any(1))[0]]; s = set(autour); cote = {}
    for t in autour:
        if t in cote: continue
        g, file = [t], [t]; cote[t] = -1
        while file:
            a, b, c = F[file.pop()].tolist()
            for e in ((a, b), (b, c), (c, a)):
                if e in coupe: continue
                w = ar.get((e[1], e[0]))
                if w in s and w not in cote: cote[w] = -1; g.append(w); file.append(w)
        z = P[F[g]].mean((0, 1)); x = np.interp(z[0], P[L, 0], P[L, 2]); bas = z[2] < x; [cote.__setitem__(w, int(bas)) for w in g]
    for t in autour:
        if cote[t] == 1:
            for h in range(3):
                i = int(F[t, h])
                if i in pos and 0 < pos[i] < len(L) - 1: cop.setdefault(i, len(P) + len(cop)); f2[t, h] = cop[i]
    o = np.r_[np.arange(len(P)), np.array(list(cop), int)]; return P[o], f2, o, np.array(L), np.array([cop.get(i, i) for i in L])


# ---------------------------------------------------------------- os du visage. Ici le repère est celui du jeu : y vers le haut, z devant
jeu = lambda X: np.stack([X[..., 0], X[..., 2], -X[..., 1]], -1)
VISAGE = ['Machoire', 'Paupieres', 'Sourcils', 'Coins', 'Levre']; doux = lambda x, a, b: liss((np.asarray(x, float) - a) / (b - a))


def charniere(P, De):
    """rotation autour des oreilles qui explique le mieux la forme « bouche ouverte » du corps d'origine"""
    from scipy.optimize import least_squares
    k = (P[:, 1] < 1.522) & (P[:, 2] > .02) & (np.linalg.norm(De, axis=1) > .6 * np.linalg.norm(De[P[:, 1] < 1.522], axis=1).max()); p, d = P[k], De[k]
    def f(x): c = np.array([0, x[0], x[1]]); return (((p - c) @ rx(x[2]).T + c - p - d)[:, 1:]).ravel()
    r = least_squares(f, [1.59, .01, .35], bounds=([1.55, -.03, .1], [1.64, .05, .7])).x; dire('charnière', r[:2].round(4), 'angle %.1f°' % np.degrees(r[2]), 'écart moyen %.4f' % np.abs(f(r)).mean()); return np.array([0, r[0], r[1]]), r[2]


def poids_visage(P, F, o, L, B, formes, xc):
    """part de chaque os du visage pour chaque sommet ; formes : déplacements du corps d'origine {nom: (n, 3)}"""
    n = len(P); W = np.zeros((n, 5)); C0, a = charniere(P, formes['Mouth-Open']); v = (P - C0) @ rx(a).T + C0 - P; w = np.clip((formes['Mouth-Open'] * v).sum(1) / np.maximum((v * v).sum(1), 1e-9), 0, 1); w[(np.linalg.norm(v, axis=1) < .004)] = 0
    # autour des lèvres la forme d'origine rentre dans la bouche : la part de la mâchoire est refaite, du bord des lèvres vers la peau
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[L], axis=0), axis=1))]; bord = np.minimum(s, s[-1] - s); coin = .42; haut = coin * (1 - doux(bord, 0, .010)); bas = coin + (1 - coin) * doux(bord, 0, .010); d, _ = cKDTree(P[L]).query(P); libre = (d < .0135) & (P[:, 2] > .05)
    w[L] = haut; w[B] = bas; w[L[[0, -1]]] = coin; libre[L] = libre[B] = False; E, _ = aretes(F); A = coo_matrix((np.ones(2 * len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (n, n)).tocsr(); LP = diags(np.asarray(A.sum(1)).ravel()) - A; i, f = np.nonzero(libre)[0], np.nonzero(~libre)[0]; w[i] = spsolve(LP[i][:, i].tocsc(), -LP[i][:, f] @ w[f]); fixe = np.zeros(n, bool); fixe[L] = fixe[B] = True; W[:, 0] = lisser(w, E, 6, fixe=fixe).clip(0, 1)
    t = {}
    for k, nom in ((1, 'Eyes-Closed'), (2, 'Angry')):
        q = formes[nom]; j = np.linalg.norm(q, axis=1).argmax(); u = q[j] * [0, 1, 1]; t[k] = u; W[:, k] = np.clip((q @ u) / (u @ u), 0, 1) * doux(P[:, 1], 1.566, 1.584); W[W[:, k] < .04, k] = 0      # rien sur la bouche ni sur le menton
    for c in (P[L[0]], P[L[-1]]): W[:, 3] = np.maximum(W[:, 3], .55 * np.exp(-(np.linalg.norm(P - c, axis=1) / .012) ** 2))
    W[:, 4] = .55 * np.exp(-((P[:, 0] / .019) ** 2 + ((P[:, 1] - 1.536) / .0075) ** 2)) * (P[:, 2] > .06) * (1 - W[:, 0]) ** 2; W[W < .015] = 0; k = W.sum(1); W /= np.maximum(k, 1)[:, None]; return W, C0, t


def deformer(P, W, T):
    """T : une matrice 4x4 par os du visage"""
    r = P * (1 - W.sum(1))[:, None]
    for k, M in enumerate(T): r = r + (P @ M[:3, :3].T + M[:3, 3]) * W[:, k:k + 1]
    return r


def os_visage(C0, t, machoire=0., paupieres=0., sourcils=0., coins=0., levre=0.):
    """matrices des cinq os (repère de la tête droite). machoire en degrés ; paupieres 0 à 1 ; sourcils : + froncés, - relevés au milieu ; coins : bouche tirée vers le bas"""
    M = [np.eye(4) for _ in range(5)]; M[0][:3, :3] = rx(np.radians(machoire)); M[0][:3, 3] = C0 - M[0][:3, :3] @ C0; M[1][:3, 3] = t[1] * paupieres; M[2][:3, 3] = t[2] * sourcils; M[3][:3, 3] = np.array([0, -.0110, -.0015]) * coins; M[4][:3, 3] = np.array([0, .0095, .0010]) * levre; return M


# ---------------------------------------------------------------- petite texture de l'intérieur de la bouche, des dents, de la langue et des larmes
def image_bouche(n=64):
    from PIL import Image
    im = np.zeros((n, n, 3)); y, x = np.mgrid[0:n, 0:n] + .5; u, v = x / n, y / n
    C = np.array([(92, 40, 34), (66, 24, 21), (34, 11, 10), (14, 5, 5), (6, 2, 2)], float); k = np.clip(v * 4, 0, 3.999); i = k.astype(int); f = (k - i)[..., None]; im[:] = C[i] * (1 - f) + C[i + 1] * f                       # poche : du bord des lèvres vers le fond
    d = (u > .5) & (v < .375); a = (u - .5) * 2; q = np.abs((a * 12) % 1 - .5) * 2; h = v / .375; t = np.array([206, 194, 170.]) * (1 - .34 * np.clip((q - .72) / .28, 0, 1))[..., None] * (.62 + .38 * np.sin(np.clip(h, 0, 1) * np.pi * .8 + .35))[..., None] * (1 - .30 * np.abs(a - .5) * 2)[..., None]; im[d] = t[d]      # douze dents
    l = (u > .5) & (v >= .375) & (v < .69); g = 1 - .22 * np.exp(-((a - .5) / .06) ** 2); im[l] = (np.array([122, 58, 54.]) * g[..., None])[l]                       # langue
    e = (u > .5) & (v >= .69); c = np.exp(-((a - .42) / .17) ** 2)[..., None]; im[e] = (np.array([96, 62, 45.]) * (1 - c) + np.array([190, 160, 140.]) * c)[e]       # larmes : reflet clair au milieu
    return Image.fromarray(im.clip(0, 255).astype(np.uint8))
UV_POCHE = lambda u, v: np.stack([.02 + .46 * u, .01 + .98 * v], -1); UV_DENTS = lambda u, v: np.stack([.5 + .5 * u, .012 + .35 * v], -1); UV_LANGUE = lambda u, v: np.stack([.53 + .44 * u, .40 + .27 * v], -1); UV_LARME = lambda u, v: np.stack([.53 + .44 * u, .72 + .25 * v], -1)


def nappe(P, m, n, dehors):
    """grille m x n de points -> faces tournées vers « dehors » (fonction du centre de la face)"""
    F = np.array([t for i in range(m - 1) for j in range(n - 1) for t in ((i * n + j, i * n + j + 1, (i + 1) * n + j + 1), (i * n + j, (i + 1) * n + j + 1, (i + 1) * n + j))]); q = P[F]; k = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); s = (k * dehors(q.mean(1))).sum(1) < 0; F[s] = F[s][:, ::-1]; return F


def interieur(P, W, boucle, xc):
    """poche, dents et langue derrière les lèvres. boucle : bord de la bouche fendue (indices dans P). Rend [(P, N, W visage, F, U)]"""
    b = P[boucle]; w = W[boucle, 0]; i0 = int(np.argmin(b[:, 0])); b, w = np.roll(b, -i0, 0), np.roll(w, -i0); Wb = np.roll(W[boucle], -i0, 0); i1 = int(np.argmax(b[:, 0])); haut = w[1:i1].mean() < w[i1 + 1:].mean(); s = np.zeros(len(b)); s[1:i1] = 1 if haut else -1; s[i1 + 1:] = -1 if haut else 1
    c = np.clip(np.abs(b[:, 0]) / xc, 0, 1) ** 3; y0 = float(np.median(b[:, 1])); R, WR = [b], [Wb]
    for ex, ey, ez, kw in ((.99, .0010, -.0035, 1), (1.05, .0085, -.0095, 1), (1.02, .0140, -.0290, .92), (.60, .0100, -.0540, .75)): q = b * [ex, 1, 1] + np.stack([0 * w, s * ey * (1 - c * .75), ez * np.ones(len(w))], 1); v = np.zeros_like(Wb); v[:, 0] = w * kw; R.append(q); WR.append(v)
    R.append(np.repeat([[0, y0, b[:, 2].max() - .062]], len(b), 0)); v = np.zeros_like(Wb); v[:, 0] = .4; WR.append(v); m, n = len(R), len(b); G = np.stack([np.concatenate([r, r[:1]]) for r in R]); GW = np.stack([np.concatenate([r, r[:1]]) for r in WR]); g = G.reshape(-1, 3); axe = np.array([0, y0, b[:, 2].max() - .025]); F = nappe(g, m, n + 1, lambda q: axe - q)
    F = F[(np.linalg.norm(np.cross(g[F[:, 1]] - g[F[:, 0]], g[F[:, 2]] - g[F[:, 0]]), axis=1) > 1e-10)]; U = UV_POCHE(*np.meshgrid(np.linspace(0, 1, n + 1), np.linspace(0, 1, m))).reshape(-1, 2)[F]; N = unit(axe - g); out = [(g, N, GW.reshape(-1, 5), F, U)]
    zf = b[:, 2].max() - .0095
    for y1, y2, ec, z1, wj in ((y0 + .0065, y0 - .0045, 1., zf, 0.), (y0 - .0030, y0 - .0125, .93, zf - .0028, 1.)):                       # dents du haut (fixes), dents du bas (avec la mâchoire)
        f = np.radians(np.linspace(-78, 78, 13)); x, z = .0245 * ec * np.sin(f), z1 + .031 * ec * (np.cos(f) - 1); av = np.stack([x, 0 * x, z], 1); r = unit(np.stack([np.sin(f), 0 * f, np.cos(f)], 1)); dents = [av + [0, y1, 0], av + [0, y2, 0], av + [0, y2, 0] - r * .005]
        if wj: dents = [av + [0, y2, 0], av + [0, y1, 0], av + [0, y1, 0] - r * .005]
        g = np.concatenate(dents); F = nappe(g, 3, 13, lambda q: q - [0, (y1 + y2) / 2, z1 - .034]); U = UV_DENTS(*np.meshgrid(np.linspace(0, 1, 13), [.05, .88, 1.])).reshape(-1, 2)[F]; W_ = np.zeros((len(g), 5)); W_[:, 0] = wj; out.append((g, unit(np.concatenate([r, r, r * .4 + [0, 1. if wj else -1., 0]])), W_, F, U))
    u, v = np.meshgrid(np.linspace(-1, 1, 6), np.linspace(0, 1, 6)); g = np.stack([.0155 * u * (1 - .45 * v ** 4), y0 - .0135 + .0050 * (1 - u ** 2) - .0035 * v ** 3 + .004 * (1 - v), zf - .040 + .034 * v], -1).reshape(-1, 3); F = nappe(g, 6, 6, lambda q: np.tile([0, 1., 0], (len(q), 1))); W_ = np.zeros((len(g), 5)); W_[:, 0] = (.62 + .38 * v).reshape(-1); out.append((g, unit(np.stack([.5 * u, 0 * u + 1, .3 * v], -1).reshape(-1, 3)), W_, F, UV_LANGUE((u + 1) / 2, v).reshape(-1, 2)[F])); return out


def larmes(P, F, W, Wc, N):
    """traces de larmes posées sur la joue, en trois longueurs ; elles suivent la peau"""
    T = BVHTree.FromPolygons(P.tolist(), F.tolist()); out = [[], [], []]
    CH = [([(.0262, 1.5935), (.0272, 1.5865), (.0300, 1.5785), (.0330, 1.5700), (.0352, 1.5610), (.0362, 1.5520), (.0358, 1.5430), (.0342, 1.5345), (.0322, 1.5260), (.0312, 1.5180)], .00100, (4, 7, 10)), ([(.0405, 1.5945), (.0425, 1.5880), (.0436, 1.5800), (.0452, 1.5715), (.0456, 1.5640)], .00080, (0, 3, 5))]
    for sg in (1, -1):
        for pts, l, bouts in CH:
            for e, n in enumerate(bouts):
                if n < 2: continue
                c = np.array(pts[:n]) * [sg, 1]; c = c + np.stack([sg * .0006 * np.sin(np.arange(n) * 2.1 + sg), 0 * c[:, 0]], 1); g, w1, w2, no = [], [], [], []
                for i, (x, y) in enumerate(c):
                    k = l * (.55 if i == 0 else 1.55 if i == n - 1 else 1 + .15 * math.sin(i * 1.7))
                    for dx in (-k, k):
                        h = T.ray_cast(Vector((x + dx, y, .30)), Vector((0, 0, -1.)), .4); assert h[0] is not None, (x, y); f = F[h[2]]; ba = barycentre(np.array(h[0]), P[f]); m = unit(ba @ N[f]); g.append(np.array(h[0]) + m * .0010); w1.append(ba @ W[f]); w2.append(ba @ Wc[f]); no.append(m)
                g = np.array(g); q = nappe(g, n, 2, lambda z: np.tile([0, 0, 1.], (len(z), 1))); u = UV_LARME(np.tile([0., 1.], n), np.repeat(np.linspace(0, 1, n), 2)); out[e].append((g, np.array(no), np.array(w1), np.array(w2), q, u[q]))
    return out


def barycentre(p, t):
    a, b, c = t; v0, v1, v2 = b - a, c - a, p - a; d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; k = d00 * d11 - d01 * d01
    if abs(k) < 1e-18: return np.array([1., 0, 0])
    v, w = (d11 * d20 - d01 * d21) / k, (d00 * d21 - d01 * d20) / k; r = np.clip([1 - v - w, v, w], 0, 1); return r / r.sum()


def tete_fine(nom):
    """rend un dictionnaire : visage allégé (P, N, W 20 os, W visage, F, U atlas), intérieur, larmes, charnière, translations"""
    C, P, F, U, u, lien, J = detaille(nom); xc = COINS[nom]; p2, f2, o, L, B = fendre(P, F, xc); X = jeu(p2)
    for _ in range(3): y = X[L, 1].copy(); y[1:-1] = .5 * y[1:-1] + .25 * (y[:-2] + y[2:]); X[L, 1] = y; X[B, 1] = y                  # bord des lèvres adouci
    A = np.load(SRC + '/corps.npz'); mn = list(A['mn']); formes = {k: jeu(A['md'][mn.index(k)].astype(float)[u][o]) for k in ('Mouth-Open', 'Eyes-Closed', 'Angry')}
    W, C0, t = poids_visage(X, f2, o, L, B, formes, xc); dire(nom, 'paupières', t[1].round(4), 'sourcils', t[2].round(4)); demi = deformer(X, W, os_visage(C0, t, 13.)); d = X - np.array([0, 1.568, .106])
    g = .06 + .62 * np.exp(-((d - [0, -.030, -.012]) / [.034, .026, .040]) ** 2 @ np.ones(3)) + .60 * np.exp(-((np.abs(d) - [.032, 0, 0] - [0, .033, 0]) / [.022, .014, .05]) ** 2 @ np.ones(3)) + .28 * np.exp(-((d - [0, 0, -.015]) / [.050, .060, .050]) ** 2 @ np.ones(3)); bl = np.unique(np.r_[L, B]); g[bl] = 1
    p, q, uv = alleger(demi, f2, CIBLE_VISAGE, g, U); T = BVHTree.FromPolygons(demi.tolist(), f2.tolist()); H = [T.find_nearest(Vector(x)) for x in p]; fi = np.array([h[2] for h in H]); ec = max(h[3] for h in H); ba = np.array([barycentre(np.array(h[0]), demi[f2[h[2]]]) for h in H]); mix = lambda Y: (Y[f2[fi]] * ba[..., None]).sum(1)
    Nf = unit(normales(X[:len(P)], F)[o]); W54 = C.W[u][o]; ferme = mix(X); n_ = unit(mix(Nf) + .3 * normales(ferme, q)); w54 = mix(W54); wv = mix(W); dire(nom, 'visage', len(q), 'triangles, écart au détail %.4f m' % ec)
    _, Eb = aretes(q); bo = [b for b in boucles(Eb) if np.abs(p[b, 0]).max() < xc + .006 and p[b, 2].min() > .05]; bo = max(bo, key=len); dire(nom, 'bord des lèvres', len(bo), 'sommets'); return dict(P=ferme, N=n_, W54=w54, W=wv, F=q, U=vers_atlas(uv, lien), bouche=interieur(ferme, wv, bo, xc), larmes=larmes(ferme, q, wv, w54, n_), C0=C0, t=t, J=J)


# ---------------------------------------------------------------- les deux gestes, aux mêmes instants que la scène (src/kivunda2012.c)
def cles(t, K):
    """valeurs entre des instants, passages doux"""
    k = [c[0] for c in K]; i = int(np.clip(np.searchsorted(k, t, side='right') - 1, 0, len(k) - 2)); u = float(liss((t - k[i]) / (k[i + 1] - k[i]))); return np.array(K[i][1:], float) * (1 - u) + np.array(K[i + 1][1:], float) * u
def choc(t, C): return sum(max(0, 1 - abs(t - c - .09) / .09) if t < c + .09 else max(0, 1 - (t - c - .09) / .36) ** 2 for c in C if t >= c)
COUPS_CRI, COUPS_SOL, PLEURE = (.55, 1.25, 2.20, 3.10, 7.00), (.47, 1.35, 2.30), 4.45
def sanglot(t):
    u = t - PLEURE
    for a, b in ((0., .98), (1.30, 2.28)):
        if a <= u < b: return .5 - .5 * math.cos(2 * math.pi * (u - a) / .21), 0.
    return 0., 1. if .98 <= u < 1.30 or 2.28 <= u < 2.6 else 0.
def mimique_cri(t):
    """d'abord les coups, puis il crie (deux fois), puis il pleure"""
    s = min(1., choc(t, COUPS_CRI)); pl = cles(t, [(4.2, 0), (4.9, 1), (7.3, 1)])[0]; sa, air = sanglot(t); crie = cles(t, [(0, 0), (1.30, 0), (1.45, 1), (2.75, 1), (2.95, 0), (3.15, 0), (3.30, 1), (4.1, 1), (4.4, 0), (8, 0)])[0]; tr = (math.sin(t * 31) + math.sin(t * 19)) * (.5 + crie)
    return dict(machoire=max(0, 2.5 + 7 * s * (1 - crie) + 21 * crie + tr * .4 + pl * (5 + 7 * sa + 4 * air)), paupieres=float(np.clip(.10 + .75 * s * (1 - crie * .5) + .42 * crie + pl * (.36 + .30 * sa) + .02 * tr, 0, 1)), sourcils=-.55 * (1 - crie) * (1 - pl) + .55 * crie - pl * (.95 - .15 * sa) + .4 * s * (1 - pl), coins=.35 * crie + pl * (.95 + .15 * sa), levre=float(np.clip(crie + .45 * s + pl * (.20 + .25 * sa), 0, 1)))
def mimique_sol(t):
    """à terre : le regard s'éteint"""
    s = min(1., choc(t, COUPS_SOL)); e = float(liss((t - 3.4) / 1.8)); return dict(machoire=8 + 6 * s - 2 * e, paupieres=.25 + .55 * s * (1 - e) + .20 * e, sourcils=-.8 * (1 - e) - .3 * e, coins=.7 * (1 - .6 * e), levre=.25 + .3 * s)


def gestes_scene(mkm, glb):
    """les gestes de l'ancien fichier (même squelette), pieds et genoux reposés sur le sol. Rend {nom: matrices globales (n, 54, 4, 4)}"""
    sys.argv = ['anim.py', glb, os.path.join(TRAV, 'rien.npz')]; import gestes as G; from anim import rot, S, I, N, unit as u_
    b = open(mkm, 'rb').read(); p, o, c, t = struct.unpack('<4I', b[4:20]); q = 20
    for _ in range(t): w, _, n, _ = struct.unpack('<4H', b[q:q + 8]); q += 1032 + sum((w >> l) ** 2 for l in range(n))
    for _ in range(p): nb, ns, ni, _ = struct.unpack('<3Hh', b[q + 8:q + 16]); q += 16 + ns * 44 + ni * 2 + (ni & 1) * 2
    R = {}
    for _ in range(c):
        nom = b[q:q + 16].split(b'\0')[0].decode(); n, ips, bo, _ = struct.unpack('<4H', b[q + 16:q + 24]); q += 24; m = np.frombuffer(b, '<f4', 12 * o * n, q).reshape(n, o, 3, 4).astype(float); q += 48 * o * n; M = np.zeros((n, 54, 4, 4)); M[:, :, :3] = m[:, :54]; M[:, :, 3, 3] = 1; R[nom] = (M @ S.lie, ips)
    def pose_de(m):
        T, Q = np.zeros((N, 3)), np.zeros((N, 4))
        for k in range(N): l = np.linalg.inv(S.dessus if S.pere[k] < 0 else m[S.pere[k]]) @ m[k]; T[k] = l[:3, 3]; Q[k] = G.mat_quat(G.droit(l[:3, :3]))
        return G.Pose(T, Q)
    m, ips = R['mw_cri']; L = []
    for x in m:                                               # à genoux : les genoux sur le sol, le dessus du pied couché vers l'arrière
        x = x.copy(); x[:, 1, 3] += max(0, .058 - min(x[I[c + 'LowerLeg'], 1, 3] for c in ('Left', 'Right'))); P = pose_de(x)
        for c, sg in (('Left', 1), ('Right', -1)): f = P.G[I[c + 'Foot'], :3, 3].copy(); f[1] = .070; f[0] = sg * max(abs(f[0]), .125); G.jambe(P, c, G.m4(rot([0, 1, 0], -sg * 8) @ rot([1, 0, 0], 143) @ S.lie[I[c + 'Foot'], :3, :3], f))
        L.append(P.G.copy())
    R['mw_cri'] = (np.stack(L), ips); m, ips = R['mw_sol']; L = []
    for i, x in enumerate(m):                                 # sur le dos : le pied gauche posé à plat, puis la jambe s'allonge et le talon repose
        P = pose_de(x); k = float(liss((i / ips - 3.0) / 1.5)); f = P.G[I['LeftFoot'], :3, 3].copy(); f[1] = .090; f[2] += .05 * k; A0 = S.lie[I['LeftFoot'], :3, :3]; G.jambe(P, 'Left', G.m4(rot([0, 1, 0], 10 + 16 * k) @ rot([1, 0, 0], -72 * k) @ A0, f)); L.append(P.G.copy())
    R['mw_sol'] = (np.stack(L), ips); return R


def mains_ouvertes(e, W54, monde, XJ):
    """les deux mains ouvertes, doigts écartés comme dans l'ancien geste : (P, N, W, F, U) d'après la veste des FARDC"""
    P0, N54 = XJ.P0, XJ.NOMS; M = np.stack([np.eye(4)] * 54); r = monde[0]
    for c in ('Left', 'Right'):
        h = N54.index(c + 'Hand')
        for i, n in enumerate(N54):
            if n.startswith(c) and any(d in n for d in ('Thumb', 'Index', 'Middle', 'Ring', 'Little')): M[i] = P0[h] @ np.linalg.inv(r[h]) @ r[i] @ np.linalg.inv(P0[i])
    T = np.einsum('nb,bij->nij', W54, M); P = np.einsum('nij,nj->ni', T[:, :3, :3], e.P) + T[:, :3, 3]; N = unit(np.einsum('nij,nj->ni', T[:, :3, :3], e.N)); k = np.any([m[2] for m in e.mains], 0); F = e.F[k]; u = np.unique(F); inv = np.full(len(P), -1); inv[u] = np.arange(len(u)); return P[u], N[u], e.W[u], inv[F], e.U[k]


if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'essai':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for nom in sys.argv[3:]:
        r = tete_fine(nom); J = r['J']; import pickle; r['J'] = {k: J[k] for k in J.files}; pickle.dump(r, open(os.path.join(sys.argv[2], nom + '.pkl'), 'wb'))
elif __name__ == '__main__':
    MKM, SORTIE = sys.argv[1:3]; GLB = SRC + '/soldat.glb'; import exporter_jeu as XJ; from PIL import Image; bpy.ops.wm.read_factory_settings(use_empty=True)
    R = gestes_scene(MKM, GLB); LT = [54, 55, 56, 57, 58]; iT = XJ.OS.index('Head'); ST = XJ.S20[iT]; autres = (np.repeat(ST[None], 5, 0), LT); nul = lambda n: np.zeros((n, 20)); listes = []
    def morceaux_(nom, P, N, W20, WV, F, U, tex): W = np.c_[W20 * (1 - WV.sum(1))[:, None], WV]; return XJ.piece(nom, P, N, W, F, U, tex, None, autres)
    t_b = XJ.texture(image_bouche(), 64, 'bouche'); e = XJ.lire('haut', 'fardc'); mains_ = XJ.piece('mains_ouvertes', *mains_ouvertes(e, np.load(D + 'haut_fardc.npz')['W'], R['mw_cri'][0], XJ), -1)
    for nom in COINS:
        r = tete_fine(nom); J = r['J']; t = XJ.texture(Image.open(D + 'tete_%s.png' % nom), 512, 'tete_' + nom, True, 2); vers = lambda w: np.stack([w[:, np.nonzero(XJ.VERS == k)[0]].sum(1) for k in range(20)], 1); tete = nul(1); tete[0, iT] = 1; l = [(k, 0) for k in mains_]
        l += [(k, 0) for k in morceaux_('visage', r['P'], r['N'], vers(r['W54']), r['W'], r['F'], r['U'], t)]; k = J['piece'] != 0; F = J['F'][k]; u = np.unique(F); inv = np.full(len(J['P']), -1); inv[u] = np.arange(len(u)); U = J['U'][k].copy(); U[..., 1] = 1 - U[..., 1]
        l += [(k, 0) for k in morceaux_('coiffe', jeu(J['P'][u]), jeu(J['N'][u]), vers(J['W'][u]), np.zeros((len(u), 5)), inv[F], U, t)]
        q = r['bouche']; n = np.cumsum([0] + [len(x[0]) for x in q]); l += [(k, 0) for k in morceaux_('bouche', np.concatenate([x[0] for x in q]), np.concatenate([x[1] for x in q]), np.repeat(tete, n[-1], 0), np.concatenate([x[2] for x in q]), np.concatenate([x[3] + n[i] for i, x in enumerate(q)]), np.concatenate([x[4] for x in q]), t_b)]
        for e_, q in enumerate(r['larmes']): n = np.cumsum([0] + [len(x[0]) for x in q]); l += [(k, 5 + e_) for k in morceaux_('larmes', np.concatenate([x[0] for x in q]), np.concatenate([x[1] for x in q]), vers(np.concatenate([x[3] for x in q])), np.concatenate([x[2] for x in q]), np.concatenate([x[4] + n[i] for i, x in enumerate(q)]), np.concatenate([x[5] for x in q]), t_b)]
        listes.append((nom, l, r['C0'], r['t']))
    C0, tr = listes[0][2], listes[0][3]; IL = np.linalg.inv(XJ.LIE); rang = np.zeros(64, np.uint8); rang[:54] = [XJ.GESTES_OS.index(XJ.H54[XJ.OS[XJ.VERS[i]]]) if n != 'Arme' else 0 for i, n in enumerate(XJ.NOMS)]; rang[54:59] = 21 + np.arange(5)      # mêmes charnière et déplacements pour les trois visages (écarts sous le millimètre)
    dire('charnières', [np.round(x[2], 4).tolist() for x in listes])
    with open(SORTIE, 'wb') as f:
        f.write(b'VIS1' + struct.pack('<5If', len(XJ.TEX), len(XJ.PIECES), len(listes), len(R), 26, XJ.ECH) + rang.tobytes() + b'\0' * 4); n0 = f.tell(); assert n0 == 96; n1, n2 = XJ.ecrire_formes(f)
        for nom, l, _, _ in listes: f.write(struct.pack('<16sI', nom.encode(), len(l)) + b''.join(struct.pack('<2H', k, a) for k, a in l))
        n3 = f.tell(); jT = XJ.NOMS.index('Head')
        for nom, mim in (('mw_cri', mimique_cri), ('mw_sol', mimique_sol)):
            m, ips = R[nom]; K = m @ IL; V = np.stack([[K[i, jT] @ np.linalg.inv(ST) @ M @ ST for M in os_visage(C0, tr, **mim(i / ips))] for i in range(len(m))]); g = np.concatenate([K[:, XJ.GESTES_OS], V], 1); f.write(struct.pack('<16s4H', nom.encode(), len(m), int(ips), 0, 0) + g[:, :, :3].astype('<f4').tobytes())
        dire(os.path.basename(SORTIE), f.tell(), 'octets : textures', n1 - n0, 'maillages', n2 - n1, 'gestes', f.tell() - n3)
    for nom, l, _, _ in listes: dire(nom, len(l), 'morceaux', sum(XJ.PIECES[k][5] for k, a in l if a in (0, 7)), 'triangles')
