#ifndef SON_H
#define SON_H
/* Sons synthétisés (data/sons.bin), mélangés sur le canal audio 0 de la PSP. */
enum { SON_TIR, SON_TIR_LOIN, SON_RECHARGE, SON_IMPACT, SON_VIDE, SON_TOUCHE, SON_VENT, NB_SONS };
int son_init(const char *chemin);
/* volume 0..1, panoramique -1 (gauche) .. 1 (droite) */
void son_jouer(int son, float volume, float pan);
void son_boucle(int son, float volume);
#endif
