## Prises des mains sur le fusil, dans le repère du fusil (crosse à l'origine, canon vers -Y, haut +Z).
## pos = poignet (tête de l'os Hand), d = direction poignet -> jointures, palm = normale de la paume.
from mathutils import Vector as _V
GRIP_R=dict(pos=_V((-0.028,-0.178,-0.058)),d=_V((0.06,-1.0,-0.28)),palm=_V((1,0,0.05)))
GRIP_L=dict(pos=_V((0.045,-0.455,-0.082)),d=_V((-0.33,-0.9,0.28)),palm=_V((-0.35,0,1)))
