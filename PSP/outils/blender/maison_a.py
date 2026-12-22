"""Maison A (prototype low-poly, 22/12) : maison rurale en briques, toit de tôle, une porte, deux fenêtres.
   /tmp/bpyenv/bin/python outils/blender/maison_a.py   (après outils/textures_maison_a.py)
Écrit decors/maison_a/maison_a.blend (à ouvrir dans Blender) et maison_a.glb (lu par outils/decor_essai_maison.py).

Règles pour qu'une maison faite à la main dans Blender passe dans le jeu par le même chemin :
  - 1 unité = 1 m, origine au centre au niveau du sol, façade vers -Y ;
  - 3 matériaux seulement, nommés mur_brique, toit_tole, menuiserie (une texture = un appel de dessin) ;
  - objets nommés « ..._pres » : petits détails dessinés de près seulement (moins de 48 m) ;
  - ni lumière ni ombre à peindre : elles sont calculées à la conversion."""
import bpy, os, sys, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from textures_maison_a import REGIONS, SORTIE
W, D, H = 7.2, 6.3, 2.8            # mêmes dimensions que la maison en briques actuelle (mêmes collisions)
HF, DEB, AUV = 1.55, 0.5, 1.25     # hauteur du toit, débord, auvent de façade
BAS = -0.7                         # fondation enterrée (terrain en pente)
R = random.Random(12)
objets = {}                        # nom -> [(points, uvs, matériau)] ; repère du jeu : x, y vers le haut, z vers la façade

def face(ob, pts, uvs, mat, vers):
    """polygone orienté vers la direction donnée"""
    a, b, c = pts[0], pts[1], pts[2]; u = [b[i] - a[i] for i in range(3)]; v = [c[i] - a[i] for i in range(3)]
    n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    if sum(n[i] * vers[i] for i in range(3)) < 0: pts, uvs = pts[::-1], uvs[::-1]
    objets.setdefault(ob, []).append((pts, uvs, mat))
def reg(nom, u, v):                # (0-1, 0-1 depuis le haut) dans une région de la planche menuiserie -> UV Blender
    x0, y0, x1, y1 = REGIONS[nom]; return ((x0 + .5 + (x1 - x0 - 1) * u) / 256, 1 - (y0 + .5 + (y1 - y0 - 1) * v) / 256)
def quad_reg(ob, p, nom, vers, u=(0, 1), v=(0, 1)):   # p : bas-gauche, bas-droite, haut-droite, haut-gauche
    face(ob, list(p), [reg(nom, u[0], v[1]), reg(nom, u[1], v[1]), reg(nom, u[1], v[0]), reg(nom, u[0], v[0])], 'menuiserie', vers)
def pave(ob, x0, x1, y0, y1, z0, z1, nom, faces='avgdhb'):
    """pavé en bois, ciment... : fil du bois dans la longueur ; faces : a avant, v arrière, g, d, h haut, b bas"""
    lon = max(x1 - x0, y1 - y0, z1 - z0)
    def Q(p, vers):
        l1 = math.dist(p[0], p[1]); l2 = math.dist(p[1], p[2]); u0 = R.uniform(0, 0.3); k = min(1, u0 + max(l1, l2) / 2.4)
        uv = [reg(nom, u0, 1), reg(nom, k, 1), reg(nom, k, 0), reg(nom, u0, 0)]
        if l2 > l1: uv = [uv[1], uv[2], uv[3], uv[0]]
        face(ob, p, uv, 'menuiserie', vers)
    if 'a' in faces: Q([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1))
    if 'v' in faces: Q([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, -1))
    if 'g' in faces: Q([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], (-1, 0, 0))
    if 'd' in faces: Q([(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)], (1, 0, 0))
    if 'h' in faces: Q([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0))
    if 'b' in faces: Q([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0))

# ---- murs : une grille de panneaux par façade (pas de sommet orphelin = pas de fente), vraies ouvertures en retrait
SOUB = 0.36
RANG = (1 - SOUB / H) / 21           # hauteur d'un rang de briques dans la texture
def vb(y): return max(0.004, min(0.998, y / H))
def mur(ob, P, cols, rangs, vers, trous=(), du=0.0):
    for i in range(len(cols) - 1):
        for j in range(len(rangs) - 1):
            if (i, j) in trous: continue
            a, b, c, d = cols[i], cols[i + 1], rangs[j], rangs[j + 1]
            face(ob, [P(a, c), P(b, c), P(b, d), P(a, d)], [(s / 2.4 + du, vb(t)) for s, t in ((a, c), (b, c), (b, d), (a, d))], 'mur_brique', vers)
zf, zb, xg = D / 2, -D / 2, W / 2
PORTE = (-0.48, 0.48, 0.0, 2.06); FEN = [(-2.72, -1.72, 1.02, 2.06), (1.72, 2.72, 1.02, 2.06)]
cols = [-xg, FEN[0][0], FEN[0][1], PORTE[0], PORTE[1], FEN[1][0], FEN[1][1], xg]; rangs = [SOUB, 1.02, 2.06, H]
mur('murs', lambda x, y: (x, y, zf), cols, rangs, (0, 0, 1), {(1, 1), (5, 1), (3, 0), (3, 1)})
mur('murs', lambda x, y: (x, y, zb), [-xg, -1.2, 1.2, xg], [SOUB, 1.6, H], (0, 0, -1), du=0.37)
pignon = lambda z: H + HF * (1 - abs(z) / (D / 2))
for s in (-1, 1):
    mur('murs', lambda z, y: (s * xg, y, z), [zb, -1.1, 0, 1.1, zf], [SOUB, 1.6, H], (s, 0, 0), du=0.21 * s)
    for a, b in ((zb, -1.1), (-1.1, 0), (0, 1.1), (1.1, zf)):   # pignon : la texture est reprise à mi-hauteur (briques propres)
        p = [(s * xg, H, a), (s * xg, H, b)] + ([(s * xg, pignon(b), b)] if abs(b) < zf else []) + ([(s * xg, pignon(a), a)] if abs(a) < zf else [])
        face('murs', p, [(q[2] / 2.4 + 0.21 * s, 1 - 12 * RANG + (q[1] - H) / H) for q in p], 'mur_brique', (s, 0, 0))
# soubassement en pierres de lave, 7 cm en saillie, en deux rangs (le rang du bas est enterré)
e = 0.07; X, Z = xg + e, zf + e
for (y0, y1, v0, v1) in ((0, SOUB, 0.004, SOUB / H - 0.004), (BAS, 0, SOUB / H - 0.004, 0.004)):
    def st(p0, p1, vers):
        L = math.dist(p0, p1); n = 3
        for k in range(n):
            q = [tuple(p0[i] + (p1[i] - p0[i]) * t for i in (0, 1)) for t in (k / n, (k + 1) / n)]
            face('murs', [(q[0][0], y0, q[0][1]), (q[1][0], y0, q[1][1]), (q[1][0], y1, q[1][1]), (q[0][0], y1, q[0][1])],
                 [(L * k / n / 2.4, v0), (L * (k + 1) / n / 2.4, v0), (L * (k + 1) / n / 2.4, v1), (L * k / n / 2.4, v1)], 'mur_brique', vers)
    st((-X, Z), (PORTE[0], Z), (0, 0, 1)) if y0 == 0 else st((-X, Z), (X, Z), (0, 0, 1))
    if y0 == 0: st((PORTE[1], Z), (X, Z), (0, 0, 1))
    st((-X, -Z), (X, -Z), (0, 0, -1)); st((-X, -Z), (-X, Z), (-1, 0, 0)); st((X, -Z), (X, Z), (1, 0, 0))
for a, b in ((-X, PORTE[0]), (PORTE[1], X)): quad_reg('murs', [(a, SOUB, Z), (b, SOUB, Z), (b, SOUB, zf), (a, SOUB, zf)], 'ciment', (0, 1, 0), v=(0, .3))
quad_reg('murs', [(-X, SOUB, -Z), (X, SOUB, -Z), (X, SOUB, zb), (-X, SOUB, zb)], 'ciment', (0, 1, 0), v=(0, .3))
for s in (-1, 1): quad_reg('murs', [(s * X, SOUB, -Z), (s * X, SOUB, Z), (s * xg, SOUB, Z), (s * xg, SOUB, -Z)], 'ciment', (0, 1, 0), v=(0, .3))

# ---- porte et fenêtres au fond de vraies embrasures (18 cm) ; linteau de bois, appui de ciment, volets ouverts
RET = 0.18
def embrasure(x0, x1, y0, y1, nom):
    zi = zf - RET
    quad_reg('ouvertures', [(x0, y0, zi), (x1, y0, zi), (x1, y1, zi), (x0, y1, zi)], nom, (0, 0, 1))
    for x, s in ((x0, 1), (x1, -1)):
        for a, b, zz in ((y0, SOUB, Z), (SOUB, y1, zf)) if y0 < SOUB else ((y0, y1, zf),):
            face('ouvertures', [(x, a, zi), (x, a, zz), (x, b, zz), (x, b, zi)], [(0.0, vb(a)), (0.09, vb(a)), (0.09, vb(b)), (0.0, vb(b))], 'mur_brique', (s, 0, 0))
    quad_reg('ouvertures', [(x0, y1, zf), (x1, y1, zf), (x1, y1, zi), (x0, y1, zi)], 'bois', (0, -1, 0))
    pave('ouvertures', x0 - 0.22, x1 + 0.22, y1, y1 + 0.17, zf, zf + 0.045, 'bois', 'agdhb')
embrasure(*PORTE, 'porte')
pave('ouvertures', PORTE[0] - 0.25, PORTE[1] + 0.25, BAS, 0.07, zf - RET, zf + 0.50, 'ciment', 'agdh')     # seuil
for k, (x0, x1, y0, y1) in enumerate(FEN):
    embrasure(x0, x1, y0, y1, 'fenetre')
    pave('ouvertures', x0 - 0.08, x1 + 0.08, y0 - 0.09, y0 + 0.01, zf - RET, zf + 0.10, 'ciment', 'agdhb')
    for s, xc, ang in ((-1, x0, (14, 24)[k]), (1, x1, (38, 9)[k])):   # volet : panneau mince, plus ou moins rabattu
        t = math.radians(ang); L = 0.52; c, sn = math.cos(t) * L * s, math.sin(t) * L; a, b = (xc, zf + 0.05), (xc + c, zf + 0.05 + sn); ep = 0.03
        pp = lambda q, y, d=0.0: (q[0] - math.sin(t) * d * s, y, q[1] + math.cos(t) * d)
        quad_reg('ouvertures', [pp(a, y0, ep), pp(b, y0, ep), pp(b, y1, ep), pp(a, y1, ep)], 'volet', (0, 0, 1))
        quad_reg('ouvertures', [pp(a, y0), pp(b, y0), pp(b, y1), pp(a, y1)], 'volet', (0, 0, -1))
        quad_reg('volets_pres', [(xc, y0, zf), pp(a, y0, ep), pp(a, y1, ep), (xc, y1, zf)], 'bois', (-s, 0, 0), u=(0, .1))
        quad_reg('volets_pres', [pp(b, y0), pp(b, y0, ep), pp(b, y1, ep), pp(b, y1)], 'bois', (s, 0, 0), u=(0, .1))
        quad_reg('volets_pres', [pp(a, y1, ep), pp(b, y1, ep), pp(b, y1), pp(a, y1)], 'bois', (0, 1, 0), v=(0, .2))
for s in (-1, 1):   # aération du pignon : fente sombre sous un linteau
    x = s * (xg + 0.012); quad_reg('ouvertures', [(x, H + .30, -.30), (x, H + .30, .30), (x, H + .68, .30), (x, H + .68, -.30)], 'fenetre', (s, 0, 0))

# ---- toit : tôles sur 4 travées, faîte un peu affaissé, rives inégales ; dessous avec pannes ; auvent sur poteaux
pente = HF / (D / 2 + DEB); xs = [-xg - DEB, -2.5, -0.1, 1.5, xg + DEB]   # travées de 2, 3, 2 et 3 feuilles de tôle environ
faite = [H + HF + 0.10 + v for v in (0.03, -0.03, -0.05, -0.02, 0.02)]; za, zr = zf + AUV, -(zf + DEB)
yav = [H - 0.02 - (AUV - DEB) * 0.20 - 0.10 + v for v in (0.0, -0.03, 0.01, -0.04, 0.0)]; yar = [H - 0.12 + v for v in (-0.02, 0.02, 0.0, 0.02, -0.03)]
EPT = 0.05
def pan(ys, z, s):
    dep = (0, 2, 1, 2) if s > 0 else (2, 0, 1, 0)      # première feuille de chaque travée : pas de motif régulier
    for i in range(4):
        a, b = xs[i], xs[i + 1]; ua = dep[i] / 3; ub = ua + (b - a) / 2.4; haut = [(a, faite[i], 0), (b, faite[i + 1], 0)]; bas = [(a, ys[i], z), (b, ys[i + 1], z)]
        face('toit', [bas[0], bas[1], haut[1], haut[0]], [(ua, 0.004), (ub, 0.004), (ub, 0.996), (ua, 0.996)], 'toit_tole', (0, 1, 0))
        q = lambda p: (p[0], p[1] - EPT, p[2])
        quad_reg('toit', [q(bas[0]), q(bas[1]), q(haut[1]), q(haut[0])], 'dessous', (0, -1, 0))
        quad_reg('toit', [q(bas[0]), q(bas[1]), bas[1], bas[0]], 'metal', (0, 0, s), v=(0, .5))          # tranche de la tôle
pan(yav, za, 1); pan(yar, zr, -1)
for s, i in ((-1, 0), (1, 4)):      # planches de rive des pignons
    for ys, z in ((yav, za), (yar, zr)):
        x = xs[i] + s * 0.01
        quad_reg('toit', [(x, ys[i] - .15, z), (x, faite[i] - .15, 0), (x, faite[i] + .01, 0), (x, ys[i] + .01, z)], 'bois', (s, 0, 0))
        quad_reg('toit', [(x - s * .03, ys[i] - .15, z), (x, ys[i] - .15, z), (x, ys[i] + .01, z), (x - s * .03, ys[i] + .01, z)], 'bois', (0, 0, z), u=(0, .1))
        quad_reg('toit', [(x - s * .03, ys[i] - .15, z), (x - s * .03, faite[i] - .15, 0), (x - s * .03, faite[i] - EPT, 0), (x - s * .03, ys[i] - EPT, z)], 'bois', (-s, 0, 0))
for i in range(4):                  # faîtière en tôle pliée
    a, b = xs[i], xs[i + 1]
    for ys, z in ((yav, za), (yar, zr)):
        k = 0.24 / abs(z); f = lambda j: faite[j] + (ys[j] - faite[j]) * k + 0.03
        quad_reg('toit', [(a, f(i), z * k), (b, f(i + 1), z * k), (b, faite[i + 1] + .05, 0), (a, faite[i] + .05, 0)], 'metal', (0, 1, 0))
def ytoit(x, z):
    i = max(j for j in range(4) if x >= xs[j]); t = (x - xs[i]) / (xs[i + 1] - xs[i]); ys, zz = (yav, za) if z > 0 else (yar, zr)
    f = faite[i] * (1 - t) + faite[i + 1] * t; g = ys[i] * (1 - t) + ys[i + 1] * t; return f + (g - f) * z / zz
# deux tôles de réparation posées en biais, décollées de 3 cm
for x, z, l, h_, a in ((-1.4, 1.9, 0.85, 1.5, 0.10), (2.2, -1.8, 0.85, 1.3, -0.13)):
    c, s_ = math.cos(a), math.sin(a); pts = []
    for dx, dz in ((-l / 2, h_ / 2), (l / 2, h_ / 2), (l / 2, -h_ / 2), (-l / 2, -h_ / 2)):
        px, pz = x + dx * c + dz * s_, z - dx * s_ + dz * c; pts.append((px, ytoit(px, pz) + 0.035, pz))
    face('reparations_pres', pts, [(0.35, .05), (0.65, .05), (0.65, .5), (0.35, .5)], 'toit_tole', (0, 1, 0))
for x, z in ((-3.0, 1.2), (-2.2, 3.2), (0.7, 0.9), (1.5, 3.4), (3.3, 2.3), (-0.6, -1.6), (2.9, -2.9), (-3.1, -2.4)):   # pierres contre le vent
    r = R.uniform(0.11, 0.17); y = ytoit(x, z) - 0.03; b = [(x + r * math.cos(t), y + (0 if math.sin(t) * z > 0 else 0.02), z + r * .8 * math.sin(t)) for t in (0.3, 1.9, 3.5, 5.1)]; h2 = (x + .02, y + r * .95, z - .02)
    for k in range(4):
        p = [b[k], b[(k + 1) % 4], h2]; m = [(p[0][i] + p[1][i]) / 2 - (x, y, z)[i] for i in range(3)]; face('pierres_pres', p, [reg('pierre', .1 + .2 * k, 1), reg('pierre', .3 + .2 * k, 1), reg('pierre', .2 + .2 * k, 0)], 'menuiserie', (m[0], .3, m[2]))
# auvent : panne sablière sur 4 poteaux de bois brut, un peu de travers ; bouts de chevrons
zp = za - 0.22
for x, inc in ((-3.55, .05), (-1.25, -.03), (1.25, .04), (3.55, -.05)):
    y1 = ytoit(x, zp) - 0.17; r = 0.065; bx = x + inc
    for k in range(4):
        d = [(-r, r), (r, r), (r, -r), (-r, -r)]; a, b = d[k], d[(k + 1) % 4]; n = (a[0] + b[0], 0, a[1] + b[1])
        face('auvent', [(bx + a[0], -0.5, zp + a[1]), (bx + b[0], -0.5, zp + b[1]), (x + b[0], y1, zp + b[1]), (x + a[0], y1, zp + a[1])], [reg('bois', 1, k / 4), reg('bois', 1, (k + 1) / 4), reg('bois', 0, (k + 1) / 4), reg('bois', 0, k / 4)], 'menuiserie', n)
for i in range(4): a, b = xs[i] + (.2 if i == 0 else 0), xs[i + 1] - (.2 if i == 3 else 0); y = min(ytoit(a, zp), ytoit(b - .01, zp)); pave('auvent', a, b, y - .18, y - .05, zp - .05, zp + .05, 'bois', 'avb')
for k in range(7):
    x = -3.6 + 1.2 * k
    y0 = ytoit(x, zf); y1 = ytoit(x, za - .03)
    for s in (-1, 1): face('chevrons_pres', [(x + s * .035, y0 - .14, zf), (x + s * .035, y1 - .14, za - .03), (x + s * .035, y1 - .05, za - .03), (x + s * .035, y0 - .05, zf)], [reg('bois', 0, 1), reg('bois', .6, 1), reg('bois', .6, .5), reg('bois', 0, .5)], 'menuiserie', (s, 0, 0))
    quad_reg('chevrons_pres', [(x - .035, y1 - .14, za - .03), (x + .035, y1 - .14, za - .03), (x + .035, y1 - .05, za - .03), (x - .035, y1 - .05, za - .03)], 'bois', (0, 0, 1), u=(0, .1))
    face('chevrons_pres', [(x - .035, y0 - .14, zf), (x + .035, y0 - .14, zf), (x + .035, y1 - .14, za - .03), (x - .035, y1 - .14, za - .03)], [reg('bois', 0, .5), reg('bois', 0, .2), reg('bois', .6, .2), reg('bois', .6, .5)], 'menuiserie', (0, -1, 0))
# banc de bois sous la fenêtre de droite
pave('banc_pres', 1.45, 2.95, .40, .45, zf + .16, zf + .44, 'bois', 'agdhb')
for x in (1.6, 2.72): pave('banc_pres', x, x + .07, -.05, .40, zf + .19, zf + .41, 'bois', 'agd')

# ---- Blender
bpy.ops.wm.read_factory_settings(use_empty=True); mats = {}
for n in ('mur_brique', 'toit_tole', 'menuiserie'):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 1
    t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(SORTIE, n + '.png')); m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color']); mats[n] = m
total = 0
for nom, fs in objets.items():
    me = bpy.data.meshes.new(nom); vs, idx, polys = [], {}, []
    for p, _, _ in fs:
        q = []
        for v in p:
            k = tuple(round(c, 4) for c in v)
            if k not in idx: idx[k] = len(vs); vs.append((v[0], -v[2], v[1]))
            q.append(idx[k])
        polys.append(q); total += len(p) - 2
    me.from_pydata(vs, [], polys); lm = list(mats)
    assert len(me.polygons) == len(fs)
    for n in lm: me.materials.append(mats[n])
    uv = me.uv_layers.new(name='UVMap'); 
    for po, (p, u, mt) in zip(me.polygons, fs):
        po.material_index = lm.index(mt); po.use_smooth = False
        for li, c in zip(po.loop_indices, u): uv.data[li].uv = c
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(nom, me))
print('maison A :', total, 'triangles', {k: sum(len(p) - 2 for p, _, _ in f) for k, f in objets.items()})
bpy.ops.export_scene.gltf(filepath=os.path.join(SORTIE, 'maison_a.glb'), export_format='GLB', export_yup=True, export_image_format='NONE', export_animations=False)
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SORTIE, 'maison_a.blend'), compress=True)
