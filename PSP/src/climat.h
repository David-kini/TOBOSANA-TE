#ifndef CLIMAT_H
#define CLIMAT_H
#include <psptypes.h>
/* Pack 04 : climat naturel par mission. Un ciel (dégradé + une couche de nuages), une lumière, une visibilité et des teintes de sol.
   Aucun calcul en jeu : les palettes sont préparées au chargement de la mission. Couleurs en 0xRRGGBB. */
typedef struct {
	const char *nom;
	u32 zenith, milieu, horizon;            /* dégradé du ciel ; horizon = bas du ciel */
	u32 nuage_clair, nuage_sombre;
	float seuil, bord, opacite;             /* seuil : part de ciel bleu (0 à 1) ; bord : douceur du contour ; opacité maximale */
	u32 soleil, ciel, terre, ambiance;      /* lumières des personnages, véhicules de mission et armes */
	u32 relief;                             /* collines du fond */
	float debut, vue;                       /* brouillard : début et fin (m) ; vue = distance d'affichage */
	float g_sol[3], g_route[3], g_plante[3], g_mur[3], g_ombre;   /* teintes R, V, B des textures ; force des ombres au sol */
	int mouille;                            /* 1 : terre et chemins humides */
	float dir[3];                           /* 26/12 : direction du soleil bas (disque visible, ombres, lumière) ; 0 = le soleil du matin des cartes */
} Climat;
extern const Climat *climat;                /* 0 : ancien ciel cuit dans la carte (quartiers d'essai) */
unsigned int climat_ambiante(float d2, int plus);   /* ambiance (ABGR) d'un personnage ou d'un véhicule à la distance racine(d2) ; plus : clarté ajoutée de près */
extern u32 climat_lointain;                 /* couleur du brouillard et du pied des collines (ABGR) : entre l'horizon et le relief, pour que les arbres éloignés ne blanchissent pas */
#define SOLEIL_BAS(c) ((c)->dir[1] > 0 && (c)->dir[1] < 0.4f)   /* couchant ; dir plus haute : simple direction du soleil de la carte */
#define CLIMAT_DL 20   /* case de la mission téléchargée (M_DL de main.c) */
void climat_forcer(const char *nom);         /* 26/12 : change le climat en cours de mission (grotte, aube) ; 0 = celui de la mission */
void climat_choisir(int mission);           /* après le chargement de la carte ; sans effet si rien ne change */
extern int climat_dl; int climat_nomme(const char *nom);   /* missions téléchargées */
void climat_ciel(float ex, float ey, float ez);
unsigned int climat_abgr(u32 rvb);
#endif
