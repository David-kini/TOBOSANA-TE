#!/usr/bin/env python3
"""Sons du jeu PSP, synthétisés (aucun fichier externe, aucune licence) -> data/sons.bin
Format : 'SON1', nb u32, puis pour chaque son : nb_echantillons u32 + s16 mono 44 100 Hz."""
import numpy as np, struct, os
R = 44100
rng = np.random.default_rng(7)
import wave
def t(d): return np.arange(int(R * d)) / R
def passe_bas(x, a):   # filtre simple d'ordre 1 (a proche de 1 = plus sourd)
    y = np.zeros_like(x); acc = 0.0
    for i, v in enumerate(x): acc = acc * a + v * (1 - a); y[i] = acc
    return y
def echo(x, retards, gains, a=0.9):
    out = np.concatenate([x, np.zeros(int(R * (max(retards) + 0.1)))])
    for r, g in zip(retards, gains):
        k = int(R * r); out[k:k + len(x)] += passe_bas(x, a) * g
    return out
def norm(x, v=0.9): return x / (np.abs(x).max() + 1e-9) * v

def tir_ak(loin=False):
    d = t(0.45)
    claque = rng.normal(size=len(d)) * np.exp(-d / 0.012)
    corps = passe_bas(rng.normal(size=len(d)), 0.82) * np.exp(-d / 0.09) * 2.2
    coup = np.sin(2 * np.pi * 70 * d) * np.exp(-d / 0.05) * 0.9
    x = claque + corps + coup
    if loin:
        x = passe_bas(x, 0.93) * 2.5
        x = echo(x, [0.18, 0.42, 0.7], [0.5, 0.3, 0.15], 0.95)
        return norm(x, 0.55)
    x = echo(x, [0.12, 0.3], [0.35, 0.18], 0.9)
    return norm(x, 0.95)

def clic(d0=0.0):
    d = t(0.05)
    return rng.normal(size=len(d)) * np.exp(-d / 0.004) + np.sin(2 * np.pi * 2400 * d) * np.exp(-d / 0.008) * 0.6

def recharge():
    x = np.zeros(int(R * 1.4))
    for at, g in ((0.15, 0.7), (0.22, 0.5), (0.95, 0.9), (1.1, 1.0)):
        c = clic() * g; k = int(R * at); x[k:k + len(c)] += c
    return norm(x, 0.6)

def impact():
    d = t(0.12)
    x = passe_bas(rng.normal(size=len(d)), 0.7) * np.exp(-d / 0.03)
    return norm(x, 0.5)

def vide():
    return norm(clic(), 0.5)

def touche():   # Patrick blessé : coup sourd
    d = t(0.2)
    x = np.sin(2 * np.pi * 90 * d * (1 - d)) * np.exp(-d / 0.06) + passe_bas(rng.normal(size=len(d)), 0.9) * np.exp(-d / 0.05) * 2
    return norm(x, 0.7)

def vent():     # ambiance : vent doux + oiseaux lointains, boucle de 6 s
    d = t(6.0)
    x = passe_bas(rng.normal(size=len(d)), 0.985) * 6
    x *= 0.6 + 0.4 * np.sin(2 * np.pi * d / 6.0) ** 2
    for at in (0.8, 2.6, 4.1, 5.0):
        k = int(R * at); dd = t(0.18)
        f = 3200 + 900 * np.sin(2 * np.pi * 14 * dd)
        ch = np.sin(2 * np.pi * np.cumsum(f) / R) * np.exp(-((dd - 0.09) / 0.05) ** 2) * 0.25
        x[k:k + len(ch)] += ch
    # raccord de boucle
    n = int(R * 0.2); w = np.linspace(0, 1, n); x[:n] = x[:n] * w + x[-n:] * (1 - w)
    return norm(x[:-n], 0.18)

# ---------------------------------------------------------------- voix (espeak-ng, voix intégrées GPL : le son produit est libre)
# Les cris du M23 en swahili, passés dans un filtre « cri lointain » ; Patrick et les habitants en français / lingala.
import subprocess, tempfile, wave
def voix(texte, langue='fr', hauteur=40, vitesse=165, amplitude=180, filtre='proche', variante=''):
    with tempfile.NamedTemporaryFile(suffix='.wav') as w:
        v = langue + (('+' + variante) if variante else '')
        subprocess.run(['espeak-ng', '-v', v, '-p', str(hauteur), '-s', str(vitesse), '-a', str(amplitude), '-w', w.name, texte], check=True)
        with wave.open(w.name) as f:
            r0 = f.getframerate(); x = np.frombuffer(f.readframes(f.getnframes()), '<i2').astype(np.float64) / 32768
    x = np.interp(np.arange(int(len(x) * R / r0)) * r0 / R, np.arange(len(x)), x)   # -> 44 100 Hz
    # retire le côté « robot » : légère saturation douce + souffle
    x = np.tanh(x * 2.2) * 0.8 + passe_bas(rng.normal(size=len(x)), 0.6) * 0.012 * (np.abs(x) > 0.02)
    if filtre == 'cri':          # crié de loin : moins de graves, écho des murs
        x = x - passe_bas(x, 0.96)
        x = echo(x, [0.09, 0.21], [0.35, 0.18], 0.85)
    elif filtre == 'proche':     # voix de Patrick : un peu plus de corps
        x = x + passe_bas(x, 0.97) * 0.6
    return norm(x, 0.85)

def libre(nom, duree=0.5, gain=0.9, fondu=None):   # vrai son libre (CC0) : outils/sons_libres/*.wav, mono 44,1 kHz
    import wave
    w = wave.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sons_libres', nom + '.wav'))
    a = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float32) / 32768
    a = a[:int(duree * 44100)].copy()
    n = min(len(a), int(fondu * 44100) if fondu else 4000); a[-n:] *= np.linspace(1, 0, n)   # fondu de fin
    return a / max(1e-3, np.abs(a).max()) * gain

voix_lignes = [
    voix('Adui! Huko!', 'sw', 28, 190, filtre='cri', variante='m3'),          # M23 : « L'ennemi ! Là-bas ! »
    voix('Piga! Piga yeye!', 'sw', 22, 200, filtre='cri', variante='m7'),      # M23 : « Tire ! Tire sur lui ! »
    voix('Zunguka! Haraka!', 'sw', 35, 185, filtre='cri', variante='m1'),      # M23 : « Contourne ! Vite ! »
    libre('voix_recharge_pilipi_kuku_mokili', duree=2.0, gain=0.9, fondu=0.05),   # Patrick : « nazo kotisa masasi » (lingala), enregistrement fourni par dev (remplace la voix de synthèse « Je recharge ! »)
    voix('Restez à l\'abri !', 'fr', 35, 170, filtre='proche', variante='m2'),  # Patrick aux habitants
    np.zeros(0, dtype=np.float32),   # (ancienne place de « Je suis touché… » : voir voix_patrick('bas'))
    voix('Bokima! Bokima!', 'fr', 60, 190, filtre='cri', variante='f2'),        # habitante (lingala : « fuyez ! »)
    voix('Au secours !', 'fr', 55, 180, filtre='cri', variante='m4'),           # habitant
    voix('Kivunda est libre.', 'fr', 35, 150, filtre='proche', variante='m2'),  # Patrick, victoire
]

pas_reels = [libre('pas_herbe_%d' % i) for i in range(4)]   # Kenney Impact Sounds (CC0), voir CREDITS_SONS.md
def tir_reel(loin=False):   # vrai tir de fusil (choisi et fourni par dev : « gunshot » de Universfield) ; de loin : sourd, plus faible, avec un peu d'écho
    a = libre('tir_universfield', duree=0.6, gain=0.95, fondu=0.15)   # un seul claquement : la queue de l'enregistrement contient des échos qui sonnent comme plusieurs coups
    if loin:
        k = np.ones(18) / 18; a = np.convolve(a, k, 'same') * 0.8   # filtre passe-bas simple
        e = np.zeros(len(a) + 4000, dtype=np.float32); e[:len(a)] += a; e[1500:1500 + len(a)] += a * 0.12
        a = e / np.abs(e).max() * 0.8
    return a

def swish():   # coup de machette : souffle filtré qui monte puis retombe
    n = int(0.3 * 44100); t = np.arange(n) / 44100; rng = np.random.default_rng(5)
    x = rng.standard_normal(n).astype(np.float32)
    k = np.convolve(x, np.ones(6) / 6, 'same') - np.convolve(x, np.ones(40) / 40, 'same')   # bande médium
    env = np.sin(np.pi * np.clip(t / 0.3, 0, 1)) ** 2
    return norm(k * env, 0.8)

def boum():   # explosion : coup sourd grave + souffle de bruit filtré qui s'éteint
    n = int(1.6 * 44100); t = np.arange(n) / 44100; rng = np.random.default_rng(9)
    x = rng.standard_normal(n).astype(np.float32)
    bruit = np.convolve(x, np.ones(30) / 30, 'same') * np.exp(-t * 3.2)
    grave = np.sin(2 * np.pi * (48 * t + 60 * (1 - np.exp(-t * 9)) / 9 * 9 / 9)) * np.exp(-t * 4.0)
    claque = rng.standard_normal(n).astype(np.float32) * np.exp(-t * 60) * 0.7
    return norm(bruit * 1.4 + grave * 1.1 + claque, 0.95)

def mitrailleuse(deb, fin, fondu=0.004):   # extrait de sons_libres/mitrailleuse_dragonstudio.wav (fourni par dev)
    import wave
    w = wave.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sons_libres', 'mitrailleuse_dragonstudio.wav'))
    a = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float32) / 32768
    a = a[int(deb * 44100):int(fin * 44100)].copy(); n = int(fondu * 44100)
    a[:n] *= np.linspace(0, 1, n); a[-n:] *= np.linspace(1, 0, n)
    return a / 0.82 * 0.9

def voix_patrick(prefixe):   # jusqu'à 5 répliques tirées au hasard par le jeu : outils/sons_libres/voix_patrick/<prefixe>_1.wav ... <prefixe>_5.wav (vides si absentes)
    import wave
    r = []
    for i in range(1, 6):
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sons_libres', 'voix_patrick', '%s_%d.wav' % (prefixe, i))
        if not os.path.exists(f): r.append(np.zeros(0, dtype=np.float32)); continue
        w = wave.open(f); a = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float32) / 32768
        n = min(len(a), 2205); a[-n:] *= np.linspace(1, 0, n); r.append(a / max(1e-3, np.abs(a).max()) * 0.9)
    return r

def moteur(nom, vitesse, sourd, gain):   # v1.6 : boucle de moteur réelle (domasx2, CC0) rejouée plus lentement ou plus vite, assourdie, sans claquement au raccord
    w = wave.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sons_libres', nom + '.wav'))
    a = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float64) / 32768
    n = int(len(a) / vitesse); x = np.interp(np.arange(n) * vitesse, np.arange(len(a) + 1), np.append(a, a[0]))
    F = np.fft.rfft(x); f = np.fft.rfftfreq(n, 1 / 44100); F *= 1 / (1 + (f / sourd) ** 2); F[f < 30] = 0; x = np.fft.irfft(F, n)   # filtre circulaire : le raccord de la boucle reste net
    return x / np.abs(x).max() * gain

sons = [tir_reel(), tir_reel(loin=True), recharge(), impact(), vide(), touche(), vent()] + voix_lignes + pas_reels + [mitrailleuse(0.0, 0.75), mitrailleuse(0.80, 1.0, 0.02), swish(), boum()] + voix_patrick('tir') + voix_patrick('bas') + voix_patrick('cherche') + [voix('Mabila est libre.', 'fr', 35, 150, filtre='proche', variante='m2')]   # Patrick, victoire de la mission 02
sons += [moteur('moteur_diesel_domasx2', 0.8, 900, 0.8), moteur('moteur_moto_domasx2', 1.5, 2200, 0.7)]   # v1.6 : camion / 4x4, moto
from sons_mwamba import sons_mwamba
sons += sons_mwamba()   # 23/12 : cris et battement de cœur (fin de la mission 7)
from sons_armes import sons_armes
sons += sons_armes()   # 26/12 : tirs des armes des FARDC
sortie = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'sons.bin')
with open(sortie, 'wb') as f:
    f.write(b'SON1' + struct.pack('<I', len(sons)))
    for s in sons:
        a = (np.clip(s, -1, 1) * 32000).astype('<i2')
        f.write(struct.pack('<I', len(a)) + a.tobytes())
print('sons', len(sons), os.path.getsize(sortie) // 1024, 'Ko')
