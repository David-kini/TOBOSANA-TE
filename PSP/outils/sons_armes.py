#!/usr/bin/env python3
"""sons_armes.py (26/12/2026) : tirs des armes des FARDC, faits à partir des tirs réels déjà dans sons_libres/ (voir CREDITS_SONS.md).
sons_armes() est ajouté à la fin de la liste de creer_sons.py ; lancé seul, ce script les ajoute au data/sons.bin existant (55 sons)."""
import os, struct, wave
import numpy as np
ICI = os.path.dirname(os.path.abspath(__file__)); SR = 44100
def lire(nom):
    w = wave.open(os.path.join(ICI, 'sons_libres', nom + '.wav')); a = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(float) / 32768
    if w.getnchannels() == 2: a = a.reshape(-1, 2).mean(1)
    r = w.getframerate(); n = int(len(a) * SR / r); a = np.interp(np.arange(n) * r / SR, np.arange(len(a)), a)
    d = np.argmax(np.abs(a) > .15 * np.abs(a).max()); return a[max(0, d - 60):]
def faire(nom, vitesse, duree, grave=0, aigu=20000, chute=.12, gain=1.0):
    a = lire(nom); n = min(int(duree * SR), int(len(a) / vitesse)); x = np.interp(np.arange(n) * vitesse, np.arange(len(a)), a)
    F = np.fft.rfft(x, 2 * n); f = np.fft.rfftfreq(2 * n, 1 / SR); F *= 1 / (1 + (f / aigu) ** 4) * (1 + grave / (1 + (f / 180) ** 2)); F[f < 30] = 0; x = np.fft.irfft(F)[:n]
    t = np.arange(n) / SR; x *= np.exp(-np.maximum(0, t - .03) / chute); x[-400:] *= np.linspace(1, 0, 400); x = np.tanh(x / np.abs(x).max() * 1.8); return x / np.abs(x).max() * gain
def sons_armes():   # ordre de son.h : sniper, silencieux, pompe, pistolet, pistolet-mitrailleur
    pompe = faire('tir_universfield', .72, .75, 2.2, 7000, .13)
    return [faire('tir_mosin_0', .88, 1.3, 1.5, 12000, .30), faire('tir_sks_0', 1.25, .22, .3, 1900, .045, .55), pompe, faire('tir_universfield', 1.35, .35, .4, 14000, .07, .9), faire('tir_sks_1', 1.55, .20, .5, 9000, .05, .8)]
def octets(s): a = (np.clip(s, -1, 1) * 32000).astype('<i2'); return struct.pack('<I', len(a)) + a.tobytes()
if __name__ == '__main__':
    p = os.path.join(ICI, '..', 'data', 'sons.bin'); b = open(p, 'rb').read(); n = struct.unpack('<I', b[4:8])[0]; o = 8
    for i in range(min(n, 55)): o += 4 + 2 * struct.unpack('<I', b[o:o + 4])[0]
    assert n in (55, 60); S = sons_armes(); open(p, 'wb').write(b[:4] + struct.pack('<I', 60) + b[8:o] + b''.join(map(octets, S))); print([round(len(s) / SR, 2) for s in S])
