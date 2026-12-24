"""Pièces peintes communes à Goma (decor_goma.py) et aux autres villes (decor_villes.py) : fenêtres, portes, rideaux de fer, balcons, enseignes.
   Exécuté dans construire_monde.py ; demande le matériau « ouvertures » et CASES (textures_goma.py)."""
def _niveaux(im):
    from PIL import Image
    w, h = im.size; pal = im.quantize(256, method=Image.Quantize.MEDIANCUT); niv = []
    while w >= 16 and h >= 16 and len(niv) < 4: niv.append(np.asarray(im.resize((w, h), Image.BOX).quantize(palette=pal, dither=Image.Dither.NONE), np.uint8)); w //= 2; h //= 2
    p = (pal.getpalette()[:768] + [0] * 768)[:768]
    return im.size[0], niv, [0xff000000 | (p[3 * i + 2] << 16) | (p[3 * i + 1] << 8) | p[3 * i] for i in range(256)]
def texture_planche(chemin):
    from PIL import Image
    return _niveaux(Image.open(chemin).convert('RGB'))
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
