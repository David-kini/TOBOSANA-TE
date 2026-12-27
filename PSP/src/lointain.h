#ifndef LOINTAIN_H
#define LOINTAIN_H
/* 27/12 : décor lointain sans collision d'une ville (panorama, faubourgs, lac), lu dans data/<ville>_loin.bin s'il existe (outils/ville/lointain.py) */
int  lointain_charger(const char *mkw);   /* « data/goma.mkw » -> data/goma_loin.bin ; 0 si la ville n'en a pas */
void lointain_liberer(void);
int  lointain_present(void);
void lointain_dessiner(float ex, float ey, float ez, float dx, float dz);   /* après le ciel, avant la carte */
extern int lointain_stat_tris;
#endif
