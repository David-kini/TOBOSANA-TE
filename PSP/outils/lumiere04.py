"""Pack 04, éclairage et ombres : lumière cuite des bâtiments, véhicules garés, étals, clôtures et troncs (toutes les cartes de la campagne).
   Exécuté par construire_monde.py, après la découpe des triangles et avant le rangement par morceaux. Ne change que la couleur des sommets :
   ni triangles, ni textures, ni collisions. MAKILA_LUMIERE=ancien : lumière d'avant.
   Pour chaque sommet : part du ciel visible (coins, dessous de toit, objets voisins) et soleil caché ou non par ce qui l'entoure.
   La couleur est multipliée par (lumière avec obstacles) / (lumière sans obstacle), donc les teintes d'origine sont gardées.
   Demande le module embreex (lancer de rayons, sur le PC de fabrication seulement ; rien n'est ajouté au jeu)."""
import time
from embreex import rtcore_scene as _rs
from embreex.mesh_construction import TriangleMesh as _TM

def cuire_objets(liste):
    t0 = time.time(); n = len(liste) // 3
    P = np.array([s[0] for s in liste], np.float32).reshape(-1, 3, 3); M = np.array([s[2] for s in liste[::3]]) % LOD_BASE; LOD = np.array([s[2] for s in liste[::3]]) // LOD_BASE
    C = np.array([s[1] for s in liste], np.uint32).reshape(-1, 3)
    noms = {i: k for k, i in MAT_ID.items()}; NEUVES = [MAT_ID[k] for k in ('mur_brique', 'toit_tole', 'menuiserie', 'mur_terre') if k in MAT_ID]
    FEUILLES = [MAT_ID[k] for k in ('feuilles', 'feuilles_sombre', 'feuillages', *globals().get('FEUILLES_PLUS', ())) if k in MAT_ID]
    flamme = np.zeros(n, bool)                                                  # flammes et fumées peintes : elles éclairent, on n'y touche pas
    for k in range(n):
        if M[k] == 0 and tuple(float(q) for q in liste[3 * k][0]) in BRUTS: flamme[k] = True
    solide = (np.isin(M, list(AO_MATS) + NEUVES)) & ~flamme; feuille = np.isin(M, FEUILLES) & np.isin(LOD, (0, 1, 3))
    e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]; N = np.cross(e1, e2); L = np.linalg.norm(N, axis=1); solide &= L > 1e-7; N = N / np.maximum(L, 1e-9)[:, None]
    sc = _rs.EmbreeScene(); _TM(sc, P[solide & np.isin(LOD, (0, 1, 3, 4))]); sf = None
    if feuille.any(): sf = _rs.EmbreeScene(); _TM(sf, P[feuille])
    cible = np.flatnonzero(solide & np.isin(M, list(AO_MATS))); Q = P[cible]; Nq = N[cible]; m = len(cible)
    # points de mesure : près des sommets ; pour les grands triangles vus de loin, moyenne sur toute la face (même clarté de loin que de près)
    ar = np.stack([np.linalg.norm(Q[:, (k + 1) % 3] - Q[:, k], axis=1) for k in range(3)], 1).max(1); grand = ar > DECOUPE_M * 1.3
    G = Q.mean(1, keepdims=True); ECART = 0.12; O = Q * 0.80 + G * 0.20 + Nq[:, None] * ECART   # 12 cm devant la face : les volets, affiches et bandeaux collés au mur ne font pas de tache
    B7 = np.array([[1, 1, 1], [4, 1, 1], [1, 4, 1], [1, 1, 4], [3, 3, 1], [3, 1, 3], [1, 3, 3]], float); B7 /= B7.sum(1, keepdims=True)
    O2 = np.einsum('kj,njd->nkd', B7, Q[grand]) + Nq[grand][:, None] * ECART
    pts = np.concatenate([O[~grand].reshape(-1, 3), O2.reshape(-1, 3)]).astype(np.float32); nrm = np.concatenate([np.repeat(Nq[~grand], 3, 0), np.repeat(Nq[grand], 7, 0)]).astype(np.float32)
    NB = 40; g = np.arange(NB) + 0.5; r_ = np.sqrt(g / NB); ph = g * 2.39996; loc = np.stack([r_ * np.cos(ph), r_ * np.sin(ph), np.sqrt(1 - g / NB)], 1).astype(np.float32)
    a = np.where(np.abs(nrm[:, 1:2]) < 0.9, [[0, 1, 0]], [[1, 0, 0]]).astype(np.float32); U = np.cross(a, nrm); U /= np.linalg.norm(U, axis=1, keepdims=True); V = np.cross(nrm, U)
    ferme = np.zeros(len(pts), np.float32)
    for d in loc:
        D = (d[0] * U + d[1] * V + d[2] * nrm).astype(np.float32); dist = sc.run(pts, D, query='DISTANCE'); ferme += np.clip(1 - dist / 2.6, 0, 1) ** 0.5
    ao = 1 - 0.62 * ferme / NB                                                   # un coin fermé garde 40 % de la lumière du ciel : jamais noir
    rs = np.random.default_rng(1); vis = np.zeros(len(pts), np.float32); NS = 8
    for _ in range(NS):                                                         # 8 directions voisines du soleil : bord d'ombre adouci
        d = SOLEIL + rs.normal(0, 0.05, 3); d = (d / np.linalg.norm(d)).astype(np.float32); D = np.repeat(d[None], len(pts), 0)
        v = np.where(sc.run(pts, D, query='DISTANCE') < 14, 0.0, 1.0)
        if sf is not None: v *= np.where(sf.run(pts, D, query='DISTANCE') < 14, 0.45, 1.0)       # feuillage : lumière tamisée
        vis += v / NS
    h = (0.5 + 0.5 * nrm[:, 1])[:, None]; amb = AMB * (TEINTE_CIEL * h + TEINTE_SOL * (1 - h)) * (0.86 + 0.28 * h); sol_ = DIF * np.clip(nrm @ SOLEIL, 0, None)[:, None] * TEINTE_SOLEIL
    R = (amb * ao[:, None] + sol_ * vis[:, None]) / (amb + sol_); n1 = 3 * int((~grand).sum()); K = np.empty((m, 3, 3))
    K[~grand] = R[:n1].reshape(-1, 3, 3); K[grand] = R[n1:].reshape(-1, 7, 3).mean(1, keepdims=True)
    # sommets communs à une même face : même valeur (pas de facettes)
    p1 = np.flatnonzero(~grand); cle = np.concatenate([np.round(Q[p1].reshape(-1, 3) * 50), np.round(np.repeat(Nq[p1], 3, 0) * 20)], 1).astype(np.int64)
    _, inv = np.unique(cle, axis=0, return_inverse=True); inv = inv.ravel(); nbk = np.bincount(inv).astype(float); k1 = K[p1].reshape(-1, 3)
    K[p1] = np.stack([np.bincount(inv, k1[:, c]) / nbk for c in range(3)], 1)[inv].reshape(-1, 3, 3)
    K = np.maximum(1 - (1 - K) * 0.88, 0.50)                                      # contraste modéré : la même carte sert par beau temps et par temps couvert
    c = C[cible]; rvb = np.stack([c & 255, c >> 8 & 255, c >> 16 & 255], 2) * K; rvb = np.clip(rvb, 0, 255).astype(np.uint32); c = (c & 0xff000000) | rvb[..., 2] << 16 | rvb[..., 1] << 8 | rvb[..., 0]
    for i, k in enumerate(cible):
        for j in range(3): s = liste[3 * k + j]; liste[3 * k + j] = (s[0], int(c[i, j]), s[2], s[3])
    print('lumière 04 : %d triangles, ombre moyenne %.2f, soleil visible %.0f %%, %.0f s' % (m, K.mean(), 100 * vis[nrm @ SOLEIL > .1].mean(), time.time() - t0), flush=True)
