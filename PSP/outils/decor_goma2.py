"""Goma « ville moderne » (27/12, d'après les images de dev). Exécuté dans construire_monde.py juste après decor_goma.py ; MAKILA_GOMA=peinte redonne la carte du 24/12.
   Textures : outils/ville/textures_ville.py (decors/ville). Lointain (volcan, collines, lac, faubourgs) : outils/ville/lointain.py et src/lointain.c.
   Restent en place : les 149 bâtiments (mêmes murs, mêmes collisions), les étals, les troncs, les poteaux et les points de mission.
   Collisions ajoutées : mur « Ville de Goma », station-service, tour et barrières du checkpoint, étals neufs, lampadaires, palmiers, rive du lac."""
_sys.path.insert(0, os.path.join(RACINE, 'outils', 'ville'))
from textures_ville import PLANCHES
_dv2 = os.path.join(RACINE, 'decors', 'ville'); _f2 = lambda n: os.path.join(_dv2, n + '.png'); rnd_v2 = random.Random(1977)
_g2 = {'sol': ('sol', 'teinte', 256, 3.0), 'brique': ('brique', 'couleur_p', 256, 2.0), 'enduit': ('mur', 'teinte', 256, 3.6), 'bois': ('bois', 'couleur_p', 128, 1.8), 'tole': ('tole', 'couleur_p', 256, 2.6), 'tole_rouille': ('tole_rouille', 'couleur_p', 256, 2.6), 'ouvertures': ('ouvertures', 'planche', 512, 1.0), 'route': ('route', 'sol', 256, 5.0)}
MATERIAUX[:] = [(m[0], _f2(_g2[m[0]][0]), *_g2[m[0]][1:]) if m[0] in _g2 else m for m in MATERIAUX if m[0] not in ('feuilles', 'feuilles_sombre', 'touffe', 'taches')]
MATERIAUX += [('trottoir', _f2('trottoir'), 'sol', 256, 2.6), ('terre', _f2('terre'), 'sol', 256, 1.0), ('marquages', _f2('marquages'), 'sol', 512, 1.0)] + [('soleil_%d' % k, '', 'soleil', 512, 1.0) for k in range(4)]
MATERIAUX += [('fac_mod', _f2('fac_moderne'), 'planche', 512, 1.0), ('fac_pop', _f2('fac_populaire'), 'planche', 512, 1.0), ('parpaing', _f2('parpaing'), 'couleur_p', 256, 1.6), ('pierre', _f2('pierre'), 'couleur_p', 256, 2.2), ('panneaux', _f2('panneaux'), 'planche', 512, 1.0), ('divers', _f2('divers'), 'planche', 512, 1.0),
              ('arbres', _f2('arbres'), 'vent', 512, 1.0), ('plantes', os.path.join(RACINE, 'decors', 'vegetation', 'textures', 'plantes.png'), 'vent', 256, 1.0), ('fer', _f2('fer'), 'alpha', 256, 1.0), ('herbe', _f2('herbe'), 'sol', 256, 1.0), ('camion', _f2('camion_fardc'), 'planche', 256, 1.0)]
MAT_ID.clear(); MAT_INFO.clear(); MAT_ID.update({m[0]: i + 1 for i, m in enumerate(MATERIAUX)}); MAT_INFO.update({m[0]: m for m in MATERIAUX}); NOMS_MAT = {i: n for n, i in MAT_ID.items()}; assert len(MATERIAUX) < LOD_BASE and MAT_ID['chaume'] == 7
_vg = open(os.path.join(RACINE, 'outils', 'decor_vegetation.py')).read(); exec(_vg[_vg.index('def texture_vent('):_vg.index('PLANTES = {}')])
AMB, DIF, OMBRE_K = 0.68, 0.80, 1.0; TEINTE_SOLEIL = np.array([1.06, 1.01, 0.92]); TEINTE_CIEL = np.array([0.96, 1.0, 1.03]); TEINTE_ZONE_FORCE = np.array([1.0, 1.0, 1.0]); POUSSIERE = (160, 126, 90)
CREPI = (222, 214, 196); BRIQUE = (150, 92, 66); PEINTURES = [(232, 226, 208), (176, 200, 208), (206, 214, 180), (226, 196, 176), (230, 212, 152), (206, 208, 208)]
MATS_DECOUPE2 = ('fac_mod', 'fac_pop', 'parpaing', 'pierre', 'panneaux', 'divers')

# ================================================================ outils
def _sep2(grp): return {(mid, 0 if MAT_INFO.get(NOMS_MAT.get(mid % LOD_BASE), (0, 0, ''))[2] in ('ombre', 'sol', 'soleil') else 1): l for mid, l in grp.items()}
_separer = _sep2
def uvc(pl, n, m=.8):
    x0, y0, x1, y1 = PLANCHES[pl][n]; t = 256 if pl == 'fer' else 512; return (x0 + m) / t, (y0 + m) / t, (x1 - m) / t, (y1 - m) / t
def carre(g, q, mat, uv, c=(255, 255, 255), rv=False, k4=None):
    """quadrilatère (bas gauche, bas droite, haut droite, haut gauche vus de face) ; uv = (u0, v haut, u1, v bas) ; k4 : clarté par coin"""
    q = [np.asarray(p, float) for p in q]; n = np.cross(q[1] - q[0], q[2] - q[0]); l = np.linalg.norm(n)
    if l < 1e-9: return
    n /= l; u0, v0, u1, v1 = uv; U = [(u0, v1), (u1, v1), (u1, v0), (u0, v0)]; e = eclaire(c, n); K = [abgr(tuple(min(255, int(v * k)) for v in e)) for k in (k4 or (1, 1, 1, 1))]
    for t in ((0, 1, 2), (0, 2, 3)): g.tri_uv([q[i] for i in t], [U[i] for i in t], [K[i] for i in t], mat)
    if rv: carre(g, [q[1], q[0], q[3], q[2]], mat, (u1, v0, u0, v1), c, False, [k4[i] for i in (1, 0, 3, 2)] if k4 else None)
def pav(g, P, x0, x1, y0, y1, z0, z1, mat, uv=None, c=(255, 255, 255), faces='avdgh', rep=None):
    """pavé ; uv : case (planche, nom) étirée sur chaque face, ou rep : mètres par répétition"""
    F = {'v': ((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)), 'a': ((x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)), 'd': ((x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)), 'g': ((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)), 'h': ((x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)), 'b': ((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1))}
    for f in faces:
        q = F[f]; w = math.dist(q[0], q[1]); h = math.dist(q[1], q[2]); carre(g, [P(*p) for p in q], mat, uvc(*uv) if uv else (0, 0, w / rep, h / rep), c)
def tige(g, a, b, r0, r1, n, mat, c, uvm=1.0, bout=False):
    """tube conique de a à b (repère du monde)"""
    a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.linalg.norm(d); d /= L; u = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)); u /= np.linalg.norm(u); v = np.cross(d, u)
    pts = [(math.cos(t) * u + math.sin(t) * v) for t in np.arange(n) * 2 * math.pi / n]
    for k in range(n):
        p, q = pts[k], pts[(k + 1) % n]; Q = [a + p * r0, a + q * r0, b + q * r1, b + p * r1]; m = (p + q) / 2
        if np.dot(np.cross(Q[1] - Q[0], Q[2] - Q[0]), m) < 0: Q = [Q[1], Q[0], Q[3], Q[2]]
        if mat is None: g.quad(*Q, c, mat=None)
        else: carre(g, Q, mat, (k / n * uvm, 0, (k + 1) / n * uvm, L * uvm / 1.5), c)
def colle(x, z, l, L, nom, a=0.0, y=.045, c=(255, 255, 255), lods=(1,), pas_=3.2):
    """marque peinte ou tache posée au sol ; L le long de l'axe a (degrés, 0 = vers +z)"""
    th = math.radians(a); cs, sn = math.cos(th), math.sin(th); u0, v0, u1, v1 = uvc('marquages', nom); n = max(1, int(math.ceil(L / pas_))); anc = objets.lod
    for objets.lod in lods:
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n; q = []
            for s, t in ((-.5, t1), (.5, t1), (.5, t0), (-.5, t0)): dx, dz = s * l, (t - .5) * L; q.append((x + dx * cs + dz * sn, y, z - dx * sn + dz * cs))
            carre(objets, q, 'marquages', (u0, v0 + (v1 - v0) * t0, u1, v0 + (v1 - v0) * t1), c)
    objets.lod = anc
def ombre_portee(*a, **k): pass                                                  # ombres au sol : calculées pour toute la ville (ombres_goma2)
def ombre_sol(*a, **k): pass
def ombre_arbre(*a, **k): pass
def boite_col(x, z, hx, hz, yaw=0.0, h=2.0): th = math.radians(yaw); boites.append((x, z, hx, hz, math.cos(th), math.sin(th), h)); emprises.append((x, z, math.hypot(hx, hz)))

# ================================================================ immeubles : travées de 3,2 m tirées des planches de façades
T_MOD = {'fen': [0, 1, 2], 'bande': [3], 'loggia': [4], 'plein': [5, 14], 'petite': [6], 'esc': [7], 'vitrine': [8, 9], 'rideau': [10, 11], 'porte': [12], 'barreaux': [13], 'mur': [14], 'haut': [15]}
T_POP = {'fen': [0, 1, 2, 3], 'bande': [2], 'loggia': [6], 'plein': [4, 5], 'petite': [2], 'esc': [4], 'vitrine': [10, 11], 'rideau': [8, 9], 'porte': [12, 13], 'barreaux': [2], 'mur': [4], 'haut': [15]}
MURS_MOD = [(255, 253, 244), (250, 246, 236), (244, 246, 244), (255, 248, 230), (236, 234, 226), (255, 250, 236)]; MURS_POP = [(255, 250, 238), (250, 224, 186), (214, 232, 236), (238, 206, 186), (252, 232, 176), (226, 236, 210), (240, 240, 236), (216, 206, 192)]
ENS = ['e_alim', 'e_pharma', 'e_coif', 'e_quinc', 'e_cred', 'e_hotel', 'e_resto', 'e_banque']
def tuile(n, m=1.0): j, i = divmod(n, 4); return ((i * 128 + m) / 512, (j * 128 + m) / 512, ((i + 1) * 128 - m) / 512, ((j + 1) * 128 - m) / 512)
def immeuble2(g, P, w, d, etages, m, style, R):
    ht = etages * ETAGE; T = T_MOD if style == 'fac_mod' else T_POP; ina = 'inacheve' in m; pente = 'toit_rouge' in m or m.startswith('maison_1'); c = R.choice(MURS_MOD if style == 'fac_mod' else MURS_POP); beton = tuple(int(v * .86) for v in (226, 222, 212)); anc = g.lod
    boutiques = w > 10 and not any(q in m for q in ('salon', 'interieur')) or 'boutique' in m; bande = R.random() < .3; pat = [R.choice(['fen', 'fen', 'loggia', 'petite']) if style == 'fac_mod' else R.choice(['fen', 'fen', 'fen', 'loggia']) for _ in range(8)]; fen = R.choice(T['fen']); haut = 0 if pente else .8
    for k, (F, W) in enumerate(faces(P, w, d)):
        n = max(2, int(round(W / ETAGE))); p = W / n
        for e in range(etages):
            for q in range(n):
                u0, u1 = -W / 2 + q * p, -W / 2 + (q + 1) * p; y0 = e * ETAGE; cote = k in (1, 3)
                if e == 0: t = ('porte' if q == n // 2 and not boutiques else R.choice(['vitrine', 'rideau', 'vitrine', 'rideau', 'porte']) if boutiques else R.choice(['barreaux', 'fen'])) if k == 0 else R.choice(['mur', 'barreaux', 'plein', 'mur']) if cote else R.choice(['mur', 'porte', 'barreaux', 'mur'])
                elif k == 0: t = 'bande' if bande else pat[q % 8]
                elif cote: t = 'esc' if q == 0 and n > 2 and k == 1 else 'fen' if (q + e) % 2 == 0 or W < 9 else 'plein'
                else: t = R.choice(['fen', 'petite', 'fen'])
                if ina: t = R.choice(['mur', 'fen', 'mur'])
                i = fen if t == 'fen' and R.random() < .72 else R.choice(T[t])
                if ina: i = 14 if style == 'fac_pop' and t == 'mur' else 7 if t == 'fen' else i
                carre(g, rect4(F, u0, u1, y0, y0 + ETAGE, 0), style, tuile(i), c)
        carre(g, rect4(F, -W / 2, W / 2, -1.2, 0, 0), 'enduit', (0, 0, W / 3.6, .33), (150, 142, 130))
        if not pente and not ina:
            for q in range(n): carre(g, rect4(F, -W / 2 + q * p, -W / 2 + (q + 1) * p, ht, ht + haut, 0), style, (tuile(15)[0], tuile(15)[1], tuile(15)[2], tuile(15)[1] + .25 * haut / ETAGE), c)
            for e_ in (0, -.22): pass
            bloc(g, F, -W / 2 - .12, W / 2 + .12, ht + haut - .02, ht + haut + .12, -.25, .12, beton)
        g.lod = 1
        for e in range(1, etages + (1 if ina or pente else 0)): bloc(g, F, -W / 2 - .02, W / 2 + .02, e * ETAGE - .24, e * ETAGE, 0, .14, tuple(int(v * q / 255) for v, q in zip(beton, c)), dessous=True, bouts=False)
        if k == 0:
            for q in range(n + 1):                                              # poteaux du rez-de-chaussée et pilastres
                u = -W / 2 + q * p; bloc(g, F, u - .16, u + .16, 0, ht - .24 if style == 'fac_mod' and q % 2 == 0 else ETAGE - .24, 0, .12, tuple(int(v * q_ / 255) for v, q_ in zip(beton, c)), dessous=False)
            for q in range(n):
                u = -W / 2 + (q + .5) * p
                if boutiques and not ina and R.random() < .62: s = R.choice(ENS); x0, y0, x1, y1 = uvc('panneaux', s); l = min(p / 2 - .15, 1.45); bloc(g, F, u - l, u + l, 2.62, 3.16, .05, .2, (120, 116, 110), dessous=True); carre(g, rect4(F, u - l, u + l, 2.62, 3.16, .215), 'panneaux', (x0, y0, x1, y1), (250, 250, 250))
                if boutiques and not ina and R.random() < .35: uv = uvc('divers', R.choice(['auvent', 'vert'])); carre(g, [F(u - p / 2 + .1, 2.18, 1.3), F(u + p / 2 - .1, 2.18, 1.3), F(u + p / 2 - .1, 2.6, .1), F(u - p / 2 + .1, 2.6, .1)], 'divers', uv, (250, 250, 250), True)
            if not ina and not bande:                                           # balcons
                for e in range(1, etages):
                    for q in range(n):
                        if pat[q % 8] != 'loggia': continue
                        a, b, y = -W / 2 + q * p + .1, -W / 2 + (q + 1) * p - .1, e * ETAGE; bloc(g, F, a, b, y - .14, y + .02, .1, 1.0, beton)
                        for s0, s1, z0, z1 in ((a, b, 1.0, 1.0), (a, a, .1, 1.0), (b, b, 1.0, .1)): carre(g, [F(s0, y, z0), F(s1, y, z1), F(s1, y + .95, z1), F(s0, y + .95, z0)], 'fer', uvc('fer', 'grille'), (255, 255, 255))
        g.lod = anc
    Pq = lambda x0, x1, z0, z1, y: (P(x0, y, z1), P(x1, y, z1), P(x1, y, z0), P(x0, y, z0))
    if pente: DEFAUT[0] = 'enduit'; toit_4pans(g, P, w, d, ht, 1.5, TOLE_ROUILLE, .6); g.quad(*[P(x, ht - .02, z) for x, z in ((-w / 2 - .6, -d / 2 - .6), (w / 2 + .6, -d / 2 - .6), (w / 2 + .6, d / 2 + .6), (-w / 2 - .6, d / 2 + .6))], (110, 90, 72), mat='bois')
    else: g.quad(*Pq(-w / 2, w / 2, -d / 2, d / 2, ht + .01), (168, 162, 150), mat='enduit')
    if ina:
        for x in np.linspace(-w / 2 + .2, w / 2 - .2, 4):
            for z in (-d / 2 + .2, 0, d / 2 - .2):
                h_ = R.choice([.5, 1.2, 1.8]); pav(g, P, x - .16, x + .16, ht, ht + h_, z - .16, z + .16, 'enduit', None, beton, rep=3.6); g.lod = 1
                for a, b in ((-.1, -.1), (.1, .1)): tige(g, P(x + a, ht + h_, z + b), P(x + a + R.uniform(-.1, .1), ht + h_ + .8, z + b), .015, .012, 3, None, (112, 66, 44))
                g.lod = anc
        pav(g, P, -w / 2 + .3, w * R.uniform(-.1, .2), ht, ht + R.uniform(.8, 1.8), d / 2 - .3, d / 2 - .1, 'parpaing', rep=1.6)
    elif not pente:
        sx, sz = R.choice((-1, 1)), R.choice((-1, 1)); cx, cz = sx * w * .24, sz * d * .2; pav(g, P, -cx - 1.4, -cx + 1.4, ht, ht + 2.3, -cz - 1.2, -cz + 1.2, 'enduit', None, c, rep=3.6); pav(g, P, -cx - 1.6, -cx + 1.6, ht + 2.3, ht + 2.42, -cz - 1.4, -cz + 1.4, 'enduit', None, beton, 'avdghb', rep=3.6)
        for a in (-.5, .5): pav(g, P, cx + a - .07, cx + a + .07, ht, ht + 1.1, cz - .6, cz + .6, 'enduit', None, beton, rep=3.6)
        tc = R.choice([(40, 42, 46), (34, 84, 150), (40, 42, 46)]); cylindre(g, P, .74, ht + 1.1, ht + 2.6, 10, tc, cx, cz); cone(g, P, .74, ht + 2.6, ht + 2.85, 10, tc, cx, cz); tige(g, P(-cx, ht + 2.4, -cz), P(-cx, ht + 5.2, -cz), .04, .03, 3, None, (120, 120, 122))
        g.lod = 1; [pav(g, P, -cx - l, -cx + l, ht + y, ht + y + .04, -cz - .02, -cz + .02, 'enduit', None, (150, 150, 150), rep=3.6) for y, l in ((4.9, .5), (4.6, .7), (4.3, .9))]; g.lod = anc
    return ht
POP_VILLE = ('maison_r1_salon', 'maison_r2_interieur', 'maison_boutique_r1', 'maison_etage_interieur', 'rangee_boutiques', 'immeuble_r2_ocre', 'immeuble_r2_inacheve', 'immeuble_r2_toit_rouge')
def immeuble_goma(g, P, w, d, hb, etages, m, ancien): return immeuble2(g, P, w, d, etages, m, 'fac_pop' if m in POP_VILLE or m == 'immeuble_r3_jaune' and rnd_v2.random() < .5 else 'fac_mod', rnd_v2)

# ================================================================ maisons : brique, parpaing, crépi, planches ; toits de tôle rouillée
maison_goma1 = maison
def porte_fen(g, F, nom, u0, u1, y0, y1):
    """ouverture en creux : cadre de béton en relief autour de l'image"""
    anc = g.lod; ouverture(g, F, nom, u0, u1, y0, y1, .03); g.lod = 1; b = (196, 188, 172); e = .10
    for a in ((u0 - e, u0, y0, y1 + e), (u1, u1 + e, y0, y1 + e), (u0, u1, y1, y1 + e)): bloc(g, F, *a, 0, .09, b, dessous=True)
    if y0 > .2: bloc(g, F, u0 - .16, u1 + .16, y0 - .09, y0, 0, .17, b)
    g.lod = anc
def toit2(g, P, w, d, h, hf, mat, deb=.55, pignon=None):
    """deux pans de tôle à rives débordantes, planche de rive, chevrons visibles dessous"""
    x0, x1 = -w / 2 - deb * .7, w / 2 + deb * .7; zb = d / 2 + deb; yb = h - deb * hf / (d / 2); L = math.hypot(zb, hf + deb * hf / (d / 2)); R_ = 2.6
    for s in (-1, 1): a, b = (x0, x1) if s > 0 else (x1, x0); q = [P(a, yb, s * zb), P(b, yb, s * zb), P(b, h + hf, 0), P(a, h + hf, 0)]; carre(g, q, mat, (0, 0, (x1 - x0) / R_, L / R_), (246, 244, 238)); carre(g, [q[1], q[0], q[3], q[2]], 'bois', (0, 0, (x1 - x0) / 1.8, L / 1.8), (120, 108, 96)); anc = g.lod; g.lod = 1; carre(g, [P(a, yb - .13, s * zb), P(b, yb - .13, s * zb), P(b, yb + .02, s * zb), P(a, yb + .02, s * zb)], 'bois', (0, 0, 2, .08), (200, 190, 180)); g.lod = anc
    if pignon:
        mt, c, rep = pignon
        for s in (-1, 1):
            t = [P(s * w / 2, h, s * d / 2), P(s * w / 2, h, -s * d / 2), P(s * w / 2, h + hf, 0)]; n = np.cross(np.subtract(t[1], t[0]), np.subtract(t[2], t[0])); n = n / np.linalg.norm(n); k = abgr(eclaire(c, n)); g.tri_uv(t, [(0, 0), (d / rep, 0), (d / 2 / rep, -hf / rep)], (k,) * 3, mt)
MURS2 = {'maison_03_briques_tole': 'brique', 'maison_08_cuisine_exterieure': 'brique', 'maison_07_longue_adobe': 'parpaing', 'maison_04_crepie_veranda': 'enduit', 'maison_05_planches_appentis': 'bois', 'maison_10_endommagee': 'parpaing', 'maison_06_boutique': 'enduit'}
def maison(g, o, y0):
    m = o.get('model', ''); h_col = maison_goma1(NullGeo(), o, y0)                 # mêmes tirages qu'avant : le reste de la carte ne bouge pas
    if isinstance(g, NullGeo): return h_col
    w, d = o.get('emprise', [8.0, 7.0]); w *= .9; d *= .9; P = repere(o['x'] - CX, o['z'] - CZ, o.get('yaw', 0.0), y0); R = rnd_v2; DEFAUT[0] = 'enduit'
    if m in ('maison_11_etage_balcon', 'maison_12_boutique_etage'): immeuble2(g, P, w, d, 2, m, 'fac_pop', R); return h_col
    mat = MURS2.get(m) or R.choice(['parpaing', 'enduit', 'brique', 'parpaing']); rep = {'brique': 2.0, 'parpaing': 1.6, 'enduit': 3.6, 'bois': 1.8}[mat]; c = {'brique': (250, 246, 240), 'parpaing': (250, 244, 232), 'bois': (230, 220, 208)}.get(mat) or R.choice(PEINTURES); h = 2.85; anc = g.lod; FF = faces(P, w, d)
    for k, (F, W) in enumerate(FF):
        carre(g, rect4(F, -W / 2, W / 2, .35, h, 0), mat, (0, 0, W / rep, (h - .35) / rep), c); carre(g, rect4(F, -W / 2, W / 2, -1.2, .35, .05), 'enduit', (0, 0, W / 3.6, .43), (142, 132, 118)); g.lod = 1; bloc(g, F, -W / 2 - .05, W / 2 + .05, .28, .35, 0, .05, (150, 142, 128), dessous=False, bouts=False)
        if mat in ('brique', 'parpaing'):                                       # chaînages d'angle et linteau de béton
            for s in (-1, 1): bloc(g, F, *sorted((s * W / 2 + s * .03, s * W / 2 - s * .22)), .35, h, 0, .03, (178, 170, 156), dessous=False, bouts=False)
            bloc(g, F, -W / 2, W / 2, 2.42, 2.56, 0, .03, (178, 170, 156), dessous=False, bouts=False)
        g.lod = anc; n = max(2, int(round(W / 2.9))); f = R.choice(['f_barreaux', 'f_volets', 'f_rideau', 'f_barreaux'])
        if m == 'maison_06_boutique' and k == 0:
            for q in range(3): u = (q - 1) * W / 3; porte_fen(g, F, 'rideau_fer' if q != 1 else 'p_vitre', u - (W / 6 - .25 if q != 1 else .5), u + (W / 6 - .25 if q != 1 else .5), .05, 2.35)
            s = R.choice(ENS[:5]); bloc(g, F, -W / 2 + .3, W / 2 - .3, 2.75, 3.4, .05, .18, (120, 116, 110)); carre(g, rect4(F, -2.6, 2.6, 2.77, 3.38, .2), 'panneaux', uvc('panneaux', s), (250, 250, 250)); carre(g, [F(-W / 2, 2.3, 1.9), F(W / 2, 2.3, 1.9), F(W / 2, 2.7, 0), F(-W / 2, 2.7, 0)], 'tole_rouille', (0, 0, W / 2.6, .75), (250, 246, 240), True)
            for s in (-1, 1): pav(g, P, s * (W / 2 - .15) - .05, s * (W / 2 - .15) + .05, 0, 2.32, d / 2 + 1.75, d / 2 + 1.85, 'divers', ('divers', 'poteau'), faces='avdg')
            continue
        for q in range(n):
            u = -W / 2 + (q + .5) * W / n
            if k == 0 and q == n // 2: porte_fen(g, F, R.choice(['p_fer', 'p_bois', 'p_fer']), u - .5, u + .5, .05, 2.15); g.lod = 1; bloc(g, F, u - .7, u + .7, -.1, .1, 0, .6, (160, 152, 138)); g.lod = anc
            elif k == 2 and q % 2: continue
            elif m == 'maison_10_endommagee' and R.random() < .7: porte_fen(g, F, 'f_cassee', u - .6, u + .6, 1.0, 2.1)
            else: porte_fen(g, F, f, u - .58, u + .58, 1.02, 2.12)
    tm = R.choice(['tole_rouille', 'tole_rouille', 'tole'])
    if m in ('maison_05_planches_appentis', 'maison_06_boutique'):
        hf = .8; q = [P(-w / 2 - .5, h - .08, d / 2 + .5), P(w / 2 + .5, h - .08, d / 2 + .5), P(w / 2 + .5, h + hf, -d / 2 - .4), P(-w / 2 - .5, h + hf, -d / 2 - .4)]; carre(g, q, tm, (0, 0, (w + 1) / 2.6, d / 2.6), (246, 244, 238)); carre(g, [q[1], q[0], q[3], q[2]], 'bois', (0, 0, 4, 4), (120, 108, 96)); F = FF[2][0]; carre(g, rect4(F, -w / 2, w / 2, h, h + hf - .02, 0), mat, (0, 0, w / rep, hf / rep), c)
        for s in (-1, 1):
            t = [P(s * w / 2, h, s * d / 2), P(s * w / 2, h, -s * d / 2), P(s * w / 2, h + hf, -d / 2)]; n_ = np.cross(np.subtract(t[1], t[0]), np.subtract(t[2], t[0])); kk = abgr(eclaire(c, n_ / np.linalg.norm(n_))); g.tri_uv(t, [(0, 0), (d / rep, 0), (d / rep if s > 0 else 0, -hf / rep)], (kk,) * 3, mat)
    elif m == 'maison_10_endommagee':
        q = [P(-w / 2 - .4, h, d / 2 + .4), P(w * .12, h, d / 2 + .4), P(w * .05, h + 1.2, 0), P(-w / 2 - .4, h + 1.2, 0)]; carre(g, q, 'tole_rouille', (0, 0, 2, 1.4), (220, 210, 200), True)
        for x in np.linspace(-w / 2 + .3, w / 2 - .3, 5): tige(g, P(x, h, -d / 2), P(x, h + 1.2, 0), .06, .05, 4, 'divers', (150, 130, 110), .1)
    else: toit2(g, P, w, d, h, 1.25 + R.uniform(-.1, .35), tm, pignon=(mat, c, rep))
    if m == 'maison_04_crepie_veranda':
        for x in (-w / 2 + .3, 0.0, w / 2 - .3): pav(g, P, x - .08, x + .08, 0, 2.5, d / 2 + 1.9, d / 2 + 2.06, 'divers', ('divers', 'poteau'), faces='avdg')
        carre(g, [P(-w / 2 - .3, 2.42, d / 2 + 2.3), P(w / 2 + .3, 2.42, d / 2 + 2.3), P(w / 2 + .3, 2.8, d / 2), P(-w / 2 - .3, 2.8, d / 2)], tm, (0, 0, w / 2.6, .9), (240, 236, 228), True)
    g.lod = anc; return h_col

# ================================================================ arbres : tronc ramifié et bouquets de feuillage photographiés
arbre_goma1 = arbre
VERTS = [(236, 244, 214), (214, 232, 196), (250, 248, 206), (226, 238, 200)]
def bouquet(g, c, t, nom, n_, k, col, r=None):
    """carte de feuillage centrée en c, de taille t, tournée vers n_ (vue des deux côtés) ; plus claire en haut"""
    n_ = np.array(n_, float); n_ /= np.linalg.norm(n_); u = np.cross((0, 1, 0), n_); u = u / np.linalg.norm(u) if np.linalg.norm(u) > .05 else np.array([1.0, 0, 0]); v = np.cross(n_, u); a = r or 0; u, v = u * math.cos(a) + v * math.sin(a), v * math.cos(a) - u * math.sin(a); tx, ty = t if isinstance(t, tuple) else (t, t); c = np.array(c, float); x0, y0, x1, y1 = uvc('arbres', nom, 1.5)
    q = [c - u * tx / 2 - v * ty / 2, c + u * tx / 2 - v * ty / 2, c + u * tx / 2 + v * ty / 2, c - u * tx / 2 + v * ty / 2]; cc = [abgr(tuple(min(255, int(w_ * k * (.62 + .46 * min(1, max(0, .5 + (p[1] - c[1]) / max(.1, ty)))))) for w_ in col)) for p in q]; g.carte(q, cc, 'arbres', ((x0, y1), (x1, y1), (x1, y0), (x0, y0)))
def feuillu2(g, x, y, z, s, R, large=1.0):
    H = R.uniform(2.3, 3.1) * s; rr = 2.5 * s * large; hh = 1.9 * s; col = R.choice(VERTS); cy = y + H + hh * .75; anc = g.lod; a0 = R.uniform(0, 6.28); top = np.array([x + R.uniform(-.2, .2), y + H, z + R.uniform(-.2, .2)]); br = (132, 116, 98); nom = R.choice(['touffe_a', 'touffe_b', 'touffe_a'])
    g.lod = 1; tige(g, (x, y - .2, z), (x * .6 + top[0] * .4, y + H * .4, z * .6 + top[2] * .4), .26 * s, .17 * s, 6, 'ecorce', br); tige(g, (x * .6 + top[0] * .4, y + H * .4, z * .6 + top[2] * .4), top, .17 * s, .13 * s, 6, 'ecorce', br)
    for k in range(4): a = a0 + k * 1.57 + R.uniform(-.3, .3); tige(g, top, (x + math.cos(a) * rr * .55, cy + R.uniform(-.2, .5) * s, z + math.sin(a) * rr * .55), .10 * s, .04 * s, 4, 'ecorce', br)
    nb = 18; lobes = [(R.uniform(0, 6.28), R.uniform(.12, .34)) for _ in range(3)]; b0 = R.uniform(.9, 1.1)
    for k in range(nb):                                                        # enveloppe : bouquets tournés vers l'extérieur
        e = 1 - 2 * (k + .5) / nb; e = e * .82 + .18; a = a0 + k * 2.39996; q = math.sqrt(max(0, 1 - e * e)); d_ = np.array([math.cos(a) * q, e, math.sin(a) * q]); c = np.array([x + d_[0] * rr * .62, cy + d_[1] * hh * .62, z + d_[2] * rr * .62]); lum = .62 + .40 * max(0, float(d_ @ SOLEIL)) + .10 * e; f_ = b0 * (.80 + sum(h_ * max(0, math.cos(a - w_)) ** 2 for w_, h_ in lobes)) * R.uniform(.88, 1.12); c = np.array([x, cy, z]) + (c - np.array([x, cy, z])) * np.array([f_, .75 + .3 * f_, f_])
        bouquet(g, c, (rr * R.uniform(.95, 1.15), hh * R.uniform(1.05, 1.3)), nom, d_ * (1, .55, 1) + (R.uniform(-.25, .25), 0, R.uniform(-.25, .25)), lum, col, R.uniform(-.5, .5))
    g.lod = 2; tige(g, (x, y - .2, z), (x, cy, z), .24 * s, .12 * s, 3, 'ecorce', br)
    for k in range(3): a = a0 + k * 1.047; bouquet(g, (x, cy, z), (rr * 2.15, hh * 2.1), nom, (math.cos(a), 0, math.sin(a)), .92, col)
    bouquet(g, (x, cy + .1, z), (rr * 2, rr * 2), nom, (.05, 1, .05), 1.0, col); g.lod = anc
def palmier2(g, x, y, z, s, R):
    H = R.uniform(5.6, 7.4) * s; px, pz = R.uniform(-.5, .5) * s, R.uniform(-.5, .5) * s; anc = g.lod; pt = lambda t: np.array([x + px * t * t, y - .2 + (H + .2) * t, z + pz * t * t]); n = 5; br = (150, 134, 112)
    for lod, nt, ns in ((1, 5, 7), (2, 1, 3)):
        g.lod = lod
        for k in range(nt): r = lambda t: (.21 - .09 * t + (.09 if t == 0 else 0)) * s; tige(g, pt(k / nt), pt((k + 1) / nt), r(k / nt), r((k + 1) / nt), ns, 'ecorce', br)
    c = pt(1.0); x0, y0, x1, y1 = uvc('arbres', 'palme', 1.5); nb = 17
    for lod, seg in ((1, 3), (2, 1)):
        g.lod = lod
        for k in range(nb):
            if lod == 2 and k % 2: continue
            a = k * 2.39996; e0 = 1.05 - 1.35 * k / nb; L = 2.9 * s * (.85 + .15 * math.sin(k * 7.0)); w = .62 * s * (1.35 if lod == 2 else 1); d_ = np.array([math.cos(a), 0, math.sin(a)]); u = np.array([-math.sin(a), 0, math.cos(a)]); pts = [c.copy()]; e = e0
            for q in range(seg): pts.append(pts[-1] + (d_ * math.cos(e) + np.array([0, math.sin(e), 0])) * L / seg); e -= 1.75 / seg
            for q in range(seg):
                t0, t1 = q / seg, (q + 1) / seg; b0, b1 = pts[q], pts[q + 1]; up = np.cross(u, b1 - b0); up = up / np.linalg.norm(up); up = up if up[1] > 0 else -up
                for sg in (1, -1):                                              # deux ailes en V, comme une vraie palme
                    o0 = u * sg * w * .95 - np.array([0, w * .42, 0]); lum = .80 + .25 * max(0, float(up @ SOLEIL)) - .18 * (e0 < 0); cc = [abgr(tuple(min(255, int(v * lum * f)) for v in (238, 244, 208))) for f in (1.08, 1.08, .78, .78)]; ym = y0 + (y1 - y0) * .30
                    Q = [b0, b1, b1 + o0, b0 + o0]; g.carte(Q, cc, 'arbres', ((x0 + (x1 - x0) * t0, ym), (x0 + (x1 - x0) * t1, ym), (x0 + (x1 - x0) * t1, y1 if sg > 0 else y1), (x0 + (x1 - x0) * t0, y1)))
    g.lod = anc
def bananier2(g, x, y, z, s, R):
    anc = g.lod
    for q in range(R.choice([2, 3, 3])):
        a_ = R.uniform(0, 6.28); X, Z = x + math.cos(a_) * .55 * s * (q > 0), z + math.sin(a_) * .55 * s * (q > 0); H = R.uniform(1.5, 2.4) * s; g.lod = 0; tige(g, (X, y - .1, Z), (X, y + H, Z), .15 * s, .09 * s, 5, 'ecorce', (176, 190, 116))
        for k in range(8):
            a = k * 2.39996 + q; e = 1.15 - .16 * k; L = R.uniform(1.7, 2.3) * s; w = .34 * s; d_ = np.array([math.cos(a), 0, math.sin(a)]); u = np.array([-math.sin(a), 0, math.cos(a)]); p = np.array([X, y + H - .1, Z]); lum = R.uniform(.82, 1.05); v0 = .5 if R.random() < .16 else 0
            for lod, seg in ((1, 3), (2, 1)):
                g.lod = lod; b = p.copy(); ee = e
                for i in range(seg):
                    b1 = b + (d_ * math.cos(ee) + np.array([0, math.sin(ee), 0])) * L / seg; f0, f1 = lum * (.85 + .2 * i / seg), lum * (.85 + .2 * (i + 1) / seg); cc = [abgr(tuple(min(255, int(v * f)) for v in (240, 250, 214))) for f in (f0, f1, f1, f0)]; g.carte([b - u * w, b1 - u * w, b1 + u * w, b + u * w], cc, 'plantes', ((i / seg, v0 / 2 + .245), ((i + 1) / seg, v0 / 2 + .245), ((i + 1) / seg, v0 / 2 + .005), (i / seg, v0 / 2 + .005))); b = b1; ee -= 1.5 / seg
    g.lod = anc
def touffe2(g, x, z, h, w, nom, R, lod=1, c=(236, 240, 206), planche='plantes'):
    CAS = {'herbe': (2 / 256, 134 / 256, 64 / 256, 190.5 / 256), 'seche': (2 / 256, 196 / 256, 64 / 256, 254.5 / 256), 'haute': (64 / 256, 134 / 256, 128 / 256, 254.5 / 256)}
    uv = CAS[nom] if planche == 'plantes' else uvc('arbres', nom, 1.5); y = sol(x, z) - .04; a = R.uniform(0, 3.14); anc = g.lod; g.lod = lod
    for k in range(2):
        b = a + k * 1.57; dx, dz = math.cos(b) * w / 2, math.sin(b) * w / 2; e = eclaire(c, np.array([0, 1.0, 0])); cc = [abgr(tuple(min(255, int(v * f)) for v in e)) for f in (.62, .62, 1.05, 1.05)]; g.carte([(x - dx, y, z - dz), (x + dx, y, z + dz), (x + dx, y + h, z + dz), (x - dx, y + h, z - dz)], cc, planche, ((uv[0], uv[3]), (uv[2], uv[3]), (uv[2], uv[1]), (uv[0], uv[1])))
    g.lod = anc
RIVE_Z = 149.0                                                                  # au sud : plage, puis le lac
def arbre(g, x, z, y, s, espece):
    r = arbre_goma1(Geo(), x, z, y, s, espece) if False else {'feuillu': .30, 'manguier': .34, 'eucalyptus': .24, 'palmier': .22, 'acacia': .22, 'buisson': 0}.get(espece, .3) * min(1.3, s)
    if g is not objets or z > RIVE_Z: return 0 if z > RIVE_Z else r
    R = rnd_v2
    if espece == 'buisson': touffe2(g, x, z, 1.5 * s, 1.9 * s, R.choice(['touffe_a', 'touffe_c', 'haie']), R, 0, planche='arbres', c=(226, 236, 200)); return 0
    if espece == 'palmier': (palmier2 if R.random() < .55 else bananier2)(g, x, y, z, s, R)
    else: feuillu2(g, x, y, z, min(1.5, s * (1.25 if espece == 'manguier' else 1.1)), R, 1.2 if espece in ('manguier', 'acacia') else 1.0)
    return r

# ================================================================ marché : parasols, tables de bois, fruits
def etal2(g, P, R, coul=None):
    anc = g.lod; co = coul or R.choice(['parasol_bleu', 'parasol_rouge', 'parasol_multi', 'parasol_jaune'])
    pav(g, P, -1.45, 1.45, .74, .84, -.68, .68, 'divers', ('divers', 'planches'), faces='avdghb'); g.lod = 1
    for x in (-1.32, 1.32):
        for z in (-.56, .56): pav(g, P, x - .055, x + .055, 0, .74, z - .055, z + .055, 'divers', ('divers', 'poteau'), faces='avdg')
    for z in (-.56, .56): pav(g, P, -1.32, 1.32, .30, .38, z - .03, z + .03, 'divers', ('divers', 'poteau'), faces='avh')
    fr = R.sample(['fruits_1', 'fruits_2', 'fruits_3', 'fruits_1'], 3)
    for k in range(3):                                                          # tas bombés dans des cageots
        x0 = -1.38 + k * .94; x1 = x0 + .86; pav(g, P, x0, x1, .84, .97, -.58, .58, 'divers', ('divers', 'caisse'), faces='avdg'); u0, v0, u1, v1 = uvc('divers', fr[k]); N_ = 3; hz = lambda i, j: .95 + .20 * math.sin(math.pi * i / N_) ** .7 * math.sin(math.pi * j / N_) ** .7 if 0 < i < N_ and 0 < j < N_ else .95
        for i in range(N_):
            for j in range(N_): X = lambda q: x0 + (x1 - x0) * q / N_; Z = lambda q: .58 - 1.16 * q / N_; carre(g, [P(X(i), hz(i, j), Z(j)), P(X(i + 1), hz(i + 1, j), Z(j)), P(X(i + 1), hz(i + 1, j + 1), Z(j + 1)), P(X(i), hz(i, j + 1), Z(j + 1))], 'divers', (u0 + (u1 - u0) * i / N_, v0 + (v1 - v0) * (j) / N_, u0 + (u1 - u0) * (i + 1) / N_, v0 + (v1 - v0) * (j + 1) / N_))
    for k in range(R.choice([1, 2, 3])): x = R.uniform(-1.3, 1.1); z = R.choice([.95, -1.0, 1.05]); pav(g, P, x - .3, x + .3, 0, .34, z - .2, z + .2, 'divers', ('divers', R.choice(['cageot', 'caisse', 'cageot'])), faces='avdg'); q = [P(x - .28, .33, z + .18), P(x + .28, .33, z + .18), P(x + .28, .33, z - .18), P(x - .28, .33, z - .18)]; carre(g, q, 'divers', uvc('divers', R.choice(fr)))
    g.lod = anc; r, y0, y1 = 1.95, 2.12, 2.78; X, Z = R.uniform(-.2, .2), R.uniform(-.1, .1); tige(g, P(X, 0, Z), P(X, y1, Z), .03, .03, 4, None, (190, 188, 180)); u0, v0, u1, v1 = uvc('divers', co); N_ = 8
    for k in range(N_):
        a0, a1 = k * math.pi / 4, (k + 1) * math.pi / 4; um = u0 + (u1 - u0) * (k % 4) / 4 + .001; uM = u0 + (u1 - u0) * (k % 4 + 1) / 4 - .001; p = lambda a, rr, y: P(X + math.cos(a) * rr, y, Z + math.sin(a) * rr); vm = v0 + (v1 - v0) * .84
        T_ = [p(a1, r, y0), p(a0, r, y0), P(X, y1, Z)]; n = np.cross(np.subtract(T_[1], T_[0]), np.subtract(T_[2], T_[0])); n /= np.linalg.norm(n); e = abgr(eclaire((250, 250, 250), n)); s_ = abgr(tuple(int(v * .62) for v in eclaire((250, 240, 226), np.array([0, 1.0, 0])))); g.tri_uv(T_, [(uM, vm), (um, vm), ((um + uM) / 2, v0)], (e,) * 3, 'divers'); g.tri_uv([T_[1], T_[0], T_[2]], [(um, vm), (uM, vm), ((um + uM) / 2, v0)], (s_,) * 3, 'divers')
        carre(g, [p(a1, r, y0 - .17), p(a0, r, y0 - .17), p(a0, r, y0), p(a1, r, y0)], 'divers', (uM, vm + .004, um, v1), (240, 240, 240), True)
def etal(g, o, y0):
    if isinstance(g, NullGeo): return
    etal2(g, repere(o['x'] - CX, o['z'] - CZ, o.get('yaw', 0.0), y0), rnd_v2, ['parasol_bleu', 'parasol_rouge', 'parasol_multi', 'parasol_jaune'][o.get('variante', 0) % 4]); rnd.choice([0, 1, 2, 3]); [rnd.choice([0, 1, 2, 3]) for _ in range(3)]

# ================================================================ grandes pièces
PID = lambda x, y, z: (x, y, z)
def lampadaire(g, x, z, a):
    P = repere(x, z, a, 0); c = (120, 124, 128); anc = g.lod
    for g.lod, n in ((1, 6), (2, 3)):
        tige(g, P(0, 0, 0), P(0, 6.6, 0), .09, .06, n, None, c); pts = [P(0, 6.6, 0), P(0, 7.35, .25), P(0, 7.75, .9), P(0, 7.85, 2.0)]
        for p, q in zip(pts, pts[1:]): tige(g, p, q, .05, .045, max(3, n - 2), None, c)
        boite(g, P, -.13, .13, 7.76, 7.9, 1.8, 2.6, (96, 98, 102), mat=None); g.quad(P(-.11, 7.75, 1.85), P(-.11, 7.75, 2.55), P(.11, 7.75, 2.55), P(.11, 7.75, 1.85), (250, 246, 226), True, mat=None)
    g.lod = 1; boite(g, P, -.16, .16, 0, .5, -.16, .16, (86, 88, 90), mat=None); g.lod = anc; cercles.append((x, z, .16))
def mur_pierre(g, x0, x1, z, h, ep=.36, chaperon=True):
    pav(g, PID, x0, x1, -.2, h, z - ep / 2, z + ep / 2, 'pierre', None, (250, 246, 238), 'avdg', 2.2)
    if chaperon: pav(g, PID, x0 - .05, x1 + .05, h, h + .1, z - ep / 2 - .06, z + ep / 2 + .06, 'enduit', None, (196, 188, 174), 'avdghb', 3.6)
def pilier(g, x, z, h, l=.62): pav(g, PID, x - l / 2, x + l / 2, -.2, h, z - l / 2, z + l / 2, 'pierre', None, (250, 246, 238), 'avdg', 2.2); pav(g, PID, x - l / 2 - .1, x + l / 2 + .1, h, h + .2, z - l / 2 - .1, z + l / 2 + .1, 'enduit', None, (206, 198, 184), 'avdghb', 3.6)
def grille_fer(g, x0, x1, z, y0, y1):
    n = max(1, round((x1 - x0) / 1.5)); u = uvc('fer', 'grille')
    for k in range(n): a, b = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n; carre(g, [(a, y0, z), (b, y0, z), (b, y1, z), (a, y1, z)], 'fer', u, (250, 250, 250))
def mur_ville(g):
    """nord de l'avenue, face à la station : mur de pierre de lave, panneau « VILLE DE GOMA », grille et jardin derrière"""
    z = -.1; H = 1.35; xs = [49.6, 54.6, 62.8, 67.6, 72.4]
    for a, b in zip(xs, xs[1:]): mur_pierre(g, a, b, z, H)
    for x in xs: pilier(g, x, z, 3.0 if x in (54.6, 62.8) else 2.3)
    for a, b in zip(xs, xs[1:]):
        if a != 54.6: grille_fer(g, a + .31, b - .31, z, H + .1, H + 1.15)
    a, b = 54.6 + .31, 62.8 - .31; pav(g, PID, a, b, H + .1, H + 1.72, z - .12, z + .12, 'enduit', None, (232, 226, 212), 'adgh', 3.6); pav(g, PID, a - .02, b + .02, H + 1.72, H + 1.84, z - .2, z + .2, 'enduit', None, (206, 198, 184), 'avdghb', 3.6)
    u0, v0, u1, v1 = uvc('panneaux', 'goma'); n = 3; [carre(g, [(a + (b - a) * k / n, H + .1, z + .12), (a + (b - a) * (k + 1) / n, H + .1, z + .12), (a + (b - a) * (k + 1) / n, H + 1.72, z + .12), (a + (b - a) * k / n, H + 1.72, z + .12)], 'panneaux', (u0 + (u1 - u0) * k / n, v0, u0 + (u1 - u0) * (k + 1) / n, v1)) for k in range(n)]
    boite_col((xs[0] + xs[-1]) / 2, z, (xs[-1] - xs[0]) / 2 + .3, .3, 0, 3.0); R = rnd_v2
    for x, zz, s in ((51.5, -4.2, 1.35), (59.0, -5.0, 1.6), (66.5, -4.4, 1.45), (72.0, -6.0, 1.3)): feuillu2(g, x, 0, zz, s, R, 1.15); cercles.append((x, zz, .4))
    for k in range(16): touffe2(g, 50.4 + k * 1.42, -1.2 - R.uniform(0, .8), R.uniform(1.2, 1.9), 1.9, R.choice(['haie', 'touffe_c', 'touffe_a']), R, 0, planche='arbres')
def fresque_rdc(g):
    x = 68 - 10.5 * .92 / 2 - .16; hx = 3.9; u = uvc('panneaux', 'rdc'); z0, z1 = 25 - hx, 25 + hx; y0, y1 = 3.45, 3.45 + 2 * hx * .70; n = 3
    for i in range(n):
        for j in range(2): a, b = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n; c, d = y0 + (y1 - y0) * j / 2, y0 + (y1 - y0) * (j + 1) / 2; f = lambda t, s: u[0] + (u[2] - u[0]) * t if s else u[3] + (u[1] - u[3]) * t; carre(g, [(x, c, a), (x, c, b), (x, d, b), (x, d, a)], 'panneaux', (f(i / n, 1), f((j + 1) / 2, 0), f((i + 1) / n, 1), f(j / 2, 0)))
def station(g):
    """station-service (enseigne inventée) : auvent sur quatre poteaux, quatre pompes, boutique"""
    X0, X1, Z0, Z1, Y = 49.2, 61.0, 21.4, 29.6, 4.5; bl = (244, 244, 240); R = rnd_v2
    q = [(X0, 0, Z1 + 3.5), (X1 + .6, 0, Z1 + 3.5), (X1 + .6, 0, Z0 - 1.3), (X0, 0, Z0 - 1.3)]
    pav(g, PID, X0, X1, Y, Y + .05, Z0, Z1, 'enduit', None, (214, 214, 210), 'b', 3.6); pav(g, PID, X0, X1, Y + .85, Y + .9, Z0, Z1, 'enduit', None, (190, 188, 180), 'h', 3.6); u0, v0, u1, v1 = uvc('panneaux', 'station')
    for a, b, face in (((X0, Z0), (X1, Z0), 'a'), ((X1, Z0), (X1, Z1), 'd'), ((X1, Z1), (X0, Z1), 'v'), ((X0, Z1), (X0, Z0), 'g')):
        L = math.dist(a, b); n = max(2, round(L / 3.0)); pt = lambda t, y: (a[0] + (b[0] - a[0]) * t, y, a[1] + (b[1] - a[1]) * t)
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n; uv = (u0, v0, u1, v1) if k % 2 == (0 if n % 2 else 1) else (u0 + .002, v0, u0 + .02, v1); carre(g, [pt(t1, Y), pt(t0, Y), pt(t0, Y + .9), pt(t1, Y + .9)], 'panneaux', uv, (252, 252, 252))
    for x in (51.6, 58.6):
        for z in (23.3, 27.7):
            pav(g, PID, x - .2, x + .2, 0, Y, z - .2, z + .2, 'enduit', None, bl, 'avdg', 3.6); pav(g, PID, x - .22, x + .22, 0, 1.1, z - .22, z + .22, 'divers', ('divers', 'vert'), faces='avdg'); boite_col(x, z, .25, .25, 0, 4.5)
        pav(g, PID, x - .55, x + .55, 0, .16, 22.6, 28.4, 'divers', ('divers', 'beton'), faces='avdgh')
        for z in (24.6, 26.4): pav(g, PID, x - .3, x + .3, .16, 1.75, z - .42, z + .42, 'divers', ('divers', 'pompe')); boite_col(x, z, .34, .46, 0, 1.7)
    immeuble_x = repere(54.2, 33.0, 180, 0)
    for k, (F, W) in enumerate(faces(immeuble_x, 9.0, 4.4)):
        n = 3 if W > 6 else 2
        for q_ in range(n): carre(g, rect4(F, -W / 2 + q_ * W / n, -W / 2 + (q_ + 1) * W / n, 0, 3.1, 0), 'fac_mod', tuile(8 if k == 0 and q_ != 1 else 12 if k == 0 else 14), (252, 252, 250))
        bloc(g, F, -W / 2 - .15, W / 2 + .15, 3.0, 3.5, -.1, .2, (232, 230, 222))
    P = immeuble_x; carre(g, [P(-4.5, 3.4, 2.2), P(4.5, 3.4, 2.2), P(4.5, 3.4, -2.2), P(-4.5, 3.4, -2.2)], 'enduit', (0, 0, 2, 1), (180, 176, 166)); boite_col(54.2, 33.0, 4.5, 2.2, 0, 3.5); emprises.append((55, 28, 9))
def pylone(g, x, z, H=30.0):
    """antenne de télécom rouge et blanche"""
    u0, v0, u1, v1 = uvc('fer', 'treillis', .5); n = 5; r = lambda y: 1.35 - .95 * y / H; cs = [(-1, 1), (1, 1), (1, -1), (-1, -1)]
    for k in range(n):
        y0, y1 = H * k / n, H * (k + 1) / n
        for i in range(4): a, b = cs[i], cs[(i + 1) % 4]; q = [(x + a[0] * r(y0), y0, z + a[1] * r(y0)), (x + b[0] * r(y0), y0, z + b[1] * r(y0)), (x + b[0] * r(y1), y1, z + b[1] * r(y1)), (x + a[0] * r(y1), y1, z + a[1] * r(y1))]; carre(g, q, 'fer', (u0, v0, u1, v1), (255, 255, 255))
    for y in (H - 5.5, H - 1.5):
        for i in range(3): a = i * 2.094 + .4; X, Z = x + math.cos(a) * .85, z + math.sin(a) * .85; P = repere(X, Z, -math.degrees(a) + 90, y - 1.0); boite(g, P, -.17, .17, 0, 2.0, -.08, .08, (232, 232, 230), bas=True, mat=None)
    tige(g, (x, H, z), (x, H + 3, z), .05, .03, 4, None, (200, 60, 50)); boite_col(x, z, 1.4, 1.4, 0, 6)
def sacs(g, x, z, L, a=0.0, h=1.15, ep=.75):
    P = repere(x, z, a, 0); n = max(1, round(L / 2.4)); u0, v0, u1, v1 = uvc('divers', 'sacs')
    for k in range(n):
        x0, x1 = -L / 2 + L * k / n, -L / 2 + L * (k + 1) / n
        for s in (1, -1): q = [P(x0, -.05, ep / 2), P(x1, -.05, ep / 2), P(x1, h, ep / 2 - .12), P(x0, h, ep / 2 - .12)] if s > 0 else [P(x1, -.05, -ep / 2), P(x0, -.05, -ep / 2), P(x0, h, -ep / 2 + .12), P(x1, h, -ep / 2 + .12)]; carre(g, q, 'divers', (u0, v0, u1, v1), (246, 240, 226))
        carre(g, [P(x0, h, ep / 2 - .12), P(x1, h, ep / 2 - .12), P(x1, h, -ep / 2 + .12), P(x0, h, -ep / 2 + .12)], 'divers', (u0, v0, u1, v0 + (v1 - v0) * .42), (250, 246, 236))
    for s in (1, -1): q = [P(s * L / 2, -.05, s * ep / 2), P(s * L / 2, -.05, -s * ep / 2), P(s * L / 2, h, -s * (ep / 2 - .12)), P(s * L / 2, h, s * (ep / 2 - .12))]; carre(g, q, 'divers', (u0, v0, u0 + (u1 - u0) * .34, v1), (240, 232, 216))
    boite_col(x, z, L / 2, ep / 2, a, h)
def glissiere(g, x, z, a, L=2.0):
    P = repere(x, z, a, 0); u = uvc('divers', 'glissiere')
    for s in (1, -1): F = (lambda t, y, e: P(t, y, e)) if s > 0 else (lambda t, y, e: P(-t, y, -e)); carre(g, [F(-L / 2, 0, .32), F(L / 2, 0, .32), F(L / 2, .26, .16), F(-L / 2, .26, .16)], 'divers', (u[0], u[1] + (u[3] - u[1]) * .7, u[2], u[3]), (240, 236, 230)); carre(g, [F(-L / 2, .26, .16), F(L / 2, .26, .16), F(L / 2, .85, .1), F(-L / 2, .85, .1)], 'divers', (u[0], u[1], u[2], u[1] + (u[3] - u[1]) * .7), (250, 248, 244)); carre(g, [F(L / 2, 0, .32), F(L / 2, 0, -.32), F(L / 2, .85, -.1), F(L / 2, .85, .1)], 'divers', uvc('divers', 'beton'), (240, 236, 230))
    carre(g, [P(-L / 2, .85, .1), P(L / 2, .85, .1), P(L / 2, .85, -.1), P(-L / 2, .85, -.1)], 'divers', (u[0], u[1], u[2], u[1] + .02), (250, 248, 244)); boite_col(x, z, L / 2, .32, a, .85)
def mirador(g, x, z, a):
    P = repere(x, z, a, 0); b = ('divers', 'poteau'); pl = ('divers', 'planches'); h = 4.6
    for sx in (-1, 1):
        for sz in (-1, 1): tige(g, P(sx * 1.25, -.1, sz * 1.25), P(sx * 1.0, h + 2.5, sz * 1.0), .11, .09, 4, 'ecorce', (190, 160, 128))
    for f in range(4):
        Pf = lambda u, y, e, f=f: P(*{0: (u, y, e), 1: (e, y, -u), 2: (-u, y, -e), 3: (-e, y, u)}[f])
        for y0, y1 in ((.4, 2.4), (2.4, 4.3)):
            for s in (-1, 1): tige(g, Pf(-s * 1.18, y0, 1.18), Pf(s * 1.1, y1, 1.1), .05, .05, 4, 'ecorce', (180, 150, 120))
        carre(g, [Pf(-1.35, h, 1.35), Pf(1.35, h, 1.35), Pf(1.35, h + 1.05, 1.35), Pf(-1.35, h + 1.05, 1.35)], 'divers', uvc(*pl), (236, 226, 212), True); T_ = [Pf(-1.7, h + 2.45, 1.7), Pf(1.7, h + 2.45, 1.7), P(0, h + 3.35, 0)]; n = np.cross(np.subtract(T_[1], T_[0]), np.subtract(T_[2], T_[0])); kk = abgr(eclaire((246, 240, 232), n / np.linalg.norm(n))); g.tri_uv(T_, [(0, 0), (1.3, 0), (.65, -.7)], (kk,) * 3, 'tole_rouille'); g.tri_uv([T_[1], T_[0], T_[2]], [(1.3, 0), (0, 0), (.65, -.7)], (abgr((92, 78, 66)),) * 3, 'bois')
    pav(g, P, -1.35, 1.35, h - .1, h, -1.35, 1.35, 'divers', pl, faces='avdghb'); [pav(g, P, -.28, .28, .3 + .42 * k, .36 + .42 * k, 1.36, 1.42, 'divers', b, faces='vhb') for k in range(11)]; [tige(g, P(s * .3, 0, 1.5), P(s * .3, h + .9, 1.38), .035, .035, 4, 'ecorce', (180, 150, 120)) for s in (-1, 1)]; boite_col(x, z, 1.4, 1.4, a, 6.5)
def checkpoint(g):
    """avenue, juste à l'est de la rue de l'ouest : portique « FARDC », mirador, sacs de sable, barrières ; 8 m restent libres pour le convoi"""
    x = -33.4; zs = (3.2, 17.6); R = rnd_v2
    for z in zs:
        for dx in (-.35, .35): tige(g, (x + dx, 0, z), (x + dx, 6.3, z), .06, .06, 5, None, (150, 146, 138))
        for k in range(8): tige(g, (x - .35, .5 + .72 * k, z), (x + .35, 1.1 + .72 * k, z), .03, .03, 3, None, (140, 136, 128))
        boite_col(x, z, .45, .15, 0, 6.3)
    for y in (4.55, 6.2): tige(g, (x, y, zs[0]), (x, y, zs[1]), .06, .06, 4, None, (150, 146, 138))
    u0, v0, u1, v1 = uvc('panneaux', 'fardc'); n = 5; z0, z1 = zs[0] + .5, zs[1] - .5
    for s in (-1, 1):
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n; a, b = (z1, z0) if s > 0 else (z0, z1); ond = lambda t: .07 * math.sin(t * 9); X = x + s * .04; carre(g, [(X + ond(t0), 4.6, a + (b - a) * t0), (X + ond(t1), 4.6, a + (b - a) * t1), (X + ond(t1), 6.15, a + (b - a) * t1), (X + ond(t0), 6.15, a + (b - a) * t0)], 'panneaux', (u0 + (u1 - u0) * t0, v0, u0 + (u1 - u0) * t1, v1), (252, 252, 252))
    mirador(g, -33.2, -3.4, 90); sacs(g, -35.6, 1.7, 4.8, 0); sacs(g, -35.4, 19.0, 4.8, 0); sacs(g, -31.0, 18.9, 2.4, 90, 1.15); sacs(g, -30.4, 2.4, 2.4, 90, 1.15)
    for xx, zz, a in ((-37.6, 4.6, 0), (-39.8, 4.7, 4), (-42.0, 4.6, -3), (-37.4, 16.2, 2), (-39.6, 16.1, -4)): glissiere(g, xx, zz, a)
    tige(g, (-36.6, 0, .6), (-36.6, 7.2, .6), .05, .035, 5, None, (200, 200, 196)); u = uvc('panneaux', 'drapeau')
    for k in range(3): c = [math.sin(t * 5) * .12 for t in (k / 3, (k + 1) / 3)]; carre(g, [(-36.6 + .6 * k, 5.9 - .05 * k, .6 + c[0]), (-36.6 + .6 * (k + 1), 5.85 - .05 * k, .6 + c[1]), (-36.6 + .6 * (k + 1), 7.05 - .05 * k, .6 + c[1]), (-36.6 + .6 * k, 7.1 - .05 * k, .6 + c[0])], 'panneaux', (u[0] + (u[2] - u[0]) * k / 3, u[1], u[0] + (u[2] - u[0]) * (k + 1) / 3, u[3]), (255, 255, 255), True)
def lignes_elec(g, Vx, CV, pris):
    """poteaux de bois et trois fils le long des rues de terre, branchements vers les maisons"""
    R = rnd_v2; anc = g.lod; nb = 0
    def fil(a, b, creux, n=5):
        pt = lambda t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - creux * 4 * t * (1 - t), a[2] + (b[2] - a[2]) * t); g.lod = 0
        for k in range(n): p, q = pt(k / n), pt((k + 1) / n); g.quad(p, q, (q[0], q[1] + .035, q[2]), (p[0], p[1] + .035, p[2]), (34, 34, 36), rv=True, mat=None)
    for v in Vx:
        if v in CV: continue
        x = sum(v) / 2 + (5.4 if sum(v) > 0 else -5.4); prec = None
        for z in np.arange(-140, 141, 25.0):
            z = float(z)
            if -2 < z < 22 or pris(x, z, .4): prec = None; continue
            inc = R.uniform(-.12, .12); g.lod = 0; tige(g, (x, -.3, z), (x + inc, 7.6, z), .14, .10, 5, 'ecorce', (120, 98, 76)); pav(g, PID, x + inc - .8, x + inc + .8, 6.95, 7.07, z - .05, z + .05, 'divers', ('divers', 'poteau'), faces='avdghb'); cercles.append((x, z, .18)); nb += 1
            if prec:
                for d in (-.7, 0, .7): fil((prec[0] + d, 7.1, prec[1]), (x + inc + d, 7.1, z), .55)
            for fx, fz, fw, fd, th, _ in facades:
                if math.hypot(fx - x, fz - z) < 13: fil((x + inc, 7.0, z), (fx, 3.2, fz), .3, 3); break
            prec = (x + inc, z)
    g.lod = anc; print('poteaux des quartiers :', nb)
_cam = {}
def camion_gare(g, x, z, yaw):
    """camion bâché FARDC garé (modèle déjà dans le jeu) : bâche avec sa toile, le reste en couleurs prises dans ses propres textures"""
    import mkm
    if not _cam:
        for lod, f in ((1, 'camion2_rdc'), (2, 'camion2_rdc_loin')):
            M = mkm.lire(os.path.join(RACINE, 'data', f + '.mkm')); T_ = []
            for p in M['parts']:
                P_ = mkm.pose(M, p, 0, 0); w, lv, cl = M['tex'][p['tex']]; q = cl[lv[min(2, len(lv) - 1)]]; im = np.stack([q & 255, q >> 8 & 255, q >> 16 & 255], -1).astype(np.float32); t = im.shape[0]
                for i in p['i'].reshape(-1, 3):
                    uv = p['s']['uv'][i]; m = np.floor((uv.mean(0) % 1) * t).astype(int) % t; T_.append((P_[i], uv, im[m[1], m[0]], p['s']['c'][i], p['s']['n'][i].mean(0), p['tex'] == 0))
            _cam[lod] = T_
        q = np.concatenate([t[0] for t in _cam[1]]); _cam['b'] = (q.min(0), q.max(0))
    y0, (lo, hi) = _cam['b'][0][1], _cam['b']; P = repere(x, z, yaw, sol(x, z)); O_ = np.array(P(0, 0, 0)); anc = g.lod
    for lod in (1, 2):
        g.lod = lod
        for V_, uv, rgb, c4, nm, toile in _cam[lod]:
            W = [P(float(a[0]), float(a[1] - y0), float(a[2])) for a in V_]; n = np.array(P(*[float(v) for v in nm])) - O_; n /= max(1e-6, np.linalg.norm(n)); k = [(int(v) >> 8 & 255) / 255 for v in c4]; o = (0, 1, 2) if np.cross(np.subtract(W[1], W[0]), np.subtract(W[2], W[0])) @ n > 0 else (0, 2, 1); e = eclaire((250, 250, 246) if toile else tuple(rgb * .92), n); K = [abgr(tuple(int(v * (.35 + .65 * f)) for v in e)) for f in k]
            for w in o: g.t.append((np.array(W[w], float), K[w], (MAT_ID['camion'] if toile else 0) + LOD_BASE * lod, tuple(float(v) for v in uv[w]) if toile else (0.0, 0.0)))
    g.lod = anc; boite_col(x, z, float(hi[0] - lo[0]) / 2, float(hi[2] - lo[2]) / 2, yaw, 2.8)
def marche(g):
    """marché central : rangées de parasols de chaque côté d'une allée libre"""
    R = rnd_v2; ev = [(-74, -96), (-88, -92), (-60, -106), (-104, -104), (-84, -114), (-81, -116), (-78, -114), (-86, -112), (-76, -116), (-80, -112), (-88, -115), (-80, -110)]; n = 0
    for z, yaw, xs in ((-104.5, 0, np.arange(-107, -90, 4.6)), (-104.5, 0, np.arange(-71, -52, 4.6)), (-98.0, 180, np.arange(-107, -92, 4.6)), (-98.0, 180, np.arange(-68, -48, 4.6)), (-118, 180, np.arange(-76, -56, 5.2)), (-131.5, 0, np.arange(-94, -62, 6.2)), (-92.0, 0, np.arange(-107, -94, 4.6)), (-92.0, 0, np.arange(-66, -48, 4.6))):
        for x in xs:
            x_ = x + R.uniform(-.4, .4); z_ = z + R.uniform(-.4, .4)
            if any(math.hypot(x_ - a, z_ - b) < 3.4 for a, b in ev) or any(math.hypot(x_ - b[0], z_ - b[1]) < max(b[2], b[3]) + 2.2 for b in boites): continue
            a = yaw + R.uniform(-7, 7); etal2(g, repere(x_, z_, a, 0), R); boite_col(x_, z_, 1.5, .72, a, 2.4); n += 1
    x, z = -50.5, -110.0                                                        # tour de pierre de lave
    if not any(math.hypot(x - b[0], z - b[1]) < max(b[2], b[3]) + 2.5 for b in boites):
        for k in range(3): r = 1.7 - .16 * k; pav(g, PID, x - r, x + r, 4.2 * k - .2, 4.2 * k + 4.2, z - r, z + r, 'pierre', None, (236, 230, 222), 'avdg', 2.2); pav(g, PID, x - r - .12, x + r + .12, 4.2 * k + 4.1, 4.2 * k + 4.35, z - r - .12, z + r + .12, 'enduit', None, (190, 182, 168), 'avdghb', 3.6)
        boite_col(x, z, 1.75, 1.75, 0, 12)
    print('marché : %d étals neufs' % n)
def rive(g):
    """bord du lac : cabane « Lac Kivu », ponton, pirogues, palmiers, roseaux"""
    R = rnd_v2; P = repere(-68, 141.5, 200, 0); FF = faces(P, 6.4, 4.6)
    for k, (F, W) in enumerate(FF): carre(g, rect4(F, -W / 2, W / 2, -.2, 2.7, 0), 'enduit', (0, 0, W / 3.6, .8), (244, 240, 228))
    toit2(g, P, 6.4, 4.6, 2.7, .95, 'tole_rouille', pignon=('enduit', (244, 240, 228), 3.6)); F, W = FF[0]; u = uvc('panneaux', 'lac'); [carre(g, rect4(F, -2.4 + 2.4 * k, 2.4 * k, .55, 2.5, .03), 'panneaux', (u[0] + (u[2] - u[0]) * k / 2, u[1], u[0] + (u[2] - u[0]) * (k + 1) / 2, u[3])) for k in range(2)]
    for F, W in (FF[3], FF[1]): porte_fen(g, F, 'p_fer', -1.5, -.55, .02, 2.1); porte_fen(g, F, 'f_barreaux', .2, 1.4, .95, 2.05)
    boite_col(-68, 141.5, 3.2, 2.3, 200, 3.4)
    x0, x1, z0, z1, y = -90.6, -88.4, 150.5, 172, .42                            # ponton
    for k in range(9): a, b = z0 + (z1 - z0) * k / 9, z0 + (z1 - z0) * (k + 1) / 9; u = uvc('divers', 'planches'); carre(g, [(x0, y, b), (x1, y, b), (x1, y, a), (x0, y, a)], 'divers', u, (240, 230, 214)); [carre(g, q, 'divers', uvc('divers', 'poteau'), (200, 186, 168)) for q in ([(x0, y - .16, a), (x0, y - .16, b), (x0, y, b), (x0, y, a)], [(x1, y - .16, b), (x1, y - .16, a), (x1, y, a), (x1, y, b)])]; [tige(g, (x, -2, b), (x, y + (.7 if k % 2 else .1), b), .09, .08, 5, 'ecorce', (170, 140, 112)) for x in (x0, x1)]
    for z in (171.9,): carre(g, [(x0, y - .16, z), (x1, y - .16, z), (x1, y, z), (x0, y, z)], 'divers', uvc('divers', 'poteau'))
    boite_col(-89.5, 156, 1.2, 5.5, 0, .5)
    for x, z, a, yy in ((-80, 157.5, 74, -.42), (-97.5, 156.0, 100, -.42), (-76, 151.2, 60, -.02), (30, 158.5, 84, -.42), (-10, 156.2, 96, -.40), (86, 157.6, 78, -.42)): pirogue(g, x, yy, z, a)
    for x, z, s in ((-100, 146.5, 1.1), (-83, 147.2, 1.25), (-61, 146.8, 1.05), (-14, 147.5, 1.15), (4, 146.6, 1.0), (72, 147, 1.2), (90, 146.4, 1.0)): palmier2(g, x, 0, z, s, R); cercles.append((x, z, .22))
    for k in range(230):
        x, z = R.uniform(-157, 157), R.uniform(148.4, 153.5)
        if abs(x + 89.5) < 2 or bruit(x, z, .12, 3) < .47: continue
        touffe2(g, x, z, R.uniform(.7, 1.5), R.uniform(.6, 1.0), R.choice(['haute', 'herbe', 'haute']), R)
def pirogue(g, x, y, z, a):
    P = repere(x, z, a, y); L, w, h = 2.9, .62, .55; S = [(-1, .02, .95), (-.8, .5, .62), (-.4, .92, .5), (0, 1, .46), (.4, .92, .5), (.8, .5, .62), (1, .02, .95)]; u = uvc('divers', 'planches')
    for (t0, w0, h0), (t1, w1, h1) in zip(S, S[1:]):
        for s in (-1, 1):
            a_, b_, c_, d_ = P(s * w0 * w * .5, 0, t0 * L), P(s * w1 * w * .5, 0, t1 * L), P(s * w1 * w, h1, t1 * L), P(s * w0 * w, h0, t0 * L); q = [b_, a_, d_, c_] if s > 0 else [a_, b_, c_, d_]; carre(g, q, 'divers', u, (150, 122, 96), True)
        carre(g, [P(-w0 * w * .55, .1, t0 * L), P(w0 * w * .55, .1, t0 * L), P(w1 * w * .55, .1, t1 * L), P(-w1 * w * .55, .1, t1 * L)][::-1], 'divers', u, (118, 94, 74), True)
    for t in (-.45, .1, .55): pav(g, P, -w * .9, w * .9, h * .72, h * .8, t * L - .12, t * L + .12, 'divers', ('divers', 'planches'), (190, 170, 150), 'avhb')

# ================================================================ sol : avenue et rues goudronnées au centre, terre ocre ailleurs
ROUTE_Z = (3.5, 17.3)                                                           # chaussée de l'avenue
def poser_rues_goma():
    S4 = SOLS[..., 4]; plein = S4 > .9; D = -X0; R = rnd_v2; n0 = len(objets.t); blanc = eclaire((255, 252, 246), np.array([0, 1.0, 0]))
    def lignes(prof):
        out, k = [], 0
        while k < N:
            if prof[k] > .85:
                a = k
                while k < N and prof[k] > .85: k += 1
                out.append((X0 + (a - .5) * PAS, X0 + (k - .5) * PAS))
            else: k += 1
        return out
    Vx, Hz = lignes(plein.mean(0)), lignes(plein.mean(1)); print('rues x', Vx, 'z', Hz)
    def couper(a, b, l): n = max(1, int(math.ceil((b - a) / l - 1e-6))); return [(a + (b - a) * k / n, a + (b - a) * (k + 1) / n) for k in range(n)]
    def nappe(x0, x1, z0, z1, mat, uv, y=.03, c=None):
        for objets.lod, pas_ in ((3, 3.2), (5, 12.8)):
            for a, b in couper(x0, x1, pas_):
                for e, f in couper(z0, z1, pas_):
                    q = [(a, f), (b, f), (b, e), (a, e)]; U = [uv(*p) for p in q]; K = [abgr(tuple(min(255, int(v * (c(*p) if c else 1))) for v in blanc)) for p in q]
                    for t in ((0, 1, 2), (0, 2, 3)): objets.tri_uv([(q[i][0], y, q[i][1]) for i in t], [U[i] for i in t], [K[i] for i in t], mat)
        objets.lod = 0
    usure = lambda x, z: .86 + .22 * bruit(x, z, .07, 5); bit = lambda x, z: (x / 5.2, z / 5.2); pav_ = lambda x, z: (x / 2.6, z / 2.6); PZ = [min(Hz, key=lambda h: abs(sum(h) / 2 - 10))][0]; CV = [v for v in Vx if 20 < abs(sum(v) / 2) < 60]; Z0r, Z1r = ROUTE_Z; bouts = D + 6
    # avenue : chaussée d'un bout à l'autre, trottoirs entre les carrefours
    nappe(-bouts, bouts, Z0r, Z1r, 'route', bit, .03, usure); gaps = sorted(Vx); libres_ = []; a = -bouts
    for v0, v1 in gaps: m = (v0 + v1) / 2; libres_.append((a, m - 4.4)); a = m + 4.4
    libres_.append((a, bouts))
    def bordure(x0, x1, z, sens, ax='x'):
        """pierres noires et blanches ; sens : côté de la chaussée"""
        u = uvc('divers', 'bordure'); h, l = .13, .24
        for objets.lod, L in ((1, 2.4), (2, 4.8)):
            for a, b in couper(x0, x1, L):
                p = (lambda t, y, e: (t, y, z + sens * e)) if ax == 'x' else (lambda t, y, e: (z + sens * e, y, t)); vm = u[1] + (u[3] - u[1]) * .5; q = [p(a, 0, l / 2), p(b, 0, l / 2), p(b, h, l / 2), p(a, h, l / 2)]; q2 = [p(a, h, l / 2), p(b, h, l / 2), p(b, h, -l / 2), p(a, h, -l / 2)]; q3 = [p(b, 0, -l / 2), p(a, 0, -l / 2), p(a, h, -l / 2), p(b, h, -l / 2)]
                for k, w in enumerate((q, q2, q3)):
                    n = np.cross(np.subtract(w[1], w[0]), np.subtract(w[2], w[0])); veut = [np.array([0, 0, sens]) if ax == 'x' else np.array([sens, 0, 0]), np.array([0, 1, 0]), np.array([0, 0, -sens]) if ax == 'x' else np.array([-sens, 0, 0])][k]
                    if n @ veut < 0: w = [w[1], w[0], w[3], w[2]]
                    carre(objets, w, 'divers', (u[0], u[1], u[2], vm) if k == 1 else u, (252, 250, 246))
        objets.lod = 0
    for a, b in libres_:
        nappe(a, b, PZ[0] - 1.6, Z0r - .1, 'trottoir', pav_, .035, usure); nappe(a, b, Z1r + .1, PZ[1] + 1.6, 'trottoir', pav_, .035, usure); bordure(a, b, Z0r - .1, 1); bordure(a, b, Z1r + .1, -1)
    # rues goudronnées du centre
    for v0, v1 in CV:
        m = (v0 + v1) / 2
        for a, b in ((-bouts, Z0r), (Z1r, RIVE_Z - 2)): nappe(m - 3.3, m + 3.3, a, b, 'route', bit, .028, usure)
        for a, b in ((-70 + 7, PZ[0] - 1.6), (PZ[1] + 1.6, 90 - 7)):
            for s in (-1, 1): x0, x1 = sorted((m + s * 3.4, m + s * 5.2)); nappe(x0, x1, a, b, 'trottoir', pav_, .032, usure); bordure(a, b, m + s * 3.42, -s, 'z')
        for z in np.arange(-bouts + 4, RIVE_Z - 6, 7.5):
            if not Z0r - 9 < z < Z1r + 9: colle(m, z, .30, 2.6, 'tiret', 0, lods=(1, 2))
        for z, s in ((Z0r - 4.6, 1), (Z1r + 4.6, -1)): [colle(m - 2.75 + 1.1 * k, z, 1.05, 2.6, 'zebre', 0, lods=(1, 2)) for k in range(6)]
    # pistes de terre ocre
    def piste(m, dl, a, b, vert):
        for objets.lod, pl in ((3, 3.2), (5, 12.8)):
            for l0, l1 in couper(a, b, pl):
                for s in (-1, 1):
                    for t0, t1 in (couper(0, dl, 3.2) if objets.lod == 3 else [(0, dl)]):
                        e0, e1 = sorted((m + s * t0, m + s * t1)); f = lambda e, l: (abs(e - m) / dl, l / 8.0 + .37 * s); q = [(e0, l1), (e1, l1), (e1, l0), (e0, l0)] if vert else [(l0, e1), (l1, e1), (l1, e0), (l0, e0)]; U = [f(p[0], p[1]) if vert else f(p[1], p[0]) for p in q]; K = [abgr(tuple(min(255, int(v * usure(*p))) for v in blanc)) for p in q]
                        for t in ((0, 1, 2), (0, 2, 3)): objets.tri_uv([(q[i][0], .024, q[i][1]) for i in t], [U[i] for i in t], [K[i] for i in t], 'terre')
        objets.lod = 0
    for v0, v1 in Vx:
        if (v0, v1) in CV: continue
        m = (v0 + v1) / 2; piste(m, 6.6, -bouts, Z0r + .4, True); piste(m, 6.6, Z1r - .4, RIVE_Z, True)
    for h0, h1 in Hz:
        if (h0, h1) == PZ: continue
        m = (h0 + h1) / 2; lim = [-bouts] + [q for v in sorted(CV) for q in (sum(v) / 2 - 3.2, sum(v) / 2 + 3.2)] + [bouts]; [piste(m, 6.6, lim[k], lim[k + 1], False) for k in range(0, len(lim), 2)]
    piste(146.0, 4.0, -bouts, bouts, False)                                      # chemin de la rive
    # marquages de l'avenue
    croix = [(sum(v) / 2) for v in Vx]; mz = (Z0r + Z1r) / 2
    for x in np.arange(-bouts + 3, bouts, 6.4):
        if min(abs(x - c) for c in croix) < 9.5: continue
        colle(x, mz, .34, 3.0, 'tiret', 90, lods=(1, 2))
        for z in (Z0r + .75, Z1r - .75): colle(x, z, .30, 6.4, 'ligne', 90, lods=(1, 2))
    for c in croix:
        for s in (-1, 1): [colle(c + s * 7.6, Z0r + 1.05 + 1.46 * k, 1.35, 2.9, 'zebre', 90, lods=(1, 2)) for k in range(9)]
    for x, z in ((-64, 6.6), (-12, 14.2), (24, 6.8), (66, 14.0), (92, 6.6), (-90, 13.8)): colle(x, z, .9, .9, 'regard', R.uniform(0, 90))
    nb = {}
    def tache(n, x, z, t): colle(x, z, t, t, n, R.uniform(0, 360), .04 + .004 * R.random()); nb[n] = nb.get(n, 0) + 1
    for n, k, t0, t1 in (('huile', 40, 1.2, 2.6), ('fissure', 34, 3.0, 6.0), ('reprise', 14, 2.0, 3.4), ('papiers', 26, 2.0, 3.0), ('gravats', 14, 1.4, 2.2)):
        for _ in range(k):
            if R.random() < .62: x, z = R.uniform(-150, 150), R.uniform(Z0r + 1.4, Z1r - 1.4)
            else: v = R.choice(CV); x, z = sum(v) / 2 + R.uniform(-1.8, 1.8), R.uniform(-150, 140)
            tache(n, x, z, R.uniform(t0, t1))
    for fx, fz, fw, fd, th, _ in facades:
        if R.random() < .4: u = R.uniform(-fw / 2, fw / 2); v = fd / 2 + 1.2; tache(R.choice(['gravats', 'papiers']), fx + u * math.cos(th) + v * math.sin(th), fz - u * math.sin(th) + v * math.cos(th), R.uniform(1.4, 2.2))
    # mobilier de l'avenue
    pris = lambda x, z, r: any(abs((x - b[0]) * b[4] - (z - b[1]) * b[5]) < b[2] + r and abs((x - b[0]) * b[5] + (z - b[1]) * b[4]) < b[3] + r for b in boites) or any(math.hypot(x - c[0], z - c[1]) < c[2] + r for c in cercles)
    for k, x in enumerate(np.arange(-150, 151, 12.0)):
        if min(abs(x - c) for c in croix) < 7: continue
        for z, a, dec in ((Z0r - .75, 0, 0), (Z1r + .75, 180, 1)):
            if (k + dec) % 2 == 0:
                if not pris(x, z, .3): lampadaire(objets, x, z, a)
            else:
                if pris(x, z, .5): continue
                (palmier2 if (k // 2 + dec) % 2 == 0 else lambda g, x, y, z, s, R: feuillu2(g, x, y, z, 1.05, R, .9))(objets, x, 0, z, 1.05, R); cercles.append((x, z, .24)); pav(objets, PID, x - .55, x + .55, 0, .16, z - .5, z + .5, 'divers', ('divers', 'beton'), faces='avdgh')
    lignes_elec(objets, Vx, CV, pris)
    checkpoint(objets); mur_ville(objets); fresque_rdc(objets); station(objets); pylone(objets, 76.5, 41.0); marche(objets); rive(objets)
    for a_ in ((71.0, 15.4, 90), (-46.5, 15.5, 90), (100.0, 21.8, 0)): camion_gare(objets, *a_)
    nappe(48.0, 62.4, 18.9, 31.2, 'trottoir', pav_, .036, usure)
    # pelouses : dalle d'herbe dont l'opacité suit herbe2, fondue dans la terre
    for objets.lod, pas_ in ((3, 3.2), (5, 6.4)):
        n_ = int(round(320 / pas_)); e_ = np.array([[min(1, 1.35 * herbe2(-160 + i * pas_, -160 + j * pas_)) for i in range(n_ + 1)] for j in range(n_ + 1)])
        for j in range(n_):
            for i in range(n_):
                q = [(i, j + 1), (i + 1, j + 1), (i + 1, j), (i, j)]; o_ = [e_[b, a] for a, b in q]
                if max(o_) < .05: continue
                X_ = [(-160 + a * pas_, .02, -160 + b * pas_) for a, b in q]; K = [(int(255 * o) << 24) | (abgr(tuple(min(255, int(v * (.80 + .3 * bruit(p[0], p[2], .09, 81)))) for v in blanc)) & 0xffffff) for o, p in zip(o_, X_)]
                for t in ((0, 1, 2), (0, 2, 3)): objets.tri_uv([X_[w] for w in t], [(X_[w][0] / 2.6, X_[w][2] / 2.6) for w in t], [K[w] for w in t], 'herbe')
    objets.lod = 0
    # herbes, fleurs, bananiers et haies des quartiers
    nh = 0
    for _ in range(9000):
        x, z = R.uniform(-157, 157), R.uniform(-157, 148)
        if herbe2(x, z) < R.uniform(.35, .8) or pris(x, z, .35): continue
        q = R.random(); touffe2(objets, x, z, R.uniform(.28, .55) if q < .8 else R.uniform(.6, 1.0), R.uniform(.5, .95), 'herbe' if q < .62 else 'seche' if q < .74 else 'haute' if q < .82 else 'fleurs', R, 1, planche='arbres' if q >= .82 else 'plantes'); nh += 1
    nb_b = 0
    for fx, fz, fw, fd, th, _ in facades:
        if fw > 9.6 or abs(fz - 10) < 24: continue
        for s in (-1, 1):
            if R.random() < .55:
                u = s * (fw / 2 + R.uniform(1.1, 1.8)); v = R.uniform(-fd / 2, fd / 2 + .8); x, z = fx + u * math.cos(th) + v * math.sin(th), fz - u * math.sin(th) + v * math.cos(th)
                if rue(x, z) > .25 or pris(x, z, .5) or z > 146: continue
                if R.random() < .6: bananier2(objets, x, 0, z, R.uniform(.95, 1.3), R); cercles.append((x, z, .2)); nb_b += 1
                else: touffe2(objets, x, z, R.uniform(1.0, 1.7), 1.9, R.choice(['haie', 'touffe_c', 'touffe_a']), R, 0, planche='arbres')
    objets.lod = 0; print('Goma 2 : %d triangles posés, taches %s, %d herbes, %d bananiers' % ((len(objets.t) - n0) // 3, nb, nh, nb_b))
def herbe2(x, z):
    """part d'herbe (0 à 1) : cœur des îlots et bas-côtés ; jamais sur les rues, le marché, l'avenue ni la plage"""
    if z > 147 or -4 < z < 24 or -136 < z < -78 and -112 < x < -46: return 0.0
    k = bruit(x, z, .055, 61) * .65 + bruit(x, z, .19, 62) * .35; return min(1.0, max(0.0, (k - .34) * 3.4)) * (1 - min(1.0, rue(x, z) * 3))
def couleurs_goma2():
    for j in range(N):
        for i in range(N):
            x, z = X0 + i * PAS, Z0 + j * PAS; h = herbe2(x, z); t = bruit(x, z, .06, 71); c = np.array([200, 142, 92]) * (.90 + .2 * t); c = c * (1 - h * .92) + np.array([92, 122, 48]) * (.86 + .3 * bruit(x, z, .11, 72)) * h * .92
            if z > 146: s = min(1, (z - 146) / 5); c = c * (1 - s) + np.array([206, 178, 130]) * s
            if H[j, i] < -.2: c = c * .62
            HERBE_P[j, i] = 0; COUL[j, i] = abgr(eclaire(tuple(int(v) for v in np.clip(c * .78, 0, 255)), normale(i, j)))
for _j in range(N):                                                             # la rive descend dans l'eau (niveau -0,45)
    _z = Z0 + _j * PAS
    if _z > 150: H[_j, :] = {152: -.18, 156: -.85, 160: -1.5}.get(int(round(_z)), -1.5)

# ================================================================ ombres du soleil au sol, calculées pour toute la ville : 4 images de 512 x 512 (31 cm par point)
OMBRES2 = {}
def ombres_goma2():
    from embreex import rtcore_scene as _rs; from embreex.mesh_construction import TriangleMesh as _TM
    t0 = time.time() if 'time' in globals() else 0; ML = np.array([s[2] for s in objets.t[::3]]); M_, L_ = ML % LOD_BASE, ML // LOD_BASE; P_ = np.array([s[0] for s in objets.t], np.float32).reshape(-1, 3, 3)
    plats = [MAT_ID[k] for k in ('route', 'trottoir', 'terre', 'marquages', 'ombre', 'ombre_douce')]; feu = np.isin(M_, [MAT_ID['arbres'], MAT_ID['plantes'], MAT_ID['fer']]); ok = np.isin(L_, (0, 1, 3)) & ~np.isin(M_, plats); bas = P_[..., 1].max(1) < .55
    s1 = _rs.EmbreeScene(); _TM(s1, P_[ok & ~feu]); s2 = _rs.EmbreeScene(); _TM(s2, P_[ok & feu & ~bas]); T = 1024; g_ = (np.arange(T) + .5) / T * 320 - 160; xx, zz = np.meshgrid(g_, g_); O = np.stack([xx, np.full_like(xx, .02), zz], -1).reshape(-1, 3).astype(np.float32); sol_ = np.zeros(len(O), np.float32); r = np.random.default_rng(3); NS = 10
    for _ in range(NS):
        d = SOLEIL + r.normal(0, .018, 3); d = (d / np.linalg.norm(d)).astype(np.float32); o_ = O + r.uniform(-.14, .14, O.shape).astype(np.float32) * (1, 0, 1); D_ = np.repeat(d[None], len(O), 0); v = (s1.run(o_.astype(np.float32), D_) < 0).astype(np.float32); f = s2.run(o_.astype(np.float32), D_) >= 0; v *= np.where(f, (r.random(len(O)) < .34).astype(np.float32), 1); sol_ += v / NS
    ciel = np.zeros(len(O), np.float32); NC = 14                                 # pied des murs et dessous : moins de ciel
    for k in range(NC): ph = k * 2.39996; q = math.sqrt((k + .5) / NC); d = np.array([math.cos(ph) * q, math.sqrt(1 - q * q), math.sin(ph) * q], np.float32); dist = s1.run(O, np.repeat(d[None], len(O), 0), query='DISTANCE'); ciel += np.where(dist < 5, dist / 5, 1) / NC
    k = (.42 * (.35 + .65 * ciel) + .58 * sol_); a = np.clip(1 - k, 0, .80).reshape(T, T)
    from PIL import Image, ImageFilter
    im = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.7)), np.float32); Image.fromarray(im.astype(np.uint8)).save('/tmp/ombres.png') if os.environ.get('MAKILA_VOIR') else None; blanc = abgr((255, 255, 255)); nq = 0
    for q in range(4):
        i, j = q % 2, q // 2; OMBRES2['soleil_%d' % q] = im[j * 512:(j + 1) * 512, i * 512:(i + 1) * 512]; x0, z0 = -160 + 160 * i, -160 + 160 * j
        for objets.lod, n in ((3, 50), (5, 10)):
            pas_ = 160 / n; e = 512 // n if n == 10 else 512 / n
            for b in range(n):
                for c in range(n):
                    if z0 + b * pas_ > 151 or im[int((j * 160 + b * pas_) * 3.2):int((j * 160 + (b + 1) * pas_) * 3.2) + 1, int((i * 160 + c * pas_) * 3.2):int((i * 160 + (c + 1) * pas_) * 3.2) + 1].max() < 14: continue
                    u0, u1, v0, v1 = c / n, (c + 1) / n, b / n, (b + 1) / n; X, Z = x0 + c * pas_, z0 + b * pas_; Q = [(X, .055, Z + pas_), (X + pas_, .055, Z + pas_), (X + pas_, .055, Z), (X, .055, Z)]; U = [(u0, v1), (u1, v1), (u1, v0), (u0, v0)]
                    for t in ((0, 1, 2), (0, 2, 3)): objets.tri_uv([Q[w] for w in t], [U[w] for w in t], (blanc,) * 3, 'soleil_%d' % q)
                    nq += 1
    objets.lod = 0; print('ombres au sol : %d carreaux, ombre moyenne %.2f' % (nq, a.mean()))
def texture_soleil(nom):
    """opacité seule (noir chaud), 64 niveaux"""
    im = OMBRES2[nom]; niv = []
    for k in range(4): b = im.reshape(512 >> k, 1 << k, 512 >> k, 1 << k).mean((1, 3)); niv.append(np.clip(b / 4 + .5, 0, 63).astype(np.uint8))
    return 512, niv, [(min(255, i * 4) << 24) | (22 << 16) | (14 << 8) | 14 for i in range(64)] + [0] * 192
