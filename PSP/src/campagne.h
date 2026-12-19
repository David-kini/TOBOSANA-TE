#ifndef CAMPAGNE_H
#define CAMPAGNE_H
#include <psptypes.h>
/* v1.2 : campagne, checkpoints et sauvegarde sur Memory Stick. Logique pure (aucun rendu, aucun pointeur sauvegardé).
   Fichier : ms0:/PSP/SAVEDATA/MAKILA00000/DATA.BIN (voir campagne.c pour le format et la stratégie d'écriture). */
enum { CAMP_NOUVELLE, CAMP_ACTIVE, CAMP_MISSION_TERMINEE };
enum { MISSION_NON_COMMENCEE, MISSION_BRIEFING, MISSION_EN_COURS, MISSION_EN_PAUSE, MISSION_ECHOUEE, MISSION_TERMINEE };
enum { OBJ_LIBERER_KIVUNDA = 1, OBJ_LIBERER_MABILA = 2 };
enum { SAUV_OK, SAUV_ABSENTE, SAUV_INCOMPLETE, SAUV_VERSION, SAUV_SOMME, SAUV_ERREUR_LECTURE, SAUV_ERREUR_ECRITURE };
#define NB_CHECKPOINTS 4          /* 0 = départ de mission, 1 à 3 = 4, 8 et 12 combattants éliminés */
typedef struct {
	u32 id;                       /* identifiant de la campagne */
	u8 etat, mission, etat_mission, terminees;   /* terminees : masque des missions accomplies (bit 0 = mission 01, bit 1 = mission 02 : Mabila) */
	u8 cp, arme, grenades;        /* dernier checkpoint, arme (0 AK, 1 machette, 2 grenade), grenades restantes */
	float x, z, a;                /* position et cap de Patrick au checkpoint */
	s16 pv, munitions, reserve;
	u16 morts;                    /* masque des M23 éliminés (dans l'ordre de la carte) */
	u16 civils;                   /* habitants touchés */
	u16 objectifs;                /* masque des objectifs validés */
} Campagne;
void camp_nouvelle(Campagne *c, u32 id, u8 terminees);        /* campagne neuve (mission 01 non commencée) */
int camp_sauver(const Campagne *c);                           /* écrit de façon sûre ; renvoie SAUV_OK ou une erreur */
int camp_charger(Campagne *c);                                /* lit et vérifie ; renvoie SAUV_OK ou la raison de l'échec */
const char *camp_message(int code);
#endif
