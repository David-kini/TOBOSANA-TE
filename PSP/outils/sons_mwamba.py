#!/usr/bin/env python3
"""MAKILA PSP - sons de la mort de ceux qui restent : Mwamba, puis Kalume, Bahati et Tshibangu (deux cris chacun, une voix différente).
creer_sons.py les ajoute à la suite des autres. Lancé seul, ce script les met à la fin de data/sons.bin sans refaire les voix (utile sans espeak-ng).
L'ordre suit src/son.h : SON_CRI0, SON_CRI1, SON_CRI2, SON_COEUR, SON_GEMI, SON_PLEURS0, SON_PLEURS1, puis SON_KALUME0/1, SON_BAHATI0/1, SON_TSHIBANGU0/1.
Audios de dev : un fichier .wav (16 bits, mono ou stéréo, toute fréquence) dans outils/sons_libres/mwamba_dev/ remplace le son du même nom :
  cri_1  premier cri (1,6 s environ)     cri_2  deuxième cri (1,2 s)    cri_3  cri à terre (0,7 s)   coeur  un battement
  gemi   premier coup reçu (0,4 s)       pleurs_1  il pleure à genoux (2,6 s)      pleurs_2  il pleure à terre (3 s)
  kalume_1, kalume_2, bahati_1, bahati_2, tshibangu_1, tshibangu_2 : leurs cris (1 à 2 s)"""
import os, struct, wave
import numpy as np
ICI = os.path.dirname(os.path.abspath(__file__)); NB_AVANT = 42   # sons déjà présents avant ceux-ci

def lire_wav(f):   # -> mono, 44,1 kHz, -1..1
    w = wave.open(f); assert w.getsampwidth() == 2, 'wav 16 bits attendu : ' + f
    a = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float64).reshape(-1, w.getnchannels()).mean(1) / 32768; r = w.getframerate()
    return a if r == 44100 else np.interp(np.arange(int(len(a) * 44100 / r)) * r / 44100, np.arange(len(a)), a)

def cri(nom, deb, fin, gain):   # extrait de sons_libres/*_haeldb_*.wav (HaelDB, CC0)
    a = lire_wav(os.path.join(ICI, 'sons_libres', nom + '.wav'))
    a = a[int(deb * 44100):int(fin * 44100)].copy(); n = 400; m = min(4000, len(a) // 4)
    a[:n] *= np.linspace(0, 1, n); a[-m:] *= np.linspace(1, 0, m)
    return a / np.abs(a).max() * gain

def grains():   # une période de voix par grain, prise dans la partie tenue du cri 5 (même homme que les cris)
    a = lire_wav(os.path.join(ICI, 'sons_libres', 'cri_haeldb_5.wav')); g = []; x = int(0.72 * 44100); T = 150
    while x < 1.05 * 44100:
        v = a[x - 400:x + 400]; c = np.array([np.dot(v, a[x - 400 + k:x + 400 + k]) for k in range(100, 230)]); b = slice(max(0, T - 100 - 25), T - 100 + 26)
        T = 100 + b.start + int(np.argmax(c[b])); y = a[x - T:x + T] * np.hanning(2 * T); g.append(y / (np.sqrt((y ** 2).mean()) + 1e-9)); x += T
    return g

def pleurs(sanglots, graine):
    """Sanglots refaits à partir de sa voix : souffles hachés dont la hauteur retombe, puis une reprise d'air tremblée.
    sanglots : liste de (début, nombre de secousses, hauteur de départ en Hz, force)."""
    rng = np.random.default_rng(graine); G = grains(); fin = max(d + n * 0.21 + 0.75 for d, n, _, _ in sanglots); N = int(fin * 44100); s = np.zeros(N + 4000); air = np.zeros(N + 4000)
    for deb, n, f0, force in sanglots:
        t = deb
        for k in range(n):
            dur = (0.16 if k else 0.26) * rng.uniform(0.9, 1.15); f = f0 * (1 - 0.07 * k) * rng.uniform(0.97, 1.03); u = 0.0; i = rng.integers(len(G))
            while u < dur:   # recollage des périodes à la hauteur voulue
                q = u / dur; e = np.sin(np.pi * min(1, q * 1.25 + 0.08)) ** 1.3 if q < 0.74 else 0; g = G[min(len(G) - 1, max(0, i))]; i = (i + rng.integers(0, 2)) % len(G)
                h = f * (1.10 - 0.28 * q) * (1 + 0.025 * np.sin(2 * np.pi * 6.5 * (t + u)) + rng.normal(0, 0.012)); o = int((t + u) * 44100)
                if o + len(g) < len(s): s[o:o + len(g)] += g * e * force * (1 - 0.10 * k) * rng.uniform(0.9, 1.1)
                u += 1 / h
            m = int(dur * 44100); o = int(t * 44100); air[o:o + m] += rng.standard_normal(m) * np.sin(np.pi * np.linspace(0, 1, m)) * 0.35 * force; t += dur + 0.05
        m = int(0.42 * 44100); o = int((t + 0.05) * 44100); w = np.linspace(0, 1, m)   # reprise d'air
        air[o:o + m] += rng.standard_normal(m) * w ** 1.5 * (1 - w ** 8) * (0.7 + 0.3 * np.sin(2 * np.pi * 11 * w * 0.42)) * 1.0 * force
    F = np.fft.rfft(s); f = np.fft.rfftfreq(len(s), 1 / 44100); s = np.fft.irfft(F / (1 + (f / 1900) ** 2), len(s))   # voix étouffée, moins criarde que le cri
    F = np.fft.rfft(air); B = sum(g / (1 + ((f - c) / b) ** 2) for c, b, g in ((750, 180, 1), (1500, 250, 0.7), (2700, 400, 0.45))); air = np.fft.irfft(F * B, len(s))
    s = s / np.abs(s).max() + air / np.abs(air).max() * 0.35; s[-3000:] *= np.linspace(1, 0, 3000); s = np.tanh(s * 1.3)
    return s / np.abs(s).max() * 0.85

def coeur():   # « boum-boum » sourd ; 90 à 60 Hz pour rester audible sur un petit haut-parleur
    n = int(0.42 * 44100); t = np.arange(n) / 44100; s = np.zeros(n)
    for d, g in ((0.0, 1.0), (0.17, 0.7)):
        u = np.clip(t - d, 0, None); s += g * (t >= d) * np.sin(2 * np.pi * (60 * u + 30 * (1 - np.exp(-u * 25)) / 25)) * np.exp(-u * 20) * np.clip(u / 0.006, 0, 1)
    s[-800:] *= np.linspace(1, 0, 800); s = np.tanh(s * 1.8)
    return s / np.abs(s).max() * 0.95

def sons_mwamba():
    L = [('cri_1', lambda: cri('cri_haeldb_9', 0.36, 1.95, 0.95)), ('cri_2', lambda: cri('cri_haeldb_2', 0.23, 1.42, 0.9)), ('cri_3', lambda: cri('cri_haeldb_5', 0.53, 1.20, 0.8)), ('coeur', coeur),
         ('gemi', lambda: cri('gemi_haeldb_3', 0.0, 0.40, 0.8)), ('pleurs_1', lambda: pleurs([(0.0, 4, 262, 1.0), (1.30, 4, 245, 0.9)], 3)), ('pleurs_2', lambda: pleurs([(0.0, 3, 240, 0.9), (1.45, 4, 225, 0.6)], 8)),
         ('kalume_1', lambda: cri('cri_haeldb_2yell8', 0.14, 1.27, 0.95)), ('kalume_2', lambda: cri('cri_haeldb_2yell2', 0.35, 1.02, 0.9)), ('bahati_1', lambda: cri('cri_haeldb_3yell1', 0.35, 1.86, 0.95)),
         ('bahati_2', lambda: cri('cri_haeldb_3yell6', 0.38, 2.30, 0.9)), ('tshibangu_1', lambda: cri('cri_haeldb_2yell6', 0.37, 2.50, 0.95)), ('tshibangu_2', lambda: cri('cri_haeldb_2yell4', 0.63, 1.92, 0.95))]
    r = []
    for nom, defaut in L:
        f = os.path.join(ICI, 'sons_libres', 'mwamba_dev', nom + '.wav')
        if os.path.exists(f): a = lire_wav(f); a = a / max(1e-3, np.abs(a).max()) * 0.95; print('audio de dev :', nom, '%.2f s' % (len(a) / 44100))
        else: a = defaut()
        r.append(a)
    return r

if __name__ == '__main__':
    f = os.path.join(os.path.dirname(ICI), 'data', 'sons.bin'); b = open(f, 'rb').read(); nb = struct.unpack_from('<I', b, 4)[0]; o = 8
    assert b[:4] == b'SON1' and nb >= NB_AVANT, nb
    for _ in range(NB_AVANT): o += 4 + 2 * struct.unpack_from('<I', b, o)[0]
    x = b[8:o]; s = sons_mwamba()
    for a in s: v = (np.clip(a, -1, 1) * 32000).astype('<i2'); x += struct.pack('<I', len(v)) + v.tobytes()
    open(f, 'wb').write(b'SON1' + struct.pack('<I', NB_AVANT + len(s)) + x); print('sons', NB_AVANT + len(s), len(x) // 1024, 'Ko')
