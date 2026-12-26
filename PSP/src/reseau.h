#ifndef RESEAU_H
#define RESEAU_H
#include <psptypes.h>
/* Accès Internet du jeu : Wi-Fi de la PSP (ou de PPSSPP), HTTPS (mbedTLS 2.28, TLS 1.2 au moins), requête GET avec reprise.
   Aucun affichage, aucune connaissance des contenus : voir contenu.c. Toutes ces fonctions bloquent : à appeler depuis le fil de téléchargement, jamais pendant une image. */
enum { RES_OK, RES_ANNULE, RES_MODULES, RES_WIFI_COUPE, RES_PROFIL, RES_CONNEXION, RES_DNS, RES_SERVEUR, RES_TLS, RES_CERTIFICAT, RES_COUPURE, RES_HTTP, RES_REFUS, RES_ADRESSE };
extern volatile int reseau_annuler;   /* mis à 1 par le menu : l'opération en cours s'arrête en moins d'une seconde */
int  reseau_ouvrir(void);             /* modules réseau, puis première connexion enregistrée qui répond */
void reseau_souffler(u32 *depuis);    /* repos égal au temps de calcul écoulé depuis *depuis */
void reseau_fermer(void);             /* libère tout (le jeu retrouve sa mémoire) */
/* reçoit le corps : pos = position du premier octet de b dans le fichier (0 si le serveur a ignoré la reprise) ; renvoyer autre chose que 0 arrête (RES_REFUS) */
typedef int (*ReseauRecu)(void *ctx, u32 pos, const u8 *b, int n);
/* GET url à partir de l'octet « depuis ». *statut = code HTTP. RES_OK seulement si le corps est arrivé en entier. */
int  reseau_get(const char *url, u32 depuis, ReseauRecu fn, void *ctx, int *statut);
int  reseau_temporaire(int code);     /* 1 si réessayer a un sens */
#endif
