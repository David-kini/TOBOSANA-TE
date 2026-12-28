#ifndef HE_MOTEUR_H
#define HE_MOTEUR_H
/* Partagé par he_*.c seulement : les noms de la prairie (prairie/src/prairie.h) et ce qu'ils désignent dans le jeu. Le code recopié n'a ainsi presque pas changé. */
#include "pr_moteur.h"
#include "heros.h"
#include "son.h"
float monde_sol(float x, float z);                     /* monde.h n'est pas inclus : il a lui aussi un type « Morceau » */
static inline V3 he_vent(float x, float z, float t) { V3 v = {.30f, 0, .14f}; return pr_active ? herbe_vent(x, z, t) : v; }
static inline u32 he_brume(float x, float z) { return pr_active ? decor_brume(x, z) : he_voile; }
static inline float he_plein_soleil(float x, float z) { return pr_active ? terrain_soleil(x, z) : 1; }
static inline int he_couper(V3 q, float r) { return pr_active ? herbe_couper(q, r) : 0; }
#define herbe_vent he_vent
#define decor_brume he_brume
#define terrain_soleil he_plein_soleil
#define herbe_couper he_couper
#define terrain_y monde_sol
#undef SOLEIL
#define SOLEIL he_soleil
#define MAX_ACTEURS 2
#define Arme HArme
#define armes he_armes
#define balles he_balles
#define reserves he_reserve
#define NB_ARMES NB_HA
#define arme_dessiner he_arme_dessiner
#define arme_icone he_arme_icone
#endif
