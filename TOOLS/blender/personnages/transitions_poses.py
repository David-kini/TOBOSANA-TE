ANK=0.085
GUN_K=((-0.10,-0.02,0.74),(22,0,25),'world')
# 1) pose un genou au sol (le gauche reste devant)
K1=dict(hips=(0,0.12,-0.45),feet={'Left':(0.14,-0.22,ANK,0,10),'Right':(-0.13,0.32,0.12,-70,-8)},spine=(15,0,0),head=(5,0,0),gun=GUN_K)
# 2) deux genoux au sol, buste penché, main gauche qui va vers le sol
K2=dict(hips=(0,0.20,-0.55),hrot=(50,0,0),feet={'Left':(0.14,0.40,0.12,-75,8),'Right':(-0.13,0.40,0.12,-75,-8)},spine=(15,0,0),head=(-20,0,0),
        gun=((-0.10,-0.12,0.52),(8,0,20),'world'),hands=('gun',((0.16,-0.38,0.03),(0.7,0.1,0.6),None,None,'w')))
# 3) appui sur la main gauche, le corps descend, les jambes partent en arrière
K3=dict(hips=(0,0.10,-0.74),hrot=(70,0,0),feet={'Left':(0.20,0.80,0.11,-60,8),'Right':(-0.24,0.76,0.11,-60,-8)},spine=(-10,0,0),head=(-35,0,0),
        gun=((0.0,-0.12,0.30),(0,0,0),'world'),hands=('gun',((0.14,-0.52,0.04),(0.7,-0.2,0.5),None,None,'w')))
make2('StandToProne',[(1,IDLE_S),(12,K1),(21,K2),(30,K3),(40,PRONE_S)])
# Se relever : pousser sur les bras, ramener les genoux, un genou, debout
R1=dict(K3);R1['hips']=(0,0.10,-0.62);R1['hrot']=(62,0,0)
R2=dict(K2);R2['hips']=(0,0.22,-0.48)
R3=dict(K1);R3['spine']=(22,0,0)
R4=dict(hips=(0,0.04,-0.14),feet={'Left':(0.14,-0.10,ANK,0,10),'Right':(-0.13,0.12,ANK,-10,-8)},spine=(12,0,0),gun=((-0.11,-0.16,1.12),(35,0,30)))
make2('ProneToStand',[(1,PRONE_S),(11,R1),(22,R2),(32,R3),(42,R4),(52,IDLE_S)])
