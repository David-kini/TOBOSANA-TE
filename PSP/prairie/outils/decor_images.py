"""Ciel peint par calcul, brume, assemblage des lointains : écrit data/decor.bin.
Usage : python decor_images.py DOSSIER_RENDUS SORTIE.bin [apercu.png]"""
import numpy as np, sys, os, math, struct, io
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from psptex import *
from carte import fbm, bruit, lisse, SOLEIL_AZ, SOLEIL_EL
OEIL, FOND = 4.5, -32.0

# ---- couleurs relevées dans l'image de référence, prolongées tout autour (azimut, hauteur -> R V B)
AZS = [-180, -130, -100, -78, -56, -40, -30, -20, -10, 0, 12, 30, 60, 90, 135, 180]
def table(d): return np.array([[d[(a, e)] for a in AZS] for e in sorted({k[1] for k in d})], float), sorted({k[1] for k in d})
CIEL = {}
def _l(e, *v):
    for a, c in zip(AZS, v): CIEL[(a, e)] = c
#        sud              -130             -100             soleil           -56              -40              -30              -20              -10               0                12               30               60               90               135              sud
_l(-4,  (150,130,126), (168,144,132), (190,151,131), (200,153,128), (180,149,132), (146,132,126), (128,122,120), (134,126,122), (148,131,127), (158,137,132), (160,138,132), (155,131,127), (148,127,125), (144,125,125), (146,127,125), (150,130,126))
_l(0,   (154,133,128), (172,147,134), (199,157,134), (208,158,129), (186,152,134), (152,137,130), (138,128,124), (144,131,126), (152,134,129), (160,139,134), (161,138,132), (157,133,129), (150,129,127), (146,127,127), (149,129,127), (154,133,128))
_l(3.6, (162,139,132), (182,154,138), (207,163,137), (214,163,130), (198,161,141), (160,143,134), (148,134,128), (156,138,130), (166,141,133), (174,144,134), (170,141,132), (159,133,126), (155,133,130), (152,132,132), (155,134,131), (162,139,132))
_l(7.3, (168,146,138), (190,162,144), (211,171,144), (216,169,137), (204,170,148), (170,153,142), (158,143,132), (178,157,143), (192,167,151), (200,173,155), (193,166,150), (168,146,136), (162,141,137), (160,140,139), (162,142,138), (168,146,138))
_l(15,  (172,155,148), (192,169,153), (204,171,150), (207,171,147), (200,172,154), (184,166,154), (178,161,150), (184,165,153), (190,170,157), (192,172,159), (189,169,157), (178,159,150), (170,153,148), (167,151,149), (168,152,148), (172,155,148))
_l(26,  (164,156,154), (180,166,158), (187,168,157), (191,170,157), (187,170,160), (180,168,159), (177,165,157), (179,167,159), (181,169,160), (181,169,161), (179,167,160), (172,161,156), (166,157,155), (163,155,155), (163,155,154), (164,156,154))
_l(40,  (142,144,151), (152,150,152), (161,155,153), (165,157,154), (160,155,153), (154,151,152), (152,150,151), (152,150,151), (153,150,151), (152,150,151), (150,149,151), (146,147,151), (143,145,151), (141,144,151), (141,144,151), (142,144,151))
_l(60,  (112,123,138), (117,126,138), (121,127,138), (123,128,138), (121,127,138), (118,126,138), (117,125,138), (117,125,138), (117,125,138), (116,125,138), (115,124,138), (114,123,138), (112,123,138), (111,122,138), (111,122,138), (112,123,138))
BRUME = {}
def _b(e, *v):
    for a, c in zip(AZS, v): BRUME[(a, e)] = c
_b(-9,  (106, 98, 96), (122,108,104), (142,120,108), (150,124,108), (126,111,104), ( 92, 91, 92), ( 86, 88, 91), ( 90, 90, 91), (102, 93, 89), (118, 99, 90), (118,100, 93), (108, 94, 91), (100, 91, 91), ( 98, 90, 92), (100, 92, 92), (106, 98, 96))
_b(-4,  (120,108,105), (140,122,114), (165,137,120), (176,142,121), (148,128,117), (102, 99, 99), ( 93, 95, 97), ( 98, 98, 99), (113,103, 98), (133,111,101), (135,114,106), (124,106,102), (114,101,101), (111,100,102), (113,102,102), (120,108,105))
_b(-1.5,(136,120,116), (158,136,126), (181,148,128), (191,152,128), (165,139,126), (118,111,109), (100,103,107), (106,106,108), (128,117,113), (147,127,121), (150,129,122), (141,121,116), (129,113,113), (125,111,113), (128,114,114), (136,120,116))
_b(0.5, (146,128,123), (166,143,132), (190,154,132), (199,157,130), (176,147,131), (132,122,118), (108,108,110), (120,115,115), (143,128,124), (157,137,132), (158,136,130), (152,129,125), (141,122,121), (137,120,121), (141,123,122), (146,128,123))
_b(4,   (150,131,126), (170,146,134), (196,157,134), (205,161,132), (182,152,135), (143,133,128), (129,128,127), (136,129,126), (150,133,128), (160,139,133), (160,137,131), (155,131,127), (145,125,123), (141,122,123), (145,126,124), (150,131,126))
_CHAMPS = {}
def champ(tab, az, el):
    """couleurs de la grille, adoucies en tous sens (aucune bande visible)"""
    k = id(tab)
    if k not in _CHAMPS:
        es = np.array(sorted({q[1] for q in tab}), float); G = np.array([[tab[(a, e)] for a in AZS] for e in es], float); A = np.arange(-180, 180, .5); pe = .25; E = np.arange(es[0], es[-1] + pe / 2, pe)
        Q = np.stack([[np.interp(A, AZS, G[j, :, c]) for j in range(len(es))] for c in range(3)], -1); Q = np.stack([[np.interp(E, es, Q[:, i, c]) for i in range(len(A))] for c in range(3)], -1).transpose(1, 0, 2)
        f = np.fft.fftfreq(len(A), .5); Q = np.real(np.fft.ifft(np.fft.fft(Q, axis=1) * np.exp(-2 * (math.pi * f * 5.0) ** 2)[None, :, None], axis=1))
        n = int(3 / pe); w = np.exp(-(np.arange(-3 * n, 3 * n + 1) * pe / (1.1 if es[-1] < 20 else 1.6)) ** 2 / 2); w /= w.sum(); Q = np.stack([np.apply_along_axis(lambda v: np.convolve(np.pad(v, 3 * n, 'edge'), w, 'valid'), 0, Q[..., c]) for c in range(3)], -1); _CHAMPS[k] = (Q, es[0], pe)
    Q, e0, pe = _CHAMPS[k]; x = ((np.asarray(az, float) + 180) % 360) / .5; y = np.clip((np.asarray(el, float) - e0) / pe, 0, Q.shape[0] - 1.001); i = np.floor(x).astype(int) % 720; j = np.floor(y).astype(int); u = (x - np.floor(x))[..., None]; v = (y - j)[..., None]; i2 = (i + 1) % 720
    return ((Q[j, i] * (1 - u) + Q[j, i2] * u) * (1 - v) + (Q[j + 1, i] * (1 - u) + Q[j + 1, i2] * u) * v) / 255

def nuages(az, el):
    """couverture 0..1 et épaisseur ; les deux nuages de l'image sont à leur place, d'autres traînées ailleurs"""
    dens = np.zeros(np.broadcast(az, el).shape)
    #        az     el    demi-l  demi-h pente  force  graine
    L = [(-25.0, 5.75, 17, 1.75, -.080, 1.25, 1), (-43, 7.3, 14, 1.4, -.03, .85, 2), (15.6, 6.75, 4.6, 1.05, -.16, .95, 3), (13.0, 4.75, 3.2, .45, -.02, .50, 4), (27.5, 7.4, 4.5, .6, -.05, .52, 5),
         (-90, 12.4, 20, 1.9, .02, .95, 6), (-60, 14.5, 15, 1.4, -.04, .70, 7), (-106, 6.4, 15, 1.0, .03, .80, 8), (-128, 10.5, 18, 1.7, .02, .85, 9), (-160, 7.0, 16, 1.2, -.02, .82, 10), (168, 12.5, 19, 1.9, .03, .85, 11), (140, 6.6, 14, 1.1, .02, .80, 12), (112, 10.8, 17, 1.6, -.03, .85, 13), (80, 6.4, 14, 1.0, .02, .80, 14), (58, 12.8, 16, 1.6, .03, .80, 15),
         (2, 17.5, 18, 1.6, .02, .55, 16), (-22, 22, 21, 2.2, -.03, .55, 17), (33, 20.5, 16, 1.8, .03, .60, 18), (95, 24, 22, 2.6, .0, .60, 20), (-125, 23, 20, 2.5, .03, .60, 21), (170, 27, 22, 2.8, -.02, .55, 22), (130, 31, 22, 2.6, .02, .5, 23)]
    for a, e, la, he, p, f, g in L:      # chaque nuage n'est calculé que dans sa fenêtre
        co = np.nonzero(np.abs((az[0] - a + 180) % 360 - 180) < la * 1.8)[0]; li = np.nonzero(np.abs(el[:, 0] - e) < he * 4.5 + abs(p) * la * 1.8)[0]
        if not len(co) or not len(li): continue
        w0 = np.ix_(li, co); d = (az[w0] - a + 180) % 360 - 180; el_ = el[w0]
        y = (el_ - e - p * d) / he; x = d / la; w = fbm(d / 7.5 + 31 * g, (el_ - p * d) / 1.7 + 7 * g, 200 + g, 5, .55) - .5; w2 = fbm(d / 2.4 + 13 * g, (el_ - p * d) / .55 + 3 * g, 300 + g, 4, .55) - .5
        env = np.exp(-np.abs(x) ** 2.2 * 1.25 - np.where(y > 0, y * y * 1.1, y * y * .75)); q = f * lisse(.16, .98, env * 1.10 + .85 * w + .30 * w2 - .06) * lisse(.02, .22, env); dens[w0] = np.maximum(dens[w0], q)
    return dens
def voile(az, el):
    """cirrus très légers, loin au-dessus"""
    h = np.maximum(el, 2) + 5; x = np.sin(np.radians(az)) / np.tan(np.radians(h)); y = np.cos(np.radians(az)) / np.tan(np.radians(h)); w = fbm(x * .5 + 3, y * .5, 400, 3) - .5
    q = fbm(x * .55 + 1.6 * w, y * 2.3 + 1.2 * w, 410, 5, .58); return lisse(.50, .80, q) * lisse(9, 17, el)
def ciel(az, el):
    c = champ(CIEL, az, el); ds = np.radians((az - SOLEIL_AZ + 180) % 360 - 180) * np.cos(np.radians(el)); de = np.radians(el - SOLEIL_EL); r = np.degrees(np.hypot(ds, de))
    # halo et disque du soleil, voilés par la brume
    h1 = np.exp(-(r / 13) ** 1.25)[..., None]; h2 = np.exp(-(r / 3.4) ** 1.5)[..., None]; dis = (1 - lisse(.50, 1.05, r))[..., None]
    c = c + (np.array([.84, .62, .46]) - c) * .38 * h1; c = c + (np.array([.85, .61, .42]) - c) * .62 * h2;      # la lueur du soir s'ajoute dans le jeu : rester sous la saturation
    v = voile(az, el)[..., None]
    c = c + (c * np.array([1.07, 1.03, 1.0]) + np.array([.035, .02, .015]) - c) * v
    d = nuages(az, el)[..., None]; pres = np.exp(-(r / 30) ** 1.4)[..., None]
    corps = np.array([85, 93, 102]) / 255 * (1 - pres) + np.array([158, 128, 120]) / 255 * pres; haut = lisse(10, 24, el)[..., None]; corps = corps * (1 - haut) + (c * .80 + np.array([.02, .025, .045])) * haut
    # bords minces : éclairés par le soleil couchant ; coeur épais : gris bleu
    clair = c + (np.array([.96, .74, .56]) - c) * (.05 + .34 * pres); ep = lisse(.18, .78, d); corps = clair * (1 - ep) + corps * ep
    c = c * (1 - .88 * d) + corps * .88 * d; return np.clip(c + (np.array([1.0, .69, .58]) - c) * dis * (1 - .55 * d), 0, 1)

def transmission(d, z, dh=2300., rho=1 / 290., h=10.5, rho2=0., h2=30., banc=1.):
    """part de lumière qui traverse la brume : voile général, brume couchée dans la vallée (banc : épaisseur inégale), brume plus haute et légère"""
    z = np.maximum(z, FOND - 2); den = OEIL - z; den = np.where(np.abs(den) < .5, .5, den)
    def m(h): f = lambda q: np.exp(-(q - FOND) / h); return np.maximum(h * (f(z) - f(OEIL)) / den, 0)
    if rho2: dh = dh + 900 * lisse(40, 190, z)      # les sommets lointains sortent du voile
    return np.exp(-d / dh - rho * banc * m(h) * d - rho2 * m(h2) * d)
def couche(nom, az0, az1, el0, el1, expo, sat=.92, filtre=(1, 1, 1), teinte=(1, 1, 1), **k):
    a = np.load(nom + '_lum.npy').astype(np.float32); g = np.load(nom + '_geo.npy'); al = np.clip(a[..., 3], 0, 1); ag = np.maximum(g[..., 3], 1e-3); d = g[..., 0] / ag * 8000; z = g[..., 1] / ag * 400 - 40
    H, L = al.shape; az = az0 + (np.arange(L) + .5) / L * (az1 - az0); el = el1 - (np.arange(H) + .5) / H * (el1 - el0); az, el = np.meshgrid(az, el)
    c = a[..., :3] / np.maximum(al, 1e-3)[..., None] * expo; c = c / (1 + .5 * np.maximum(c - .5, 0)); c = srgb(c); gr = c.mean(-1, keepdims=True); c = np.clip((gr + (c - gr) * sat) * (1 + (np.array(teinte) - 1) * (1 - lisse(.26, .46, gr))), 0, 1)      # teinte froide du soir sur le feuillage, pas sur la roche
    z0 = z
    if 'loin' not in nom: z = z + 5.5 * (fbm(az / 2.2 + 11, el * 1.6, 470, 3) - .5)      # le dessus de la brume n'est pas une ligne droite
    banc = .35 + 1.3 * fbm(az / 6.5 + 40, np.log(np.maximum(d, 50)) * 3.1, 450, 3) if len(nom) and 'milieu' in nom else 1.; T = transmission(d, z, banc=banc, **k)[..., None]; T = np.where((d > 2700) & (d < 3480) & (z > -14) & ('loin' in nom), np.maximum(T[..., 0], .30), T[..., 0])[..., None]; T = np.where(al[..., None] > .01, T, 1)
    if 'loin' not in nom: al = al * lisse(-30.5, -25.5, z0)
    return np.concatenate([(c * T + champ(BRUME, az, el) * (1 + (np.array(filtre) - 1) * lisse(.10, .50, T) * (1 - .75 * lisse(.26, .46, gr))) * (1 - T)) * al[..., None], al[..., None]], -1).astype(np.float32), az, el, d, z

BLEU = None
def bruit_bleu(n=64):
    r = np.random.default_rng(1); w = r.random((n, n))
    for _ in range(6): f = np.fft.fft2(w); q = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)[None]); f *= 1 - np.exp(-(q / .28) ** 2); w = np.real(np.fft.ifft2(f)); w = (np.argsort(np.argsort(w.ravel())).reshape(n, n) + .5) / n / n
    return w - .5
def tuile_opaque(im):
    """256 couleurs + trame fine : dégradés sans marches"""
    h, l, _ = im.shape; q = np.concatenate([im, np.ones((h, l, 1))], -1).astype(np.float32); pal = palette(q.reshape(-1, 4), 256, 10); b = np.tile(bruit_bleu(), (h // 64 + 1, l // 64 + 1))[:h, :l, None]
    q[..., :3] += b * .011; f = io.BytesIO(); idx = ecrire_t8(f, [q], pal); return f.getvalue()
def tuile_alpha(im):
    n = 4; niv = niveaux(im, n); v = np.concatenate([q.reshape(-1, 4) for q in niv[:3]]); v = v[v[:, 3] > .004]
    if len(v) < 300: v = np.concatenate([v, np.zeros((300, 4), np.float32)])
    pal = palette(v, 256, 12, fixe=[[0, 0, 0, 0]]); m = v[:, :3].sum(0) / max(v[:, 3].sum(), 1e-3); f = io.BytesIO(); ecrire_t8(f, niv, pal); b = bytearray(f.getvalue()); c = np.clip(np.round(m * 255), 0, 255).astype(int); b[16:20] = struct.pack('<I', c[2] << 16 | c[1] << 8 | c[0]); return bytes(b)
def nappe():
    """image de brume raccordable (blanc + transparence)"""
    n = 256; r = np.random.default_rng(9); f = np.fft.fft2(r.normal(size=(n, n))); k = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)[None] * 1.0) * n; k[0, 0] = 1; f *= k ** -1.75 * np.exp(-(k / 40) ** 2); f[0, 0] = 0; w = np.real(np.fft.ifft2(f)); w = (w - w.mean()) / w.std()
    a = lisse(-1.5, 1.7, w); a = .30 + .70 * a; im = np.concatenate([a[..., None]] * 4, -1).astype(np.float32); pal = np.stack([np.arange(256) / 255] * 4, -1).astype(np.float32); f = io.BytesIO(); ecrire_t8(f, niveaux(im, 3), pal); return f.getvalue()

def abgr(c): c = np.clip(np.round(np.asarray(c) * 255), 0, 255).astype(np.uint32); return (0xff000000 | c[..., 2] << 16 | c[..., 1] << 8 | c[..., 0]).astype('<u4')
if __name__ == '__main__':
    src, sortie = sys.argv[1:3]
    # fond infini : ciel + collines lointaines (8192 points pour le tour), puis le haut du ciel (4096)
    loin, az, el, dl, zl = couche(src + '/loin', -180, 180, -3.0, 8.25, 1.55, dh=1450., rho=1 / 200., h=8., rho2=1 / 800.); q = lisse(1.25, -.10, el + 1.1 * (fbm(az / 6.0 + 5, el * .3, 480, 3) - .5) * lisse(-1.2, .6, el)) ** 1.3 * (1 - .62 * ((dl > 2700) & (dl < 3480)) * lisse(-.42, .05, el)); q = q[..., None]; loin = loin * (1 - q) + np.concatenate([champ(BRUME, az, el), np.ones(az.shape + (1,))], -1) * q; c = ciel(az, el); fond = c * (1 - loin[..., 3:]) + loin[..., :3]
    az2, el2 = np.meshgrid(-180 + (np.arange(4096) + .5) / 4096 * 360, 53.25 - (np.arange(512) + .5) / 512 * 45); haut = ciel(az2, el2)
    mil, azm, elm, dm, zm = couche(src + '/milieu', -180, 180, -8.25, 3.0, 1.5, dh=850., rho=1 / 40., h=7., teinte=(.97, 1.02, 1.12))
    # le bas du plan moyen se perd dans la brume, sans bord net
    q = lisse(-5.6, -8.0, elm)[..., None]; mil = mil * (1 - q) + np.concatenate([champ(BRUME, azm, elm), np.ones(azm.shape + (1,))], -1) * q
    pro, azp, elp, dp, zp = couche(src + '/proche', 2, 125.75, -9.0, 2.25, 1.30, dh=540., rho=1 / 60., h=5., teinte=(.97, 1.03, 1.16), filtre=np.array([1, 1, 1]) + np.array([-.11, .10, .26]) * (1 - lisse(35, 75, np.broadcast_to(2 + (np.arange(2816) + .5) / 2816 * 123.75, (256, 2816))))[..., None]); q = np.maximum(lisse(-6.2, -8.4, elp), lisse(92, 101, azp))[..., None]; pro = pro * (1 - q)
    pro = np.concatenate([pro, np.zeros((256, 3072 - pro.shape[1], 4), np.float32)], 1)
    np.save(src + '/fond.npy', fond.astype(np.float32)); np.save(src + '/milieu.npy', mil.astype(np.float32)); np.save(src + '/proche.npy', pro)
    if len(sys.argv) > 3:
        a = fond.copy(); m0 = mil[: 256 - int(round((2.0 - -3.0) / 11.25 * 256)) * 0]; H = 256 + int(6.25 / 11.25 * 256); vue = np.zeros((H, 8192, 3)); vue[:256] = a; vue[256:] = champ(BRUME, np.broadcast_to(az[0], (H - 256, 8192)), np.full((H - 256, 8192), -5.0)); o = int(round(5.25 / 11.25 * 256))
        vue[o:o + 256] = (vue[o:o + 256] * (1 - mil[..., 3:]) + mil[..., :3])[:H - o]; o2 = int(round(6.0 / 11.25 * 256)); x0 = int(182 / 360 * 8192); w = 2816; vue[o2:o2 + 256, x0:x0 + w] = (vue[o2:o2 + 256, x0:x0 + w] * (1 - pro[:, :w, 3:]) + pro[:, :w, :3])[:H - o2]
        im = Image.fromarray((np.clip(vue, 0, 1) * 255).astype(np.uint8)); im.save(sys.argv[3]); print('aperçu', im.size)
        if '--vue' in sys.argv: sys.exit()
    with Pool(4) as p:
        T = p.map(tuile_opaque, [haut[:, k * 512:(k + 1) * 512] for k in range(8)] + [fond[:, k * 512:(k + 1) * 512] for k in range(16)], 1); A = p.map(tuile_alpha, [mil[:, k * 512:(k + 1) * 512] for k in range(16)] + [pro[:, k * 512:(k + 1) * 512] for k in range(6)], 1)
    tex = T + A; pan = []; r = math.radians
    def bande(prem, n, a0, pas, e0, e1, genre, R, na, ne, h, dv=.5):
        for k in range(n): pan.append(struct.pack('<4h10fI', prem + k, na, ne, genre, R, r(a0 + k * pas), r(a0 + (k + 1) * pas), r(e0), r(e1), .5 / 512, 1 - .5 / 512, dv / h, 1 - dv / h, OEIL, 0xffffffff))
    bande(0, 8, -180, 45, 8.25, 53.25, 0, 700, 10, 8, 512); bande(8, 16, -180, 22.5, -3.0, 8.25, 0, 700, 5, 3, 256); bande(24, 16, -180, 22.5, -8.25, 3.0, 1, 850, 5, 3, 256); bande(40, 6, 2, 22.5, -9.0, 2.25, 1, 245, 6, 3, 256)
    arbres = b''; na = 0; ia = -1; f_arb = src + '/arbres.bin'
    if os.path.exists(f_arb): b = open(f_arb, 'rb').read(); nt, nt2, na = struct.unpack('<III', b[:12]); ia = len(tex); tex += [b[12:12 + nt], b[12 + nt:12 + nt + nt2]]; arbres = b[12 + nt + nt2:]
    tex.append(nappe()); ib = len(tex) - 1
    a64 = (np.arange(64) - 32) * 5.625; br = abgr(champ(BRUME, a64, a64 * 0 - 1.2)); bas = abgr(champ(BRUME, a64, a64 * 0 - 7.8)); ze = abgr(ciel(a64[None], np.full((1, 64), 53.0))[0]); ze = np.append(ze, abgr(np.array([104, 116, 134]) / 255)).astype('<u4')
    with open(sortie, 'wb') as f:
        f.write(b'DEC1' + struct.pack('<5i', len(tex), len(pan), na, ia, ib) + br.tobytes() + bas.tobytes() + ze.tobytes()); [f.write(t) for t in tex]; [f.write(q) for q in pan]; f.write(arbres)
    print('décor :', len(tex), 'images', len(pan), 'panneaux', na, 'arbres', '%.1f Mo' % (os.path.getsize(sortie) / 1e6))
