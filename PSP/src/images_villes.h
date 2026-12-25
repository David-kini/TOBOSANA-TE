#ifndef IMAGES_VILLES_H
#define IMAGES_VILLES_H
#include <psptypes.h>
/* Images de l'écran « Choisir la ville » : une grande et une vignette par ville, dans l'ordre de villes_en_ligne.h. */
int images_villes_ouvrir(int n);        /* 1 si les images sont là (sans effet si déjà ouvert) */
void images_villes_fermer(void);        /* à appeler une image après le dernier dessin */
int images_villes_avancer(int i);       /* déplie au plus une grande image, celle de la ville i d'abord ; 0 quand tout est prêt */
int images_villes_prete(int i);
void images_villes_grande(int i, float zoom, int alpha);
/* parallélogrammes : pente = décalage du haut vers la droite ; c teinte l'image (0xffffffff = telle quelle) */
void images_villes_vignette(int i, float x, float y, float l, float h, float pente, u32 c);
void images_villes_penche(float x, float y, float l, float h, float pente, u32 c);
#endif
