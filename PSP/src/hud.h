#ifndef HUD_H
#define HUD_H
#include <psptypes.h>
/* Écran 2D : texte lissé (polices Barlow / Oswald, outils/police_hud.py), rectangles, dégradés, disques. */
void hud_init(void);
void hud_debut(void);            /* passe en 2D (à appeler après la 3D) */
void hud_rect(int x, int y, int w, int h, u32 c);
/* rectangle en dégradé vertical (haut -> bas) */
void hud_degrade(int x, int y, int w, int h, u32 haut, u32 bas);
/* disque plein (n côtés) et anneau */
void hud_disque(float x, float y, float r, u32 centre, u32 bord);
void hud_anneau(float x, float y, float r0, float r1, u32 c);
/* texte UTF-8 (accents français), ombre portée ; echelle 1 = petite police, 2 = grande, >2 = grande agrandie ;
   align : 0 gauche, 1 centre, 2 droite */
void hud_texte(int x, int y, const char *t, int echelle, u32 c, int align);
int hud_largeur(const char *t, int echelle);
#endif
