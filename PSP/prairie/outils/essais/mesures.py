"""mesures.py CAPTURE REFERENCE : compare une capture prise du point de vue de l'image (cam 0 5.6 35 180 -11 36) et l'image de référence (1920 x 1080) : moyennes et contrastes par zone"""
import sys, numpy as np
from PIL import Image
Z = dict(ciel_haut=(900,10,1300,60), ciel_gauche=(700,60,900,120), ciel_droite=(1500,120,1880,190), colline=(60,110,260,150), colline_pied=(330,170,430,200), brume_g=(150,240,330,290), brume_c=(840,280,1000,330), foret=(1400,235,1500,280), falaise=(1300,320,1370,350),
         crete_c=(960,378,1200,408), crete_d=(1800,400,1910,440), milieu_g=(20,440,200,500), gauche=(20,560,110,700), avant_g=(40,720,330,900), bas_g=(0,950,200,1070), bas_c=(500,880,900,1060), centre_d=(1130,700,1300,850), brun=(1350,620,1560,760), touffe=(1060,650,1240,740))
r = np.asarray(Image.open(sys.argv[2]).convert('RGB')).astype(float)
c = Image.open(sys.argv[1]).convert('RGB'); h = c.size[0] * 9 / 16; dy = (c.size[1] - h) / 2; c = c.crop((0, int(round(dy)), c.size[0], int(round(dy + h)))).resize((1920, 1080), Image.BICUBIC); c = np.asarray(c).astype(float)
petit = lambda a: np.asarray(Image.fromarray(a.astype(np.uint8)).resize((960, 540), Image.BOX)).astype(float)
rp, cp = petit(r), petit(c)
for k, (x0, y0, x1, y1) in Z.items():
    a, b = r[y0:y1, x0:x1].mean((0, 1)), c[y0:y1, x0:x1].mean((0, 1)); sa, sb = (q[y0 // 2:y1 // 2, x0 // 2:x1 // 2].mean(-1).std() for q in (rp, cp))
    print('%-13s réf %3d %3d %3d ±%4.1f   jeu %3d %3d %3d ±%4.1f   écart %+4d %+4d %+4d' % (k, *a, sa, *b, sb, *(b - a)))
