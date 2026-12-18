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
       NB_SONS };
int son_init(const char *chemin);
/* volume 0..1, panoramique -1 (gauche) .. 1 (droite) */
void son_jouer(int son, float volume, float pan);
void son_boucle(int son, float volume);
void son_arreter(int son);   /* coupe net toutes les voix de ce son */
#endif
