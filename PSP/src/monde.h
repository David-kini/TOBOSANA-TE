#ifndef MONDE_H
#define MONDE_H
#include <psptypes.h>
#include "climat.h"
/* Carte MKW1 : sol en grille, morceaux de 32 m (sol + objets à couleurs de sommets, lumière cuite), collisions. */
typedef struct { u32 c; float x, y, z; } SommetC;   /* GU_COLOR_8888 | GU_VERTEX_32BITF */
typedef struct { float u, v; u32 c; float x, y, z; } SommetT;   /* GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_VERTEX_32BITF */
typedef struct { short u, v; u16 c; short x, y, z; } SommetC16;   /* GU_TEXTURE_16BIT | GU_COLOR_5650 | GU_VERTEX_16BIT : deux fois plus petit, position relative au centre du morceau */
typedef struct { short mat, lod; int n; SommetT *v; SommetC16 *c; float uv; } Groupe;   /* c : sommets compacts (alors v = 0), uv : échelle de leur texture */   /* lod : 0 toujours, 1 près seulement, 2 loin seulement (MKW3) */
typedef struct { float cx, cy, cz, r; int nsv, nsi, ng; SommetT *sv; u16 *si; Groupe *g; SommetT *fin; u16 part[4]; } Morceau;   /* fin : sol à 2 m, près de la caméra ; part (MKW4) : nombre d'index terre et herbe de près, puis de loin */
typedef struct { float cx, cz, hx, hz, c, s, h; } Boite;
typedef struct { float x, z, r; } Cercle;
typedef struct { u32 type; float x, z, a; } PointCarte;
enum { PT_DEPART = 0, PT_M23 = 1, PT_CIVIL = 2, PT_LIEU = 3 };

extern int monde_nb_points; extern PointCarte *monde_points;
extern float monde_demi;
extern int monde_stat_tris, monde_stat_appels, monde_stat_tex, monde_tex_vram, monde_tex_ram;
extern float monde_tan_h;   /* demi-taille de la zone jouable */

int monde_charger(const char *chemin);
void monde_liberer(void);   /* libère la carte (RAM + VRAM) avant d'en charger une autre */
float monde_sol(float x, float z); extern int monde_sans_sol;
/* dessine les morceaux visibles depuis la caméra (position, direction horizontale normalisée) */
float monde_detail(void);   /* 1 ; moins quand l'image est très chargée : les personnages passent plus tôt à leur version légère */
int monde_dessiner(float px, float pz, float dx, float dz, float vue);
void monde_dessiner_horizon(float px, float pz);
void monde_climat(const Climat *c);   /* teinte les palettes de la carte ; 0 = palettes d'origine */
/* déplace un cercle (x, z, rayon) hors des murs, véhicules, troncs et bords */
void monde_pousser(float *x, float *z, float r);
/* nombre de troncs à moins de r mètres : sert à savoir si l'on est dans la forêt */
int monde_troncs(float x, float z, float r);
/* vrai si rien ne bloque la vue de a à b (hauteurs absolues ya, yb) */
int monde_vue_libre(float ax, float ay, float az, float bx, float by, float bz);
/* point à l'abri derrière la boîte la plus proche (rayon), à l'opposé de (tx, tz) ; 0 si aucune */
int monde_tronc_proche(float x, float z, float r, float *ox, float *oz);
int monde_abri_tronc(float x, float z, float tx, float tz, float rayon, int graine, float *ox, float *oz);
int monde_abri(float x, float z, float tx, float tz, float rayon, float *ox, float *oz);
float monde_couvert(float x, float z, float r, float *nx, float *nz, float *tx, float *tz, float *bp, float *bm);
void monde_boite_ajouter(float cx, float cz, float hx, float hz, float a, float h);   /* obstacle temporaire de mission (44 au plus, abris compris) */
void monde_boite_retirer(void);     /* enlève la dernière boîte ajoutée */
void monde_boites_reset(void);   /* efface aussi les abris */
/* 24/12 : abris posés aux postes de combat (abris.c) ; a = direction de la face avant */
enum { AB_SACS, AB_MURET, AB_TRONC, AB_CAISSES, AB_MUNITIONS, NB_ABRIS };
void monde_abri_poser(int type, float x, float z, float a);
int monde_abri_pose(int i, float *x, float *z);   /* type de l'abri i, -1 après le dernier */
void monde_abris_dessiner(float px, float pz, float dx, float dz);
void monde_abris_ombres(float px, float pz);
int  monde_ruine_preparer(float cx, float cz);   /* v1.6 : retient la maison (boîte) qui contient ce point ; renvoie le nombre de sommets, 0 si rien */
void monde_ruine(float k);                       /* 0 = debout, 1 = tas de décombres */
void monde_ruine_reset(void);                    /* remet la maison debout */
void monde_plantes_ecarter(const float (*d)[3], int nd);   /* 28/12 : cache les plantes basses dans ces disques (x, z, rayon) le temps d'un plan filmé */
void monde_plantes_remettre(void);
void monde_feuilles_ecarter(const float (*s)[4], int ns);   /* 28/12 : cache les feuillages qui touchent ces sphères (x, y, z, rayon) : caméra par-dessus l'épaule ; monde_plantes_remettre() les remet */
float monde_plein(const float *a, const float *b);   /* part libre du segment a-b avant le premier triangle plein du décor (linteau, plafond, toit) */
int monde_pres_mur(float x, float z, float m);       /* mur ou maison à moins de m mètres */
/* 24/12 : maisons où l'on entre (maisons.c). Repère de la maison : porte sur la face +z ; xd = centre de la porte, xf et xf2 = fenêtres de façade et du fond. */
typedef struct { float cx, cz, c, s, hx, hz, h, y0, xd, xf, xf2; int habitee; } Maison;
int monde_maisons_ouvrir(int n_max, const float (*exclus)[2], int nb_ex);   /* une fois, juste après monde_charger */
int monde_nb_maisons(void); const Maison *monde_maison(int i);
int monde_maison_ici(float x, float z, float marge);
void monde_maison_porte(int i, float devant, float *x, float *z);
void monde_maison_point(int i, float u, float v, float *x, float *z);
int monde_maison_passage(float x, float z, float *tx, float *tz);
int monde_boite(int k, Boite *b);   /* copie la boîte k ; renvoie le nombre de boîtes */
/* ombres rondes sous les personnages : debut, une par personnage, fin */
void monde_ombres_debut(void);
void monde_ombre(float x, float z, float r, float force);
void monde_ombre_loin(int oui); void monde_ombre_corps(float x, float z, float dx, float dz);
void monde_ombre_perso(float x, float z, float hauteur, float pente, float k);   /* pente : longueur d'ombre par mètre de hauteur ; k : force (0 à 1) */
void monde_ombre_engin(float x, float z, float a, float demi_l, float demi_w, float hauteur, float k);
float monde_fondu(float d2, float debut, float fin);   /* 1 avant debut, 0 après fin (mètres) */
void monde_ombres_fin(void);
void monde_tex_oublier(void);   /* à appeler quand une autre texture a été chargée (titre, HUD) */
#endif
