#ifndef HUD_H
#define HUD_H
#include <psptypes.h>
/* Écran 2D : texte (police 8x8 du domaine public, seule petite texture du jeu), rectangles, croix. */
void hud_init(void);
void hud_debut(void);            /* passe en 2D (à appeler après la 3D) */
void hud_rect(int x, int y, int w, int h, u32 c);
/* texte UTF-8 (accents français), échelle entière, ombre portée ; align : 0 gauche, 1 centre, 2 droite */
void hud_texte(int x, int y, const char *t, int echelle, u32 c, int align);
int hud_largeur(const char *t, int echelle);
#endif
