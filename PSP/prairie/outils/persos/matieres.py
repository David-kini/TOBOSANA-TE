"""Images des matières : camouflages, inscriptions, drapeau, écussons, keffiehs. Couleurs relevées sur l'image de référence de dev.
Usage : python matieres.py  -> TRAVAIL/mat/*.png"""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
TRAV = os.environ.get('TRAVAIL', '/tmp/pj/w'); D = TRAV + '/mat/'; os.makedirs(D, exist_ok=True)
FONTE = os.environ.get('FONTE', '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf')


def champ(n, lx, ly, graine, pente=2.2, haut=None):
    """bruit périodique : longueurs d'onde principales lx, ly (en fraction de l'image)"""
    r = np.random.default_rng(graine); f = np.fft.fft2(r.normal(size=(n, n))); fy, fx = np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n, indexing='ij'); k = np.hypot(fx * lx, fy * ly); k[0, 0] = 1e9
    s = np.where(k < 1, k ** 1.5, k ** -pente); 
    if haut: s = s * (k < haut)
    x = np.real(np.fft.ifft2(f * s)); return (x - x.mean()) / x.std()


def camo(nom, coul, parts, graine, n=1024, lx=.20, ly=.115, contraste=1., pente=2.5):
    """couches successives : fond, puis taches couvrant chacune une part de la surface"""
    im = np.tile(np.array(coul[0], float), (n, n, 1))
    for i, (c, p) in enumerate(zip(coul[1:], parts)):
        x = champ(n, lx * (1 if i < 2 else .85), ly * (1 if i < 2 else .8), graine + i * 7, pente) + .06 * champ(n, .03, .02, graine + 50 + i, 1.4); s = np.quantile(x, 1 - p); m = np.clip((x - s) / .035 + .5, 0, 1)[..., None]; im = im * (1 - m) + np.array(c, float) * m
    g = im.mean((0, 1)); im = g + (im - g) * contraste; im *= (1 + .035 * champ(n, .01, .01, graine + 90, 1.0))[..., None] * (1 + .05 * champ(n, .3, .3, graine + 91))[..., None]; Image.fromarray(im.clip(0, 255).astype(np.uint8)).save(D + nom + '.png')


def texte(nom, mot, l=512, h=160, fond=None, c=(236, 236, 228)):
    f = ImageFont.truetype(FONTE, 400); b = ImageDraw.Draw(Image.new('L', (8, 8))).textbbox((0, 0), mot, font=f); q = Image.new('L', (b[2] - b[0], b[3] - b[1]), 0); ImageDraw.Draw(q).text((-b[0], -b[1]), mot, font=f, fill=255)
    lt = min(int(l * 2 * .93), int(h * 2 * .84 * q.width / q.height)); q = q.resize((lt, int(h * 2 * .84)), Image.LANCZOS); im = Image.new('RGB', (l * 2, h * 2), fond); im.paste(c, ((l * 2 - q.width) // 2, (h * 2 - q.height) // 2), q)   # lettres hautes et serrées
    a = np.asarray(im.resize((l, h), Image.LANCZOS), float); m = np.clip((a.mean(2) - np.mean(fond)) / (np.mean(c) - np.mean(fond)), 0, 1)
    r = np.random.default_rng(5); u = np.kron(r.normal(size=(h // 8, l // 8)), np.ones((8, 8)))[:h, :l]; from scipy.ndimage import gaussian_filter as g; u = g(u, 3); u = u / u.std(); a *= (1 - .10 * m * np.clip(u - .3, 0, 1.2))[..., None]   # peinture un peu usée
    Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(D + nom + '.png')


def drapeau(nom, l=192, h=144, forme='rect', bord=(24, 58, 96)):
    k = 4; L, H = l * k, h * k; im = Image.new('RGB', (L, H), (38, 132, 206)); d = ImageDraw.Draw(im)
    def bande(e, c): dx, dy = L, -H; n = math.hypot(dx, dy); nx, ny = -dy / n * e, dx / n * e; d.polygon([(-40 - nx, H + 40 - ny), (L + 40 - nx, -40 - ny), (L + 40 + nx, -40 + ny), (-40 + nx, H + 40 + ny)], fill=c)
    bande(H * .150, (246, 212, 60)); bande(H * .108, (206, 34, 44)); R = H * .21; cx, cy = L * .19, H * .27; p = []
    for i in range(10): a = -math.pi / 2 + i * math.pi / 5; r = R if i % 2 == 0 else R * .40; p.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    d.polygon(p, fill=(250, 214, 54)); w = int(H * .035); d.rectangle((0, 0, L - 1, H - 1), outline=bord, width=w); im.resize((l, h), Image.LANCZOS).save(D + nom + '.png')


def ecu(nom, dessin, l=160, h=192, fond=(60, 62, 40)):
    k = 4; L, H = l * k, h * k; im = Image.new('RGB', (L, H), fond); m = Image.new('L', (L, H), 0); d = ImageDraw.Draw(m); d.rounded_rectangle((6 * k, 5 * k, L - 6 * k, H * .62), 10 * k, fill=255); d.polygon([(6 * k, H * .5), (L - 6 * k, H * .5), (L - 9 * k, H * .72), (L / 2, H - 5 * k), (9 * k, H * .72)], fill=255)
    q = Image.new('RGB', (L, H), fond); dessin(ImageDraw.Draw(q), L, H, k); e = m.filter(ImageFilter.MinFilter(15)); im.paste((222, 190, 84), mask=m); im.paste(q, mask=e); im.resize((l, h), Image.LANCZOS).save(D + nom + '.png')


def ecu_fardc(d, L, H, k):   # écu bleu, étoile et lances (inventé, dans l'esprit de l'image)
    d.rectangle((0, 0, L, H), fill=(30, 112, 184)); d.polygon([(0, H * .62), (L, H * .34), (L, H * .50), (0, H * .78)], fill=(236, 196, 62)); d.polygon([(0, H * .65), (L, H * .37), (L, H * .47), (0, H * .75)], fill=(196, 40, 40)); r = L * .20
    p = []
    for i in range(10): a = -math.pi / 2 + i * math.pi / 5; q = r if i % 2 == 0 else r * .42; p.append((L * .36 + q * math.cos(a), H * .26 + q * math.sin(a)))
    d.polygon(p, fill=(250, 216, 70))


def ecu_m23(d, L, H, k):     # rouge, noir, vert, avec un oiseau clair, comme sur l'image
    d.rectangle((0, 0, L, H * .36), fill=(196, 44, 34)); d.rectangle((0, H * .36, L, H * .64), fill=(26, 24, 24)); d.rectangle((0, H * .64, L, H), fill=(36, 104, 56))
    d.polygon([(L * .22, H * .50), (L * .46, H * .30), (L * .62, H * .20), (L * .56, H * .36), (L * .80, H * .34), (L * .60, H * .50), (L * .52, H * .66), (L * .44, H * .52)], fill=(240, 176, 62))


def keffieh(nom, fond, traits, graine, n=1024, m=32, lo=.50, la=.21, taches=0.):
    """filet de traits tissés en zigzag, irrégulier et un peu passé (périodique) ; m mailles par côté"""
    r = np.random.default_rng(graine); k = 2; N = n * k; im = Image.new('L', (N, N), 0); im2 = Image.new('L', (N, N), 0); d, d2 = ImageDraw.Draw(im), ImageDraw.Draw(im2); p = N / m; gros = champ(n, .22, .22, graine + 3)
    for i in range(m):
        for j in range(m):
            cx, cy = (j + .5 * (i % 2) + .10 * r.normal()) * p, (i + .5 + .08 * r.normal()) * p; g = gros[int(cy / k) % n, int(cx / k) % n]; bande = i % 8 in (0, 1); e = (1.22 if bande else 1) * (1 + .22 * g * taches) * r.uniform(.78, 1.18); a = (.72 if (i // 1 + j) % 2 else -.72) + r.normal() * .16; l_, w_ = p * lo * e, p * la * e; op = int(np.clip(222 + 34 * r.normal() + 30 * taches * g, 150, 255)); q0 = d if r.random() < .70 else d2
            for ox in (0, -N, N):
                for oy in (0, -N, N):
                    x, y = cx + ox, cy + oy; u, v = math.cos(a), math.sin(a); q0.polygon([(x + u * s * l_ - v * t * w_, y + v * s * l_ + u * t * w_) for s, t in ((-1, -.4), (-.6, -1), (.6, -1), (1, -.3), (1, .5), (.6, 1), (-.6, 1), (-1, .5))], fill=op)
    a = np.tile(np.array(fond, float), (n, n, 1)); a *= (1 + .035 * champ(n, .30, .30, graine + 9))[..., None]
    for x, c in ((im, traits[0]), (im2, traits[-1])): t = np.asarray(x.resize((n, n), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.4)), float)[..., None] / 255; a = a * (1 - t) + np.array(c, float) * t
    a *= (1 + .035 * champ(n, .006, .006, graine, .6))[..., None]; Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(D + nom + '.png')


def keffieh_rouge(nom, graine=4, n=1024, m=21):
    """comme sur l'image : toile claire, touches rouges rares et groupées le long des plis, fils sombres dans les creux (périodique)"""
    r = np.random.default_rng(graine); k = 2; N = n * k; p = N / m; L = [Image.new('L', (N, N), 0) for _ in range(3)]; D_ = [ImageDraw.Draw(x) for x in L]; b = champ(n, .60, .13, graine + 3) + .5 * champ(n, .12, .10, graine + 5)
    for i in range(m):
        for j in range(m):
            cx, cy = (j + .5 * (i % 2) + .22 * r.normal()) * p, (i + .5 + .20 * r.normal()) * p; g = b[int(cy / k) % n, int(cx / k) % n]
            if r.random() > np.clip(.42 + .46 * g, .16, .97): continue
            for _ in range(1 + int(r.random() < .55) + int(g > 1.1)):
                x0, y0 = cx + r.normal() * p * .30, cy + r.normal() * p * .22; a = r.normal() * .55; l_, w_ = p * r.uniform(.28, .66), p * r.uniform(.15, .30); d = D_[int(r.choice(3, p=(.56, .27, .17)))]; op = int(r.uniform(150, 250)); c = [(math.cos(t) * (1 + .28 * r.normal()), math.sin(t) * (1 + .28 * r.normal())) for t in np.linspace(0, 2 * np.pi, 9)[:-1]]
                for ox in (0, -N, N):
                    for oy in (0, -N, N): u, v = math.cos(a), math.sin(a); d.polygon([(x0 + ox + u * s * l_ - v * t * w_, y0 + oy + v * s * l_ + u * t * w_) for s, t in c], fill=op)
    a = np.tile(np.array((188, 172, 162), float), (n, n, 1)); a *= (1 - .11 * np.clip(champ(n, .40, .07, graine + 9), -1, 2.2))[..., None]      # toile froissée, grise par endroits
    f = champ(n, .75, .16, graine + 12); fil = np.exp(-(np.abs(f - np.round(f * 1.5) / 1.5) / .035) ** 2) * np.clip(champ(n, .3, .2, graine + 13) + .2, 0, 1); a = a * (1 - .55 * fil[..., None]) + np.array((92, 66, 62.)) * .55 * fil[..., None]
    for x, c in zip(L, ((166, 40, 42), (120, 32, 36), (64, 34, 36))): t = np.asarray(x.resize((n, n), Image.LANCZOS).filter(ImageFilter.GaussianBlur(2.0)), float)[..., None] / 255; a = a * (1 - t) + np.array(c, float) * t
    a *= (1 + .035 * champ(n, .006, .006, graine, .6))[..., None]; Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(D + nom + '.png')

if __name__ == '__main__':
    camo('camo_fardc', [(146, 120, 78), (80, 80, 48), (92, 64, 41), (38, 36, 25)], (.46, .25, .24), 11, lx=.22, ly=.14)
    camo('camo_m23', [(188, 160, 114), (150, 116, 76), (112, 82, 54), (84, 62, 44)], (.40, .22, .15), 31, lx=.24, ly=.13, contraste=.95)      # 27/12, dev : M23 bien différents des FARDC -> camouflage sable et brun (avant : vert, comme sur l'image)
    camo('camo_t2', [(112, 92, 68), (92, 76, 56), (84, 78, 56), (70, 56, 42)], (.40, .20, .18), 47, contraste=.8)
    camo('casquette_usee', [(140, 120, 80), (118, 102, 64), (104, 86, 52), (84, 70, 44)], (.34, .16, .07), 77, lx=.30, ly=.22, contraste=.85)      # toile kaki passée, plus sombre par endroits
    texte('texte_FARDC', 'FARDC', fond=(98, 98, 62)); texte('texte_M23', 'M23', fond=(38, 37, 36)); drapeau('drapeau'); ecu('ecu_fardc', ecu_fardc); ecu('ecu_m23', ecu_m23)
    keffieh('keffieh_noir', (212, 200, 186), [(38, 32, 31), (66, 46, 40)], 3, lo=.50, la=.31); keffieh_rouge('keffieh_rouge')
