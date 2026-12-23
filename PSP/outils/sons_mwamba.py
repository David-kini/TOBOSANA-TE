#!/usr/bin/env python3
"""MAKILA PSP - sons de la mort de Mwamba (fin de la mission 7) : trois cris et un battement de cœur.
creer_sons.py les ajoute à la suite des autres. Lancé seul, ce script les met à la fin de data/sons.bin sans refaire les voix (utile sans espeak-ng).
L'ordre suit src/son.h : SON_CRI0, SON_CRI1, SON_CRI2, SON_COEUR."""
import os, struct, wave
import numpy as np
ICI = os.path.dirname(os.path.abspath(__file__)); NB_AVANT = 42   # sons déjà présents avant ceux-ci

def cri(nom, deb, fin, gain):   # extrait de sons_libres/cri_*.wav (HaelDB, CC0)
    w = wave.open(os.path.join(ICI, 'sons_libres', nom + '.wav')); c = w.getnchannels()
    assert w.getsampwidth() == 2 and w.getframerate() == 44100
    a = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float64).reshape(-1, c).mean(1) / 32768
    a = a[int(deb * 44100):int(fin * 44100)].copy(); n = 400; m = 4000
    a[:n] *= np.linspace(0, 1, n); a[-m:] *= np.linspace(1, 0, m)
    return a / np.abs(a).max() * gain

def coeur():   # « boum-boum » sourd ; 90 à 60 Hz pour rester audible sur un petit haut-parleur
    n = int(0.42 * 44100); t = np.arange(n) / 44100; s = np.zeros(n)
    for d, g in ((0.0, 1.0), (0.17, 0.7)):
        u = np.clip(t - d, 0, None); s += g * (t >= d) * np.sin(2 * np.pi * (60 * u + 30 * (1 - np.exp(-u * 25)) / 25)) * np.exp(-u * 20) * np.clip(u / 0.006, 0, 1)
    s[-800:] *= np.linspace(1, 0, 800); s = np.tanh(s * 1.8)
    return s / np.abs(s).max() * 0.95

def sons_mwamba():
    return [cri('cri_haeldb_9', 0.36, 1.95, 0.95), cri('cri_haeldb_2', 0.23, 1.42, 0.9), cri('cri_haeldb_5', 0.53, 1.20, 0.8), coeur()]

if __name__ == '__main__':
    f = os.path.join(os.path.dirname(ICI), 'data', 'sons.bin'); b = open(f, 'rb').read(); nb = struct.unpack_from('<I', b, 4)[0]; o = 8
    assert b[:4] == b'SON1' and nb >= NB_AVANT, nb
    for _ in range(NB_AVANT): o += 4 + 2 * struct.unpack_from('<I', b, o)[0]
    x = b[8:o]; s = sons_mwamba()
    for a in s: v = (np.clip(a, -1, 1) * 32000).astype('<i2'); x += struct.pack('<I', len(v)) + v.tobytes()
    open(f, 'wb').write(b'SON1' + struct.pack('<I', NB_AVANT + len(s)) + x); print('sons', NB_AVANT + len(s), len(x) // 1024, 'Ko')
