#ifndef PR_MOTEUR_H
#define PR_MOTEUR_H
/* Partagé par pr_*.c seulement (repris de prairie/src/prairie.h) ; les noms courants sont préfixés pour ne pas heurter ceux du jeu. */
#include <stdio.h>
#include <pspgu.h>
#include <pspgum.h>
#include "gu_base.h"
#include "prairie.h"
#define cam pr_cam
#define SOLEIL pr_dir_soleil
#define alea pr_alea
#define borner pr_borner
#define adoucir pr_adoucir
#define meler pr_meler
#define dessin pr_dessin
#define tex_lire pr_tex_lire
#define tex_mettre pr_tex_mettre
#define tex_rendre pr_tex_rendre
#define stat_tris pr_tris
#define stat_appels pr_appels
#define herbe_qualite pr_qualite
#define herbe_cartes pr_cartes

#define PI 3.14159265f
#define ABGR(a, b, g, r) (((u32)(a) << 24) | ((u32)(b) << 16) | ((u32)(g) << 8) | (u32)(r))
typedef struct { u16 l, h, niv, fmt; u32 *clut; void *px[8]; u8 vram[8]; } Tex;     /* fmt 0 : 256 couleurs, 1 : 8888 */
int tex_lire(FILE *f, Tex *t, int vram);              /* vram : 1 = en mémoire vidéo s'il reste de la place */
void tex_rendre(Tex *t);
void tex_mettre(const Tex *t, int fonction, int bord_u, int bord_v, float biais);
typedef struct { V3 pos, av, dr, ht; float cap, tang, fov, th, tv; } Camera;       /* th, tv : tangentes des demi-angles */
extern Camera cam;
#define PLAN_LOIN 900.0f
int cam_voit(float x, float y, float z, float r);      /* une sphère touche-t-elle l'image ? */
float pr_atan2(float y, float x);
float alea(void);                                      /* 0..1 */
float borner(float x, float a, float b);
float adoucir(float x);                                /* 0..1 -> courbe en S */
u32 meler(u32 a, u32 b, float k);                      /* mélange de deux couleurs, k = 0..1 */
void dessin(int prim, int type, int nb, const void *index, const void *sommets);   /* sceGumDrawArray + statistiques */

int decor_charger(const char *chemin); void decor_rendre(void);
void decor_fond(float t); void decor_vallee(float t);
void decor_arbres(int lisiere);                        /* 0 : bois dans la brume, 1 : lisière au pied du plateau */
u32 decor_brume(float dx, float dz);                   /* couleur de la brume dans une direction */
int terrain_charger(const char *chemin); void terrain_rendre(void);
float terrain_y(float x, float z), terrain_bord(float x, float z), terrain_soleil(float x, float z);
void terrain_dessiner(void); void terrain_voile(void);
int herbe_charger(const char *chemin); void herbe_rendre(void);
void herbe_maj(float dt, const Foulee *l, int n); void herbe_dessiner(float t); int herbe_couper(V3 q, float rayon); V3 herbe_vent(float x, float z, float t);
int effets_charger(const char *chemin); void effets_rendre(void);
void effets_maj(float dt, float t); void effets_vallee(float t); void effets_dessiner(float t); void effets_image(int lueur);
extern const V3 SOLEIL;                                /* vers le soleil */
#endif
