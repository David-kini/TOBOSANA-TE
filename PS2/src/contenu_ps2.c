/* contenu_ps2.c : sur PS2 rien ne se télécharge. Les deux missions que la version PSP va chercher en ligne sont dans l'archive, avec leur carte ;
   ce fichier répond aux questions de mission_dl.c comme si elles étaient déjà installées. */
#include <stdio.h>
#include <string.h>
#include "contenu.h"
#include "pak.h"
static Contenu tous[2] = {
	{.id = "mission_014", .type = CT_MISSION, .ordre = 14, .nom = {"La route de l'Est", "Nzela ya Este"}, .version = 1000, .jeu_min = 1009, .acces = CT_PROGRESSION, .cond_missions = 13, .actif = 1, .installe = 1000},
	{.id = "patrouille_est", .type = CT_MISSION, .ordre = 100, .nom = {"Patrouille au quartier est", "Patrouille na quartier ya Este"}, .version = 1000, .jeu_min = 1009, .acces = CT_SUPPLEMENT, .actif = 1, .installe = 1000}};
Contenu *contenus = tous; int nb_contenus = 2; int contenu_securite, contenu_modifie;
void contenu_init(void) {}
void contenu_demarrage_ok(void) {}
void contenu_villes(void) {}
void contenu_fermer(void) {}
const char *contenu_data(const char *base) { return base; }
const char *contenu_chemin(const char *base) { return base; }
int contenu_present(const char *base) { char c[80]; strncpy(c, base, 79); c[79] = 0; char *q = strrchr(c, '.'); if (q && !strcmp(q, ".mkw")) strcpy(q, ".mkv"); return pak_existe(c); }
const char *contenu_fichier(int k, const char *nom) {
	static char c[80]; if (!strcmp(nom, "mission.dat")) sprintf(c, "data/%s.dat", tous[k].id); else if (!strcmp(nom, "quartier_est.mkw")) strcpy(c, "data/pack03.mkw"); else snprintf(c, sizeof c, "data/%s", nom);
	return contenu_present(c) ? c : 0;
}
const char *contenu_objet(const char *sha) { (void)sha; return ""; }
int contenu_manifeste(int k, Manifeste *m) { memset(m, 0, sizeof *m); strcpy(m->id, tous[k].id); m->type = CT_MISSION; m->version = tous[k].version; m->jeu_min = tous[k].jeu_min; m->ordre = tous[k].ordre; strcpy(m->entree, "mission.dat"); return 1; }
int contenu_verifier(int k) { (void)k; return 0; }
int contenu_statut(int k, int terminees, int (*finie)(const char *id)) { (void)finie; int m = (1 << tous[k].cond_missions) - 1; return (terminees & m) == m ? ST_INSTALLE : ST_VERROUILLE; }
