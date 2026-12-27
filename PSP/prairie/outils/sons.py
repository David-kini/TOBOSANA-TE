"""Bruits de pas dans l'herbe (Kenney, CC0), au format du jeu : 'SON1', nombre, puis taille + échantillons s16 mono 44 100 Hz.
Les autres sons du jeu ne servent pas ici : leur place est vide. Usage : python sons.py SORTIE.bin"""
import sys, os, struct, wave, numpy as np
ICI = os.path.dirname(os.path.abspath(__file__)); LIBRES = os.path.join(ICI, '..', '..', 'outils', 'sons_libres')
PAS0, NB = 16, 0
import re
liste = re.search(r'enum \{(.*?)NB_SONS', open(os.path.join(ICI, '..', '..', 'src', 'son.h'), encoding='utf-8').read(), re.S).group(1)
noms = re.findall(r'\b((?:SON|VOIX)_\w+)\b', re.sub(r'/\*.*?\*/', '', liste, flags=re.S)); PAS0 = noms.index('SON_PAS0'); NB = len(noms)
def pas(k):
    w = wave.open(os.path.join(LIBRES, 'pas_herbe_%d.wav' % k)); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    e = np.convolve(abs(x), np.ones(400) / 400, 'same'); g = np.nonzero(e > e.max() * .012)[0]; x = x[max(0, g[0] - 200):min(len(x), g[-1] + 1500)][:int(.42 * 44100)].copy()
    f = np.fft.rfft(x); fr = np.fft.rfftfreq(len(x), 1 / 44100); f *= 1 / (1 + (fr / 5200) ** 4) * (fr ** 2 / (fr ** 2 + 90 ** 2)); x = np.fft.irfft(f, len(x))   # moins de souffle aigu, pas de grondement
    n = len(x); x[:60] *= np.linspace(0, 1, 60); m = int(n * .45); x[-m:] *= np.linspace(1, 0, m) ** 1.6; return (x / abs(x).max() * .72 * 32767).astype(np.int16)
with open(sys.argv[1], 'wb') as f:
    f.write(b'SON1' + struct.pack('<I', NB))
    for i in range(NB):
        x = pas(i - PAS0) if PAS0 <= i < PAS0 + 4 else np.zeros(0, np.int16); f.write(struct.pack('<I', len(x)) + x.tobytes())
print('sons', NB, 'pas à partir de', PAS0, os.path.getsize(sys.argv[1]) // 1024, 'Ko')
