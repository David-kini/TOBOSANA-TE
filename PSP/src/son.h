#ifndef SON_H
#define SON_H
/* Sons synthétisés (data/sons.bin), mélangés sur le canal audio 0 de la PSP. */
enum { SON_TIR, SON_TIR_LOIN, SON_RECHARGE, SON_IMPACT, SON_VIDE, SON_TOUCHE, SON_VENT,
       /* voix (espeak-ng) */
       VOIX_M23_ALERTE, VOIX_M23_TIRE, VOIX_M23_CONTOURNE, VOIX_RECHARGE, VOIX_ABRI, VOIX_TOUCHE, VOIX_BOKIMA, VOIX_SECOURS, VOIX_VICTOIRE,
       /* pas réels (Kenney CC0) : 4 variantes */
       SON_PAS0, SON_PAS1, SON_PAS2, SON_PAS3,
       /* tir continu de Patrick (mitrailleuse fournie par dev) : 0-0,75 s rejoués tant qu'on tire, puis 0,80-1,0 s à l'arrêt */
       SON_RAFALE, SON_RAFALE_FIN,
       SON_SWISH, SON_BOUM,   /* machette, explosion de grenade (synthétisés) */
       /* répliques de Patrick (enregistrements de dev, jusqu'à 5 de chaque ; vides si absentes) : en tirant, et quand sa santé est basse */
       VOIX_PTIR0, VOIX_PTIR1, VOIX_PTIR2, VOIX_PTIR3, VOIX_PTIR4, VOIX_PBAS0, VOIX_PBAS1, VOIX_PBAS2, VOIX_PBAS3, VOIX_PBAS4,
       VOIX_PCHE0, VOIX_PCHE1, VOIX_PCHE2, VOIX_PCHE3, VOIX_PCHE4,   /* quand Patrick ne voit aucun ennemi */
       VOIX_VICTOIRE2,   /* mission 02 : « Mabila est libre. » */
       SON_MOTEUR_DIESEL, SON_MOTEUR_MOTO,   /* v1.6 : boucles de moteur (domasx2, CC0) */
       SON_CRI0, SON_CRI1, SON_CRI2, SON_COEUR, SON_GEMI, SON_PLEURS0, SON_PLEURS1, SON_KALUME0, SON_KALUME1, SON_BAHATI0, SON_BAHATI1, SON_TSHIBANGU0, SON_TSHIBANGU1,   /* 23/12 : morts de ceux qui restent, missions 6 et 7 (cris HaelDB CC0, pleurs refaits à partir de sa voix, cœur synthétisé ; outils/sons_mwamba.py) */
       SON_TIR_SNIPER, SON_TIR_SILENCE, SON_TIR_POMPE, SON_TIR_PISTOLET, SON_TIR_PM,   /* 26/12 : armes des FARDC (outils/sons_armes.py) */
       SON_HELICO, SON_TIR_LASER, SON_TIR_MITR,   /* 26/12, soir : la bataille d'ouverture (outils/sons_bataille.py) */
       SON_OBJ_NEUF, SON_OBJ_FAIT,   /* 27/12 : interface (outils/sons_interface.py) */
       SON_HERBE0, SON_HERBE1, SON_HERBE2, SON_HERBE3, SON_AK, SONP_POMPE, SONP_CHANGER, SONP_COUPE, SONP_CHARGEUR_OTE, SONP_CHARGEUR_MIS, SONP_CULASSE,   /* 28/12 : bruits de la prairie d'essai (outils/heros/exporter_heros.py) */
       NB_SONS };
int son_init(const char *chemin);
/* volume 0..1, panoramique -1 (gauche) .. 1 (droite) */
void son_jouer(int son, float volume, float pan);
void son_boucle(int son, float volume);
void son_moteur(int son, float volume, float pan);   /* v1.6 : boucle dont le volume change à chaque image ; volume 0 = arrêt */
void son_volume(int canal, float v);   /* 0 général, 1 voix, 2 musique, 3 effets ; 0..1 */
void son_musique(const char *chemin);  /* v1.3 : musique en flux (0 = silence) ; boucle */
void son_musique2(const char *a, const char *b);  /* a, puis b, puis a... */
void son_musique_pause(int oui);
void son_musique_maj(void);
void son_pluie(float vol);      /* 26/12 : pluie (bruit filtré, calculé en direct) ; 0 = arrêt */
int son_existe(int son);     /* 1 si ce son contient quelque chose */
void son_arreter(int son);   /* coupe net toutes les voix de ce son */
/* v1.4 : voix enregistrées des cinématiques, en flux (s16 mono 22050 Hz) */
float son_voix_fichier(const char *chemin);   /* durée en s, 0 si absent */
void son_voix_maj(void);
void son_voix_stop(void);
int son_voix_en_cours(void);
#endif
