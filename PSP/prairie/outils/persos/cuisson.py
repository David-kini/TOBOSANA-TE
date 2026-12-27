"""Fabrique la version PSP d'un élément : maillage léger, dépliage, texture cuite depuis la version détaillée.
Usage : cuisson.py haut|bas|tete nom   -> TRAVAIL/psp/<sorte>_<nom>.npz + .png
Pose de modelage partout. La texture = couleur x relief (occlusion et plis), l'orientation générale de la lumière étant retirée (le jeu éclaire)."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
from PIL import Image
from scipy.ndimage import gaussian_filter, distance_transform_edt
from commun import *
from leger import *
from couleurs import *
from tenues import TENUES, motif
import tetes
SORTIE = TRAV + '/psp/'; os.makedirs(SORTIE, exist_ok=True)
QUAL = float(os.environ.get('QUAL', 1))                    # essais rapides : QUAL=.25


class Bas:
    """pièce légère : sommets, faces, îlots à plat (mètres), poids, normales, et sa version détaillée"""
    def __init__(s, nom, P, F, ilots, W, haut, dens=1., comme=None, N=None): s.nom, s.P, s.F, s.ilots, s.W, s.haut, s.dens, s.comme, s.N = nom, P, F, ilots, W, haut, dens, comme, normales(P, F) if N is None else N


def proches(src, W, Q, k=4): d, i = cKDTree(src).query(Q, k=k); w = 1 / np.maximum(d, 1e-5) ** 2; w /= w.sum(1, keepdims=True); return (W[i] * w[..., None]).sum(1)
def pres(P, c, r): return np.exp(-(np.linalg.norm(P - c, axis=1) / r) ** 2)
def composantes(F, groupe):
    """sépare un groupe de faces en morceaux connexes"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    G = F[groupe]; u = np.unique(G); inv = np.full(F.max() + 1, -1); inv[u] = np.arange(len(u)); G = inv[G]; E = np.concatenate([G[:, [0, 1]], G[:, [1, 2]]]); _, l = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (len(u), len(u))), False); l = l[G[:, 0]]; return [groupe[l == x] for x in np.unique(l)]


def vetement(C, V, nom, mat, cible, vis, taches=()):
    """veste ou pantalon : faces visibles allégées, dépliées selon le patron"""
    P, F, pan = V['P'], V['F'], V['pan']; J = C.J0; G = F[vis]; u = np.unique(G); inv = np.full(len(P), -1); inv[u] = np.arange(len(u)); Pv, Gv = P[u], inv[G]; g = np.full(len(u), .10)
    for n, r, f in ((('LowerArm', .06, .75), ('UpperArm', .09, .55), ('Hand', .06, .3)) if nom == 'veste' else (('LowerLeg', .09, .7), ('UpperLeg', .10, .35), ('Foot', .22, .30))):
        for s in ('Left', 'Right'): g = np.maximum(g, f * pres(Pv, J[s + n], r))
    _, Eb = aretes(Gv); b = np.unique(Eb); g[b] = np.maximum(g[b], .45); p, q, _ = alleger(Pv, Gv, cible, g); kd = cKDTree(P); i = kd.query(p)[1]; T = np.load(TRAV + '/tissu_%s.npz' % V['nom']); R = T['R'][i]; W = proches(P, V['W'], p, 4)
    c = p[q].mean(1); pf = pan[cKDTree(P[F].mean(1)).query(c, k=5)[1]]; lp = np.array([np.bincount(x).argmax() for x in np.where(pf < 2, 0, pf) if True]) if nom == 'veste' else (R[q][:, :, 0].mean(1) < 0).astype(int); il = []; r = R[q]
    if nom == 'veste':
        an = np.arctan2(r[:, :, 0], .02 - r[:, :, 1]); am = np.arctan2(np.sin(an).mean(1), np.cos(an).mean(1)); an = an - 2 * np.pi * np.round((an - am[:, None]) / (2 * np.pi)); zone = (np.abs(am) > np.pi / 2) * 2 + (c[:, 2] < 1.02)
        for z in range(4):
            k = np.nonzero((lp == 0) & (zone == z))[0]
            if len(k):
                for m in composantes(q, k): a = an[m]; a = np.where((z >= 2) & (a < 0), a + 2 * np.pi, a); il.append((m, np.stack([a * .160, r[m][:, :, 2]], -1)))
        for k_, s in ((2, 'Left'), (3, 'Right')):
            k = np.nonzero(lp == k_)[0]; a, d = C.J[s + 'UpperArm'], C.J[s + 'Hand']; ax = unit(d - a); la = unit(np.cross(ax, [0, 1, 0]))
            if len(k):
                for m in composantes(q, k): w = r[m] - a; t = np.arctan2(w @ np.array([0, 1., 0]), w @ la); tm = np.arctan2(np.sin(t).mean(1), np.cos(t).mean(1)); t = t - 2 * np.pi * np.round((t - tm[:, None]) / (2 * np.pi)); il.append((m, np.stack([t * .064, -(w @ ax)], -1)))
    else:
        for k_, s in ((0, 1), (1, -1)):
            k = np.nonzero(lp == k_)[0]; x = np.interp(r[k][:, :, 2], [.085, .49, .9], [.198, .135, .09]) * s; t = np.arctan2(r[k][:, :, 1] - .02, (r[k][:, :, 0] - x) * s); tm = np.arctan2(np.sin(t).mean(1), np.cos(t).mean(1)); t = t - 2 * np.pi * np.round((t - tm[:, None]) / (2 * np.pi)); il.append((k, np.stack([t * .090 * s, r[k][:, :, 2]], -1)))
    E, _ = aretes(F); Pl = lisser(P, E, 25); N = unit(normales(Pl, F)[i] + .6 * normales(p, q)); return Bas(nom, p, q, decouper(p, q, il, .46, 3), W, [(P, F, mat, V['uv'], taches)], N=N)


def peau(C, PB, masque, cible, garder, img, nom, dens):
    """bras et mains : peau d'origine allégée, dépliage d'origine"""
    F = C.F[masque]; U = C.FU[masque]; u = np.unique(F); inv = np.full(len(PB), -1); inv[u] = np.arange(len(u)); p, q, uv = alleger(PB[u], inv[F], cible, garder[u], U); il = []
    for m in ilots(q, uv, 2e-3): a = np.linalg.norm(p[q[m]] - p[np.roll(q[m], 1, 1)], axis=-1).sum(); b = np.linalg.norm(uv[m] - np.roll(uv[m], 1, 1), axis=-1).sum(); il.append((m, uv[m] * a / max(b, 1e-9)))
    return Bas(nom, p, q, il, proches(PB, C.W, p, 3), [(PB, F, 'peau:' + img, U, ())], dens, N=unit(normales(PB, C.F)[cKDTree(PB).query(p)[1]] + .5 * normales(p, q)))


def plats(P, F, angle):
    L = decouper(P, F, cartes(P, F, angle)); A = [np.abs(np.cross(u[:, 1] - u[:, 0], u[:, 2] - u[:, 0])).sum() / 2 for _, u in L]; return [(g, u * (.62 if len(L) >= 4 and a < .42 * max(A) else 1)) for (g, u), a in zip(L, A)]


def simple(p, W, haut=None, P=None, F=None):
    P, F = p.bas if P is None else (P, F); return Bas(p.nom, P, F, plats(P, F, p.angle) if p.comme is None else None, W(P) if callable(W) else W, [(a, b, m, motif(a, b) if uv is None and m in IMG else uv, ()) for a, b, m, uv in p.haut] if haut is None else haut, p.densite, p.comme)


# ---------------------------------------------------------------- cuisson
def atlas(L, taille, marge_px=1.6):
    """dépliage commun : rend uv par coin pour chaque pièce"""
    R = [(k, j) for k, b in enumerate(L) if b.comme is None for j in range(len(b.ilots))]; T = []
    for k, j in R:
        g, u = L[k].ilots[j]; q = u.reshape(-1, 2); best = None                 # orientation qui donne le plus petit rectangle
        for a in np.radians(np.arange(0, 90, 3 if len(g) < 60 else 90)): c, s = math.cos(a), math.sin(a); v = q @ np.array([[c, -s], [s, c]]); e = v.max(0) - v.min(0); best = min(best or (9e9,), (e[0] * e[1], a), key=lambda x: x[0])
        c, s = math.cos(best[1]), math.sin(best[1]); u = u @ np.array([[c, -s], [s, c]]); u = u - u.reshape(-1, 2).min(0); L[k].ilots[j] = (g, u); T.append(u.reshape(-1, 2).max(0) * L[k].dens)
    e, pl = ranger(T, marge_px * 2 / taille); UV = [np.zeros((len(b.F), 3, 2)) for b in L]
    for (k, j), t, (x, y, r) in zip(R, T, pl):
        g, u = L[k].ilots[j]; v = u * L[k].dens * e; 
        if r: v = np.stack([v[..., 1], t[0] * e - v[..., 0]], -1)
        UV[k][g] = v + [x, y]
    n = {b.nom: k for k, b in enumerate(L)}
    for k, b in enumerate(L):
        if b.comme is not None: s = L[n[b.comme]]; assert len(s.F) == len(b.F), (b.nom, b.comme, len(s.F), len(b.F)); UV[k] = UV[n[b.comme]][:, ::-1] if b.nom.endswith('_d') and np.sign(b.P[:, 0].mean()) != np.sign(s.P[:, 0].mean()) and (b.F[0] == s.F[0][::-1]).all() else UV[n[b.comme]].copy()
    aire = sum(np.abs(np.cross(U[:, 1] - U[:, 0], U[:, 2] - U[:, 0])).sum() / 2 for U, b in zip(UV, L) if b.comme is None); dire('atlas', len(R), 'îlots, échelle', round(e * taille), 'px/m, occupation %.2f' % aire); return UV, e


def creer(nom, P, F, m, uv, dep, taches=()):
    o = objet(nom, P, F, m, uv); o.location = dep
    for k, (m2, q) in enumerate(taches): o.data.materials.append(matiere(m2)); o.data.polygons.foreach_set('material_index', (q * (k + 1)).astype('i4'))
    return o


def cuire(L, UV, taille, autres=(), ech=64, rayon=.022, variantes=None, clair=None):
    """autres : [(P, F)] objets voisins, pour l'ombre seulement ; clair(positions) : relief le plus sombre permis (zones cachées au repos, vues quand le corps bouge)"""
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; H = int(taille * 2 * (1 if QUAL >= 1 else .5)); K = [k for k, b in enumerate(L) if b.comme is None]; dep = {k: np.array([(j % 8) * 4., 0, (j // 8) * 4.]) for j, k in enumerate(K)}
    im = bpy.data.images.new('cible', H, H, float_buffer=True, is_data=True); im2 = bpy.data.images.new('cible2', taille, taille, float_buffer=True, is_data=True); ml = bpy.data.materials.new('basse'); ml.use_nodes = True; t = ml.node_tree.nodes.new('ShaderNodeTexImage'); t.image = im; ml.node_tree.nodes.active = t
    def bas_objet(nom, eclate):
        P = np.concatenate([L[k].P + (dep[k] if eclate else 0) for k in K]); n = np.cumsum([0] + [len(L[k].P) for k in K]); F = np.concatenate([L[k].F + n[j] for j, k in enumerate(K)]); U = np.concatenate([UV[k] for k in K]); me = bpy.data.meshes.new(nom); me.from_pydata(P.tolist(), [], F.tolist()); me.uv_layers.new(name='a').data.foreach_set('uv', U.reshape(-1).astype('f4')); me.polygons.foreach_set('use_smooth', [True] * len(F)); me.materials.append(ml); o = bpy.data.objects.new(nom, me); sc.collection.objects.link(o); o.visible_diffuse = o.visible_shadow = o.visible_glossy = o.visible_transmission = False; return o
    def passe(o, hauts, genre, im=im, **k):
        t.image = im; H = im.size[0]; bpy.ops.object.select_all(action='DESELECT'); [h.select_set(True) for h in hauts]; o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type=genre, use_selected_to_active=True, margin=0, use_clear=True, **k); a = np.empty(H * H * 4, 'f4'); im.pixels.foreach_get(a); return a.reshape(H, H, 4)[::-1].astype(float)
    def emission():                                      # couleur seule : la teinte devient une émission
        for m in bpy.data.materials:
            nt = m.node_tree; r = nt.nodes.get('teinte') if nt else None
            if r and not nt.nodes.get('emi'): e = nt.nodes.new('ShaderNodeEmission'); e.name = 'emi'; nt.links.new(r.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], nt.nodes['Material Output'].inputs[0])
    hauts = [creer(L[k].nom, *h[:4], dep[k], h[4]) for k in K for h in L[k].haut]
    emission()
    sc.cycles.samples = 6; o = bas_objet('eclate', True); coul = [passe(o, hauts, 'EMIT', cage_extrusion=rayon, max_ray_distance=rayon * 2.6)]; dire('couleur', coul[0][..., :3].mean().round(3))
    for v in variantes or []:                            # mêmes formes, autres matières (pantalons et bottes des cinq tenues)
        for h in hauts: h.hide_render = True
        h2 = [creer(L[k].nom, *h[:4], dep[k], h[4]) for k in K for h in v[k]]; emission(); coul.append(passe(o, h2, 'EMIT', cage_extrusion=rayon, max_ray_distance=rayon * 2.6)); dire('couleur, variante', coul[-1][..., :3].mean().round(3)); [bpy.data.objects.remove(h) for h in h2]
    for h in hauts: h.hide_render = False
    bpy.data.objects.remove(o)
    # relief : tout en blanc, ciel plus clair en haut
    bl = bpy.data.materials.new('blanc'); bl.use_nodes = True; b = bl.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.7, .7, .7, 1); b.inputs['Roughness'].default_value = 1; b.inputs['Specular IOR Level'].default_value = 0
    for h in hauts: h.location = (0, 0, 0); h.data.materials.clear(); h.data.materials.append(bl)
    for b_ in L:
        if b_.comme is not None:
            for h in b_.haut[:2]: creer('v', h[0], h[1], 'blanc', None, (0, 0, 0))
    for P, F in autres: creer('v', P, F, 'blanc', None, (0, 0, 0))
    w = bpy.data.worlds.new('w'); w.use_nodes = True; nt = w.node_tree; tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); mr = nt.nodes.new('ShaderNodeMapRange'); nt.links.new(tc.outputs['Generated'], sx.inputs[0]); nt.links.new(sx.outputs[2], mr.inputs[0]); mr.inputs[1].default_value = -1; mr.inputs[2].default_value = 1; mr.inputs[3].default_value = .0; mr.inputs[4].default_value = 1.40; nt.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); nt.links.new(mr.outputs[0], nt.nodes['Background'].inputs[1]); sc.world = w
    sc.cycles.samples = int(ech * max(QUAL, .25)); sc.cycles.max_bounces = 2; sc.cycles.diffuse_bounces = 1; o = bas_objet('assemble', False); omb = passe(o, hauts, 'DIFFUSE', im2, cage_extrusion=rayon * .8, max_ray_distance=rayon * 2.2, pass_filter={'DIRECT', 'INDIRECT'})[..., :3].mean(-1); dire('relief', omb.mean().round(3))
    # normale de la version légère : on retire l'éclairage général
    P = np.concatenate([L[k].P for k in K]); n = np.cumsum([0] + [len(L[k].P) for k in K]); F = np.concatenate([L[k].F + n[j] for j, k in enumerate(K)]); N = np.concatenate([normales(L[k].P, L[k].F) for k in K]); U = np.concatenate([UV[k] for k in K]); pos, nor, ok = tetes.carte(P, N, F, U, taille, taille); nz = unit(nor)[..., 2]; e0 = .70 + .47 * nz; r = np.clip(omb / np.maximum(e0, .2), 0, 1.5); d = ok & (omb > .001); m = np.median(r[d]); r = r / max(m, .2); i = distance_transform_edt(~d, return_distances=False, return_indices=True); r = r[i[0], i[1]]
    if clair is not None: r = np.maximum(r, clair(pos)[i[0], i[1]])
    r = .5 * r + .5 * gaussian_filter(r, .9); r = np.asarray(Image.fromarray(r.astype('f4')).resize((H, H), Image.BICUBIC), float); dire('relief médian', m.round(3)); R = []
    for co in coul:
        d = (co[..., 3] > .5) & (co[..., :3].sum(-1) > 1e-5); f = .16 + .84 * np.clip(r, .36, 1.45) ** 1.45; c = co[..., :3] * f[..., None]; q = np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 1e-9, None) ** (1 / 2.4) - .055); i = distance_transform_edt(~d, return_distances=False, return_indices=True); q = q[i[0], i[1]]
        fl = np.stack([gaussian_filter(q[..., k], 2.2) for k in range(3)], -1); q = np.clip(q + .45 * (q - fl), 0, 1); R.append(Image.fromarray((q * 255).round().astype(np.uint8)).resize((taille, taille), Image.LANCZOS))
    return (R if variantes is not None else R[0]), omb


def enregistrer(sorte, nom, L, UV, img, e):
    P, N, W, F, U, pc, n = [], [], [], [], [], [], 0
    for k, b in enumerate(L): P.append(b.P); N.append(b.N); W.append(b.W); F.append(b.F + n); U.append(UV[k]); pc += [k] * len(b.F); n += len(b.P)
    W = np.concatenate(W); W[W < .02] = 0; W /= W.sum(1, keepdims=True); np.savez(SORTIE + '%s_%s.npz' % (sorte, nom), P=np.concatenate(P), N=np.concatenate(N), W=W, F=np.concatenate(F), U=np.concatenate(U), piece=np.array(pc), noms=[b.nom for b in L], echelle=e); img.save(SORTIE + '%s_%s.png' % (sorte, nom)); dire(sorte, nom, sum(len(b.F) for b in L), 'triangles', {b.nom: len(b.F) for b in L})


# ---------------------------------------------------------------- éléments
def obstacles(f, sauf=()): return [(P, F) for p in f.pieces if p.nom not in sauf for P, F, m, _ in p.haut[:1]]


def haut(nom):
    C = Corps(Male=.8, Afro=1, Skinny=.10); f = TENUES[nom](C); dire('tenue'); PB = poser(C.P, C.W, C.M0()); long_ = nom in ('fardc', 'cagoule'); f.V['nom'] = 'veste' if long_ else 'chemise'; pcs = [p for p in f.pieces if p.atlas == 'haut']
    vis = visibles(f.V['P'], f.V['F'], obstacles(f, ('patte',)) + [(f.B['P'], f.B['F'])]); dire('faces visibles de la veste', vis.mean().round(2)); L = [vetement(C, f.V, 'veste', f.mat_veste, 1350 if long_ else 1250, vis, getattr(f, 'taches', ()))]
    ap = C.ap; m = C.bras[C.F].all(1) & (ap[C.F].min(1) > (.86 if long_ else .33)); g = .16 + .55 * liss((ap - 1.05) / .1) * 1.; L.append(peau(C, PB, m, 900 if long_ else 1150, g, tetes.peau_corps(nom), 'mains', 1.15))
    for p in pcs:
        if p.bas is None: L[0].haut += [(a, b, m, motif(a, b) if uv is None and m in IMG else uv, ()) for a, b, m, uv in p.haut]    # patte, écussons : peints sur la veste
        else: L.append(simple(p, p.poids))
    lies = {b.comme for b in L} | {b.nom for b in L if b.comme}; PL = [(b.P, b.F) for b in L]
    for k, b in enumerate(L):                            # faces jamais visibles (dessous des panneaux, derrière les poches)
        if k < 2 or b.nom in lies or b.nom.startswith(('manche', 'encolure')): continue
        v = visibles(b.P, b.F, PL + [(f.B['P'], f.B['F'])], points='faces', portee=.12, mini=.08)
        if v.mean() < .97: P, F, _ = nettoyer(b.P, b.F[v]); i = cKDTree(b.P).query(P)[1]; dire('  cachées', b.nom, len(b.F) - len(F)); b.P, b.F, b.W, b.N = P, F, b.W[i], b.N[i]; b.ilots = plats(P, F, 50)
    tete = C.F[(PB[C.F][:, :, 2].min(1) > 1.44) & ~C.bras[C.F].any(1)]; cuir = ('gilet', 'dos', 'bretelle', 'poi', 'ven', 'fl', 'ceinturon', 'hanche'); G = [b for b in L if b.nom.split('_')[0] in cuir]; L = [b for b in L if b not in G]; av = [(f.B['P'], f.B['F']), (PB, tete)]
    for sorte, l, o in (('haut', L, G), ('gilet', G, L)):
        if len(sys.argv) > 3 and sys.argv[3] != sorte: continue
        UV, e = atlas(l, 512); img, _ = cuire(l, UV, 512, av + [h[:2] for b in o for h in b.haut[:2]]); enregistrer(sorte, nom, l, UV, img, e)


def bas(nom):
    """pantalon, poches cargo et bottes : mêmes formes et même dépliage pour les cinq tenues, seules les couleurs changent"""
    C = Corps(Male=.8, Afro=1, Skinny=.10); f = TENUES['fardc'](C); f.B['nom'] = 'pantalon'; c = f.B['P'][f.B['F']]; vis = c[:, :, 2].max(1) < .945; L = [vetement(C, f.B, 'pantalon', f.mat_pant, 1250, vis)] + [simple(p, p.poids) for p in f.pieces if p.atlas == 'bas']
    dire('léger', sum(len(b.F) for b in L)); UV, e = atlas(L, 512); v = f.V['P'][f.V['F']]; noms = ['fardc', 'm23', 'cagoule', 'keffieh', 'lunettes']; var = []
    for n in noms[1:]: g = TENUES[n](C); M = [[(f.B['P'], f.B['F'], g.mat_pant, f.B['uv'], ())]] + [[(a, b, m, motif(a, b) if uv is None and m in IMG else uv, ()) for a, b, m, uv in p.haut] for p in g.pieces if p.atlas == 'bas']; var.append(M)
    R, _ = cuire(L, UV, 512, [(f.V['P'], f.V['F'][v[:, :, 2].max(1) < 1.1])], variantes=var, clair=lambda q: .30 + .50 * liss((q[..., 2] - .775) / .060))
    for n, img in zip(noms, R): enregistrer('bas', n, L, UV, img, e)


def tete(nom):
    t = tetes.TETES[nom][0]; C0 = Corps(Male=.8, Afro=1, Skinny=.10); f = TENUES[t](C0); tp = [(f.V['P'], f.V['F'])] + [(P, F) for p in f.pieces if p.nom.startswith(('bretelle', 'col', 'gilet', 'poi', 'dos')) for P, F, _, _ in p.haut[:1]]; C, pi, inf = tetes.fabriquer(nom, tp); dire('tête modelée'); PB = poser(C.P, C.W, C.M0()); peau_ = lambda Q: proches(PB, C.W, Q, 4); L = []
    for p in pi:
        if p.nom == 'visage':
            P, F, m, U = p.haut[0]; u = np.unique(F); inv = np.full(len(P), -1); inv[u] = np.arange(len(u)); d = P[u] - tetes.NZ; g = .10 + .55 * np.exp(-((d - [0, .015, .0]) / [.050, .050, .060]) ** 2 @ np.ones(3)) + .35 * np.exp(-((np.abs(d) - [.032, 0, 0] - [0, 0, .033]) / [.020, .05, .014]) ** 2 @ np.ones(3)); plein = len(F) > 9000; p_, q, uv = alleger(P[u], inv[F], 1000 if plein else 300, g, U); il = []
            for k in ilots(q, uv, 1e-3): a = np.linalg.norm(p_[q[k]] - p_[np.roll(q[k], 1, 1)], axis=-1).sum(); b = np.linalg.norm((uv[k] - np.roll(uv[k], 1, 1)) * [.43, .60], axis=-1).sum(); il.append((k, uv[k] * [.43, .60] * a / max(b, 1e-9)))
            L.append(Bas('visage', p_, q, il, peau_(p_), [(*p.haut[0], ())], 1.75 if plein else 1.5, N=unit(normales(P, F)[cKDTree(P).query(p_)[1]] + .4 * normales(p_, q))))
        elif p.bas is None:                                # cagoule, keffieh : tissu allégé + formes simples
            q = [h for h in p.haut[:1]]; P, F = q[0][:2]; d = P - tetes.NZ; g = .14 + .5 * np.exp(-((np.abs(d) - [.04, 0, .03]) / [.035, .06, .035]) ** 2 @ np.ones(3)); a, b, _ = alleger(P, F, 560 if p.nom == 'cagoule' else 640, g); lo = p.a.get('lo', []); L.append(Bas(p.nom, a, b, decouper(a, b, cartes(a, b, 62)), peau_(a), [(x, y, m, uv, ()) for x, y, m, uv in (p.haut[:3] if not lo else p.haut[:2])], 1.0, N=unit(normales(P, F)[cKDTree(P).query(a)[1]] + .5 * normales(a, b))))
            for k, (x, y) in enumerate(lo): h = p.haut[2 + k: 3 + k] if k < 2 else p.haut[4:]; L.append(Bas('%s_%d' % (p.nom, k), x, y, decouper(x, y, cartes(x, y, 62)), peau_(x) if k < 2 else proches(f.V['P'], f.V['W'], x, 6), [(i, j, m, uv, ()) for i, j, m, uv in h], 1.0))
        else: L.append(simple(p, peau_))
    dire('léger', sum(len(b.F) for b in L)); UV, e = atlas(L, 512); img, _ = cuire(L, UV, 512, tp, rayon=.016); enregistrer('tete', nom, L, UV, img, e)


if __name__ == '__main__': dict(haut=haut, bas=bas, tete=tete)[sys.argv[1]](sys.argv[2])
