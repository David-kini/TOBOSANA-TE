/* memoire.c (inclus par main.c) : 27/12. La prairie de la mission 19 demande beaucoup de mémoire. Aucun civil n'y vit : pendant cette mission, les habitants, les enfants
   et les véhicules des autres missions quittent la mémoire ; ils sont relus avant la carte suivante. Aucun fichier ne change. */
static void **mv_l; static int mv_n, mv_max;
static void mv_noter(void *p) { if (!p) return; if (mv_n == mv_max) { int m = mv_max ? mv_max * 2 : 1024; void **q = realloc(mv_l, m * sizeof *q); if (!q) return; mv_l = q; mv_max = m; } mv_l[mv_n++] = p; }
static int mv_ordre(const void *a, const void *b) { unsigned x = (unsigned)*(void *const *)a, y = (unsigned)*(void *const *)b; return x < y ? -1 : x > y; }
static void mv_modele(Modele *m, int alloue) {   /* un modèle et sa chaîne de détail ; les morceaux partagés entre modèles sont notés plusieurs fois, rendus une seule */
	if (!m) return; if (alloue) mv_noter(m);
	for (int i = 0; i < m->nb_parties; i++) { mv_noter(m->p[i].s); mv_noter(m->p[i].index); } mv_noter(m->p);
	for (int i = 0; i < m->nb_tex; i++) { mv_noter(m->tex[i].clut); for (int k = 0; k < 4; k++) mv_noter(m->tex[i].px[k]); } mv_noter(m->tex);
	if (m->clips) for (int i = 0; i < m->nb_clips; i++) mv_noter(m->clips[i].m); mv_noter(m->clips);
	mv_modele(m->loin, 1); mv_modele(m->moyen, 1); if (m->proche && !(m->proche >= mod_civ_hd && m->proche < mod_civ_hd + 6)) mv_modele(m->proche, 1);
}
static void mv_rendre(void) { qsort(mv_l, mv_n, sizeof *mv_l, mv_ordre); for (int i = 0; i < mv_n; i++) if (!i || mv_l[i] != mv_l[i - 1]) free(mv_l[i]); free(mv_l); mv_l = 0; mv_n = mv_max = 0; perso_tex_oublier(); }

static void habitants_charger(void) {
	const char *civ[4] = {"data/homme.mkm", "data/femme.mkm", "data/garcon.mkm", "data/vendeuse.mkm"};
	const char *civ_loin[4] = {"data/homme_loin.mkm", "data/femme_loin.mkm", "data/garcon_loin.mkm", "data/vendeuse_loin.mkm"};
	const char *civ_hd[4] = {"data/homme_hd.mkm", "data/femme_hd.mkm", "data/garcon_hd.mkm", "data/vendeuse_hd.mkm"};
	const char *civ_v10[4] = {"data/homme_v10.mkm", "data/femme_v10.mkm", "data/garcon_v10.mkm", "data/vendeuse_v10.mkm"};   /* v1.0 : remodelés dans Blender, prioritaires (l'_hd n'est alors pas chargé : mémoire) */   /* v0.9 : de près */
	/* v1.0 : chaîne de détail tirée des modèles _v10 : _v10 (< 9 m), _v10_moyen (9-16 m), _v10_loin (> 16 m).
	   Si elle est complète, les anciens _loin ne sont pas chargés (mémoire) ; sinon tout marche comme avant. */
	const char *civ_moy[4] = {"data/homme_v10_moyen.mkm", "data/femme_v10_moyen.mkm", "data/garcon_v10_moyen.mkm", "data/vendeuse_v10_moyen.mkm"};
	const char *civ_vl[4] = {"data/homme_v10_loin.mkm", "data/femme_v10_loin.mkm", "data/garcon_v10_loin.mkm", "data/vendeuse_v10_loin.mkm"};
	for (int i = 0; i < 4; i++) if (modele_charger(&mod_civ[nb_mod_civ], civ[i]) == 0) {
		Modele *b = &mod_civ[nb_mod_civ], *q = &mod_civ_hd[nb_mod_civ];
		int v10 = modele_charger(q, civ_v10[i]) == 0;
		if ((v10 || modele_charger(q, civ_hd[i]) == 0) && q->nb_clips == b->nb_clips) b->proche = q; else v10 = 0;
		if (!(v10 && lod_v10(q, civ_moy[i], civ_vl[i]))) modele_charger_loin(b, civ_loin[i]); else modele_alleger(b);
		clips_civil(b, &cc[nb_mod_civ]); nb_mod_civ++; }
	if (nb_mod_civ == 4 && modele_charger(&mod_civ[4], "data/fille.mkm") == 0) {   /* v1.4 : fillette (Merveille, Grâce) ; à défaut, le garçon */
		modele_charger_loin(&mod_civ[4], "data/fille_loin.mkm"); clips_civil(&mod_civ[4], &cc[4]); nb_mod_civ = 5; }
	enfants_charger();
}
static void vehicules_charger(void) {   /* véhicules que la mission 19 n'utilise pas */
	/* v1.5 : Honda de l'APK et véhicules militaires libres (outils/vehicules_libres.sh) */
	honda_ok = modele_charger(&mod_honda, "data/honda.mkm") == 0 && (so_ok || (nb_tenues && modele_charger(&mod_pilote, "data/pilote_m23_sable.mkm") == 0) || modele_charger(&mod_pilote, "data/pilote_m23.mkm") == 0);
	if (honda_ok) { modele_charger_loin(&mod_honda, "data/honda_loin.mkm"); clip_h_r = modele_clip(&mod_honda, "Rouler"); clip_h_c = modele_clip(&mod_honda, "Chute"); if (!so_ok) { clip_p_r = modele_clip(&mod_pilote, "Rouler"); clip_p_c = modele_clip(&mod_pilote, "Chute"); } }   /* so_ok : les motards sont dans soldats.bin */
	jeep_ok = modele_charger(&mod_jeep, "data/jeep_fardc.mkm") == 0; if (jeep_ok) clip_j_r = modele_clip(&mod_jeep, "Rouler");
	barque_ok = modele_charger(&mod_barque, "data/barque.mkm") == 0;   /* v1.6 : mission 13 */
	moto_ok = !honda_ok && ((nb_tenues && modele_charger(&mod_moto, "data/moto_m23_sable.mkm") == 0) || modele_charger(&mod_moto, "data/moto_m23.mkm") == 0); if (moto_ok) { clip_moto_r = modele_clip(&mod_moto, "Rouler"); int c = modele_clip(&mod_moto, "Chute"); clip_moto_c = (c != clip_moto_r) ? c : -1; }
}
static int mv_partis;   /* habitants et véhicules hors de la mémoire */
static void habitants_ranger(void) {
	if (mv_partis) return; mv_partis = 1; nb_persos = 0;
	for (int i = 0; i < 6; i++) { mv_modele(&mod_civ[i], 0); mv_modele(&mod_civ_hd[i], 0); } for (int i = 0; i < NB_TENUES_ENFANT; i++) mv_modele(&tenue_enfant[i], 0);
	mv_modele(&mod_honda, 0); mv_modele(&mod_pilote, 0); mv_modele(&mod_jeep, 0); mv_modele(&mod_barque, 0); mv_modele(&mod_moto, 0); mv_rendre();
	memset(mod_civ, 0, sizeof mod_civ); memset(mod_civ_hd, 0, sizeof mod_civ_hd); memset(tenue_enfant, 0, sizeof tenue_enfant); memset(tenue_enfant_ok, 0, sizeof tenue_enfant_ok); nb_mod_civ = 0;
	memset(&mod_honda, 0, sizeof mod_honda); memset(&mod_pilote, 0, sizeof mod_pilote); memset(&mod_jeep, 0, sizeof mod_jeep); memset(&mod_barque, 0, sizeof mod_barque); memset(&mod_moto, 0, sizeof mod_moto); honda_ok = jeep_ok = barque_ok = moto_ok = 0;
}
static void habitants_revenir(void) { if (!mv_partis) return; mv_partis = 0; habitants_charger(); vehicules_charger(); sceKernelDcacheWritebackAll(); }
