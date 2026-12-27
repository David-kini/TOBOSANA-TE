"""Les neuf têtes de l'image : visages (variantes du Human ZBuilder, peau peinte à haute résolution) et coiffures modelées
(bérets, casquettes, cagoule, keffiehs, lunettes). Tout est dans la pose de modelage ; la tête y est droite."""
import math, os
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter1d, gaussian_filter, map_coordinates, grey_closing
from commun import *
from formes import *
from equipement import Piece, Fabrique
NZ = np.array([0, -.106, 1.568]); OEIL = .0336            # bout du nez ; hauteur des yeux au-dessus
CADRE = (.57, .0, .43, .60)                                # partie de la peau d'origine occupée par la tête (u, v, largeur, hauteur)
FONCE = dict(fardc=(116, 73, 52), m23=(108, 67, 48), cagoule=(112, 70, 50), keffieh=(106, 66, 47), lunettes=(118, 74, 53))
# nom : tenue, morphes du visage, barbe (moustache, menton, joues), coiffure, nom affiché
TETES = {
    'fardc_1': ('fardc', {'Nouse-Small': .45, 'Mouth_Big': .30, 'Head-InType': .2}, (.85, .55, .30), 'beret', dict(mat='beret_noir', badge='fardc')),
    'fardc_2': ('fardc', {'Nouse-Small': .35, 'Nouse-InType': .3, 'Mouth_InType': .35, 'Eyes-Big': .2, 'Head-InWide': .25}, (.80, .35, .18), 'beret', dict(mat='beret_bleu', badge='fardc')),
    'fardc_3': ('fardc', {'Nouse-Small': .55, 'Mouth_Big': .25, 'Head-Type': .4, 'Eyes-Type': .25}, (.70, .60, .42), 'casquette', dict(mat='camo_fardc')),
    'm23_1': ('m23', {'Nouse-Small': .42, 'Mouth_Type': .35, 'Head-InWide': .3}, (.90, .50, .28), 'beret', dict(mat='beret_rouge', badge='m23')),
    'm23_2': ('m23', {'Nouse-Small': .5, 'Mouth_InType': .4, 'Head-InType': .5, 'Eyes-Big': .25}, (.65, .70, .22), 'beret', dict(mat='beret_vert', badge='m23')),
    'm23_3': ('m23', {'Nouse-Small': .38, 'Nouse-InType': .2, 'Mouth_Big': .30, 'Head-InWide': .15}, (.85, .45, .30), 'keffieh', dict(mat='keffieh_rouge', ouvert=True)),
    'cagoule': ('cagoule', {'Nouse-Small': .40, 'Eyes-Type': .2}, (0, 0, 0), 'cagoule', dict(mat='cagoule')),
    'keffieh': ('keffieh', {'Nouse-Small': .42, 'Eyes-Big': .2}, (0, 0, 0), 'keffieh', dict(mat='keffieh_noir', ouvert=False)),
    'lunettes': ('lunettes', {'Nouse-Small': .45, 'Mouth_Big': .40, 'Head-InWide': .35}, (.85, .75, .45), 'casquette', dict(mat='casquette_usee', ronde=True, lunettes=True)),
}


# ---------------------------------------------------------------- peau
def carte(P, N, F, U, L, H):
    """position et normale de chaque pixel de la peau (coordonnées U dans [0,1]²)"""
    pos = np.zeros((H, L, 3), np.float32); nor = np.zeros_like(pos); ok = np.zeros((H, L), bool); V = U * [L, H]; V[..., 1] = H - V[..., 1]
    for t in range(len(F)):
        q = V[t]; x0, y0 = np.floor(q.min(0) - 1).astype(int).clip(0); x1, y1 = np.ceil(q.max(0) + 1).astype(int).clip(0, [L, H])
        if x1 <= x0 or y1 <= y0: continue
        gx, gy = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5); a, b, c = q; D = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(D) < 1e-9: continue
        l0 = ((b[1] - c[1]) * (gx - c[0]) + (c[0] - b[0]) * (gy - c[1])) / D; l1 = ((c[1] - a[1]) * (gx - c[0]) + (a[0] - c[0]) * (gy - c[1])) / D; k = (l0 > -.02) & (l1 > -.02) & (l0 + l1 < 1.02); la = np.stack([l0, l1, 1 - l0 - l1], -1)[k]
        pos[y0:y1, x0:x1][k] = la @ P[F[t]]; nor[y0:y1, x0:x1][k] = la @ N[F[t]]; ok[y0:y1, x0:x1][k] = True
    return pos, nor, ok


def cheveux(d):
    """densité des cheveux (0..1) selon la position par rapport au nez : ligne du front, tempes, tour d'oreille, nuque"""
    t = np.clip((d[..., 1] - .016) / .18, 0, 1); lig = np.interp(t, [0, .10, .20, .27, .33, .44, .47, .50, .62, .67, .75, 1.0], [.098, .096, .084, .060, .022, .016, .030, .046, .050, .014, -.004, -.018])
    c = liss((d[..., 2] - lig) / .012 + .5); o = (np.abs(d[..., 0]) > .070) & (d[..., 2] < .058) & (t > .455) & (t < .70); return np.where(o, 0, c), liss((d[..., 2] - lig) / .040)


REGARD = {'Angry': .40, 'Eyes-Closed': .16}               # comme sur l'image : sourcils froncés, yeux un peu plissés


def peindre(C, nom, tenue, barbe, L=1290, H=1800):
    """peau foncée, iris bruns, moustache, bouc, cheveux ras ; rend le chemin de l'image et les coordonnées adaptées"""
    P = C.P; N = C.N; f = (P[C.F][:, :, 2].min(1) > 1.42) & (np.abs(P[C.F][:, :, 0]).max(1) < .20) & ~C.bras[C.F].any(1); F = C.F[f]; U = (C.FU[f] - CADRE[:2]) / CADRE[2:]
    src = Image.open(SRC + '/h-afro.jpg').convert('RGB'); w, h = src.size; src = src.crop((int(CADRE[0] * w), int((1 - CADRE[1] - CADRE[3]) * h), int((CADRE[0] + CADRE[2]) * w), int((1 - CADRE[1]) * h))).resize((L, H), Image.LANCZOS); c = np.asarray(src, float) / 255
    pos, nor, ok = carte(P, N, F, U, L, H); d = pos - NZ; ax = np.abs(d[..., 0]); dz = d[..., 2]; y = d[..., 1]; av = ok & (y < .075); r = np.random.default_rng(sum(map(ord, nom)))
    visage = av & (dz > -.09) & (dz < .10) & (ax < .06); m = c[visage].mean(0); cible = np.array(FONCE[tenue]) / 255; c = m + (c - m) * 1.10; t = cible / m; c = c * t
    g1 = r.normal(size=(H, L)); g2 = gaussian_filter(r.normal(size=(H, L)), 1.1); g2 /= g2.std(); g3 = gaussian_filter(r.normal(size=(H, L)), 26); g3 /= g3.std(); c *= (1 + .035 * g3)[..., None]
    # yeux : iris brun très foncé, reflet gardé, blanc de l'oeil un peu cassé
    pr = av & (y < .05); o = pr & (ax > .012) & (ax < .054) & (np.abs(dz - OEIL) < .011); lum = (c / t).mean(-1); ir = o & (np.hypot(ax - .0322, dz - OEIL) < .0064)
    ecl = np.clip((lum - .55) / .2, 0, 1)[..., None]; bas = np.array([.150, .085, .052]); co = np.clip((lum / .34), .35, 1.5)[..., None] * bas; c = np.where(ir[..., None], co * (1 - ecl) + np.array([.80, .78, .76]) * ecl, c); pup = o & (np.hypot(ax - .0322, dz - OEIL) < .0027) & (lum < .5); c[pup] *= .35
    bl = o & ~ir & (lum > .43) & ((c / t).max(-1) - (c / t).min(-1) < .22) & (np.abs(dz - OEIL) < .0062) & (np.abs(ax - .032) < .0145); c[bl] = c[bl] / t * .62 + np.array([.78, .74, .69]) * .30
    cil = pr * np.exp(-((dz - (OEIL + .0066 - .16 * (ax - .032) ** 2 / .0145)) / .0011) ** 2) * liss((.0165 - np.abs(ax - .032)) / .004); c *= (1 - .55 * cil)[..., None]
    # sourcils renforcés
    so = pr * np.exp(-((dz - (OEIL + .0195 - .0040 * ((ax - .036) / .018) ** 2)) / .0044) ** 2) * liss((ax - .010) / .006) * liss((.060 - ax) / .010); c *= (1 - .50 * so * (1 + .20 * g2).clip(.4, 1.5))[..., None].clip(0, 1)
    # barbe : moustache, bouc, joues ; poils = grain fin
    mo = np.exp(-(np.abs(dz + .0195 + ax * .20) / .0060) ** 3) * liss((.032 - ax) / .007) * (y < .045); ln = np.exp(-((ax - .0305) / .0050) ** 2) * liss((-.022 - dz) / .008) * liss((dz + .074) / .012) * (y < .06)
    me = np.exp(-((dz + .0545) / .0038) ** 2 - (ax / .009) ** 2) * .9; me = np.maximum(me, liss((-.060 - dz) / .007) * liss((dz + .098) / .012) * liss((.032 - ax) / .010) * (y < .06)); jo = liss((-.018 - dz + (y - .02) * .50) / .022) * liss((dz + .100 - (y) * .30) / .014) * liss((.118 - y) / .060) * liss((ax - .018) / .02)
    b = np.maximum(np.maximum(mo * barbe[0], np.maximum(me, ln * .75) * barbe[1]), jo * barbe[2]) * av; b = np.clip(b * (1 + .55 * g1).clip(.15, 1.9) * (1 + .18 * g2), 0, 1); lev = np.exp(-(ax / .026) ** 6 - np.abs((dz + .0360) / .0105) ** 4) * (y < .04); b *= 1 - lev; poil = np.array([.085, .066, .056]); c = c * (1 - .88 * b[..., None]) + poil * .88 * b[..., None]
    c = c * (1 - .45 * lev[..., None]) + np.array([.33, .175, .14]) * .45 * lev[..., None]
    g = lambda x, z, sx, sz: np.exp(-((d[..., 0] - x) / sx) ** 2 - ((dz - z) / sz) ** 2); av2 = av & (y < .06)
    ref = (.34 * g(0, .072, .030, .014) + .30 * g(0, .024, .0052, .020) + .42 * g(0, .0035, .0075, .0065) + .30 * (g(.044, .010, .013, .010) + g(-.044, .010, .013, .010)) + .24 * g(0, -.0415, .0150, .0030) + .20 * g(0, -.063, .010, .007)) * av2
    omb = (.22 * (g(.050, -.022, .012, .017) + g(-.050, -.022, .012, .017)) + .30 * (g(.0125, -.0045, .0040, .0030) + g(-.0125, -.0045, .0040, .0030)) + .26 * g(0, -.0505, .016, .0035)) * av2; c = c * (1 + ref - omb)[..., None] + np.array([.030, .017, .010]) * ref[..., None]
    # cheveux ras, dégradés vers la nuque et les tempes
    ch, ep = cheveux(d); ch = ch * ok; k = np.clip((ch * (.45 + .75 * ep)) * (1 + .28 * g1 + .15 * g2), 0, .96)[..., None]; c = c * (1 - k) + np.array([.080, .066, .058]) * (1 + .25 * g2)[..., None].clip(.4, 1.7) * k
    im = (c.clip(0, 1) * 255).astype(np.uint8)
    if not ok.all():                                     # bords des îlots prolongés
        from scipy.ndimage import distance_transform_edt; i = distance_transform_edt(~ok, return_distances=False, return_indices=True); im = im[i[0], i[1]]
    s = TRAV + '/mat/peau_%s.png' % nom; Image.fromarray(im).save(s); return s, F, U


def peau_corps(tenue):
    """peau des bras et des mains : même teinte que le visage"""
    s = TRAV + '/mat/peau_corps_%s.png' % tenue
    if not os.path.exists(s): im = np.asarray(Image.open(SRC + '/h-afro.jpg').convert('RGB').resize((3000, 3000), Image.LANCZOS), float) / 255; m = np.array([.50, .36, .29]); t = np.array(FONCE[tenue]) / 255 / m; Image.fromarray(((m + (im - m) * 1.15) * t * .97 * 255).clip(0, 255).astype(np.uint8)).save(s)
    return s


# ---------------------------------------------------------------- coiffures
class Crane:
    def __init__(s, C):
        s.C = C; P = C.P; f = (P[C.F][:, :, 2].min(1) > 1.40) & (np.abs(P[C.F][:, :, 0]).max(1) < .20) & ~C.bras[C.F].any(1); s.F = C.F[f]; s.S = Surface(P, s.F)
        lis = P.copy(); E, _ = aretes(s.F); u = np.unique(s.F); o = np.zeros(len(P)); d = P - NZ; o[u] = liss((np.abs(d[u, 0]) - .066) / .012) * (d[u, 2] < .060) * (d[u, 2] > -.035); s.lis = lisser(lis, E, 160, poids=np.minimum(o * 2, 1)); s.E = E; s.SL = Surface(s.lis, s.F)
    def tour(s, a, z, c=(0, .004), e=0., lisse=True):
        """point du contour de la tête à l'angle a (0 devant, + vers sa gauche) et à la hauteur z"""
        d = np.array([math.sin(a), -math.cos(a), 0]); h = (s.SL if lisse else s.S).rayon(np.array([c[0], c[1], z]) + d * .3, -d, .3); r = .3 - h[2] if h else .0; return np.array([c[0], c[1], z]) + d * (r + e)


def beret(K, mat, badge):
    """béret : cuir noir au bord, calotte rabattue sur sa droite, insigne devant à gauche"""
    zr = lambda a: 1.632 + .013 * math.cos(a) * (1 if math.cos(a) > 0 else 1.7) + .005 * math.sin(a)
    def fab(na, nt, det):
        P = []
        for a in np.linspace(-np.pi, np.pi, na, endpoint=False):
            s_, c_ = math.sin(a), math.cos(a); k = K.tour(a, zr(a), e=.0065); E = np.array([-.017 + .110 * s_, .004 - .119 * c_, 0]); E[2] = 1.674 + .24 * (E[0] + .017) + .010 * c_; u = unit((E - k) * [1, 1, 0]); A = np.array([-.006, .002, 1.7345]); av = max(0, math.sin(a + .55)); E[:2] -= u[:2] * .012 * av
            b = [k + [0, 0, .001], k + [0, 0, .008] + u * .002, k * .45 + E * .55 + [0, 0, -.004 + .010 * av], E - u * .006 - [0, 0, .010], E, E - u * .012 + [0, 0, .016], E * .52 + A * .48 + [0, 0, .013 + .006 * av], E * .22 + A * .78 + [0, 0, .006], A]
            P.append(chemin(np.array(b), nt))
        P = np.array(P); T = np.linspace(0, 1, nt)
        if det or True:                                  # plis mous du côté rabattu, feutre un peu bosselé
            an = np.linspace(-np.pi, np.pi, na, endpoint=False)[:, None]; w = np.exp(-((T - .52) / .20) ** 2)[None] * (1.15 - np.sin(an)) / 2; c0 = np.array([-.012, .004, 1.690]); dr = unit(P - c0); P = P + dr * ((np.sin(an * 9 + 2.2 * np.sin(an * 2) + T[None] * 5) * .0030 + np.sin(an * 5 + 1.0) * .0028) * w)[..., None]
            if det: Q = P.reshape(-1, 3); P = (Q + unit(Q - c0) * (bruit(Q, 42, 4, 8) * .0011)[:, None]).reshape(P.shape)
        Q = P.reshape(-1, 3); sm = K.SL
        for i, q in enumerate(Q):                        # jamais dans le crâne
            h, n, _ = sm.proche(q); e = (q - h) @ n
            if e < .0060: Q[i] = q + n * (.0060 - e)
        F = orienter(Q, grille(na, nt, False), Q - [-.01, .004, 1.675]); F = np.vstack([F, orienter(Q, np.vstack([[((na - 1) * nt + j, (na - 1) * nt + j + 1, j + 1), ((na - 1) * nt + j, j + 1, j)] for j in range(nt - 1)]).reshape(-1, 3), Q - [-.01, .004, 1.675])]); return Q, F
    P, F = fab(120, 46, True); H = [(P, F, mat, None)]; an = np.linspace(-np.pi, np.pi, 110, endpoint=False); C_ = np.array([K.tour(a, zr(a) - .001, e=.0062) for a in an]); C_ = np.stack([gaussian_filter1d(C_[:, k], 1.5, mode='wrap') for k in range(3)], 1); N = unit((C_ - [0, .004, 0]) * [1, 1, 0]); H.append((*ruban(C_, N, .0125, .0032, True, True), 'bandeau', None))
    S = Surface(P, F); a = math.radians(30); d = np.array([math.sin(a), -math.cos(a), .10]); t = S.rayon(np.array([0, .004, zr(a) + .037]) + d * .3, -d, .3); n = S.normale_douce(t[0], .016); M = repere(t[0] + n * .0012, n)
    def pastille(rx, ry, e, m, k=30):
        q = [np.array([0, 0, e])]; an = np.arange(k) * 2 * np.pi / k
        for u, z in ((.55, e), (.90, e * .92), (1, e * .55), (1, 0)): q += [np.array([rx * u * math.cos(x), ry * u * math.sin(x), z]) for x in an]
        q = np.array(q); f = [(0, 1 + j, 1 + (j + 1) % k) for j in range(k)] + [x for i in range(3) for j in range(k) for x in ((1 + i * k + j, 1 + (i + 1) * k + j, 1 + (i + 1) * k + (j + 1) % k), (1 + i * k + j, 1 + (i + 1) * k + (j + 1) % k, 1 + i * k + (j + 1) % k))]; H.append((placer(M, q), np.array(f), m, None))
    bl = 'insigne_bleu' if badge == 'fardc' else 'insigne_vert'; pastille(.0165, .0205, .0040, 'laiton'); pastille(.0142, .0180, .0050, bl); pastille(.0088, .0112, .0058, 'laiton'); pastille(.0062, .0082, .0066, bl if badge == 'fardc' else 'rouge'); pastille(.0030, .0040, .0074, 'laiton')
    return Piece('beret', 'tete', H, fab(24, 10, False), None, 1.), zr


def casquette(K, mat, ronde=False):
    """casquette de campagne : bandeau, dessus presque plat (ou calotte ronde à six quartiers), visière cousue"""
    from tenues import motif
    zr = lambda a: 1.628 + .0145 * math.cos(a) * (1 if math.cos(a) > 0 else 1.3)
    def profil(a, det):
        """du bandeau au sommet : points à l'angle a (0 devant)"""
        z0 = zr(a); prof = [(.0050, .0), (.0066, .001), (.0072, .014), (.0072, .027), (.0056, .0285), (.0060, .036)] if det else [(.0066, .0), (.0060, .030)]
        if not ronde: prof.append((.0050, .050) if det else (.0052, .046))
        q = [K.tour(a, z0 + h * .30, e=e) * [1, 1, 0] + [0, 0, z0 + h] for e, h in prof]; c0 = np.array([0, .004, 0]); v = q[0] * [1, 1, 0] - c0
        if ronde:                                        # calotte bombée, un peu plus haute devant
            zb = q[-1][2]; T = 1.7255 + .003 * math.cos(a); v = q[-1] * [1, 1, 0] - c0
            for t in (np.linspace(0, 1, 9)[1:] if det else (.36, .68, 1.)): th = t * np.pi / 2; q.append(c0 + v * math.cos(th) ** .60 + [0, 0, zb + (T * (1 - t) + 1.7255 * t - zb) * math.sin(th) ** .92])
        else:
            zt = 1.7115 + .004 * math.cos(a)
            for f_, z in (((.968, zt - .0135), (.940, zt - .0060), (.895, zt - .0005), (.76, zt + .0040), (.45, zt + .0080), (.0, 1.7205)) if det else ((.950, zt - .0070), (.86, zt + .0005), (.0, 1.7205))): q.append(c0 + v * f_ + [0, 0, z])
        return np.array(q)
    def fab(na, det):
        P = np.array([profil(a, det) for a in np.linspace(-np.pi, np.pi, na, endpoint=False)]); nt = P.shape[1]; Q = P.reshape(-1, 3)
        if det:
            P = np.stack([np.stack([np.interp(np.linspace(0, nt - 1, 64), np.arange(nt), p[:, k]) for k in range(3)], 1) for p in P]); nt = 64; Q = P.reshape(-1, 3); an = np.arctan2(Q[:, 0], .004 - Q[:, 1]); h = Q[:, 2]; r = bruit(Q, 60, 9, 8) * .0011
            r = r + (bruit(Q, 24, 13, 6) * .0021 * liss((h - 1.665) / .02) if ronde else np.sin(an * 22 + 3 * np.sin(an * 3)) * .0011 * np.exp(-((h - 1.697) / .010) ** 2)); Q = Q + unit(Q - [0, .004, 1.67]) * r[:, None]
        F = np.vstack([grille(na, nt), np.array([x for j in range(nt - 1) for x in (((na - 1) * nt + j, (na - 1) * nt + j + 1, j + 1), ((na - 1) * nt + j, j + 1, j))])]); return Q, np.vstack([orienter(Q, f, Q - [0, .004, 1.68]) for f in (F[:2 * (na - 1) * (nt - 1)], F[2 * (na - 1) * (nt - 1):])])
    def visiere(nu, nv, det):
        P = []
        for u in np.linspace(-1, 1, nu):
            b = K.tour(math.radians(64 * u), zr(math.radians(64 * u)) + .003, e=.0045); t = math.radians(82 * u); o = np.array([.090 * math.sin(t), -.094 - .066 * math.cos(t) ** .75, 1.6280 - .0165 * u * u])
            for v in np.linspace(0, 1, nv): q = b * (1 - v) + o * v; q[2] = b[2] + (o[2] - b[2]) * v ** 1.25; P.append(q)
        P = np.array(P); F = orienter(P, grille(nu, nv), np.tile([0, 0, 1.], (len(P), 1))); N = normales(P, F); I = P - N * .0040; n = len(P); bd = [(i * nv + nv - 1, (i + 1) * nv + nv - 1) for i in range(nu - 1)]; G = np.vstack([F, F[:, ::-1] + n] + [np.array([(a, b, b + n), (a, b + n, a + n), (a, b + n, b), (a, a + n, b + n)][:2] + [(a, b + n, b), (a, a + n, b + n)]) for a, b in bd]); return np.vstack([P, I]), G, P.reshape(nu, nv, 3), N.reshape(nu, nv, 3)
    uv = lambda P, F: motif(P, F, 1.9)
    P, F = fab(110, True); H = [(P, F, mat, uv(P, F))]; V, G, v3, n3 = visiere(60, 24, True); H.append((V, G, mat, uv(V, G)))
    for k in (9, 13, 17, 21): H.append((*tube(v3[2:-2, k] + n3[2:-2, k] * .0003, .0008, 5), 'couture', None))
    for z, r in ((.0278, .0009), (.0035, .0008)): c = np.array([K.tour(a, zr(a) + z * .30, e=.0074) * [1, 1, 0] + [0, 0, zr(a) + z] for a in np.linspace(-np.pi, np.pi, 100, endpoint=False)]); H.append((*tube(c, r, 5, True), 'couture', None))
    if ronde:                                            # coutures des quartiers, posées sur la calotte
        S = Surface(P, F); c0 = np.array([0, .004, 1.660])
        for a in np.radians([0, 60, 120, 180, 240, 300]):
            c = []
            for f in np.radians(np.linspace(18, 86, 26)): d = np.array([math.sin(a) * math.cos(f), -math.cos(a) * math.cos(f), math.sin(f)]); h = S.rayon(c0 + d * .3, -d, .3); c.append(h[0] + h[1] * .0002) if h else None
            H.append((*tube(np.array(c), .0009, 5), 'couture', None))
    else: c = np.array([np.array([0, .004, 0]) + (K.tour(a, zr(a), e=.005) * [1, 1, 0] - [0, .004, 0]) * .958 + [0, 0, 1.7025 + .004 * math.cos(a)] for a in np.linspace(-np.pi, np.pi, 100, endpoint=False)]); H.append((*tube(c, .0013, 5, True), 'couture', None))
    lo, lv = fab(16, False), visiere(8, 3, False)[:2]; return Piece('casquette', 'tete', H, fusion(lo, lv), None, 1.), zr


def ouvrir(P, F, dedans, courbe):
    """découpe une ouverture nette : retire les faces dont le centre est dedans, puis pose le bord sur la courbe"""
    c = P[F].mean(1); G = F[~dedans(c)]; E, Eb = aretes(G); b = np.unique(Eb); P = P.copy(); d = np.array([dedans(P[i][None] * 1.0)[0] or abs(courbe(P[i])) < .6 for i in b]); b = b[d]
    for i in b: P[i] = courbe(P[i], True)
    return P, G, b


def trou(cz, hx, hh, hb, y0=-.02, p=2.6):
    """ouverture du visage : superellipse de demi-largeur hx, de cz - hb à cz + hh (hauteurs relatives au nez)"""
    def val(P): d = np.atleast_2d(P) - NZ; dz = d[:, 2] - cz; h = np.where(dz > 0, hh, hb); return (np.abs(d[:, 0]) / hx) ** p + (np.abs(dz) / h) ** p
    def dedans(P): P = np.atleast_2d(P); return (val(P) < 1) & (P[:, 1] < y0)
    def courbe(q, poser=False):
        v = val(q)[0]
        if not poser: return v - 1 if q[1] < y0 else 9
        k = v ** (-1 / p); return np.array([q[0] * k, q[1], (q[2] - NZ[2] - cz) * k + cz + NZ[2]])
    return dedans, courbe


def capuche(K, mat, ouv, epais, plis, ourlet, zbas=1.445, uv=None, nl=30, bas=None):
    """tissu ajusté sur la tête et le cou, avec une ouverture ; plis(P) : relief en mètres"""
    P0_, F = K.lis, K.F; E = K.E; q = P0_[:, 2] > zbas; F = F[q[F].all(1)]; P = lisser(P0_, E, nl); N = normales(P, F); ec = np.clip(((P0_ - P) * N).sum(1), 0, .02); P = P + N * (ec * .8 + epais)[:, None]; P = lisser(P, E, 10); N = normales(P, F); P = P + N * plis(P)[:, None]
    ded, cou = trou(*ouv); P, F, _ = ouvrir(P, F, ded, cou); E2, Eb = aretes(F); u = np.unique(F); inv = np.full(len(P), -1); inv[u] = np.arange(len(u)); P, F = P[u], inv[F]; Eb = inv[Eb]; bo = max((b for b in boucles(Eb) if P[b][:, 2].mean() > 1.50 and P[b][:, 1].mean() < 0), key=len)
    c = P[bo]; c = np.stack([gaussian_filter1d(c[:, k], 2.5, mode='wrap') for k in range(3)], 1); H = [(P, F, mat, uv(P, F) if uv else None)]; n = len(chemin(c, 120, True)); C_ = chemin(c, 120, True); t = tube(C_, ourlet, 10, True); H.append((*t, mat, uv(*t) if uv else None)); return Piece('capuche', 'tete', H, None, None, 1.), C_


def cagoule(K, mat):
    def plis(P): d = P - NZ; b = liss((-.045 - d[:, 2]) / .03); r = np.abs(np.sin((d[:, 2] + .22 * d[:, 1] + .008 * bruit(P, 30, 3)) * math.pi / .017)) ** .7; s = .0016 * liss((d[:, 2] - .100 + .04 * d[:, 1]) / .003); return b * (.0062 * (1 - r) + .003) + s + bruit(P, 70, 2, 8) * .0006 + .0006 * np.sin(np.abs(d[:, 0]) * 260 + d[:, 2] * 90) * liss((-.0 - d[:, 2]) / .03) * (1 - b)
    p, C_ = capuche(K, mat, (.0345, .0600, .0225, .0180), .0042, plis, .0032); P = p.haut[0][0]; S = Surface(P, p.haut[0][1])
    a = np.linspace(-np.pi, np.pi, 90, endpoint=False); c = []
    for x in a: d = np.array([math.sin(x), -math.cos(x), 0]); h = S.rayon(np.array([0, .004, 1.6680 + .010 * math.cos(x)]) + d * .3, -d, .3); c.append(h[0] + h[1] * .0003)
    p.haut.append((*tube(np.array(c), .0011, 5, True), 'couture', None)); p.nom = 'cagoule'; return p


def pan_plis(x, lar=.026, a=.6):
    """relief d'un tissu drapé : bourrelets arrondis séparés par des creux nets"""
    t = np.abs(((x / lar) % 1) - .5) * 2; return (1 - t ** 2) ** a


def keffieh(K, mat, ouvert, tenue):
    """keffieh enroulé : tête, tour de cou, pan sur la poitrine (en pointe ou large)"""
    uv = lambda P, F: uv_tour(P, F, .098)
    def plis(P):
        d = P - NZ; x, y, z = d.T; h = liss((z - .040) / .03); bi = z + .42 * x + .10 * y + .006 * bruit(P, 22, 5); bj = z - .38 * x + .08 * y + .006 * bruit(P, 20, 6); s = liss(.5 + x / .05); haut = .0100 * (1 - .8 * liss((z - .118) / .040)) * (pan_plis(bi, .036) * (1 - s) + pan_plis(bj, .039) * s); bas = .0085 * pan_plis(z + .9 * np.abs(x) * (y < .05) * .5 - .25 * y + .006 * bruit(P, 24, 7), .029); return haut * h + bas * (1 - h) + bruit(P, 90, 8, 8) * .0008
    ouv = (.002, .0600, .064, .076, -.012, 2.3) if ouvert else (.0345, .0600, .0310, .0265, -.02, 2.5); p, C_ = capuche(K, mat, ouv, .0075, plis, .0062 if ouvert else .0052, uv=uv, nl=60); H = p.haut
    # tour de cou : deux bourrelets
    an = np.linspace(-np.pi, np.pi, 120, endpoint=False)
    def rouleau(z, r, inc, dec, na, nm, det):
        P = []
        for a in np.linspace(-np.pi, np.pi, na, endpoint=False):
            zz = z + inc * math.cos(a) + .006 * math.sin(a * 2 + dec); c = K.tour(a, min(zz + .012, 1.55), e=r * .45) * [1, 1, 0] + [0, 0, zz]; d = np.array([math.sin(a), -math.cos(a), 0]); rr = r * (1 + .16 * math.sin(3 * a + dec))
            for k in range(nm): t = 2 * np.pi * k / nm; g = rr * (1 + (.10 * math.sin(6 * t + 2.5 * a + dec) if det else 0)); P.append(c + d * g * math.cos(t) + np.array([0, 0, g * 1.05 * math.sin(t)]))
        P = np.array(P); F = grille(na + 1, nm, True) % (na * nm); cc = P.reshape(na, nm, 3).mean(1); return P, orienter(P, F, P - np.repeat(cc, nm, 0))
    R = [(1.514, .0190, -.017, .4), (1.496, .0225, -.023, 2.1)]; lo = []
    for k, (z, r, inc, dec) in enumerate(R):
        if ouvert and k == 0: z -= .012; inc = -.014
        q = rouleau(z, r, inc, dec, 120, 20, True); H.append((*q, mat, uv_rouleau(*q, 120, 20, r))); lo.append(rouleau(z, r, inc, dec, 14, 5, False))
    # pan : nappe tendue sur les épaules et la poitrine, au-dessus de la tenue
    S = Surface(*fusion(*[(P, F) for P, F in tenue])); c0 = np.array([0, .020, 1.345]); A = np.radians(np.arange(-180, 180, 4.)); FI = np.radians(np.arange(-52, 72.1, 3.)); rho = np.zeros((len(FI), len(A)))
    for i, f in enumerate(FI):
        for j, a in enumerate(A): d = np.array([math.sin(a) * math.cos(f), -math.cos(a) * math.cos(f), math.sin(f)]); h = S.rayon(c0 + d * .6, -d, .58); rho[i, j] = .6 - h[2] if h else .1
    rho = np.concatenate([rho] * 3, 1); bras = np.abs(np.sin(np.tile(A, 3)))[None] * np.cos(FI)[:, None]; rho = np.minimum(rho, np.interp(bras, [0, .75, 1], [.40, .235, .205])); rho = grey_closing(rho, (5, 7), mode='nearest'); rho = gaussian_filter(np.maximum(rho, gaussian_filter(rho, 1.5)), (1.3, 1.3))[:, len(A):2 * len(A)]
    fb = (lambda a: np.interp(abs(math.degrees(a)), [0, 25, 60, 95, 130, 180], [-14, -8, 17, 30, 22, 8])) if ouvert else (lambda a: np.interp(abs(math.degrees(a)), [0, 9, 24, 52, 90, 130, 180], [-28, -22, -5, 17, 32, 24, 8]))
    def pan(na, nt, det):
        P = []; 
        for a in np.linspace(-np.pi, np.pi, na, endpoint=False):
            for t in np.linspace(0, 1, nt):
                f = math.radians(62 + (fb(a) - 62) * t); j = ((a + np.pi) / np.radians(4)) % len(A); r = map_coordinates(np.c_[rho, rho[:, :1]], [[(f - FI[0]) / np.radians(3)], [j]], order=1, mode='nearest')[0]; s = (62 - math.degrees(f)) * .0032; g = pan_plis(np.array(s + .055 * abs(math.sin(a)) + .006 * math.sin(5 * a)), .034) * liss((t + .05) / .2); r += .0135 + (.0085 * float(g) if det else .0062) * (1 - .55 * t ** 3); P.append(c0 + r * np.array([math.sin(a) * math.cos(f), -math.cos(a) * math.cos(f), math.sin(f)]))
        P = np.array(P)
        if det: P += unit(P - c0) * (bruit(P, 46, 12, 8) * .0016)[:, None]
        F = np.vstack([grille(na, nt), np.array([x for j in range(nt - 1) for x in (((na - 1) * nt + j, (na - 1) * nt + j + 1, j + 1), ((na - 1) * nt + j, j + 1, j))])]); return P, orienter(P, F, P - c0 + [0, 0, .05])
    P, F = pan(140, 60, True); an = np.linspace(-np.pi, np.pi, 140, endpoint=False); lg = np.r_[0]; U = np.stack([np.repeat(an, 60) * .150, np.tile(np.linspace(0, 1, 60), 140) * .24], 1)[F]; du = U[:, :, 0] - U[:, :1, 0]; per = 2 * np.pi * .150; U[:, :, 0] -= np.where(du > per / 2, per, np.where(du < -per / 2, -per, 0)); H.append((P, F, mat, U)); bord = P.reshape(140, 60, 3)[:, -1]; q = tube(np.stack([gaussian_filter1d(bord[:, k], 1.0, mode='wrap') for k in range(3)], 1), .0022, 6, True); H.append((*q, mat, uv_tour(*q, .15)))
    q = Piece('pan', 'haut2', [], None, None); p.nom = 'keffieh'; p.a['lo'] = lo + [pan(20, 6, False)]; return p


def uv_tour(P, F, r, ez=1.):
    """motif enroulé autour de la tête"""
    q = P[F]; a = np.arctan2(q[:, :, 0], .004 - q[:, :, 1]); d = a - a[:, :1]; a = np.where(d > np.pi, a - 2 * np.pi, np.where(d < -np.pi, a + 2 * np.pi, a)); return np.stack([a * r, q[:, :, 2] * ez], -1)


def uv_rouleau(P, F, na, nm, r):
    i, j = np.divmod(F, nm); u = i * 2 * np.pi * .088 / na; v = j * 2 * np.pi * r / nm; u = u - np.where(u - u[:, :1] > .2, 2 * np.pi * .088, np.where(u - u[:, :1] < -.2, -2 * np.pi * .088, 0)); v = v - np.where(v - v[:, :1] > r * 3, 2 * np.pi * r, np.where(v - v[:, :1] < -r * 3, -2 * np.pi * r, 0)); return np.stack([u + r * 9, v], -1)


def lunettes_noires(K):
    H = []; yb = lambda x: -.1085 + 3.4 * x * x + 24 * x ** 4 * 3
    def verre(sg, n, m):
        P = []
        for i in range(m + 1):
            for j in range(n): t = 2 * np.pi * j / n; r = i / m; c, s = math.cos(t), math.sin(t); x = .0330 + .0275 * r * math.copysign(abs(c) ** .66, c); z = NZ[2] + .0330 + .0172 * r * math.copysign(abs(s) ** (.55 if s > 0 else .85), s) * (.95 if s > 0 else 1.12) + .05 * (x - .0335); P.append([sg * x, yb(x) - .0015 * (1 - r * r), z])
        P = np.array(P); F = grille(m + 1, n, True); return P, orienter(P, F[(P[F][:, 0] != P[F][:, 1]).any(1)], np.tile([0, -1., 0], (len(P), 1)))
    lo = []
    for sg in (1, -1):
        P, F = verre(sg, 48, 12); H.append((P, F, 'verre', None)); H.append((*tube(P[-48:], .0019, 8, True), 'monture', None)); p, f = verre(sg, 8, 1); lo.append((p, f))
        a, b = np.array([sg * .0620, yb(.062) + .001, NZ[2] + .042]), np.array([sg * .0840, .004, NZ[2] + .036]); c = chemin([a, a * .5 + b * .5 + [sg * .004, 0, .001], b, b + [0, .016, -.010]], 30); n = np.tile([sg * 1., -.12, 0], (30, 1)); H.append((*ruban(c, n, np.linspace(.0085, .0050, 30), .0030), 'monture', None)); k = [0, 14, 22, 29]; lo.append(ruban(c[k], n[k], .008, .003, False))
    c = chemin([[-.006, yb(0) + .0005, NZ[2] + .0385], [0, yb(0) - .001, NZ[2] + .0395], [.006, yb(0) + .0005, NZ[2] + .0385]], 10); H.append((*tube(c, .0030, 8), 'monture', None)); return Piece('lunettes', 'tete', H, fusion(*lo), None, 1.6)


# ---------------------------------------------------------------- assemblage d'une tête
def fabriquer(nom, tenue_pieces=None):
    """rend (corps, liste de pièces, infos). tenue_pieces : [(P, F)] de la tenue portée, pour poser le keffieh dessus"""
    tenue, mor, barbe, coif, opt = TETES[nom]; m = dict(Male=.8, Afro=1, Skinny=.10); m.update(mor); img, F, U = peindre(Corps(**m), nom, tenue, barbe); m.update(REGARD); C = Corps(**m); K = Crane(C); P = C.P.copy(); d = P - NZ
    ch, ep = cheveux(d); P = P + C.N * ((.0038 * ch * (.4 + .6 * ep)) * (P[:, 2] > 1.5))[:, None]; c = P[F].mean(1); dc = c - NZ; pieces = []; garde = c[:, 2] > 1.425; zr = None
    if coif == 'beret': p, zr = beret(K, opt['mat'], opt['badge']); pieces.append(p)
    if coif == 'casquette': p, zr = casquette(K, opt['mat'], opt.get('ronde', False)); pieces.append(p)
    if zr: garde &= c[:, 2] < np.array([zr(a) for a in np.arctan2(c[:, 0], .004 - c[:, 1])]) + .012
    if coif == 'cagoule': pieces.append(cagoule(K, opt['mat'])); garde &= (np.abs(dc[:, 0]) < .070) & (np.abs(dc[:, 2] - .034) < .032) & (c[:, 1] < -.02)
    if coif == 'keffieh':
        pieces.append(keffieh(K, opt['mat'], opt['ouvert'], tenue_pieces)); garde &= (c[:, 1] < .0) & (np.abs(dc[:, 0]) < .072) & (dc[:, 2] < .085 if opt['ouvert'] else np.abs(dc[:, 2] - .034) < .040)
    if opt.get('lunettes'): pieces.append(lunettes_noires(K))
    pieces.insert(0, Piece('visage', 'tete', [(P, F[garde], 'peau:' + img, U[garde])], None, None, 1.7)); return C, pieces, dict(tenue=tenue, coif=coif, K=K)
