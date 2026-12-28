#ifndef PRAIRIE_H
#define PRAIRIE_H
/* 27/12, demande de dev : la bataille d'ouverture se passe sur la prairie au crépuscule. Rendu repris de prairie/src (programme à part, inchangé), adapté au jeu :
   tout se charge avec la mission 19 et se rend après, l'herbe tient en moins de mémoire, la caméra est celle du jeu.
   Repère : x = est, y = haut, z = sud (le nord, vers la vallée, est -z), comme les cartes. main.c n'utilise que les fonctions pr_*. */
#include <psptypes.h>
typedef struct { float x, y, z; } V3;
typedef struct { V3 pied, dir; float vitesse, ombre; int regard, qui; float couche; } Foulee;    /* un marcheur ; qui : numéro stable, 0 à PR_MARCHEURS - 1 ; couche : 1 = allongé de tout son long */
#define PR_MARCHEURS 64
int pr_charger(void);                                  /* data/prairie_*.bin et data/prairie_decor.bin ; 0 si tout est là (sinon rien ne reste en mémoire) */
void pr_liberer(void);
extern int pr_active;                                  /* la prairie est la carte en cours */
void pr_camera(float ex, float ey, float ez, float cx, float cy, float cz, float fov);      /* même caméra que dessiner_3d */
void pr_fond(float t);                                 /* ciel, lointains, sol, brume des pentes */
void pr_vallee(float t);                               /* nappes de brume et bois de la vallée : après les objets de la carte */
void pr_herbe(float dt, float t, const Foulee *l, int n);      /* l'herbe s'écarte, puis se dessine : après les personnages et les véhicules */
void pr_air(float dt, float t);                        /* poussière et étincelles */
void pr_image(int lueur);                              /* lueur du soir et bords assombris : avant le HUD */
u32 pr_brume(float dx, float dz);
float pr_bord(float x, float z), pr_soleil(float x, float z);      /* distance au bord du plateau (négative dedans) ; part de soleil reçue par le sol */
extern float pr_qualite; extern int pr_tris, pr_appels, pr_cartes;
#endif
