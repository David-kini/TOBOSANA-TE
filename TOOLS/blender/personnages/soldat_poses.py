import math
def lerp(a,b,t): return a+(b-a)*t
def rotz(p,deg):
    c,s=math.cos(math.radians(deg)),math.sin(math.radians(deg));return (p[0]*c-p[1]*s,p[0]*s+p[1]*c)
ANK=0.085
FEET_STAND={'Left':(0.12,0.02,ANK,0,8),'Right':(-0.12,0.02,ANK,0,-8)}
LOWREADY=((-0.11,-0.14,1.13),(35,0,30))
PORT=((-0.08,-0.17,1.20),(20,0,38))
AIM=((-0.13,-0.045,1.37),(0,0,0),'world')
AIM_FEET={'Left':(0.10,-0.20,ANK,0,-5),'Right':(-0.20,0.14,ANK,0,-45)}
def gait(frames,step=2,L=0.66,s=0.6,lift=0.12,hz=-0.025,bob=0.015,sway=0.02,yaw=5,spine=5,head=0,gun=LOWREADY,fx=0.11,pitch_body=0,hip_y=0.0):
    keys=[]
    for f in range(0,frames+1,step):
        ph=f/frames;feet={}
        for side,k,off in (('Left',1,0.0),('Right',-1,0.5)):
            p=(ph+off)%1.0
            if p<s:
                t=p/s;y=-L/2+L*t;z=ANK+0.045*max(0,(t-0.7)/0.3);pit=12*(1-t*1.6) if t<0.6 else lerp(-3,-30,(t-0.6)/0.4)
            else:
                t=(p-s)/(1-s);y=L/2-L*(0.5-0.5*math.cos(math.pi*t));z=ANK+0.045*(1-t)+lift*math.sin(math.pi*t);pit=lerp(-30,12,t)
            feet[side]=(k*fx,y+hip_y,z,pit,k*5)
        c=math.cos(2*math.pi*2*(ph-s/2))
        keys.append((f+1,dict(hips=(sway*math.cos(2*math.pi*(ph-s/2)),hip_y,hz+bob*c),hrot=(pitch_body,0,-yaw*math.cos(2*math.pi*ph)),
                              spine=(spine,yaw*math.cos(2*math.pi*ph),0),head=(head,-yaw*0.5*math.cos(2*math.pi*ph),0),feet=feet,gun=gun)))
    return keys
def breathe(frames,base,amp=2.0,hips_amp=0.006,extra=None):
    keys=[]
    for f in (0,frames//4,frames//2,3*frames//4,frames):
        ph=f/frames;b=math.sin(2*math.pi*ph);kw=dict(base)
        sp=kw.get('spine',(0,0,0));kw['spine']=(sp[0]+amp*b,sp[1],sp[2])
        h=kw.get('hips',(0,0,0));kw['hips']=(h[0],h[1],h[2]+hips_amp*b)
        if extra: extra(kw,ph)
        keys.append((f+1,kw))
    return keys
# ---------- Idle ----------
IDLE=dict(hips=(0,0,-0.015),feet=FEET_STAND,gun=LOWREADY,spine=(4,0,0))
def idle_look(kw,ph): kw['head']=(0,12*math.sin(2*math.pi*ph),0);kw['hips']=(0.012*math.sin(2*math.pi*ph),kw['hips'][1],kw['hips'][2])
make('Idle',breathe(60,IDLE,extra=idle_look))
make('Walk',gait(32))
make('Run',gait(20,L=1.15,s=0.38,lift=0.24,hz=-0.06,bob=0.03,yaw=8,spine=12,gun=PORT,pitch_body=5))
CROUCH=dict(hips=(0,0.04,-0.38),feet={'Left':(0.15,-0.16,ANK,0,12),'Right':(-0.13,0.30,0.10,-55,-15)},spine=(25,0,0),head=(-15,0,0),gun=((-0.10,-0.24,1.10),(28,0,28)))
make('CrouchIdle',breathe(48,CROUCH,amp=2.5))
make('CrouchWalk',gait(40,L=0.44,s=0.66,lift=0.09,hz=-0.33,bob=0.012,yaw=6,spine=28,head=-18,gun=((-0.10,-0.22,1.12),(30,0,28)),fx=0.14,hip_y=0.03))
# ---------- Hide (mise à couvert) ----------
HID=dict(hips=(0.02,0.06,-0.56),feet={'Left':(0.15,-0.06,ANK,0,12),'Right':(-0.13,0.10,0.11,-40,-12)},spine=(38,0,6),head=(22,-10,0),gun=((-0.05,-0.22,1.02),(-68,0,12)))
mid=dict(hips=(0.01,0.03,-0.28),feet={'Left':(0.14,-0.12,ANK,0,10),'Right':(-0.13,0.18,ANK+0.02,-25,-12)},spine=(22,0,3),head=(8,-5,0),gun=((-0.09,-0.20,1.08),(-10,0,20)))
make('Hide',[(1,IDLE),(9,mid),(17,HID)]+[(k+16,v) for k,v in breathe(40,HID,amp=3)][1:])
# ---------- Sleep ----------
SLEEP=dict(hips=(0,0,-0.80),hrot=(-90,0,0),legsfk={'Left':(12,22,25),'Right':(6,12,30)},spine=(0,0,0),head=(0,0,14),
           hands=(((-0.06,-0.16,1.06),(-0.5,0.0,1.2),None,None),((0.07,-0.16,1.02),(0.5,0.0,1.2),None,None)),gun=None)
make('Sleep',breathe(72,SLEEP,amp=1.5,hips_amp=0.0))
# ---------- Weapon Rest (fusil posé crosse au sol) ----------
REST_G=((-0.29,-0.06,0.02),(-88,0,0))
WR=dict(hips=(0.03,0,-0.02),hrot=(0,0,0),feet={'Left':(0.12,0.0,ANK,0,10),'Right':(-0.14,0.04,ANK,0,-10)},spine=(2,0,-2),head=(0,0,0),gun=REST_G,
        hands=(((-0.27,-0.08,0.70),(-0.6,0.3,0.9),(0,0,-1),(1,0,0)),None),armsfk={'Left':(50,4,0,12)},fing={'Right':0.9,'Left':0.25})
def wr_extra(kw,ph): kw['head']=(0,15*math.sin(2*math.pi*ph),0)
make('WeaponRest',breathe(60,WR,extra=wr_extra))
# ---------- Cinematic Aim / Fire ----------
AIMP=dict(hips=(-0.02,0.0,-0.03),hrot=(0,0,-28),feet=AIM_FEET,gun=AIM,spine=(8,-8,0),head=(8,30,-12))
make('CinematicAim',breathe(40,AIMP,amp=0.8,hips_amp=0.003))
REC=dict(AIMP);REC['gun']=((-0.13,-0.04,1.38),(-5,0,0),'world');REC['spine']=(5,-8,0);REC['head']=(5,30,-12)
make('CinematicFire',[(1,AIMP),(3,REC),(7,dict(AIMP)),(10,AIMP)])
# ---------- Hit Reaction ----------
HIT=dict(hips=(0,0.06,-0.03),feet={'Left':(0.12,0.0,ANK,0,8),'Right':(-0.12,0.10,ANK,0,-8)},gun=((-0.09,-0.10,1.18),(15,0,32)),spine=(-14,8,0),head=(-14,10,0))
HIT2=dict(hips=(0,0.12,-0.05),feet={'Left':(0.12,0.0,ANK,0,8),'Right':(-0.12,0.30,ANK,0,-10)},gun=LOWREADY,spine=(10,0,0),head=(5,0,0))
make('HitReaction',[(1,IDLE),(4,HIT),(12,HIT2),(26,IDLE)])
# ---------- Fall / GetUp ----------
KNEEL=dict(hips=(0,0.10,-0.52),feet={'Left':(0.13,0.12,0.12,-70,8),'Right':(-0.13,0.14,0.12,-70,-8)},spine=(18,0,0),head=(10,0,0),gun=((-0.10,-0.22,1.08),(40,0,30)))
FALLEN=dict(hips=(0,0.25,-0.80),hrot=(-90,0,8),legsfk={'Left':(20,35,20),'Right':(5,10,25)},spine=(0,-6,0),head=(0,25,10),
            armsfk={'Right':(20,-10,0,25),'Left':(35,-5,0,20)},hands=('fk','fk'),gun=((-0.42,0.25,0.11),(0,0,-85),'world'),fing={'Right':0.6,'Left':0.2})
SLUMP=dict(hips=(0,0.30,-0.62),hrot=(-55,0,5),legsfk={'Left':(80,110,-20),'Right':(70,100,-25)},spine=(-10,0,0),head=(-15,10,0),
           armsfk={'Right':(30,10,0,40),'Left':(40,5,0,30)},hands=('fk','fk'),gun=((-0.45,0.05,0.35),(40,30,70),'world'))
make('Fall',[(1,IDLE),(8,dict(hips=(0,0.04,-0.25),feet={'Left':(0.13,-0.02,ANK,0,8),'Right':(-0.13,0.05,ANK+0.01,-10,-8)},spine=(22,0,0),head=(10,0,0),gun=((-0.10,-0.18,1.10),(40,0,30)))),
              (16,KNEEL),(26,SLUMP),(36,FALLEN),(44,FALLEN)])
SIT=dict(hips=(0,0.22,-0.78),hrot=(-30,0,0),legsfk={'Left':(85,120,-30),'Right':(60,40,10)},spine=(25,0,0),head=(-5,0,0),
         hands=(((-0.20,-0.10,0.80),(-0.6,0.2,1.0),None,None),((0.22,0.20,0.85),(0.6,0.3,1.2),None,None)),gun=((-0.42,0.25,0.11),(0,0,-85),'world'))
KNEEL2=dict(KNEEL);KNEEL2['feet']={'Left':(0.14,-0.25,ANK,0,10),'Right':(-0.13,0.16,0.12,-70,-8)};KNEEL2['hips']=(0,0.05,-0.45)
make('GetUp',[(1,FALLEN),(14,SIT),(28,KNEEL),(38,KNEEL2),(50,dict(hips=(0,0.0,-0.12),feet=FEET_STAND,gun=LOWREADY,spine=(12,0,0))),(60,IDLE)])
# ---------- Turn Left / Right (pivot de 90°) ----------
def turn(sign,name):
    def ft(side,a,lift=0.0):
        x,y,z,p,yw=FEET_STAND[side];nx,ny=rotz((x,y),a);return (nx,ny,z+lift,p,yw+a)
    lead,trail=('Left','Right') if sign>0 else ('Right','Left')
    def K(h,al,at,ll=0,lt=0):
        f={lead:ft(lead,al,ll),trail:ft(trail,at,lt)};return dict(hips=(0,0,-0.02),hrot=(0,0,h),feet=f,gun=LOWREADY,spine=(4,-sign*8 if h<88*1 else 0,0),head=(0,sign*15 if abs(h)<60 else 0,0))
    s=sign
    make(name,[(1,IDLE),(6,K(s*25,s*40,0,0.12,0)),(11,K(s*55,s*90,s*10)),(17,K(s*78,s*90,s*60,0,0.12)),(24,K(s*90,s*90,s*90))])
turn(1,'TurnLeft');turn(-1,'TurnRight')
# ---------- Jump ----------
make('Jump',[(1,IDLE),(6,dict(hips=(0,0.02,-0.20),feet=FEET_STAND,gun=PORT,spine=(18,0,0))),
             (10,dict(hips=(0,0,0.03),feet={'Left':(0.12,0.04,0.13,-30,8),'Right':(-0.12,0.04,0.13,-30,-8)},gun=PORT,spine=(4,0,0))),
             (18,dict(hips=(0,0,0.38),feet={'Left':(0.12,0.10,0.62,-20,8),'Right':(-0.12,0.06,0.58,-15,-8)},gun=PORT,spine=(8,0,0))),
             (26,dict(hips=(0,0,0.05),feet={'Left':(0.12,0.0,0.16,10,8),'Right':(-0.12,0.02,0.15,10,-8)},gun=PORT,spine=(5,0,0))),
             (30,dict(hips=(0,0.03,-0.22),feet=FEET_STAND,gun=LOWREADY,spine=(18,0,0))),(40,IDLE)])
