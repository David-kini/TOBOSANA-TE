# Son de coup de fusil synthétisé (bruit filtré + choc grave + écho), aucune source externe -> dédié CC0 par le projet.
import numpy as np, wave, sys
from scipy.signal import butter, lfilter
sr=44100; n=int(sr*1.1); t=np.arange(n)/sr; rng=np.random.default_rng(7)
def bp(x,lo,hi): b,a=butter(2,[lo/(sr/2),hi/(sr/2)],'band'); return lfilter(b,a,x)
def lp(x,f): b,a=butter(2,f/(sr/2)); return lfilter(b,a,x)
crack=bp(rng.standard_normal(n),1800,9000)*np.exp(-t/0.006)*1.6
body=bp(rng.standard_normal(n),300,3500)*np.exp(-t/0.05)*1.0
thump=np.sin(2*np.pi*(55+60*np.exp(-t/0.03))*t)*np.exp(-t/0.09)*0.9
tail=lp(rng.standard_normal(n),900)*np.exp(-t/0.35)*0.35
echo=np.zeros(n); d=int(0.13*sr); echo[d:]=lp(body+tail,1200)[:-d]*0.35
x=crack+body+thump+tail+echo
x*=np.clip(t/0.0008,0,1)
x=np.tanh(x*1.4); x/=np.abs(x).max()*1.05
with wave.open(sys.argv[1],'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((x*32767).astype(np.int16).tobytes())
print('ok')
