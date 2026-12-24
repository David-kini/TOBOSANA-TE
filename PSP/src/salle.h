#ifndef SALLE_H
#define SALLE_H
#include <stdint.h>
/* Mode en ligne : règles d'une salle et messages échangés. C pur, sans rien de la PSP ni aucun accès au réseau :
   aujourd'hui la salle tourne sur le téléphone de celui qui la crée ; plus tard le même fichier pourra tourner sur une machine louée.
   Celui qui crée la salle est aussi un client, relié à elle sans passer par le Wi-Fi (adresse 0).
   Description des messages : PSP/RAPPORT_EN_LIGNE.md. */
#define SALLE_VERSION 1        /* deux jeux de versions différentes ne jouent pas ensemble */
#define SALLE_PORT 27312
#define SALLE_MAX 4            /* joueurs par salle */
#define SALLE_NOM 16
#define SALLE_PAQUET 256       /* taille maximale d'un message */
#define SALLE_PERIODE 50       /* ms entre deux envois : 20 par seconde */
#define SALLE_SILENCE 8000     /* ms sans nouvelles : parti */
#define SALLE_RETARD 120       /* ms : les autres sont montrés un peu dans le passé, pour bouger sans à-coups */
#define SALLE_HISTO 8

enum { ANIM_ARRET, ANIM_MARCHE, ANIM_COURSE };
typedef struct { uint32_t ip; uint16_t port; } Adr;      /* ip dans l'ordre du réseau ; 0 = même téléphone */
typedef void (*Envoi)(void *ctx, Adr a, const uint8_t *b, int n);
typedef struct { float x, z, a, regard, vit; uint8_t anim, accroupi, pret; } Etat;   /* pret : 0 tant que la carte se charge */

typedef struct { int actif; Adr adr; uint32_t cle, vu, etat_ms; uint16_t seq, t; char nom[SALLE_NOM]; Etat e; } Joueur;
typedef struct { uint32_t id, tic; uint16_t seq; int max; Joueur j[SALLE_MAX]; } Salle;

enum { CL_REPOS, CL_DEMANDE, CL_DEDANS, CL_FINI };
enum { FIN_AUCUNE, FIN_PLEINE, FIN_VERSION, FIN_SANS_REPONSE, FIN_PERDUE, FIN_FERMEE };
typedef struct { uint32_t t; Etat e; } Instant;
typedef struct { int actif, n; char nom[SALLE_NOM]; Instant h[SALLE_HISTO]; } Autre;
typedef struct {
	int phase, fin, moi, essais; Adr serveur; uint32_t salle, cle, vu, prochain; char nom[SALLE_NOM];
	uint16_t seq, seq_recu; int a_seq, decale; uint32_t decalage;       /* heure de la salle - heure du téléphone */
	Etat e; Autre j[SALLE_MAX]; float ping; uint32_t recus, perdus;
} Client;
typedef struct { Adr adr; uint32_t id, vu; int nb, max, version; char nom[SALLE_NOM]; } Annonce;

void salle_creer(Salle *s, uint32_t id, int max);
int  salle_nombre(const Salle *s);
void salle_paquet(Salle *s, Adr de, const uint8_t *b, int n, uint32_t ms, Envoi f, void *ctx);
void salle_tic(Salle *s, uint32_t ms, Envoi f, void *ctx);            /* à appeler souvent : garde son rythme toute seule */
void salle_fermer(Salle *s, Envoi f, void *ctx);
int  salle_annonce(const Salle *s, uint8_t *b);                       /* message « voici une salle » ; renvoie sa taille */
int  salle_question(uint8_t *b);                                      /* message « y a-t-il une salle ? » */
int  annonce_lire(const uint8_t *b, int n, Annonce *a);               /* 1 si le message est une annonce */

void client_entrer(Client *c, Adr serveur, uint32_t salle, uint32_t cle, const char *nom, uint32_t ms);
void client_paquet(Client *c, Adr de, const uint8_t *b, int n, uint32_t ms);
void client_tic(Client *c, uint32_t ms, Envoi f, void *ctx);
void client_partir(Client *c, Envoi f, void *ctx);
int  client_lire(const Client *c, int j, uint32_t ms, Etat *e);       /* état d'un autre joueur, adouci ; 0 s'il n'y a rien à montrer */
#endif
