#ifndef HEROS_H
#define HEROS_H
/* 28/12, demande de dev : « Tu prends ce qui est dans la prairie, tu mets cela dans MAKILA. » Patrick marche, s'accroupit, se couche, change d'arme, recharge et tire comme dans la prairie d'essai (PSP/prairie, inchangée).
   he_persos.c, he_armes.c et he_tirs.c sont les fichiers persos.c, armes.c et tirs.c de prairie/src, reliés aux cartes du jeu par he_moteur.h ; heros.c (inclus dans main.c) est joueur.c, relié aux ennemis, aux munitions et aux scènes.
   Données : data/heros*.bin (outils/heros/exporter_heros.py). Si elles manquent, le jeu garde l'ancien Patrick et ses anciennes vues. */
#include <psptypes.h>
#include "prairie.h"

/* ---- he_persos.c : le squelette, les gestes, le dessin ---- */
#define NB_OS 20
enum { G_CALME, G_SURVEILLE, G_MARCHE, G_COURSE, G_ACCROUPI, G_ACC_MARCHE, G_VISE, G_VISE_MARCHE, G_GENOU, G_COUCHE, G_RAMPE, G_SE_COUCHER, G_SE_LEVER, G_MORT, NB_GESTES };
enum { F_LONG, F_COURT, F_MACHETTE, NB_FAMILLES };      /* familles d'armes : à chacune ses gestes ; pour une lame, « vise » est la garde */
#define NB_COUPS 3                                     /* de droite, de gauche, de haut */
typedef struct {
	int perso; V3 pos; float cap, vitesse;
	int geste; float temps, melange, fondu, ecart[NB_OS][4]; V3 ecart_t;      /* geste en cours et reste du geste d'avant */
	float ampleur, tete_cap, tete_tang, visee, torsion, penche, sol, studio;   /* visee, torsion : le buste vise plus haut, à côté du sens des jambes */
	int mini;                                              /* finesse la plus grande permise (0 de près, 1, 2) */
	int famille, arme, suivante; float change, range, lieu, epaule, tient; int vide;      /* arme en main, arme demandée ; range : main partie la ranger, lieu : 0 hanche, 1 dos ; epaule : crosse épaulée ; tient : main gauche sur l'arme */
	float recul, recul_v, recul_an, recul_av, glisse, glisse_t, eclair; int main_g;                /* recul (ressorts), pompe, lueur du coup de feu, forme de la main gauche */
	float recharge_t, recharge, ceinture, penche_arme; int chargeur_main;                          /* recharge_t : 0 = non, sinon temps écoulé */
	int coup; float coup_t, coup_k, coup_jambes, couche, pente_av, pente_cote; } Acteur;            /* coup de lame en cours (-1 : aucun) ; couche : allongé, le corps suit la pente */
int persos_charger(const char *chemin);                /* une première fois : squelette, gestes et habit ; ensuite (fichier sans geste) : un autre habit à la place */
float geste_duree(int g);
void acteur_geste(Acteur *a, int g); void acteur_changer(Acteur *a, int famille, int g, float debut);
int acteur_fini(const Acteur *a); void acteur_frapper(Acteur *a, int n); float coup_duree(int famille, int n);
V3 acteur_monde(const Acteur *a, V3 p); void acteur_arme(const Acteur *a, const V3 *l, V3 *r, int n);      /* points du corps, points de l'arme, sur la carte */
int acteur_animer(Acteur *a, float dt);
void acteur_regarder(Acteur *a, float dt, int oui, V3 p);
V3 acteur_os(const Acteur *a, int os);
void acteurs_preparer(Acteur *const *l, int n);        /* une fois par image, caméra réglée (pr_camera), avant les deux suivantes */
void acteurs_ombres(void); void acteurs_dessiner(void);      /* les lumières et la brume sont celles du jeu, réglées par l'appelant */

/* ---- he_armes.c : les armes de MAKILA tenues comme dans la prairie ---- */
enum { HA_MACHETTE, HA_AK, HA_SVD, HA_VSS, HA_POMPE, HA_SCORPION, HA_PISTOLET, HA_GRENADE, HA_BOMBE, NB_HA };
typedef struct {
	int famille; float main_g[12], visee[2]; V3 bout, fil, milieu, prise_ch;      /* main gauche ; avance et hauteur pour viser ; bouche du canon ou pointe ; base du fil ; douilles ou milieu du fil ; chargeur */
	const char *nom, *calibre; int chargeur, tir;                                /* tir : 0 coup par coup, 1 rafale, 2 à pompe */
	float cadence, recul, monte, ecart, flamme, fumee, impact, recharge; int son; float volume; int douille;      /* coups par seconde ; dispersion en radians ; douille : 0 aucune, 1 courte, 2 longue, 3 cartouche */
	int icone; } HArme;                                  /* icone : case dans la planche des silhouettes */
extern int he_detonateur;      /* 1 : la bombe est posée, il n'a plus que le détonateur en main */
extern HArme he_armes[NB_HA]; extern int he_balles[NB_HA], he_reserve[NB_HA];      /* chargeur et munitions : recopiés du jeu avant chaque image, rendus après */
int he_armes_charger(const char *chemin, const char *icones);
void he_arme_dessiner(int arme, int finesse, const float *W, float glisse, const float *chargeur, int peinte);
void he_arme_icone(int arme, float x, float y, float l, u32 couleur);
void acteur_prendre(Acteur *a, int arme, int tout_de_suite);
int acteur_recharger(Acteur *a);
void acteur_armes_maj(Acteur *a, float dt);

/* ---- he_tirs.c : éclairs, traçantes, douilles, impacts, herbe coupée, sillage des lames ---- */
int tirs_charger(const char *chemin, const char *effets);
void tir_feu(Acteur *a, V3 fin, int sol);              /* un coup part de l'arme de ce personnage et finit là (sol : poussière et mottes ; sinon le jeu montre lui-même ce qui est touché) */
V3 tir_bouche(const Acteur *a, V3 *canon);             /* bouche du canon et sens du tir */
void tir_douille(const Acteur *a);
int tir_lame(const Acteur *a);                         /* à chaque image d'un coup de lame : sillage, brins coupés ; rend 1 au moment où la lame arrive */
float tirs_rayon(V3 p, V3 d);                          /* distance où une droite touche le sol, 300 m au plus */
void tirs_vider(void);
void tirs_maj(float dt, float t); void tirs_dessiner(void);
extern float tirs_secousse;                            /* la caméra tremble un peu, 0..1 */

/* ---- la lumière de la carte, donnée par heros.c ---- */
extern V3 he_soleil; extern float he_ombre_x, he_ombre_z; extern u32 he_voile;      /* vers le soleil ; ombre d'un mètre de haut ; couleur de la brume */
#endif
