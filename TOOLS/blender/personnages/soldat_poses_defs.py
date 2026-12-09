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
IDLE=dict(hips=(0,0,-0.015),feet=FEET_STAND,gun=LOWREADY,spine=(4,0,0))
