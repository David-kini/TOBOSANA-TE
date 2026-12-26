#ifndef CAMPAGNE_H
#define CAMPAGNE_H
#include <psptypes.h>
/* v1.2 : campagne, checkpoints et sauvegarde sur Memory Stick. Logique pure (aucun rendu, aucun pointeur sauvegardé).
   Fichier : ms0:/PSP/SAVEDATA/MAKILA00000/DATA.BIN (voir campagne.c pour le format et la stratégie d'écriture). */
enum { CAMP_NOUVELLE, CAMP_ACTIVE, CAMP_MISSION_TERMINEE };
enum { MISSION_NON_COMMENCEE, MISSION_BRIEFING, MISSION_EN_COURS, MISSION_EN_PAUSE, MISSION_ECHOUEE, MISSION_TERMINEE };
enum { OBJ_LIBERER_KIVUNDA = 1, OBJ_LIBERER_MABILA = 2 };
enum { SAUV_OK, SAUV_ABSENTE, SAUV_INCOMPLETE, SAUV_VERSION, SAUV_SOMME, SAUV_ERREUR_LECTURE, SAUV_ERREUR_ECRITURE };
#define CAMP_NB_MISSIONS 19       /* 26/12 : numéros internes 1 à 19 (l'ordre du jeu est dans main.c ; 19 = la bataille d'ouverture) ; 20 = mission téléchargée */
#define NB_CHECKPOINTS 4          /* 0 = départ de mission, 1 à 3 = 4, 8 et 12 combattants éliminés */
typedef struct {
	u32 id;                       /* identifiant de la campagne */
	u8 etat, mission, etat_mission; u32 terminees;   /* terminees : masque des missions accomplies (v1.4 : bits 0-7 = Kivunda 2012, missions 01-08 ; bits 8-12 = Mabila, camps, Goma, Pinga, Sud-Kivu, missions 09-13 ; 26/12 : bits 13-17 = la fuite allongée et le camp, missions 14-18 du code) */
	u8 cp, arme, grenades;        /* dernier checkpoint, arme (0 AK, 1 machette, 2 grenade), grenades restantes */
	float x, z, a;                /* position et cap de Patrick au checkpoint */
	s16 pv, munitions, reserve;
	u16 morts;                    /* masque des M23 éliminés (dans l'ordre de la carte) ; missions 01-08 : étape du scénario atteinte */
	u16 civils;                   /* habitants touchés */
	u32 objectifs;                /* masque des objectifs validés */
} Campagne;
void camp_nouvelle(Campagne *c, u32 id, u32 terminees);        /* campagne neuve (mission 01 non commencée) */
int camp_sauver(const Campagne *c);                           /* écrit de façon sûre ; renvoie SAUV_OK ou une erreur */
int camp_charger(Campagne *c);                                /* lit et vérifie ; renvoie SAUV_OK ou la raison de l'échec */
const char *camp_message(int code);
/* missions téléchargées : chacune a son fichier (nom sans extension) ; 0 = la campagne (DATA) */
void camp_emplacement(const char *nom);
u32 camp_somme(const char *t, int n);   /* CRC-32 */
#endif
