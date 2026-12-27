/* ville.c (inclus par main.c) : 24/12, demande de dev : « on doit sentir que c'est une ville », plus d'enfants et d'habitants, certains fuient, d'autres sont touchés, scènes de guerre.
   1. La foule : habitants qui vivent autour de Patrick (marche, enfants qui jouent), puis fuient, se cachent dans les maisons ouvertes, ou tombent sous les balles perdues.
      Elle a son propre tableau : elle ne prend aucune place aux personnages des missions et ne compte ni dans leurs objectifs, ni dans leurs échecs.
   2. Patrick relève un adulte blessé en restant 2 s à côté de lui.
   3. La bataille autour : rafales au loin, obus qui tombent à distance, feux.
   Règle gardée : aucun enfant n'est jamais touché, ni visé. Une balle qui passe près d'un enfant le fait fuir, c'est tout. */
#define FOULE_MAX 28
#define FOULE_VUE 14       /* habitants dessinés en même temps, au plus (fluidité) */
#define FOULE_VUE_MIN 4    /* quand l'image ralentit, les plus lointains ne sont plus dessinés, jusqu'à ce nombre */
/* par mission : habitants autour de Patrick, intensité de la bataille (0 à 3), maisons ouvertes sur la carte */
typedef struct { int foule, guerre, maisons; } Ville;
static const Ville villes[M_DL + 1] =   /* la dernière case (mission téléchargée) reste à zéro : ses habitants sont décrits dans sa mission.dat */
	 {{0, 0, 0}, {22, 1, 16}, {20, 3, 16}, {16, 2, 16}, {20, 2, 16}, {0, 0, 0}, {0, 1, 0}, {0, 0, 5}, {0, 1, 0}, {16, 2, 4}, {20, 1, 0}, {28, 3, 18}, {8, 1, 5}, {22, 2, 12}, {0, 0, 0}, {0, 0, 0}, {0, 0, 0}, {18, 0, 0}, {0, 2, 0}, {0, 3, 0}};
enum { H_LIBRE, H_VIE, H_FUITE, H_CACHE, H_BLESSE, H_MORT };
typedef struct { Perso p; int etat, chef, rang, maison, passe; float bx, bz, dir, dir_t, cote, danger_t, dx, dz, attente, soin, reste; } Hab;
static Hab foule[FOULE_MAX]; static int secourus, ville_feux, nb_panaches; static float panaches[5][3], conseil_t; static float ville_t, foule_cd, victime_cd, obus_cd, poste_cd;
typedef struct { float x, y, z, a, cd; int n; } Poste; static Poste postes[3];
static struct { int h, n; float cd, x, z; } rafale_v;   /* rafale en cours sur un habitant adulte */

static int est_enfant(const Perso *p) { return (int)p->vit == 2 || (int)p->vit == 4; }
static int foule_vue = FOULE_VUE; static float vue_cd, vue_essai = 5;   /* nombre dessiné, réglé en continu sur les images par seconde */
static void foule_regler(float dt) {
	if ((vue_cd -= dt) > 0) return;
	if (ips_lisse < 55) { if (foule_vue > FOULE_VUE_MIN) { foule_vue -= foule_vue > 9 ? 2 : 1; vue_essai = vue_essai < 20 ? vue_essai + 2 : 20; } vue_cd = 0.7f; }
	else if (ips_lisse > 58.5f && foule_vue < FOULE_VUE) { foule_vue++; vue_cd = vue_essai; }
}
#ifdef TEST_MESURE   /* mesurer séparément : -DTEST_MESURE={foule,guerre,maisons} */
#define villes villes_test
static const Ville villes_test[M_DL + 1] = {[TEST_MISSION] = TEST_MESURE};
#endif
static int guerre_niveau(void) { return K12(camp.mission) && !balade ? villes[camp.mission].guerre : 0; }
static float jusqu_a(float ax, float az, float bx, float bz) { return sqrtf((ax - bx) * (ax - bx) + (az - bz) * (az - bz)); }
static int hors_du_camp(float x, float z);   /* partie_camp.c : les réfugiés restent derrière la clôture */
static int sol_libre(float x, float z, float r) {
	if (fabsf(x) > monde_demi - 7 || fabsf(z) > monde_demi - 7 || (k12_lac && monde_sol(x, z) < LAC_Y - 0.25f)) return 0;
	float a = x, b = z; monde_pousser(&a, &b, r); return fabsf(a - x) + fabsf(b - z) < 0.12f;
}
static void ville_reset(void) {
	memset(foule, 0, sizeof foule); memset(postes, 0, sizeof postes); rafale_v.n = 0; ville_t = 0; foule_cd = 0; victime_cd = 6; obus_cd = 7; poste_cd = 2; secourus = 0; ville_feux = 0; nb_panaches = 0; conseil_t = 0; foule_vue = FOULE_VUE; vue_cd = 2; vue_essai = 5;
}
/* maisons ouvertes : choisies au chargement de la carte ; ni celle de la mission 03, ni celles qui brûlent */
static void ville_maisons(int carte) {
	static float ex[70][2]; int n = 0, nb = 0;
	for (int m = 1; m <= NB_MISSIONS; m++) if (!strcmp(info[m].mkw, info[carte].mkw) && villes[m].maisons > nb) nb = villes[m].maisons;
	if (!carte || !nb) return;
	ex[n][0] = MAISON_X; ex[n++][1] = MAISON_Z;
	FILE *f = fopen(contenu_data(info[carte].feux), "rb");
	if (f) { char t[4]; u32 k = 0; fread(t, 1, 4, f); fread(&k, 4, 1, f); float v[5]; for (u32 i = 0; i < k && n < 70 && fread(v, 4, 5, f) == 5; i++) { ex[n][0] = v[0]; ex[n++][1] = v[2]; } fclose(f); }
	monde_maisons_ouvrir(nb, ex, n);
}

/* ---- la foule */
static Hab *hab_creer(int modele, float x, float z, int chef, int rang) {
	Hab *h = 0; for (int i = 0; i < FOULE_MAX && !h; i++) if (!foule[i].etat) h = &foule[i];
	if (!h) return 0;
	if (modele >= nb_mod_civ) modele = 0;
	memset(h, 0, sizeof *h); Perso *p = &h->p; p->type = T_CIVIL; p->m = &mod_civ[modele]; p->vit = modele; p->pv = 40; p->x = p->ox = x; p->z = p->oz = z; monde_pousser(&p->x, &p->z, 0.32f); p->y = monde_sol(p->x, p->z);
	p->a = alea() * 6.28f; p->t = alea() * 4; p->clip = p->clip_ant = cc[modele].attente; p->taille = est_enfant(p) ? 0.86f + alea() * 0.24f : 0.95f + alea() * 0.10f;
	enfant_varier(p, modele); if (p->k_h > 0) p->taille = 0.97f + alea() * 0.06f;
	h->etat = H_VIE; h->chef = chef; h->rang = rang; h->maison = -1; h->bx = p->x; h->bz = p->z; h->cote = alea() < 0.5f ? 1 : -1; h->danger_t = 99; h->attente = alea() * 3;
	return h;
}
static int foule_nombre(void) { int n = 0; for (int i = 0; i < FOULE_MAX; i++) n += foule[i].etat != 0; return n; }
static int danger_partout(void) { return guerre_niveau() >= 2 && !k12_fini && (ville_t > 3 || camp.mission != 9); }
static void famille_creer(int debut) {   /* un adulte et ses enfants, ou des enfants qui jouent ; hors de la vue de Patrick */
	float x = 0, z = 0; int ok = 0;
	for (int e = 0; e < 14 && !ok; e++) {
		float a = alea() < 0.62f ? patrick->a + (alea() - 0.5f) * 2.2f : alea() * 6.2832f, d = debut ? 9 + alea() * 42 : 30 + alea() * 36;   /* surtout du côté où il va */ x = patrick->x + sinf(a) * d; z = patrick->z + cosf(a) * d;
		if (!sol_libre(x, z, 0.6f) || monde_maison_ici(x, z, 0.5f) >= 0 || hors_du_camp(x, z)) continue;
		float ux = ov[0] - oe[0], uz = ov[2] - oe[2], av = (x - oe[0]) * ux + (z - oe[2]) * uz;
		if (!debut && av > 0 && d < 50 && monde_vue_libre(oe[0], oe[1], oe[2], x, monde_sol(x, z) + 1.2f, z)) continue;   /* pas d'apparition sous ses yeux */
		ok = 1;
	}
	if (!ok) return;
	static const int ADULTES[5] = {1, 0, 3, 1, 0}; int seuls = !danger_partout() && alea() < 0.22f, n = seuls ? 3 : alea() < 0.72f ? 1 + (alea() < 0.45f) : 0, chef = -1;
	if (!seuls) { Hab *h = hab_creer(ADULTES[(int)(alea() * 4.99f)], x, z, -1, 0); if (!h) return; chef = h - foule; if (danger_partout()) h->danger_t = 0; }
	for (int i = 0; i < n; i++) { Hab *h = hab_creer(alea() < 0.5f ? 4 : 2, x + (i - 1) * 0.8f, z - 0.9f, chef, i + 1); if (h && danger_partout()) h->danger_t = 0; }
}
/* un pas vers un point : évite les murs en essayant des directions de plus en plus écartées, passe par les portes */
static float hab_aller(Hab *h, float tx, float tz, float v, float dt) {
	Perso *p = &h->p; float reste = jusqu_a(p->x, p->z, tx, tz); if (reste < 0.35f) return reste;
	h->dir_t -= dt;
	if (h->dir_t <= 0) {
		float gx = tx, gz = tz; h->passe = monde_maison_passage(p->x, p->z, &gx, &gz);
		h->dir_t = 0.22f + alea() * 0.1f; float a0 = angle_vers(gx - p->x, gz - p->z), l = jusqu_a(p->x, p->z, gx, gz); h->dir = a0; if (l > 1.2f) l = 1.2f;
		static const float E[8] = {0, 0.45f, -0.45f, 0.95f, -0.95f, 1.5f, -1.5f, 2.3f};
		for (int k = 0; k < 8; k++) { float a = a0 + E[k] * h->cote; if (sol_libre(p->x + sinf(a) * l, p->z + cosf(a) * l, 0.28f)) { h->dir = a; if (k >= 1 && (k & 1) == 0) h->cote = -h->cote; break; } }
	}
	tourner_vers(p, h->dir, 8, dt);
	float ec = fabsf(ecart_angle(p->a, h->dir)); if (ec > 1.0f) v *= 0.35f;
	p->x += sinf(p->a) * v * dt; p->z += cosf(p->a) * v * dt; monde_pousser(&p->x, &p->z, 0.28f); p->y = monde_sol(p->x, p->z);
	return reste;
}
static int maison_occupants(int m) { int n = 0; for (int i = 0; i < FOULE_MAX; i++) if (foule[i].etat && foule[i].maison == m && foule[i].chef < 0) n++; return n; }
static void hab_fuir(Hab *h) {   /* choisit où courir : une maison ouverte, ou loin du danger */
	Perso *p = &h->p; h->maison = -1; h->attente = 9 + alea() * 6;
	if (alea() < 0.35f) {
		int m = -1; float dm = 45; for (int i = 0; i < monde_nb_maisons(); i++) { const Maison *q = monde_maison(i); float d = jusqu_a(p->x, p->z, q->cx, q->cz); if (d < dm && maison_occupants(i) < 2) { dm = d; m = i; } }
		if (m >= 0) { int q = maison_occupants(m); h->maison = m; monde_maison_point(m, (monde_maison(m)->xd > 0 ? -1 : 1) * (q ? -0.45f : 0.30f + alea() * 0.1f), q ? -0.75f : -0.1f - alea() * 0.2f, &h->bx, &h->bz);   /* chacun son coin */ h->attente = 25; return; }
	}
	if (danger_partout() || h->danger_t > 4) {   /* la bataille est partout : ils traversent les rues dans tous les sens, souvent devant Patrick */
		for (int e = 0; e < 8; e++) { float b = patrick->a + (alea() - 0.5f) * (alea() < 0.7f ? 1.5f : 6.2f), d = 12 + alea() * 30, x = patrick->x + sinf(b) * d, z = patrick->z + cosf(b) * d; if (jusqu_a(x, z, p->x, p->z) > 12 && sol_libre(x, z, 0.5f) && monde_maison_ici(x, z, 0.4f) < 0) { h->bx = x; h->bz = z; return; } }
	}
	float a = angle_vers(p->x - h->dx, p->z - h->dz);
	for (int e = 0; e < 8; e++) { float b = a + (alea() - 0.5f) * (1.2f + e * 0.7f), d = 20 + alea() * 25, x = p->x + sinf(b) * d, z = p->z + cosf(b) * d; if (sol_libre(x, z, 0.5f) && monde_maison_ici(x, z, 0.4f) < 0) { h->bx = x; h->bz = z; return; } }
	h->bx = p->x + (alea() - 0.5f) * 20; h->bz = p->z + (alea() - 0.5f) * 20;
}
static void ville_alerte(float x, float z, float rayon) {   /* coup de feu ou explosion : appelé par alerter() */
	for (int i = 0; i < FOULE_MAX; i++) { Hab *h = &foule[i]; if (!h->etat || h->etat >= H_BLESSE || jusqu_a(h->p.x, h->p.z, x, z) > rayon) continue; h->dx = x; h->dz = z; h->danger_t = 0; }
}
static void hab_tomber(Hab *h, int mort) {   /* adultes seulement */
	if (!h->etat || h->etat >= H_BLESSE || est_enfant(&h->p)) return;
	h->etat = mort ? H_MORT : H_BLESSE; h->attente = mort ? 0 : 60; h->soin = 0; h->p.etat = E_MORT; h->p.sang_t = 0; jouer(&h->p, cc[(int)h->p.vit].chute);
	impact(h->p.x, h->p.y + 1.1f, h->p.z, 1);
	if (!mort) { h->p.etat = E_PEUR; dire(VOIX_SECOURS, h->p.x, h->p.z, 3.0f); if (jusqu_a(h->p.x, h->p.z, patrick->x, patrick->z) < 45 && message_t <= 0 && conseil_t <= 0) { conseil_t = 25; annoncer("Un habitant est blessé : reste près de lui pour le relever.", 3); } }
}
/* balle de (ax, az) vers (bx, bz) : renvoie 1 et le point touché si elle atteint un habitant */
static int ville_balle(float ax, float az, float *bx, float *by, float *bz, int de_patrick) {
	if (camp.mission == 19) return de_patrick ? b_fig_balle(ax, az, bx, by, bz) : 0;   /* bataille.c : les soldats du lointain */
	float sx = *bx - ax, sz = *bz - az, L = sqrtf(sx * sx + sz * sz) + 1e-3f; Hab *t = 0; float tu = 1e9f; int enfant = 0;
	for (int i = 0; i < FOULE_MAX; i++) {
		Hab *h = &foule[i]; if (!h->etat || h->etat >= H_BLESSE) continue;
		float qx = h->p.x - ax, qz = h->p.z - az, u = (qx * sx + qz * sz) / L; if (u < 0.6f || u > L + 0.5f || fabsf(qx * sz - qz * sx) / L > (de_patrick ? 0.33f : 0.45f)) continue;
		if (est_enfant(&h->p)) { enfant = 1; h->dx = ax; h->dz = az; h->danger_t = 0; continue; }
		if (u < tu) { tu = u; t = h; }
	}
	if (enfant && de_patrick) annoncer("Ne tire pas ! Il y a des enfants.", 2);
	if (!t || alea() > (de_patrick ? 0.5f : 0.35f) || !monde_vue_libre(ax, patrick->y + 1.3f, az, t->p.x, t->p.y + 1.2f, t->p.z)) return 0;
	*bx = t->p.x; *bz = t->p.z; *by = t->p.y + 1.2f; hab_tomber(t, alea() < 0.4f);
	if (de_patrick) { civils_touches++; annoncer("Attention ! Tu as touché un habitant.", 3); }
	return 1;
}
static void ville_souffle(float x, float y, float z, int de_patrick) {
	ville_alerte(x, z, 45); if (camp.mission == 19) b_fig_souffle(x, z, de_patrick);
	for (int i = 0; i < FOULE_MAX; i++) {
		Hab *h = &foule[i]; if (!h->etat || h->etat >= H_BLESSE || est_enfant(&h->p)) continue; float d = jusqu_a(h->p.x, h->p.z, x, z);
		if (d > 5.5f || !monde_vue_libre(x, y + 0.5f, z, h->p.x, h->p.y + 1.0f, h->p.z)) continue;
		hab_tomber(h, d < 2.6f || alea() < 0.3f); if (de_patrick) { civils_touches++; annoncer("Attention ! Tu as touché un habitant.", 3); }
	}
}
static void hab_maj(Hab *h, float dt) {
	Perso *p = &h->p; ClipsCivil *c = &cc[(int)p->vit]; p->t += dt; if (p->melange > 0) { p->melange -= dt * 3.6f; p->t_ant += dt; }
	if (h->etat == H_MORT) { p->sang_t += dt; return; }
	if (h->etat == H_BLESSE) {
		{ float T = clip_duree(p->m, c->chute), u = T * (0.80f + 0.07f * sinf(p->sang_t * 1.7f)); if (p->t > u) p->t = u; }   /* à terre, il essaie de se relever */
		p->sang_t += dt; h->attente -= dt; if (h->attente <= 0) { h->etat = H_MORT; p->etat = E_MORT; return; }
		if (patrick->etat != E_MORT && jusqu_a(p->x, p->z, patrick->x, patrick->z) < 2.2f) {
			h->soin += dt;
			if (h->soin > 2.0f) { h->etat = H_FUITE; p->etat = E_CALME; h->danger_t = 0; h->dx = patrick->x; h->dz = patrick->z; hab_fuir(h); secourus++; char b[64]; sprintf(b, "Habitant relevé. Habitants secourus : %d", secourus); annoncer(b, 3); }
		} else h->soin = 0;
		return;
	}
	h->danger_t += dt; Hab *chef = h->chef >= 0 ? &foule[h->chef] : 0; if (chef && !chef->etat) { h->chef = -1; chef = 0; }
	int peur = h->danger_t < 11 || danger_partout();
	if (h->etat == H_VIE && peur) { h->etat = H_FUITE; if (!chef) hab_fuir(h); if (alea() < 0.25f) dire(alea() < 0.5f ? VOIX_BOKIMA : VOIX_SECOURS, p->x, p->z, 3.0f); }
	if (h->etat != H_VIE && !peur) { h->etat = H_VIE; h->maison = -1; h->bx = p->ox = p->x; h->bz = p->oz = p->z; h->attente = 2; }
	if (chef) {   /* un enfant ne quitte pas son parent */
		float a = chef->p.a + (h->rang == 1 ? 2.6f : 3.7f), r = 0.95f + 0.25f * h->rang, tx = chef->p.x + sinf(a) * r, tz = chef->p.z + cosf(a) * r;
		int parent_tombe = chef->etat >= H_BLESSE, cache = chef->etat == H_CACHE;
		if (parent_tombe || cache) { tx = chef->p.x + (h->rang == 1 ? 0.75f : -0.75f); tz = chef->p.z + 0.35f; }
		float d = jusqu_a(p->x, p->z, tx, tz);
		if (!peur && !parent_tombe) {   /* au calme : il joue autour */
			float w = ville_t * 0.9f + h->rang * 2.4f + h->chef; tx = chef->p.x + sinf(w) * 2.6f; tz = chef->p.z + cosf(w * 0.8f) * 2.6f;
			d = hab_aller(h, tx, tz, d > 4 ? 3.2f : 2.1f, dt); jouer(p, d > 0.4f ? c->course : c->attente); return;
		}
		if (d > 0.6f) { d = hab_aller(h, tx, tz, d > 3 ? 5.0f : 4.0f, dt); jouer(p, c->course); }
		else { if (chef->etat == H_FUITE) jouer(p, c->course); else { tourner_vers(p, angle_vers(chef->p.x - p->x, chef->p.z - p->z), 5, dt); jouer(p, c->peur); } }
		return;
	}
	if (h->etat == H_VIE) {
		h->attente -= dt;
		if (est_enfant(p)) {   /* enfants sans parent à côté : ils se courent après */
			float w = ville_t * 1.1f + h->rang * 2.1f, d = hab_aller(h, p->ox + sinf(w) * 3.4f, p->oz + sinf(w * 1.3f + 1) * 3.4f, 2.7f, dt); jouer(p, d > 0.4f ? c->course : c->attente); return;
		}
		if (h->attente <= 0) { h->attente = 5 + alea() * 9; if (alea() < 0.65f) for (int e = 0; e < 5; e++) { float x = p->x + (alea() - 0.5f) * 30, z = p->z + (alea() - 0.5f) * 30; if (sol_libre(x, z, 0.5f) && monde_maison_ici(x, z, 0.3f) < 0) { h->bx = x; h->bz = z; break; } } }
		if (jusqu_a(p->x, p->z, h->bx, h->bz) > 0.7f) { hab_aller(h, h->bx, h->bz, 1.25f, dt); jouer(p, c->marche); } else jouer(p, c->attente);
		return;
	}
	if (h->etat == H_CACHE) {
		h->attente -= dt; float x, z; monde_maison_porte(h->maison, 0, &x, &z); tourner_vers(p, angle_vers(x - p->x, z - p->z), 4, dt); jouer(p, c->peur);
		if (h->attente <= 0) { h->etat = H_FUITE; hab_fuir(h); h->maison = -1; } return;
	}
	/* fuite */
	h->attente -= dt; float d = hab_aller(h, h->bx, h->bz, est_enfant(p) ? 4.0f : 4.4f, dt); jouer(p, ((int)(h - foule) % 3) == 0 ? c->panique : c->course);
	if (d < 0.9f) { if (h->maison >= 0) { h->etat = H_CACHE; h->attente = 18 + alea() * 22; } else hab_fuir(h); }
	else if (h->attente <= 0) hab_fuir(h);
}

/* ---- la bataille autour de la ville */
static void son_place(int son, float x, float z, float vol, float portee) {
	float dx = x - patrick->x, dz = z - patrick->z, d = sqrtf(dx * dx + dz * dz), rx = -cosf(patrick->a), rz = sinf(patrick->a); vol *= 1 - d / portee; if (vol > 0.02f) son_jouer(son, vol, -(dx * rx + dz * rz) / (d + 0.1f));
}
static void obus_tomber(float x, float z) {
	float y = monde_sol(x, z), d = jusqu_a(x, z, patrick->x, patrick->z);
	int k = 0; for (int i = 1; i < MAX_BOUMS; i++) if (boums[i].t <= 0) { k = i; break; } else if (boums[i].t > boums[k].t) k = i;
	boums[k] = (Boum){x, y, z, 0.001f, 1.9f}; feu_explosion(x, y, z, 1.9f); son_place(SON_BOUM, x, z, 1.0f, 95); { float s = 0.75f * (1 - d / 60); if (s > secousse) secousse = s; }
	for (int i = 0, n = 0; i < MAX_PARTS && n < 34; i++) if (parts[i].vie <= 0) { Part *p = &parts[i]; n++; float a = alea() * 6.2832f, v = 1.5f + alea() * 5; p->x = x; p->y = y + 0.3f; p->z = z; p->vx = cosf(a) * v; p->vz = sinf(a) * v; p->vy = 2 + alea() * 7; p->vie = 0.7f + alea() * 0.7f; p->c = n % 3 == 0 ? 0xff3070d0 : n % 3 == 1 ? 0xff4a6080 : 0xff5a7aa8; }
	for (int i = 0; i < 4; i++) feu_poussiere(x + (alea() - 0.5f) * 3, y + alea() * 1.5f, z + (alea() - 0.5f) * 3, (alea() - 0.5f) * 2.5f, (alea() - 0.5f) * 2.5f, 0x506070);
	if (ville_feux < 8 && alea() < 0.5f && sol_libre(x, z, 0.8f)) { int f = feu_ajouter(x, y, z, 0.8f + alea() * 0.5f, 1.3f + alea()); if (f >= 0) { ville_feux++; feu_eteindre(f, 45); } }
	alerter(x, z, 0); ville_souffle(x, y, z, 0);
}
/* toits en feu dans le quartier : on voit les fumées de loin, et de quel côté ça brûle */
static void incendies(int n) {
	Boite b; int nb = monde_boite(0, &b);
	for (int e = 0; e < 400 && n > 0; e++) {
		monde_boite(rand() % nb, &b); if (e < 200 && (n & 1) && fabsf(ecart_angle(patrick->a, angle_vers(b.cx - patrick->x, b.cz - patrick->z))) > 0.7f) continue;   /* une sur deux devant lui */ float d = jusqu_a(b.cx, b.cz, patrick->x, patrick->z);
		if (b.h < 3.2f || b.h > 7 || b.hx < 2.2f || b.hz < 2.2f || d < 34 || d > 90 || monde_maison_ici(b.cx, b.cz, 3) >= 0 || jusqu_a(b.cx, b.cz, MAISON_X, MAISON_Z) < 9) continue;
		int bon = 1; for (int i = 0; i < nb_persos && bon; i++) if (persos[i].type == T_CIVIL && jusqu_a(persos[i].x, persos[i].z, b.cx, b.cz) < 9) bon = 0;
		if (bon && feu_ajouter(b.cx, monde_sol(b.cx, b.cz) + b.h * 0.72f, b.cz, 2.0f, 3.2f) >= 0) { n--; if (nb_panaches < 5) { float *p = panaches[nb_panaches++]; p[0] = b.cx; p[1] = monde_sol(b.cx, b.cz) + b.h; p[2] = b.cz; } }
	}
}
/* grandes fumées noires au-dessus des toits en feu : 11 bouffées qui montent, s'élargissent et penchent avec le vent */
static void ville_panaches(float ex, float ez, float dx, float dz) {
	sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0); sceGuDisable(GU_TEXTURE_2D);
	for (int i = 0; i < nb_panaches; i++) {
		const float *q = panaches[i]; float qx = q[0] - ex, qz = q[2] - ez, d = sqrtf(qx * qx + qz * qz); if (qx * dx + qz * dz < -15) continue;
		float voile = d / vue_m; if (voile > 0.85f) voile = 0.85f; float loin = d > vue_m * 1.15f ? 0 : 1; if (!loin) continue;
		for (int k = 0; k < 11; k++) {
			float u = fmodf(k / 11.0f + temps_scene * 0.045f, 1.0f), h = u * 32, r = 2.2f + u * 8.0f, x = q[0] + u * u * 11 + sinf(u * 9 + i * 2) * 0.9f, z = q[2] + u * u * 5 + cosf(u * 7 + i) * 0.9f, y = q[1] + h, a = (u < 0.1f ? u * 10 : 1) * (1 - u) * 235;
			int g = 30 + (int)(u * 50); int cr = g + (int)(((brume_v & 255) - g) * voile), cv = g + (int)(((brume_v >> 8 & 255) - g) * voile), cb = g + (int)(((brume_v >> 16 & 255) - g) * voile);
			u32 c = (u32)a << 24 | cb << 16 | cv << 8 | cr, bord = c & 0xffffff; SommetC *v = sceGuGetMemory(24 * sizeof(SommetC));
			for (int j = 0; j < 8; j++) { float a0 = j * 0.785398f + k, a1 = a0 + 0.785398f; v[j * 3] = (SommetC){c, x, y, z}; v[j * 3 + 1] = (SommetC){bord, x - dz * cosf(a0) * r, y + sinf(a0) * r, z + dx * cosf(a0) * r}; v[j * 3 + 2] = (SommetC){bord, x - dz * cosf(a1) * r, y + sinf(a1) * r, z + dx * cosf(a1) * r}; }
			sceGuDrawArray(GU_TRIANGLES, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D, 24, 0, v);
		}
	}
}
static void guerre_maj(float dt) {
	int g = guerre_niveau(); if (!g || k12_fini) return;
	if (ville_feux == 0) { ville_feux = 1; if (villes[camp.mission].foule) incendies(g == 1 ? 1 : g + 1); }
	float rythme = difficulte == 0 ? 1.3f : difficulte == 2 ? 0.75f : 1.0f;
	/* rafales au loin : traçantes au-dessus des toits et entre les maisons */
	poste_cd -= dt;
	if (poste_cd <= 0) {
		poste_cd = (g == 3 ? 1.2f + alea() * 2 : g == 2 ? 2.2f + alea() * 4 : 5 + alea() * 9) * rythme;
		for (int i = 0; i < g; i++) if (postes[i].n <= 0) { Poste *q = &postes[i]; float a = alea() * 6.2832f, d = 48 + alea() * 42; q->x = patrick->x + sinf(a) * d; q->z = patrick->z + cosf(a) * d; q->y = monde_sol(q->x, q->z) + (alea() < 0.35f ? 5.5f : 1.6f); q->a = a + (alea() < 0.5f ? 1.57f : -1.57f) + (alea() - 0.5f); q->n = 4 + rand() % 7; q->cd = 0; break; }
	}
	for (int i = 0; i < 3; i++) if (postes[i].n > 0 && (postes[i].cd -= dt) <= 0) {
		Poste *q = &postes[i]; q->cd = 0.10f + alea() * 0.05f; q->n--; float a = q->a + (alea() - 0.5f) * 0.12f;
		ajouter_trace(q->x, q->y, q->z, q->x + sinf(a) * 45, q->y + 1.5f + alea() * 5, q->z + cosf(a) * 45, i & 1 ? 0xa060c0a0 : 0xa040a0ff); son_place(SON_TIR_LOIN, q->x, q->z, 0.55f, 125);
	}
	if (cine_actif) return;
	/* obus : devant Patrick mais à distance ; jamais près d'un personnage de la mission */
	obus_cd -= dt;
#ifdef TEST_OBUS
	obus_cd -= dt * TEST_OBUS;
#endif
	if (obus_cd <= 0) {
		obus_cd = (g == 3 ? 9 + alea() * 7 : g == 2 ? 15 + alea() * 11 : 38 + alea() * 20) * rythme;
		for (int e = 0; e < 8; e++) {
			float a = patrick->a + (alea() - 0.5f) * 2.0f, d = 24 + alea() * 30, x = patrick->x + sinf(a) * d, z = patrick->z + cosf(a) * d; int bon = fabsf(x) < monde_demi - 8 && fabsf(z) < monde_demi - 8 && monde_maison_ici(x, z, 1.5f) < 0 && sol_libre(x, z, 0.5f);
			for (int i = 0; i < nb_persos && bon; i++) if (persos[i].etat != E_MORT && persos[i].type != T_M23 && persos[i].x < 4000 && jusqu_a(persos[i].x, persos[i].z, x, z) < 13) bon = 0;
			if (bon) { obus_tomber(x, z); break; }
		}
	}
	/* des habitants sont pris sous le feu : une rafale les rattrape */
	if (rafale_v.n > 0) {
		Hab *h = &foule[rafale_v.h]; rafale_v.cd -= dt;
		if (h->etat != H_FUITE && h->etat != H_VIE) rafale_v.n = 0;
		else if (rafale_v.cd <= 0) {
			rafale_v.cd = 0.13f; rafale_v.n--; int touche = rafale_v.n == 0; float y = monde_sol(rafale_v.x, rafale_v.z) + 1.4f, x = h->p.x + (touche ? 0 : (alea() - 0.5f) * 3), z = h->p.z + (touche ? 0 : (alea() - 0.5f) * 3), b = touche ? h->p.y + 1.1f : monde_sol(x, z) + 0.05f;
			ajouter_trace(rafale_v.x, y, rafale_v.z, x, b, z, 0xa040a0ff); k12_trace_son(rafale_v.x, rafale_v.z, 0); if (touche) hab_tomber(h, alea() < 0.42f); else impact(x, b, z, 0);
		}
		return;
	}
	victime_cd -= dt;
	if (victime_cd <= 0) {
		victime_cd = 2; int feu = g >= 2; for (int i = 0; i < nb_persos && !feu; i++) if (persos[i].type == T_M23 && persos[i].etat == E_ALERTE) feu = 1;
		int a_terre = 0; for (int i = 0; i < FOULE_MAX; i++) if (foule[i].etat >= H_BLESSE && jusqu_a(foule[i].p.x, foule[i].p.z, patrick->x, patrick->z) < 60) a_terre++;
		if (!feu || a_terre >= 5) return;
		for (int e = 0; e < FOULE_MAX; e++) {
			int i = (e * 5 + (int)(ville_t * 3)) % FOULE_MAX; Hab *h = &foule[i]; if ((h->etat != H_FUITE && h->etat != H_VIE) || est_enfant(&h->p) || monde_maison_ici(h->p.x, h->p.z, 0) >= 0) continue;
			float dx = h->p.x - patrick->x, dz = h->p.z - patrick->z, d = sqrtf(dx * dx + dz * dz); if (d < 9 || d > 42 || (dx * sinf(patrick->a) + dz * cosf(patrick->a)) / d < 0.35f) continue;
			if (!monde_vue_libre(patrick->x, patrick->y + 1.6f, patrick->z, h->p.x, h->p.y + 1.2f, h->p.z)) continue;
			Perso *m = m23_proche(h->p.x, h->p.z, 60, 1, h->p.y + 1.2f);
			if (m) { rafale_v.x = m->x; rafale_v.z = m->z; }
			else { int ok = 0; for (int k = 0; k < 8 && !ok; k++) { float a = angle_vers(dx, dz) + (alea() - 0.5f) * 3, l = 28 + alea() * 14; rafale_v.x = h->p.x + sinf(a) * l; rafale_v.z = h->p.z + cosf(a) * l; ok = monde_vue_libre(rafale_v.x, monde_sol(rafale_v.x, rafale_v.z) + 1.4f, rafale_v.z, h->p.x, h->p.y + 1.1f, h->p.z); } if (!ok) continue; }
			rafale_v.h = i; rafale_v.n = 4 + rand() % 3; rafale_v.cd = 0; victime_cd = (g == 3 ? 9 : g == 2 ? 13 : 20) * rythme * (0.8f + alea() * 0.6f); break;
		}
	}
}
static void ville_maj(float dt) {
	int voulu = K12(camp.mission) && !balade ? villes[camp.mission].foule : 0; ville_t += dt; foule_cd -= dt; foule_regler(dt); if (conseil_t > 0) conseil_t -= dt;
	if (voulu && foule_cd <= 0) {
		int debut = ville_t < 0.6f; foule_cd = debut ? 0 : 0.35f;
		for (int i = 0; i < FOULE_MAX; i++) { Hab *h = &foule[i]; if (!h->etat) continue; float dx = h->p.x - patrick->x, dz = h->p.z - patrick->z, d = sqrtf(dx * dx + dz * dz); if (d > (h->etat >= H_BLESSE ? 80 : dx * sinf(patrick->a) + dz * cosf(patrick->a) < 0 ? 36 : 66)) h->etat = H_LIBRE; }   /* le quartier reste peuplé là où il va */
		for (int k = 0; k < (debut ? 4 : 1); k++) if (foule_nombre() < voulu - 1) famille_creer(debut);
	}
	static int image; image++;
	for (int i = 0; i < FOULE_MAX; i++) {   /* de loin, un habitant n'est calculé qu'une image sur 2 ou 3 */
		Hab *h = &foule[i]; if (!h->etat) continue; h->reste += dt;
		float d = jusqu_a(h->p.x, h->p.z, patrick->x, patrick->z); int pas = d < 16 ? 1 : d < 38 ? 2 : 3; if ((image + i) % pas) continue;
		float e = h->reste > 0.12f ? 0.12f : h->reste; h->reste = 0; hab_maj(h, e);
	}
	guerre_maj(dt);
#ifdef TEST_VILLE   /* test : état de la foule dans ms0:/ville.txt */
	{ static float t; static int une; t += dt; if (t > 2) { t = 0; FILE *f = fopen("ms0:/ville.txt", "a"); if (f) { if (!une) { une = 1; for (int i = 0; i < monde_nb_maisons(); i++) { const Maison *m = monde_maison(i); fprintf(f, "maison %d (%.1f, %.1f) %.1f x %.1f, %s\n", i, m->cx, m->cz, m->hx * 2, m->hz * 2, m->habitee ? "meublee" : "vide"); } }
		int n[6] = {0}, e = 0; for (int i = 0; i < FOULE_MAX; i++) { n[foule[i].etat]++; if (foule[i].etat && est_enfant(&foule[i].p)) e++; } Perso *l[FOULE_VUE]; float ux = sinf(patrick->a), uz = cosf(patrick->a);
		fprintf(f, "t %.0f sante %d m23 %d vie %d fuite %d caches %d blesses %d morts %d dont enfants %d, a l'ecran %d/%d, secourus %d, feux %d, decor %d/%d persos %d/%d ville %.0f us, processeur %.0f us, avec dessin %.0f us, tas %d Ko, ips %.0f\n", ville_t, patrick->pv, m23_restants, n[1], n[2], n[3], n[4], n[5], e, ville_visibles(l, patrick->x, patrick->z, ux, uz), foule_vue, secourus, ville_feux, monde_stat_tris, monde_stat_appels, perso_stat_tris, perso_stat_appels, ville_us, cpu_us, image_us, (int)(mallinfo().uordblks / 1024), ips_lisse); fclose(f); } } }
#endif
#ifdef TEST_SECOURS   /* test : un adulte blessé à 4 m devant Patrick, qui s'approche ensuite */
	{ static int p; static Hab *h; if (ville_t > 2 && !p) { p = 1; for (int i = 0; i < FOULE_MAX; i++) if (foule[i].etat == H_FUITE || foule[i].etat == H_VIE) if (!est_enfant(&foule[i].p)) h = &foule[i]; if (h) { h->p.x = patrick->x + sinf(patrick->a) * 4; h->p.z = patrick->z + cosf(patrick->a) * 4; h->p.y = monde_sol(h->p.x, h->p.z); h->p.a = patrick->a + PI; hab_tomber(h, 0); } }
	  if (h && ville_t > 7 && p == 1) { p = 2; patrick->x = h->p.x - sinf(patrick->a) * 1.8f; patrick->z = h->p.z - cosf(patrick->a) * 1.8f; tangage = -0.4f; } }
#endif
#ifdef TEST_ENTRER   /* test : Patrick est posé devant la porte de la maison ouverte TEST_ENTRER, puis dedans, face au lit, puis face à la porte */
	{ static int p; float x, z; const Maison *m = monde_maison(TEST_ENTRER); float s = atan2f(m->s, m->c); if (TEST_ENTRER < monde_nb_maisons()) {
		if (ville_t > 1 && p == 0) { p = 1; monde_maison_porte(TEST_ENTRER, 6.5f, &x, &z); patrick->x = x; patrick->z = z; patrick->a = s + PI + 0.12f; }
		if (ville_t > 5 && p == 1) { p = 2; monde_maison_porte(TEST_ENTRER, 2.2f, &x, &z); patrick->x = x; patrick->z = z; patrick->a = s + PI; }
		if (ville_t > 9 && p == 2) { p = 3; monde_maison_porte(TEST_ENTRER, -0.9f, &x, &z); patrick->x = x; patrick->z = z; patrick->a = angle_vers(m->cx - x, m->cz - z); }
		if (ville_t > 13 && p == 3) { p = 4; monde_maison_point(TEST_ENTRER, m->xd > 0 ? -0.2f : 0.2f, -0.7f, &x, &z); patrick->x = x; patrick->z = z; patrick->a = s; } } }
#endif
}
/* les habitants à dessiner : les plus proches, dans le champ de vision */
static int ville_visibles(Perso **l, float ex, float ez, float dx, float dz) {
	int n = 0; float d2[FOULE_VUE];
	for (int i = 0; i < FOULE_MAX; i++) {
		Hab *h = &foule[i]; if (!h->etat) continue; float qx = h->p.x - ex, qz = h->p.z - ez, d = qx * qx + qz * qz, av = qx * dx + qz * dz;
		if (d > 72 * 72 || av < -1.5f || fabsf(qx * dz - qz * dx) > av * (monde_tan_h * 1.08f + 0.05f) + 2.5f) continue;
		if (cine_actif && d < (jusqu_a(ex, ez, ov[0], ov[2]) < 2 ? 36 : 25)) continue;   /* personne ne passe devant la caméra d'une scène */
		if (cine_actif && d < 16 * 16) {   /* ni au milieu de ceux qui parlent */
			int gene = 0; for (int j = 0; j < nb_persos && !gene; j++) { float ax = persos[j].x - h->p.x, az = persos[j].z - h->p.z; gene = ax * ax + az * az < 2.5f * 2.5f; }
			if (gene) continue;
		}
		int k; if (n < foule_vue) k = n++; else if (n && d < d2[n - 1]) k = n - 1; else continue;
		while (k > 0 && d2[k - 1] > d) { d2[k] = d2[k - 1]; l[k] = l[k - 1]; k--; }
		d2[k] = d; l[k] = &h->p;
	}
	if (camp.mission == 19) n += b_fig_visibles(l + n, ex, ez, dx, dz);
	return n;
}
static void ville_hud(void) {   /* croix au-dessus des blessés proches, et progression quand Patrick aide */
	for (int i = 0; i < FOULE_MAX; i++) {
		Hab *h = &foule[i]; if (h->etat != H_BLESSE) continue; float d = jusqu_a(h->p.x, h->p.z, patrick->x, patrick->z); int x, y;
		if (d < 40 && projeter(h->p.x, h->p.y + 0.75f, h->p.z, &x, &y) && x > 10 && x < 470 && y > 10 && y < 260) { hud_rect(x - 6, y - 6, 12, 12, 0x90000000); hud_rect(x - 1, y - 4, 3, 9, 0xff4c54ff); hud_rect(x - 4, y - 1, 9, 3, 0xff4c54ff); }
		if (h->soin > 0) { hud_rect(170, 176, 140, 24, 0x90000000); hud_texte(240, 178, "Tu l'aides à se relever", 1, 0xffffffff, 1); hud_rect(180, 194, 120, 3, 0x60ffffff); hud_rect(180, 194, (int)(60 * h->soin), 3, 0xff6ea08a); }
	}
}
