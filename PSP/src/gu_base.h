#ifndef GU_BASE_H
#define GU_BASE_H
#ifdef PORTABLE   /* navigateur, Android : PORTABLE/ */
#include "portable.h"
#endif
#define BUF_WIDTH 512
#define SCR_WIDTH 480
#define SCR_HEIGHT 272
void gu_demarrer(void);
void gu_debut_image(unsigned int ciel);
void gu_fin_image(void);
void *gu_vram_texture(unsigned int taille);
unsigned int gu_vram_libre(void); extern unsigned int gu_tampon;
void gu_vram_reset(void);
void gu_swizzle8(unsigned char *out, const unsigned char *in, unsigned int largeur, unsigned int hauteur);
extern unsigned int __attribute__((aligned(16))) gu_liste[262144];
#endif
