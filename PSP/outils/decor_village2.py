"""Villages « avancés » (27/12, d'après les images de dev ; ici Kivunda-Nord). Exécuté dans construire_monde.py après decor_integration.py (et decor_villes.py) ;
   MAKILA_VILLAGE=ancien redonne la carte d'avant. Textures : outils/ville/textures_village.py (decors/village) ; pièces communes : decor_pieces.py ; lointain : outils/ville/lointain_collines.py.
   Restent en place : bâtiments, collisions, routes, points de mission, pieds des arbres. Les anciens dessins sont refaits « à vide » pour que les tirages au hasard ne bougent pas."""
for _d in ('', 'ville'): _sys.path.insert(0, os.path.join(RACINE, 'outils', _d))
from textures_goma import CASES
from textures_ville import PLANCHES as _P1
from textures_village import PLANCHES_V as _P2
PLANCHES = {**_P1, **_P2}; _dv3 = os.path.join(RACINE, 'decors', 'village'); _dv2 = os.path.join(RACINE, 'decors', 'ville'); _v3 = lambda n: os.path.join(_dv3, n + '.png'); rnd_v2 = random.Random(1977); NB_TEX_MAX = 31
_n3 = {'sol': (_v3('terre'), 'teinte', 256, 3.0), 'feuillage': (_v3('herbe'), 'teinte', 256, 2.6), 'feuillages': (_v3('feuillages'), 'vent', 256, 1.0), 'plantes': (_v3('plantes'), 'vent', 256, 1.0), 'route': (_v3('route'), 'sol', 256, 1.0), 'chemins': (_v3('chemins'), 'sol', 256, 1.0), 'taches': (_v3('taches'), 'sol', 256, 1.0),
       'enduit': (os.path.join(_dv2, 'mur.png'), 'teinte', 256, 3.6), 'brique': (os.path.join(_dv2, 'brique.png'), 'couleur_p', 256, 2.0), 'tole': (os.path.join(_dv2, 'tole.png'), 'couleur_p', 256, 2.6), 'tole_rouille': (os.path.join(_dv2, 'tole_rouille.png'), 'couleur_p', 256, 2.6), 'bois': (os.path.join(_dv2, 'bois.png'), 'couleur_p', 128, 1.8)}
_n3['ecorce'] = (_v3('ecorce'), 'detail', 128, 1.5); _n3['ouvertures'] = (os.path.join(_dv2, 'ouvertures.png'), 'planche', 512, 1.0); _pan = _v3('panneaux_' + ZONE) if os.path.exists(_v3('panneaux_' + ZONE)) else _v3('panneaux')
if ZONE == 'camps': _n3['tole'] = MAT_INFO['tole'][1:]
MAB = ZONE == 'mabila'; _arb = _v3('arbres_mabila' if MAB else 'arbres')
MATERIAUX[:] = [(m[0], *_n3.get(m[0], m[1:])) for m in MATERIAUX if m[0] != 'touffe'] + [('ouvertures', *_n3['ouvertures'])] * (not VILLES) + [('arbres', _arb, 'vent', 512, 1.0), ('divers', os.path.join(_dv2, 'divers.png'), 'planche', 512, 1.0), ('panneaux', _pan, 'planche', 512, 1.0)] + [('soleil_%d' % k, '', 'ombres', 512, 1.0) for k in range(4)] + ([('eau', _v3('eau'), 'eau', 256, 1.0), ('roche', _v3('roche'), 'couleur_p', 256, 2.2)] if MAB else [])
MATERIAUX[:] = [('ombre', os.path.join(RACINE, 'monde', 'ombre.png'), 'ombre', 64, 1.0) if m[0] == 'ombre' else m for m in MATERIAUX]
MAT_ID.clear(); MAT_INFO.clear(); MAT_ID.update({m[0]: i + 1 for i, m in enumerate(MATERIAUX)}); MAT_INFO.update({m[0]: m for m in MATERIAUX}); assert len(MATERIAUX) <= NB_TEX_MAX
MAT_ID['touffe'] = MAT_ID['plantes']; MAT_INFO['touffe'] = MAT_INFO['plantes']
for _n in ('feuilles', 'feuilles_sombre'): MAT_ID[_n] = MAT_ID['feuillages']; MAT_INFO[_n] = MAT_INFO['feuillages']   # seulement pour les calculs à vide
RUGUEUX = {MAT_ID[n] for n in ('ombre', 'ombre_douce', 'route', 'chemins', 'taches')}; MATS_DECOUPE2 = ('ouvertures', 'divers', 'panneaux'); FEUILLES_PLUS = ('arbres',)
_planche_l = texture_planche
if not VILLES: exec(open(os.path.join(RACINE, 'outils', 'decor_facades.py')).read()); texture_planche = _planche_l
exec(open(os.path.join(RACINE, 'outils', 'decor_pieces.py')).read())
# soleil haut, derrière l'épaule quand on regarde l'église depuis le carrefour (images de dev) : façades de l'église et de l'école en pleine lumière ; src/climat.c a la même direction
if KIV: SOLEIL[:] = np.array([.50, .74, -.45]) / np.linalg.norm([.50, .74, -.45])          # les autres villages gardent le soleil des cartes (0,45 ; 0,80 ; 0,40)
AMB, DIF, OMBRE_K = .64, .86, 1.0; TEINTE_SOLEIL = np.array([1.08, .98, .89]); TEINTE_CIEL = np.array([.98, .98, 1.03]); TEINTE_ZONE_FORCE = np.array([1.0, 1.0, 1.0]); POUSSIERE = (168, 96, 60)
PALETTES_V = {   # herbe (verte, jaunie, sombre), terre (moyenne, claire, sombre), couleur de la route par rapport à celle de Kivunda
    'kivunda': ([80, 98, 42], [110, 112, 54], [58, 78, 34], [166, 94, 60], [188, 118, 78], [130, 74, 49], (1, 1, 1)),
    'mabila': ([66, 92, 36], [96, 106, 46], [48, 72, 28], [146, 86, 60], [170, 108, 78], [108, 64, 45], (.90, .95, 1.02)),
    'mabila_ruines': ([104, 96, 58], [122, 104, 68], [76, 70, 48], [120, 80, 58], [140, 100, 76], [82, 62, 50], (.70, .80, .88)),
    'pinga': ([78, 104, 42], [112, 116, 56], [56, 82, 34], [156, 100, 62], [178, 124, 82], [118, 78, 50], (.92, 1.0, 1.0)),
    'sud_kivu': ([92, 108, 52], [128, 122, 70], [70, 88, 42], [172, 130, 94], [194, 156, 118], [136, 100, 72], (.98, 1.16, 1.34)),
    'camps': ([104, 108, 56], [134, 122, 72], [82, 90, 46], [168, 114, 76], [190, 140, 98], [132, 90, 60], (.96, 1.08, 1.16)),
    'fuite': ([70, 94, 38], [100, 108, 48], [50, 74, 30], [156, 88, 56], [178, 110, 74], [118, 68, 45], (.95, .98, 1.0))}
PALETTE_VILLE = PALETTES_V[NOM_SORTIE][:6]; _lum_v1 = lum03
def lum03(x, z): return tuple(min(255, int(v * k)) for v, k in zip(_lum_v1(x, z) if KIV else _lum03(x, z), PALETTES_V[NOM_SORTIE][6]))
CHAUME = (124, 104, 76); ENSEIGNES = [(150, 60, 48), (196, 176, 130), (62, 98, 140), (176, 128, 84), (92, 124, 88)]; CREPI = (214, 196, 160)
def ombre_portee(*a, **k): pass                                                 # ombres au sol : calculées pour toute la carte (ombres_village)
def ombre_sol(*a, **k): pass
def ombre_arbre(*a, **k): pass
def a_vide(f, *a):
    """l'ancien dessin, dans une géométrie jetée : mêmes tirages au hasard"""
    global objets
    vrai = objets; objets = Geo()
    try: return f(objets, *a)
    finally: objets = vrai

# ================================================================ arbres : troncs ramifiés, bouquets photographiés, jacarandas
arbre_v1 = arbre; JACARANDAS = []; JAC_MAX = 9; VERTS3 = [(240, 246, 214), (222, 238, 200), (252, 250, 208), (232, 242, 204)]
def arbre_v(g, x, y, z, s, R, genre):
    """genre : (hauteur du tronc, rayon et demi-hauteur du houppier, bouquets, cases)"""
    H, rr, hh, nb, noms, fourche = {'rond': (2.7, 2.6, 2.0, 16, ('touffe_a', 'touffe_b'), .8), 'large': (3.0, 3.5, 1.7, 20, ('touffe_a', 'touffe_c'), .62), 'haut': (4.6, 1.9, 2.7, 15, ('touffe_b', 'touffe_c'), .85), 'jeune': (1.6, 1.4, 1.3, 9, ('touffe_a', 'touffe_b'), .9), 'lisiere': (2.6, 2.7, 2.3, 9, ('touffe_a', 'touffe_b', 'touffe_c'), 1),
                                     'geant': (8.2, 4.2, 2.2, 24, ('jacaranda', 'touffe_c', 'touffe_a'), .70), 'jacaranda': (3.9, 4.3, 2.3, 30, ('jacaranda', 'jacaranda', 'jacaranda2'), .5)}[genre]
    jac = genre == 'jacaranda'; H *= s * R.uniform(.88, 1.12); rr *= s * R.uniform(.92, 1.08); hh *= s; cy = y + H + hh * .62; anc = g.lod; a0 = R.uniform(0, 6.28); nom = R.choice(noms); col = (248, 246, 250) if jac else R.choice(VERTS3) if not RUINES else R.choice([(255, 176, 110), (236, 170, 118), (214, 180, 130)]); br = (150, 134, 116) if jac else R.choice([(126, 110, 92), (142, 126, 106), (112, 96, 80)])
    pen = np.array([R.uniform(-.3, .3), 0, R.uniform(-.3, .3)]) * s; base = np.array([x, y - .25, z]); f = base + (np.array([0, H * fourche, 0]) + pen); r0 = (.34 if jac else .40 if genre == 'geant' else .22) * s * (1.25 if genre == 'large' else 1)
    if genre != 'lisiere':
        g.lod = 1; gros = genre in ('jacaranda', 'geant', 'large'); tige(g, base, f, r0, r0 * .68, 7 if gros else 6, 'ecorce', br); gros and tige(g, base, base + (f - base) * min(.3, 1.1 / H), r0 * 1.75, r0 * .93, 7, 'ecorce', br); nbr = 6 if jac else 5 if genre == 'geant' else 4 if genre in ('large', 'rond') else 3
        for k in range(nbr):
            a = a0 + k * 6.283 / nbr + R.uniform(-.35, .35); q = R.uniform(.45, .72); b = np.array([x + math.cos(a) * rr * q, cy + R.uniform(-.25, .45) * hh, z + math.sin(a) * rr * q]); m = f * .45 + b * .55 + np.array([0, -.10 * H, 0]) + np.array([math.cos(a), 0, math.sin(a)]) * rr * .06
            if jac or genre in ('large', 'geant'): tige(g, f, m, r0 * .52, r0 * .32, 5 if jac else 3, 'ecorce', br); tige(g, m, b, r0 * .32, r0 * .12, 4 if jac else 3, 'ecorce', br)
            else: tige(g, f, b, r0 * .50, r0 * .12, 3, 'ecorce', br)
        lobes = [(R.uniform(0, 6.28), R.uniform(.10, .30)) for _ in range(3)]
        for k in range(nb):
            e = 1 - 2 * (k + .5) / nb; e = e * .86 + .16; a = a0 + k * 2.39996; q = math.sqrt(max(0, 1 - e * e)); d_ = np.array([math.cos(a) * q, e, math.sin(a) * q]); f_ = 1 + sum(h * math.cos((j + 2) * a + p) for j, (p, h) in enumerate(lobes)) * .5; c = np.array([x + d_[0] * rr * .66 * f_, cy + d_[1] * hh * .66, z + d_[2] * rr * .66 * f_]) + pen
            lum = R.uniform(.88, 1.10) * (1 if not RUINES else .8) * ((.84 if jac else .60 if KIV else .70) + (.34 if jac else .46) * max(0, float(d_ @ SOLEIL)) + .12 * e); t = R.uniform(.92, 1.18) * (.72 if jac else 1); bouquet(g, c, (rr * t, hh * t * (1.35 if jac else 1.15)), nom if R.random() < .8 else R.choice(noms), d_ * (1, .55, 1) + (R.uniform(-.3, .3), 0, R.uniform(-.3, .3)), lum, col, R.uniform(-.6, .6))
        loins = (2,)
    else:                                                                       # ceinture de forêt : vue de derrière la haie, le même arbre simple à toute distance
        g.lod = 0; tige(g, base, f, r0, r0 * .7, 4, 'ecorce', br); loins = (0,)
        for k in range(4): a = a0 + k * 1.571; d_ = np.array([math.cos(a), R.uniform(-.2, .5), math.sin(a)]); bouquet(g, np.array([x, cy, z]) + d_ * (rr * .42, hh * .4, rr * .42), (rr * 1.45, hh * 1.5), R.choice(noms), d_, .66 + .40 * max(0, float(d_ @ SOLEIL)), col, R.uniform(-.5, .5))
    for g.lod in loins:
        if genre != 'lisiere': tige(g, base, f + (0, H * .2, 0), r0 * .95, r0 * .5, 3, 'ecorce', br)
        for k in range(2 if genre == 'lisiere' else 3): a = a0 + .5 + k * (1.571 if genre == 'lisiere' else 1.047); bouquet(g, (x + pen[0], cy, z + pen[2]), (rr * 2.05, hh * 2.15), nom, (math.cos(a), 0, math.sin(a)), .90, col)
        if genre != 'lisiere': bouquet(g, (x + pen[0], cy + .15 * hh, z + pen[2]), (rr * 1.9, rr * 1.9), nom, (.05, 1, .05), 1.0, col)
    g.lod = anc
def arbre(g, x, z, y, s, espece):
    if g is not objets: return arbre_v1(g, x, z, y, s, espece)
    if espece == 'buisson': return arbre_v1(g, x, z, y, s, espece)
    r = a_vide(arbre_v1, x, z, y, s, espece); R = random.Random(int(abs(x) * 971 + abs(z) * 7919)); d = max(abs(x), abs(z)); s_ = min(1.45, s)
    isole = s > 1.65 and espece == 'feuillu'; jac = (isole or espece == 'manguier' and d < 105 and len(JACARANDAS) < JAC_MAX and all(math.hypot(x - a, z - b) > 38 for a, b in JACARANDAS) and bord_route(x, z) > 1.5) and ZONE in ('kivunda', 'sud_kivu') and not RUINES
    if jac: JACARANDAS.append((x, z)); arbre_v(g, x, y, z, 1.75 if isole else 1.15, R, 'jacaranda'); return r
    if espece == 'palmier' and d < DEMI - 18: (palmier2 if R.random() < .4 else bananier2)(g, x, y, z, s_, R); return r
    if d > DEMI - 22: arbre_v(g, x, y, z, s_ * R.uniform(.95, 1.35) * (1.35 if MAB else 1), R, 'lisiere'); return r
    if MAB and espece != 'palmier' and s > .8 and R.random() < (.42 if not RUINES else .25): arbre_v(g, x, y, z, min(1.25, s_), R, 'geant'); return r   # forêt de Mabila : fûts de 8 à 10 m
    arbre_v(g, x, y, z, s_, R, 'haut' if espece == 'eucalyptus' or R.random() < .16 else 'large' if espece in ('manguier', 'acacia') else 'jeune' if s < 1.0 and R.random() < .6 else 'rond'); return r
_plante5v = plante5
def plante5(m, x, z, yaw=None, s=1.0, t=None, teinte=(1, 1, 1), ombre=True, tout=True):
    """les arbres ajoutés près des maisons prennent les nouveaux modèles ; les plantes basses gardent les leurs, avec les nouvelles textures"""
    if m in HERBES_LEGERES and isinstance(objets, Geo) and objets is VRAI_OBJETS:   # petites herbes : deux ou trois plans photographiés au lieu de vingt triangles (1 Mo de moins)
        r = a_vide(lambda g: _plante5v(m, x, z, yaw, s, t, teinte, ombre, tout)); R = random.Random(int(abs(x) * 971 + abs(z) * 7919)); nom, h, w, n = HERBES_LEGERES[m]
        for k in range(n): touffe2(objets, x + R.uniform(-.28, .28), z + R.uniform(-.28, .28), h * s * R.uniform(.8, 1.2), w * s, nom, R, 3)
        return r
    if not m.startswith('arbre_') or not isinstance(objets, Geo) or objets is not VRAI_OBJETS: return _plante5v(m, x, z, yaw, s, t, teinte, ombre, tout)
    global_ = a_vide(lambda g: _plante5v(m, x, z, yaw, s, t, teinte, ombre, tout)); R = random.Random(int(abs(x) * 971 + abs(z) * 7919)); arbre_v(objets, x, sol(x, z), z, min(1.3, s), R, {'arbre_large': 'large', 'arbre_eleve': 'haut', 'arbre_jeune': 'jeune', 'arbre_plante': 'jeune'}.get(m, 'rond')); return global_
VRAI_OBJETS = objets; HERBES_LEGERES = {'herbe_courte': ('herbe', .26, .60, 1), 'herbe_jaune': ('seche', .36, .60, 1), 'herbe_ecrasee': ('seche', .20, .80, 1), 'herbe_touffe': ('herbe', .42, .62, 2), 'herbe_seche': ('seche', .42, .60, 2)}

# ================================================================ église : pierre claire, vitraux en ogive, croix, toit de tôle rouillée
_mat_de = mat_de
def mat_de(col): return 'tole_rouille' if col == (150, 60, 45) else _mat_de(col)
def ogive(g, F, u, y0, y1, l, vit=(70, 96, 140), cadre=(206, 194, 168)):
    """fenêtre en arc : cadre de pierre en relief, vitrail à croisillons"""
    def forme(m): ys = y1 - l / 2; return [(u - l / 2 - m, y0 - m), (u + l / 2 + m, y0 - m), (u + l / 2 + m, ys)] + [(u + math.cos(t) * (l / 2 + m), ys + math.sin(t) * (l / 2 + m) * 1.35) for t in (.52, 1.05, 1.571, 2.09, 2.62)] + [(u - l / 2 - m, ys)]
    anc = g.lod
    for g.lod, k in ((1, 1), (2, 2.6)):
        for m, e, c, mt in ((.16, .05, cadre, 'enduit'), (0, .08, vit, None)):
            f = [F(a, b, e * k) for a, b in forme(m)]
            for i in range(1, len(f) - 1): g.tri(f[0], f[i], f[i + 1], c, mat=mt)
    g.lod = 3
    for a in (-l / 6, l / 6): g.quad(*rect4(F, u + a - .025, u + a + .025, y0, y1 - .1, .10), (52, 50, 50), mat=None)
    for q in np.arange(y0 + .6, y1 - .3, .6): g.quad(*rect4(F, u - l / 2, u + l / 2, q, q + .05, .10), (52, 50, 50), mat=None)
    g.lod = 1; bloc(g, F, u - l / 2 - .24, u + l / 2 + .24, y0 - .30, y0 - .16, 0, .20, cadre); g.lod = anc
batiment_v1 = batiment_ville
def chaud(g, n0, k=(1.05, .95, .93)):
    """crépi de l'église : ocre clair comme sur l'image, au lieu du jaune pâle"""
    m = MAT_ID['enduit']
    for i in range(n0, len(g.t)):
        p, c, mid, uv = g.t[i]
        if mid % LOD_BASE == m: g.t[i] = (p, 0xff000000 | min(255, int((c >> 16 & 255) * k[2])) << 16 | min(255, int((c >> 8 & 255) * k[1])) << 8 | min(255, int((c & 255) * k[0])), mid, uv)
def batiment_ville(g, o, y0):
    m = o['model'].split('/')[1]
    if g is not objets or o.get('feu') or m not in ('eglise_interieur', 'ecole_primaire', 'chateau_eau'): return batiment_v1(g, o, y0)
    w, d = o.get('emprise', [12.0, 10.0]); w *= .92; d *= .92; P = repere(o['x'] - CX, o['z'] - CZ, o.get('yaw', 0.0), y0); DEFAUT[0] = 'enduit'
    if m == 'ecole_primaire': r = a_vide(batiment_v1, o, y0); ecole2(g, P, w, d); return r
    if m == 'chateau_eau': r = a_vide(batiment_v1, o, y0); chateau2(g, P); return r
    n0 = len(g.t); r = batiment_v1(g, o, y0); chaud(g, n0); FF = faces(P, w, d); pierre_ = (206, 194, 168); tz = d / 2 + 2.0
    for F, W in (FF[1], FF[3]):
        for k in range(4): ogive(g, F, -d / 2 + d * (k + 1) / 5 if F is FF[1][0] else d / 2 - d * (k + 1) / 5, 2.4, 6.3, 1.3)
    Ft = lambda u, y, e: P(u, y, tz + 2.2 + e); g.lod = 1
    for s in (-1, 1):                                                           # portail en arc, chaînes d'angle du clocher
        bloc(g, Ft, *sorted((s * 1.28, s * 1.62)), 0, 3.2, 0, .28, pierre_)
        for y in np.arange(.5, 14.2, .9): [bloc(g, F_, *sorted((s * 2.24, s * (1.62 if int(y / .9) % 2 else 1.80))), y, y + .82, 0, .06, pierre_, dessous=False) for F_ in (Ft,)]
    N_ = 7
    for k in range(N_):
        t0, t1 = math.pi * k / N_, math.pi * (k + 1) / N_; a, b = [(math.cos(t) * 1.28, 3.2 + math.sin(t) * 1.25) for t in (t0, t1)]; A_, B_ = [(math.cos(t) * 1.62, 3.2 + math.sin(t) * 1.60) for t in (t0, t1)]
        g.quad(Ft(A_[0], A_[1], .28), Ft(B_[0], B_[1], .28), Ft(b[0], b[1], .28), Ft(a[0], a[1], .28), pierre_, mat='enduit'); g.quad(Ft(B_[0], B_[1], .28), Ft(A_[0], A_[1], .28), Ft(A_[0], A_[1], 0), Ft(B_[0], B_[1], 0), pierre_, mat='enduit'); g.tri(Ft(0, 3.2, .16), Ft(a[0], a[1], .16), Ft(b[0], b[1], .16), (118, 74, 48), mat='bois')
    for u0, u1, y0_, y1_ in ((-.13, .13, 5.4, 8.6), (-.85, .85, 7.2, 7.46)): bloc(g, Ft, u0, u1, y0_, y1_, 0, .14, (92, 70, 54))          # grande croix de façade
    uv = uvc('panneaux', 'eglise'); carre(g, rect4(FF[0][0], 3.0, 6.4, 1.5, 2.14, .16), 'panneaux', uv); g.lod = 0
    for e in np.linspace(-d / 2, d / 2, 9)[1:-1]: pass
    g.lod = 0; return r
def ecole2(g, P, w, d):
    """école à deux niveaux : soubassement bleu, piliers, galerie à l'étage, grandes fenêtres à barreaux, enseigne peinte, toit de tôle"""
    R = random.Random(5); F, W = faces(P, w, d)[0]; creme, bleu, bet = (236, 222, 184), (88, 122, 168), (196, 188, 170); ht, n = 6.6, 9; p = W / n; gal = 1.45
    for k, (Fk, Wk) in enumerate(faces(P, w, d)):
        m = max(2, int(round(Wk / 3.6)))
        for y0, y1, c in ((-1.5, 1.0, bleu), (1.0, 3.3, creme), (3.3, ht, creme)):
            for q in range(m): a, b = -Wk / 2 + Wk * q / m, -Wk / 2 + Wk * (q + 1) / m; carre(g, rect4(Fk, a, b, y0, y1, 0), 'enduit', (a / 3.6, -y1 / 3.6, b / 3.6, -y0 / 3.6), c)
        g.lod = 1; bloc(g, Fk, -Wk / 2 - .04, Wk / 2 + .04, 1.0, 1.08, 0, .05, (70, 98, 140), bouts=False); bloc(g, Fk, -Wk / 2, Wk / 2, 3.05, 3.3, 0, .06, bet, bouts=False); g.lod = 0
        for e in range(2):
            y = 3.3 * e
            for q in range(n if k in (0, 2) else 3):
                u = -Wk / 2 + (q + .5) * Wk / (n if k in (0, 2) else 3); porte = k == 0 and (q == 4 if e == 0 else q % 4 == 1) or k == 0 and e == 0 and q in (1, 7)
                if k in (1, 3) and q != 1: continue
                if porte: porte_fen(g, Fk, 'p_bois' if q == 4 or e else 'p_fer', u - .55, u + .55, y + .02, y + 2.2)
                else: porte_fen(g, Fk, 'f_barreaux', u - .78, u + .78, y + 1.15, y + 2.45)
    # galerie : dalle, garde-corps plein, poteaux de l'étage, consoles (rien ne touche le sol : on passe comme avant)
    bloc(g, F, -W / 2 - .1, W / 2 + .1, 3.08, 3.32, 0, gal, bet); m = 12
    for q in range(m): a, b = -W / 2 + W * q / m, -W / 2 + W * (q + 1) / m; [carre(g, rect4(F, a, b, y0, y1, gal), 'enduit', (a / 3.6, -y1 / 3.6, b / 3.6, -y0 / 3.6), c) for y0, y1, c in ((3.32, 3.62, bleu), (3.62, 4.25, creme))]; carre(g, [F(b, 3.32, gal - .12), F(a, 3.32, gal - .12), F(a, 4.25, gal - .12), F(b, 4.25, gal - .12)], 'enduit', (0, 0, .7, .26), creme)
    bloc(g, F, -W / 2 - .05, W / 2 + .05, 4.25, 4.36, gal - .18, gal + .05, bet)
    for q in range(n + 1):
        u = -W / 2 + q * p + (.14 if q == 0 else -.14 if q == n else 0); bloc(g, F, u - .13, u + .13, 4.3, ht + .02, gal - .24, gal + .02, bet, dessous=False); g.quad(F(u + .13, 4.3, gal - .24), F(u - .13, 4.3, gal - .24), F(u - .13, ht, gal - .24), F(u + .13, ht, gal - .24), bet, mat='enduit')
        g.lod = 1; bloc(g, F, u - .13, u + .13, 0, 3.08, 0, .14, bet, dessous=False); [g.tri(F(u + s * .1, 3.08, .1), F(u + s * .1, 3.08, 1.1), F(u + s * .1, 2.3, .1), bet, True, mat='enduit') for s in (-1, 1)]; g.quad(F(u - .1, 2.3, .1), F(u + .1, 2.3, .1), F(u + .1, 3.08, 1.1), F(u - .1, 3.08, 1.1), bet, True, mat='enduit'); g.lod = 0
    x0, y0, x1, y1 = uvc('panneaux', 'ecole'); bloc(g, F, -4.6, 4.6, 3.42, 5.14, gal + .03, gal + .13, (120, 116, 108)); [carre(g, rect4(F, -4.55 + 9.1 * k / 4, -4.55 + 9.1 * (k + 1) / 4, 3.46, 5.10, gal + .15), 'panneaux', (x0 + (x1 - x0) * k / 4, y0, x0 + (x1 - x0) * (k + 1) / 4, y1), (255, 255, 255)) for k in range(4)]
    bloc(g, F, -1.3, 1.3, 0, .18, 0, .9, bet)
    toit2(g, P, w, d + 1.2, ht, 1.7, 'tole_rouille', .95, ('enduit', creme, 3.6))
    # mât et drapeau de la cour, contre la façade
    h_ = P(W / 2 - 1.2, 0, d / 2 + 2.2); tige(g, h_, (h_[0], h_[1] + 7.6, h_[2]), .05, .035, 5, None, (206, 204, 198)); u = uvc('panneaux', 'drapeau')
    for k in range(3): c = [math.sin(t * 5) * .12 for t in (k / 3, (k + 1) / 3)]; carre(g, [(h_[0] + c[0], h_[1] + 6.2 - .04 * k, h_[2] + .55 * k), (h_[0] + c[1], h_[1] + 6.16 - .04 * k, h_[2] + .55 * (k + 1)), (h_[0] + c[1], h_[1] + 7.36 - .04 * k, h_[2] + .55 * (k + 1)), (h_[0] + c[0], h_[1] + 7.4 - .04 * k, h_[2] + .55 * k)], 'panneaux', (u[0] + (u[2] - u[0]) * k / 3, u[1], u[0] + (u[2] - u[0]) * (k + 1) / 3, u[3]), (255, 255, 255), True)
def chateau2(g, P):
    """château d'eau : quatre pieds d'acier en treillis, cuve cylindrique bleutée à chapeau conique, coursive et échelle"""
    ac, cu, H, rb = (112, 104, 98), (150, 164, 176), 10.4, 2.9; coin = lambda sx, sz, t: P(sx * (2.0 - .35 * t), H * t, sz * (2.0 - .35 * t))
    for sx in (-1, 1):
        for sz in (-1, 1): tige(g, P(sx * 2.0, -1.4, sz * 2.0), coin(sx, sz, 1), .13, .10, 5, None, ac); pav(g, P, sx * 2 - .4, sx * 2 + .4, -1.4, .35, sz * 2 - .4, sz * 2 + .4, 'enduit', None, (182, 174, 160), rep=3.6)
    C4 = [(-1, 1), (1, 1), (1, -1), (-1, -1)]
    for k in range(4):
        a, b = C4[k], C4[(k + 1) % 4]
        for i in range(3):
            t0, t1 = i / 3, (i + 1) / 3; tige(g, coin(*a, t1), coin(*b, t1), .055, .055, 4, None, ac); tige(g, coin(*a, t0), coin(*b, t1), .035, .035, 3, None, ac); tige(g, coin(*b, t0), coin(*a, t1), .035, .035, 3, None, ac)
    n = 14; pt = lambda k, r, y: P(math.cos(k * 2 * math.pi / n) * r, y, math.sin(k * 2 * math.pi / n) * r); u = lambda k: k / n * 5
    for k in range(n):
        for y0, y1 in ((H + .2, H + 1.8), (H + 1.8, H + 3.5)): carre(g, [pt(k + 1, rb, y0), pt(k, rb, y0), pt(k, rb, y1), pt(k + 1, rb, y1)], 'enduit', (u(k), -y1 / 3.6, u(k + 1), -y0 / 3.6), cu)
        g.tri(pt(k + 1, rb + .15, H + 3.5), pt(k, rb + .15, H + 3.5), P(0, H + 4.4, 0), (132, 122, 114), mat='enduit'); g.tri(pt(k, rb, H + .2), pt(k + 1, rb, H + .2), P(0, H - .25, 0), (108, 112, 116), mat='enduit')
        g.quad(pt(k + 1, rb, H + .1), pt(k, rb, H + .1), pt(k, rb + .6, H + .1), pt(k + 1, rb + .6, H + .1), ac, True, mat=None); g.lod = 1
        tige(g, pt(k, rb + .55, H + .1), pt(k, rb + .55, H + 1.0), .02, .02, 3, None, ac); tige(g, pt(k, rb + .55, H + 1.0), pt(k + 1, rb + .55, H + 1.0), .025, .025, 3, None, ac)
        for y in (H + .6, H + 1.8, H + 3.2): g.quad(pt(k + 1, rb + .04, y), pt(k, rb + .04, y), pt(k, rb + .04, y + .09), pt(k + 1, rb + .04, y + .09), (120, 132, 142), mat=None)
        g.lod = 0
    tige(g, P(0, -.2, 0), P(0, H, 0), .11, .11, 5, None, (120, 118, 116)); g.lod = 1
    for s in (-1, 1): tige(g, P(2.12, 0, s * .22), P(1.85, H + 1.0, s * .22), .025, .025, 3, None, ac)
    for k in range(18): y = .4 + .58 * k; pav(g, P, 2.10 - .26 * y / H - .02, 2.10 - .26 * y / H + .02, y, y + .035, -.22, .22, None, None, ac, 'dgh', 1) if False else g.quad(P(2.12 - .26 * y / H, y, .22), P(2.12 - .26 * y / H, y, -.22), P(2.12 - .26 * y / H, y + .04, -.22), P(2.12 - .26 * y / H, y + .04, .22), ac, True, mat=None)
    g.lod = 0

if not KIV and not RUINES:
    _maison_v2 = maison; MURS_V = {'mabila': ((226, 204, 164), .55), 'pinga': ((208, 160, 118), .30), 'sud_kivu': ((236, 214, 176), .30), 'camps': ((214, 186, 146), .2), 'fuite': ((220, 196, 156), .4)}[ZONE]
    def maison(g, o, y0):
        """murs moins sombres : crépi de terre claire comme sur les images"""
        n0 = len(g.t); r = _maison_v2(g, o, y0)
        if g is objets:
            cib, k = MURS_V; ms = {MAT_ID[n] for n in ('enduit', 'pise') if n in MAT_ID}; mb = MAT_ID['bois']
            for i in range(n0, len(g.t)):
                p, c, mid, uv = g.t[i]; m = mid % LOD_BASE; q = np.array([c & 255, c >> 8 & 255, c >> 16 & 255], float)
                if m in ms: l = q.mean() / 150; q = q * (1 - k) + np.array(cib) * (.55 + .45 * min(1.25, l)) * k
                elif m == mb: q = q * .75 + np.array((178, 140, 104)) * .42
                else: continue
                q = np.clip(q, 0, 255).astype(int); g.t[i] = (p, 0xff000000 | int(q[2]) << 16 | int(q[1]) << 8 | int(q[0]), mid, uv)
        return r
# ================================================================ marché : tables de bois chargées, bâches tendues sur des perches
etal_v1 = etal
def etal(g, o, y0):
    if g is not objets: return etal_v1(g, o, y0)
    a_vide(etal_v1, o, y0); R = random.Random(int(abs(o['x']) * 97 + abs(o['z']) * 13)); P = repere(o['x'] - CX, o['z'] - CZ, o.get('yaw', 0.0), y0); anc = g.lod; g.lod = 0
    pav(g, P, -1.45, 1.45, .74, .84, -.68, .68, 'divers', ('divers', 'planches'), faces='avdghb')
    # bâche : creux au milieu, bords qui retombent ; vue des deux côtés
    b = R.choices(['bache_bleue', 'bache_blanche', 'bache_beige'], [5, 4, 3])[0]; x0, y0_, x1, y1_ = uvc('panneaux', b, 1.5); nx, nz = 3, 3; X, Z = 1.95, 1.55; pente = R.uniform(-.10, .10); hb = R.uniform(2.35, 2.6)
    def q3(i, j): u, v = -1 + 2 * i / nx, -1 + 2 * j / nz; return P(u * X, hb + .28 * (1 - abs(v) * 1.35) - .16 * (1 - u * u) * (1 - v * v * .3) + pente * u - (.10 if abs(v) == 1 else 0) + (.12 if abs(u) == 1 and abs(v) == 1 else 0), v * Z)
    for i in range(nx):
        for j in range(nz): carre(g, [q3(i, j + 1), q3(i + 1, j + 1), q3(i + 1, j), q3(i, j)], 'panneaux', (x0 + (x1 - x0) * i / nx, y0_ + (y1_ - y0_) * j / nz, x0 + (x1 - x0) * (i + 1) / nx, y0_ + (y1_ - y0_) * (j + 1) / nz), (255, 255, 255), True)
    for sx in (-1, 1):
        for sz in (-1, 1): c = q3(nx if sx > 0 else 0, nz if sz > 0 else 0); tige(g, P(sx * (X - .12), -.2, sz * (Z - .1)), (c[0], c[1] + .1, c[2]), .05, .04, 4, 'ecorce', (150, 122, 92))
    g.lod = 1
    for x in (-1.32, 1.32):
        for z in (-.56, .56): pav(g, P, x - .055, x + .055, -.2, .74, z - .055, z + .055, 'divers', ('divers', 'poteau'), faces='avdg')
    for z in (-.56, .56): pav(g, P, -1.32, 1.32, .30, .38, z - .03, z + .03, 'divers', ('divers', 'poteau'), faces='avh')
    if R.random() < .6: k = R.randrange(4); u0, v0, u1, v1 = uvc('panneaux', 'pagnes'); v0, v1 = v0 + (v1 - v0) * k / 4, v0 + (v1 - v0) * (k + 1) / 4; carre(g, [P(-1.44, .26, .70), P(1.44, .26, .70), P(1.44, .80, .70), P(-1.44, .80, .70)], 'panneaux', (u0, v0, u1, v1), (255, 255, 255), True)
    fr = R.sample(['fruits_1', 'fruits_2', 'fruits_3', 'fruits_1', 'fruits_2'], 3)
    for k in range(3):
        a, e = -1.38 + k * .94, 3; b_ = a + .86; pav(g, P, a, b_, .84, .97, -.58, .58, 'divers', ('divers', 'caisse'), faces='avdg'); u0, v0, u1, v1 = uvc('divers', fr[k]); hz = lambda i, j: .95 + .22 * (math.sin(math.pi * i / e) * math.sin(math.pi * j / e)) ** .7 if 0 < i < e and 0 < j < e else .95
        for i in range(e):
            for j in range(e): XX = lambda q: a + (b_ - a) * q / e; ZZ = lambda q: .58 - 1.16 * q / e; carre(g, [P(XX(i), hz(i, j), ZZ(j)), P(XX(i + 1), hz(i + 1, j), ZZ(j)), P(XX(i + 1), hz(i + 1, j + 1), ZZ(j + 1)), P(XX(i), hz(i, j + 1), ZZ(j + 1))], 'divers', (u0 + (u1 - u0) * i / e, v0 + (v1 - v0) * j / e, u0 + (u1 - u0) * (i + 1) / e, v0 + (v1 - v0) * (j + 1) / e), (255, 252, 246))
    for k in range(R.randint(1, 3)):                                            # cageots et paniers par terre
        x, z = R.uniform(-1.3, 1.3), R.choice((-1, 1)) * R.uniform(.95, 1.25); n_ = R.choice(['caisse', 'cageot', 'caisse']); s = R.uniform(.24, .32); pav(g, P, x - s, x + s, 0, .30, z - .2, z + .2, 'divers', ('divers', n_), faces='avdg'); u = uvc('divers', R.choice(fr)); carre(g, [P(x - s, .27, z + .2), P(x + s, .27, z + .2), P(x + s, .29, z - .2), P(x - s, .29, z - .2)], 'divers', (u[0], u[1], (u[0] + u[2]) / 2, u[3]))
    g.lod = anc

# ================================================================ clôtures : poteaux de branches et lisses de bois brut
def cloture_bois(g, x0, z0, x1, z1, R):
    L = math.hypot(x1 - x0, z1 - z0); n = max(1, int(round(L / 1.75))); anc = g.lod; pt = lambda t: (x0 + (x1 - x0) * t, z0 + (z1 - z0) * t); c = (206, 182, 150); hs = []
    for k in range(n + 1): x, z = pt(k / n); y = sol(x, z); h = R.uniform(1.10, 1.32); inc = R.uniform(-.06, .06), R.uniform(-.06, .06); g.lod = 0; tige(g, (x, y - .3, z), (x + inc[0], y + h, z + inc[1]), .075, .06, 4, 'ecorce', tuple(int(v * R.uniform(.85, 1.1)) for v in c)); hs.append((x, y, z))
    for k in range(n):
        for h in (.42, .92):
            a, b = hs[k], hs[k + 1]; d0, d1 = R.uniform(-.07, .07), R.uniform(-.07, .07); e = .16 / math.dist(a, b); A_ = np.array((a[0], a[1] + h + d0, a[2])); B_ = np.array((b[0], b[1] + h + d1, b[2])); D = (B_ - A_) * e; g.lod = 0; tige(g, A_ - D, B_ + D, .05, .042, 3, 'ecorce', tuple(int(v * R.uniform(.85, 1.1)) for v in c))
    g.lod = anc

# (la suite, après la définition de cloture() : finir_village, appelée depuis construire_monde.py)
def cloture_neuve():
    """remplace cloture() dès qu'elle est définie, mêmes tirages"""
    global cloture, _cloture_v1
    _cloture_v1 = cloture
    def cloture(g, x0, z0, x1, z1):
        if g is not objets: return _cloture_v1(g, x0, z0, x1, z1)
        a_vide(_cloture_v1, x0, z0, x1, z1); cloture_bois(g, x0, z0, x1, z1, random.Random(int(abs(x0) * 31 + abs(z1) * 17)))
    globals()['cloture'] = cloture

# ================================================================ bords de rue : clôtures de branches, herbes hautes au pied, touffes dans les prés (aucune collision : comme les clôtures d'avant)
TOUFFES_V = {'mabila': 15000, 'mabila_ruines': 9000, 'pinga': 13500, 'sud_kivu': 12500, 'camps': 11000, 'fuite': 11000}
def tapis(x, z, h, w, nom, R, lod):
    """herbe basse et large, le pied dans la couleur du pré : elle se fond dans le sol"""
    uv = {'herbe': (2, 134, 64, 190.5), 'seche': (2, 196, 64, 254.5), 'haute': (64, 134, 128, 254.5)}[nom]; uv = [v / 256 for v in uv]; anc = objets.lod; objets.lod = lod; a = R.uniform(0, 3.14); e = eclaire((250, 252, 214), np.array([0, 1.0, 0])); cc = [abgr(tuple(min(255, int(v * f)) for v in e)) for f in (.98, .98, 1.18, 1.18)]
    for k in range(2):
        b = a + k * R.uniform(1.2, 1.9); dx, dz = math.cos(b) * w / 2, math.sin(b) * w / 2; p, q = (x - dx, z - dz), (x + dx, z + dz); y0, y1 = sol(*p) - .05, sol(*q) - .05; objets.carte([(p[0], y0, p[1]), (q[0], y1, q[1]), (q[0], y1 + h, q[1]), (p[0], y0 + h, p[1])], cc, 'plantes', ((uv[0], uv[3]), (uv[2], uv[3]), (uv[2], uv[1]), (uv[0], uv[1])))
    objets.lod = anc
def semer(x, z, R, secs):
    n = R.randint(4, 11); foret = max(abs(x), abs(z)) > 70; sorte = R.random(); fait = 0
    for k in range(n):
        a, b = x + R.gauss(0, 1.7) * (k > 0), z + R.gauss(0, 1.7) * (k > 0)
        if k and not permis(a, b, .25, False): continue
        g = R.random(); fait += 1; h = R.uniform(.24, .58) * (1.2 if k == 0 else .9)
        if secs: tapis(a, b, h, R.uniform(.7, 1.4), 'seche' if g < .7 else 'herbe', R, 3)
        elif sorte < (.30 if MAB else .10) and k < 3: touffe2(objets, a, b, R.uniform(.40, .75), R.uniform(.8, 1.3), 'fougere', R, 1 if k == 0 else 3, planche='arbres')
        elif sorte > .93 and k < 4: touffe2(objets, a, b, R.uniform(.35, .5), R.uniform(.9, 1.4), 'fleurs', R, 3, planche='arbres')
        else: tapis(a, b, h * (1 if g < .8 else 1.35), R.uniform(.8, 1.6), 'herbe' if g < .80 else 'haute' if g < .90 else 'seche', R, 1 if g < .12 else 3)
    if (MAB or foret) and not secs and R.random() < (.10 if MAB else .04):      # sous-bois
        s = R.uniform(.9, 1.8); objets.lod = 0; bouquet(objets, (x, sol(x, z) + s * .34, z), (s * 1.5, s), 'haie', (R.uniform(-1, 1), .45, R.uniform(-1, 1)), R.uniform(.72, .92), (236, 244, 214)); objets.lod = 1
    return fait
vegetaliser_v1 = vegetaliser
def vegetaliser():
    vegetaliser_v1(); R = random.Random(41); nc = nt = 0; dens = {'camps': .3, 'mabila_ruines': .5, 'fuite': .4}.get(NOM_SORTIE, 1); secs = NOM_SORTIE in ('camps', 'mabila_ruines')
    for ir, r in enumerate(ROUTES_I):
        for sg in (-1, 1):
            tot = r['l'][3][-1]; e = r['larg'] / 2 + 1.5; suite = []; troncons = []; maxi = R.uniform(8, 17)
            for t in np.arange(1, tot - 1, 1.7):
                k = int(min(len(r['l'][2]) - 1, np.searchsorted(r['l'][3], t) - 1)); (px, pz), (dx, dz), l_ = r['l'][0][k], r['l'][1][k], r['l'][2][k]; u = t - r['l'][3][k]; x, z = px + dx / l_ * u - dz / l_ * e * sg, pz + dz / l_ * u + dx / l_ * e * sg
                bon = max(abs(x), abs(z)) < 118 and permis(x, z, .55, True) and not any(p[0] in (0, 1, 2) and math.hypot(x - p[1], z - p[2]) < 3.5 for p in points)
                if bon and len(suite) * 1.7 < maxi: suite.append((x, z)); continue
                if len(suite) > 3: troncons.append(suite)
                suite = []; maxi = R.uniform(8, 17)
            for q in troncons:
                if R.random() < 1 - .78 * dens: continue
                L = math.dist(q[0], q[-1])
                cloture_bois(objets, *q[0], *q[-1], R); nc += 1
                for _ in range(int(L * 1.5)):
                    t = R.random(); x = q[0][0] + (q[-1][0] - q[0][0]) * t + R.uniform(-.5, .5); z = q[0][1] + (q[-1][1] - q[0][1]) * t + R.uniform(-.5, .5)
                    g = R.random(); touffe2(objets, x, z, R.uniform(.35, .8), R.uniform(.5, .9), 'haute' if g < .5 else 'herbe', R, 0 if g < .3 else 1) if g < .86 else touffe2(objets, x, z, .4, .8, 'fleurs' if g < .93 else 'fougere', R, 1, planche='arbres')
    for _ in range(26000 if KIV else 60000):
        if nt >= (2600 if KIV else TOUFFES_V[NOM_SORTIE]): break
        x, z = R.uniform(-DEMI + 4, DEMI - 4), R.uniform(-DEMI + 4, DEMI - 4)
        if not KIV:
            if max(abs(x), abs(z)) > 118 and R.random() < .7: continue
            if permis(x, z, .25, False) and terre_en(x, z) < .55:                # une touffe et ses voisines ; fougères et fleurs en forêt et au bord des prés
                nt += semer(x, z, R, secs)
            continue
        if terre_en(x, z) > .5 and (terre_en(x, z) > .8 or R.random() < .7) or not permis(x, z, .25, False): continue
        g = R.random(); touffe2(objets, x, z, R.uniform(.22, .5), R.uniform(.5, 1.0), ('herbe' if g < .7 else 'haute' if g < .88 else 'seche') if not secs else 'seche' if g < .7 else 'herbe', R, 3); nt += 1
    print('bords de rue : %d clôtures, %d touffes' % (nc, nt))

# ================================================================ sols et ombres
OMBRES2 = {}
exec(open(os.path.join(RACINE, 'outils', 'ombres_sol.py')).read())
