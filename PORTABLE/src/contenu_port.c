/* contenu_port.c : dans le navigateur et sur Android rien ne se télécharge depuis le jeu. Les missions que la version PSP va chercher en ligne sont livrées avec lui ;
   ce fichier répond aux questions de mission_dl.c et de menu_contenu.c comme si elles étaient déjà installées (même idée que PS2/src/contenu_ps2.c). */
#include <stdio.h>
#include <string.h>
#include "contenu.h"
#include "reseau.h"
#include "portable.h"
static Contenu tous[2] = {
	{.id = "mission_014", .type = CT_MISSION, .ordre = 14, .nom = {"La route de l'Est", "Nzela ya Este"}, .version = 1000, .jeu_min = 1009, .acces = CT_PROGRESSION, .cond_missions = 13, .actif = 1, .installe = 1000},
	{.id = "patrouille_est", .type = CT_MISSION, .ordre = 100, .nom = {"Patrouille au quartier est", "Patrouille na quartier ya Este"}, .version = 1000, .jeu_min = 1009, .acces = CT_SUPPLEMENT, .actif = 1, .installe = 1000}};
Contenu *contenus = tous; int nb_contenus = 2; char contenu_date[16], ct_nom_dep[64]; int contenu_securite, contenu_modifie;
volatile int ct_phase, ct_erreur, ct_statut, ct_hors, ct_muet, reseau_annuler; volatile u32 ct_fait, ct_total, ct_vitesse, ct_manque, ct_libre = 0xffffffff;
void contenu_init(void) {} void contenu_demarrage_ok(void) {} void contenu_villes(void) {} void contenu_ouvrir(void) {} void contenu_fermer(void) {} void contenu_maj(void) {} void contenu_actualiser(void) {} void contenu_libre_revoir(void) {}
void contenu_telecharger(int k) { (void)k; } void contenu_arreter(int e) { (void)e; } void contenu_oublier(int k) { (void)k; }
int contenu_occupe(void) { return 0; } int contenu_ville(const char *m) { (void)m; return -1; } u32 contenu_reste(int k) { (void)k; return 0; } int contenu_desinstaller(int k) { (void)k; return 0; } int contenu_retour(int k) { (void)k; return 0; }
int contenu_activer(int k, int o) { (void)k; (void)o; return 0; } int contenu_verifier(int k) { (void)k; return 0; } int contenu_remplace(int k) { (void)k; return 0; } const char *contenu_image(int k) { (void)k; return 0; }
const char *contenu_objet(const char *sha) { (void)sha; return ""; } const char *contenu_data(const char *base) { return base; } const char *contenu_chemin(const char *base) { return base; }
int contenu_present(const char *base) { return port_fichier_existe(base); }
int contenu_trouver(const char *id) { for (int i = 0; i < nb_contenus; i++) if (!strcmp(tous[i].id, id)) return i; return -1; }
const char *contenu_fichier(int k, const char *nom) {
	static char c[80]; if (!strcmp(nom, "mission.dat")) snprintf(c, sizeof c, "data/%s.dat", tous[k].id); else if (!strcmp(nom, "quartier_est.mkw")) strcpy(c, "data/pack03.mkw"); else snprintf(c, sizeof c, "data/%s", nom);
	return port_fichier_existe(c) ? c : 0;
}
int contenu_manifeste(int k, Manifeste *m) { memset(m, 0, sizeof *m); strcpy(m->id, tous[k].id); m->type = CT_MISSION; m->version = tous[k].version; m->jeu_min = tous[k].jeu_min; m->ordre = tous[k].ordre; strcpy(m->entree, "mission.dat"); return 1; }
int contenu_statut(int k, int terminees, int (*finie)(const char *id)) { (void)finie; int m = (1 << tous[k].cond_missions) - 1; return (terminees & m) == m ? ST_INSTALLE : ST_VERROUILLE; }
/* la même empreinte que PSP/src/contenu.c, calculée d'avance par outils/donnees.py : un téléphone sous Android et une PSP (PPSSPP) peuvent jouer dans la même salle */
u32 contenu_empreinte(const char *base) { return port_empreinte(base); }
