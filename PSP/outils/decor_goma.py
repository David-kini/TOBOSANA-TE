"""Goma refaite au niveau de Kivunda (24/12, demande de dev). Exécuté dans construire_monde.py quand ZONE vaut goma ; MAKILA_GOMA=ancien redonne la carte d'avant, à l'octet près.
   Textures : outils/textures_goma.py. Rien ne bouge : mêmes bâtiments, mêmes murs, mêmes collisions, mêmes arbres et mêmes points de mission.
   Tous les tirages neufs se font sur rnd_g ; ceux de l'ancien dessin sont refaits « à vide » pour ne rien décaler."""
import sys as _sys; _sys.path.insert(0, os.path.join(RACINE, 'outils'))
from textures_goma import CASES, CASES_TACHES
_dg = os.path.join(RACINE, 'decors', 'goma'); _da = os.path.join(RACINE, 'decors', 'maison_a'); rnd_g = random.Random(2012)
_neuf = {'sol': (os.path.join(_dg, 'gravier.png'), 'teinte', 256, 2.5), 'enduit': (os.path.join(_dg, 'facade.png'), 'teinte', 256, 6.4), 'tole': (os.path.join(_dg, 'tole.png'), 'teinte', 256, 3.4),
         'brique': (os.path.join(_da, 'mur_brique.png'), 'brique_a', 256, 3.0), 'tole_rouille': (os.path.join(_da, 'toit_tole.png'), 'couleur_p', 256, 3.0)}
MATERIAUX[:] = [(m[0], *_neuf.get(m[0], m[1:])) for m in MATERIAUX] + [('ouvertures', os.path.join(_dg, 'ouvertures.png'), 'planche', 256, 1.0), ('route', os.path.join(_dg, 'route.png'), 'sol', 256, 1.0), ('taches', os.path.join(_dg, 'taches.png'), 'sol', 256, 1.0)]
MAT_ID.clear(); MAT_INFO.clear(); MAT_ID.update({m[0]: i + 1 for i, m in enumerate(MATERIAUX)}); MAT_INFO.update({m[0]: m for m in MATERIAUX}); assert len(MATERIAUX) <= NB_TEX_MAX
POUSSIERE = (92, 84, 76)                                 # cendre au pied des murs, au lieu de la latérite rouge

def _niveaux(im):
    from PIL import Image
    w, h = im.size; pal = im.quantize(256, method=Image.Quantize.MEDIANCUT); niv = []
    while w >= 16 and h >= 16 and len(niv) < 4: niv.append(np.asarray(im.resize((w, h), Image.BOX).quantize(palette=pal, dither=Image.Dither.NONE), np.uint8)); w //= 2; h //= 2
    p = (pal.getpalette()[:768] + [0] * 768)[:768]
    return im.size[0], niv, [0xff000000 | (p[3 * i + 2] << 16) | (p[3 * i + 1] << 8) | p[3 * i] for i in range(256)]
def texture_planche(chemin):
    from PIL import Image
    return _niveaux(Image.open(chemin).convert('RGB'))
def texture_brique(chemin):
    """le mur de briques de la maison A sans son soubassement de pierre, qui ne doit pas se répéter ; briques plus sombres de Goma"""
    from PIL import Image, ImageEnhance
    return _niveaux(ImageEnhance.Brightness(Image.open(chemin).convert('RGB').crop((0, 0, 256, 221)).resize((256, 256), Image.LANCZOS)).enhance(.86))
_ds_src = open(os.path.join(RACINE, 'outils', 'decor_sols.py')).read(); exec(_ds_src[_ds_src.index('def texture_sol('):_ds_src.index('# ---- pierres')])   # même réduction des textures à bords transparents qu'à Kivunda

# sommets compacts, deux fois plus petits en mémoire, comme à Kivunda ; les textures à opacité (ombres, rues, taches) gardent leurs sommets complets
def _separer(grp): return {(mid, 0 if MAT_INFO.get(NOMS_MAT.get(mid % LOD_BASE), (0, 0, ''))[2] in ('ombre', 'sol') else 1): l for mid, l in grp.items()}
NOMS_MAT = {i: n for n, i in MAT_ID.items()}
_di = open(os.path.join(RACINE, 'outils', 'decor_integration.py')).read(); exec(_di[_di.index('def nb_groupes('):])

uv_ancien = uv_de
def uv_de(p, n, metres):
    """pans de toit : les ondulations descendent toujours la pente (avant, elles suivaient la carte)"""
    if .75 < abs(n[1]) < .995:
        U = np.array([n[2], 0.0, -n[0]]); U /= np.linalg.norm(U); V = np.cross(n, U); return float(np.dot(p, U)) / metres, float(np.dot(p, V)) / metres
    return uv_ancien(p, n, metres)

# ================================================================ pièces de façade
def _coul(c, n): kk = min(1.22, 255.0 / max(1, max(c))); return abgr(eclaire(tuple(min(255, int(v * kk)) for v in c), n))
def pan(g, pts, uvs, c, mat, rv=False):
    """quadrilatère aux coordonnées de texture données, éclairé comme les autres"""
    pts = [np.array(p, float) for p in pts]; n = np.cross(pts[1] - pts[0], pts[2] - pts[0]); l = np.linalg.norm(n)
    if l < 1e-9: return
    n /= l; k = _coul(c, n) if mat != 'ouvertures' else abgr(eclaire(c, n))
    for a, b, d in ((0, 1, 2), (0, 2, 3)): g.tri_uv((pts[a], pts[b], pts[d]), (uvs[a], uvs[b], uvs[d]), (k,) * 3, mat)
    if rv: pan(g, pts[::-1], uvs[::-1], c, mat)
def case(n, miroir=False): x0, y0, x1, y1 = (v / 256 for v in CASES[n]); x0 += .6 / 256; x1 -= .6 / 256; y0 += .6 / 256; y1 -= .6 / 256; x0, x1 = (x1, x0) if miroir else (x0, x1); return [(x0, y1), (x1, y1), (x1, y0), (x0, y0)]
def faces(P, w, d): return [(lambda u, y, e: P(u, y, d / 2 + e), w), (lambda u, y, e: P(w / 2 + e, y, -u), d), (lambda u, y, e: P(-u, y, -d / 2 - e), w), (lambda u, y, e: P(-w / 2 - e, y, u), d)]   # devant, droite, derrière, gauche ; u de gauche à droite vu du dehors
def rect4(F, u0, u1, y0, y1, e): return [F(u0, y0, e), F(u1, y0, e), F(u1, y1, e), F(u0, y1, e)]
def ouverture(g, F, nom, u0, u1, y0, y1, e=.04, miroir=False, c=(232, 232, 232)):
    """case de la planche posée devant le mur ; de loin elle s'en écarte de 14 cm, sinon la profondeur de la PSP la fait clignoter"""
    anc = g.lod
    for g.lod, ee in ((1, e), (2, e + .14)): pan(g, rect4(F, u0, u1, y0, y1, ee), case(nom, miroir), c, 'ouvertures')
    g.lod = anc
def bloc(g, F, u0, u1, y0, y1, e0, e1, c, mat='enduit', dessous=True, bouts=True):
    g.quad(*rect4(F, u0, u1, y0, y1, e1), c, mat=mat); g.quad(F(u0, y1, e1), F(u1, y1, e1), F(u1, y1, e0), F(u0, y1, e0), c, mat=mat)
    if dessous: g.quad(F(u0, y0, e0), F(u1, y0, e0), F(u1, y0, e1), F(u0, y0, e1), c, mat=mat)
    if bouts: g.quad(F(u1, y0, e1), F(u1, y0, e0), F(u1, y1, e0), F(u1, y1, e1), c, mat=mat); g.quad(F(u0, y0, e0), F(u0, y0, e1), F(u0, y1, e1), F(u0, y1, e0), c, mat=mat)
TEINTES = [(214, 196, 156), (196, 156, 104), (150, 172, 150), (142, 172, 188), (202, 144, 122), (206, 204, 196), (176, 172, 162), (212, 184, 112), (166, 184, 196)]   # crème, ocre, vert d'eau, bleu passé, brique rose, blanc sale, ciment, jaune, bleu gris
ETAGE = 3.2
def immeuble_goma(g, P, w, d, hb, etages, m, ancien):
    R = rnd_g; ht = etages * ETAGE; ina = m == 'immeuble_r2_inacheve'; rouge = m == 'immeuble_r2_toit_rouge'; ciment = (168, 164, 154)
    c = (170, 166, 156) if ina else {'immeuble_r2_blanc': (218, 214, 202), 'immeuble_r3_jaune': (216, 186, 110), 'immeuble_r2_toit_rouge': (214, 196, 160), 'immeuble_r2_ocre': (196, 150, 98)}.get(m) or R.choice(TEINTES)
    c = tuple(min(255, int(v * R.uniform(.94, 1.04))) for v in c); bas = tuple(int(v * f) for v, f in zip(c, R.choice([(.62, .62, .64), (.52, .62, .70), (.70, .50, .42), (.58, .66, .56)]))) if not ina else tuple(int(v * .82) for v in c)
    haut = ht + (0 if ina or rouge else .85); boutiques = w > 10 and m not in ('maison_r1_salon', 'maison_r2_interieur', 'maison_etage_interieur')
    for k, (F, W) in enumerate(faces(P, w, d)):
        dec = R.randrange(8) / 8
        def mur(u0, u1, y0, y1, col): pan(g, rect4(F, u0, u1, y0, y1, 0), [((u + W / 2) / 6.4 + dec, (ht - y) / 6.4) for u, y in ((u0, y0), (u1, y0), (u1, y1), (u0, y1))], col, 'enduit')
        mur(-W / 2, W / 2, hb, .9, bas); mur(-W / 2, W / 2, .9, haut, c)
        for e in range(1, etages + 1):                                          # planchers de béton qui dépassent
            if e < etages or not rouge: bloc(g, F, -W / 2 - .1, W / 2 + .1, e * ETAGE - .2, e * ETAGE + .02, 0, .1, ciment)
        if haut > ht: bloc(g, F, -W / 2 - .06, W / 2 + .06, haut - .1, haut, -.16, .08, ciment)
        anc = g.lod; g.lod = 1                                                  # poteaux d'angle
        for s in (-1, 1): bloc(g, F, *sorted((s * W / 2 + s * .07, s * W / 2 - s * .22)), .0, ht - .2, 0, .07, ciment if ina else tuple(int(v * .90) for v in c), dessous=False)
        g.lod = anc
        n = max(2, int(W / 3.1)); pas_ = W / n; fen = R.choice(['f_rideau', 'f_barreaux', 'f_volets'])
        for e in range(etages):
            y = e * ETAGE; balcon = k == 0 and e >= 1 and not ina and ('balcons' in m or 'bureaux' in m or (rouge and e == 1) or m == 'maison_etage_interieur')
            for q in range(n):
                u = -W / 2 + (q + .5) * pas_
                if e == 0 and k == 0:                                           # rez-de-chaussée sur la rue
                    if boutiques and not ina:
                        l = min(pas_ - .5, 2.9) / 2; t = R.random()
                        if t < .66: ouverture(g, F, 'rideau_fer', u - l, u + l, 0, 2.45)
                        else: ouverture(g, F, 'p_vitre', u - .95, u - .05, 0, 2.2); ouverture(g, F, 'f_barreaux', u + .15, u + 1.25, .95, 2.15)
                        if R.random() < .72: ouverture(g, F, R.choice(['e_alim', 'e_pharma', 'e_coiffure', 'e_quinc']), u - 1.25, u + 1.25, 2.5, 2.98, .07)
                        if R.random() < .45:
                            a, b = [F(u - l - .1, 2.36, 1.15), F(u + l + .1, 2.36, 1.15), F(u + l + .1, 2.5, .1), F(u - l - .1, 2.5, .1)], case('auvent'); pan(g, a, b, (232, 232, 232), 'ouvertures', True)
                    elif q == n // 2: ouverture(g, F, 'p_fer' if not ina else 'p_bois', u - .55, u + .55, 0, 2.25)
                    else: ouverture(g, F, 'f_cassee' if ina else 'f_barreaux', u - .65, u + .65, .95, 2.2)
                    continue
                if k in (1, 3) and (q % 2 == e % 2) and n > 2: continue          # pignons : une travée sur deux
                if balcon and q % 2 == 0:
                    ouverture(g, F, 'p_vitre', u - .5, u + .5, y + .04, y + 2.2); a, b = u - pas_ / 2 + .12, u + pas_ / 2 - .12
                    bloc(g, F, a, b, y - .18, y, .1, 1.15, ciment); r4 = rect4(F, a, b, y, y + .92, 1.13); pan(g, r4, case('claustra'), (232, 232, 232), 'ouvertures', True)
                    for s in (a, b): pan(g, [F(s, y, 0), F(s, y, 1.13), F(s, y + .92, 1.13), F(s, y + .92, 0)], case('claustra'), (232, 232, 232), 'ouvertures', True)
                    continue
                f = 'f_cassee' if R.random() < (.75 if ina else .16) else fen if R.random() < .7 else R.choice(['f_rideau', 'f_barreaux', 'f_volets'])
                ouverture(g, F, f, u - .68, u + .68, y + .92, y + 2.28, miroir=R.random() < .5 and f != 'f_barreaux')
                anc = g.lod; g.lod = 3
                bloc(g, F, u - .8, u + .8, y + .80, y + .92, 0, .16, ciment, bouts=False); bloc(g, F, u - .8, u + .8, y + 2.28, y + 2.40, 0, .12, ciment, bouts=False)
                g.lod = 1
                if not ina and R.random() < .14: bloc(g, F, u - .42, u + .42, y + .22, y + .74, 0, .34, (206, 206, 200), None)      # climatiseur
                g.lod = anc
    dessus = (128, 124, 116); Pq = lambda x0, x1, z0, z1, y: (P(x0, y, z1), P(x1, y, z1), P(x1, y, z0), P(x0, y, z0))
    if rouge: toit_4pans(g, P, w, d, ht, 1.5, (170, 74, 56), .55)
    else: g.quad(*Pq(-w / 2, w / 2, -d / 2, d / 2, ht), dessus, mat='enduit')
    if ina:                                                                     # poteaux et fers à béton en attente de l'étage suivant, murs commencés
        for x in np.linspace(-w / 2 + .2, w / 2 - .2, 4):
            for z in (-d / 2 + .2, 0, d / 2 - .2):
                h_ = R.choice([.5, 1.2, 1.2, 2.0]); boite(g, P, x - .17, x + .17, ht, ht + h_, z - .17, z + .17, ciment, mat='enduit'); anc = g.lod; g.lod = 1
                for a, b in ((-.1, -.1), (.1, -.1), (.1, .1), (-.1, .1)): t = R.uniform(-.12, .12); g.quad(P(x + a - .02, ht + h_, z + b), P(x + a + .02, ht + h_, z + b), P(x + a + .02 + t, ht + h_ + .8, z + b + t), P(x + a - .02 + t, ht + h_ + .8, z + b + t), (104, 66, 46), True, mat=None)
                g.lod = anc
        boite(g, P, -w / 2 + .3, -w / 2 + w * R.uniform(.3, .6), ht, ht + R.uniform(.6, 1.4), d / 2 - .3, d / 2 - .1, (150, 148, 142), mat='enduit')
    elif not rouge:                                                             # réservoir d'eau, édicule d'escalier, antenne
        cx, cz = R.choice((-1, 1)) * w * .24, R.choice((-1, 1)) * d * .2; boite(g, P, -cx - 1.2, -cx + 1.2, ht, ht + 2.1, -cz - 1.1, -cz + 1.1, c, mat='enduit')
        for a in (-.5, .5): boite(g, P, cx + a - .08, cx + a + .08, ht, ht + .9, cz - .6, cz + .6, ciment, mat=None)
        cylindre(g, P, .72, ht + .9, ht + 2.3, 8, (44, 46, 50), cx, cz, True); boite(g, P, -cx - .03, -cx + .03, ht + 2.1, ht + 4.4, -cz - .03, -cz + .03, (90, 90, 92), mat=None); boite(g, P, -cx - .6, -cx + .6, ht + 3.9, ht + 3.95, -cz - .02, -cz + .02, (90, 90, 92), mat=None)
    return ht
_VILLE_GARDES = ('eglise_interieur', 'chateau_eau', 'ecole_primaire', 'centre_sante'); batiment_ville_ancien = batiment_ville
def batiment_ville(g, o, y0):
    m = o['model'].split('/')[1]
    if m in _VILLE_GARDES: return batiment_ville_ancien(g, o, y0)
    ht, extra = batiment_ville_ancien(NullGeo(), o, y0)                         # mêmes tirages, même hauteur
    w, d = o.get('emprise', [12.0, 10.0]); immeuble_goma(g, repere(o['x'] - CX, o['z'] - CZ, o.get('yaw', 0.0), y0), w * .92, d * .92, -1.5, int(round(ht / ETAGE)), m, None)
    return ht, extra

# ================================================================ maisons : mêmes murs, les carrés noirs deviennent de vraies fenêtres, portes et rideaux de fer
plaque_ancien, plaque_cote_ancien = plaque, plaque_cote
def _genre(l, h, y0, col):
    if h < .6 or l < .6: return None
    if l > 3 and h > 2: return 'rideau_fer'
    if col == PORTE: return ('p_fer', 'p_bois', 'p_bois')[int(l * 977 + y0 * 31) % 3] if h > 1.6 else None
    if h > 1.7: return 'p_vitre' if y0 > 1 else 'p_bois'
    return 'fenetre' if h < 1.6 and l < 1.8 else None
def _fenetre(q): k = int(abs(q[0] * 7.3 + q[2] * 3.1 + q[1] * 5.7) * 10); return ('f_barreaux', 'f_rideau', 'f_volets', 'f_barreaux', 'f_cassee', 'f_rideau')[k % 6]
def _pose(g, F, a0, a1, y0, y1, dz, gen):
    nb = max(1, int(round((a1 - a0) / 3.0))) if gen == 'rideau_fer' else 1
    for k in range(nb): u0 = a0 + (a1 - a0) * k / nb; u1 = a0 + (a1 - a0) * (k + 1) / nb; ouverture(g, F, gen if gen != 'fenetre' else _fenetre(F(0, y0, 0)), u0, u1, y0, y1, dz)
def plaque(g, P, x0, x1, y0, y1, z, col, dz=0.03):
    gen = _genre(x1 - x0, y1 - y0, y0, col) if col in (SOMBRE, VITRE, PORTE) and not isinstance(g, NullGeo) else None
    if not gen: return plaque_ancien(g, P, x0, x1, y0, y1, z, col, dz)
    if g.lod == 3: return                                                       # détail de près d'une fenêtre déjà peinte
    s = 1 if z >= 0 else -1; _pose(g, lambda u, y, e: P(s * u, y, z + s * e), *sorted((s * x0, s * x1)), y0, y1, dz + .012, gen)
def plaque_cote(g, P, z0, z1, y0, y1, x, col, dx=0.03):
    gen = _genre(z1 - z0, y1 - y0, y0, col) if col in (SOMBRE, VITRE, PORTE) and not isinstance(g, NullGeo) else None
    if not gen: return plaque_cote_ancien(g, P, z0, z1, y0, y1, x, col, dx)
    if g.lod == 3: return
    s = 1 if x >= 0 else -1; _pose(g, lambda u, y, e: P(x + s * e, y, -s * u), *sorted((-s * z0, -s * z1)), y0, y1, dx + .012, gen)

# ================================================================ rues : bitume usé, sur le quadrillage exact de la carte (le terrain de Goma est plat)
assert float(H.max()) < .01
def poser_rues_goma():
    S4 = SOLS[..., 4]; plein = S4 > .9
    def lignes(prof):
        out, k = [], 0
        while k < N:
            if prof[k] > .85:
                a = k
                while k < N and prof[k] > .85: k += 1
                out.append((X0 + (a - .5) * PAS, X0 + (k - .5) * PAS))
            else: k += 1
        return out
    Vx, Hz = lignes(plein.mean(0)), lignes(plein.mean(1)); D = -X0; MARGE = 1.6; n0 = len(objets.t); lum = abgr(eclaire((236, 234, 230), np.array([0.0, 1.0, 0.0])))
    def carreau(x0, x1, z0, z1, uv, mat='route', y=.03, c=None):
        q = [(x0, z1), (x1, z1), (x1, z0), (x0, z0)]; P_ = [(a, y, b) for a, b in q]; U = [uv(a, b) for a, b in q]
        for t in ((0, 1, 2), (0, 2, 3)): objets.tri_uv([P_[i] for i in t], [U[i] for i in t], (c or lum,) * 3, mat)
    def couper(a, b, l): n = max(1, int(math.ceil((b - a) / l - 1e-6))); return [(a + (b - a) * k / n, a + (b - a) * (k + 1) / n) for k in range(n)]
    OP = .72                                                                    # part toujours opaque de la texture
    def ruban(c0, c1, a, b, vert):
        """rue de c0 à c1 (en travers), de a à b (en long)"""
        m, dl = (c0 + c1) / 2, (c1 - c0) / 2 + MARGE
        for lod, pas_ in ((3, 3.2), (5, 16.0)):
            objets.lod = lod
            for l0, l1 in couper(a, b, pas_):
                for s in (-1, 1):
                    for t0, t1 in (couper(0, dl, 3.2) if lod == 3 else [(0, dl)]):
                        e0, e1 = sorted((m + s * t0, m + s * t1)); f = (lambda x, z: (abs(x - m) / dl, z / 9.0 + .37 * s)) if vert else (lambda x, z: (abs(z - m) / dl, x / 9.0 + .37 * s))
                        carreau(e0, e1, l0, l1, f) if vert else carreau(l0, l1, e0, e1, f)
    def libres(croix):
        out, a = [], -D
        for c0, c1 in croix:
            if c0 > a: out.append((a, c0))
            a = max(a, c1)
        if a < D: out.append((a, D))
        return out
    for x0, x1 in Vx: [ruban(max(x0, -D - 9), x1, a, b, True) for a, b in libres(Hz)]
    for z0, z1 in Hz: [ruban(z0, z1, a, b, False) for a, b in libres(Vx)]
    for x0, x1 in Vx:                                                           # carrefours : bitume sans bord, la bande s'arrête au ras
        for z0, z1 in Hz:
            mx, mz = (x0 + x1) / 2, (z0 + z1) / 2
            for lod, pas_ in ((3, 3.2), (5, 16.0)):
                objets.lod = lod
                for a, b in couper(max(x0, -D), min(x1, D), pas_):
                    for c, e in couper(max(z0, -D), min(z1, D), pas_): carreau(a, b, c, e, lambda x, z: ((x - mx) / (x1 - x0) * OP * .9 + OP / 2, z / 9.0))
    # flaques, gravats, papiers, huile
    r = rnd_g; nb = {}
    def tache(n, x, z, t, lods=(1,)):
        a, b, c, e = (v / 256 for v in CASES_TACHES[n]); th = r.uniform(0, 6.28); cs, sn = math.cos(th) * t / 2, math.sin(th) * t / 2; q = [(x - cs - sn, z + sn - cs), (x - cs + sn, z + sn + cs), (x + cs + sn, z - sn + cs), (x + cs - sn, z - sn - cs)]; U = [(a, b), (a, e), (c, e), (c, b)]
        for objets.lod in lods: [objets.tri_uv([(q[i][0], .04, q[i][1]) for i in t_], [U[i] for i in t_], (lum,) * 3, 'taches') for t_ in ((0, 1, 2), (0, 2, 3))]
        nb[n] = nb.get(n, 0) + 1
    def pt_rue():
        while True:
            x, z = r.uniform(-D + 6, D - 6), r.uniform(-D + 6, D - 6)
            if rue(x, z) > .9: return x, z
    for n, k, t0, t1 in (('flaque', 34, 1.8, 3.6), ('huile', 34, 1.4, 2.8), ('papiers', 60, 2.4, 3.6), ('gravats', 26, 1.6, 2.8)): [tache(n, *pt_rue(), r.uniform(t0, t1)) for _ in range(k)]
    for fx, fz, fw, fd, th, _ in facades:                                       # gravats et papiers au pied de quelques façades
        if r.random() < .45: u = r.uniform(-fw / 2, fw / 2); v = fd / 2 + 1.1; tache(r.choice(['gravats', 'papiers']), fx + u * math.cos(th) + v * math.sin(th), fz - u * math.sin(th) + v * math.cos(th), r.uniform(1.6, 2.4))
    objets.lod = 0; print('rues de Goma : %d x %d, %d triangles, taches %s' % (len(Vx), len(Hz), (len(objets.t) - n0) // 3, nb))
