"""textures_village.py : textures des villages (27/12), écrites dans decors/village/. Mêmes sources que textures_ville.py (Poly Haven CC0, dessins faits ici) ; demande
   les rendus de arbres_blender.py ($RENDUS). feuillages.png et plantes.png gardent les cases du pack 02 : tous les modèles de plantes s'en servent sans changement."""
import os, sys, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from textures_ville import A, I, bruit, drapeau, lire, lisse, norme, texte, user, REN, RAC
DST = os.path.join(RAC, 'PSP', 'decors', 'village')
PLANCHES_V = {
 'arbres': {'touffe_a': (0, 0, 192, 192), 'touffe_b': (192, 0, 384, 192), 'touffe_c': (0, 192, 192, 384), 'jacaranda': (192, 192, 384, 384), 'palme': (0, 384, 256, 480), 'haie': (256, 384, 512, 512), 'fleurs': (384, 0, 512, 64), 'fougere': (384, 64, 512, 192), 'jacaranda2': (384, 192, 512, 320), 'mur_vert': (384, 320, 512, 384)},
 'panneaux': {'ecole': (0, 0, 512, 96), 'marche': (0, 96, 256, 144), 'eglise': (256, 96, 512, 144), 'sante': (0, 144, 256, 192), 'e_alim': (256, 144, 512, 192), 'e_pharma': (0, 192, 256, 240), 'e_coif': (256, 192, 512, 240), 'e_quinc': (0, 240, 256, 256 + 32), 'e_cred': (256, 240, 512, 256 + 32), 'drapeau': (0, 288, 128, 384), 'bienvenue': (128, 288, 512, 384),
              'bache_bleue': (0, 384, 128, 512), 'bache_blanche': (128, 384, 256, 512), 'bache_beige': (256, 384, 384, 512), 'pagnes': (384, 384, 512, 512)}}
def save(nom, im): im.save(os.path.join(DST, nom + '.png')); print(nom, im.size)
def ren(n): return Image.open(os.path.join(REN, n + '.png')).convert('RGBA')
def sources():
    return [ren('branche_island_tree_%s' % s) for s in ('01_0', '02_0', '02_2', '03_1', '01_2')], [ren('branche_tree_small_02_%d' % k) for k in (0, 1, 2)]
def touffe(W, H, src, nb, vert, q, ray=.33, forme=(1, 1), violet=False, taille=(.40, .56)):
    """bouquet de branches photographiées, du fond (sombre) vers l'avant (clair, surtout en haut)"""
    a = Image.new('RGBA', (W, H), (0, 0, 0, 0)); T = min(W, H); l = [(W / 2 + math.cos(k * 2.39996) * math.sqrt((k + .5) / nb) * ray * W * forme[0], H / 2 + math.sin(k * 2.39996) * math.sqrt((k + .5) / nb) * ray * H * forme[1]) for k in range(nb)]; q.shuffle(l)
    for k, (cx, cy) in enumerate(l):
        b = q.choice(src); t = int(T * q.uniform(*taille)); b = b.rotate(q.uniform(0, 360), resample=Image.BICUBIC).resize((t, t), Image.LANCZOS); f = (.42 + .62 * k / nb) * (1.12 - .38 * cy / H); c = A(b).copy()
        if violet and k > nb * violet: g = c[..., :3].mean(-1, keepdims=True); v = np.array([1.62, 1.22, 2.45]) * q.uniform(.9, 1.15); c[..., :3] = np.minimum(255, g * v * 1.18 + 14) * f
        else: c[..., :3] *= f * np.array(vert)
        b = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8), 'RGBA'); a.alpha_composite(b, (max(0, int(cx - t / 2)), max(0, int(cy - t / 2)))) if 0 <= cx - t / 2 and cx + t / 2 <= W and 0 <= cy - t / 2 and cy + t / 2 <= H else a.paste(b, (int(cx - t / 2), int(cy - t / 2)), b)
    return a
def bruler(im, g=1.0): c = A(im).copy(); c[..., :3] = np.clip((c[..., :3] / 255) ** g * 255, 0, 255); return Image.fromarray(c.astype(np.uint8), 'RGBA')
def arbres():
    q = random.Random(19); B1, B2 = sources(); im = Image.new('RGBA', (512, 512), (0, 0, 0, 0)); C = PLANCHES_V['arbres']
    def poser(n, a): x0, y0, x1, y1 = C[n]; im.paste(a.resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0))
    poser('touffe_a', touffe(768, 768, B1, 46, (1.02, 1.38, .66), q)); poser('touffe_b', touffe(768, 768, B1 + B2, 46, (1.12, 1.30, .58), q)); poser('touffe_c', touffe(768, 768, B2, 40, (1.20, 1.24, .60), q))
    poser('jacaranda', touffe(768, 768, B1, 58, (.85, 1.1, .6), q, violet=.16)); poser('jacaranda2', touffe(512, 512, B1, 40, (.85, 1.1, .6), q, violet=.05)); poser('haie', touffe(1024, 512, B1, 60, (1.0, 1.4, .66), q, .42, (1.0, .82)))
    p = ren('palme'); p = p.crop(p.getbbox()); c = A(p).copy(); c[..., :3] *= (.66, .72, .5); poser('palme', Image.fromarray(np.clip(c, 0, 255).astype(np.uint8), 'RGBA'))
    W, H = 768, 384; a = Image.new('RGBA', (W, H), (0, 0, 0, 0)); brins(a, q, 620, (0, W), H, .35, .98, [(74, 116, 34), (104, 142, 48), (52, 88, 26)], 6); d = ImageDraw.Draw(a)
    for k in range(80): x, y = q.uniform(20, W - 20), q.uniform(.08, .6) * H; s = q.uniform(5, 10); d.ellipse([x - s, y - s, x + s, y + s], fill=(*q.choice([(226, 60, 40), (240, 190, 40), (236, 226, 210), (226, 60, 40)]), 255))
    poser('fleurs', a); a = Image.new('RGBA', (768, 768), (0, 0, 0, 0))
    for k in range(26): t = -1.45 + 2.9 * ((k * 7) % 26) / 25; feuille(a, (384, 740), t, q.uniform(.62, .95) * 640, 46, tuple(int(v * q.uniform(.6, 1.15)) for v in (84, 128, 44)), q)
    poser('fougere', a); poser('mur_vert', touffe(768, 384, B1, 70, (.8, 1.1, .5), q, .48, (1.0, .9))); save('arbres', im)
def brins(a, q, nb, xs, H, h0, h1, cols, w, y0=None, courbe=.34, touffes=0):
    """brins d'herbe fins et courbés, du fond vers l'avant"""
    d = ImageDraw.Draw(a); y0 = H if y0 is None else y0; pieds = [q.uniform(xs[0] + (xs[1] - xs[0]) * .28, xs[1] - (xs[1] - xs[0]) * .28) for _ in range(touffes)]
    for k in range(nb):
        x = q.choice(pieds) + q.gauss(0, (xs[1] - xs[0]) * .05) if touffes else q.uniform(xs[0] + w, xs[1] - w); h = q.uniform(h0, h1) * H; t = q.uniform(-1, 1) * courbe; g = (.45 + .6 * k / nb) * q.uniform(.85, 1.15); c = q.choice(cols); n = 5; L, R_ = [], []
        for i in range(n + 1): s = i / n; px = min(xs[1] - 3, max(xs[0] + 3, x + t * h * s * s * 1.5)); py = y0 - h * s * (1 - .18 * abs(t) * s); l = w * (1 - s) ** .7 * .5 + .4; L.append((px - l, py)); R_.append((px + l, py))
        for i in range(n): m = g * (.62 + .5 * (i + .5) / n); d.polygon([L[i], R_[i], R_[i + 1], L[i + 1]], fill=(*[int(min(255, v * m)) for v in c], 255))
def feuille(a, p, t, L, w, c, q):
    """fronde : nervure et folioles"""
    d = ImageDraw.Draw(a); x, y = p; e = math.pi / 2 - t; n = 16; pts = []
    for i in range(n + 1): s = i / n; pts.append((x, y)); x += math.cos(e) * L / n; y -= math.sin(e) * L / n; e -= t * .10 + (.03 if t > 0 else -.03)
    for i in range(1, n):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]; u = math.atan2(y1 - y0, x1 - x0); l = w * math.sin(math.pi * (i + .8) / (n + 1)) ** .7
        for s in (-1, 1): f = q.uniform(.8, 1.15) * (1.08 if s > 0 else .85); v = u + s * 1.05; ex, ey = x0 + math.cos(v) * l * 1.5, y0 + math.sin(v) * l * 1.5; d.polygon([(x0, y0), ((x0 + ex) / 2 + math.cos(u) * 9, (y0 + ey) / 2 + math.sin(u) * 9), (ex, ey), ((x0 + ex) / 2 - math.cos(u) * 5, (y0 + ey) / 2 - math.sin(u) * 5)], fill=(*[int(min(255, k * f)) for k in c], 255))
    d.line(pts, fill=(*[int(k * .7) for k in c], 255), width=4)
def feuillages():
    q = random.Random(23); B1, B2 = sources(); im = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
    for k, (s, v) in enumerate(((B1 + B2, (1.14, 1.36, .60)), (B1, (.92, 1.24, .60)), (B1, (1.10, 1.44, .66)), (B2, (1.75, 1.30, .72)))): im.paste(touffe(512, 512, s, 34, v, q, .30, taille=(.42, .60)).resize((128, 128), Image.LANCZOS), (128 * (k % 2), 128 * (k // 2)))
    save('feuillages', im)
def plantes():
    q = random.Random(29); r = np.random.default_rng(3); src = Image.open(os.path.join(RAC, 'PSP', 'decors', 'vegetation', 'textures', 'plantes.png')).convert('RGBA'); K = 6; im = src.copy()
    def zone(x0, y0, x1, y1, f): a = Image.new('RGBA', ((x1 - x0) * K, (y1 - y0) * K), (0, 0, 0, 0)); f(a, *a.size); im.paste(Image.new('RGBA', (x1 - x0, y1 - y0), (0, 0, 0, 0)), (x0, y0)); im.paste(a.resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0))
    zone(0, 130, 64, 192, lambda a, W, H: brins(a, q, 150, (0, W), H, .35, .97, [(78, 118, 36), (110, 146, 52), (58, 94, 28), (132, 148, 66)], 13, courbe=.42, touffes=9))
    zone(0, 194, 64, 256, lambda a, W, H: brins(a, q, 130, (0, W), H, .35, .97, [(168, 142, 78), (190, 164, 98), (134, 112, 58), (120, 126, 58)], 11, courbe=.42, touffes=9))
    zone(64, 130, 128, 256, lambda a, W, H: brins(a, q, 120, (0, W), H, .40, .98, [(80, 116, 38), (108, 140, 54), (56, 90, 30), (150, 146, 76)], 12, courbe=.22, touffes=10))
    c = A(im).copy(); g = bruit(256, 256, (1.4, 4), r)[..., None]; c[:128, :, :3] = np.clip(c[:128, :, :3] * np.array([.98, 1.02, .82]) * (.72 + .56 * g[:128]), 0, 255)   # feuilles de bananier : nervures, reflets
    c[128:, 192:, :3] = np.clip(c[128:, 192:, :3] * (.7 + .6 * g[128:, 192:]), 0, 255); save('plantes', Image.fromarray(c.astype(np.uint8), 'RGBA'))
def sols():
    r = np.random.default_rng(41); d = os.path.join(RAC, 'PSP', 'decors', 'sols', 'textures')
    # route : terre rouge battue, ornières tassées et luisantes, bourrelets clairs, cailloux ; bords mangés par l'herbe
    b = norme(A(lire('red_dirt_mud_01', 512)), (0,) * 3, .95, .9); p = norme(A(lire('red_laterite_soil_stones', 512)), (0,) * 3, .9, .9); x = np.linspace(0, 1, 512)[None, :]; dec = (bruit(512, 512, 130, r) - .5) * .10; orn = sum(k * np.exp(-((x + dec - c) / s) ** 2) for c, s, k in ((.30, .040, 1.0), (.68, .042, 1.0), (.42, .030, .55), (.56, .030, .5), (.19, .03, .35), (.80, .03, .4)))
    bor = sum(np.exp(-((x + dec - c) / .022) ** 2) for c in (.245, .355, .625, .735)); n = bruit(512, 512, 60, r); k = np.array([184, 104, 62]) * (.90 + .22 * n[..., None]) + b * .55 + p * .40; k = k * (1 - .27 * np.clip(orn, 0, 1)[..., None]) + np.array([26, 22, 16]) * bor[..., None]; k += (bruit(512, 512, 1.5, r)[..., None] - .5) * 26
    e = np.minimum(x, 1 - x); al = lisse(e + (bruit(512, 512, 34, r) - .5) * .15 + (bruit(512, 512, 8, r) - .5) * .09, .055, .15); save('route', Image.merge('RGBA', (*I(k).split(), I(al * 255))).resize((256, 256), Image.LANCZOS))
    ref = A(Image.open(os.path.join(d, 'route.png')).convert('RGBA')); m0 = (ref[..., :3] * ref[..., 3:]).sum((0, 1)) / ref[..., 3].sum(); f = np.array([184, 104, 62]) * .97 / m0
    for nom in ('chemins', 'taches'):   # même terre que la route ; l'eau des flaques (grise) garde sa teinte
        a = A(Image.open(os.path.join(d, nom + '.png')).convert('RGBA')).copy(); s = lisse(a[..., :3].max(-1) - a[..., :3].min(-1), 14, 40)[..., None]; a[..., :3] = a[..., :3] * (1 - s) + a[..., :3] * f * s; save(nom, Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA'))
    a = norme(A(lire('leafy_grass', 512)).mean(-1, keepdims=True).repeat(3, -1), (0,) * 3, 1.25, .9) * .9 + norme(A(lire('grass_path_2', 512)).mean(-1, keepdims=True).repeat(3, -1), (0,) * 3, 1.0, .9) * .35; save('herbe', I(a + 206).resize((256, 256), Image.LANCZOS))
    a = norme(A(lire('red_laterite_soil_stones', 512)).mean(-1, keepdims=True).repeat(3, -1), (0,) * 3, 1.0, .9) * .75 + norme(A(lire('red_dirt_mud_01', 512)).mean(-1, keepdims=True).repeat(3, -1), (0,) * 3, 1.0, .9) * .6; save('terre', I(a + 206).resize((256, 256), Image.LANCZOS))
def panneaux(ecole='DE KIVUNDA', eglise='PAROISSE DE KIVUNDA', lieu='KIVUNDA', nom='panneaux'):
    r = np.random.default_rng(8); im = Image.new('RGB', (512, 512), (226, 221, 208)); C = PLANCHES_V['panneaux']; bleu = (24, 62, 150)
    def fond(n, c, cad=None):
        x0, y0, x1, y1 = C[n]; d = ImageDraw.Draw(im); d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=c)
        if cad: d.rectangle([x0 + 3, y0 + 3, x1 - 4, y1 - 4], outline=cad, width=2)
        return x0, y0, x1, y1
    x0, y0, x1, y1 = fond('ecole', (236, 234, 226), bleu); texte(im, 256, 30, 'ÉCOLE PRIMAIRE', 44, bleu, 'inter', larg=400); texte(im, 256, 70, ecole, 44, bleu, 'inter', larg=min(420, 30 * len(ecole)))
    for n, t, c, k in (('marche', 'MARCHÉ', (238, 234, 222), bleu), ('eglise', eglise, (238, 232, 214), (110, 52, 30)), ('sante', 'CENTRE DE SANTÉ', (238, 240, 236), (20, 120, 64)), ('e_alim', 'ALIMENTATION', (180, 40, 32), (246, 240, 224)), ('e_pharma', 'PHARMACIE', (240, 240, 232), (18, 120, 60)), ('e_coif', 'SALON DE COIFFURE', (34, 88, 160), (244, 240, 224)), ('e_quinc', 'QUINCAILLERIE', (222, 170, 40), (40, 34, 24)), ('e_cred', 'CRÉDIT - UNITÉS', (208, 92, 32), (250, 244, 230))):
        x0, y0, x1, y1 = fond(n, c, k); texte(im, (x0 + x1) / 2, (y0 + y1) / 2 + 1, t, 34, k, larg=min(x1 - x0 - 26, 17 * len(t)))
    im.paste(drapeau(128, 96), C['drapeau'][:2]); x0, y0, x1, y1 = fond('bienvenue', (232, 226, 208), (60, 90, 50)); texte(im, (x0 + x1) / 2, y0 + 34, 'BIENVENUE À', 32, (60, 90, 50), larg=170); texte(im, (x0 + x1) / 2, y0 + 68, lieu, 44, (60, 90, 50), 'inter', larg=min(340, 33 * len(lieu))); im = user(im, r, .26, 18)
    for n, c in (('bache_bleue', (34, 92, 190)), ('bache_blanche', (226, 224, 214)), ('bache_beige', (206, 178, 128))):   # toile : plis, coutures, poussière
        t = 128; pl = bruit(t, t, (30, 8), r) * .6 + bruit(t, t, (10, 26), r) * .4; a = np.array(c) * (.74 + .52 * pl[..., None]) + (bruit(t, t, 1.2, r)[..., None] - .5) * 10; a[:, ::32] *= .86; q = lisse(bruit(t, t, 16, r), .55, .8)[..., None] * .22; a = a * (1 - q) + np.array([164, 116, 82]) * q; im.paste(I(a), C[n][:2])
    q = random.Random(7); a = Image.new('RGB', (512, 512)); d = ImageDraw.Draw(a)
    for k in range(4):   # quatre pagnes
        y = k * 128; f, m1, m2 = [((28, 70, 150), (240, 180, 50), (200, 50, 40)), ((190, 60, 30), (244, 210, 90), (40, 30, 26)), ((30, 110, 80), (240, 236, 210), (230, 140, 40)), ((110, 36, 90), (240, 150, 60), (250, 230, 200))][k]; d.rectangle([0, y, 512, y + 128], fill=f)
        for i in range(9):
            for j in range(2): cx, cy = (i + .5 * j) * 64, y + 32 + 64 * j; d.ellipse([cx - 24, cy - 24, cx + 24, cy + 24], fill=m1); d.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=m2); d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=m1)
    im.paste(a.resize((128, 128), Image.LANCZOS), C['pagnes'][:2]); save(nom, im)
def panneaux_lieux():
    """les mêmes enseignes, au nom de chaque lieu"""
    for n, e, p, l in (('mabila', 'DE MABILA', 'PAROISSE DE MABILA', 'MABILA'), ('pinga', 'DE PINGA', 'PAROISSE DE PINGA', 'PINGA'), ('sud_kivu', 'DU LAC', 'PAROISSE DU LAC', 'LA RIVE DU LAC'), ('camps', 'DU CAMP', 'CHAPELLE DU CAMP', 'CAMP DES DÉPLACÉS'), ('fuite', 'DE MABILA', 'PAROISSE DE MABILA', 'MABILA')): panneaux(e, p, l, 'panneaux_' + n)
def ecorce():
    """écorce : longues plaques et fissures verticales, lichens clairs"""
    r = np.random.default_rng(77); a = bruit(512, 512, (60, 7), r) * .55 + bruit(512, 512, (24, 3), r) * .45; f = np.clip(1 - np.abs(bruit(512, 512, (90, 13), r) - .5) * 9, 0, 1) * .9; g = bruit(512, 512, 3, r); l = lisse(bruit(512, 512, 34, r), .60, .74)[..., None] * .5
    c = np.array([168, 150, 130]) * (.62 + .76 * a[..., None]) * (1 - .62 * f[..., None]) + (g[..., None] - .5) * 34; c = c * (1 - l) + np.array([176, 178, 152]) * (.7 + .5 * g[..., None]) * l; save('ecorce', I(c).resize((128, 128), Image.LANCZOS))
def foret():
    """arbres_mabila.png : la planche des arbres, avec hibiscus et feuillage de forêt à la place des jacarandas ; ruisseau et rochers moussus"""
    q = random.Random(31); r = np.random.default_rng(12); B1, B2 = sources(); im = Image.open(os.path.join(DST, 'arbres.png')).convert('RGBA'); C = PLANCHES_V['arbres']
    def poser(n, a): x0, y0, x1, y1 = C[n]; im.paste(a.resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0))
    poser('jacaranda', touffe(768, 768, B1 + B2, 34, (.86, 1.22, .60), q, .36, (1.0, .74), taille=(.34, .48)))
    a = Image.new('RGBA', (768, 768), (0, 0, 0, 0)); d = ImageDraw.Draw(a)                              # hibiscus : grandes feuilles vernies, fleurs rouges à cinq pétales
    for k in range(110):
        t = q.uniform(0, 6.28); u = math.sqrt(q.random()); x, y = 384 + math.cos(t) * u * 300, 420 + math.sin(t) * u * 300; e = math.atan2(y - 760, x - 384) + q.uniform(-.9, .9); L, w = q.uniform(120, 175), q.uniform(34, 50); f = (.42 + .75 * k / 110) * q.uniform(.85, 1.15); c = [int(min(255, v * f)) for v in (74, 132, 48)]
        P = [(x + math.cos(e) * L * (s - .5) - math.sin(e) * w * o * math.sin(math.pi * s ** .8), y + math.sin(e) * L * (s - .5) + math.cos(e) * w * o * math.sin(math.pi * s ** .8)) for o, ss in ((1, np.linspace(0, 1, 9)), (-1, np.linspace(1, 0, 9))) for s in ss]; d.polygon(P, fill=(*c, 255)); d.line([P[0], P[8]], fill=(*[min(255, int(v * 1.35 + 14)) for v in c], 255), width=4); d.polygon(P[:9], fill=(*[int(v * .84) for v in c], 255)); d.line([P[0], P[8]], fill=(*[min(255, int(v * 1.35 + 14)) for v in c], 255), width=3)
    for x, y, s in ((230, 300, 105), (500, 240, 120), (420, 470, 95), (600, 430, 88), (300, 560, 80)):
        for k in range(5): t = k * 1.2566 + s; px, py = x + math.cos(t) * s * .56, y + math.sin(t) * s * .56; [d.ellipse([px - s * g, py - s * g, px + s * g, py + s * g], fill=(*co, 255)) for g, co in ((.50, (150, 22, 24)), (.45, (216, 40, 38)), (.28, (236, 74, 60)))]
        d.ellipse([x - s * .2, y - s * .2, x + s * .2, y + s * .2], fill=(120, 14, 22, 255)); d.line([(x, y), (x + s * .5, y - s * .55)], fill=(250, 214, 90, 255), width=9)
    poser('jacaranda2', a); save('arbres_mabila', im)
    H = W = 512; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); out = np.zeros((256, 256, 3), np.float32)      # eau : moitié gauche calme, moitié droite rapide ; se répète dans le sens du courant (vertical)
    for k, (deb, f1) in enumerate(((.69, .10), (.54, .62))):
        g = np.random.default_rng(5 + k); n1, n2, n3 = bruit(512, 512, (70, 9), g), bruit(512, 512, (26, 5), g), bruit(512, 512, (9, 3), g); u = np.abs(xx / 511 - .5) * 2; ec = lisse(n1 * .45 + n2 * .35 + n3 * .30 + .16 * u ** 3, deb, deb + .16); b = np.array([62, 78, 70]) * (1 - .45 * n2[..., None]) + np.array([40, 62, 70]) * n1[..., None]; b = b * (1 - ec[..., None]) + np.array([232, 238, 236]) * (.78 + .3 * n3[..., None]) * ec[..., None]
        out[:, 128 * k:128 * (k + 1)] = A(I(b).resize((128, 256), Image.LANCZOS))
    save('eau', I(out))
    a = norme(A(lire('mossy_rock', 512)), (0,) * 3, 1.25, .9); m = lisse(bruit(512, 512, 40, r) * .6 + bruit(512, 512, 9, r) * .4, .50, .66)[..., None]; save('roche', I((a + 128) * (1 - m) * np.array([1.0, .97, .90]) + (a * .8 + np.array([88, 104, 48])) * m).resize((256, 256), Image.LANCZOS))
if __name__ == '__main__':
    os.makedirs(DST, exist_ok=True)
    for f in ([globals()[a] for a in sys.argv[1:]] or [arbres, feuillages, plantes, sols, panneaux]): f()
