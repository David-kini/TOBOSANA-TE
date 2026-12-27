"""Bruits de la prairie, au format du jeu : 'SON1', nombre, puis taille + échantillons s16 mono 44 100 Hz.
Pas dans l'herbe (Kenney, CC0) ; coups de feu : ceux du jeu (data/sons.bin) et, pour les armes nouvelles, les mêmes tirs réels libres retravaillés par outils/sons_armes.py (sources : outils/sons_libres/CREDITS_SONS.md) ;
mécanismes, froissements et herbe coupée : calculés ici. Les places qui ne servent pas restent vides ; celles des voix du jeu (7 à 15) reçoivent les bruits propres à la prairie (SONP_* de prairie.h).
Usage : python sons.py SORTIE.bin"""
import sys, os, re, struct, wave, numpy as np
ICI = os.path.dirname(os.path.abspath(__file__)); JEU = os.path.join(ICI, '..', '..'); LIBRES = os.path.join(JEU, 'outils', 'sons_libres'); sys.path.insert(0, os.path.join(JEU, 'outils'))
from sons_armes import faire
SR = 44100; G = np.random.default_rng(7)
liste = re.search(r'enum \{(.*?)NB_SONS', open(os.path.join(JEU, 'src', 'son.h'), encoding='utf-8').read(), re.S).group(1)
noms = re.findall(r'\b((?:SON|VOIX)_\w+)\b', re.sub(r'/\*.*?\*/', '', liste, flags=re.S)); NB = len(noms); I = noms.index
def pas(k):
    w = wave.open(os.path.join(LIBRES, 'pas_herbe_%d.wav' % k)); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    e = np.convolve(abs(x), np.ones(400) / 400, 'same'); g = np.nonzero(e > e.max() * .012)[0]; x = x[max(0, g[0] - 200):min(len(x), g[-1] + 1500)][:int(.42 * SR)].copy()
    f = np.fft.rfft(x); fr = np.fft.rfftfreq(len(x), 1 / SR); f *= 1 / (1 + (fr / 5200) ** 4) * (fr ** 2 / (fr ** 2 + 90 ** 2)); x = np.fft.irfft(f, len(x))   # moins de souffle aigu, pas de grondement
    n = len(x); x[:60] *= np.linspace(0, 1, 60); m = int(n * .45); x[-m:] *= np.linspace(1, 0, m) ** 1.6; return x / abs(x).max() * .72

def filtre(x, bas, haut):
    n = len(x); F = np.fft.rfft(x, 2 * n); f = np.fft.rfftfreq(2 * n, 1 / SR) + 1e-3; return np.fft.irfft(F / (1 + (bas / f) ** 4) / (1 + (f / haut) ** 4))[:n]
def souffle(duree, bas, haut, monte, chute):
    n = int(duree * SR); t = np.arange(n) / SR; x = filtre(G.standard_normal(n), bas, haut); x /= abs(x).max(); return x * np.minimum(1, t / monte) * np.exp(-np.maximum(0, t - monte) / chute)
def choc(freqs, chute, grain=.5, corps=0.):
    """pièce de métal qui bute : quelques partiels amortis, l'attaque en bruit, un peu de corps grave (l'arme et la main)"""
    n = int(max(chute * 7, .05) * SR); t = np.arange(n) / SR; x = sum(a * np.sin(2 * np.pi * f * (1 + G.uniform(-.004, .004)) * t + G.uniform(0, 6)) * np.exp(-t / (chute * (900 / f) ** .35)) for f, a in freqs); x = x / abs(x).max() * (1 - grain * .5)
    b = filtre(G.standard_normal(n), 1200, 9000) * np.exp(-t / .0035); x += grain * b / abs(b).max(); x += corps * np.sin(2 * np.pi * 145 * t) * np.exp(-t / .022); return x * np.minimum(1, t / .0004)
def poser(duree, *evts):
    x = np.zeros(int(duree * SR))
    for t, s, g in evts: i = int(t * SR); m = min(len(s), len(x) - i); x[i:i + m] += s[:m] * g
    f = min(300, len(x)); x[-f:] *= np.linspace(1, 0, f); return x
ACIER = [(1850, 1), (2920, .7), (4310, .5), (6150, .3)]; TOLE = [(1240, 1), (2050, .8), (3380, .5), (5200, .3)]; LOURD = [(820, 1), (1490, .8), (2450, .6), (3900, .35)]
def mecanismes():
    glisse = lambda d, b, h: souffle(d, b, h, d * .3, d * .4)
    return dict(
        POMPE=poser(.46, (0, glisse(.10, 900, 6000), .35), (.095, choc(LOURD, .020, .7, .5), .9), (.20, glisse(.11, 900, 5200), .30), (.305, choc(LOURD, .024, .8, .6), 1.)),
        CHANGER=poser(.62, (0, souffle(.20, 500, 4200, .05, .06), .55), (.17, choc(TOLE, .012, .4, .2), .22), (.30, souffle(.24, 500, 4600, .07, .07), .60), (.50, choc(LOURD, .014, .5, .5), .35)),
        COUPE=poser(.34, *[(t, souffle(.05, 2200, 11000, .002, .010), g) for t, g in zip(np.sort(G.uniform(0, .10, 16)), G.uniform(.3, 1, 16))], (.01, souffle(.28, 1500, 7500, .01, .06), .6)),
        CHARGEUR_OTE=poser(.22, (0, choc(ACIER, .008, .6), .7), (.03, glisse(.13, 700, 3800), .5), (.14, choc(TOLE, .012, .4, .3), .35)),
        CHARGEUR_MIS=poser(.24, (0, glisse(.09, 700, 3800), .4), (.085, choc(LOURD, .016, .7, .8), 1.), (.10, choc(ACIER, .007, .5), .4)),
        CULASSE=poser(.34, (0, glisse(.09, 1200, 6500), .5), (.085, choc(ACIER, .014, .6, .3), .75), (.175, glisse(.05, 1200, 6500), .35), (.215, choc(LOURD, .018, .9, .7), 1.)))
def du_jeu(*quoi):
    b = open(os.path.join(JEU, 'data', 'sons.bin'), 'rb').read(); n = struct.unpack('<I', b[4:8])[0]; o = 8; r = {}
    for i in range(n):
        m = struct.unpack('<I', b[o:o + 4])[0]
        if noms[i] in quoi: r[i] = np.frombuffer(b, '<i2', m, o + 4)
        o += 4 + 2 * m
    return r

S = du_jeu('SON_IMPACT', 'SON_VIDE', 'SON_SWISH', 'SON_TIR_SNIPER', 'SON_TIR_SILENCE', 'SON_TIR_POMPE', 'SON_TIR_PISTOLET', 'SON_TIR_PM'); P = {k: i for i, k in enumerate('M4 G3 PKP POMPE CHANGER COUPE CHARGEUR_OTE CHARGEUR_MIS CULASSE'.split(), 7)}      # même ordre que dans prairie.h
for k in range(4): S[I('SON_PAS0') + k] = pas(k)
S[I('SON_TIR')] = faire('tir_sks_0', 1.0, .70, 1.4, 11000, .125, .95)              # 7,62 x 39 : la même cartouche que l'enregistrement
S[P['M4']] = faire('tir_sks_1', 1.20, .52, .7, 14000, .095, .92); S[P['G3']] = faire('tir_mosin_0', 1.06, .80, 1.6, 12000, .15, .97); S[P['PKP']] = faire('tir_mosin_0', .97, .46, 2.0, 10000, .085, .97)
for k, x in mecanismes().items(): S[P[k]] = x / abs(x).max() * .62
with open(sys.argv[1], 'wb') as f:
    f.write(b'SON1' + struct.pack('<I', NB))
    for i in range(NB): x = S.get(i, np.zeros(0, np.int16)); x = x if x.dtype.kind == 'i' else (np.clip(x, -1, 1) * 32000).astype('<i2'); f.write(struct.pack('<I', len(x)) + x.astype('<i2').tobytes())
print('sons', len(S), 'sur', NB, os.path.getsize(sys.argv[1]) // 1024, 'Ko')
