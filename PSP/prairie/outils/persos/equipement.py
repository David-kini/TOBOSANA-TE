"""Équipements posés sur les vêtements, dans la pose de modelage : gilets, poches, bretelles, ceinturon, col, écussons, bottes.
Chaque pièce : version détaillée (cuisson de la texture) + version légère (jeu), matière, poids des os."""
import numpy as np, math
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d, gaussian_filter
from commun import *
from formes import *


def hash_nom(n): return sum(ord(c) * (i + 7) for i, c in enumerate(n))


class Piece:
    def __init__(s, nom, atlas, haut, bas, poids, densite=1., comme=None, angle=50, **a):
        """haut : [(P, F, matière, uv ou None)], bas : (P, F), poids : (n, 54) ou fonction(P)"""
        s.nom, s.atlas, s.haut, s.bas, s.poids, s.densite, s.comme, s.angle, s.a = nom, atlas, haut, bas, poids, densite, comme, angle, a


class Fabrique:
    def __init__(s, corps, veste, pantalon, atlas_haut='haut', atlas_bas='bas'):
        s.C = corps; s.V = veste; s.B = pantalon; s.pieces = []; s.ah, s.ab = atlas_haut, atlas_bas; i = corps.i; s.i = i
        W = veste['W']; s.bras = W[:, [k for n, k in i.items() if any(x in n for x in ('UpperArm', 'LowerArm', 'Hand'))]].sum(1); F = veste['F']; t = F[(s.bras[F].max(1) < .5) & (veste['P'][F][:, :, 2].max(1) < 1.52)]
        s.torse = Surface(veste['P'], t); s.veste = Surface(veste['P'], F); s.pant = Surface(pantalon['P'], pantalon['F']); s._profil()

    # ---- poids
    def tronc(s, z):
        """bassin et dos selon la hauteur"""
        z = np.atleast_1d(np.asarray(z, float)); n = ['Hips', 'Spine', 'Chest', 'UpperChest']; h = [.955, 1.075, 1.205, 1.335]; W = np.zeros((len(z), 54))
        for k, m in enumerate(n): W[:, s.i[m]] = np.interp(z, h, np.eye(4)[k])
        return W
    def rigide(s, z): w = s.tronc([z]); return lambda P: np.repeat(w, len(P), 0)
    def os(s, **k):
        w = np.zeros((1, 54))
        for n, v in k.items(): w[0, s.i[n]] = v
        return lambda P: np.repeat(w, len(P), 0)
    def comme(s, src):
        kd = cKDTree(src['P'] if isinstance(src, dict) else src[0]); Ws = src['W'] if isinstance(src, dict) else src[1]
        def f(P): d, i = kd.query(P, k=6); w = 1 / np.maximum(d, 1e-4); w /= w.sum(1, keepdims=True); return (Ws[i] * w[..., None]).sum(1)
        return f

    # ---- enveloppe du torse en coordonnées (angle, hauteur) : angle 0 devant, positif vers sa gauche
    def _profil(s):
        s.AG = np.radians(np.arange(-180, 180, 5.)); s.HG = np.arange(.90, 1.50, .02); R = np.full((len(s.HG), len(s.AG)), np.nan)
        for i, h in enumerate(s.HG):
            for j, a in enumerate(s.AG):
                d = np.array([math.sin(a), -math.cos(a), 0]); t = s.torse.rayon(np.array([0, .02, h]) + d * .5, -d, .48)
                if t: R[i, j] = .5 - t[2]
        for i in range(len(s.HG)):
            ok = ~np.isnan(R[i]); 
            if ok.sum() > 8: x = np.r_[s.AG[ok] - 2 * np.pi, s.AG[ok], s.AG[ok] + 2 * np.pi]; R[i] = np.interp(s.AG, x, np.tile(R[i, ok], 3))
        k = np.nonzero(~np.isnan(R[:, 0]))[0]; R[:k[0]] = R[k[0]]; R[k[-1]:] = R[k[-1]]
        # contour convexe puis lissage : un gilet est raide, il ne suit pas les plis
        H = np.empty_like(R); G = s.AG
        for i in range(len(R)): sup = np.array([(R[i] * np.cos(G - g)).max() for g in G]); cc = np.cos(G[:, None] - G[None]); H[i] = np.where(cc > .3, sup[None] / np.maximum(cc, .3), 9).min(1)
        M = np.maximum(R, .5 * R + .5 * H); s.R = gaussian_filter(np.maximum(M, gaussian_filter(M, (1.5, 1), mode=('nearest', 'wrap'))), (1.2, .8), mode=('nearest', 'wrap'))
    def ray(s, a, h):
        from scipy.ndimage import map_coordinates
        a, h = np.broadcast_arrays((np.asarray(a, float) + np.pi) % (2 * np.pi), np.asarray(h, float)); f = a.shape
        return map_coordinates(np.c_[s.R, s.R[:, :1]], [np.clip((h.ravel() - s.HG[0]) / .02, 0, len(s.HG) - 1), a.ravel() / np.radians(5)], order=1, mode='nearest').reshape(f)
    def pt(s, a, h, e=0.):
        """point de l'enveloppe à e mètres du vêtement"""
        a, h = np.broadcast_arrays(np.asarray(a, float), np.asarray(h, float)); r = s.ray(a, h) + e; return np.stack([np.sin(a) * r, .02 - np.cos(a) * r, h + 0.], -1)
    def nor(s, a, h):
        p = s.pt(a, h); u = s.pt(a + .06, h) - s.pt(a - .06, h); v = s.pt(a, h + .02) - s.pt(a, h - .02); return unit(np.cross(u, v))
    def angle_x(s, x, h, devant=True):
        """angle dont le point de l'enveloppe a l'abscisse x"""
        g = np.radians(np.arange(-85, 85.1, .5)) + (0 if devant else np.pi); X = s.pt(g, np.full(len(g), h))[:, 0]; o = np.argsort(X); return float(np.interp(x, X[o], g[o]))

    def ajouter(s, *a, **k): s.pieces.append(Piece(*a, **k)); return s.pieces[-1]

    # ---- gilet : coque raide ouverte devant, bord ourlé
    def coque(s, nom, mat, a0, a1, bas, haut, ep=.014, na=(150, 22), nh=(64, 6), base=.004):
        """a0..a1 en degrés (peut passer par le dos), bas et haut : fonctions de l'angle"""
        def fab(n, m, det):
            A = np.radians(np.linspace(a0, a1, n)); P = []; 
            for a in A:
                d = np.degrees((a + np.pi) % (2 * np.pi) - np.pi); b, h = bas(d), haut(d); z = np.linspace(b, h, m); aa = np.full(m, a)
                q = s.pt(aa, z, ep); 
                if det: u = np.minimum(z - b, h - z) / .010; q = s.pt(aa, z, ep * (.55 + .45 * np.sqrt(np.clip(1 - (1 - np.clip(u, 0, 1)) ** 2, 0, 1))))
                P.append(np.vstack([s.pt(a, b, base)[None], q, s.pt(a, h, base)[None]]))
            k = m + 2; P = np.array(P).reshape(-1, 3); F = grille(n, k)
            if det: P += unit((P - [0, .02, 0]) * [1, 1, 0]) * (bruit(P * [1, 1, .6], 40, 5, 6) * .0016 + bruit(P * [.4, .4, 1], 90, 6, 4) * .0008)[:, None]
            c = [np.array([(b, b + j, b + j + 1) for j in range(1, k - 1)]) for b in (0, (n - 1) * k)]; F = np.vstack([F, c[0], c[1][:, ::-1]]); return P, orienter(P, F, (P - [0, .02, 0]) * [1, 1, 0])
        s.ajouter(nom, s.ah, [(*fab(na[0], nh[0], True), mat, None)], fab(na[1], nh[1], False), lambda P: s.tronc(P[:, 2]))

    def poche(s, nom, mat, a, h, l, ht, e, rabat=.36, base=.014, bouton='bouton', bombe=.006, atlas=None, surf=None, poids=None, penche=0, sangle=None, comme=None, mat2=None, densite=1., courbe=2.2, plis=.0011):
        """poche à rabat posée sur le gilet (angle a en degrés, hauteur h de son centre) ou sur une surface (point, normale)"""
        if surf is None: r = math.radians(a); M = repere(s.pt(r, h, base - .003), s.nor(r, h))
        else: M = repere(surf[0], surf[1])
        if penche: c, g = math.cos(math.radians(penche)), math.sin(math.radians(penche)); T = np.eye(4); T[:2, :2] = [[c, -g], [g, c]]; M = M @ T
        H = []; (P, F), low = boite(l, ht, e, .010, 12, bombe, bas=(2, 3, 1)); w = liss((P[:, 1] / ht + .5) * 1.4); P[:, 2] *= .80 + .20 * (1 - w * .6); P[:, 0] *= 1 + .03 * np.sin(P[:, 1] / ht * 9); H.append((P, F, mat, None))
        if rabat:   # rabat épais, un peu plus large, avec surpiqûre
            hr = ht * rabat; (R, G), _ = boite(l * 1.05, hr, .010, .0045, 10); w = np.clip((R[:, 1] / hr + .5), 0, 1); R[:, 2] += e * (.80 + .20 * (1 - liss((.5 + (ht / 2 - hr / 2 + R[:, 1]) / ht) * 1.4) * .6)) - .0015 + bombe * (1 - (R[:, 0] / l * 2) ** 2).clip(0) * .8 - .010 * np.clip(w - .82, 0, 1) / .18 * .8; R[:, 1] += ht / 2 - hr / 2 + .003; R[:, 1] -= .008 * (1 - (R[:, 0] / l * 2) ** 2).clip(0) * (1 - w); H.append((R, G, mat2 or mat, None))
            zb = e * .92 + .010 + bombe * .7; yb = ht / 2 - hr + .012
            if bouton == 'bouton': b, f = tube([[0, yb, zb - .004], [0, yb, zb + .0025]], .0058, 14); H.append((b, f, 'metal_noir', None))
            if bouton == 'sangle':
                (b, f), _ = boite(.020, hr * 1.35, .004, .0015, 5); b[:, 1] += yb + hr * .15; b[:, 2] += zb - .003; H.append((b, f, mat + '_sangle', None)); (b, f), _ = boite(.026, .014, .006, .002, 4); b[:, 1] += yb - hr * .30; b[:, 2] += zb - .003; H.append((b, f, 'plastique', None))
        # surpiqûre du bord
        z0 = e * .9; p = np.array([[-l * .43, ht * .5 - ht * rabat - .004, z0], [-l * .43, -ht * .44, z0 * .97], [l * .43, -ht * .44, z0 * .97], [l * .43, ht * .5 - ht * rabat - .004, z0]])
        p[:, 2] += .001; H.append((*tube(np.vstack([np.linspace(p[k], p[k + 1], 8) for k in range(3)]), .0009, 5), 'couture', None))
        p, f = low; p = p.copy(); g = abs(hash_nom(nom)) % 97       # la poche épouse la rondeur du corps ; toile un peu fripée
        def finir(q, r=True): q = q.copy(); q[:, 2] += (bruit(q * [1, 1, .3], 75, g, 5) * plis + bruit(q * [.35, 1, .3], 150, g + 1, 4) * plis * .6 if r else 0) * np.clip(q[:, 2] / (e * .5), 0, 1); q[:, 2] -= courbe * q[:, 0] ** 2; return q
        H = [(finir(a_), b_, c_, d_) for a_, b_, c_, d_ in H]
        if rabat:   # version légère : le rabat dépasse, le bas de la poche est un peu rentré
            y = p[:, 1] / ht; q = np.abs(y + .5 - 1 / 3) < .02; q2 = np.abs(y + .5 - 2 / 3) < .02; p[q, 1] = (.5 - rabat - .02) * ht; p[q2, 1] = (.5 - rabat + .02) * ht; dv = p[:, 2] > e * .5; p[dv & (q2 | (y > .4)), 2] += .009; p[(q2 | (y > .4)), 0] *= 1.05
        w = s.rigide(h) if poids is None else poids
        s.ajouter(nom, atlas or s.ah, [(placer(M, a_), b_, c_, d_) for a_, b_, c_, d_ in H], (placer(M, finir(p, False)), f), w, densite, comme); return M

    def bretelle(s, nom, mat, x, zav, xar, zar, larg=.052, ep=.011, base=.004, boucle=True, za=None):
        """sangle d'épaule : du haut du devant au haut du dos, par-dessus l'épaule"""
        pts = []; N = []
        for t in np.linspace(0, 1, 40):   # éventail de rayons dans le plan vertical, de devant à derrière
            f = math.radians(-8 + 196 * t); xx = x + (xar - x) * t; o = np.array([xx, .035, 1.30]); d = np.array([0, -math.cos(f), math.sin(f)]); h = s.veste.rayon(o + d * .4, -d, .4)
            if h: pts.append(h[0]); N.append(d)
        pts = np.array(pts); q = np.array([s.veste.normale_douce(p, .03) for p in pts]); pts = gaussian_filter1d(pts, 1.6, axis=0, mode='nearest'); a = np.nonzero(pts[:, 2] > zav)[0][0]; r = np.nonzero(pts[:, 2] > zar)[0][-1]; k0, k1 = max(a - 1, 0), min(r + 2, len(pts)); pts, q = pts[k0:k1], q[k0:k1]
        d0 = s.pt(np.array(s.angle_x(x, zav)), zav, .010); d1 = s.pt(np.array(s.angle_x(xar, zar, False)), zar, .012); pts = np.vstack([d0 - [0, 0, .02], d0, pts[1:-1] + q[1:-1] * base, d1, d1 - [0, 0, .02]]); C = chemin(pts, 60)
        def nn(C): i = cKDTree(s.V['P']).query(C)[1]; m = s.veste.N[i]; m[:, 0] *= .35; return unit(gaussian_filter1d(unit(m), len(C) / 14, axis=0, mode='nearest'))
        N = nn(C); L = np.full(60, larg); H = [(*ruban(C, N, L, ep), mat, None)]
        for sg in (-1, 1): e = C + np.cross(N, unit(np.gradient(C, axis=0))) * sg * larg * .40 + N * (ep + .0006); H.append((*tube(e, .0010, 5), 'couture', None))
        if boucle:   # boucle et sangle de réglage devant
            k = int(np.argmin(np.abs(C[:30, 2] - (zav + .045)))); M = repere(C[k] + N[k] * ep, N[k]); (b, f), _ = boite(larg * .72, .030, .008, .003, 6); H.append((placer(M, b), f, 'plastique', None)); g = ruban(C[2:k + 1] + N[2:k + 1] * ep, N[2:k + 1], larg * .5, .004); H.append((*g, mat + '_sangle', None))
        Cb = chemin(pts, 9); s.ajouter(nom, s.ah, H, ruban(Cb, nn(Cb), larg, ep + .001, False), lambda P: s._epaule(P))
    def _epaule(s, P):
        W = s.tronc(P[:, 2]); g = np.where(P[:, 0] > 0, s.i['LeftShoulder'], s.i['RightShoulder']); k = .45 * liss((P[:, 2] - 1.38) / .08); W *= (1 - k)[:, None]; W[np.arange(len(P)), g] += k; return W

    def ceinture(s, nom, mat, z=.998, larg=.050, ep=.006, base=.004, boucle='metal', atlas=None):
        def fab(n, det): a = np.linspace(-np.pi, np.pi, n, endpoint=False); C = s.pt(a, np.full(n, z), base); N = unit((C - [0, .02, z]) * [1, 1, 0]); return ruban(C, N, larg, ep, det, True)
        H = [(*fab(120, True), mat, None)]
        for dz in (-.4, .4): a = np.linspace(-np.pi, np.pi, 120, endpoint=False); H.append((*tube(s.pt(a, np.full(120, z + dz * larg), base + ep), .0009, 5, True), 'couture', None))
        if boucle: M = repere(s.pt(0., z, base + ep - .001), np.array([0, -1., 0])); (b, f), _ = boite(.060, .046, .008, .004, 7); (b2, f2), _ = boite(.044, .030, .0095, .003, 6); H += [(placer(M, b), f, 'metal_noir', None), (placer(M, b2), f2, mat, None)]
        s.ajouter(nom, atlas or s.ah, H, fab(16, False), lambda P: s.tronc(np.full(len(P), z - .01)))

    def dorsal(s, nom, mat, texte=None, z0=1.035, z1=1.435, l=.315, e=.040, poches=True, col=None):
        """panneau du dos, raide, coins arrondis, avec le nom de l'unité"""
        hc = (z0 + z1) / 2; H = z1 - z0
        def fab(nx, nz, det):
            u, v = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(-1, 1, nz), indexing='ij'); u, v = u.ravel(), v.ravel(); zz = hc + v * H / 2; lar = l / 2 * (1 - .10 * liss((v - .55) / .45) ** 1.5)
            x = u * lar; dos = np.array([s.pt(np.array(np.pi - .001), h_)[1] for h_ in np.linspace(z0 - .01, z1 + .01, 30)]); yb = np.interp(zz, np.linspace(z0 - .01, z1 + .01, 30), gaussian_filter1d(dos, 4)); courb = .10 * x ** 2 / .15 ** 2 * .22; du = (1 - np.abs(u)) * lar; dv = (1 - np.abs(v)) * H / 2
            if det: c = .028; b = np.minimum(du, dv); q = np.hypot(np.clip(c - du, 0, None), np.clip(c - dv, 0, None)); t = np.clip(1 - q / c, 0, 1); ee = e * np.sqrt(np.clip(1 - (1 - np.clip(t * c / .014, 0, 1)) ** 2, 0, 1)); y = yb - courb + ee + (bruit(np.stack([x, zz], 1), 34, 8, 6) * .0016 + bruit(np.stack([x * .4, zz], 1), 95, 9, 4) * .0007) * (ee / e)
            else: bd = (np.abs(u) > .99) | (np.abs(v) > .99); y = yb - courb + np.where(bd, .0, e); x = np.where((np.abs(u) > .99) | (np.abs(v) > .99), x, x * 1.0)
            P = np.stack([x, y, zz], 1); f = grille(nx, nz); return P, orienter(P, f, np.tile([0, 1., 0], (len(P), 1)))
        # version légère : bord vertical + face
        us = np.array([-1, -.93, -.45, 0, .45, .93, 1]); vs = np.array([-1, -.95, -.2, .5, .95, 1]); u, v = np.meshgrid(us, vs, indexing='ij'); u, v = u.ravel(), v.ravel(); zz = hc + v * H / 2; lar = l / 2 * (1 - .10 * liss((v - .55) / .45) ** 1.5); x = u * lar
        hz = np.linspace(z0 - .01, z1 + .01, 30); dos = gaussian_filter1d(np.array([s.pt(np.array(np.pi - .001), h_)[1] for h_ in hz]), 4); s.dos_y = lambda x, z: np.interp(z, hz, dos) - .022 * x ** 2 / .15 ** 2
        bd = (np.abs(u) > .99) | (np.abs(v) > .99); y = s.dos_y(x, zz) + np.where(bd, -.004, e); coin = (np.abs(u) > .9) & (np.abs(v) > .9); x = np.where(coin, x * .965, x); zz = np.where(coin, hc + (zz - hc) * .975, zz); P = np.stack([x, y, zz], 1); f = grille(len(us), len(vs)); low = (P, orienter(P, f, np.tile([0, 1., 0], (len(P), 1))))
        G = [(*fab(110, 140, True), mat, None)]; face = lambda x, z: np.array([x, s.dos_y(np.array(x), np.array(z)) + e, z])
        def ligne(a, b, r=.0012, m='couture'): t = np.linspace(0, 1, 30); G.append((*tube(np.array([face(a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k) for k in t]), r, 5), m, None))
        # rabat du haut, encadrement du nom
        zr = z1 - .068; t = np.linspace(-1, 1, 40); C = np.array([face(k * l * .47, zr) for k in t]); G.append((*ruban(C, np.tile([0, 1., 0], (40, 1)), .012, .005), mat, None)); ligne((-l * .46, zr - .012), (l * .46, zr - .012)); ligne((-l * .45, z1 - .012), (l * .45, z1 - .012))
        if texte:
            zc = zr - .083; m, n = 60, 24; u, v = np.meshgrid(np.linspace(-1, 1, m), np.linspace(-1, 1, n), indexing='ij'); lx, lz = l * .425, .046; P = np.array([face(a * lx, zc + b * lz) + [0, .0065, 0] for a, b in zip(u.ravel(), v.ravel())]); f = grille(m, n); f = orienter(P, f, np.tile([0, 1., 0], (len(P), 1))); uv = np.stack([.5 - u.ravel() / 2, .5 + v.ravel() / 2], 1); G.append((P, f, 'texte_' + texte, uv[f]))   # vu de dos : sa gauche est à gauche
        s.ajouter(nom, s.ah, G, low, lambda P: s.tronc(P[:, 2]))
        if poches:
            for k, x in enumerate((-.074, .074)): p = face(x, z0 + .078); s.poche(nom + '_p%d' % k, mat, 0, z0 + .078, .132, .120, .030, .34, surf=(p - [0, .002, 0], np.array([0, 1., 0]) + np.array([.12 * np.sign(x), 0, 0])), bouton=None)

    # ---- cols, pattes, écussons
    def bande(s, nom, mat, pts, larg, ep=.004, base=.002, surf=None, atlas=None, poids=None, bas=None, extra=(), n=40):
        """bande de tissu posée sur une surface : pts = suite de (origine, direction) de rayons"""
        S = surf or s.veste; C = np.array([S.proche(p)[0] for p in pts]); C = chemin(C, n); C = np.array([S.proche(p)[0] for p in C]); N = np.array([S.normale_douce(p, .02) for p in C]); C = C + N * base; H = [(*ruban(C, N, larg, ep), mat, None)] + list(extra)
        if bas is None: return H
        k = np.linspace(0, n - 1, bas).round().astype(int); s.ajouter(nom, atlas or s.ah, H, ruban(C[k], N[k], larg, ep, False), poids or s.comme(s.V)); return C, N

    def decal(s, nom, mat, centre, normale, haut, l, h, surf, atlas=None, poids=None, base=.0022, bas=True, forme='carre', penche=0):
        """écusson souple plaqué sur une surface"""
        M = repere(centre, normale, haut)
        if penche: c, g = math.cos(math.radians(penche)), math.sin(math.radians(penche)); T = np.eye(4); T[:2, :2] = [[c, -g], [g, c]]; M = M @ T
        def fab(nx, ny):
            u, v = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(-1, 1, ny), indexing='ij'); u, v = u.ravel(), v.ravel(); P = []
            for a, b in zip(u, v):
                o = placer(M, np.array([[a * l / 2, b * h / 2, .05]]))[0]; r = surf.rayon(o, -M[:3, 2], .12); P.append(r[0] + M[:3, 2] * base if r else o - M[:3, 2] * .05)
            P = np.array(P); f = grille(nx, ny); f = orienter(P, f, np.tile(M[:3, 2], (len(P), 1))); return P, f, np.stack([.5 + u / 2, .5 + v / 2], 1)
        P, f, uv = fab(26, 26); return [(P, f, mat, uv[f])]

    # ---- bottes à lacets : semelle, bout arrondi, tige haute sous le pantalon
    def bottes(s, mat, semelle='semelle', atlas=None):
        C = s.C; A, O, G = C.J['LeftFoot'], C.J['LeftToes'], C.J['LeftLowerLeg']; ax = unit((O - A) * [1, 1, 0]); la = np.array([-ax[1], ax[0], 0]); pied = C.P[(C.P[:, 2] < .07) & (C.P[:, 0] > 0)]; u = pied @ ax; v = pied @ la; u0, u1 = u.min() - .010, u.max() + .016; vc = (v.min() + v.max()) / 2; axe = lambda z: A + (G - A) * np.maximum(0, z - A[2]) / (G[2] - A[2])
        Z = [-.002, .020, .0235, .030, .046, .060, .073, .088, .106, .128, .158, .195, .235, .280, .312]; ca = lambda z: axe(z) @ ax
        ub = [u0 + .004, u0 - .003, u0 + .002, u0 + .001, u0 + .001, u0 + .003, u0 + .005, u0 + .007, u0 + .010] + [ca(z) - r for z, r in zip(Z[9:], (.056, .053, .054, .057, .059, .060))]; uf = [u1 - .012, u1 + .004, u1 - .001, u1 - .000, u1 - .002, u1 - .008, u1 - .027, u1 - .068, u1 - .108] + [ca(z) + r for z, r in zip(Z[9:], (.066, .056, .054, .056, .058, .059))]
        w = [.045, .050, .0475, .0485, .0480, .0455, .0425, .0400, .0390, .0405, .0420, .0450, .0490, .0525, .0535]
        def fab(zs, na, det):
            P = []
            for z in zs:
                b, f, l = np.interp(z, Z, ub), np.interp(z, Z, uf), np.interp(z, Z, w); cu, ru = (b + f) / 2, (f - b) / 2; dv = (axe(z) @ la - vc) * liss((z - .05) / .07); bas_ = 1 - liss((z - .07) / .06)
                for k in range(na):
                    t = 2 * math.pi * k / na; c, n = math.cos(t), math.sin(t); e = .74 + .20 * (1 - bas_); r = (1 + math.copysign(abs(c) ** e, c)) / 2; et = np.interp(r, [0, .22, .45, .74, 1], [.80, .82, .84, 1.0, .90]) * bas_ + (1 - bas_); q = ax * (cu + ru * math.copysign(abs(c) ** e, c)) + la * (vc + dv + l * et * math.copysign(abs(n) ** e, n) - .006 * (r - .5) * bas_); P.append([q[0], q[1], z])
            P = np.array(P); n = len(zs); F = grille(n, na, True); ce = np.repeat(np.array([ax * ((np.interp(z, Z, ub) + np.interp(z, Z, uf)) / 2) + la * (vc + (axe(z) @ la - vc) * liss((z - .05) / .07)) + [0, 0, z] for z in zs]), na, 0); F = orienter(P, F, P - ce); F = np.vstack([F, [(0, k, k + 1) for k in range(1, na - 1)]]); f = F[-1]; nn = np.cross(P[f[1]] - P[f[0]], P[f[2]] - P[f[0]])
            if nn[2] > 0: F[-(na - 2):] = F[-(na - 2):, ::-1]
            return P, F, P - ce
        zs = np.concatenate([np.linspace(-.002, .020, 6), [.0225, .0238], np.linspace(.026, .312, 66)]); P, F, D = fab(zs, 84, True); hz = P[:, 2]; D = unit(D * [1, 1, .15]); pli = np.sin(hz * 260 + 3 * np.sin(P @ ax * 40)) * .0011 * np.exp(-((hz - .135) / .035) ** 2) + bruit(P, 90, 3) * .0006; P = P + D * (pli * (hz > .03))[:, None]
        sm = P[F][:, :, 2].mean(1) < .0237; cran = (np.sin(P @ ax * 330) > .2) & (hz < .012); P[cran] -= D[cran] * .0025; H = [(P, F[~sm], mat, None), (P, F[sm], semelle, None)]; SB = Surface(P, F[~sm])
        def surf(z, lat, e=0.):   # point sur le devant de la botte, écart latéral lat
            o = axe(np.array(z)) * [1, 1, 0] + [0, 0, z] + la * lat; h = SB.rayon(o + ax * .3 + [0, 0, .06 if z < .13 else 0], unit(-ax * .3 - np.array([0, 0, .06 if z < .13 else 0])), .5); return (h[0] + h[1] * e, h[1]) if h else (o, ax)
        zl = np.linspace(.092, .296, 40); 
        for lat, lg, ep, m in ((0, .030, .0008, mat + '_sombre'), (.023, .013, .0022, mat), (-.023, .013, .0022, mat)): q = [surf(z, lat) for z in zl]; H.append((*ruban(np.array([p for p, _ in q]), np.array([n for _, n in q]), lg, ep), m, None))
        zr = np.linspace(.096, .286, 10)
        for i in range(9):
            for sg in (-1, 1): a, b = surf(zr[i], sg * .021, .003), surf(zr[i + 1], -sg * .021, .003); m_ = surf((zr[i] + zr[i + 1]) / 2, 0, .0045); H.append((*tube(chemin([a[0], m_[0], b[0]], 10), .0021, 6), 'lacet', None))
        for z in zr:
            for sg in (-1, 1): a = surf(z, sg * .022, .0018); H.append((*tube([a[0], a[0] + a[1] * .0018], .0034, 8), 'metal', None))
        # coutures : bout, contrefort, haut de tige
        for zz, lat in ((None, 0),): t = np.linspace(-1.2, 1.2, 40); q = []
        for k in t: a = ax * (u1 - .072 + .030 * (abs(k) / 1.2) ** 2) + la * (vc + math.sin(k) * .05); h = SB.rayon(np.array([a[0], a[1], .2]), np.array([0, 0, -1.]), .3); q.append(h[0] + h[1] * .0008 if h else None)
        q = np.array([p for p in q if p is not None]); H.append((*tube(q, .0013, 5), mat + '_sombre', None))
        LB = fab([-.002, .022, .048, .073, .106, .158, .235, .308], 12, False)[:2]
        i = s.i; 
        def poids(P):
            g = P[:, 0] > 0; W = np.zeros((len(P), 54)); Q = P * np.where(g, 1, -1)[:, None] ** np.array([1, 0, 0]); tt = liss((Q @ ax - (O @ ax - .025)) / .05) * (P[:, 2] < .09); h = liss((P[:, 2] - .100) / .055)
            for c, m in (('Left', g), ('Right', ~g)): W[m, i[c + 'Toes']] = tt[m] * .9; W[m, i[c + 'LowerLeg']] = (h * (1 - tt * .9))[m]; W[m, i[c + 'Foot']] = 1 - (tt * .9 + h * (1 - tt * .9))[m]
            return W
        s.ajouter('botte_g', atlas or s.ab, H, LB, poids, 1.0, angle=60); s.miroir('botte_g', 'botte_d')

    def miroir(s, src, nom):
        """copie symétrique (x -> -x) qui réutilise la même place dans la texture"""
        p = next(q for q in s.pieces if q.nom == src); m = np.array([-1, 1, 1.]); f = lambda W: W; per = np.array([s.i[n.replace('Left', '#').replace('Right', 'Left').replace('#', 'Right')] for n in s.C.noms]); po = p.poids
        H = [(P * m, F[:, ::-1], mat, None if uv is None else uv[:, ::-1]) for P, F, mat, uv in p.haut]; s.ajouter(nom, p.atlas, H, (p.bas[0] * m, p.bas[1][:, ::-1]), lambda P: po(P * m)[:, per], p.densite, src, p.angle)

    def cargo(s, mat, atlas=None):
        """poches à soufflet sur le côté des cuisses"""
        a, b = s.C.J['LeftUpperLeg'], s.C.J['LeftLowerLeg']; h = .665; c = np.array([np.interp(h, [b[2], a[2]], [b[0], a[0]]), .012, h]); d = unit([1, -.12, .02]); t = s.pant.rayon(c + d * .4, -d, .4); n = unit(d + .35 * s.pant.normale_douce(t[0], .05)); w = np.zeros((1, 54)); w[0, s.i['LeftUpperLeg']] = 1
        s.poche('cargo_g', mat, 0, h, .150, .190, .015, .30, bouton='bouton', bombe=.004, courbe=4.6, plis=.0016, atlas=atlas or s.ab, surf=(t[0] - n * .006, n), poids=lambda P: np.repeat(w, len(P), 0)); s.miroir('cargo_g', 'cargo_d')
