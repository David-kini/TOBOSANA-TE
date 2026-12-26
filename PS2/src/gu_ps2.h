#ifndef GU_PS2_H
#define GU_PS2_H
#include <tamtypes.h>
/* Moteur graphique de la version PS2 : ce que l'interface sceGu du jeu PSP demande est envoyé au VU1 (sommets) et au GS (pixels). */
enum { PROG_DECOR, PROG_DECOR8, PROG_DYN, PROG_PEAU2, PROG_PEAU4, NB_PROG };
#define LOT_DECOR 76    /* sommets par lot, multiple de 4 (microprogrammes déroulés par 4) */
#define LOT_PEAU2 56
#define LOT_PEAU4 52
/* paquets VIF déjà prêts en mémoire (outils/convertir.cpp) : lus directement par le contrôleur DMA */
void gu_decor(int prog, const void *paquet, int qwc, const float centre[3], float echelle, float eu, float ev, float densite, int prim_bandes);
void gu_peau(int prog, const void *paquet, int qwc, int nb_os, const float (*os)[12], float echelle, float euv, float densite);
void gu_bandes(const void *sommets, const unsigned char *cache, int n, float densite);   /* bande unique : sommets (u, v, couleur, x, y, z) ; cache = 1 : pas de triangle qui finit ici */
void gu_attendre(void);              /* le dessin en cours est fini : on peut libérer ou modifier cartes et textures */
extern int gu_format_large;          /* 1 : téléviseur 16/9 */
extern float gu_ky;                  /* hauteur d'image vue, par rapport à la PSP (0,75 en 4/3) */
extern int gu_stat_chaine, gu_stat_envois, gu_stat_dessins; extern unsigned int gu_stat_cpu, gu_stat_gpu;
extern int gu_pal;
extern unsigned int gu_chrono_us[6]; void gu_chrono(int k);   /* essais : temps passé depuis l'appel précédent, ajouté au poste k (-1 : départ) */
#endif
