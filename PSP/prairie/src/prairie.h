#ifndef PRAIRIE_H
#define PRAIRIE_H
/* La prairie au crépuscule. Repère : x = est, y = haut, z = sud (le nord, vers la vallée, est -z).
   Un cap de a radians regarde vers (sin a, cos a) dans le plan (x, z), comme dans le jeu. */
#include <stdio.h>
#include <psptypes.h>
#include <pspgu.h>
#include <pspgum.h>
#include "gu_base.h"

#define PI 3.14159265f
#define ABGR(a, b, g, r) (((u32)(a) << 24) | ((u32)(b) << 16) | ((u32)(g) << 8) | (u32)(r))
typedef struct { float x, y, z; } V3;

/* ---- base.c : textures, caméra, petits calculs ---- */
typedef struct { u16 l, h, niv, fmt; u32 *clut; void *px[8]; int vram; } Tex;     /* fmt 0 : 256 couleurs, 1 : 8888 */
int tex_lire(FILE *f, Tex *t, int vram);              /* vram : 1 = en mémoire vidéo s'il reste de la place */
void tex_mettre(const Tex *t, int fonction, int bord_u, int bord_v, float biais);
typedef struct { V3 pos, av, dr, ht; float cap, tang, fov, th, tv; } Camera;       /* th, tv : tangentes des demi-angles */
extern Camera cam;
#define PLAN_PRES 0.8f
#define PLAN_LOIN 900.0f
void cam_regler(V3 pos, float cap, float tang, float fov);
void cam_matrices(void);
int cam_voit(float x, float y, float z, float r);      /* une sphère touche-t-elle l'image ? */
float alea(void);                                      /* 0..1 */
float borner(float x, float a, float b);
float adoucir(float x);                                /* 0..1 -> courbe en S */
float vers_angle(float a, float but, float pas);       /* tourne a vers but par le plus court */
u32 meler(u32 a, u32 b, float k);                      /* mélange de deux couleurs, k = 0..1 */
extern int stat_tris, stat_appels;
extern unsigned image_tampon;                          /* adresse (mémoire vidéo) de l'image en cours de dessin */
void image_debut(u32 couleur); void image_fin(void);
void dessin(int prim, int type, int nb, const void *index, const void *sommets);   /* sceGumDrawArray + statistiques */

/* ---- decor.c : ciel, lointains, brume ---- */
int decor_charger(const char *chemin);
void decor_fond(float t);                              /* ciel et lointains (sans profondeur) */
void decor_vallee(float t);                            /* nappes de brume de la vallée */
void decor_arbres(int lisiere);                        /* 0 : bois dans la brume, 1 : lisière au pied du plateau */
u32 decor_brume(float dx, float dz);                   /* couleur de la brume dans une direction */

/* ---- terrain.c ---- */
int terrain_charger(const char *chemin);
float terrain_y(float x, float z);
float terrain_bord(float x, float z);                  /* distance au bord du plateau, négative à l'intérieur */
float terrain_soleil(float x, float z);                /* 0 = à l'ombre d'une bosse, 1 = en plein soleil couchant */
void terrain_dessiner(void);
void terrain_voile(void);                              /* brume qui monte le long des pentes */

/* ---- herbe.c ---- */
int herbe_charger(const char *chemin);
void herbe_maj(float dt, float t, V3 pied, V3 dir, float vitesse);   /* herbe écartée par Patrick, ombre portée */
void herbe_dessiner(float t);
extern int herbe_cartes, herbe_tris_refaits; extern float herbe_qualite;
V3 herbe_vent(float x, float z, float t);

/* ---- joueur.c : Patrick et la caméra ---- */
int joueur_charger(void);
void joueur_poser(float x, float z, float cap);
void joueur_geste_essai(const char *nom);
void joueur_maj(float dt, u32 touches, u32 nouvelles, float ax, float ay);
void joueur_dessiner(void);
extern V3 joueur_pos; extern float joueur_cap, joueur_vitesse;
extern int joueur_vue;                                 /* 0 épaule, 1 recul, 2 vue haute (comme l'image) */
void joueur_camera(float dt, V3 *pos, float *cap, float *tang, float *fov);
extern float vue_cap, vue_tang;
extern int joueur_arme;                                /* Carré : 0 arme baissée, 1 arme levée */

/* ---- effets.c : étincelles, poussière, lueur, vignette ---- */
int effets_charger(const char *chemin);
void effets_maj(float dt, float t);
void effets_vallee(float t);                           /* bancs de brume de la vallée (avant l'herbe) */
void effets_dessiner(float t);
void effets_image(int lueur);                          /* passes plein écran */

extern const V3 SOLEIL;                                /* vers le soleil */
#endif
