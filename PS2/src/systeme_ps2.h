#ifndef SYSTEME_PS2_H
#define SYSTEME_PS2_H
void ps2_demarrer(int argc, char **argv);   /* modules de l'IOP, manette, carte mémoire, archive : avant tout le reste */
extern int ps2_erreur_pak;                  /* 0 : MAKILA.PAK est ouvert */
int ps2_carte_presente(void);
void ps2_memoire(const char *ou);          /* essais : place prise, sur la console de débogage */
#endif
