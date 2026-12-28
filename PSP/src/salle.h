#ifndef SALLE_H
#define SALLE_H
#include <stdint.h>
/* Mode en ligne : règles d'une salle et messages échangés. C pur, sans rien de la PSP ni aucun accès au réseau :
   aujourd'hui la salle tourne sur le téléphone de celui qui la crée ; plus tard le même fichier pourra tourner sur une machine louée.
   Celui qui crée la salle est aussi un client, relié à elle sans passer par le Wi-Fi (adresse 0).
   Description des messages : PSP/RAPPORT_EN_LIGNE.md. */
#define SALLE_VERSION 7        /* deux jeux de versions différentes ne jouent pas ensemble */
#define SALLE_PORT 27312
#define SALLE_MAX 40           /* joueurs par salle : 4 équipes de 10 (dev, 28/12) */
#define NB_EQUIPES 4           /* équipes par salle, au plus */
#define EQUIPE_MAX 10           /* joueurs par équipe, au plus */
#define SANS_EQUIPE 255
#define SALLE_GROUPE 4         /* promenade et défense : 4 joueurs au plus */
#define SALLE_NOM 16
#define SALLE_PAQUET 1200      /* taille maximale d'un message : tient dans un seul paquet du Wi-Fi */
#define SALLE_PERIODE 50       /* ms entre deux envois : 20 par seconde */
#define SALLE_SILENCE 15000    /* ms sans nouvelles : parti. Un téléphone qui charge une ville ne répond plus pendant plusieurs secondes */
#define SALLE_FOULE 16         /* au-delà de ce nombre de joueurs : 10 envois par seconde au lieu de 20, le Wi-Fi d'une maison ne suit plus */
#define SALLE_RETARD_FOULE 230 /* et les autres sont montrés un peu plus dans le passé */
#define SALLE_RETARD 120       /* ms : les autres sont montrés un peu dans le passé, pour bouger sans à-coups */
#define SALLE_HISTO 8

enum { ANIM_ARRET, ANIM_MARCHE, ANIM_COURSE };
typedef struct { uint32_t ip; uint16_t port; } Adr;      /* ip dans l'ordre du réseau ; 0 = même téléphone */
typedef void (*Envoi)(void *ctx, Adr a, const uint8_t *b, int n);
typedef struct { float x, z, a, regard, vit; uint8_t anim, accroupi, recharge, pret, tirs; } Etat;   /* pret : 0 tant que la carte se charge ; tirs : balles tirées, compteur qui tourne */

/* duel 1 contre 1 (par = 1) : la partie commence dès que les deux joueurs sont là.
   Combat en équipe (par = 10, demande de dev du 28/12) : le créateur fixe le nombre d'équipes, 2 à 4 ; elles existent dès l'ouverture (A, B, C, D) et il est le chef de l'équipe A.
   Celui qui rejoint la salle choisit son équipe : le premier entré en devient le chef, et peut la nommer ; les suivants sont ses partenaires. Équipes pas forcément au complet ni égales. Le créateur de la salle lance la partie ; elle part seule quand la salle est pleine. Pas de tir ami.
   La dernière équipe debout gagne la manche ; 3 à 7 manches gagnantes, puis retour au choix des équipes. Celui qui arrive en cours de route choisit son équipe et joue à la manche suivante.
   Même arme, même santé pour tous.
   La salle seule décide de la santé, des morts et du score ;
   un téléphone annonce « ma balle a touché », la salle vérifie que c'est possible (vivants, cadence, distance, direction). */
enum { MODE_PROMENADE, MODE_DUEL, MODE_DEFENSE, NB_MODES };
enum { D_ATTENTE, D_PREPARATION, D_COMBAT, D_FIN_MANCHE, D_FIN_MATCH };
#ifndef DUEL_MANCHES
#define DUEL_MANCHES 5
#endif
#define DUEL_CORPS 14          /* 8 balles au corps */
#define DUEL_TETE 35           /* 3 balles à la tête */
#define DUEL_CADENCE 105       /* ms entre deux balles */
#define DUEL_PORTEE 90.0f
#define DUEL_DUREE 90000       /* ms : à la fin, l'équipe qui a le plus de joueurs debout, puis le plus de santé, gagne la manche ; à égalité elle est rejouée */
#define DUEL_CHOIX 10000       /* ms : salle pleine, dernier moment pour changer d'équipe */
#define DUEL_PERSONNE 255
typedef struct { uint8_t la, chef; char nom[SALLE_NOM]; } Equipe;   /* chef : SANS_EQUIPE si personne n'y est ; nom vide : le jeu montre « ÉQUIPE A » */
/* ce qu'un joueur demande à la salle pour les équipes ; répété jusqu'à la réponse */
enum { EQ_RIEN, EQ_REJOINDRE, EQ_NOMMER };
enum { REP_RIEN, REP_FAIT, REP_PLEINE, REP_ABSENTE, REP_CHEF, REP_PARTIE };   /* équipe pleine ; qui n'existe pas dans cette salle ; seul le chef renomme ; on ne change pas d'équipe pendant une partie */
typedef struct { uint8_t seq, type, eq; char nom[SALLE_NOM]; } Demande;
typedef struct { int mode, phase, manche, gagnant, par, but, lance; uint32_t fin; int score[NB_EQUIPES], pv[SALLE_MAX], equipe[SALLE_MAX], elim[SALLE_MAX]; Equipe eq[NB_EQUIPES]; } Duel;   /* fin : heure de fin de la phase ; gagnant : une équipe ; equipe : 0 à 3, ou SANS_EQUIPE ; par : joueurs par équipe, au plus ; but : manches à gagner ; lance : le créateur n'attend pas les autres */
typedef struct { uint16_t seq; uint8_t cible, gen, tete; } Touche;   /* cible : joueur (duel) ou place du M23 (défense) ; gen : quel M23 occupait cette place */
#define TOUCHES_MAX 6

/* défense d'une ville : 2 joueurs au moins, 20 M23 par joueur en 5 vagues, 5 quartiers. La salle décide des vagues, des quartiers, de la santé, des chutes et de la fin ;
   le jeu du créateur, qui a la carte, fait marcher et tirer les M23 (defense.c) et rend compte à la salle. */
enum { F_ATTENTE, F_PREPARATION, F_COMBAT, F_VICTOIRE, F_DEFAITE };
enum { J_DEBOUT, J_TERRE, J_ATTEND };              /* à terre : un ami peut le relever ; attend : il revient à la vague suivante */
enum { M23_LIBRE, M23_A_PLACER, M23_VIVANT, M23_MORT };
#define DEF_MIN 2
#define DEF_QUARTIERS 5
#ifndef DEF_PAR_JOUEUR
#define DEF_PAR_JOUEUR 20
#endif
#define DEF_VAGUES 5
#define DEF_PLACES 20          /* M23 connus en même temps, corps au sol compris */
#define DEF_VIVANTS 16         /* M23 debout en même temps, au plus */
#define DEF_PV 135
#define DEF_CORPS 34           /* 4 balles au corps, 1 à la tête */
#define DEF_PREPARATION 20000
#define DEF_PAUSE 9000         /* ms entre deux vagues */
#define DEF_LONGUE 80000       /* ms : la vague suivante arrive même si la précédente n'est pas finie */
#define DEF_AGONIE 30000       /* ms à terre avant de devoir attendre la vague suivante */
#define DEF_SOIN 3.0f          /* s près d'un ami à terre pour le relever */
#define DEF_ZONE 15.0f         /* m : rayon d'un quartier autour de son drapeau */
extern const float DEF_LIEU[DEF_QUARTIERS][2];
typedef struct { uint8_t etat, gen, cible, mach, anim, acc, tirs; int pv; float x, z, a; uint32_t mort; } M23;   /* cible : quartier attaqué */
typedef struct {
	int phase, vague, total, crees, restants, a_venir, comptes[SALLE_MAX], attaque, pris; uint32_t fin, vague_ms, cree_ms, hasard;   /* attaque, pris : un bit par quartier visé par la vague / en train de tomber */
	float tenue[DEF_QUARTIERS], soin[SALLE_MAX], regain[SALLE_MAX]; int pv[SALLE_MAX], etat[SALLE_MAX], elim[SALLE_MAX]; uint32_t t[SALLE_MAX], coup[SALLE_MAX];
	M23 m[DEF_PLACES];
} Defense;


typedef struct { int actif; Adr adr; uint32_t cle, vu, etat_ms; uint16_t seq, t; char nom[SALLE_NOM]; Etat e; uint16_t touche_vue; uint32_t tir_dispo; uint8_t dem_vue, dem_rep; } Joueur;   /* dem_vue, dem_rep : dernière demande d'équipe traitée et sa réponse */
typedef struct { uint32_t id, tic, carte; uint16_t seq; int max, ville; Joueur j[SALLE_MAX]; Duel d; Defense f; } Salle;

enum { CL_REPOS, CL_DEMANDE, CL_DEDANS, CL_FINI };
enum { FIN_AUCUNE, FIN_PLEINE, FIN_VERSION, FIN_SANS_REPONSE, FIN_PERDUE, FIN_FERMEE };
typedef struct { uint32_t t; Etat e; } Instant;
typedef struct { int actif, n; char nom[SALLE_NOM]; Instant h[SALLE_HISTO]; } Autre;
#define M23_HISTO 5
typedef struct { int n; Instant h[M23_HISTO]; } Piste;
typedef struct { int phase, vague, restants, pris; uint32_t fin; int tenue[DEF_QUARTIERS], pv[SALLE_MAX], etat[SALLE_MAX], soin[SALLE_MAX], elim[SALLE_MAX], delai[SALLE_MAX]; } DefVue;   /* délai : secondes avant de ne plus pouvoir être relevé */
typedef struct {
	int phase, fin, moi, ville; Adr serveur; uint32_t salle, cle, vu, prochain; char nom[SALLE_NOM];
	uint16_t seq, seq_recu; int a_seq, decale; uint32_t decalage;       /* heure de la salle - heure du téléphone */
	Etat e; Autre j[SALLE_MAX]; float ping; uint32_t recus, perdus;
	DefVue f; M23 m[DEF_PLACES]; Piste mp[DEF_PLACES]; uint16_t m_seq; int a_m;   /* défense */
	Duel d; Touche t[TOUCHES_MAX]; int nt; uint16_t touche_seq;   /* touches annoncées, renvoyées jusqu'à la réponse de la salle */
	Demande dem; uint8_t dem_rep, dem_n;   /* demande en cours (type EQ_RIEN : aucune), dernière réponse, nombre de réponses reçues */
} Client;
typedef struct { Adr adr; uint32_t id, vu; int nb, max, version, mode, ville; uint32_t carte; char nom[SALLE_NOM]; } Annonce;   /* carte : empreinte de la carte du créateur, 0 = inconnue */

void salle_creer(Salle *s, uint32_t id, int max, int mode, int ville, uint32_t carte);        /* (s->d.but peut être changé juste après) duel : max = 2 pour le 1 contre 1, sinon EQUIPE_MAX fois le nombre d'équipes ; ville : numéro choisi par le créateur, transmis tel quel */
int  salle_nombre(const Salle *s);
void salle_paquet(Salle *s, Adr de, const uint8_t *b, int n, uint32_t ms, Envoi f, void *ctx);
void salle_tic(Salle *s, uint32_t ms, Envoi f, void *ctx);            /* à appeler souvent : garde son rythme toute seule */
void salle_lancer(Salle *s);                                          /* duel en équipes : le créateur commence ; il faut deux équipes */
void salle_fermer(Salle *s, Envoi f, void *ctx);
int  salle_annonce(const Salle *s, uint8_t *b);                       /* message « voici une salle » ; renvoie sa taille */
int  salle_question(uint8_t *b);                                      /* message « y a-t-il une salle ? » */
int  annonce_lire(const uint8_t *b, int n, Annonce *a);               /* 1 si le message est une annonce */

void client_entrer(Client *c, Adr serveur, uint32_t salle, uint32_t cle, const char *nom, uint32_t ms);
void client_paquet(Client *c, Adr de, const uint8_t *b, int n, uint32_t ms);
void client_tic(Client *c, uint32_t ms, Envoi f, void *ctx);
void client_partir(Client *c, Envoi f, void *ctx);
int  client_lire(const Client *c, int j, uint32_t ms, Etat *e);       /* état d'un autre joueur, adouci ; 0 s'il n'y a rien à montrer */
void client_touche(Client *c, int cible, int gen, int tete);           /* ma balle a touché ce joueur, ou ce M23 */
void client_equipe(Client *c, int type, int equipe, const char *nom);   /* EQ_REJOINDRE une équipe, EQ_NOMMER la sienne */
int  client_lire_m23(const Client *c, int i, uint32_t ms, M23 *m);    /* M23 de la place i, adouci ; 0 si la place est vide */

/* défense : appelées par le jeu du créateur de la salle */
void salle_m23_poser(Salle *s, int i, const M23 *m);                  /* position et gestes du M23 ; un M23 à placer devient vivant */
void salle_blesser(Salle *s, int k, int degats, uint32_t ms);         /* un M23 a touché le joueur k */
#endif
