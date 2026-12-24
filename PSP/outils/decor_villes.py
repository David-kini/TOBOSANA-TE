"""Rive du lac, Mabila, Mabila en ruines, Pinga et camps au niveau de Kivunda et de Goma (25/12, demande de dev). Exécuté dans construire_monde.py après
   decor_integration.py, qui leur donne déjà les maisons, les plantes et les routes de Kivunda. MAKILA_VILLES=ancien redonne les cartes d'avant.
   Ici : murs, fenêtres, boutiques, cases et tentes peints (outils/textures_villes.py), et les couleurs du sol de chaque lieu.
   Mêmes bâtiments, mêmes places ; les tirages neufs se font sur rnd_w, ceux de l'ancien dessin sont refaits « à vide »."""
_sys.path.insert(0, os.path.join(RACINE, 'outils'))
from textures_goma import CASES
_dv = os.path.join(RACINE, 'decors', 'villes'); _dg = os.path.join(RACINE, 'decors', 'goma'); rnd_w = random.Random(2512); CAMPS = ZONE == 'camps'
_neuf = {'enduit': (os.path.join(_dv, 'crepi.png'), 'teinte', 256, 5.0), 'tole': (os.path.join(_dg, 'tole.png'), 'teinte', 256, 3.4)}
MATERIAUX[:] = [(m[0], *_neuf.get(m[0], m[1:])) for m in MATERIAUX] + [('ouvertures', os.path.join(_dv, 'ouvertures.png'), 'planche', 256, 1.0), ('bache', os.path.join(_dv, 'bache.png'), 'teinte', 256, 4.0) if CAMPS else ('pise', os.path.join(_dv, 'pise.png'), 'teinte', 256, 3.6)]
MAT_ID.clear(); MAT_INFO.clear(); MAT_ID.update({m[0]: i + 1 for i, m in enumerate(MATERIAUX)}); MAT_INFO.update({m[0]: m for m in MATERIAUX}); assert len(MATERIAUX) <= NB_TEX_MAX
for _n in ('feuilles', 'feuilles_sombre'): MAT_ID[_n] = MAT_ID['feuillages']; MAT_INFO[_n] = MAT_INFO['feuillages']   # comme dans decor_integration.py
RUGUEUX = {MAT_ID[n] for n in ('ombre', 'ombre_douce', 'route', 'chemins', 'taches')}
_planche_large = texture_planche                         # celle de decor_facades.py ne lit que les textures carrées
exec(open(os.path.join(RACINE, 'outils', 'decor_facades.py')).read()); texture_planche = _planche_large

# ================================================================ boutiques : rideau de fer, enseigne peinte, étagères de l'auvent
_renfort_ancien = renfort_boutique_v10
def renfort_boutique_v10(g, P, w, d, htop, hb, etage=False, rideau=False, auvent=0.0, enseigne=True):
    if isinstance(g, NullGeo) or g is not objets: return _renfort_ancien(g, P, w, d, htop, hb, etage, rideau, auvent, enseigne)
    _renfort_ancien(g, P, w, d, htop, hb, etage, False, auvent, False)
    if not enseigne: return
    F = faces(P, w, d)[0][0]; noms = ['e_alim', 'e_pharma', 'e_coiffure', 'e_quinc']; n = rnd_w.choice(noms); y0, y1, e = (3.33, 3.86, .10) if etage else (2.74, 3.56, .19)
    if etage: ouverture(g, F, n, -1.1, 1.1, y0, y1, e)      # au-dessus de l'auvent, qui la cacherait vue de la rue
    else:
        l = min(w * .42, 1.75); xs = [0.0] if w < 8 else [-w / 4, w / 4]
        for x, q in zip(xs, rnd_w.sample(noms, len(xs))): ouverture(g, F, q, x - l, x + l, y0, y1, e)

# ================================================================ cases de terre et de paille
TERRE_CRUE = ('maison_01_pise_chaume', 'maison_02_case_ronde', 'case_chaume', 'maison_07_longue_adobe')
def en_terre(f):
    """dans f, le matériau « enduit » est le mur de terre"""
    def h(g, o, y0):
        if CAMPS or o.get('model') not in TERRE_CRUE: return f(g, o, y0)
        a, b = MAT_ID['enduit'], MAT_INFO['enduit']; MAT_ID['enduit'], MAT_INFO['enduit'] = MAT_ID['pise'], MAT_INFO['pise']
        try: return f(g, o, y0)
        finally: MAT_ID['enduit'], MAT_INFO['enduit'] = a, b
    return h
def case_paille(g, P, w, d):
    """case à deux pans : soubassement de pierres, perches, porte et fenêtres, paille en deux couches avec sa frange et son faîtage"""
    R = rnd_w; k = R.uniform(.90, 1.08); mur = tuple(int(v * k) for v in PISE); k = R.uniform(.88, 1.04); paille = tuple(min(255, int(v * k)) for v in CHAUME); perche = (96, 72, 50); h, hf, deb = 2.0, 2.3, .7; anc = g.lod
    boite(g, P, -w / 2 - .08, w / 2 + .08, -1.2, .28, -d / 2 - .08, d / 2 + .08, (116, 106, 94), mat='enduit'); boite(g, P, -w / 2, w / 2, .28, h, -d / 2, d / 2, mur, haut=False, mat='enduit')
    F = faces(P, w, d); ouverture(g, F[0][0], 'p_bois', -.48, .48, 0, 1.72)
    for a in (-w * .32, w * .32): ouverture(g, F[0][0], 'f_volets' if R.random() < .5 else 'f_cassee', a - .34, a + .34, .95, 1.6)
    for q in (1, 3): R.random() < .6 and ouverture(g, F[q][0], 'f_volets', -.32, .32, 1.0, 1.62)
    X, Z = w / 2 + deb, d / 2 + deb; pt = lambda x, t, s, dy=0.0: P(x, h + hf * t + dy, s * Z * (1 - t))      # t : 0 à l'égout, 1 au faîte
    for s in (1, -1):
        def pente(t0, t1, dy0, dy1, c, x=X): g.quad(pt(-s * x, t0, s, dy0), pt(s * x, t0, s, dy0), pt(s * x, t1, s, dy1), pt(-s * x, t1, s, dy1), c, mat='chaume')
        pente(0, .5, 0, .03, tuple(int(v * .90) for v in paille)); pente(.42, 1, .10, .10, paille, X + .06); pente(.40, .42, .0, .10, tuple(int(v * .62) for v in paille), X + .06)
        g.quad(pt(s * X, 0, s), pt(-s * X, 0, s), pt(-s * X, 1, s), pt(s * X, 1, s), (90, 72, 44), mat='chaume')                          # sous-face
        hp = hf * (d / 2) / Z; g.tri(P(s * w / 2, h, s * d / 2), P(s * w / 2, h, -s * d / 2), P(s * w / 2, h + hp, 0), mur, mat='enduit')      # pignon
        g.lod = 1; n = max(4, int(2 * X / .34))
        for i in range(n):                                                                                                             # frange
            a, b = -X + 2 * X * i / n, -X + 2 * X * (i + 1) / n; g.tri(pt(a, 0, s), pt(b, 0, s), pt((a + b) / 2, -.06 - .03 * (i * 7 % 3), s), tuple(int(v * .80) for v in paille), True, mat='chaume')
        for x in (-w / 2, w / 2): boite(g, P, x - .07, x + .07, .1, h + .02, s * d / 2 - .07, s * d / 2 + .07, perche, haut=False, mat='bois')
        g.lod = 3
        for x in (-X + .02, X - .02): poutre(g, P, (x, h - .02, s * Z), (x, h + hf - .02, 0), .05, perche)
        g.lod = anc
    boite(g, P, -X - .08, X + .08, h + hf - .02, h + hf + .20, -.17, .17, tuple(int(v * .70) for v in paille), mat='chaume')

# ================================================================ tentes des déplacés : bâche cousue, entrée, piquets et cordes
def tente(g, P, w, d, col, grande):
    R = rnd_w; h, hf, deb = .9, (1.6 if grande else .95), .12; k = R.uniform(.92, 1.10); col = tuple(min(255, int(v * k)) for v in col); anc = g.lod; X, Z = w / 2 + deb, d / 2 + deb; corde = (188, 176, 146); mur = tuple(int(v * .90) for v in col)
    du, dv = R.random(), R.random(); u = lambda a, b: (a / 4 + du, b / 4 + dv); long_ = math.hypot(hf, Z)
    boite(g, P, -w / 2 - .05, w / 2 + .05, -1.2, .10, -d / 2 - .05, d / 2 + .05, (120, 94, 70), mat=None)                                    # terre tassée sur le bas de la toile
    for s in (1, -1):
        pan(g, [P(-s * w / 2, .1, s * d / 2), P(s * w / 2, .1, s * d / 2), P(s * w / 2, h + .06, s * d / 2), P(-s * w / 2, h + .06, s * d / 2)], [u(0, h), u(w, h), u(w, 0), u(0, 0)], mur, 'bache')
        pan(g, [P(-s * X, h, s * Z), P(s * X, h, s * Z), P(s * X, h + hf, 0), P(-s * X, h + hf, 0)], [u(0, long_), u(2 * X, long_), u(2 * X, 0), u(0, 0)], col, 'bache', True)
        x = s * w / 2; hp = hf * (d / 2) / Z; pan(g, [P(x, .1, s * d / 2), P(x, .1, -s * d / 2), P(x, h, -s * d / 2), P(x, h, s * d / 2)], [u(0, h), u(d, h), u(d, 0), u(0, 0)], mur, 'bache')
        n = np.array(P(s, 0, 0)) - np.array(P(0, 0, 0)); g.tri_uv([np.array(P(x, h, s * d / 2)), np.array(P(x, h, -s * d / 2)), np.array(P(x, h + hp, 0))], [u(0, hp), u(d, hp), u(d / 2, 0)], [_coul(mur, n)] * 3, 'bache')
        if s > 0 or grande:                                                 # entrée : ouverture sombre, un pan de toile relevé
            l, e = min(.62, d * .18), s * .05; y1 = h + hp * .62; g.quad(P(x + e, .1, s * l), P(x + e, .1, -s * l), P(x + e, y1, -s * l * .45), P(x + e, y1, s * l * .45), (34, 30, 28), mat=None)
            pan(g, [P(x + 2 * e, .1, -s * l), P(x + s * .5, .15, -s * l * 1.7), P(x + s * .30, y1 * .9, -s * l * .8), P(x + 2 * e, y1, -s * l * .4)], [u(0, 1.4), u(.7, 1.4), u(.7, 0), u(0, 0)], tuple(min(255, int(v * 1.1)) for v in col), 'bache', True)
        g.lod = 3; nb = 3 if not grande else 5
        for i in range(nb):                                                 # cordes et piquets
            a = -X + 2 * X * i / (nb - 1); bout = (a * 1.05, .06, s * (Z + .75)); poutre(g, P, (a, h + .02, s * Z), bout, .012, corde); boite(g, P, bout[0] - .03, bout[0] + .03, -.2, .16, bout[2] - .03, bout[2] + .03, (92, 68, 46), mat=None)
        for z in (-Z * .55, Z * .5): x_ = R.uniform(-X * .7, X * .7); r_ = R.uniform(.10, .16); y = h + hf * (1 - abs(z) / Z); boite(g, P, x_ - r_, x_ + r_, y, y + .12, z - r_, z + r_, (112, 106, 98), mat=None)     # pierres contre le vent
        g.lod = anc

_maison_avant = maison
def maison(g, o, y0):
    m = o.get('model', '')
    if g is not objets or o.get('ruine'): return _maison_avant(g, o, y0)
    if m in ('case_chaume', 'tente_makila') and not o.get('feu'):
        h = _maison_avant(Geo(), o, y0); w, d = (v * .9 for v in o.get('emprise', [8.0, 7.0])); P = repere(o['x'] - CX, o['z'] - CZ, o.get('yaw', 0.0), y0)
        if m == 'case_chaume': case_paille(g, P, min(w, 6.5), min(d, 5.0))
        else: BACHES = [(84, 116, 142), (206, 200, 180), (112, 122, 88), (172, 164, 144), (136, 108, 84)]; tente(g, P, w, d, BACHES[int(abs(o['x'] * 7 + o['z'] * 13)) % len(BACHES)], w >= 8)
        return h
    return _maison_avant(g, o, y0)
maison = en_terre(maison); maison_ruine = en_terre(maison_ruine)

# ================================================================ couleurs du sol et des feuilles, lieu par lieu
SOLS_VILLES = {   # herbe (verte, jaunie, sombre), terre (moyenne, claire, sombre), teinte de la route
    'sud_kivu': ([118, 118, 66], [156, 142, 92], [92, 100, 56], [186, 152, 108], [208, 180, 134], [150, 118, 82], (.90, 1.03, 1.16)),
    'pinga': ([98, 106, 52], [136, 122, 68], [76, 88, 44], [152, 106, 68], [178, 130, 86], [116, 84, 56], (.90, 1.0, 1.05)),
    'mabila': ([94, 104, 50], [132, 118, 66], [72, 84, 44], [148, 94, 64], [174, 118, 84], [112, 76, 54], (.88, 1.0, 1.05)),
    'mabila_ruines': ([112, 100, 60], [128, 108, 70], [82, 74, 52], [120, 86, 64], [140, 104, 80], [84, 66, 54], (.64, .76, .84))}   # herbe morte, terre et cendre
if NOM_SORTIE in SOLS_VILLES:
    PALETTE_VILLE = SOLS_VILLES[NOM_SORTIE][:6]
    def lum03(x, z): return tuple(min(255, int(v * k)) for v, k in zip(_lum03(x, z), SOLS_VILLES[NOM_SORTIE][6]))
if RUINES:                                                # feuillages roussis par le feu, herbes sèches
    _plante5 = plante5
    def plante5(m, x, z, yaw=None, s=1.0, t=None, teinte=(1, 1, 1), ombre=True, tout=True): return _plante5(m, x, z, yaw, s, t, tuple(a * b for a, b in zip(teinte, (1.05, .74, .62) if m.startswith(('arbre', 'buisson', 'bananier', 'pousse')) else (1.0, .86, .74))), ombre, tout)
def vegetaliser():
    sec = CAMPS or RUINES; bords_et_prairie(.7 if sec else .8, 1500 if sec else 1300, sec=sec); pierres_i(160 if CAMPS else 120)
    print('plantes et pierres ajoutées :', sum(AJOUT_I.values()), AJOUT_I)
