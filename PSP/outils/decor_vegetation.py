"""Pose les plantes du pack 02 (decors/vegetation/<famille>/<famille>.glb, voir outils/blender/vegetation.py) dans une carte.
   Exécuté dans construire_monde.py après decor_essai_maison.py. Deux textures seulement ; le moteur les fait bouger au vent (drapeau 3).
   Objets du plan : {"type": "plante", "modele": "bananier_adulte", "x", "z", "yaw", "s": échelle, "t": luminosité}."""
_dv = os.path.join(RACINE, 'decors', 'vegetation')
MATERIAUX[:] = [m for m in MATERIAUX if m[0] not in ('feuilles', 'feuilles_sombre')] + [(n, os.path.join(_dv, 'textures', n + '.png'), 'vent', (256, 256), 1.0) for n in ('feuillages', 'plantes')]
MAT_ID.clear(); MAT_INFO.clear(); MAT_ID.update({m[0]: i + 1 for i, m in enumerate(MATERIAUX)}); MAT_INFO.update({m[0]: m for m in MATERIAUX}); assert len(MATERIAUX) <= NB_TEX_MAX
def texture_vent(chemin):
    """256 couleurs (0 = transparent) ; les niveaux réduits gardent la même surface de feuillage que l'original (sinon les arbres maigrissent de loin)"""
    from PIL import Image
    im = Image.open(chemin).convert('RGBA'); w, h = im.size; pal = im.convert('RGB').quantize(255, method=Image.Quantize.MEDIANCUT); p = (pal.getpalette()[:765] + [0] * 765)[:765]; niveaux = []; C = 32
    couv = None
    while w >= 32 and len(niveaux) < 4:
        lv = im.resize((w, h), Image.BOX); idx = np.asarray(lv.convert('RGB').quantize(palette=pal, dither=Image.Dither.NONE), np.uint8).astype(np.int32) + 1; a = np.asarray(lv)[..., 3].astype(int); c = C >> len(niveaux); vu = np.zeros((h, w), bool)
        if couv is None: couv = [[(a[j:j + c, i:i + c] >= 128).mean() for i in range(0, w, c)] for j in range(0, h, c)]; vu = a >= 128
        else:
            for j in range(0, h, c):
                for i in range(0, w, c):
                    b = a[j:j + c, i:i + c]; n = int(round(couv[j // c][i // c] * b.size))
                    if n: vu[j:j + c, i:i + c] = (b >= max(24, np.sort(b.ravel())[-n]))
        niveaux.append(np.where(vu, idx, 0).astype(np.uint8)); w //= 2; h //= 2
    o = np.asarray(im).reshape(-1, 4); mo = o[o[:, 3] >= 128][:, :3].mean(0) * .85      # le « transparent » garde la couleur des feuilles : pas de liseré noir au filtrage
    return 256, niveaux, [abgr(tuple(int(v) for v in mo)) & 0xffffff] + [0xff000000 | (p[3 * i + 2] << 16) | (p[3 * i + 1] << 8) | p[3 * i] for i in range(255)]

PLANTES = {}; INFO_PLANTES = {}
for _f in sorted(os.listdir(_dv)):
    if not os.path.exists(os.path.join(_dv, _f, _f + '.glb')): continue
    INFO_PLANTES.update(json.load(open(os.path.join(_dv, _f, _f + '.json')))); _l = {}
    for _p, _uv, _m, _nom, _te in lire_glb(os.path.join(_dv, _f, _f + '.glb'), True): _l.setdefault((_nom.split('.')[0], _m), []).append((_p, _uv, _te))
    for (_nom, _m), _t in _l.items(): _n, _lod = _nom.rsplit('__', 1); PLANTES.setdefault(_n, []).append((int(_lod), _m, *(np.array([q[k] for q in _t]) for k in range(3))))
HAUT_P = {m: max(float(q[2][..., 1].max()) for q in l) for m, l in PLANTES.items()}
NB_PLANTES = {}; rnd_p2 = random.Random(2012)
def plante(g, modele, x, z, yaw=0.0, s=1.0, t=1.0, teinte=(1, 1, 1), ombre=True, y=None, fond=False, loin=(4, 2)):
    """pose un modèle : tourné, agrandi, éclairé comme le reste de la carte ; renvoie le rayon du tronc.
    fond = forêt : modèle complet à moins de 20 m du morceau, modèle simple au-delà (moitié moins de triangles à l'écran)"""
    y = sol(x, z) if y is None else y; th = math.radians(yaw); cs, sn = math.cos(th), math.sin(th); info = INFO_PLANTES[modele]; NB_PLANTES[modele] = NB_PLANTES.get(modele, 0) + 1; anc = g.lod
    haut_ = np.array(eclaire((200,) * 3, np.array([0.0, 1.0, 0.0]))) / 200.0 * 1.06; cote_ = [np.array(eclaire((200,) * 3, np.array([math.cos(a), 0.35, math.sin(a)]) / 1.0595)) / 200.0 * 1.06 for a in np.arange(8) * math.pi / 4]
    petite = modele.startswith(('herbe', 'bord', 'plante', 'haricot', 'fleurs', 'pousse'))
    if modele in ('taro', 'plante_large') or (not modele.startswith('arbre_') and any(q[0] == 2 for q in PLANTES[modele])): fond = True      # petites plantes, buissons et bananiers aussi
    for lod, m, P, UV, TE in PLANTES[modele]:
        W = np.stack([x + (P[..., 0] * cs + P[..., 2] * sn) * s, P[..., 1] * s, z + (-P[..., 0] * sn + P[..., 2] * cs) * s], -1); a = np.arctan2(W[..., 2] - z, W[..., 0] - x); k8 = np.round(a / (math.pi / 4)).astype(int) % 8
        L = np.array(cote_)[k8] * (.6 if LUM04 else .45) + haut_ * (.4 if LUM04 else .55); C = np.clip(TE * L * t * np.array(teinte) * 255, 0, 255).astype(int); g.lod = lod
        for p, u, c in zip(W, UV, C):
            if petite and s * 1.2 > .5: p = p.copy(); p[:, 1] += [sol(q[0], q[2]) for q in p]      # les touffes suivent la pente
            else: p = p + (0, y, 0)
            cc = [abgr(tuple(int(v) for v in q)) for q in c]
            for g.lod in ((lod,) if not fond else (3,) if lod != 2 else loin): g.tri_uv(p, [tuple(q) for q in u], cc, m)
    g.lod = anc
    if ombre and info['ombre']: r = info['ombre'] * s; h = min(3.0, r); g.lod = 0 if r > 1.6 else 1; ombre_arbre(g, (x - .3 * h, z - .27 * h), x, z, r, HAUT_P[modele] * s * .62, .55, 6.0 if fond else 3.0); g.lod = anc
    return info['rayon'] * s
def _plante_objet(o):
    x, z = o['x'] - CX, o['z'] - CZ; r = plante(objets, o['modele'], x, z, o.get('yaw', 0), o.get('s', 1.0), o.get('t', 1.0))
    if r > 0: cercles.append((x, z, r))
OBJETS_SPECIAUX['plante'] = _plante_objet
ESPECES = {'feuillu': ['arbre_rond', 'arbre_rond', 'arbre_large', 'arbre_irregulier', 'arbre_sauvage'], 'manguier': ['arbre_large', 'arbre_fruitier'], 'eucalyptus': ['arbre_eleve'], 'palmier': ['bananier_adulte', 'bananier_dense', 'arbre_eleve'], 'acacia': ['arbre_irregulier', 'arbre_eleve'], 'buisson': ['buisson_rond', 'buisson_bas', 'buisson_dense', 'buisson_sauvage', 'buisson_sec', 'herbe_massif']}
def arbre(g, x, z, y, s, espece):   # forêt de fond : mêmes emplacements que d'habitude, nouveaux modèles
    if g is not objets: return 0
    r = plante(g, rnd_p2.choice(ESPECES[espece]), x, z, rnd_p2.uniform(0, 360), min(1.25, s * rnd_p2.uniform(.85, 1.0)), rnd_p2.uniform(.86, 1.04), (rnd_p2.uniform(.92, 1.06), 1, rnd_p2.uniform(.85, 1.0)), fond=True); return r
