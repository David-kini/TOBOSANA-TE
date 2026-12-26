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
	int ville; DefVue f; M23 m[DEF_PLACES];   /* défense : m = tous les M23, tels que ce téléphone les montre */
	Duel d; int demande, rep, rep_n; float reste;   /* demande d'équipe en cours, dernière réponse (REP_...), nombre de réponses ; duel : phase, santés, score ; secondes avant la fin de la phase */
	float ping; int pertes;                 /* ms (-1 : pas encore mesuré), % */
} LanVue;
int  lan_ouvrir(void);
void lan_fermer(void);
void lan_nommer(const char *nom);               /* nom choisi par le joueur ; vide = celui de la PSP */
void lan_creer(int mode, int ville, uint32_t carte, int par, int but);   /* carte : empreinte de la carte, montrée aux autres dans l'annonce ; par : 1 = 1 contre 1, sinon joueurs par équipe au plus, but : manches à gagner (duel) */
void lan_equipe(int type, int e, const char *nom);   /* duel en équipes : EQ_REJOINDRE, EQ_CREER, EQ_NOMMER */
void lan_lancer(void);                          /* duel en équipes, sur le téléphone du créateur : commencer */
void lan_touche(int cible, int gen, int tete);
/* défense, sur le téléphone qui a créé la salle : son jeu fait vivre les M23 */
void lan_m23_lire(M23 *m, int n);               /* état exact dans la salle */
void lan_m23_poser(const M23 *m, int n);
void lan_blesser(int k, int degats);
void lan_entrer(const Annonce *a);
void lan_quitter(void);                         /* quitte la salle, le Wi-Fi reste ouvert */
void lan_position(const Etat *e);
void lan_lire(LanVue *v);
#endif
