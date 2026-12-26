#ifndef HUD_H
#define HUD_H
#include <psptypes.h>
/* Écran 2D : texte lissé (polices Barlow / Oswald, outils/police_hud.py), rectangles, dégradés, disques. */
extern int hud_appels;   /* primitives 2D du HUD dans l'image courante */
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
#ifdef PORTABLE
void hud_texte_brut(int x, int y, const char *t, int echelle, u32 c, int align);   /* sans réécrire les noms de boutons */
#endif
/* image du jeu (data/logo.bin, outils/logo_psp.py) : 512 x 256, 256 couleurs, en mémoire principale. 0 si chargée. */
int hud_logo_charger(const char *chemin);
/* l'affiche en (x, y, w, h) avec l'opacité a (0-255) ; les caches de texture du décor et des personnages doivent ensuite être oubliés */
void hud_logo(int x, int y, int w, int h, int a);
/* v1.3 : deux images (0 = affiche du titre, 1 = photo d'ambiance des menus, data/menu_fond.bin) */
int hud_image_charger(int slot, const char *chemin);
void hud_image(int slot, int x, int y, int w, int h, int a);
/* vignette 128 x 64, 256 couleurs (fichier « VIGN » du menu de téléchargement) : une seule en mémoire ; 0 si chargée */
int hud_vignette_charger(const char *chemin);
void hud_vignette(int x, int y, int w, int h);
#endif
