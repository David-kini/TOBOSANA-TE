#ifndef LAN_H
#define LAN_H
#include "salle.h"
/* Mode en ligne, côté PSP : un fil séparé tient la connexion Wi-Fi, la salle (si ce téléphone l'a créée) et le client.
   Le jeu ne fait que donner sa position et lire celle des autres : un chargement de carte ne coupe donc pas la partie. */
#define LAN_LISTE 6
enum { LAN_ARRET, LAN_OUVERTURE, LAN_PRET, LAN_ERREUR };
typedef struct {
	int etat, erreur;                       /* erreur : code de reseau.h */
	int hote, phase, fin, moi, nb;          /* phase et fin : client de salle.h ; nb : joueurs présents */
	char ip[16], nom[SALLE_NOM];
	int nl; Annonce l[LAN_LISTE];           /* salles vues sur ce Wi-Fi */
	struct { int la, visible; char nom[SALLE_NOM]; Etat e; } j[SALLE_MAX];
	Duel d; float reste;                    /* duel : phase, santés, score ; secondes avant la fin de la phase */
	float ping; int pertes;                 /* ms (-1 : pas encore mesuré), % */
} LanVue;
int  lan_ouvrir(void);
void lan_fermer(void);
void lan_nommer(const char *nom);               /* nom choisi par le joueur ; vide = celui de la PSP */
void lan_creer(int mode);                       /* MODE_PROMENADE ou MODE_DUEL */
void lan_touche(int cible, int tete);
void lan_entrer(const Annonce *a);
void lan_quitter(void);                         /* quitte la salle, le Wi-Fi reste ouvert */
void lan_position(const Etat *e);
void lan_lire(LanVue *v);
#endif
