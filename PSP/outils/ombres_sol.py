"""Ombres du soleil au sol, sur un terrain en pente : 4 images de 512 x 512, une par quart de carte, projetées d'en haut par le moteur (drapeau 5 dans src/monde.c).
   Exécuté par decor_village2.py. Aucun triangle ajouté : les anciens ronds et bandes d'ombre disparaissent."""
def ombres_village():
    from embreex import rtcore_scene as _rs; from embreex.mesh_construction import TriangleMesh as _TM; from PIL import Image, ImageFilter
    ML = np.array([s[2] for s in objets.t[::3]]); M_, L_ = ML % LOD_BASE, ML // LOD_BASE; P_ = np.array([s[0] for s in objets.t], np.float32).reshape(-1, 3, 3); E = -X0; T = 1024
    g_ = (np.arange(T) + .5) / T * 2 * E - E; xx, zz = np.meshgrid(g_, g_)
    def hauteur(x, z):                                                          # comme sol(), sur des tableaux
        u, v = np.clip((x - X0) / PAS, 0, N - 1.001), np.clip((z - Z0) / PAS, 0, N - 1.001); i, j = u.astype(int), v.astype(int); a, b = u - i, v - j; h00, h10, h01, h11 = H[j, i], H[j, i + 1], H[j + 1, i], H[j + 1, i + 1]
        return np.where(a + b <= 1, h00 + (h10 - h00) * a + (h01 - h00) * b, h11 + (h01 - h11) * (1 - a) + (h10 - h11) * (1 - b))
    plats = [MAT_ID[k] for k in ('route', 'chemins', 'taches', 'ombre', 'ombre_douce')]; feu = np.isin(M_, [MAT_ID[k] for k in ('arbres', 'plantes', 'feuillages')]); ok = np.isin(L_, (0, 1, 3)) & ~np.isin(M_, plats)
    c = P_.mean(1); bas = P_[..., 1].max(1) - hauteur(c[:, 0], c[:, 2]) < .8
    s1 = _rs.EmbreeScene(); _TM(s1, P_[ok & ~feu]); s2 = _rs.EmbreeScene(); _TM(s2, P_[ok & feu & ~bas]); O = np.stack([xx, hauteur(xx, zz) + .05, zz], -1).reshape(-1, 3).astype(np.float32); r = np.random.default_rng(3); NS = 10; sol_ = np.zeros(len(O), np.float32)
    for _ in range(NS):
        d = SOLEIL + r.normal(0, .016, 3); d = (d / np.linalg.norm(d)).astype(np.float32); o_ = O.copy(); o_[:, 0] += r.uniform(-.14, .14, len(O)); o_[:, 2] += r.uniform(-.14, .14, len(O)); o_[:, 1] = hauteur(o_[:, 0], o_[:, 2]) + .05
        D_ = np.repeat(d[None], len(O), 0); v = (s1.run(o_, D_) < 0).astype(np.float32); f = s2.run(o_, D_) >= 0; sol_ += v * np.where(f, (r.random(len(O)) < .30).astype(np.float32), 1) / NS
    ciel = np.zeros(len(O), np.float32); NC = 14
    for k in range(NC): ph = k * 2.39996; q = math.sqrt((k + .5) / NC) * .97; d = np.array([math.cos(ph) * q, math.sqrt(1 - q * q), math.sin(ph) * q], np.float32); dist = s1.run(O, np.repeat(d[None], len(O), 0), query='DISTANCE'); ciel += np.where(dist < 5, dist / 5, 1) / NC
    a = np.clip(1 - (.42 * (.35 + .65 * ciel) + .58 * sol_), 0, .78).reshape(T, T); im = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.6)), np.float32).copy()
    if os.environ.get('MAKILA_VOIR'): Image.fromarray(im.astype(np.uint8)).save('/tmp/ombres.png')
    im[[0, -1]] = 0; im[:, [0, -1]] = 0
    for q in range(4): i, j = q % 2, q // 2; OMBRES2['soleil_%d' % q] = im[j * 512:(j + 1) * 512, i * 512:(i + 1) * 512]
    print('ombres au sol : ombre moyenne %.2f' % a.mean(), flush=True)
def texture_ombres(nom):
    """opacité seule (noir chaud), 64 niveaux"""
    im = OMBRES2[nom]; niv = []
    for k in range(4): b = im.reshape(512 >> k, 1 << k, 512 >> k, 1 << k).mean((1, 3)); niv.append(np.clip(b / 4 + .5, 0, 63).astype(np.uint8))
    return 512, niv, [(min(255, i * 4) << 24) | (22 << 16) | (16 << 8) | 18 for i in range(64)] + [0] * 192
