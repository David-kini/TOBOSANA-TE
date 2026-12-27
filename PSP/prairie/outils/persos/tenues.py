"""Les cinq tenues de l'image : FARDC, M23, et les trois « terroristes ». Dimensions relevées sur la planche de dev."""
import math
import numpy as np
from commun import *
from formes import *
from equipement import Fabrique
D = math.degrees


def degonfler(P, F, force=.70, fin=.009):
    """la simulation laisse les épaules bouffantes : autour de l'épaule, le tissu se rapproche du bras (les plis restent, moins hauts)"""
    C = Corps(Male=.8, Afro=1, Skinny=.10); S = Surface(poser(C.P, C.W, C.M0()), C.F); E, _ = aretes(F); D = np.zeros_like(P)
    for s in ('Left', 'Right'):
        a, b = C.J0[s + 'UpperArm'], C.J0[s + 'LowerArm']; u = ((P - a) @ (b - a)) / ((b - a) @ (b - a)); r = np.linalg.norm(P - a - u[:, None] * (b - a), axis=1); w = liss((u + .62) / .40) * liss((.90 - u) / .50) * (r < .17) * (P[:, 0] * a[0] > 0)
        for i in np.nonzero(w > .01)[0]:
            q, n, _ = S.proche(P[i]); v = P[i] - q; e = np.linalg.norm(v)
            if e > fin and v @ n > 0: D[i] = -v / e * (e - fin) * force * w[i]
    return P + lisser(D, E, 10)


def charger(nom, coupe=None, accent=1.35):
    """vêtement simulé, plis accentués ; coupe : hauteur où le bas est raccourci"""
    T = np.load(TRAV + '/tissu_%s.npz' % nom); P, F, W, uv, pan = T['P'], T['F'], T['W'], T['uv'].copy(), T['pan']
    if nom != 'pantalon':      # torse : motif enroulé, couture au milieu du dos (sous le panneau du gilet)
        q = pan < 2; r = T['R'][F[q]]; an = np.arctan2(r[:, :, 0], .02 - r[:, :, 1]); d = an - an[:, :1]; an = np.where(d > np.pi, an - 2 * np.pi, np.where(d < -np.pi, an + 2 * np.pi, an)); uv[q] = np.stack([an * .16, r[:, :, 2]], -1)
    E, Eb = aretes(F); P = P + accent * (P - lisser(P, E, 45, fixe=np.unique(Eb)))
    if nom != 'pantalon': P = degonfler(P, F)
    if coupe:
        b = P[:, 2]; q = (b < coupe) & (b > coupe - .02) & (np.abs(P[:, 0]) < .3); P = P.copy(); P[q, 2] = coupe; k = (P[F][:, :, 2] > coupe - .001).all(1) | (np.abs(P[F][:, :, 0]).min(1) > .28); F, uv, pan = F[k], uv[k], pan[k]
    return dict(P=P, F=F, W=W, uv=uv, pan=pan)


def devant(f, x, h): return D(f.angle_x(x, h))


def ouverture(f, mat, mat_ts, bas=1.335, col=True, boutons=True, hem=.845):
    """col de chemise ouvert sur un tee-shirt, revers, patte de boutonnage et boutons"""
    S = f.veste; C = f.C; cou = C.J['Neck']; avant = lambda x, z: (np.array([x, -.6, z]), np.array([0, 1., 0]))
    def tir(x, z, e=0.): h = S.rayon(*avant(x, z)); return h[0] + h[1] * e if h else np.array([x, -.10, z])
    # surface vue de devant : vêtement et cou réunis
    PB = poser(C.P, C.W, C.M0()); fc = C.F[(PB[C.F][:, :, 2].min(1) > 1.33) & (PB[C.F][:, :, 2].max(1) < 1.60) & (np.abs(PB[C.F][:, :, 0]).max(1) < .13) & ~C.bras[C.F].any(1)]; cou = Surface(PB, fc); f.cou = cou; VC = Surface(*fusion((f.V['P'], f.V['F']), (PB, fc)))
    def dev(x, z, e=0.):
        h = VC.rayon(np.array([x, -.6, z]), np.array([0, 1., 0])); return h[0] + np.array([0, -e, 0])
    # tee-shirt : triangle d'encolure jusqu'à la base du cou, bord côte
    n, m = 18, 11; P = []
    for i in range(n + 1):
        t = i / n
        for k in range(m): x = (k / (m - 1) * 2 - 1) * (.006 + .054 * min(1, t * 1.15) ** .9); zt = 1.449 + 5.5 * x * x; P.append(dev(x, bas - .004 + (zt - bas + .004) * t, .0030))
    P = np.array(P); F = orienter(P, grille(n + 1, m), np.tile([0, -1., 0], (len(P), 1))); H = [(P, F, mat_ts, None)]; e = P.reshape(n + 1, m, 3)[-1]; H.append((*tube(chemin(e, 24) + [0, -.0005, 0], .0042, 8), mat_ts, None))
    il, kl = [0, 6, 12, n], [0, m // 2, m - 1]; L = P.reshape(n + 1, m, 3)[np.ix_(il, kl)].reshape(-1, 3); f.ajouter('encolure', f.ah, H, (L - [0, .0030, 0], orienter(L, grille(4, 3), np.tile([0, -1., 0], (12, 1)))), lambda P: f.os(UpperChest=.8, Neck=.2)(P))
    if col:
        axe = lambda a, r, z: np.array([math.sin(math.radians(a)) * r, .015 - math.cos(math.radians(a)) * r, z])
        for sg, nom in ((1, 'g'), (-1, 'd')):      # revers + col rabattu : une pièce par côté, ouverte en V devant
            M = np.array([sg, 1, 1.]); hb = [dev(.004, bas - .004, .005), dev(.022, bas + .036, .007), dev(.038, bas + .076, .009)] + [axe(a, r, z) for a, r, z in ((62, .064, 1.462), (90, .071, 1.488), (120, .079, 1.506), (150, .083, 1.514), (180, .081, 1.516))]; bb = [dev(.010, bas - .014, .006), dev(.050, bas + .014, .007), dev(.090, bas + .040, .008), dev(.101, bas + .075, .009)]
            for a, r, z in ((92, .118, 1.455), (120, .130, 1.480), (150, .124, 1.474), (180, .116, 1.462)): p, nn, _ = S.proche(axe(a, r, z)); bb.append(p + nn * .009)
            ng = 64; haut, bord = chemin(np.array(hb), ng) * M, chemin(np.array(bb), ng) * M; mk = 13; G = np.zeros((ng, mk, 3))
            t = np.linspace(0, 1, ng); dh = unit((haut + bord) / 2 - np.array([0, .015, 1.42])); bo = .004 + .011 * liss((t - .30) / .25)
            for k in range(mk): u = k / (mk - 1); G[:, k] = haut * (1 - u) + bord * u + dh * (bo * math.sin(math.pi * u) ** .8)[:, None]
            G = G.reshape(-1, 3); Fg = orienter(G, grille(ng, mk), np.repeat(dh, mk, 0)); Ng = normales(G, Fg); I = G - Ng * .0038; ff = np.vstack([Fg, Fg[:, ::-1] + len(G)]); bd = []
            for a_, b_ in ([(i * mk + mk - 1, (i + 1) * mk + mk - 1) for i in range(ng - 1)] + [(k, k + 1) for k in range(mk - 1)] + [((ng - 1) * mk + k, (ng - 1) * mk + k + 1) for k in range(mk - 1)]): bd += [(a_, b_, b_ + len(G)), (a_, b_ + len(G), a_ + len(G)), (a_, b_ + len(G), b_), (a_, a_ + len(G), b_ + len(G))]
            Q = np.vstack([G, I]); FF = np.vstack([ff, bd]); H = [(Q, FF, mat, motif(Q, FF))]; g3, n3 = G.reshape(ng, mk, 3), Ng.reshape(ng, mk, 3); e = g3[:, mk - 2] + n3[:, mk - 2] * .0006; H.append((*tube(e[1:-1], .0010, 5), 'couture', None)); i0 = int(ng * .40); e = g3[i0, 1:-1] + n3[i0, 1:-1] * .0004; H.append((*tube(e, .0014, 5), 'couture', None))
            il = np.array([0, 9, 18, 26, 36, 50, ng - 1]); mi = (haut[il] + bord[il]) / 2 + dh[il] * (bo[il] * 1.1)[:, None]; L = np.stack([haut[il], mi, bord[il] + dh[il] * .002], 1).reshape(-1, 3); f.ajouter('col_' + nom, f.ah, H, (L, orienter(L, grille(len(il), 3), np.repeat(dh[il], 3, 0))), f.comme(f.V))
    # patte de boutonnage
    zz = np.linspace(bas + .010, hem, 50); C_ = np.array([tir(0, z) for z in zz]); C_ = np.stack([gaussian_filter1d(C_[:, k], 1.5) for k in range(3)], 1); N = np.array([S.normale_douce(p, .025) for p in C_]); r = ruban(C_ + N * .0005, N, .034, .0028); H = [(*r, mat, motif(*r))]
    for sx in (-1, 1): H.append((*tube(C_ + N * .0035 + [sx * .0125, 0, 0], .0008, 4), 'couture', None))
    if boutons:
        for z in np.arange(bas - .010, hem + .02, -.098): k = int(np.argmin(np.abs(zz - z))); H.append((*tube([C_[k] + N[k] * .003, C_[k] + N[k] * .0055], .0062, 14), 'plastique', None))
    f.ajouter('patte', f.ah, H, None, None)


from scipy.ndimage import gaussian_filter1d
def motif(P, F, dec=0.):
    """coordonnées de camouflage pour une pièce rapportée : à plat vu de devant ou de dos"""
    n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); q = P[F]; a = np.abs(n).argmax(1); u = np.where((a == 0)[:, None], q[:, :, 1] + .37, np.where((n[:, 1] > 0)[:, None], -q[:, :, 0] + .7, q[:, :, 0])); v = np.where((a == 2)[:, None], q[:, :, 1] + 1.1, q[:, :, 2]); return np.stack([u + dec, v], -1)


def manches(f, mat, court, col=None):
    """poignet boutonné (manche longue) ou revers roulé (manche courte)"""
    P, W, F = f.V['P'], f.V['W'], f.V['F']; _, Eb = aretes(F); uv = f.V['uv']
    for b in boucles(Eb):
        c = P[b].mean(0)
        if abs(c[0]) < .16 or c[2] < 1.0: continue
        s = 'Left' if c[0] > 0 else 'Right'; ax = unit(f.C.J0[s + ('LowerArm' if court else 'Hand')] - f.C.J0[s + ('UpperArm' if court else 'LowerArm')]); r = P[b] - c; r = r - (r @ ax)[:, None] * ax; e1 = unit(np.cross(ax, [0, 0, 1.] if not court else [0, 1., 0])); e2 = np.cross(ax, e1); an = np.arctan2(r @ e2, r @ e1); R = np.linalg.norm(r, axis=1); T = np.linspace(-np.pi, np.pi, 96, endpoint=False); o = np.argsort(an); rr = np.interp(T, np.r_[an[o] - 2 * np.pi, an[o], an[o] + 2 * np.pi], np.tile(R[o], 3)); rr = gaussian_filter1d(rr, 5, mode='wrap'); base = c - ax * (.020 if court else .024)
        if court: rr = np.maximum(rr, rr.mean() * .93)
        larg = .046 if court else .052; prof = [(-.5, .000), (-.5, .006), (-.40, .0095), (.38, .0095), (.5, .006), (.5, -.002), (.30, -.004)] if court else [(-.5, -.001), (-.5, .003), (-.44, .0045), (.44, .0045), (.5, .003), (.5, -.003), (.2, -.006)]
        def fab(n, prof):
            t = np.linspace(-np.pi, np.pi, n, endpoint=False); q = np.interp(t, T, rr, period=2 * np.pi); dd = np.cos(t)[:, None] * e1 + np.sin(t)[:, None] * e2; ond = 1 + (.012 * np.sin(5 * t + 1) if court else .008 * np.sin(4 * t)); Q = np.concatenate([base + ax * u * larg + dd * ((q * ond + h)[:, None]) for u, h in prof]); G = grille(len(prof), n, True); return Q, orienter(Q, G, Q - np.tile(base, (len(Q), 1)) - ((Q - base) @ ax)[:, None] * ax)
        Q, G = fab(96, prof); t = np.tile(np.arange(96), len(prof)); tu = t[G] * (2 * np.pi * rr.mean() / 96); tu = np.where(tu - tu[:, :1] > .1, tu - 2 * np.pi * rr.mean(), np.where(tu - tu[:, :1] < -.1, tu + 2 * np.pi * rr.mean(), tu)); H = [(Q, G, mat, np.stack([tu + (2.3 if s == 'Left' else 3.1), ((Q - base) @ ax)[G]], -1))]
        dd = np.cos(T)[:, None] * e1 + np.sin(T)[:, None] * e2
        for u in (-.36, .40): H.append((*tube(base + ax * u * larg + dd * (rr * (1 + (.012 * np.sin(5 * T + 1) if court else .008 * np.sin(4 * T))) + (.0098 if court else .0048))[:, None], .0009, 4, True), 'couture', None))
        w = np.zeros((1, 54)); w[0, f.i[s + ('UpperArm' if court else 'LowerArm')]] = 1
        if court: w[0, f.i[s + 'LowerArm']] = .30; w[0, f.i[s + 'UpperArm']] = .70
        f.ajouter('manche_' + s[0], f.ah, H, fab(9, [prof[0], prof[2], prof[4], prof[6]]), lambda P, w=w: np.repeat(w, len(P), 0))


def epaulettes(f, mat):
    for sg, s in ((1, 'g'), (-1, 'd')):
        p = np.array([[sg * x, .045, 1.75] for x in np.linspace(.095, .178, 14)]); C = np.array([f.veste.rayon(q, np.array([0, 0, -1.]))[0] for q in p]); N = np.array([f.veste.normale_douce(q, .02) for q in C]); r = ruban(C + N * .001, N, np.r_[np.full(11, .044), .042, .034, .016][::1], .0035); H = [(*r, mat, motif(*r))]; e = C[2] + N[2] * .0045; H.append((*tube([e, e + N[2] * .002], .0055, 12), 'metal', None)); f.ajouter('epaulette_' + s, f.ah, H, None, None)


def ecusson(f, nom, mat, cote, u, avant, l, h, penche=0):
    """écusson sur la manche ; u : position entre l'épaule (0) et le coude (1) ; avant : angle vers l'avant en degrés"""
    s = 'Left' if cote > 0 else 'Right'; a, b = f.C.J0[s + 'UpperArm'], f.C.J0[s + 'LowerArm']; c = a + (b - a) * u; r = math.radians(avant); d = np.array([cote * math.cos(r), -math.sin(r), .10]); t = f.veste.rayon(c + unit(d) * .3, -unit(d), .3); n = unit(unit(d) + .5 * f.veste.normale_douce(t[0], .03)); H = f.decal(nom, mat, t[0], n, a - b, l, h, f.veste, penche=penche); f.ajouter(nom, f.ah, H, None, None)


def fardc(C):
    f = Fabrique(C, charger('veste'), charger('pantalon')); V = f.V; f.mat_veste, f.mat_pant = 'camo_fardc', 'camo_fardc'
    ht = lambda d: float(np.interp(abs(d), [0, 48, 72, 104, 128, 180], [1.345, 1.340, 1.235, 1.235, 1.40, 1.430]))
    f.coque('gilet', 'olive', 13, 347, lambda d: 1.012, ht); f.dorsal('dos', 'olive', 'FARDC'); f.bretelle('bretelle_g', 'olive', .100, 1.332, .108, 1.420, .058); f.bretelle('bretelle_d', 'olive', -.100, 1.332, -.108, 1.420, .058)
    f.poche('poi_d', 'olive', devant(f, -.104, 1.265), 1.268, .108, .108, .032); f.poche('poi_g1', 'olive', devant(f, .072, 1.265), 1.268, .062, .112, .030); f.poche('poi_g2', 'olive', devant(f, .137, 1.265), 1.266, .062, .112, .030, comme='poi_g1')
    f.poche('ven_d', 'olive', devant(f, -.098, 1.11), 1.110, .104, .122, .036); f.poche('ven_g1', 'olive', devant(f, .076, 1.11), 1.110, .070, .126, .036, .34); f.poche('ven_g2', 'olive', devant(f, .150, 1.11), 1.108, .070, .126, .036, .34, comme='ven_g1')
    f.poche('fl_g', 'olive', 92, 1.105, .100, .165, .040, .30, bouton='sangle'); f.poche('fl_d', 'olive', -92, 1.105, .100, .165, .040, .30, bouton='sangle', comme='fl_g')
    f.ceinture('ceinturon', 'olive_sombre', .985, .052); f.poche('hanche_d', 'olive_sombre', -76, .935, .078, .140, .042, .38, base=.010); f.poche('hanche_g', 'olive_sombre', 118, .935, .095, .125, .045, .38, base=.010)
    ouverture(f, 'camo_fardc', 'tshirt'); manches(f, 'camo_fardc', False); epaulettes(f, 'camo_fardc'); ecusson(f, 'drap_d', 'drapeau', -1, .34, 24, .070, .052, 0); ecusson(f, 'ecu_g', 'ecu_fardc', 1, .36, 24, .058, .070)
    f.cargo('camo_fardc'); f.bottes('cuir_noir'); return f


def m23(C):
    """27/12, demande de dev : bien différents des FARDC. Chemise de camouflage sable, gilet noir, pantalon sombre uni (avant : chemise et gilet verts, pantalon olive)"""
    f = Fabrique(C, charger('chemise'), charger('pantalon')); f.mat_veste, f.mat_pant = 'camo_m23', 'pantalon_m23'
    ht = lambda d: float(np.interp(abs(d), [0, 48, 72, 104, 128, 180], [1.350, 1.345, 1.235, 1.235, 1.40, 1.430]))
    f.coque('gilet', 'gilet_m23', 11, 349, lambda d: 1.012, ht); f.dorsal('dos', 'noir', 'M23'); f.bretelle('bretelle_g', 'noir', .100, 1.336, .108, 1.420, .054); f.bretelle('bretelle_d', 'noir', -.100, 1.336, -.108, 1.420, .054)
    f.poche('poi_d', 'gilet_m23', devant(f, -.100, 1.265), 1.268, .112, .118, .022, .30); f.poche('poi_g', 'gilet_m23', devant(f, .100, 1.265), 1.268, .112, .118, .022, .30, comme='poi_d')
    f.poche('ven_d', 'gilet_m23', devant(f, -.076, 1.10), 1.105, .070, .124, .036, .34); f.poche('ven_d2', 'gilet_m23', devant(f, -.150, 1.10), 1.103, .070, .124, .036, .34, comme='ven_d'); f.poche('ven_g', 'gilet_m23', devant(f, .076, 1.10), 1.105, .070, .124, .036, .34, comme='ven_d'); f.poche('ven_g2', 'gilet_m23', devant(f, .150, 1.10), 1.103, .070, .124, .036, .34, comme='ven_d')
    f.poche('fl_g', 'noir', 93, 1.105, .100, .165, .040, .30, bouton='sangle'); f.poche('fl_d', 'noir', -93, 1.105, .100, .165, .040, .30, bouton='sangle', comme='fl_g')
    f.ceinture('ceinturon', 'noir', .985, .056); f.poche('hanche_d', 'noir', -78, .930, .075, .150, .044, .40, base=.010); ouverture(f, 'camo_m23', 'tshirt_noir', bas=1.330); manches(f, 'camo_m23', True); epaulettes(f, 'camo_m23')
    ecusson(f, 'ecu_d', 'ecu_m23', -1, .36, 24, .062, .076); ecusson(f, 'ecu_g', 'ecu_m23', 1, .36, 24, .062, .076); f.cargo('pantalon_m23'); f.bottes('cuir_noir'); return f


def cagoule(C):
    f = Fabrique(C, charger('veste', .90), charger('pantalon')); f.mat_veste, f.mat_pant = 'charbon', 'kaki'
    ht = lambda d: float(np.interp(abs(d), [0, 48, 72, 104, 128, 180], [1.350, 1.345, 1.235, 1.235, 1.40, 1.430]))
    f.coque('gilet', 'noir', 10, 350, lambda d: .985, ht); f.dorsal('dos', 'noir', None, e=.030); f.bretelle('bretelle_g', 'brun_piece', .100, 1.336, .108, 1.420, .058); f.bretelle('bretelle_d', 'brun_piece', -.100, 1.336, -.108, 1.420, .058)
    f.poche('poi_d', 'noir', devant(f, -.098, 1.25), 1.252, .112, .134, .036, .34, bouton='sangle'); f.poche('poi_g', 'noir', devant(f, .098, 1.25), 1.252, .112, .134, .036, .34, bouton='sangle', comme='poi_d')
    for k, x in enumerate((-.150, -.078, .078, .150)): f.poche('ven_%d' % k, 'noir', devant(f, x, 1.09), 1.085, .068, .130, .038, .32, bouton='sangle', comme=None if k == 0 else 'ven_0')
    f.poche('fl_g', 'noir', 96, 1.09, .100, .160, .040, .30, bouton='sangle'); f.poche('fl_d', 'noir', -96, 1.09, .100, .160, .040, .30, bouton='sangle', comme='fl_g')
    f.ceinture('ceinturon', 'noir', .955, .048); f.poche('hanche_d', 'noir', -80, .895, .072, .150, .044, .40, base=.010); ouverture(f, 'charbon', 'tshirt_noir', bas=1.360, hem=.905); manches(f, 'charbon', False)
    q = f.V['P'][f.V['F']].mean(1); m = np.zeros(len(q), bool)          # bandes brunes passées sur les manches et les épaules
    for s in ('Left', 'Right'):
        a, b = f.C.J0[s + 'UpperArm'], f.C.J0[s + 'LowerArm']; u = ((q - a) @ (b - a)) / ((b - a) @ (b - a)); r = np.linalg.norm(q - a - u[:, None] * (b - a), axis=1); fl = .010 * bruit(q, 24, 3); m |= (np.abs(u - .74 + fl) < .15) & (r < .11) & (q[:, 0] * a[0] > 0) & (f.V['pan'] >= 2); m |= (np.abs(u - .08 + fl) < .12) & (r < .10) & (q[:, 0] * a[0] > 0) & (np.abs(q[:, 0]) > .135) & (q[:, 1] < .05)
    f.taches = [('brun_piece', m)]
    f.cargo('kaki'); f.bottes('cuir_brun'); return f


def keffieh(C):
    f = Fabrique(C, charger('chemise', .865), charger('pantalon')); f.mat_veste, f.mat_pant = 'chemise_t2', 'camo_t2'
    ht = lambda d: float(np.interp(abs(d), [0, 48, 72, 104, 128, 180], [1.335, 1.330, 1.225, 1.225, 1.38, 1.410]))
    f.coque('gilet', 'vert_brun', 14, 346, lambda d: .995, ht); f.dorsal('dos', 'vert_brun', None, z1=1.41, e=.034); f.bretelle('bretelle_g', 'vert_brun', .098, 1.320, .108, 1.400, .050); f.bretelle('bretelle_d', 'vert_brun', -.098, 1.320, -.108, 1.400, .050)
    f.poche('poi_d', 'vert_brun', devant(f, -.112, 1.245), 1.240, .084, .118, .030, .34); f.poche('poi_g', 'vert_brun', devant(f, .112, 1.245), 1.240, .084, .118, .030, .34, comme='poi_d')
    for k, x in enumerate((-.150, -.076, .076, .150)): f.poche('ven_%d' % k, 'vert_brun', devant(f, x, 1.09), 1.085, .070, .126, .036, .34, comme=None if k == 0 else 'ven_0')
    f.poche('fl_g', 'vert_brun', 95, 1.09, .100, .160, .040, .30, bouton='sangle'); f.poche('fl_d', 'vert_brun', -95, 1.09, .100, .160, .040, .30, bouton='sangle', comme='fl_g')
    f.ceinture('ceinturon', 'olive_sombre', .962, .048); f.poche('hanche_d', 'noir', -80, .900, .072, .140, .044, .40, base=.010); ouverture(f, 'chemise_t2', 'tshirt', col=False, hem=.87); manches(f, 'chemise_t2', True); f.cargo('camo_t2'); f.bottes('cuir_brun'); return f


def lunettes(C):
    f = Fabrique(C, charger('chemise', .885), charger('pantalon')); f.mat_veste, f.mat_pant = 'chemise_t3', 'kaki'
    ht = lambda d: float(np.interp(abs(d), [0, 180], [1.115, 1.115])); f.coque('gilet', 'charbon', 22, 338, lambda d: .990, ht, .010)
    f.bretelle('bretelle_g', 'noir', .112, 1.115, .100, 1.115, .050); f.bretelle('bretelle_d', 'noir', -.112, 1.115, -.100, 1.115, .050); f.dorsal('dos', 'noir', None, z0=1.09, z1=1.33, l=.24, e=.026, poches=False)
    f.poche('poi_d', 'chemise_t3', devant(f, -.066, 1.27), 1.262, .090, .100, .007, .30, base=.001, bombe=.002); f.poche('poi_g', 'chemise_t3', devant(f, .066, 1.27), 1.262, .090, .100, .007, .30, base=.001, bombe=.002, comme='poi_d')
    for k, x in enumerate((-.150, .150)): f.poche('ven_%d' % k, 'charbon', devant(f, x, 1.06), 1.052, .078, .118, .038, .34, bouton='sangle', comme=None if k == 0 else 'ven_0')
    f.poche('ven_c', 'charbon', devant(f, .074, 1.06), 1.052, .068, .118, .036, .34, bouton='sangle', comme='ven_0'); f.poche('fl_g', 'charbon', 98, 1.05, .096, .130, .040, .32, bouton='sangle'); f.poche('fl_d', 'charbon', -98, 1.05, .096, .130, .040, .32, bouton='sangle', comme='fl_g')
    f.ceinture('ceinturon', 'noir', .960, .046); f.poche('hanche_d', 'noir', -80, .900, .072, .140, .044, .40, base=.010); ouverture(f, 'chemise_t3', 'tshirt_noir', bas=1.375, hem=.89); manches(f, 'chemise_t3', True); f.cargo('kaki'); f.bottes('cuir_brun'); return f

TENUES = dict(fardc=fardc, m23=m23, cagoule=cagoule, keffieh=keffieh, lunettes=lunettes)
