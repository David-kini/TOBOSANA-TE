"""Armes de la prairie : modèles libres de droits et lames faites à la main, amenés dans le repère de l'os « Arme », allégés, texture 256 cuite.
Repère : x à droite du tireur, y vers le bout du canon, z en haut ; milieu de la poignée au même endroit que celle de l'AK (GARDE). Une lame est tenue comme un marteau :
elle sort du poing le long de AXE, tranchant tourné vers l'avant (FIL).
Usage : armes.py DOSSIER_DES_TÉLÉCHARGEMENTS DOSSIER_DES_ARMES_DU_JEU nom [nom...] -> TRAVAIL/psp/arme_<nom>.npz + .png      (sources et licences : livraison/CREDITS.txt)"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
from PIL import Image
import fusil
from cuisson import *
from fusil import tube, X0
from matieres import champ
GARDE = np.array([X0, .228, -.100]); AXE = np.array([0, .287, .958]); FIL = np.array([0, .958, -.287]); LAT = np.array([1., 0, 0])
DL, JEU = (sys.argv[1] + '/', sys.argv[2] + '/') if len(sys.argv) > 2 else ('', '')
def sombre(t): return tuple(int(v) for v in t)


# ---------------------------------------------------------------- lecture des modèles
def mailles(f, garder=None, brut=False):
    """[(nom, P, F, uv par coin, indice de matière par face)] d'un fichier .blend, .fbx ou .glb"""
    if f.endswith('.blend'): bpy.ops.wm.open_mainfile(filepath=f, load_ui=False, use_scripts=False)
    else: bpy.ops.wm.read_factory_settings(use_empty=True); (bpy.ops.import_scene.fbx if f.lower().endswith('fbx') else bpy.ops.import_scene.gltf)(filepath=f)
    R = []
    for o in sorted(bpy.context.scene.objects, key=lambda o: o.name):
        if o.type != 'MESH' or garder and o.name not in garder: continue
        me = o.data; W = np.array(o.matrix_world); me.calc_loop_triangles(); P = np.array([v.co[:] for v in me.vertices]) @ W[:3, :3].T + W[:3, 3]; T = me.loop_triangles; F = np.array([t.vertices[:] for t in T]); U = None
        if me.uv_layers: u = np.empty(len(me.loops) * 2, 'f4'); me.uv_layers[0].data.foreach_get('uv', u); U = u.reshape(-1, 2)[np.array([t.loops[:] for t in T])].astype(float)
        if np.linalg.det(W[:3, :3]) < 0: F = F[:, ::-1]; U = None if U is None else U[:, ::-1]
        R.append((o.name, P, F, U, np.array([t.material_index for t in T]), [m.name if m else '' for m in me.materials]))
    return R


def obj(f):
    V, T, F, U, M, m = [], [], [], [], [], ''
    for l in open(f, encoding='latin-1'):
        s = l.split()
        if not s: continue
        if s[0] == 'v': V.append([float(x) for x in s[1:4]])
        elif s[0] == 'vt': T.append([float(x) for x in s[1:3]])
        elif s[0] == 'usemtl': m = s[1]
        elif s[0] == 'f':
            q = [x.split('/') for x in s[1:]]
            for k in range(1, len(q) - 1): F.append([int(q[j][0]) - 1 for j in (0, k, k + 1)]); U.append([int(q[j][1]) - 1 for j in (0, k, k + 1)]); M.append(m)
    return np.array(V), np.array(F), np.array(T)[np.array(U)], np.array(M)


def png(nom, a): s = TRAV + '/mat/arme_%s.png' % nom; Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(s); return 'peau:' + s
def image(nom, chemin, taille=1024, gain=1., teinte=None, contraste=1.):
    a = np.asarray(Image.open(chemin).convert('RGB').resize((taille, taille), Image.LANCZOS), float)
    if contraste != 1: m = a.mean((0, 1)); a = m + (a - m) * contraste
    a = a * gain; return png(nom, a if teinte is None else a * np.array(teinte))
def composantes_de(P, F, tol=2e-4):
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    _, s = np.unique(np.round(P / tol).astype(np.int64), axis=0, return_inverse=True); G = s.ravel()[F]; E = np.concatenate([G[:, [0, 1]], G[:, [1, 2]]]); n = G.max() + 1; _, l = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (n, n)), False); return l[G[:, 0]]


# ---------------------------------------------------------------- lames : s le long de la lame (0 = milieu de la poignée), t vers le tranchant, x épaisseur
def lame3(x, s, t): x, s, t = np.broadcast_arrays(*(np.asarray(v, float) for v in (x, s, t))); return GARDE + x[..., None] * LAT + s[..., None] * AXE + t[..., None] * FIL
def poser_lame(P, s, t, x, e): return lame3((P @ np.array(x, float)) * e, *(((P @ np.array(v[0], float)) - v[1]) * e for v in (s, t)))


def vider(): fusil.P_.clear(); fusil.F_.clear()
def fini():
    P, F = np.concatenate(fusil.P_), np.concatenate(fusil.F_); n = [len(f) for f in fusil.F_]; vider(); return P, F, np.repeat(np.arange(len(n)), n)


def forge(dos, fil, e, biseau, fin, n=1):
    """lame : dos et fil = points (s, t) deux à deux ; e épaisseur au dos ; biseau : part de la largeur aiguisée"""
    d, f = np.array(dos, float), np.array(fil, float)
    if n > 1:
        from scipy.interpolate import PchipInterpolator; k = np.arange(len(d)); q = np.linspace(0, len(d) - 1, (len(d) - 1) * n + 1); d, f = PchipInterpolator(k, d)(q), PchipInterpolator(k, f)(q)
    A = []
    for i, (a, b) in enumerate(zip(d, f)):
        w = e / 2 * (1 if i < len(d) - 1 else fin); m = a + (b - a) * (1 - biseau); A.append(lame3(*np.array([(-w, *a), (w, *a), (w * .92, *m), (w * .10, *b), (-w * .10, *b), (-w * .92, *m)]).T))
    tube(A)


def manche(pts, n=8, k=.62):
    """poignée : pts = (s, t milieu, demi-largeur le long du fil, demi-épaisseur) ; section arrondie"""
    a = (np.arange(n) + .5) / n * 2 * np.pi; c = np.sign(np.cos(a)) * abs(np.cos(a)) ** k; d = np.sign(np.sin(a)) * abs(np.sin(a)) ** k; tube([lame3(d * ep, np.full(n, s), t + c * l) for s, t, l, ep in pts])


def peindre(nom, dos, fil, manche_, couleur=(74, 70, 64), rouille=.35, aiguise=.012, bois=(98, 62, 36), rivets=(), bandes=(), rayures=16, graine=5, L=1024, H=256):
    """image de la lame vue de côté : (s, t) -> pixels ; acier patiné, fil aiguisé clair, piqûres de rouille, rayures ; poignée en bois ou en ruban"""
    d, f = np.array(dos, float), np.array(fil, float); s0, s1 = min(manche_[0][0], d[:, 0].min(), f[:, 0].min()) - .01, max(d[:, 0].max(), f[:, 0].max()) + .01; tt = np.r_[d[:, 1], f[:, 1], -.022, .022]; t0, t1 = tt.min() - .008, tt.max() + .008; S, T = np.meshgrid(np.linspace(s0, s1, L), np.linspace(t0, t1, H)); r = np.random.default_rng(graine)
    b1, b2, b3 = (champ(L, a, b, graine + k)[:H] for k, (a, b) in enumerate(((.10, .10), (.03, .03), (.012, .30))))
    def nm(x): x = x - x.min(); return x / x.max()
    b1, b2, b3 = nm(b1), nm(b2), nm(b3); im = np.array(couleur, float) * (.74 + .30 * b1 + .22 * b2 + .16 * b3)[..., None]
    q = np.concatenate([np.linspace(f[i], f[i + 1], 40) for i in range(len(f) - 1)]); D = cKDTree(q).query(np.c_[S.ravel(), T.ravel()])[0].reshape(S.shape); a = np.clip(1.15 - D / aiguise, 0, 1)[..., None]; im = im * (1 - a) + np.array([172, 168, 158]) * (.80 + .25 * b3)[..., None] * a
    ro = np.clip((.55 * b1 + .45 * b2 - (1 - rouille) * .74) * 6, 0, 1)[..., None] * (1 - .55 * a); im = im * (1 - ro) + np.array([92, 60, 42]) * (.65 + .55 * b2)[..., None] * ro
    for _ in range(rayures):                                        # rayures de travail, en travers du fil
        x, y, l, an = r.uniform(s0, s1), r.uniform(t0, t1), r.uniform(.01, .05), r.normal(1.2, .35); u = (S - x) * math.cos(an) + (T - y) * math.sin(an); v = -(S - x) * math.sin(an) + (T - y) * math.cos(an); im[(abs(v) < .00035) & (abs(u) < l / 2)] *= 1.35
    m = S < manche_[-1][0] + .001; fi = nm(champ(L, .30, .010, graine + 7)[:H]); w = np.array(bois, float) * (.62 + .55 * fi + .20 * b2)[..., None]
    for x in bandes: u = abs(S - x) / .008; w = np.where((u < 1)[..., None], np.array([54, 52, 50]) * (1 - .3 * u[..., None]), w)
    for x, y in rivets: u = np.hypot(S - x, T - y) / .0042; w = np.where((u < 1)[..., None], np.array([150, 140, 118]) * (1.1 - .35 * u[..., None]), np.where((u < 1.45)[..., None], w * .55, w))
    im[m] = w[m]; return png(nom, im), (s0, s1, t0, t1)


def plan_uv(P, F, cadre): s0, s1, t0, t1 = cadre; Q = P - GARDE; u = (Q @ AXE - s0) / (s1 - s0); v = (Q @ FIL - t0) / (t1 - t0); return np.stack([u, 1 - v], 1)[F]


LAMES = {
    # dos, fil, épaisseur, part aiguisée ; poignée ; peinture
    'panga': dict(dos=[(.058, -.019), (.12, -.0195), (.22, -.020), (.32, -.020), (.40, -.019), (.448, -.0175), (.482, -.0145), (.498, -.0110)], fil=[(.058, .0185), (.12, .0205), (.22, .0255), (.32, .0350), (.40, .0465), (.448, .0480), (.482, .0290), (.500, -.0040)], e=.0036, biseau=.22, fin=.5,
        manche=[(-.074, .002, .0150, .0105), (-.066, .002, .0205, .0135), (-.045, .001, .0180, .0135), (0, 0, .0165, .0130), (.040, 0, .0175, .0130), (.062, 0, .0195, .0125)], peinture=dict(couleur=(78, 73, 66), rouille=.42, bois=(112, 70, 40), rivets=((-.045, .001), (0, 0), (.042, 0)), graine=5)),
    'serpe': dict(dos=[(.052, -.016), (.14, -.0175), (.23, -.0185), (.30, -.0170), (.345, -.0090), (.378, .0080), (.396, .0310), (.402, .0560), (.396, .0730)], fil=[(.052, .0160), (.14, .0190), (.23, .0210), (.285, .0250), (.317, .0320), (.338, .0430), (.352, .0560), (.366, .0690), (.390, .0760)], e=.0042, biseau=.26, fin=.35,
        manche=[(-.082, .004, .0120, .0110), (-.074, .003, .0190, .0150), (-.050, .001, .0170, .0145), (0, 0, .0160, .0140), (.038, 0, .0165, .0140), (.056, 0, .0150, .0130)], peinture=dict(couleur=(66, 62, 58), rouille=.44, bois=(84, 58, 40), bandes=(.050, -.066), graine=11)),
    'boucher': dict(dos=[(.055, -.0150), (.10, -.0155), (.16, -.0150), (.215, -.0125), (.255, -.0080), (.282, -.0020)], fil=[(.055, .0260), (.10, .0290), (.16, .0300), (.215, .0260), (.255, .0140), (.284, .0000)], e=.0024, biseau=.45, fin=.4,
        manche=[(-.066, .003, .0130, .0095), (-.058, .003, .0170, .0115), (-.030, .001, .0140, .0110), (.010, .001, .0145, .0110), (.040, .001, .0155, .0110), (.057, .001, .0150, .0100)], peinture=dict(couleur=(118, 116, 110), rouille=.16, rayures=9, aiguise=.007, bois=(70, 44, 28), rivets=((-.040, .001), (.004, .001), (.040, .001)), graine=23)),
}


def lame_faite(nom):
    L = LAMES[nom]; m, cadre = peindre(nom, L['dos'], L['fil'], L['manche'], **L['peinture']); R = []
    for fin in (1, 4):                                         # légère, puis détaillée (rivets en relief)
        vider(); forge(L['dos'], L['fil'], L['e'], L['biseau'], L['fin'], fin)
        if fin == 1: manche(L['manche'], 8)
        else:
            from scipy.interpolate import PchipInterpolator; q = np.array(L['manche']); manche(PchipInterpolator(np.arange(len(q)), q)(np.linspace(0, len(q) - 1, 31)), 24)
            for s, t in L['peinture'].get('rivets', ()): e = np.interp(s, q[:, 0], q[:, 3]); a = np.arange(12) / 12 * 2 * np.pi; tube([lame3(np.full(12, x), s + .0036 * np.cos(a) * k, t + .0036 * np.sin(a) * k) for x, k in ((-e - .0009, .7), (-e, 1), (e, 1), (e + .0009, .7))])
        R.append(fini())
    (p, f, _), (P, F, _) = R; return [('corps', p, f)], [('corps', P, F, m, plan_uv(P, F, cadre))]


# ---------------------------------------------------------------- armes à feu et lames téléchargées : version détaillée [(pièce, P, F, matière, uv)], triangles voulus
def du_jeu(nom, chargeur=None, mobile=None, gain=1., contraste=1., teinte=None):
    z = np.load(JEU + nom + '.npz'); v = z['v'].astype(float); F = z['i'].reshape(-1, 3).astype(int); P = np.stack([-v[:, 0] + X0, v[:, 2] + .228, v[:, 1] - .100], 1); U = np.stack([v[:, 6], 1 - v[:, 7]], 1)[F]; a = z['t'].astype(float);
    ve = np.clip((a[..., 1] - np.maximum(a[..., 0], a[..., 2])) / 14, 0, 1)[..., None]; a = a * (1 - ve) + a.mean(-1, keepdims=True) * np.array([.96, .94, .62]) * .80 * ve; m = a.mean((0, 1)); a = (m + (a - m) * contraste) * gain * (1 if teinte is None else np.array(teinte)); m = png(nom, a); l = composantes_de(P, F); q = np.zeros(len(F), int)
    for c in np.unique(l):
        k = l == c; b = P[F[k]].reshape(-1, 3); b = (b.min(0) + b.max(0)) / 2; q[k] = 1 if chargeur and chargeur(*b) else 2 if mobile and mobile(*b) else 0
    return [(n, P, F[q == k], m, U[q == k]) for k, n in enumerate(('corps', 'chargeur', 'mobile')) if (q == k).any()]


def dehors(P, F):
    """faces retournées vers l'extérieur, coque par coque"""
    import bmesh; b = bmesh.new(); v = [b.verts.new(p) for p in P]; idx = {}
    for i, f in enumerate(F.tolist()):
        try: q = b.faces.new([v[k] for k in f]); idx[q] = i
        except ValueError: pass
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:]); G = F.copy(); b.verts.index_update()
    for q, i in idx.items(): G[i] = [x.index for x in q.verts]
    b.free(); return G


def reduire(L, cible):
    """objets détaillés réunis puis allégés"""
    n = np.cumsum([0] + [len(p) for p, _ in L]); P, F = np.concatenate([p for p, _ in L]), np.concatenate([f + n[i] for i, (_, f) in enumerate(L)]); _, i, j = np.unique(np.round(P / 2e-5).astype(np.int64), axis=0, return_index=True, return_inverse=True); P, F, _ = nettoyer(P[i], j.ravel()[F])
    return alleger(P, F, cible)[:2] if len(F) > cible else (P, F)


def chargeur(m, l):
    """chargeur courbe : m = (y, z arrière, y, z avant) à chaque hauteur, l épaisseur"""
    def tr(a): q0, q1 = np.array(a[:2]), np.array(a[2:]); s_ = [(0, .6), (.14, 1), (.86, 1), (1, .6)]; q = [(q0 + (q1 - q0) * t, w * l / 2) for t, w in s_]; return np.array([[X0 - w, *p] for p, w in q] + [[X0 + w, *p] for p, w in q[::-1]])
    tube([tr(a) for a in m], (False, True))


def m4():
    """garde-main à rails et chargeur bâtis à la main (les dents des rails ne survivent pas à l'allègement, elles sont peintes)"""
    D_ = np.array([X0, .338, -.018]); R = {r[0]: r for r in mailles(DL + 'x_m4a1_cc0/M4A1/M4A1.fbx')}; m = image('m4', DL + 'x_m4a1_cc0/M4A1/M4A1_Base_Color.png', gain=1.12); H = [('chargeur' if n == 'Magazine' else 'corps', P + D_, F, m, U) for n, P, F, U, _, _ in R.values()]
    o = lambda n: (R[n][1] + D_, R[n][2]); L = [reduire([o('Base')], 560), reduire([o('Stock')], 170), reduire([o('Sight')], 130), reduire([o('Charging_Handle')], 40), o('Trigger'), reduire([o('Ejector_Lid')], 36)]; y, z = lambda v: .338 + v, lambda v: v - .018
    vider(); pr = lambda a, k: fusil.profil(y(a), z(-.0105 * k), z(.0515 - .006 * (1 - k)), .0615 * k, ch=.30); tube([pr(.096, .72), pr(.112, 1), pr(.294, 1), pr(.306, .72)]); a = fini()[:2]
    tube([fusil.rond(y(.305), z(.0205), .0088, 6), fusil.rond(y(.500), z(.0205), .0080, 6)], (False, True)); tube([fusil.rond(y(.498), z(.0205), .0110, 6), fusil.rond(y(.536), z(.0205), .0110, 6)]); tube([fusil.profil(y(.312), z(.008), z(.0350), .0190, ch=.3), fusil.profil(y(.356), z(.008), z(.0350), .0190, ch=.3)])
    fusil.lame([(y(.317), z(.034), .007), (y(.342), z(.083), .006)], .012); fusil.lame([(y(.352), z(.030), .008), (y(.3515), z(.088), .008)], .012); fusil.lame([(y(.330), z(.060), .005), (y(.352), z(.060), .005)], .010); b = fini()[:2]
    q = [(.0155, -.052, .0850, -.040), (.0165, -.090, .0860, -.080), (.0225, -.128, .0915, -.115), (.0400, -.1775, .1030, -.1605)]; chargeur([(y(y0), z(z0), y(y1), z(z1)) for y0, z0, y1, z1 in q], .0215); ch = fini()[:2]
    n = np.cumsum([0] + [len(p) for p, _ in L + [a, b]]); return [('corps', np.concatenate([p for p, _ in L + [a, b]]), np.concatenate([f + n[i] for i, (_, f) in enumerate(L + [a, b])])), ('chargeur', *ch)], H


def g3():
    """modèle très simple : les ouïes du garde-main, les nervures et la fenêtre d'éjection sont ajoutées sur la version détaillée, donc peintes"""
    _, P, F, U, mi, noms = mailles(DL + 'x_smallarms/g3a3.blend')[0]; F = dehors(P, F); c = P[F].mean(1); l = composantes_de(P, F, 1e-3); ch = (c[:, 2] < -.06) & (c[:, 1] > -.62) & (c[:, 1] < .32) & (abs(P[F][:, :, 1].min(1) + .2) < .5); P = P * .105 + [X0, .4254, -.0559]; R = [(p, P, F[(mi == k) & s], ('metal_g3', 'plastique_g3', 'metal_g3')[min(k, 2)], None) for k in range(3) for p, s in (('corps', ~ch), ('chargeur', ch)) if ((mi == k) & s).any()]
    T = lambda y, z: (y * .105 + .4254, z * .105 - .0559); w = [max(abs(P[F[mi == 1]].reshape(-1, 3)[:, 0] - X0))]; dire('G3 demi-largeur', w)
    def paves(L, e, mat, piece='corps'):
        vider()
        for y0, z0, y1, z1, x in L:
            (a, b), (c_, d) = T(y0, z0), T(y1, z1)
            for sg in (-1, 1): fusil.boite(*np.sort([[X0 + sg * (x - .004), a, b], [X0 + sg * (x + e), c_, d]], 0))
        p, f, _ = fini(); R.append((piece, p, f, mat, None))
    return R, P, F, mi, paves


def g3_fini():
    R, P, F, mi, paves = g3(); dl = lambda y, z: max([abs(q[0] - X0) for q in P[(abs(P[:, 1] - (y * .105 + .4254)) < .06) & (abs(P[:, 2] - (z * .105 - .0559)) < .03)]] or [.02])
    x = dl(1.7, .5); paves([(y, .44, y + .30, .60, x) for y in np.arange(.45, 3.0, .52)], .0006, 'creux'); x = dl(-1.2, .5); paves([(-.55, .44, .02, .70, x)], .0006, 'creux'); paves([(-2.5, .36, -.1, .40, x), (-2.3, .74, -.7, .78, x)], .0010, 'metal_g3'); paves([(-1.72, .16, -1.58, .30, x), (-1.45, .08, -1.38, .15, x), (-2.45, .30, -2.38, .37, x)], .0016, 'metal'); x = dl(-.15, -.5); paves([(y, -.86, y + .05, -.12, x) for y in (-.36, -.16, .04)], .0011, 'metal_g3', 'chargeur')
    return R


def machette():
    _, P, F, U, _, _ = mailles(DL + 'x_machete/Machete.fbx')[0]; m = image('machette', DL + 'x_machete/Machete.png', gain=1.25, contraste=1.15); e = .054; return [('corps', poser_lame(P, ((0, 0, 1), -4.45), ((-1, 0, 0), -.04), (0, 1, 0), e), F, m, U)]
def combat():
    P, F, U, _ = obj(DL + 'x_knife1/Knife.obj'); m = image('combat', DL + 'x_knife1/Knife_Diffuse.png', gain=1.0); return [('corps', poser_lame(P, ((-1, 0, 0), -165), ((0, -1, 0), 0), (0, 0, -1), .00031), F, m, U)]
def m9():
    P, F, U, M = obj(DL + 'x_m9/m9_knife.obj'); Q = poser_lame(P, ((1, 0, 0), -3.4), ((0, -1, 0), -.33), (0, 0, 1), .025); T = {'Knife': image('m9_lame', DL + 'x_m9/Textures/Knife_albedo.png', gain=.92), 'Handle': image('m9_poignee', DL + 'x_m9/Textures/Handle_albedo.png', gain=1.5)}
    return [('corps', Q, F[M == k], T[k], U[M == k]) for k in T]


LISTE = {
    # nom : (source, triangles de près {pièce: n}, rayon de cuisson)
    'machette': (machette, dict(corps=420), .006), 'panga': (lambda: lame_faite('panga'), None, .004), 'serpe': (lambda: lame_faite('serpe'), None, .004), 'boucher': (lambda: lame_faite('boucher'), None, .004), 'combat': (combat, dict(corps=560), .004), 'm9': (m9, dict(corps=520), .004),
    'm4': (m4, None, .008), 'g3': (g3_fini, dict(corps=900, chargeur=60), .004),
    'pkp': (lambda: du_jeu('pkp', lambda x, y, z: x < -.03 or x > .06 and z < -.07 or z < -.105 and y > .38), dict(corps=1700, chargeur=170), .008), 'svd': (lambda: du_jeu('svd', lambda x, y, z: .40 < y < .50 and z < -.09), dict(corps=1450, chargeur=28), .006), 'vss': (lambda: du_jeu('vss', lambda x, y, z: .31 < y < .40 and z < -.07), dict(corps=1500, chargeur=42), .006),
    'pompe': (lambda: du_jeu('pompe', None, lambda x, y, z: .49 < y < .70 and -.075 < z < -.050), dict(corps=1000, mobile=51), .004), 'scorpion': (lambda: du_jeu('scorpion', lambda x, y, z: .30 < y < .39 and z < -.09), dict(corps=1200, chargeur=150), .004), 'pistolet': (lambda: du_jeu('pistolet', lambda x, y, z: .19 < y < .29 and z < -.09 and abs(x - X0) < .003), dict(corps=900, chargeur=60), .003),
}


def matieres_en_plus():
    import couleurs; couleurs.UNI.update(metal_g3=(58, 58, 60), plastique_g3=(62, 66, 44), creux=(20, 20, 20)); couleurs.GRAIN.update(metal_g3=(300, .10), plastique_g3=(500, .10))


def ak():
    """l'AK de la première version, simplement découpé : boîtier et chargeur"""
    q = np.load(TRAV + '/fusil_mesures.npz'); P, F = q['p'], q['q']; z = np.load(TRAV + '/psp/fusil_ak.npz'); assert len(z['F']) == len(F); c = P[F].mean(1); l = composantes_de(P, F, 1e-5); k = np.zeros(len(F), int)
    for i in np.unique(l): b = c[l == i]; b = (b.min(0) + b.max(0)) / 2; k[l == i] = .35 < b[1] < .50 and b[2] < -.08
    np.savez(TRAV + '/psp/arme_ak.npz', P=P, F=F, U=z['U'], piece=k, noms=['corps', 'chargeur']); Image.open(TRAV + '/psp/fusil_ak.png').save(TRAV + '/psp/arme_ak.png'); dire('ak', np.bincount(k))


def faire(nom):
    if nom == 'ak': return ak()
    source, cible, rayon = LISTE[nom]; R = source(); leger = None
    if isinstance(R, tuple): leger, R = R
    B = []; noms = list(dict.fromkeys(r[0] for r in R))
    for n in noms:
        q = [r for r in R if r[0] == n]
        if leger: P, F = next((p, f) for m, p, f in leger if m == n)
        else:
            k = np.cumsum([0] + [len(r[1]) for r in q]); P, F, _ = nettoyer(np.concatenate([r[1] for r in q]), np.concatenate([r[2] + k[i] for i, r in enumerate(q)])); _, i, j = np.unique(np.round(P / 2e-5).astype(np.int64), axis=0, return_index=True, return_inverse=True); P, F, _ = nettoyer(P[i], j.ravel()[F]); n0 = len(F)
            if len(F) > cible[n]: P, F, _ = alleger(P, F, cible[n])
            F = F[visibles(P, F, [(P, F)], n=30, portee=.10, mini=.04, points='faces')] if n == 'corps' else F; P, F, _ = nettoyer(P, F); dire(nom, n, n0, '->', len(F), 'triangles')
        W = np.zeros((len(P), 54)); W[:, 0] = 1; H = [(*nettoyer(r[1], r[2], r[4])[:2], r[3], nettoyer(r[1], r[2], r[4])[2], ()) for r in q]; B.append(Bas(n, P, F, decouper(P, F, cartes(P, F, 42), .46, 2), W, H))
    UV, e = atlas(B, 256, 1.2); matieres_en_plus(); img, _ = cuire(B, UV, 256, rayon=rayon, ech=48); enregistrer('arme', nom, B, UV, img, e)


if __name__ == '__main__':
    for n in sys.argv[3:]: faire(n)
