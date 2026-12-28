/* 28/12, demande de dev : douze techniques de rendu réaliste, « dans les zones où il le faut ». Ce que la PSP ne calcule pas est imité (voir RAPPORT_EFFETS_REALISTES.md).
   Rien ici ne touche aux collisions, aux missions ni aux fichiers des cartes. Sur la prairie, pr_effets.c garde ses propres effets. */
#ifndef REALISME_H
#define REALISME_H
#include <psptypes.h>
extern int rl_actif;                        /* essais : 0 = tout couper, pour comparer */
/* au chargement d'une carte (aucun coût ensuite) */
void rl_reserver(void);                     /* tampons d'image, avant les textures de la carte */
void rl_oublier(void);
void rl_relief(u8 *px, int l, int h, const u32 *clut, int force);   /* bosses et creux éclairés, peints dans la texture (normal mapping cuit) */
u32 rl_bruit_sol(u32 c, float x, float z);  /* taches larges et irrégulières du sol (bruit procédural) */
/* en jeu */
int  rl_soleil(float *d);                   /* direction du soleil ; renvoie 1 si le soleil éclaire franchement */
int  rl_reflet_debut(int saisir);           /* saisit l'image déjà dessinée et prépare la texture du reflet ; 0 = pas de reflet */
void rl_reflet_carte(float px, float py, float pz, float s);   /* reflet projeté sur une surface de la carte (sommets * s + p) */
void rl_reflet_fin(void);
void rl_lac(float t, float niveau, float bord_z, float clair);
void rl_riviere(float t, float ex, float (*centre)(float), float demi);
void rl_image(void);                        /* rayons, halo, courbe de cinéma, avant le HUD */
#endif
