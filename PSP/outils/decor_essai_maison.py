"""Pose dans la carte une maison modélisée dans Blender (decors/<nom>/<nom>.glb, collisions dans <nom>.json) : maison A et pack 01.
   Exécuté dans construire_monde.py (mêmes variables : objets, boites, eclairage...). Voir outils/blender/maison_a.py pour les règles du modèle.
   La lumière est cuite ici, sommet par sommet : soleil avec ombres portées de la maison sur elle-même + occlusion (coins, auvent, embrasures)."""
TEX_DECOR = [('mur_brique', 256, 256, 'maison_a'), ('toit_tole', 256, 128, 'maison_a'), ('menuiserie', 256, 256, 'maison_a'), ('mur_terre', 256, 256, 'commun')]
_modeles = {o['model'] for o in plan['objets'] if o['type'] == 'maison_glb'}
# le moteur accepte 16 textures par carte et 14 sont prises : celles qui ne servent pas dans la scène laissent leur place
if PACKS: _libres = []                                                        # vraie carte : les anciennes textures servent encore (église, école, boutiques)
elif ZONE == 'essai_maison': TEX_DECOR.pop(); _libres = ['chaume']              # le mur de terre ne sert qu'au pack 01
elif _modeles: _libres = ['chaume', 'tole', 'tole_rouille', 'brique']
else: TEX_DECOR, _libres = [], []                                             # carte « avant » : anciennes maisons seulement
MATERIAUX[:] = [m for m in MATERIAUX if m[0] not in _libres] + [(n, os.path.join(RACINE, 'decors', d, n + '.png'), 'planche', (w, h), 1.0) for n, w, h, d in TEX_DECOR]
MAT_ID.clear(); MAT_INFO.clear(); MAT_ID.update({m[0]: i + 1 for i, m in enumerate(MATERIAUX)}); MAT_INFO.update({m[0]: m for m in MATERIAUX})
assert len(MATERIAUX) <= NB_TEX_MAX

def texture_planche(chemin):
    """texture déjà peinte à la taille de la PSP : 256 couleurs au plus, niveaux réduits ; renvoie comme texture_psp()"""
    from PIL import Image
    im = Image.open(chemin).convert('RGB'); w, h = im.size
    pal = im.quantize(256, method=Image.Quantize.MEDIANCUT); niveaux = []
    while w >= 16 and h >= 16 and len(niveaux) < 4:
        niveaux.append(np.asarray(im.resize((w, h), Image.BOX).quantize(palette=pal, dither=Image.Dither.NONE), np.uint8)); w //= 2; h //= 2
    p = (pal.getpalette()[:768] + [0] * 768)[:768]
    return im.size[0], niveaux, [0xff000000 | (p[3 * i + 2] << 16) | (p[3 * i + 1] << 8) | p[3 * i] for i in range(256)]

def lire_glb(chemin, ranges=False):
    """triangles d'un .glb simple : liste de (points 3x3, uv 3x2, matériau, nom d'objet, teinte 3x3) ; ranges : modèles posés côte à côte dans le fichier, remis à l'origine"""
    b = open(chemin, 'rb').read(); lj = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + lj]); bin_ = b[28 + lj:]
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        ty = {5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}[a['componentType']]
        return np.frombuffer(bin_, ty, a['count'] * n, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, n)
    out = []
    for nd in j['nodes']:
        if 'mesh' not in nd: continue
        ech = np.array(nd.get('scale', (1, 1, 1))); tr = np.array(nd.get('translation', (0, 0, 0)) if not ranges else (0, 0, 0)); qx, qy, qz, qw = nd.get('rotation', (0, 0, 0, 1))
        M = np.array([[1 - 2 * (qy * qy + qz * qz), 2 * (qx * qy - qz * qw), 2 * (qx * qz + qy * qw)], [2 * (qx * qy + qz * qw), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz - qx * qw)], [2 * (qx * qz - qy * qw), 2 * (qy * qz + qx * qw), 1 - 2 * (qx * qx + qy * qy)]])
        for pr in j['meshes'][nd['mesh']]['primitives']:
            p = (acc(pr['attributes']['POSITION']) * ech) @ M.T + tr; uv = acc(pr['attributes']['TEXCOORD_0']); ix = acc(pr['indices']).ravel(); te = np.ones((len(p), 3))
            if 'COLOR_0' in pr['attributes']: c = acc(pr['attributes']['COLOR_0'])[:, :3]; te = (c / {'u1': 255, 'u2': 65535}.get(c.dtype.str[1:], 1)) ** (1 / 2.2)
            for k in range(0, len(ix), 3): out.append((p[ix[k:k + 3]].astype(float), uv[ix[k:k + 3]].astype(float), j['materials'][pr['material']]['name'], nd['name'], te[ix[k:k + 3]]))
    return out

def _touche(O, Dr, T, dmax):
    """O, Dr (n,3) : vrai si le rayon n rencontre un triangle de T (m,3,3) à moins de dmax (Möller-Trumbore)"""
    r = np.zeros(len(O), bool); e1 = T[:, 1] - T[:, 0]; e2 = T[:, 2] - T[:, 0]
    for k in range(0, len(O), 4000):
        o, d = O[k:k + 4000, None], Dr[k:k + 4000, None]; h = np.cross(d, e2[None]); a = (e1[None] * h).sum(-1); ok = np.abs(a) > 1e-9; f = 1 / np.where(ok, a, 1)
        s = o - T[None, :, 0]; u = f * (s * h).sum(-1); q = np.cross(s, e1[None]); v = f * (d * q).sum(-1); t = f * (e2[None] * q).sum(-1)
        r[k:k + 4000] = (ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0.01) & (t < dmax)).any(1)
    return r

def cuire(tris, T):
    """couleurs (0-1) des 3 sommets de chaque triangle ; tris (n,3,3) et T (obstacles) en coordonnées du monde"""
    P = tris.reshape(-1, 3); n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True); N3 = np.repeat(n, 3, 0)
    O = P * 0.94 + np.repeat(tris.mean(1), 3, 0) * 0.06 + N3 * 0.03                  # un peu à l'intérieur du triangle, devant la face
    NB = 48; g = np.arange(NB) + 0.5; r_ = np.sqrt(g / NB); ph = g * 2.39996; loc = np.stack([r_ * np.cos(ph), r_ * np.sin(ph), np.sqrt(1 - g / NB)], 1)
    a = np.where(np.abs(N3[:, 1:2]) < 0.9, [[0, 1, 0]], [[1, 0, 0]]); U = np.cross(a, N3); U /= np.linalg.norm(U, axis=1, keepdims=True); V = np.cross(N3, U)
    Dr = loc[None, :, :1] * U[:, None] + loc[None, :, 1:2] * V[:, None] + loc[None, :, 2:] * N3[:, None]
    ao = 1 - _touche(np.repeat(O, NB, 0), Dr.reshape(-1, 3), T, 3.0).reshape(-1, NB).mean(1); ao = 0.46 + 0.54 * ao
    rs = np.random.default_rng(1); vis = 0                                                # soleil : 8 directions voisines = bord d'ombre adouci
    for _ in range(8): d = SOLEIL + rs.normal(0, 0.06, 3); d /= np.linalg.norm(d); vis = vis + (~_touche(O, np.repeat(d[None], len(O), 0), T, 12.0)) / 8
    h = (0.5 + 0.5 * N3[:, 1])[:, None]; amb = AMB * (TEINTE_CIEL * h + TEINTE_SOL * (1 - h)) * (0.86 + 0.28 * h)     # même formule que eclaire()
    k = amb * ao[:, None] + DIF * np.clip(N3 @ SOLEIL, 0, None)[:, None] * vis[:, None] * TEINTE_SOLEIL
    return k
def _cuire(a): return cuire(*a)
def cuire_tout(tris, T):   # mêmes calculs, répartis sur les processeurs
    import multiprocessing as mp
    with mp.get_context('fork').Pool(os.cpu_count()) as p: return np.concatenate(p.map(_cuire, [(tris[i:i + 60], T) for i in range(0, len(tris), 60)], 1))

def _couper(p, uv, sortie, lmax):   # uv (3, 2) ou (3, 5) avec la teinte
    l = [np.linalg.norm(p[(k + 1) % 3] - p[k]) for k in range(3)]; k = int(np.argmax(l))
    mince = np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0])) / max(l[k], 1e-6) < 0.35
    if l[k] <= (6.0 if mince else lmax): sortie.append((p, uv)); return
    p = np.roll(p, -k, 0); uv = np.roll(uv, -k, 0); m, mu = (p[0] + p[1]) / 2, (uv[0] + uv[1]) / 2
    _couper(np.array([p[0], m, p[2]]), np.array([uv[0], mu, uv[2]]), sortie, lmax); _couper(np.array([m, p[1], p[2]]), np.array([mu, uv[1], uv[2]]), sortie, lmax)

INFO_A = {'boites': [[0, 0, 3.6, 3.15, 4.3]], 'cercles': [[px, 3.15 + 1.03, 0.12] for px in (-3.55, -1.25, 1.25, 3.55)], 'pied': [-3.6, 3.6, -3.15, 4.25]}   # maison A : murs, poteaux de l'auvent
def maison_glb(o):
    global nb_bat
    x, z, yaw = o['x'] - CX, o['z'] - CZ, o.get('yaw', 0.0); th = math.radians(yaw); dos = os.path.join(RACINE, 'decors', o['model'], o['model']); src = lire_glb(dos + '.glb')
    info = json.load(open(dos + '.json')) if os.path.exists(dos + '.json') else INFO_A; px0, px1, pz0, pz1 = info['pied']
    y0 = y_pose(x, z, max(-px0, px1), max(-pz0, pz1), yaw); Pm = repere(x, z, yaw, y0); lots = {}
    monde_ = [(np.array([Pm(*q) for q in p]), np.hstack([uv, te]), m, nom) for p, uv, m, nom, te in src]; T_ = np.array([t[0] for t in monde_ if t[2] != 'touffe'])
    lum = eclaire((190, 200, 170), np.array([0.0, 1.0, 0.0])); compte = {1: 0}
    for p, uv, m, nom in monde_:
        if m == 'touffe':                                                             # herbe : même lumière que les touffes du terrain
            objets.lod = 1; objets.tri_uv(p, [tuple(c[:2]) for c in uv], [abgr(tuple(int(v * (0.62 if c[1] > .5 else 1)) for v in lum)) for c in uv], m); compte[1] += 1; continue
        dec = []; _couper(p, uv, dec, DECOUPE_M_GLB); aire = np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0])) / 2
        if '_pres' in nom or (aire < 0.08 and nom.split('.')[0] not in ('murs', 'toit')): lots.setdefault((m, 1), []).extend(dec)   # petits détails : à moins de 48 m
        elif len(dec) == 1: lots.setdefault((m, 0), []).extend(dec)                   # toujours
        else: lots.setdefault((m, 1), []).extend(dec); lots.setdefault((m, 2), []).append((p, uv))   # découpé de près, entier de loin
    cols = cuire_tout(np.array([q[0] for l in lots.values() for q in l]), T_); n = 0
    for (m, lod), l in lots.items():
        compte[lod] = compte.get(lod, 0) + len(l); objets.lod = lod
        for p, uv in l: objets.tri_uv(p, [tuple(c[:2]) for c in uv], [abgr(tuple(int(v) for v in np.clip(k * t * 255, 0, 255))) for k, t in zip(cols[n:n + 3], uv[:, 2:])], m); n += 3
    objets.lod = 0; print('%s : %d triangles dans Blender ; affichés de près %d, de loin %d ; %d textures' % (o['model'], len(src), compte.get(0, 0) + compte[1], compte.get(0, 0) + compte.get(2, 0), len({t[2] for t in monde_})), flush=True)
    cs, sn = math.cos(th), math.sin(th); L = lambda a, b: (x + a * cs + b * sn, z - a * sn + b * cs)
    ombre_portee(objets, [L(a, b) for a, b in ((px0, pz0), (px1, pz0), (px1, pz1), (px0, pz1))], 6.45, force=0.55)
    boites.extend((*L(a, b), ha, hb, cs, sn, h) for a, b, ha, hb, h in info['boites']); cercles.extend((*L(a, b), r) for a, b, r in info['cercles'])
    emprises.append((x, z, 0.5 * math.hypot(px1 - px0, pz1 - pz0) + 1.7)); nb_bat += 1
DECOUPE_M_GLB = 2.5   # même limite que DECOUPE_M (triangles plus grands écartés par la PSP quand la caméra est tout près)
OBJETS_SPECIAUX = {'maison_glb': maison_glb}
