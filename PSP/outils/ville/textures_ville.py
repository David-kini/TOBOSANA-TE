"""textures_ville.py : textures de la ville de Goma (27/12), écrites dans decors/ville/. Demande les rendus de facades_blender.py et arbres_blender.py ($RENDUS).
   Sources : Poly Haven (CC0) et dessins faits ici. Les plans des planches (cases en pixels) sont dans PLANCHES : decor_goma2.py s'en sert."""
import os, sys, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance
RAC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); TEX = os.path.join(RAC, 'ASSETS', 'source', 'polyhaven', 'textures')
DST = os.path.join(RAC, 'PSP', 'decors', 'ville'); REN = os.environ.get('RENDUS', '/tmp/rendus_ville')
PLANCHES = {
 'panneaux': {'goma': (0, 0, 384, 128), 'drapeau': (384, 0, 512, 96), 'rdc': (0, 128, 320, 352), 'fardc': (0, 352, 512, 448), 'lac': (320, 128, 512, 240), 'station': (320, 240, 512, 288), 'e_alim': (320, 288, 512, 320), 'e_pharma': (320, 320, 512, 352), 'e_coif': (0, 448, 192, 480), 'e_quinc': (0, 480, 192, 512), 'e_cred': (192, 448, 384, 480), 'e_hotel': (192, 480, 384, 512), 'e_resto': (384, 448, 512, 480), 'e_banque': (384, 480, 512, 512), 'stop': (384, 96, 512, 128)},
 'divers': {'parasol_bleu': (0, 0, 128, 128), 'parasol_rouge': (128, 0, 256, 128), 'parasol_multi': (256, 0, 384, 128), 'parasol_jaune': (384, 0, 512, 128), 'fruits_1': (0, 128, 128, 192), 'fruits_2': (128, 128, 256, 192), 'fruits_3': (256, 128, 384, 192), 'caisse': (384, 128, 512, 192), 'sacs': (0, 192, 256, 320), 'planches': (256, 192, 512, 256), 'bordure': (256, 256, 512, 288), 'glissiere': (256, 288, 512, 352), 'pompe': (0, 320, 96, 512), 'cageot': (96, 320, 224, 384), 'bache_v': (96, 384, 224, 512), 'beton': (224, 352, 352, 480), 'poteau': (352, 352, 384, 512), 'pagne': (384, 352, 512, 480), 'auvent': (224, 480, 352, 512), 'vert': (384, 480, 512, 512)},
 'marquages': {'zebre': (0, 0, 128, 256), 'tiret': (128, 0, 160, 256), 'ligne': (160, 0, 192, 256), 'regard': (192, 0, 256, 64), 'huile': (256, 0, 384, 128), 'flaque': (384, 0, 512, 128), 'papiers': (256, 128, 384, 256), 'gravats': (384, 128, 512, 256), 'reprise': (0, 256, 256, 512), 'fissure': (256, 256, 512, 512), 'fleche': (192, 64, 256, 256)},
 'arbres': {'touffe_a': (0, 0, 256, 256), 'touffe_b': (256, 0, 512, 256), 'palme': (0, 256, 320, 384), 'haie': (0, 384, 320, 512), 'touffe_c': (320, 256, 512, 448), 'fleurs': (320, 448, 512, 512)},
 'fer': {'grille': (0, 0, 128, 128), 'treillis': (128, 0, 256, 256), 'grillage': (0, 128, 128, 256)}}
def lire(nom, t=None, sat=1.0, lum=1.0):
    d = os.path.join(TEX, nom); im = Image.open(os.path.join(d, next(f for f in os.listdir(d) if 'diff' in f.lower()))).convert('RGB')
    if t: im = im.resize((t, t), Image.LANCZOS)
    return ImageEnhance.Brightness(ImageEnhance.Color(im).enhance(sat)).enhance(lum)
def bruit(h, w, ech, r):
    ey, ex = ech if isinstance(ech, tuple) else (ech, ech); fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None]
    a = np.fft.irfft2(np.fft.rfft2(r.standard_normal((h, w))) * np.exp(-((fy * ey) ** 2 + (fx * ex) ** 2) * 6), (h, w)); a = (a - a.mean()) / a.std(); return np.clip(a * .22 + .5, 0, 1)
def lisse(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def A(im): return np.asarray(im, np.float32)
def I(a): return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
def norme(a, moy, contraste=1.0, plat=0):
    """ramène une matière à une couleur moyenne ; plat : enlève les grandes taches (elles se verraient se répéter)"""
    if plat: b = np.stack([np.asarray(I(a[..., k]).resize((8, 8), Image.BOX).resize(a.shape[1::-1], Image.BICUBIC), np.float32) for k in range(3)], -1); a = a - (b - b.mean((0, 1))) * plat
    m = a.mean((0, 1)); return (a - m) * contraste + np.array(moy)
def police(t, gras='DejaVuSans-Bold'): return ImageFont.truetype({'DejaVuSans-Bold': '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 'inter': '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf', 'etroit': '/usr/share/fonts/truetype/crosextra/Carlito-Bold.ttf'}[gras], t)
def texte(im, cx, cy, s, h, coul, p='etroit', larg=None):
    """texte centré ; larg : largeur imposée"""
    f = police(h * 2, p); b = f.getbbox(s); t = Image.new('L', (b[2] - b[0] + 4, b[3] - b[1] + 4)); ImageDraw.Draw(t).text((2 - b[0], 2 - b[1]), s, 255, f); l = larg or t.width / 2; t = t.resize((int(l), max(1, int(t.height / 2))), Image.LANCZOS); im.paste(Image.new('RGB', t.size, coul), (int(cx - t.width / 2), int(cy - t.height / 2)), t)
def drapeau(w, h):
    k = 4; W, H = w * k, h * k; im = Image.new('RGB', (W, H), (0, 112, 214)); d = ImageDraw.Draw(im); e = H * .17
    for c, q in (((247, 209, 23), 1.0), ((206, 16, 33), .68)): t = e * q * 1.25; d.polygon([(0, H), (0, H - t), (W - t * 1.2, 0), (W, 0), (W, t), (t * 1.2, H)], fill=c)
    cx, cy, R = W * .17, H * .26, H * .19; d.polygon([(cx + math.sin(i * math.pi / 5) * R * (1 if i % 2 == 0 else .4), cy - math.cos(i * math.pi / 5) * R * (1 if i % 2 == 0 else .4)) for i in range(10)], fill=(247, 209, 23)); return im.resize((w, h), Image.LANCZOS)
def salete(h, w, ech, r):
    """coulures et poussière : trois tailles de bruit, sans contour net"""
    return lisse(bruit(h, w, (ech * 2.6, ech), r) * .5 + bruit(h, w, (ech, ech * .35), r) * .3 + bruit(h, w, 2.5, r) * .2, .44, .78)
def user(im, r, force=.35, ech=14):
    a = A(im); h, w = a.shape[:2]; m = salete(h, w, ech, r)[..., None] * force; g = (bruit(h, w, 2, r)[..., None] - .5) * 16; return I(a * (1 - m) + np.array([120, 108, 92]) * m + g)
RDC = [(.02, .60), (.06, .585), (.16, .59), (.24, .57), (.27, .50), (.31, .44), (.35, .37), (.36, .28), (.38, .20), (.42, .12), (.46, .07), (.54, .09), (.60, .05), (.70, .04), (.78, .03), (.85, .06), (.91, .10), (.97, .13), (.985, .19), (.95, .25), (.93, .33), (.905, .40), (.89, .46), (.87, .53), (.88, .60), (.90, .68), (.935, .74), (.90, .77), (.84, .78), (.835, .84), (.86, .92), (.88, .98), (.82, .95), (.78, .90), (.70, .88), (.62, .86), (.565, .84), (.55, .77), (.545, .70), (.47, .71), (.42, .73), (.37, .72), (.34, .665), (.26, .66), (.14, .665), (.06, .66)]   # contour simplifié du pays
def carte_rdc(t):
    f = drapeau(t, t); m = Image.new('L', (t * 3, t * 3)); ImageDraw.Draw(m).polygon([(x * t * 3, y * t * 3) for x, y in RDC], fill=255); return f, m.resize((t, t), Image.LANCZOS)
def save(nom, im): im.save(os.path.join(DST, nom + '.png')); print(nom, im.size)

def matieres():
    r = np.random.default_rng(5)
    a = norme(A(lire('white_stucco_02', 256)), (224, 221, 214), .8, .8); n = salete(256, 256, 20, r)[..., None]; save('mur', I(a * (1 - .17 * n) + (bruit(256, 256, 40, r)[..., None] - .5) * 14))
    a = norme(A(lire('large_red_bricks', 256)), (156, 92, 66), .95, .7); save('brique', I(a * (.92 + .16 * bruit(256, 256, 30, r)[..., None])))
    # parpaings : 4 x 8 blocs de 40 x 20 cm = 1,6 x 1,6 m
    b = norme(A(lire('concrete_wall_006', 512)), (158, 148, 132), .8, .8); h = np.zeros((512, 512), np.float32); j = np.ones((512, 512), np.float32)
    for y in range(8):
        for x in range(-1, 4): x0 = x * 128 + (64 if y % 2 else 0); x1 = x0 + 128; b[y * 64:(y + 1) * 64, max(0, x0):min(512, x1)] *= r.uniform(.84, 1.12); j[y * 64 + 4:(y + 1) * 64 - 4, max(0, x0 + 4):max(0, min(512, x1 - 4))] = 0
    j = A(I(j * 255).filter(ImageFilter.GaussianBlur(1.6))) / 255; omb = np.roll(j, (3, 2), (0, 1)) - np.roll(j, (-3, -2), (0, 1)); a = b * (1 - j[..., None]) + np.array([112, 104, 94]) * j[..., None] - omb[..., None] * 34; save('parpaing', I(a).resize((256, 256), Image.LANCZOS))
    # pierre de lave : cellules irrégulières bombées, joints clairs
    T = 512; g = 9; P = np.array([((i + .5 + r.uniform(-.38, .38)) / g, (k + .5 + r.uniform(-.38, .38)) / g) for i in range(g) for k in range(g)]) * T; yy, xx = np.mgrid[:T, :T]; d1 = np.full((T, T), 1e9); d2 = d1.copy(); idx = np.zeros((T, T), int); wx = (bruit(T, T, 34, r) - .5) * 34; wy = (bruit(T, T, 34, r) - .5) * 34
    for q, (px, py) in enumerate(P): dx = np.abs(xx + wx - px); dx = np.minimum(dx, T - dx); dy = np.abs(yy + wy - py); dy = np.minimum(dy, T - dy); d = np.hypot(dx, dy * 1.25); m = d < d1; d2 = np.where(m, d1, np.minimum(d2, d)); idx[m] = q; d1 = np.where(m, d, d1)
    e = d2 - d1; H = lisse(e, 2, 26) * 14 + bruit(T, T, 5, r) * 5 + bruit(T, T, 18, r) * 8; gy, gx = np.gradient(H); lum = np.clip(1 + (-gx * .5 - gy * .9) * .34, .35, 1.75); ton = r.uniform(.72, 1.2, len(P))[idx]; c = np.stack([ton * v for v in (96, 93, 90)], -1); a = c * lum[..., None]; m = (1 - lisse(e, 3, 9))[..., None]; a = a * (1 - m) + np.array([138, 130, 118]) * (.72 + .5 * bruit(T, T, 6, r)[..., None]) * m; save('pierre', I(a).resize((256, 256), Image.LANCZOS))
    # tôles : 18 ondes sur la largeur, feuilles qui se recouvrent, rouille en coulures
    x = np.arange(512)[None, :]; onde = np.sin(2 * math.pi * x * 18 / 512); om = (1 + .20 * onde + .10 * np.sin(4 * math.pi * x * 18 / 512 + .8))[..., None]; yy = np.arange(512)[:, None]; rec = 1 - .30 * np.exp(-((yy % 256) / 5.0) ** 2)[..., None]
    cou = lambda s: lisse(bruit(512, 512, (150, 14), r) * .5 + bruit(512, 512, (50, 40), r) * .35 + bruit(512, 512, 4, r) * .15, s, s + .16)[..., None]
    zinc = np.array([172, 172, 168]) * (.90 + .2 * bruit(512, 512, (60, 20), r)[..., None]); ro = np.array([150, 88, 56]) * (.70 + .6 * bruit(512, 512, (40, 8), r)[..., None]) + np.array([20, 8, 0]) * bruit(512, 512, 3, r)[..., None]
    m = cou(.60); save('tole', I((zinc * (1 - m) + ro * m) * om * rec).resize((256, 256), Image.LANCZOS)); m = cou(.44); save('tole_rouille', I((zinc * 1.05 * (1 - m) + ro * 1.08 * m) * om * rec).resize((256, 256), Image.LANCZOS))
    a = norme(A(lire('weathered_planks', 128)), (128, 98, 70), 1.0, .5); save('bois', I(a))
    a = A(lire('dry_ground_01', 512)).mean(-1, keepdims=True).repeat(3, -1); b = A(lire('brown_mud_rocks_01', 512)).mean(-1, keepdims=True).repeat(3, -1); a = norme(a, (0,) * 3, 1.0, .9) * .8 + norme(b, (0,) * 3, 1.0, .9) * .45; save('sol', I(a * 1.1 + 206).resize((256, 256), Image.LANCZOS))
    # bitume : grain Poly Haven, plaques, traces de roues ; opaque
    a = ((bruit(512, 512, 1.2, r) - .5) * 58 + (bruit(512, 512, 3, r) - .5) * 26)[..., None]; n = bruit(512, 512, 90, r)[..., None]; n2 = bruit(512, 512, (120, 26), r)[..., None]; k = 103 + a + (n - .5) * 26 + (n2 - .5) * 16; a = k * np.array([1.03, .985, .92]); save('route', Image.merge('RGBA', (*I(a).split(), Image.new('L', (512, 512), 255))).resize((256, 256), Image.LANCZOS))
    a = norme(A(lire('concrete_pavers', 512)), (164, 150, 128), .8, .8); save('trottoir', Image.merge('RGBA', (*I(a * (.9 + .2 * bruit(512, 512, 60, r)[..., None])).split(), Image.new('L', (512, 512), 255))).resize((256, 256), Image.LANCZOS))
    # piste de terre ocre : u = 0 au milieu, 1 au bord ; deux ornières, bord mangé par l'herbe
    b = norme(A(lire('red_dirt_mud_01', 512)).mean(-1, keepdims=True).repeat(3, -1), (0,) * 3, .9, .9); u = np.linspace(0, 1, 512)[None, :, None]; orn = np.exp(-((u - .34 - (bruit(512, 512, 120, r)[..., None] - .5) * .12) / .09) ** 2); n = bruit(512, 512, 70, r)[..., None]; k = np.array([176, 124, 82]) * (.93 + .2 * n) - orn * np.array([26, 24, 20]) + b * (.8 + .5 * orn) + np.exp(-((u - .55) / .1) ** 2) * 10
    al = 1 - lisse(u[..., 0] + (bruit(512, 512, 26, r) - .5) * .42 + (bruit(512, 512, 7, r) - .5) * .18, .74, .98); save('terre', Image.merge('RGBA', (*I(k).split(), I(al * 255))).resize((256, 256), Image.LANCZOS))

def herbe_camion():
    """pelouse rase (bords fondus par le sommet) ; peau du camion bâché FARDC, reprise du modèle du jeu"""
    r = np.random.default_rng(44); a = norme(A(lire('leafy_grass', 512)), (104, 124, 54), 1.15, .85); n = bruit(512, 512, 40, r)[..., None]; a = a * (1 - .35 * n) + a * np.array([1.25, 1.02, .8]) * .35 * n; save('herbe', Image.merge('RGBA', (*I(a).split(), Image.new('L', (512, 512), 255))).resize((256, 256), Image.LANCZOS))
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); import mkm; w, lv, cl = mkm.lire(os.path.join(DST, '..', '..', 'data', 'camion2_rdc.mkm'))['tex'][0]; q = cl[lv[0]]; save('camion_fardc', I(np.stack([q & 255, q >> 8 & 255, q >> 16 & 255], -1)))
def panneaux():
    r = np.random.default_rng(8); im = Image.new('RGB', (512, 512), (226, 221, 208)); C = PLANCHES['panneaux']; bleu = (22, 62, 150)
    def fond(n, c): x0, y0, x1, y1 = C[n]; ImageDraw.Draw(im).rectangle([x0, y0, x1 - 1, y1 - 1], fill=c); return x0, y0, x1, y1
    x0, y0, x1, y1 = fond('goma', (232, 227, 214)); im.paste(drapeau(92, 76), (x0 + 16, y0 + 24)); texte(im, x0 + 246, y0 + 48, 'VILLE DE GOMA', 60, bleu, larg=250); texte(im, x0 + 246, y0 + 92, 'Paix - Sécurité - Développement', 32, bleu, larg=250)
    im.paste(drapeau(128, 96), C['drapeau'][:2]); x0, y0, x1, y1 = fond('stop', (190, 28, 24)); texte(im, (x0 + x1) / 2, y0 + 16, 'STOP CONTRÔLE', 22, (240, 240, 236), larg=112)
    x0, y0, x1, y1 = fond('rdc', (222, 215, 198)); f, m = carte_rdc(170); im.paste(f, (x0 + 138, y0 + 26), m); texte(im, x0 + 62, y0 + 52, 'RDC', 58, bleu, larg=92)
    for k, t in enumerate(('Unité', 'Travail', 'Prospérité')): texte(im, x0 + (50, 60, 78)[k], y0 + 100 + 38 * k, t, 36, bleu, larg=(72, 90, 128)[k])
    x0, y0, x1, y1 = fond('fardc', (232, 230, 222)); im.paste(drapeau(96, 68), (x0 + 22, y0 + 14)); im.paste(drapeau(96, 68), (x1 - 118, y0 + 14)); texte(im, 256, y0 + 48, 'FARDC', 92, bleu, 'inter', larg=230)
    x0, y0, x1, y1 = fond('lac', (228, 224, 212)); texte(im, (x0 + x1) / 2, y0 + 38, 'Lac Kivu', 44, bleu, larg=124); texte(im, (x0 + x1) / 2, y0 + 78, 'Notre richesse', 36, bleu, larg=160)
    x0, y0, x1, y1 = fond('station', (240, 240, 236)); ImageDraw.Draw(im).rectangle([x0, y1 - 13, x1, y1], fill=(16, 120, 74)); ImageDraw.Draw(im).rectangle([x0, y0, x1, y0 + 5], fill=(232, 160, 24)); texte(im, (x0 + x1) / 2, y0 + 20, 'STATION KIVU', 30, (12, 92, 58), 'inter', larg=160)
    for n, t, c, q in (('e_alim', 'ALIMENTATION', (184, 34, 28), (246, 240, 224)), ('e_pharma', 'PHARMACIE', (240, 240, 232), (18, 120, 60)), ('e_coif', 'SALON DE COIFFURE', (32, 84, 160), (244, 240, 224)), ('e_quinc', 'QUINCAILLERIE', (226, 172, 32), (40, 34, 24)), ('e_cred', 'CRÉDIT - UNITÉS', (214, 90, 26), (250, 244, 230)), ('e_hotel', 'HÔTEL DU LAC', (24, 58, 96), (236, 214, 130)), ('e_resto', 'RESTAURANT', (120, 30, 34), (246, 226, 170)), ('e_banque', 'BUREAUX', (60, 66, 72), (236, 236, 232))):
        x0, y0, x1, y1 = fond(n, c); ImageDraw.Draw(im).rectangle([x0 + 2, y0 + 2, x1 - 3, y1 - 3], outline=q); texte(im, (x0 + x1) / 2, (y0 + y1) / 2, t, 24, q, larg=min(x1 - x0 - 22, 13 * len(t)))
    save('panneaux', user(im, r, .30, 18))

def divers():
    r = np.random.default_rng(11); rr = random.Random(4); im = Image.new('RGB', (512, 512), (120, 110, 96)); C = PLANCHES['divers']; K = 4
    def coller(n, a): x0, y0, x1, y1 = C[n]; im.paste(a.resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0))
    def taille(n): x0, y0, x1, y1 = C[n]; return (x1 - x0) * K, (y1 - y0) * K
    for n, cs in (('parasol_bleu', [(20, 74, 176), (236, 236, 230)]), ('parasol_rouge', [(206, 44, 26), (240, 176, 30)]), ('parasol_multi', [(24, 86, 180), (242, 240, 232), (214, 52, 30), (242, 186, 40)]), ('parasol_jaune', [(236, 168, 30), (238, 232, 214), (208, 70, 24)])):
        w, h = taille(n); a = Image.new('RGB', (w, h)); d = ImageDraw.Draw(a)   # u = tour du parasol (4 pans sur la case), v = du sommet au bord
        for k in range(8): d.rectangle([w * k / 8, 0, w * (k + 1) / 8, h], fill=cs[k % len(cs)])
        q = A(a); v = np.linspace(0, 1, h)[:, None, None]; u = np.linspace(0, 8, w)[None, :, None] % 1; q = q * (.80 + .30 * v) * (1 - .16 * np.abs(u - .5) * 2) + 10; q[int(h * .86):int(h * .875)] *= .7; q[int(h * .87):] *= .84; coller(n, I(q))
    def fruits(n, tas):
        w, h = taille(n); a = Image.new('RGB', (w, h), (74, 54, 38)); d = ImageDraw.Draw(a)
        for x0, x1, cols, ray in tas:
            for _ in range(int(900 * (x1 - x0) / ray)):
                x, y, q = rr.uniform(x0, x1) * w, rr.uniform(-.02, 1.02) * h, ray * h / 32 * rr.uniform(.85, 1.15); c = rr.choice(cols); f = rr.uniform(.75, 1.08); c = tuple(int(v * f) for v in c); d.ellipse([x - q, y - q, x + q, y + q], fill=tuple(int(v * .42) for v in c)); d.ellipse([x - q * .92, y - q * .96, x + q * .86, y + q * .8], fill=c); d.ellipse([x - q * .5, y - q * .62, x - q * .05, y - q * .2], fill=tuple(min(255, int(v * 1.25 + 26)) for v in c))
        coller(n, a)
    fruits('fruits_1', [(0, .34, [(204, 44, 24), (216, 70, 30)], 2.2), (.34, .67, [(226, 156, 30), (214, 176, 48)], 2.8), (.67, 1, [(88, 132, 40), (120, 152, 52)], 3.0)])
    fruits('fruits_2', [(0, .5, [(222, 190, 60), (196, 180, 58), (150, 160, 50)], 3.4), (.5, 1, [(206, 112, 30), (222, 134, 40)], 2.6)])
    fruits('fruits_3', [(0, .3, [(120, 60, 110), (90, 40, 84)], 2.4), (.3, .65, [(70, 112, 44), (54, 94, 40)], 3.8), (.65, 1, [(196, 40, 26), (150, 32, 24)], 1.7)])
    pl = norme(A(lire('weathered_planks', 512)), (146, 112, 78), 1.0, .5); w, h = taille('planches'); coller('planches', I(pl).resize((w, w)).crop((0, 0, w, h)))
    for n, c, cad in (('caisse', (150, 114, 74), (112, 82, 52)), ('cageot', (30, 84, 168), (22, 62, 128))):
        w, h = taille(n); a = I(pl).resize((w, w)).crop((0, 0, w, h)) if n == 'caisse' else Image.new('RGB', (w, h), c); d = ImageDraw.Draw(a)
        for k in range(5): y = h * k / 5; d.rectangle([0, y, w, y + h * .05], fill=(40, 28, 20) if n == 'caisse' else (12, 34, 74))
        if n == 'cageot': [d.rectangle([w * (k + .25) / 9, h * (j + .32) / 5, w * (k + .75) / 9, h * (j + .85) / 5], fill=(12, 34, 74)) for k in range(9) for j in range(5)]
        for x in (0, .47, .94): d.rectangle([w * x, 0, w * x + w * .06, h], fill=cad)
        coller(n, a)
    # sacs de sable : quatre rangs en quinconce
    w, h = taille('sacs'); a = np.zeros((h, w, 3), np.float32) + (58, 50, 40); yy, xx = np.mgrid[:h, :w]; lh = h / 5
    for j in range(5):
        for k in range(-1, 4):
            lw = w / 3; cx = (k + .5 + (.5 if j % 2 else 0)) * lw; cy = (j + .5) * lh; dx = (xx - cx) / (lw * .515); dy = (yy - cy) / (lh * .56) + .10 * np.cos(dx * 3); q = np.abs(dx) ** 4 + np.abs(dy) ** 2.6; m = q < 1; z = np.sqrt(np.clip(1 - q, 0, 1)); c = np.array([188, 172, 138]) * rr.uniform(.86, 1.08); l = .46 + .62 * z - .30 * dy + .05 * np.sin(xx * .9) * np.sin(yy * .9); a[m] = (c * l[..., None])[m]
    a *= (.86 + .28 * bruit(h, w, 40, r)[..., None]); coller('sacs', I(a))
    w, h = taille('bordure'); a = Image.new('RGB', (w, h)); d = ImageDraw.Draw(a)
    for k in range(4): d.rectangle([w * k / 4, 0, w * (k + 1) / 4, h], fill=(226, 222, 210) if k % 2 else (40, 39, 38)); d.line([(w * k / 4, 0), (w * k / 4, h)], fill=(90, 86, 80), width=6)
    q = A(user(a, r, .55, 40)); q[int(h * .82):] = q[int(h * .82):] * .6 + np.array([96, 84, 70]) * .4; coller('bordure', I(q))
    w, h = taille('glissiere'); a = Image.new('RGB', (w, h), (226, 222, 214)); d = ImageDraw.Draw(a)
    for k in range(2): d.rectangle([w * k / 2, 0, w * (k + .5) / 2, h], fill=(192, 44, 32))
    q = A(user(a, r, .5, 36)); v = np.linspace(0, 1, h)[:, None, None]; q *= 1.02 - .20 * v; [q.__setitem__((slice(None), slice(int(w * k / 2) - 5, int(w * k / 2) + 5)), 50) for k in (1,)]; coller('glissiere', I(q))
    w, h = taille('pompe'); a = Image.new('RGB', (w, h), (238, 238, 234)); d = ImageDraw.Draw(a); d.rectangle([0, 0, w, h * .14], fill=(232, 160, 24)); d.rectangle([w * .12, h * .18, w * .88, h * .38], fill=(30, 36, 34)); [d.rectangle([w * .2, h * (.21 + .055 * k), w * .8, h * (.245 + .055 * k)], fill=(150, 170, 120)) for k in range(3)]; d.rectangle([w * .12, h * .43, w * .88, h * .60], fill=(16, 120, 74)); [d.rectangle([w * x, h * .64, w * (x + .16), h * .80], fill=(26, 26, 28)) for x in (.18, .66)]; d.rectangle([0, h * .92, w, h], fill=(70, 70, 70)); coller('pompe', user(a, r, .2, 30))
    w, h = taille('bache_v'); a = norme(A(lire('plastered_wall_04', 512)), (0,) * 3, .8, .5); coller('bache_v', I(a * .8 + np.array([84, 92, 58])))
    coller('beton', I(norme(A(lire('concrete_wall_008', 512)), (178, 172, 160), .9, .6))); w, h = taille('poteau'); a = norme(A(lire('rough_wood', 512)), (92, 74, 58), .9, .4); coller('poteau', I(a).resize((w, h)))
    w, h = taille('pagne'); a = Image.new('RGB', (w, h), (24, 66, 150)); d = ImageDraw.Draw(a)
    for j in range(6):
        for k in range(6): x, y = (k + .5 * (j % 2)) * w / 6, j * h / 6; q = w / 16; d.ellipse([x - q, y - q, x + q, y + q], fill=(236, 170, 40)); d.ellipse([x - q * .5, y - q * .5, x + q * .5, y + q * .5], fill=(190, 40, 34))
    coller('pagne', a); w, h = taille('auvent'); a = Image.new('RGB', (w, h)); d = ImageDraw.Draw(a); [d.rectangle([w * k / 10, 0, w * (k + 1) / 10, h], fill=(196, 40, 30) if k % 2 else (236, 232, 220)) for k in range(10)]; coller('auvent', user(a, r, .3)); w, h = taille('vert'); coller('vert', user(Image.new('RGB', (w, h), (34, 92, 62)), r, .3)); save('divers', im)

def marquages():
    r = np.random.default_rng(21); im = Image.new('RGBA', (512, 512), (0, 0, 0, 0)); C = PLANCHES['marquages']
    def poser(n, rgb, al): x0, y0, x1, y1 = C[n]; h, w = y1 - y0, x1 - x0; a = np.zeros((h, w, 4), np.float32); a[..., :3] = rgb; al = al.copy(); al[[0, -1]] = 0 if n not in ('ligne',) else al[[0, -1]]; al[:, [0, -1]] = 0; a[..., 3] = np.clip(al, 0, 1) * 255; im.paste(Image.fromarray(a.astype(np.uint8), 'RGBA'), (x0, y0))
    def use(h, w, s=.5): return lisse(bruit(h, w, 5, r) * .6 + bruit(h, w, 22, r) * .4 + s * .1, .34, .52)
    bl = np.array([228, 222, 206]); g = lambda h, w: bl * (.88 + .2 * bruit(h, w, 6, r)[..., None])
    y, x = np.mgrid[:256, :128]; poser('zebre', g(256, 128), ((x > 14) & (x < 114) & (y > 6) & (y < 250)) * use(256, 128, 2.7))
    y, x = np.mgrid[:256, :32]; poser('tiret', g(256, 32), ((x > 8) & (x < 24) & (y > 6) & (y < 250)) * use(256, 32, 2.5)); poser('ligne', g(256, 32), ((x > 8) & (x < 24)) * use(256, 32, 1.3))
    y, x = np.mgrid[:64, :64] - 32; d = np.hypot(x, y); poser('regard', (np.where(((x // 5 + y // 5) % 2 == 0) & (d < 24), 62, 84) - (np.abs(d - 26) < 2) * 40)[..., None] * np.array([1, .96, .92]), 1 - lisse(d, 28, 30))
    y, x = np.mgrid[:192, :64]; y = y - 96; x = x - 32; fl = ((np.abs(x) < 5) & (y > -40) & (y < 86)) | ((y <= -40) & (y > -88) & (np.abs(x) < (y + 88) * .42)); poser('fleche', g(192, 64), fl * use(192, 64, .8))
    y, x = np.mgrid[:128, :128] - 64; d = np.hypot(x, y) / 64
    poser('huile', np.array([30, 27, 24]) * np.ones((128, 128, 1)), .62 * (1 - lisse(d + (bruit(128, 128, 22, r) - .5) * .9, .35, .8)))
    n = bruit(128, 128, 26, r); poser('flaque', np.array([112, 122, 132]) * (.9 + .25 * bruit(128, 128, 40, r)[..., None]), .85 * (1 - lisse(d * 1.05 + (n - .5) * 1.1, .52, .66)))
    for nom, nb, cols, tt in (('papiers', 26, [(214, 208, 192), (180, 60, 44), (60, 110, 160), (120, 130, 60), (150, 120, 70)], (2, 6)), ('gravats', 90, [(120, 112, 100), (90, 84, 78), (150, 138, 120), (70, 64, 60)], (2, 7))):
        a = Image.new('RGBA', (512, 512), (110, 100, 88, 0)); dd = ImageDraw.Draw(a); q = random.Random(3)
        for _ in range(nb):
            l = abs(q.gauss(0, .36)); t = q.uniform(0, 6.28)
            if l > .9: continue
            cx, cy = 256 + 250 * l * math.cos(t), 256 + 250 * l * math.sin(t); s = q.uniform(*tt) * 4; p = [(cx + math.cos(k * 1.3 + t) * s * q.uniform(.6, 1.1), cy + math.sin(k * 1.3 + t) * s * q.uniform(.5, 1)) for k in range(5)]; dd.polygon([(u + 4, v + 5) for u, v in p], fill=(40, 34, 30, 150)); dd.polygon(p, fill=(*q.choice(cols), 255))
        im.paste(a.resize((128, 128), Image.LANCZOS), C[nom][:2])
    y, x = np.mgrid[:256, :256]; e = (bruit(256, 256, 30, r) - .5) * 60; m = 1 - lisse(np.maximum(np.abs(x - 128), np.abs(y - 128)) + e, 96, 106); a = norme(A(lire('asphalt_02', 256)), (70, 67, 63), .8, .9); poser('reprise', a, .8 * m)
    a = Image.new('L', (1024, 1024), 0); dd = ImageDraw.Draw(a); q = random.Random(12)
    def fend(x, y, t, l, w):
        while l > 0:
            t += q.gauss(0, .38); s = q.uniform(16, 38); nx, ny = x + math.cos(t) * s, y + math.sin(t) * s; dd.line([(x, y), (nx, ny)], fill=230, width=max(2, int(w))); x, y = nx, ny; l -= s
            if not 40 < x < 984 or not 40 < y < 984: return
            if q.random() < .16: fend(x, y, t + q.choice((-1, 1)) * q.uniform(.6, 1.3), l * .6, w * .7)
    for t in (.3, 2.4, 4.4): fend(512, 512, t, 720, 9)
    poser('fissure', np.array([36, 32, 28]) * np.ones((256, 256, 1)), A(a.resize((256, 256), Image.LANCZOS)) / 255 * .85); save('marquages', im)

def feuillages():
    q = random.Random(9); im = Image.new('RGBA', (512, 512), (0, 0, 0, 0)); C = PLANCHES['arbres']
    def ren(n): return Image.open(os.path.join(REN, n + '.png')).convert('RGBA')
    B1 = [ren('branche_island_tree_%s' % s) for s in ('01_0', '02_0', '02_2', '03_1', '01_2')]; B2 = [ren('branche_tree_small_02_%d' % k) for k in (0, 1, 2)]
    def touffe(n, sources, nb, vert, ray=.33, forme=(1, 1)):
        x0, y0, x1, y1 = C[n]; W, H = (x1 - x0) * 3, (y1 - y0) * 3; a = Image.new('RGBA', (W, H), (0, 0, 0, 0)); T = min(W, H); l = []
        for k in range(nb): t = k * 2.39996; d = math.sqrt((k + .5) / nb) * ray; l.append((W / 2 + math.cos(t) * d * W * forme[0], H / 2 + math.sin(t) * d * H * forme[1]))
        q.shuffle(l)
        for k, (cx, cy) in enumerate(l):   # du fond (sombre) vers l'avant (clair, surtout en haut)
            b = q.choice(sources); t = int(T * q.uniform(.40, .56)); b = b.rotate(q.uniform(0, 360), resample=Image.BICUBIC, expand=False).resize((t, t), Image.LANCZOS); f = (.42 + .62 * k / nb) * (1.12 - .38 * cy / H); c = A(b); c[..., 0] *= f * vert[0]; c[..., 1] *= f * vert[1]; c[..., 2] *= f * vert[2]; b = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8), 'RGBA'); a.alpha_composite(b, (int(max(0, min(W - t, cx - t / 2))), int(max(0, min(H - t, cy - t / 2)))))
        im.paste(a.resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0))
    touffe('touffe_a', B1, 46, (.95, 1.35, .70)); touffe('touffe_b', B1 + B2, 46, (.90, 1.22, .62)); touffe('touffe_c', B2, 40, (1.05, 1.15, .62)); touffe('haie', B1, 60, (.95, 1.4, .7), .42, (1.0, .82))
    x0, y0, x1, y1 = C['palme']; p = ren('palme'); b = p.getbbox(); p = p.crop(b).resize((x1 - x0 - 4, y1 - y0 - 4), Image.LANCZOS); c = A(p); c[..., :3] *= (.62, .66, .5); im.paste(Image.fromarray(np.clip(c, 0, 255).astype(np.uint8), 'RGBA'), (x0 + 2, y0 + 2))
    x0, y0, x1, y1 = C['fleurs']; W, H = (x1 - x0) * 4, (y1 - y0) * 4; a = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(a)
    for k in range(520): x = q.uniform(10, W - 10); h = q.uniform(.35, .98) * H * (.7 + .3 * math.sin(x / W * 9)); t = q.uniform(-.35, .35); g = q.uniform(.45, 1.1); c = tuple(int(v * g) for v in (96, 128, 44)); d.polygon([(x - 7, H), (x + 7, H), (x + t * h * .6 + 4, H - h * .6), (x + t * h, H - h), (x + t * h * .6 - 5, H - h * .6)], fill=(*c, 255))
    for k in range(70): x, y = q.uniform(20, W - 20), q.uniform(.08, .6) * H; s = q.uniform(5, 10); d.ellipse([x - s, y - s, x + s, y + s], fill=(*q.choice([(232, 196, 40), (240, 236, 220), (214, 70, 40), (232, 196, 40)]), 255))
    im.paste(a.resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0)); save('arbres', im)

def fer():
    im = Image.new('RGBA', (1024, 1024), (60, 60, 62, 0)); d = ImageDraw.Draw(im); n = (44, 46, 48, 255)
    for k in range(9): x = 28 + k * 57; d.rectangle([x - 7, 30, x + 7, 512], fill=n); d.polygon([(x - 13, 34), (x + 13, 34), (x, 0)], fill=n)
    for y in (90, 450): d.rectangle([0, y - 9, 512, y + 9], fill=(56, 58, 60, 255))
    for y0, c in ((0, (196, 40, 32, 255)), (256, (228, 226, 220, 255)), (512, (196, 40, 32, 255)), (768, (228, 226, 220, 255))):   # pylône : un étage de treillis par case
        for a, b in (((520, y0), (1016, y0 + 256)), ((1016, y0), (520, y0 + 256))): d.line([a, b], fill=c, width=26)
        d.rectangle([512, y0, 552, y0 + 256], fill=c); d.rectangle([984, y0, 1024, y0 + 256], fill=c); d.rectangle([512, y0, 1024, y0 + 26], fill=c)
    im2 = im.crop((512, 0, 1024, 1024))
    for k in range(-8, 9): d.line([(k * 64, 512), (k * 64 + 512, 1024)], fill=(140, 142, 140, 255), width=9); d.line([(k * 64 + 512, 512), (k * 64, 1024)], fill=(140, 142, 140, 255), width=9)
    im.paste(im2, (512, 0)); d.rectangle([512, 1020, 1024, 1024], fill=(0, 0, 0, 0)); im.resize((256, 256), Image.LANCZOS).save(os.path.join(DST, 'fer.png'))

def facades():
    for n, d in (('moderne', 'fac_moderne'), ('populaire', 'fac_populaire')):
        im = Image.open(os.path.join(REN, n + '.png')).convert('RGB'); a = A(im); g = a.mean(-1, keepdims=True); f = .55 * (1 - lisse(np.abs(a.max(-1, keepdims=True) - a.min(-1, keepdims=True)), 40, 80)) if n == 'moderne' else .2; a = a * (1 - f) + g * f; a = a * (np.array([1.20, 1.20, 1.20]) if n == 'moderne' else np.array([1.15, 1.13, 1.08])); im = I(a).resize((512, 512), Image.LANCZOS)
        if n == 'populaire':   # les parpaings remplissent toute leur case
            c = im.crop((256, 394, 384, 512)).resize((128, 128), Image.LANCZOS); im.paste(c, (256, 384))
        else: c = im.crop((256, 394, 384, 500)).resize((128, 128), Image.LANCZOS); im.paste(c, (256, 384))
        save(d, im)
    im = I(A(Image.open(os.path.join(REN, 'ouvertures.png')).convert('RGB').resize((512, 512), Image.LANCZOS)) * np.array([1.05, 1.03, 1.0])); p = Image.open(os.path.join(DST, 'panneaux.png')); C = PLANCHES['panneaux']
    for k, n in enumerate(('e_alim', 'e_pharma', 'e_coif', 'e_quinc')): im.paste(p.crop(C[n]).resize((256, 64), Image.LANCZOS), (256 * (k % 2), 384 + 64 * (k // 2)))
    save('ouvertures', im)
if __name__ == '__main__':
    os.makedirs(DST, exist_ok=True)
    for f in ([globals()[a] for a in sys.argv[1:]] or [matieres, herbe_camion, panneaux, divers, marquages, feuillages, fer, facades]): f()
