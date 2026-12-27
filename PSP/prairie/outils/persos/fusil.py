"""Fusil de l'image (AK-47 de Quantek Studio, CC BY 4.0) : version légère bâtie à la main sur les mesures du modèle détaillé, texture cuite depuis celui-ci.
Usage : fusil.py source_500k.glb -> TRAVAIL/psp/fusil_ak.npz + .png
Repère de l'os « Arme » : x à droite du tireur, y vers le bout du canon, z en haut."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
from PIL import Image
from cuisson import *
BORNES = np.array([[-.020, -.0378, -.2237], [.058, .8420, .0424]])       # place de l'arme dans le repère de l'os
X0 = .0118                                                              # milieu de l'arme
P_, F_, G_ = [], [], []


def tube(anneaux, bouts=(True, True), boucle=True):
    """anneaux : liste de contours (k, 3) de même taille, parcourus dans le même sens"""
    n = sum(len(p) for p in P_); k = len(anneaux[0]); f = []
    for i in range(len(anneaux) - 1):
        for j in range(k if boucle else k - 1): a, b = n + i * k + j, n + i * k + (j + 1) % k; c, d = a + k, b + k; f += [(a, b, d), (a, d, c)]
    P = np.concatenate(anneaux)
    for b, r in ((bouts[0], 0), (bouts[1], len(anneaux) - 1)):
        if b:
            for j in range(1, k - 1): t = (n + r * k, n + r * k + j, n + r * k + j + 1); f.append(t[::-1] if r == 0 else t)
    f = np.array(f); c = P.mean(0); q = P[f - n]; v = (np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) * (q[:, 0])).sum()             # volume signé : faces vers l'extérieur
    P_.append(P); F_.append(f if v > 0 else f[:, ::-1])


def profil(y, z0, z1, l, x=X0, ch=.25, chb=None, l0=None):
    """section à coins coupés dans le plan x-z : z0 bas, z1 haut, l largeur, l0 largeur en bas"""
    h = z1 - z0; a = min(l, h) * ch; b = min(l, h) * (ch if chb is None else chb); w = l / 2; v = (l0 or l) / 2
    return np.array([[x - v + b, y, z0], [x + v - b, y, z0], [x + v, y, z0 + b], [x + w, y, z1 - a], [x + w - a, y, z1], [x - w + a, y, z1], [x - w, y, z1 - a], [x - v, y, z0 + b]])


def rond(y, z, r, n=8, x=X0, dec=.5): t = (np.arange(n) + dec) / n * 2 * np.pi; return np.stack([x + r * np.cos(t), np.full(n, y), z + r * np.sin(t)], 1)
def boite(a, b): a, b = np.array(a, float), np.array(b, float); tube([np.array([[a[0], y, a[2]], [b[0], y, a[2]], [b[0], y, b[2]], [a[0], y, b[2]]]) for y in (a[1], b[1])])
def lame(pts, l, x=X0):
    """pièce plate suivant une ligne dans le plan y-z : pts (y, z, épaisseur)"""
    p = np.array(pts, float); d = unit(np.gradient(p[:, :2], axis=0)); n = np.stack([-d[:, 1], d[:, 0]], 1); R = []
    for (y, z, e), (a, b) in zip(p, n): R.append(np.array([[x - l / 2, y - a * e / 2, z - b * e / 2], [x + l / 2, y - a * e / 2, z - b * e / 2], [x + l / 2, y + a * e / 2, z + b * e / 2], [x - l / 2, y + a * e / 2, z + b * e / 2]]))
    tube(R)


def arme():
    tube([profil(-.0378, -.119, .001, .033, ch=.2), profil(-.024, -.1195, .0032, .036, ch=.3), profil(.045, -.100, .0005, .036, ch=.34), profil(.105, -.0785, -.0035, .035, ch=.36), profil(.142, -.068, -.0145, .033, ch=.36), profil(.194, -.055, -.005, .033, ch=.3)])   # crosse
    tube([profil(.192, -.0525, .0010, .039, ch=.10, chb=.05), profil(.2275, -.0525, .0262, .039, ch=.34, chb=.05), profil(.4500, -.0525, .0262, .039, ch=.34, chb=.05), profil(.4775, -.0525, .0120, .039, ch=.2, chb=.05)])   # boîtier et couvre-culasse
    tube([profil(.4500, -.004, .0330, .031, ch=.12), profil(.5165, -.004, .0300, .031, ch=.12)]); lame([(.446, .0405, .003), (.470, .0375, .003), (.510, .0345, .003)], .013)   # hausse
    tube([profil(.4760, -.0480, .0010, .041, ch=.05, chb=.34), profil(.5200, -.0485, .0010, .044, ch=.05, chb=.34), profil(.5450, -.0420, .0010, .0455, ch=.05, chb=.34), profil(.6290, -.0365, .0010, .042, ch=.05, chb=.34)])   # garde-main
    tube([profil(.5165, .0005, .0340, .036, ch=.42, chb=.05), profil(.5600, .0005, .0340, .0385, ch=.42, chb=.05), profil(.6290, .0005, .0325, .036, ch=.42, chb=.05)])
    tube([profil(.6270, -.0375, .0335, .043, ch=.36), profil(.6370, -.0375, .0335, .043, ch=.36)])                                          # bague
    tube([rond(.6350, .0155, .0113, 6, dec=0), rond(.7160, .0155, .0113, 6, dec=0)]); tube([profil(.7020, -.0245, .0060, .0245, ch=.3), profil(.7160, -.0245, .0270, .0230, ch=.3), profil(.7390, -.0245, -.0020, .0245, ch=.3)])   # tube et prise de gaz
    tube([rond(.6350, -.0128, .0098, 6), rond(.8420, -.0128, .0098, 6)], (False, True)); tube([rond(.6350, -.0282, .0036, 3, dec=.25), rond(.8000, -.0282, .0036, 3, dec=.25)], (False, False))   # canon, baguette
    tube([profil(.7950, -.0335, -.0010, .026, ch=.25), profil(.8270, -.0335, .0010, .026, ch=.25)]); lame([(.8080, -.0010, .024), (.8130, .0180, .016), (.8155, .0410, .0225)], .0165)                   # guidon
    tube([rond(.8250, -.0128, .0112, 6), rond(.8420, -.0128, .0112, 6)])
    m = np.array([(.3525, -.046, .4180, -.046), (.3605, -.086, .4235, -.0785), (.3755, -.125, .4380, -.1105), (.4040, -.1725, .4640, -.1415), (.4640, -.2237, .4975, -.1640)])                             # chargeur : arrière et avant à chaque hauteur
    def tr(a): q0, q1 = np.array([a[0], a[1]]), np.array([a[2], a[3]]); s = [(0, .55), (.16, 1), (.84, 1), (1, .55)]; q = [(q0 + (q1 - q0) * t, w * .0130) for t, w in s]; return np.array([[X0 - w, *p] for p, w in q] + [[X0 + w, *p] for p, w in q[::-1]])
    tube([tr(a) for a in m], (False, True))
    def po(y, z, py, l, ch=.42): w = l / 2; a = w * ch; b = py * .22; return np.array([[X0 - w + a, y - py, z], [X0 + w - a, y - py, z], [X0 + w, y - py + b, z], [X0 + w, y + py - b, z], [X0 + w - a, y + py, z], [X0 - w + a, y + py, z], [X0 - w, y + py - b, z], [X0 - w, y - py + b, z]])
    a = [po(.2430, -.050, .0275, .029), po(.2430, -.066, .0275, .030), po(.2350, -.090, .0205, .029), po(.2270, -.120, .0195, .031), po(.2130, -.1500, .0205, .032)]; a[-1][[0, 1], 2] = -.1370; a[-1][[2, 7], 2] = -.1410; a[-1][[3, 6], 2] = -.1540; a[-1][[4, 5], 2] = -.1580; tube(a, (False, True))        # poignée
    lame([(.2700, -.0560, .004), (.2730, -.0790, .004), (.2830, -.0835, .004), (.3230, -.0835, .004), (.3290, -.0760, .004), (.3295, -.0540, .004)], .012); boite([X0 - .008, .3290, -.0780], [X0 + .008, .3500, -.0480]); lame([(.2830, -.0500, .006), (.2870, -.0640, .005), (.2990, -.0750, .003)], .006)   # pontet, arrêtoir, détente
    boite([X0 + .015, .4390, -.0060], [.0560, .4490, .0020]); boite([X0 + .0165, .2550, -.0300], [X0 + .0245, .3600, -.0130]); P_[-1][[2, 3], 2] -= .012; P_[-1][[0, 1], 2] -= .010     # levier d'armement, sélecteur
    return np.concatenate(P_), np.concatenate(F_)


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=sys.argv[1]); bpy.context.view_layer.update(); Ps, Fs, Us, n = [], [], [], 0
    for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
        M = np.array(o.matrix_world); me = o.data; me.calc_loop_triangles(); p = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', p); p = p.reshape(-1, 3).astype(float); t = np.empty(len(me.loop_triangles) * 3, 'i4'); me.loop_triangles.foreach_get('vertices', t); l = np.empty(len(t), 'i4'); me.loop_triangles.foreach_get('loops', l); uv = np.empty(len(me.loops) * 2, 'f4'); me.uv_layers[0].data.foreach_get('uv', uv)
        Ps.append((M[:3, :3] @ p.T).T + M[:3, 3]); Fs.append(t.reshape(-1, 3) + n); Us.append(uv.reshape(-1, 2)[l].reshape(-1, 3, 2)); n += len(p); mat = me.materials[0]
    P, F, U = np.concatenate(Ps), np.concatenate(Fs), np.concatenate(Us); dire('source', len(F), P.min(0).round(3), P.max(0).round(3)); P = np.stack([P[:, 1], -P[:, 0], P[:, 2]], 1); e = (BORNES[1] - BORNES[0]) / np.ptp(P, 0); dire('échelle', e.round(4)); P = (P - P.min(0)) * e[1] + BORNES[0]; P[:, 0] += (BORNES[1, 0] - P[:, 0].max()) / 2; P[:, 2] += (BORNES[1, 2] - P[:, 2].max()) / 2
    im = next(q.image for q in mat.node_tree.nodes if q.type == 'TEX_IMAGE' and any(l.to_socket.name == 'Base Color' for l in q.outputs[0].links)); a = np.empty(im.size[0] * im.size[1] * 4, 'f4'); im.pixels.foreach_get(a); a = a.reshape(im.size[1], im.size[0], 4)[::-1, :, :3].astype(float); dire('texture', a.shape, a.mean((0, 1)).round(3))
    lum = a.mean(-1, keepdims=True); sat = (a[..., :1] - a[..., 2:3]) / np.maximum(a.max(-1, keepdims=True), .02); bois = np.clip((sat - .28) / .16, 0, 1); mb = (lum * bois).sum() / max(bois.sum(), 1); ma = (lum * (1 - bois)).sum() / max((1 - bois).sum(), 1)   # bois plus orangé, acier noir : couleurs de l'image de référence
    b = np.array([122, 71, 43]) / 255 * (lum / mb) ** .9; c = np.array([66, 66, 68]) / 255 * (lum / ma) ** .85; a = (b * bois + c * (1 - bois)).clip(0, 1); s = TRAV + '/mat/fusil.png'; Image.fromarray((a * 255).astype(np.uint8)).save(s)
    p, q = arme(); dire('version légère', len(q), 'triangles', p.min(0).round(3), p.max(0).round(3)); np.savez(TRAV + '/fusil_mesures.npz', P=P[::25], p=p, q=q)
    C = Corps(Male=.8, Afro=1, Skinny=.10); A = np.load(SRC + '/anim.npz'); G = A['P0'][list(A['noms']).index('Arme')]
    def pose(P): Q = (G[:3, :3] @ P.T).T + G[:3, 3]; return np.stack([Q[:, 0], -Q[:, 2], Q[:, 1]], 1)
    Q, p = pose(P), pose(p); W = np.zeros((len(p), 54)); W[:, C.i['Arme']] = 1; il = decouper(p, q, cartes(p, q, 40), .46, 2)
    # normales : arêtes franches entre les plaques, douces dans les tubes
    B = Bas('fusil', p, q, il, W, [(Q, F, 'peau:' + s, U, ())]); UV, e = atlas([B], 256, 1.3); img, _ = cuire([B], UV, 256, rayon=.0045); enregistrer('fusil', 'ak', [B], UV, img, e)
