#!/usr/bin/env python3
"""sons_bataille.py (26/12/2026) : sons de la grande bataille d'ouverture, calculés ici (aucun fichier extérieur), ajoutés au data/sons.bin existant (60 sons -> 63).
Ordre de son.h : boucle du rotor de l'hélicoptère, tir du fusil laser, mitrailleuse de bord."""
import os, struct
import numpy as np
from sons_armes import faire, octets, SR, ICI
def filtre(x, bas, haut):   # filtre passe-bande circulaire : la boucle se referme sans claquement
    F = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); F *= 1 / (1 + (f / haut) ** 4) * (1 - 1 / (1 + (f / bas) ** 4)); return np.fft.irfft(F, len(x))
def helico():   # 1 s : 11 battements de pales, turbine, souffle
    n = SR; t = np.arange(n) / SR; r = np.random.default_rng(5); ph = (t * 11) % 1
    pale = np.exp(-ph * 9) * np.sin(2 * np.pi * 62 * ph / 11 * (1.4 - ph)) * 1.0; souffle = filtre(r.normal(size=n), 120, 1500); souffle /= np.abs(souffle).max()
    x = pale * 1.0 + souffle * (0.10 + 0.50 * np.exp(-ph * 6)) + 0.05 * np.sin(2 * np.pi * 410 * t) + 0.03 * np.sin(2 * np.pi * 823 * t); x = np.tanh(x * 1.5); return x / np.abs(x).max() * 0.9
def laser():   # claquement sec et sifflement qui descend
    n = int(.24 * SR); t = np.arange(n) / SR; f = 700 + 2500 * np.exp(-t * 26); z = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 20); k = faire('tir_universfield', 1.5, .24, .3, 9000, .05); k = np.pad(k, (0, max(0, n - len(k))))[:n]
    x = np.tanh(.75 * z + .75 * k); x[-300:] *= np.linspace(1, 0, 300); return x / np.abs(x).max() * .8
if __name__ == '__main__':
    p = os.path.join(ICI, '..', 'data', 'sons.bin'); b = open(p, 'rb').read(); n = struct.unpack('<I', b[4:8])[0]; o = 8; assert n in (60, 63)
    for i in range(60): o += 4 + 2 * struct.unpack('<I', b[o:o + 4])[0]
    S = [helico(), laser(), faire('tir_mosin_0', 1.05, .32, 2.2, 9000, .07)]; open(p, 'wb').write(b[:4] + struct.pack('<I', 63) + b[8:o] + b''.join(map(octets, S))); print([round(len(s) / SR, 2) for s in S])
