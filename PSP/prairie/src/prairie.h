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
typedef struct { V3 pied, dir; float vitesse, ombre; int regard, qui; float couche; } Foulee;    /* un marcheur ; regard : l'herbe se couche aussi entre la caméra et lui ; couche : 1 = allongé de tout son long */
void herbe_maj(float dt, const Foulee *l, int n);      /* herbe écartée par les personnages, ombres portées */
void herbe_dessiner(float t);
int herbe_couper(V3 q, float rayon);                   /* une lame passe là : l'herbe reste coupée à cette hauteur */
extern int herbe_cartes, herbe_tris_refaits, herbe_suivies, herbe_reprises; extern float herbe_qualite;
V3 herbe_vent(float x, float z, float t);

/* ---- persos.c : dix personnages, un seul squelette et les mêmes gestes ---- */
#define NB_OS 20
#define MAX_ACTEURS 16
enum { G_CALME, G_SURVEILLE, G_MARCHE, G_COURSE, G_ACCROUPI, G_ACC_MARCHE, G_VISE, G_VISE_MARCHE, G_GENOU, G_COUCHE, G_RAMPE, G_SE_COUCHER, G_SE_LEVER, NB_GESTES };
enum { F_LONG, F_COURT, F_MACHETTE, F_COUTEAU, NB_FAMILLES };      /* familles d'armes : à chacune ses gestes ; pour une lame, « vise » est la garde */
#define NB_COUPS 3                                     /* de droite, de gauche, de haut (couteau : estoc, taille, estoc remontant) */
typedef struct {
	int perso; V3 pos; float cap, vitesse;
	int geste; float temps, melange, fondu, ecart[NB_OS][4]; V3 ecart_t;      /* geste en cours et reste du geste d'avant */
	float ampleur, tete_cap, tete_tang, visee, torsion, penche, sol, studio;   /* visee, torsion : le buste vise plus haut, à côté du sens des jambes ; studio : éclairage plus clair (écran de choix), 0..1 */
	int mini;                                              /* finesse la plus grande permise (0 de près, 1, 2) */
	int famille, arme, suivante; float change, range, lieu, epaule, tient; int vide;      /* arme en main, arme demandée ; range : main partie la ranger, lieu : 0 hanche, 1 dos ; epaule : crosse épaulée ; tient : main gauche sur l'arme */
	float recul, recul_v, recul_an, recul_av, glisse, glisse_t, eclair; int main_g;                /* recul (ressorts), pompe, lueur du coup de feu, forme de la main gauche */
	float recharge_t, recharge, ceinture, penche_arme; int chargeur_main;                          /* recharge_t : 0 = non, sinon temps écoulé */
	int coup; float coup_t, coup_k, coup_jambes, couche, pente_av, pente_cote; } Acteur;            /* coup de lame en cours (-1 : aucun) ; couche : allongé, le corps suit la pente */
int persos_charger(const char *chemin);
extern int nb_persos, persos_finesse, persos_vus;
const char *perso_nom(int i); const char *perso_groupe(int i);
float geste_duree(int g);
void acteur_geste(Acteur *a, int g); void acteur_changer(Acteur *a, int famille, int g, float debut);
int acteur_fini(const Acteur *a); void acteur_frapper(Acteur *a, int n); float coup_duree(int famille, int n);
V3 acteur_monde(const Acteur *a, V3 p); void acteur_arme(const Acteur *a, const V3 *l, V3 *r, int n);      /* points du corps, points de l'arme, dans la prairie */
int acteur_animer(Acteur *a, float dt);
void acteur_regarder(Acteur *a, float dt, int oui, V3 p);
V3 acteur_os(const Acteur *a, int os);
void acteurs_preparer(Acteur *const *l, int n);        /* une fois par image, caméra réglée, avant les deux suivantes */
void acteurs_ombres(int clairiere); void acteurs_dessiner(void);      /* clairiere : ombres courtes posées sur l'herbe rase (écran de choix) */

/* ---- armes.c : quinze armes, chacune à sa famille ; prise, recul, recharge et changement ---- */
enum { A_MACHETTE, A_PANGA, A_SERPE, A_COMBAT, A_M9, A_BOUCHER, A_AK, A_M4, A_G3, A_PKP, A_SVD, A_VSS, A_POMPE, A_SCORPION, A_PISTOLET, NB_ARMES };
typedef struct {
	int famille; float main_g[12], visee[2]; V3 bout, fil, milieu, prise_ch;      /* main gauche ; avance et hauteur pour viser ; bouche du canon ou pointe ; base du fil ; douilles ou milieu du fil ; chargeur */
	const char *nom, *calibre; int chargeur, tir;                                /* tir : 0 coup par coup, 1 rafale, 2 à pompe */
	float cadence, recul, monte, ecart, flamme, fumee, impact, recharge; int son; float volume; int douille;      /* coups par seconde ; dispersion en radians ; douille : 0 aucune, 1 courte, 2 longue, 3 cartouche */
} Arme;
extern Arme armes[NB_ARMES]; extern int balles[NB_ARMES];
int armes_charger(const char *chemin, const char *icones);
void arme_dessiner(int arme, int finesse, const float *W, float glisse, const float *chargeur, int peinte);      /* W, chargeur : places (3x4) dans le repère du corps */
void arme_icone(int arme, float x, float y, float l, u32 couleur);
void acteur_prendre(Acteur *a, int arme, int tout_de_suite);
int acteur_recharger(Acteur *a);
void acteur_armes_maj(Acteur *a, float dt);

/* ---- tirs.c : éclairs, traçantes, douilles, impacts, herbe coupée, sillage des lames ---- */
int tirs_charger(const char *chemin);
void tir_feu(Acteur *a, V3 cible, int joueur);         /* un coup part de l'arme de ce personnage */
void tir_douille(const Acteur *a);
void tir_lame(const Acteur *a);                        /* à chaque image d'un coup de lame : sillage, brins coupés */
float tirs_rayon(V3 p, V3 d);                          /* distance où une droite touche le sol, 300 m au plus */
void tirs_maj(float dt, float t); void tirs_dessiner(void);
extern float tirs_secousse;                            /* la caméra tremble un peu, 0..1 */
/* la liste des sons est celle du jeu ; les places qui ne servent pas ici reçoivent les bruits propres à la prairie (outils/sons.py) */
enum { SONP_M4 = 7, SONP_G3, SONP_PKP, SONP_POMPE, SONP_CHANGER, SONP_COUPE, SONP_CHARGEUR_OTE, SONP_CHARGEUR_MIS, SONP_CULASSE };

/* ---- joueur.c : le personnage que l'on fait marcher, et la caméra ---- */
extern Acteur acteurs[MAX_ACTEURS]; extern int moi;       /* un acteur par personnage ; moi = celui du joueur */
void joueur_poser(float x, float z, float cap);
void joueur_changer(int perso);                        /* un autre personnage prend la suite, au même endroit */
void joueur_maj(float dt, u32 touches, u32 nouvelles, float ax, float ay);
extern V3 joueur_pos; extern float joueur_cap, joueur_vitesse;
extern int joueur_vue;                                 /* 0 épaule, 1 recul, 2 vue haute (comme l'image), 3 tout près */
void joueur_camera(float dt, V3 *pos, float *cap, float *tang, float *fov);
extern float vue_cap, vue_tang;
extern int joueur_arme, joueur_geste;                  /* Triangle : 0 arme baissée, 1 en joue (lame : en garde) ; geste imposé par un essai (-1 : aucun) */
extern int joueur_posture; int joueur_vise(void);      /* 0 debout, 1 accroupi, 2 couché */
void joueur_prendre(int arme); extern float joueur_arme_vue;      /* nom de l'arme affiché après un changement, secondes restantes */

/* ---- groupe.c : les autres personnages vivent dans la prairie ---- */
extern int groupe_present;                             /* 0 : prairie vide, seulement le personnage choisi */
extern int groupe_arme[MAX_ACTEURS]; void groupe_armer(void);      /* l'arme de chacun ; armer : après l'écran de choix */
void groupe_placer(void);                              /* chacun à son poste */
void groupe_echanger(int a, int b);                    /* le personnage quitté reprend le poste de l'autre */
void groupe_maj(float dt, float t);
int groupe_liste(Acteur **l);                          /* tous les personnages à dessiner, celui du joueur en premier */
void groupe_pousser(float *x, float *z);               /* personne ne se traverse */

/* ---- choix.c : l'écran « Qui marche dans la prairie ? » ---- */
int choix_charger(const char *chemin); void choix_ouvrir(int premier);                        /* premier : au lancement (Rond ne referme pas) */
int choix_maj(float dt, float t, u32 touches, u32 nouvelles, float ax);      /* -1 : en cours, -2 : refermé, sinon le personnage choisi */
void choix_camera(V3 *pos, float *cap, float *tang, float *fov);
int choix_liste(Acteur **l);
void choix_ecran(float t); void ombre_douce(int x0, int x1, int milieu, int haut, float force);

/* ---- effets.c : étincelles, poussière, lueur, vignette ---- */
int effets_charger(const char *chemin);
void effets_maj(float dt, float t);
void effets_vallee(float t);                           /* bancs de brume de la vallée (avant l'herbe) */
void effets_dessiner(float t);
void effets_image(int lueur);                          /* passes plein écran */

const Tex *effets_tex(int k);                          /* 0 halo, 1 fumée, 2 lueur douce */

/* ---- choix_arme.c : le menu des armes (Haut maintenu, ou menu pause) ---- */
extern int menu_armes; void menu_armes_ouvrir(int ici); int menu_armes_maj(float dt, u32 nouvelles); void menu_armes_ecran(void);      /* maj : -1 en cours, -2 refermé, sinon l'arme choisie */

extern const V3 SOLEIL;                                /* vers le soleil */
#endif
