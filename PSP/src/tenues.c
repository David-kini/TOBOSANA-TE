/* tenues.c : combattants du M23 habillés différemment (24/12, demande de dev : « avec singlet et chapeau de soldat, d'autres sans chapeau, d'autres seulement en pantalon »). Inclus par main.c.
   Le treillis M23 est couleur sable et brun : on ne les confond plus avec les FARDC (treillis vert, béret rouge).
   Chaque fichier contient les deux armes (glb_vers_psp.py --armes) ; les animations sont celles de m23.mkm (fusil) et de m23_machette.mkm.
   Construction : outils/m23_tenues.sh. Revenir en arrière : enlever data/m23_t*.mkm, les M23 d'avant reviennent. */
#define NB_TENUES 4
static const char *const TENUE_FICHIER[NB_TENUES] = {"uniforme", "singlet_chapeau", "singlet", "torse"};
static const int TENUE_PART[NB_TENUES] = {20, 32, 24, 24};   /* sur 100 combattants */
static Modele tenues[NB_TENUES][2][3];   /* tenue, arme (0 fusil, 1 machette), distance (près, moyen, loin) */
static Modele tenue_loin[NB_TENUES][2];   /* 27/12 : silhouette au-delà de 30 m */
static int nb_tenues;

static void tenues_charger(void) {
	const Modele *deja[NB_TENUES * 3]; int n = 0;
	for (int i = 0; i < NB_TENUES; i++) {
		int bon = 1;
		for (int d = 0; d < 3 && bon; d++) {
			char f[64]; snprintf(f, sizeof f, "data/m23_t_%s%s.mkm", TENUE_FICHIER[i], d == 0 ? "" : d == 1 ? "_moyen" : "_loin");
			bon = modele_charger_tenue(&tenues[nb_tenues][0][d], f, &mod_m23, deja, n) == 0;
			if (bon) deja[n++] = &tenues[nb_tenues][0][d];
		}
		if (!bon) break;
		char fs[64]; snprintf(fs, sizeof fs, "data/m23_t_%s_silhouette.mkm", TENUE_FICHIER[i]); int sil = modele_charger_tenue(&tenue_loin[nb_tenues][0], fs, &mod_m23, deja, n) == 0; tenue_loin[nb_tenues][1] = tenue_loin[nb_tenues][0];
		for (int a = 0; a < 2; a++) {
			Modele *q = tenues[nb_tenues][a];
			for (int d = 0; d < 3; d++) { if (a) { q[d] = tenues[nb_tenues][0][d]; q[d].clips = mod_m23m.clips; q[d].nb_clips = mod_m23m.nb_clips; } q[d].loin = q[d].proche = q[d].moyen = 0; q[d].arme = a + 1; }
			q[0].proche = &q[0]; q[0].moyen = &q[1]; q[1].loin = &q[2]; if (sil) { Modele *s = &tenue_loin[nb_tenues][a]; if (a) { s->clips = mod_m23m.clips; s->nb_clips = mod_m23m.nb_clips; } s->arme = a + 1; q[2].loin = s; }
		}
		nb_tenues++;
	}
}
/* modèle d'un combattant : sa tenue est tirée au sort à sa création et ne change plus (il peut changer d'arme) */
static void tenue_tirer(Perso *p) {
	if (so_ok) { p->k_tenue = so_allure_m23(); return; }
	if (!nb_tenues) return;
	int r = rand() % 100, i = 0; while (i < nb_tenues - 1 && r >= TENUE_PART[i]) r -= TENUE_PART[i++];
	p->k_tenue = i;
}
static Modele *m23_modele(const Perso *p, int machette) {
	if (so_ok) return &so[SO_M23 + p->k_tenue % (NB_ALLURES - SO_M23)][machette][0];
	if (!nb_tenues || (machette && !mod_m23m.nb_parties)) return machette ? &mod_m23m : &mod_m23;
	return tenues[p->k_tenue][machette];
}
