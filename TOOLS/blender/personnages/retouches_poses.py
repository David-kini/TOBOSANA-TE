# Retouches après autocritique : réaction aux tirs plus violente (jeu de guerre), course penchée vers l'avant.
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'soldat_poses_defs.py')).read())
IDLE_M=sample('Idle',1)
HIT1=dict(hips=(0.02,0.07,-0.04),hrot=(-6,0,14),feet={'Left':(0.12,0.0,ANK,0,8),'Right':(-0.12,0.08,ANK,0,-8)},
          spine=(-24,22,8),head=(-22,18,6),gun=((-0.02,-0.02,1.16),(-15,0,48)))
HIT2=dict(hips=(0.01,0.20,-0.10),hrot=(4,0,10),feet={'Left':(0.13,0.06,ANK,0,8),'Right':(-0.15,0.36,ANK,-8,-12)},
          spine=(18,10,4),head=(10,8,0),gun=((-0.08,-0.10,1.10),(30,0,35)))
HIT3=dict(hips=(0,0.12,-0.12),feet={'Left':(0.13,0.02,ANK,0,8),'Right':(-0.14,0.26,ANK,0,-10)},spine=(26,0,0),head=(12,0,0),gun=LOWREADY)
make2('HitReaction',[(1,IDLE_M),(3,HIT1),(6,HIT1),(13,HIT2),(22,HIT3),(34,IDLE_M)])
make2('Run',gait(20,L=1.15,s=0.38,lift=0.24,hz=-0.07,bob=0.03,yaw=8,spine=14,gun=PORT,pitch_body=12,head=-10))
