"""Intégration des packs 01 (maisons), 02 (végétation) et 03 (sols) dans une vraie carte : Kivunda, et les camps (route de la fuite).
   Exécuté dans construire_monde.py après decor_essai_maison.py, decor_vegetation.py et decor_sols.py, quand PACKS est vrai.
   MAKILA_ANCIEN=1 redonne la carte d'avant, à l'octet près.
   Règles : emplacements, orientations, routes, points de mission et collisions restent ceux du plan ; l'ancien décor est encore calculé
   « à vide » pour que les tirages au hasard (forêt, objets, habitants) ne bougent pas."""
import hashlib
LOIN5 = (5,)                                             # niveau 5 du moteur : au-delà de 20 m (évite d'écrire deux fois le modèle simple)
for _n in ('feuilles', 'feuilles_sombre'): MAT_ID[_n] = MAT_ID['feuillages']; MAT_INFO[_n] = MAT_INFO['feuillages']   # seulement pour les calculs à vide
KIV = ZONE == 'kivunda'; rnd_i = random.Random(20120722); lisse_ = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))

# ================================================================ routes : tracés du plan, inchangés
def _echant_i(pts, pas=0.5):
    out = []
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(bx - ax, bz - az) / pas)); out += [(ax + (bx - ax) * k / n, az + (bz - az) * k / n) for k in range(n)]
    return out + [tuple(pts[-1])]
def _dans(pts, m): return [q for q in pts if max(abs(q[0]), abs(q[1])) < -X0 + m]
ROUTES_I = []                                            # {'pts', 'larg', 'nom'} ; les cinq petites rues de la v1.3 s'ajoutent plus bas
def ajouter_route(nom, pts, larg):
    e = _dans(_echant_i(pts), 6)
    if len(e) > 8:
        for _ in range(6): e = [e[0]] + [tuple((e[i - 1][k] + 2 * e[i][k] + e[i + 1][k]) / 4 for k in (0, 1)) for i in range(1, len(e) - 1)] + [e[-1]]   # angles à peine adoucis (moins de 20 cm)
        r = [e[0]]; [r.append(q) for q in e[1:-1] if math.hypot(q[0] - r[-1][0], q[1] - r[-1][1]) > 1.9]; r.append(e[-1]); ROUTES_I.append({'nom': nom, 'pts': r, 'larg': larg, 'l': _ligne(r)})
for _r in plan['rues'] + [dict(plan['route'], name='route')]: ajouter_route(_r['name'], [(q[0] - CX, q[1] - CZ) for q in _r['points']], _r['largeur_m'])
if KIV: [ajouter_route(n_, p_, l_) for n_, p_, l_ in tracer_rues_x()]
if ZONE == 'camps' and ZONE_REELLE == ZONE:                                      # mission 8 : la marche des déplacés et les véhicules suivaient des tracés invisibles ; on les rend visibles, sans rien changer aux trajets
    ajouter_route('Route de la fuite', [(-168, 64), (-148, 64), (-128, 62), (-92, 70), (-62, 78), (-36, 74), (-12, 56)], 4.8)
    ajouter_route('Piste de la forêt', [(0, 168), (0, 116), (-28, 99), (-48, 85), (-62, 78)], 4.2)
    ajouter_route('Piste du regroupement', [(0, 116), (-10, 92), (-20, 64)], 3.8)
GX, GZ = np.meshgrid(X0 + np.arange(N) * PAS, Z0 + np.arange(N) * PAS)       # sommets du sol, [ligne z, colonne x]
def dist_grille(l, X, Z):
    d = np.full(X.shape, 1e9); P, D, L, _ = l
    for (px, pz), (dx, dz), ll in zip(P, D, L): t = np.clip(((X - px) * dx + (Z - pz) * dz) / ll ** 2, 0, 1); d = np.minimum(d, np.hypot(X - px - dx * t, Z - pz - dz * t))
    return d
for _r in ROUTES_I: _r['d'] = dist_grille(_r['l'], GX, GZ)
BORD_ROUTE = np.min([r['d'] - r['larg'] / 2 for r in ROUTES_I], 0)          # distance au bord de la route la plus proche (négatif : sur la route)
def bruit_g(f, g): 
    h = lambda i, j: (np.bitwise_xor(np.bitwise_xor(i * 73856093, j * 19349663), g * 83492791) % 1000) / 1000.0
    xf, zf = GX * f, GZ * f; i, j = np.floor(xf).astype(np.int64), np.floor(zf).astype(np.int64); u, v = xf - i, zf - j; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v)
    return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v
def bord_route(x, z): i, j = min(N - 1, max(0, int(round((x - X0) / PAS)))), min(N - 1, max(0, int(round((z - Z0) / PAS)))); return float(BORD_ROUTE[j, i])

# ================================================================ relief : quelques centimètres, rien sous ni autour des bâtiments, des étals et des véhicules
def _relief():
    m = np.ones_like(GX)
    for o in plan['objets']:
        if 'x' not in o or o['type'] not in ('batiment', 'etal', 'vehicule', 'terrain_foot'): continue
        w, d = o.get('emprise') or o.get('taille') or (3, 5); th = math.radians(o.get('yaw', 0)); u, v = GX - (o['x'] - CX), GZ - (o['z'] - CZ); a, b = u * math.cos(th) - v * math.sin(th), u * math.sin(th) + v * math.cos(th)
        m = np.minimum(m, lisse_(np.hypot(np.maximum(np.abs(a) - w / 2, 0), np.maximum(np.abs(b) - d / 2, 0)), 3.0, 6.0))
    e = BORD_ROUTE; k = 1.0 if KIV else .7
    r = -.06 * (1 - lisse_(e, -1.4, -.2)) + lisse_(e, .1, 1.1) * (1 - lisse_(e, 1.6, 3.6)) * (.02 + .17 * lisse_(bruit_g(.12, 8), .35, .8)) + (bruit_g(.17, 5) - .5) * .20 * lisse_(e, 1.0, 5.0)
    r *= m * k; B = 16
    for i in range(0, N, B): r[1::2, i] = (r[:-1:2, i] + r[2::2, i]) / 2; r[i, 1::2] = (r[i, :-1:2] + r[i, 2::2]) / 2       # bords des morceaux droits : raccord entre sol de près et de loin
    return r
RELIEF = _relief().astype(np.float32); H += RELIEF
print('relief ajouté : de %.2f à %.2f m' % (RELIEF.min(), RELIEF.max()))

# ================================================================ maisons : même place, même orientation, même largeur que l'ancienne
# ancien modèle -> variantes du pack 01 ; les boutiques, maisons à étage, cases rondes, église, école... n'ont pas d'équivalent et restent
VARIANTES = {'maison_03_briques_tole': ['maison_a', 'maison_b', 'maison_a', 'maison_b', 'maison_a'], 'maison_08_cuisine_exterieure': ['maison_b', 'maison_a'], 'maison_04_crepie_veranda': ['maison_c'],
             'maison_05_planches_appentis': ['maison_d'], 'maison_07_longue_adobe': ['maison_d'], 'maison_10_endommagee': ['maison_e', 'maison_f', 'maison_e', 'maison_g']}
MURS_I = {'maison_a': (3.6, 3.15), 'maison_b': (2.35, 2.7), 'maison_c': (4.2, 2.9), 'maison_d': (2.8, 2.0), 'maison_e': (3.4, 2.7), 'maison_f': (3.5, 2.9), 'maison_g': (3.2, 2.6)}   # demi-largeurs des murs
PERRON = {'maison_a': 1.2, 'maison_b': .7, 'maison_c': 2.3, 'maison_d': .9, 'maison_e': .5, 'maison_f': .5, 'maison_g': .5}      # profondeur de l'auvent ou de la véranda
MENUISERIES = [(1, 1, 1), (1.22, .98, .78), (.88, 1.0, 1.2), (1.32, .92, .72), (1.05, 1.08, .8)]                       # volets et portes : teintes passées, une par maison
MODELES_I = {}; POSEES_I = []; _maison_ancienne = maison; _rang = {}; CACHE_I = os.path.join('/tmp', 'makila_lumiere'); os.makedirs(CACHE_I, exist_ok=True)
def _modele(m):
    if m not in MODELES_I: MODELES_I[m] = lire_glb(os.path.join(RACINE, 'decors', m, m + '.glb'))
    return MODELES_I[m]
def maison(g, o, y0):
    m = o.get('model', '')
    if g is not objets or m not in VARIANTES or o.get('ruine') or o.get('feu'): return _maison_ancienne(g, o, y0)
    h = _maison_ancienne(Geo(), o, y0)                                         # à vide : mêmes tirages, même hauteur pour les collisions et les ombres
    k = _rang[m] = _rang.get(m, -1) + 1; l = VARIANTES[m]; mod = l[(k * 7 + k // 5) % len(l)] if len(l) > 2 else l[k % len(l)]; ww, dd = (v * .45 for v in o.get('emprise', [8.0, 7.0])); bx, bz = MURS_I[mod]
    sx, sz = min(1.25, max(.92, ww / bx)), min(1.25, max(.92, dd / bz)); x, z, yaw = o['x'] - CX, o['z'] - CZ, o.get('yaw', 0.0); P = repere(x, z, yaw, 0.0)
    # sur une pente, le seuil suit le terrain devant la porte (avant, la porte était enterrée) ; les murs descendent jusqu'au sol le plus bas
    pf = PERRON[mod] * sz; la = bx * sx if mod == 'maison_c' else 1.0; devant = max(sol(P(a, 0, b)[0], P(a, 0, b)[2]) for a in (-la, 0.0, la) for b in (sz * bz + .3, sz * bz + pf)); y = max(y0, min(devant - (.02 if mod == 'maison_c' else .06), y0 + 1.0))
    poser_maison_i(mod, x, z, yaw, y, sx, sz, k + len(POSEES_I)); POSEES_I.append({'model': mod, 'x': x, 'z': z, 'th': math.radians(yaw), 'sx': sx, 'sz': sz, 'ancienne': m, 'vieux': (ww, dd), 'h': h})
    if m == 'maison_08_cuisine_exterieure':                                    # la cuisine de plein air garde sa place
        w, d = ww * 2, dd * 2; P2 = repere(x, z, yaw, y0); boite(g, P2, w / 2 + 0.6, w / 2 + 2.6, -1.2, 2.0, -d / 2, -d / 2 + 2.2, BOIS, haut=False); toit_appentis(g, P2, 0.1, 0.1, 2.0, 0.4, TOLE_ROUILLE, 0.0)
    return h
def poser_maison_i(m, x, z, yaw, y0, sx, sz, k):
    src = _modele(m); Pm = repere(x, z, yaw, y0); R = random.Random(k * 7919 + 5); ton = np.array([1.0, R.uniform(.965, 1.02), R.uniform(.93, 1.03)]) * R.uniform(.90, 1.06)
    hx, hz = MURS_I[m]
    def pt(q, nom):
        X, _, Z = Pm(q[0] * sx, 0, q[2] * sz); Y = y0 + q[1]
        if q[1] < -.2: Y = min(Y, sol(X, Z) - .25)                              # pied des murs, poteaux, perron : jusqu'au sol
        elif nom.startswith(('gravats', 'herbes', 'pierres', 'banc')) and (abs(q[0]) > hx or abs(q[2]) > hz): Y += max(-1.2, min(.6, sol(X, Z) - y0))   # ce qui est dehors suit la pente
        return np.array((X, Y, Z))
    tris = [(np.array([pt(q, nom) for q in p]), np.hstack([uv, te]), mt, nom) for p, uv, mt, nom, te in src]; tris = [t for t in tris if np.linalg.norm(np.cross(t[0][1] - t[0][0], t[0][2] - t[0][0])) > 1e-6]; T_ = np.array([t[0] for t in tris if t[2] != 'touffe']); lots = {}
    lum = eclaire((190, 200, 170), np.array([0.0, 1.0, 0.0])); bois_ = np.array((*(1, 1), *R.choice(MENUISERIES)), float)
    for p, uv, mt, nom in tris:
        if mt == 'menuiserie' and nom.startswith(('volets', 'ouvertures')): uv = uv * bois_
        if mt == 'touffe': objets.lod = 3; objets.tri_uv(p, [tuple(c[:2]) for c in uv], [abgr(tuple(int(v * (.62 if c[1] > .5 else 1)) for v in lum)) for c in uv], mt); continue
        dec = []; _couper(p, uv, dec, DECOUPE_M_GLB); aire = np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0])) / 2
        if '_pres' in nom: lots.setdefault((mt, 3), []).extend(dec)              # petits détails : tout près
        elif aire < .30 and nom.split('.')[0] not in ('murs', 'toit'): lots.setdefault((mt, 3 if aire < .10 else 1), []).extend(dec)
        elif len(dec) == 1: lots.setdefault((mt, 0), []).extend(dec)
        else: lots.setdefault((mt, 3), []).extend(dec); lots.setdefault((mt, 5), []).append((p, uv))
    tous = np.array([q[0] for l in lots.values() for q in l]); cle = os.path.join(CACHE_I, hashlib.md5(tous.tobytes() + repr((AMB, DIF, list(SOLEIL), ZONE) + ((list(TEINTE_SOLEIL), list(TEINTE_CIEL)) if CLIMAT04 else ())).encode()).hexdigest() + '.npy')
    cols = np.load(cle) if os.path.exists(cle) else cuire_tout(tous, T_)
    if not os.path.exists(cle): np.save(cle, cols)
    n = 0
    for (mt, lod), l in lots.items():
        objets.lod = lod
        for p, uv in l: objets.tri_uv(p, [tuple(c[:2]) for c in uv], [abgr(tuple(int(v) for v in np.clip(kk * t * ton * 255, 0, 255))) for kk, t in zip(cols[n:n + 3], uv[:, 2:])], mt); n += 3
    objets.lod = 0
def boites_finales():
    """les murs neufs ne débordent jamais de l'ancienne boîte ; là où ils sont plus étroits, la boîte se resserre pour qu'on ne bute pas dans le vide.
    Maisons détruites et brûlées : on y entre, donc un pan de mur = une boîte."""
    n = {'resserrées': 0, 'ouvertes': 0, 'inchangées': 0}
    for q in POSEES_I:
        k = min(range(len(boites)), key=lambda i: math.hypot(boites[i][0] - q['x'], boites[i][1] - q['z'])); b = boites[k]; bx, bz = MURS_I[q['model']]; hx, hz = min(b[2], bx * q['sx']), min(b[3], bz * q['sz'])
        assert abs(b[2] - q['vieux'][0]) < .01 and abs(b[3] - q['vieux'][1]) < .01
        if q['model'] in ('maison_f', 'maison_g'):
            info = json.load(open(os.path.join(RACINE, 'decors', q['model'], q['model'] + '.json'))); cs, sn = b[4], b[5]; pans = [(q['x'] + a * q['sx'] * cs + c * q['sz'] * sn, q['z'] - a * q['sx'] * sn + c * q['sz'] * cs, ha * q['sx'], hb * q['sz'], cs, sn, h) for a, c, ha, hb, h in info['boites']]
            boites[k] = pans[0]; boites.extend(pans[1:]); n['ouvertes'] += 1
        elif hx < b[2] - .03 or hz < b[3] - .03: boites[k] = (b[0], b[1], hx, hz, b[4], b[5], b[6]); n['resserrées'] += 1
        else: n['inchangées'] += 1
    print('collisions des maisons :', n)

# ================================================================ arbres : mêmes pieds, mêmes collisions, nouveaux modèles
_arbre_ancien = ARBRE_ANCIEN
def plante5(m, x, z, yaw=None, s=1.0, t=None, teinte=(1, 1, 1), ombre=True, tout=True):
    """plante() avec les niveaux 3 (moins de 20 m) et 5 (au-delà)"""
    return plante(objets, m, x, z, rnd_i.uniform(0, 360) if yaw is None else yaw, s, t or rnd_i.uniform(.88, 1.05), teinte, ombre, fond=tout, loin=LOIN5)
def arbre(g, x, z, y, s, espece):
    r = _arbre_ancien(Geo(), x, z, y, s, espece)
    if g is not objets: return r
    if espece == 'buisson' and s >= 1.6: m = rnd_i.choice(['buisson_dense', 'buisson_dense', 'buisson_sauvage']); k = s * .95        # massifs des barrages
    elif espece == 'feuillu' and s < 1.02 and rnd_i.random() < .75: m = rnd_i.choice(['arbre_sauvage', 'arbre_sauvage', 'arbre_fruitier', 'arbre_jeune']); k = s * rnd_i.uniform(1.2, 1.5)   # sous-bois : la moitié des petits pieds
    else: m = rnd_i.choice(ESPECES[espece]); k = min(1.25, s * rnd_i.uniform(.85, 1.0)); k = k * (.8 if m == 'arbre_large' and not KIV else 1)
    if NB_PRES_ROUTE(x, z) and m in ('bananier_adulte', 'bananier_dense'): m = 'arbre_rond'
    plante5(m, x, z, s=k, teinte=(rnd_i.uniform(.92, 1.06), 1, rnd_i.uniform(.85, 1.0))); return r
def NB_PRES_ROUTE(x, z): return bord_route(x, z) < 2.0
def haie(x, z, ry):
    m = rnd_i.choices(['buisson_dense', 'buisson_rond', 'bananier_adulte', 'arbre_sauvage'], [7, 2, 1, 1])[0]; plante5(m, x, z, s=ry * (.92 if m == 'buisson_dense' else 1.4) if m.startswith('buisson') else rnd_i.uniform(.8, 1.1), ombre=False, teinte=(rnd_i.uniform(.9, 1.05), 1, rnd_i.uniform(.82, 1.0)))

# ================================================================ végétation ajoutée : jamais sur une route, devant une porte, ni là où une mission se joue
LIBRES = []                                              # segments (ax, az, bx, bz, demi-largeur) à garder dégagés : trajets, caméras et combats des missions
if KIV:
    LIBRES += [(-12, -112, -12, 24, 4.6), (-110, -30, -82, 0, 4.2), (-82, 0, -70, 22, 4.2), (-70, 22, -66, 30, 4.5), (-41, 27.5, -12, 22, 2.5), (-36, 20, -24, 36, 3.5), (-46, 18, -24, 36, 3.5), (-30, 36, -46, 20, 4), (-11, -15, -12, 22, 2.5), (-40, 24, -63, 24, 4), (-64, 24, -64, 54, 3.8),
               (-10, -22, -48, 22, 3.5), (-13, -68, -15, -50, 4), (-20, 20, 0, 20, 5), (8, 30, -40, 24, 2.5), (10, 52, -40, 24, 2.2), (-6, -4, -40, 24, 2.5), (-14, 62, -40, 24, 2.2), (2, 64, -40, 24, 2.2), (-39, -55, -4, -60, 2), (-22, -72, -6, -83, 2)]
def _libre_mission(x, z, m=0.0):
    for ax, az, bx, bz, r in LIBRES:
        dx, dz = bx - ax, bz - az; t = max(0, min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz or 1)))
        if math.hypot(x - ax - dx * t, z - az - dz * t) < r + m: return False
    return True
PLACES_I = [(o['x'] - CX, o['z'] - CZ, float(o.get('rayon', 20))) for o in plan['objets'] if o['type'] == 'place']; FOOT_I = [(o['x'] - CX, o['z'] - CZ, o['yaw'], o['taille']) for o in plan['objets'] if o['type'] == 'terrain_foot']
def dans_foot(x, z, m=0):
    for fx, fz, yaw, (l, w) in FOOT_I:
        th = math.radians(yaw); a, b = (x - fx) * math.cos(th) - (z - fz) * math.sin(th), (x - fx) * math.sin(th) + (z - fz) * math.cos(th)
        if abs(a) < l / 2 + m and abs(b) < w / 2 + m: return True
    return False
def _locale(f, x, z): u, v = x - f[0], z - f[1]; return u * math.cos(f[4]) - v * math.sin(f[4]), u * math.sin(f[4]) + v * math.cos(f[4])
def permis(x, z, m, haut=False, porte=True):
    if max(abs(x), abs(z)) > DEMI - 9 or bord_route(x, z) < m: return False
    for b in boites:
        if abs(b[0] - x) > b[2] + b[3] + m or abs(b[1] - z) > b[2] + b[3] + m: continue
        u, v = x - b[0], z - b[1]; a, c = u * b[4] - v * b[5], u * b[5] + v * b[4]
        if abs(a) < b[2] + m and abs(c) < b[3] + m: return False
    if porte:
        for f in facades:
            if abs(f[0] - x) > 16 or abs(f[1] - z) > 16: continue
            a, b = _locale(f, x, z)
            if abs(a) < 1.2 + m and 0 < b < f[3] / 2 + 7: return False
    if haut and not _libre_mission(x, z, m): return False
    if haut and (dans_foot(x, z, 2) or any(math.hypot(x - p[0], z - p[1]) < p[2] * .85 for p in PLACES_I)): return False
    return True
TRONCS_I = []; AJOUT_I = {}
def pose_i(m, x, z, yaw=None, s=1.0, marge=None, force=False, ds=.12, t=None):
    if ZONE_REELLE == 'passage' and z < -18 and min(math.hypot(x - a, z - b) for a, b in PP.GROTTE[2:-2]) < PP.demi_largeur(min(range(len(PP.GROTTE)), key=lambda q: math.hypot(x - PP.GROTTE[q][0], z - PP.GROTTE[q][1]))) + 1.0: return False   # rien ne pousse dans la grotte
    dur = m.startswith(('bananier', 'arbre')); haut = dur or m.startswith(('buisson', 'mais', 'manioc', 'herbe_haute', 'herbe_massif', 'bord_fourre', 'pousse'))
    if not force and not permis(x, z, (1.4 if dur else .5 if haut else .2) if marge is None else marge, haut): return False
    if dur:
        if any(math.hypot(x - a, z - b) < 1.9 for a, b in TRONCS_I) or any(abs(c[0] - x) < 6 and math.hypot(x - c[0], z - c[1]) < c[2] + 1.5 for c in cercles) or any(p[0] in (0, 1, 2) and math.hypot(x - p[1], z - p[2]) < 4 for p in points): return False
        TRONCS_I.append((x, z))
    elif haut and any(abs(c[0] - x) < 3 and math.hypot(x - c[0], z - c[1]) < c[2] + .2 for c in cercles): return False
    r = plante5(m, x, z, yaw, s * rnd_i.uniform(1 - ds, 1 + ds), t); AJOUT_I[m] = AJOUT_I.get(m, 0) + 1
    if dur and r > 0: cercles.append((x, z, r))
    return True
def groupe_i(x, z, r, n, choix, s=1.0):
    k = 0
    for _ in range(n * 9):
        if k >= n: break
        a, q = rnd_i.uniform(0, 6.283), r * math.sqrt(rnd_i.random()); k += pose_i(rnd_i.choice(choix), x + math.cos(a) * q, z + math.sin(a) * q, s=s)
    return k
BAN = ['bananier_adulte'] * 3 + ['bananier_dense'] * 2 + ['bananier_jeune'] * 2 + ['bananier_abime']
def vegetaliser_kivunda():
    fm = [f for f in facades if f[2] < 13 and max(abs(f[0]), abs(f[1])) < DEMI - 12]
    W = lambda f, a, b: (f[0] + a * math.cos(f[4]) + b * math.sin(f[4]), f[1] - a * math.sin(f[4]) + b * math.cos(f[4]))
    neuves = {(round(q['x'], 1), round(q['z'], 1)): q for q in POSEES_I}
    for k, f in enumerate(fm):
        q = neuves.get((round(f[0], 1), round(f[1], 1))); hx, hz = (MURS_I[q['model']][0] * q['sx'], MURS_I[q['model']][1] * q['sz']) if q else (f[2] / 2, f[3] / 2); deg = math.degrees(f[4]); mal = q and q['model'] in ('maison_e', 'maison_f', 'maison_g')
        # derrière ou sur le côté : bananeraie, potager, champ de manioc ou de maïs, arbre fruitier ; un usage par maison, pas toujours
        c = (k * 5 + k // 3) % 9
        if c in (0, 4, 7) and not mal: x, z = W(f, rnd_i.uniform(-3, 3), -hz - 5.5); groupe_i(x, z, 3.8, rnd_i.randint(4, 7), BAN)
        if c in (2, 6) and not mal:
            m = 'manioc' if c == 2 else 'mais'
            for i in range(4):
                for j in range(6): x, z = W(f, -hx + j * 1.15 + rnd_i.uniform(-.12, .12), -hz - 2.6 - i * 1.15 + rnd_i.uniform(-.1, .1)); rnd_i.random() < (.85 if m == 'manioc' else .55) and pose_i(m, x, z, marge=.15)
        if c == 5 and not mal:
            for i in range(4):
                for j in range(3): x, z = W(f, hx + 2.6 + j * 1.6, -hz + 1.0 + i * .95); pose_i('haricots', x, z, deg + rnd_i.uniform(-6, 6), marge=.15, ds=.06)
        if c in (1, 3, 8): x, z = W(f, rnd_i.choice((-1, 1)) * (hx + rnd_i.uniform(2.2, 3.4)), rnd_i.uniform(-hz, hz * .3)); pose_i(rnd_i.choice(['arbre_fruitier', 'arbre_fruitier', 'arbre_plante', 'arbre_jeune', 'bananier_jeune']), x, z)
        # au pied des murs : côtés et arrière ; fleurs devant, jamais devant la porte
        for cote, yaw, l in (('g', -90, hz), ('d', 90, hz), ('ar', 180, hx)):
            for _ in range(2 if mal else 1):
                if rnd_i.random() < .25: continue
                u = rnd_i.uniform(-l + .7, l - .7); x, z = W(f, *{'g': (-hx - .16, u), 'd': (hx + .16, u), 'ar': (u, -hz - .16)}[cote]); pose_i(rnd_i.choice(['plante_mur', 'plante_mur', 'taro'] if not mal else ['plante_mur', 'herbe_haute_seche', 'herbe_touffe']), x, z, deg + yaw, force=bord_route(x, z) > .2, ds=.08)
        if not mal and k % 2 == 0:
            for a in (-hx + .5, hx - .5): x, z = W(f, a, hz + (PERRON[q['model']] * q['sz'] + .45 if q else .6)); pose_i(rnd_i.choice(('fleurs', 'fleurs', 'taro')), x, z, marge=.1)
        if mal:
            for _ in range(14): x, z = W(f, rnd_i.uniform(-7, 7), rnd_i.uniform(-6, 6)); pose_i(rnd_i.choice(['herbe_haute', 'herbe_massif', 'herbe_touffe', 'buisson_sauvage', 'herbe_haute_seche'] if q['model'] != 'maison_g' else ['herbe_seche', 'buisson_sec', 'herbe_haute_seche']), x, z, marge=.45)
def terre_en(x, z): return float(TERRE_I[min(N - 1, max(0, int(round((z - Z0) / PAS)))), min(N - 1, max(0, int(round((x - X0) / PAS))))])
def bords_et_prairie(dens_bord=1.0, n_prairie=3600, sec=False):
    onde = lambda u, k: .5 + .5 * math.sin(u * .55 + k * 2.1) * math.sin(u * .23 + k)
    for ir, r in enumerate(ROUTES_I):
        pts = _echant_i(r['pts'], 1.5)
        for i in range(1, len(pts) - 1):
            dx, dz = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]; l = math.hypot(dx, dz) or 1; nx, nz = -dz / l, dx / l
            for k in (0, 1):
                q = onde(i, ir * 2 + k); sg = 1 - 2 * k; vill = math.hypot(*pts[i]) < 75
                if q < (.52 if vill else .34) or rnd_i.random() > dens_bord: continue
                e = r['larg'] / 2 + rnd_i.uniform(.25, 1.0); x, z = pts[i][0] + nx * sg * e, pts[i][1] + nz * sg * e
                if terre_en(pts[i][0] + nx * sg * (e + 1.8), pts[i][1] + nz * sg * (e + 1.8)) > (.6 if KIV else .85): continue      # pas de touffes au milieu de la terre battue
                m = rnd_i.choice((['bord_herbes', 'herbe_touffe', 'herbe_jaune', 'herbe_courte'] if not sec else ['herbe_seche', 'herbe_jaune', 'herbe_courte', 'herbe_haute_seche']) if q < .66 or vill else (['bord_herbes', 'bord_fourre', 'pousse', 'herbe_haute_seche'] if not sec else ['bord_herbes', 'herbe_haute_seche', 'herbe_seche']))
                pose_i(m, x, z, math.degrees(math.atan2(-nz * sg, nx * sg)) + 90 + rnd_i.uniform(-20, 20), marge=.12)
                if q > .7 and rnd_i.random() < (.18 if vill else .4): e += rnd_i.uniform(1.4, 2.6); pose_i(rnd_i.choice(['buisson_bas', 'buisson_rond', 'buisson_sauvage', 'herbe_massif', 'pousse'] if not sec else ['buisson_sec', 'buisson_bas', 'herbe_haute_seche']), pts[i][0] + nx * sg * e, pts[i][1] + nz * sg * e)
    n = 0
    for _ in range(n_prairie * 4):
        if n >= n_prairie: break
        x, z = rnd_i.uniform(-DEMI + 6, DEMI - 6), rnd_i.uniform(-DEMI + 6, DEMI - 6); i, j = int(round((x - X0) / PAS)), int(round((z - Z0) / PAS)); q = float(TERRE_I[j, i])
        if q > .55 or rnd_i.random() > .95 - q: continue
        foot = dans_foot(x, z); n += pose_i(rnd_i.choice(['herbe_courte'] * 4 + (['herbe_touffe'] * 3 if not sec else ['herbe_seche'] * 4) + ['herbe_jaune'] * 2 + ['herbe_seche', 'herbe_ecrasee'] + (['herbe_haute', 'herbe_haute_seche'] if q < .15 else [])) if not foot else 'herbe_courte', x, z)
def pierres_i(n):
    for r in ROUTES_I:
        s = 3.0; tot = r['l'][3][-1]
        while s < tot - 3:
            s += rnd_i.choice((3.0, 6.0, 9.0, 14.0)) * rnd_i.uniform(.7, 1.3); k = int(min(len(r['l'][2]) - 1, np.searchsorted(r['l'][3], s) - 1)); (px, pz), (dx, dz), L = r['l'][0][k], r['l'][1][k], r['l'][2][k]; e = rnd_i.choice((-1, 1)) * (r['larg'] / 2 + rnd_i.uniform(-.1, 1.3))
            pose_i(rnd_i.choice(('cailloux', 'pierre_petite', 'pierre_petite', 'pierre_plate', 'pierre_enterree', 'pierre_moyenne')), px - dz / L * e, pz + dx / L * e, force=True, ds=.25)
    for _ in range(n): x, z = rnd_i.uniform(-DEMI + 8, DEMI - 8), rnd_i.uniform(-DEMI + 8, DEMI - 8); pose_i(rnd_i.choice(('pierre_enterree', 'pierre_petite', 'pierre_petite', 'brindilles', 'pierre_plate')), x, z, ds=.25)
    if KIV:
        for q in POSEES_I:
            for _ in range({'maison_e': 3, 'maison_f': 6, 'maison_g': 4}.get(q['model'], 0)): a, b = rnd_i.choice((-1, 1)) * rnd_i.uniform(1.5, 4.6), rnd_i.uniform(3.8, 5.4); pose_i(rnd_i.choice(('briques', 'briques', 'brindilles')), q['x'] + a * math.cos(q['th']) + b * math.sin(q['th']), q['z'] - a * math.sin(q['th']) + b * math.cos(q['th']))
def vegetaliser():
    if KIV: vegetaliser_kivunda(); bords_et_prairie(1.0, 3000); pierres_i(140)
    elif ZONE == 'fuite': bords_et_prairie(.8, 1300); pierres_i(120)                 # forêt humide : herbes vertes
    else: bords_et_prairie(.7, 1500, sec=True); pierres_i(160)
    print('plantes et pierres ajoutées :', sum(AJOUT_I.values()), AJOUT_I)

# ================================================================ sols : même répartition herbe / terre que l'ancienne carte, nouvelles couleurs et textures
TACHES_I = []; CHEMINS_I = []; TERRE_I = None
def preparer_sols():
    """part de terre nue de chaque sommet (l'ancienne répartition, plus nette), cours devant les maisons, chemins de porte, boue et flaques"""
    global TERRE_I, BOUES03
    f = lambda c: np.kron(c, np.ones((1, 1)))
    S = np.array(SOLS, float); S2 = np.zeros((N, N, 5)); S2[::2, ::2] = S; S2[1::2, ::2] = (S[:-1] + S[1:]) / 2; S2[::2, 1::2] = (S[:, :-1] + S[:, 1:]) / 2; S2[1::2, 1::2] = (S[1:, :-1] + S[:-1, 1:]) / 2
    tache_ = bruit_g(.06, 21) * .7 + bruit_g(.17, 4) * .3; g = np.clip((tache_ - .42) * 3, 0, 1) * (1 - np.minimum(1, S2[..., 4] * 2.5)); terre = np.clip((.40 - tache_) * 4, 0, 1) * .6; tot = np.maximum(S2[..., :4].sum(-1), 1e-3)
    herbe_ = (S2[..., 2] / tot * (1 - g) + g) * (1 - terre) * (1 - S2[..., 4]); b2, b3 = bruit_g(.19, 21), bruit_g(.42, 9); t = lisse_(1 - herbe_ + (b3 - .5) * .3, .50, 1.0) * (.90 if KIV else 1)
    dm = np.full_like(GX, 1e9)
    for x, z, w, d, th, _ in facades: u, v = GX - x, GZ - z; a, b = u * math.cos(th) - v * math.sin(th), u * math.sin(th) + v * math.cos(th); dm = np.minimum(dm, np.hypot(np.maximum(np.abs(a) - w / 2, 0), np.maximum(np.maximum(-b - d / 2, 0), np.maximum(b - d / 2, 0) * .5)))
    t = np.maximum(t, 1 - lisse_(dm + (b3 - .5) * 2.4 + (b2 - .5) * 2.0, .9, 3.4)); t = np.maximum(t, 1 - lisse_(BORD_ROUTE + (b3 - .5) * .8, -.6, .9))
    for px, pz, r in PLACES_I: t = np.maximum(t, (1 - lisse_(np.hypot(GX - px, GZ - pz) + (b2 - .5) * 9, r * .5, r * .9)) * (.95 if r < 25 else .6))
    for fx, fz, yaw, (l, w) in FOOT_I: th = math.radians(yaw); a, b = (GX - fx) * math.cos(th) - (GZ - fz) * math.sin(th), (GX - fx) * math.sin(th) + (GZ - fz) * math.cos(th); ins = (np.abs(a) < l / 2 + 1) & (np.abs(b) < w / 2 + 1); t = np.where(ins, np.maximum(t * .4, (1 - lisse_(np.abs(np.abs(a) - l / 2 + 3) + np.abs(b) * .7, 2, 6)) * .9), t)
    if ZONE_REELLE == 'passage':                         # sol de la grotte : terre et roche sombres, plus claires sous les lampes
        d = np.full_like(GX, 1e9); lu = np.zeros_like(GX)
        for a, b in PP.GROTTE[3:-3]: d = np.minimum(d, np.hypot(GX - a, GZ - b))
        for a, _, b in LAMPES: lu += 1 / (1 + (np.hypot(GX - a, GZ - b) / 3.4) ** 2)
        globals()['GROTTE_SOL'] = (1 - lisse_(d, 4.2, 6.2), lu); t = np.maximum(t, GROTTE_SOL[0])
    if globals().get('RUISSEAU2'): t = np.maximum(t, (1 - lisse_(RIVE_D + (b3 - .5) * 2.2, .3, 2.6)))   # berges de terre et de galets
    TERRE_I = t; R = rnd_i
    if KIV:                                              # chemins de la porte à la route, entre 1,5 et 22 m, seulement si rien ne barre le passage
        for f_ in facades:
            hz = f_[3] / 2; W = lambda b: (f_[0] + b * math.sin(f_[4]), f_[1] + b * math.cos(f_[4])); a0 = W(hz + .2); a1 = W(hz + 2.2); best = None
            for r in ROUTES_I:
                for q in r['pts']:
                    d = math.hypot(q[0] - a1[0], q[1] - a1[1]) - r['larg'] / 2
                    if best is None or d < best[0]: best = (d, q, r['larg'])
            d, q, la = best
            if not 1.5 < d < 22 or max(abs(a0[0]), abs(a0[1])) > DEMI - 10: continue
            L = math.hypot(q[0] - a1[0], q[1] - a1[1]); fin = (q[0] + (a1[0] - q[0]) / L * (la / 2 - .5), q[1] + (a1[1] - q[1]) / L * (la / 2 - .5)); mil = ((a1[0] + fin[0]) / 2 + R.uniform(-.7, .7), (a1[1] + fin[1]) / 2 + R.uniform(-.7, .7))
            c = _echant_i([a0, a1, mil, fin], .5)
            for _ in range(10): c = [c[0]] + [tuple((c[i - 1][k] + 2 * c[i][k] + c[i + 1][k]) / 4 for k in (0, 1)) for i in range(1, len(c) - 1)] + [c[-1]]
            if all(all(not (abs((x - b[0]) * b[4] - (z - b[1]) * b[5]) < b[2] + .35 and abs((x - b[0]) * b[5] + (z - b[1]) * b[4]) < b[3] + .35) for b in boites if abs(b[0] - x) < 24 and abs(b[1] - z) < 24) for x, z in c[2:]):
                e = [c[0]]; [e.append(p) for p in c[1:] if math.hypot(p[0] - e[-1][0], p[1] - e[-1][1]) > .9]; e[-1] = c[-1]; len(e) > 2 and CHEMINS_I.append(('maison', e))
    # boue et flaques sur les parties presque plates des routes, à plus de 7 m d'un point de mission ; cours et gravier devant les maisons
    pente = lambda x, z: max(abs(sol(x + 1.5, z) - sol(x - 1.5, z)), abs(sol(x, z + 1.5) - sol(x, z - 1.5))) / 3
    evite = [(-15, -51), (-13, -68), (-12, 22), (-12, -110), (-40, 24)] if KIV else [(-68, 78), (-64, 78)]
    for r in ROUTES_I:
        s = R.uniform(10, 25); tot = r['l'][3][-1]
        while s < tot - 6:
            k = int(min(len(r['l'][2]) - 1, np.searchsorted(r['l'][3], s) - 1)); (px, pz), (dx, dz), L = r['l'][0][k], r['l'][1][k], r['l'][2][k]; yaw = math.degrees(math.atan2(dx, dz)); s += R.uniform(15, 34) * (1 if KIV else 1.8); c = R.uniform(-.12, .12) * r['larg']; x, z = px - dz / L * c, pz + dx / L * c
            if max(abs(x), abs(z)) > DEMI - 12 or pente(x, z) > .10 or any(math.hypot(x - a, z - b) < 7 for a, b in evite): continue
            la = min(5.4, r['larg'] * .75); TACHES_I.append(('boue', x, z, la, la * R.uniform(1.0, 1.35), yaw + R.uniform(-10, 10), .8))
            if pente(x, z) < .06 and R.random() < (.75 if KIV else .35): c2 = R.choice((-1, 1)) * R.uniform(.7, 1.1) * r['larg'] / 8; TACHES_I.append((R.choice(('flaque', 'flaque', 'flaque2')), x - dz / L * c2, z + dx / L * c2, R.uniform(1.1, 1.8), R.uniform(2.1, 3.4), yaw + R.uniform(-8, 8), 1.0))
    if KIV:
        neuves = {(round(q['x'], 1), round(q['z'], 1)): q for q in POSEES_I}
        for k, f_ in enumerate(facades):
            if f_[2] > 13 or max(abs(f_[0]), abs(f_[1])) > DEMI - 10: continue
            q = neuves.get((round(f_[0], 1), round(f_[1], 1))); deg = math.degrees(f_[4]); W = lambda a, b: (f_[0] + a * math.cos(f_[4]) + b * math.sin(f_[4]), f_[1] - a * math.sin(f_[4]) + b * math.cos(f_[4])); z1 = f_[3] / 2 + (1.0 if q and q['model'] in ('maison_a', 'maison_c') else 0); m = q['model'] if q else ''
            TACHES_I.append(('cour', *W(R.uniform(-1, 1), z1 + 1.5), min(7.2, f_[2] * .95), 4.2, deg + R.uniform(-6, 6), .42 if m == 'maison_g' else 1.0))
            if m in ('maison_e', 'maison_f', 'maison_g'): TACHES_I.append(('gravats', *W(R.uniform(-3, 3), z1 + 1.2), 3.4, 3.4, R.uniform(0, 360), .6 if m == 'maison_g' else 1.0))
            elif k % 4 == 0: TACHES_I.append(('gravier', *W(R.choice((-2.8, 2.8)), z1 + 1.0), 2.2, 2.2, R.uniform(0, 360), 1.0))
        for x, z, s, e in arbres:
            if e in ('feuillu', 'manguier') and math.hypot(x, z) < 100 and R.random() < .4: TACHES_I.append(('feuilles', x + R.uniform(-1, 1), z + R.uniform(-1, 1), R.uniform(2.4, 3.6), R.uniform(2.4, 3.6), R.uniform(0, 360), 1.0))
    BOUES03 = [{'x': t[1], 'z': t[2], 'l': t[3], 'L': t[4]} for t in TACHES_I if t[0] in ('boue', 'flaque', 'flaque2')]
def couleurs_integrees():
    """remplit COUL et HERBE_P"""
    b1, b2, b3, b4 = bruit_g(.07, 7), bruit_g(.19, 21), bruit_g(.42, 9), bruit_g(.11, 14); mel = lambda a, b, k: a + (np.asarray(b, float) - a) * k[..., None]
    if KIV: V, V2, V3, A, A2, A3 = [97, 101, 50], [134, 116, 64], [74, 84, 44], [146, 90, 60], [174, 120, 84], [112, 78, 54]
    else: V, V2, V3, A, A2, A3 = [122, 118, 66], [156, 138, 86], [98, 100, 58], [172, 124, 86], [196, 152, 110], [136, 98, 68]       # plaine des camps : plus sèche et plus claire
    if (VILLES or globals().get('VILLAGE2')) and 'PALETTE_VILLE' in globals(): V, V2, V3, A, A2, A3 = PALETTE_VILLE      # decor_villes.py
    vert = np.array(V, float) * (.86 + .26 * b1)[..., None]; vert = mel(vert, V2, lisse_(b2 * .6 + b1 * .4, .44, .78) * .75); vert = mel(vert, V3, lisse_(b4, .55, .85) * .6); terre = np.zeros_like(vert) + np.array(A, float); terre = mel(terre, A2, lisse_(b2, .45, .8) * .7); terre = mel(terre, A3, lisse_(b1, .5, .8) * .6)
    bord = lisse_(np.maximum(np.abs(GX), np.abs(GZ)), DEMI - 34, DEMI - 14) * (.5 if KIV else .3); terre = mel(terre, [104, 84, 56], bord)
    for j in range(N):
        for i in range(N):
            t = float(TERRE_I[j, i]); t = float(lisse_(t + (b3[j, i] - .5) * .5, .30, .72)) if globals().get('VILLAGE2') else t; c = vert[j, i] * (1 - t) + terre[j, i] * nuance(X0 + i * PAS, Z0 + j * PAS) * t; HERBE_P[j, i] = 1 - t
            if ZONE_REELLE == 'passage' and GROTTE_SOL[0][j, i] > 0: m = float(GROTTE_SOL[0][j, i]); c = c * (1 - m) + np.array([88, 78, 68]) * (.8 + .3 * b3[j, i]) * (np.array([1, 1, 1]) + np.array([1.3, .85, .4]) * GROTTE_SOL[1][j, i]) * m
            COUL[j, i] = abgr(eclaire(tuple(int(v) for v in np.clip(c * (.95 + .1 * rnd_i.random()), 0, 255)), normale(i, j)))
_lum03 = lum03
def lum03(x, z): r, v, b = _lum03(x, z); return (r, v, b) if KIV else (int(r * .88), v, min(255, int(b * 1.06)))      # camps : piste moins rouge, dans le ton de la plaine
def poser_les_sols_i():
    centres = lambda r, m: (lambda A: (lambda x, z: A[min(N - 2, max(0, int((z - Z0) / PAS))), min(N - 2, max(0, int((x - X0) / PAS)))]))((r['d'][:-1, :-1] < m) | (r['d'][1:, 1:] < m) | (r['d'][1:, :-1] < m) | (r['d'][:-1, 1:] < m))
    ROUTES_I.sort(key=lambda r: r['larg'])
    for r in ROUTES_I:
        k = min(1.3, max(.62, r['larg'] / 6.4)); W, LG = LARG_ROUTE * k, LONG_ROUTE * k; tot = r['l'][3][-1]; p0, p1 = r['pts'][0], r['pts'][-1]
        filles = [q for q in ROUTES_I if q is not r and q['larg'] <= r['larg'] and min(reperer(r['l'], *q['pts'][0])[0], key=abs, default=9) == 0] if False else [q for q in ROUTES_I if q is not r and min(abs(reperer(r['l'], *e)[0]) for e in (q['pts'][0], q['pts'][-1])) < 1.5 and q['larg'] <= r['larg']]
        libre0, libre1 = (max(abs(p[0]), abs(p[1])) > -X0 - 4 or any(q is not r and abs(reperer(q['l'], *p)[0]) < 1.5 for q in ROUTES_I) for p in (p0, p1))
        def uv(x, z):
            d, s = reperer(r['l'], x, z); a = 1.0 if -1 < s < tot + 1 else 0.0
            if not libre0: a *= _s(s, -.5, 5)
            if not libre1: a *= _s(tot - s, -.5, 5)
            if abs(d) > r['larg'] * .30:
                for q in filles: a *= _s(abs(reperer(q['l'], x, z)[0]), q['larg'] * .42, q['larg'] * .42 + 1.6)     # la bande d'herbe s'ouvre à l'entrée d'une autre rue
            return d / W + .5, s / LG, a
        poser_sol('route', (X0, -X0, Z0, -Z0), uv, lambda u, v: (u, v), lum03, (3, 5), garde=centres(r, W / 2 + 1.5))
    bb = lambda l, m: (l[0][:, 0].min() - m, l[0][:, 0].max() + m, l[0][:, 1].min() - m, l[0][:, 1].max() + m)
    for typ, e in CHEMINS_I:
        l = _ligne(e); x0, x1, W = BANDES[typ]; tot = l[3][-1]; dec = bruit(e[0][0], e[0][1], .9, 3)
        def uv(x, z): d, s = reperer(l, x, z); return d / W + .5, s / LONG_CHEMIN + dec, .92 * min(_s(s, -.3, .2), _s(tot + .3 - s, 0, .9))
        poser_sol('chemins', bb(l, 3), uv, lambda u, v: ((x0 + .5 + (x1 - x0 - 1) * u) / 256, v), lum03, (3,), (-.3 / LONG_CHEMIN + dec, (tot + .3) / LONG_CHEMIN + dec), finesse=2)
    ordre = {'cour': 0, 'boue': 1, 'feuilles': 2, 'gravier': 3, 'gravats': 4, 'flaque': 5, 'flaque2': 5}
    for t, x, z, l, L, yaw, k in sorted(TACHES_I, key=lambda t: ordre[t[0]]):
        a, b, c, d = CASES_SOL[t]; th = math.radians(yaw); cs, sn = math.cos(th), math.sin(th); R_ = math.hypot(l, L) / 2; g = .42 if k < .5 else 1.0; op = min(1.0, k / g * .95)
        def uv(px, pz): u, v = px - x, pz - z; return (u * cs - v * sn) / l + .5, (u * sn + v * cs) / L + .5, op
        lum = (lambda px, pz: tuple(int(q * g) for q in lum03(px, pz))) if t not in ('flaque', 'flaque2') else (lambda px, pz: eclaire((232,) * 3, np.array([0.0, 1.0, 0.0])))
        poser_sol('taches', (x - R_, x + R_, z - R_, z + R_), uv, lambda u, v: ((a + .5 + (c - a - 1) * u) / 256, (b + .5 + (d - b - 1) * v) / 256), lum, (3, 5) if t in ('boue', 'flaque') else (3,), (0, 1))
    print('sols posés (matériau, distance) :', NB_SOL)

# ================================================================ sommets compacts (12 octets au lieu de 24) : la carte garde le poids en mémoire de l'ancienne
RUINABLES = [(-24.4, 36.7)] if KIV else []               # maison que le char détruit (mission 3) : le moteur déplace ses sommets, ils restent au format d'origine
RUGUEUX = {MAT_ID[n] for n in ('ombre', 'ombre_douce', 'route', 'chemins', 'taches')}      # transparences fines : couleurs complètes
def _separer(grp):
    """{(mid, compact): sommets}"""
    d = {}
    for mid, l in grp.items():
        if mid % LOD_BASE in RUGUEUX: d[mid, 0] = l; continue
        for k in range(0, len(l), 3):
            t = l[k:k + 3]; brut = any(math.hypot(sum(v[3] for v in t) / 3 - x, sum(v[5] for v in t) / 3 - z) < 10 for x, z in RUINABLES); d.setdefault((mid, 0 if brut else 1), []).extend(t)
    return d
def nb_groupes(grp): return len(_separer(grp))
def groupes_compacts(f, grp, c, r):
    """écrit les groupes compacts et renvoie les autres"""
    global tot_tri
    reste = {}
    for (mid, compact), l in sorted(_separer(grp).items()):
        if not compact: reste[mid] = l; continue
        A = np.array([(v[0], v[1], v[3], v[4], v[5]) for v in l], float); C = np.array([v[2] for v in l], np.uint32); T = A[:, :2].reshape(-1, 3, 2); T = T - np.floor(T.min(1, keepdims=True)); uv = T.reshape(-1, 2); e = max(1.0, float(np.ceil(np.abs(uv).max())))
        o = np.zeros(len(l), [('u', '<i2'), ('v', '<i2'), ('c', '<u2'), ('p', '<i2', 3)]); o['u'], o['v'] = np.round(uv[:, 0] / e * 32767), np.round(uv[:, 1] / e * 32767); o['p'] = np.round((A[:, 2:] - c) / r * 32767)
        o['c'] = np.minimum(31, ((C & 255) + 4) >> 3) | np.minimum(63, (((C >> 8) & 255) + 2) >> 2) << 5 | np.minimum(31, (((C >> 16) & 255) + 4) >> 3) << 11
        f.write(struct.pack('<2If', (mid % LOD_BASE) | ((mid // LOD_BASE) << 16) | 0x80000000, len(l), e * 32768 / 32767)); f.write(o.tobytes()); tot_tri += len(l) // 3
    return reste
