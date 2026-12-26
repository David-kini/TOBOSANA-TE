#ifndef PAK_H
#define PAK_H
/* Toutes les données du jeu dans une seule archive compressée, MAKILA.PAK (outils/faire_pak.py), lue sur le disque, la clé USB ou l'ordinateur. */
int pak_ouvrir(const char *programme);              /* argv[0] : dit d'où vient le jeu */
void *pak_charger(const char *nom, unsigned int *taille);   /* fichier entier, décompressé, aligné sur 64 octets ; 0 si absent */
void *pak_charger_dans(const char *nom, void *tampon, unsigned int max, unsigned int *taille);   /* pareil, dans une place réservée si elle suffit */
int pak_existe(const char *nom);
int pak_flux(const char *nom, unsigned int *taille);        /* fichier non compressé lu par morceaux (musique) : renvoie sa position, -1 si absent */
int pak_lire_flux(int position, void *dest, int n);         /* position et n multiples de 2048 */
extern float pak_avance;                            /* 0 à 1 : avance du chargement en cours */
extern void (*pak_battement)(void);                 /* appelé pendant les longs chargements */
extern int pak_erreurs;
#endif
