/* partie2.c (inclus dans kivunda2012.c) : v1.6, missions 09 à 13. Même moteur de scénario que les missions 01 à 08.
   09 Mabila : libérer l'église, puis retrouver trois habitants entre les maisons en feu avant la fin du délai, puis tenir l'église.
   10 Camps : rapporter la caisse de soins, courir prévenir trois groupes de familles, défendre le poste de santé.
   11 Goma : contourner et détruire le pick-up du barrage, escorter les familles du marché au camion, traverser la ville sur le plateau.
   12 Pinga : prendre le hameau sans bruit, protéger Lemba pendant qu'il émet, aller rechercher Zobalazo.
   13 Rive du lac : ouvrir la grande rue, escorter les familles à la plage, tenir pendant trois départs de barques.
   L'ancienne version (éliminer les M23 de la carte) reste compilable avec -DANCIENNES_9_13. */

/* ---- outils communs : cinématiques décrites par des tables */
typedef struct { signed char qui, vers; int noir; float a[6], b[6]; } P2Cam;   /* qui >= 0 : plan à deux (0 = Patrick, sinon nom) ; qui = -1 : travelling de a vers b ; noir : 1 fondu d'ouverture, 2 de fermeture */
#define P2_TRAV(n, ...) {-1, 0, n, __VA_ARGS__}
#define P2_DUO(q, v) {q, v, 0, {0}, {0}}
#define P2_DUO_FIN(q, v) {q, v, 2, {0}, {0}}
static const P2Cam *p2_cams; static Perso *p2_anonyme;   /* p2_anonyme : personnage sans nom affiché (numéro 99 dans les tables) */
static Perso *p2_qui(int n) { return n == 0 ? patrick : n == 99 ? p2_anonyme : k12_nomme(n); }
static void p2_plan(float t, float T, int d) {
	const P2Cam *c = &p2_cams[cine_i];
	if (c->qui >= 0) {
		Perso *a = p2_qui(c->qui), *b = p2_qui(c->vers);
		if (a && b) { if (a->k_sv <= 0) scr_regarder(a, b->x, b->z); if (b->k_sv <= 0) scr_regarder(b, a->x, a->z); m4_sur(b, a); }   /* on voit celui qui parle, par-dessus l'épaule de l'autre */
	} else cine_cam_de(lisse(t / T), c->a, c->b);
	cine_noir = c->noir == 1 ? 1 - lisse(t / 1.2f) : c->noir == 2 ? lisse((t - T + 0.9f) / 0.9f) : 0;
}
static void p2_cine(const Plan *p, int n, const P2Cam *c, void (*fin)(void)) {
	for (int i = 0; i < MAX_ENGINS; i++) if (engins[i].actif && engins[i].type == EN_MOTO && engins[i].detruit) { float x = engins[i].x - patrick->x, z = engins[i].z - patrick->z; if (x * x + z * z < 81) engins[i].actif = 0; }   /* pas d'épave au milieu des personnages */
	k12_nfile = 0; k12_ligne = -1; k12_but_r = 0; p2_cams = c; cine_lancer(p, n, fin);
}
#define P2_CINE(nom, fin) p2_cine(nom, sizeof nom / sizeof *nom, nom##_CAM, fin)
static void p2_poser(Perso *p, float x, float z, float vx, float vz) { if (!p) return; m8_poser(p, x, z, angle_vers(vx - x, vz - z)); p->k_suit = 0; scr_tenir(p, p == patrick ? cs_patrick.arme : c_att(p)); }
static void p2_suivre_tous(void) {   /* soldats nommés : reviennent derrière Patrick */
	int r = 1; for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->type != T_FARDC || q->x > 4000 || !q->k_nom || q->k_nom == N_FARDC || q->k_mont) continue; q->etat = E_ALERTE; q->k_suit = r++; }
	fil_reset(); fil_maj();
}
static void p2_tenir(int nom, float x, float z, float cap) { Perso *q = k12_nomme(nom); if (!q) return; q->etat = E_ALERTE; q->k_suit = 0; q->ox = x; q->oz = z; q->bx = cap; }
static Perso *p2_soldat(int nom, float x, float z, int rang) { Perso *q = k12_fardc(x, z, patrick->a, nom, 1); if (q) { q->k_suit = rang; q->bx = patrick->a; } return q; }
static float p2_danger_t;
static void p2_danger(float dt, float x, float z, float r) {   /* un tireur qui approche des familles tire sur elles */
	p2_danger_t -= dt; if (p2_danger_t > 0) return; p2_danger_t = 3.2f;
	Perso *g = m23_proche(x, z, r, 0, 0), *v[24]; int k = 0; if (!g || g->k_mach) return;
	for (int i = 0; i < nb_persos && k < 24; i++) { Perso *q = &persos[i]; if (q->k_prot && q->etat != E_MORT && q->x < 4000 && !q->k_invuln) v[k++] = q; }
	if (!k) return;
	Perso *c = v[rand() % k]; float bx, by, bz; bouche(g, &bx, &by, &bz); ajouter_trace(bx, by, bz, c->x, c->y + 0.9f, c->z, 0xa040a0ff);
	blesser(c, 20, g->x, g->z); impact(c->x, c->y + 0.9f, c->z, 1); k12_trace_son(g->x, g->z, 1);
}
static void p2_abriter(Perso *p, float x, float z, float cap) { if (!p || p->etat == E_MORT) return; p->etat = E_ABRI; p->k_suit = 0; p->bx = x; p->bz = z; p->cote = cap; }
static Engin *p2_pickup(int chemin, float s, float v) {   /* pick-up du M23 et son tireur, sur un chemin déjà défini (chemin < 0 : à placer) */
	Engin *e = k12_engin(EN_PICKUP, 0, 0, 0); if (!e) return 0;
	if (chemin >= 0) { e->chemin = chemin; e->s = s; e->v = v; chemin_pos(chemin, s, &e->x, &e->z, &e->a); e->y = monde_sol(e->x, e->z); }
	e->tir_cd = 2.5f; Perso *g = k12_m23(e->x, e->z, 0, 0); if (g) { monter(g, e, 0, -1.45f); e->tireur = (int)(g - persos) + 1; servir_mitr(g, e); }
	return e;
}
static void p2_motos(int n, int chemin, float s0, int boucle) {
	for (int i = 0; i < n; i++) { Engin *m = k12_engin(EN_MOTO, 0, 0, 0); if (!m) return; m->chemin = chemin; m->boucle = boucle; m->s = s0 - i * 8; if (m->s < 0) m->s = 0; m->v = 9; m->tir_cd = 3 + i; chemin_pos(chemin, m->s, &m->x, &m->z, &m->a); m->y = monde_sol(m->x, m->z); nb_m23_total++; }
}
static int p2_ennemis(void) { return k12_m23_vivants() + moto_vivantes(); }
static int p2_phase; static float p2_tph;   /* sous-étape et temps dans la sous-étape */
static void p2_ph(int n) { p2_phase = n; p2_tph = 0; }
static Perso *p2_civ[16]; static int p2_nc;
static void p2_civils(int n, const float (*p)[3], int prot) { p2_nc = 0; for (int i = 0; i < n && i < 16; i++) p2_civ[p2_nc++] = k12_civil((int)p[i][2], p[i][0], p[i][1], alea() * 6, prot); }
static void p2_obj(int id, float x, float z, float r) { k12_objectif(id); if (r > 0) k12_but(x, z, r); else k12_but_r = 0; }

/* ================================================================ mission 09 : les portes de l'église (Mabila) */
#define M9_PX 39.0f
#define M9_PZ 18.0f
static const float M9_CACHES[3][3] = {{17.0f, 61.5f, 2}, {4.0f, -9.0f, 1}, {-50.5f, 27.0f, 0}};
static const float M9_GENS[7][3] = {{41, 18, 1}, {42, 21, 0}, {42, 15, 3}, {41, 23.5f, 1}, {40.5f, 12.5f, 0}, {42.5f, 24.5f, 2}, {41.5f, 10.5f, 4}};
static Perso *m9_cache[3];
static const Plan M9_A[] = {{R_M9_A1, 5.5f, p2_plan}, {R_M9_A2, 3.6f, p2_plan}, {R_M9_A3, 2.4f, p2_plan}, {R_M9_A4, 2.6f, p2_plan}, {R_M9_A5, 2.6f, p2_plan}};
static const P2Cam M9_A_CAM[] = {P2_TRAV(1, {-20, 11, -34, 20, 2, 22}, {-34, 6, -48, 10, 2, 16}), P2_DUO(N_LUBUAKU, N_MAKWALA), P2_DUO(N_MAKWALA, N_LUBUAKU), P2_DUO(N_LUBUAKU, N_MAKWALA), P2_DUO(0, N_MAKWALA)};
static void m9_a_fin(void) { p2_suivre_tous(); p2_obj(R_M9_OBJ1, 26, 20, 14); }
static const Plan M9_B[] = {{-1, 3.0f, p2_plan}, {R_M9_B1, 3.8f, p2_plan}, {R_M9_B2, 4.0f, p2_plan}, {R_M9_B3, 1.8f, p2_plan}, {R_M9_B4, 3.0f, p2_plan}};
static const P2Cam M9_B_CAM[] = {P2_TRAV(0, {29, 1.6f, 23, 44, 1.6f, 18}, {33, 1.7f, 22, 44, 1.4f, 18}), P2_DUO(99, 0), P2_TRAV(0, {34, 1.6f, 25, 42, 1.3f, 20.5f}, {35, 1.6f, 24, 42, 1.3f, 20.5f}), P2_DUO(0, 99), P2_DUO(99, 0)};
static void m9_recherche(void) {   /* étape 1 : trois cachettes, chacune surveillée */
	static const float g[6][2] = {{26, 70}, {8, 72}, {14, -22}, {-6, -16}, {-40, 38}, {-58, 14}};
	for (int i = 0; i < 6; i++) { Perso *q = k12_m23(g[i][0], g[i][1], alea() * 6, 0); if (i % 3 == 2) a_la_machette(q); }
	for (int i = 0; i < 3; i++) { m9_cache[i] = k12_civil((int)M9_CACHES[i][2], M9_CACHES[i][0], M9_CACHES[i][1], alea() * 6, 1); if (m9_cache[i]) scr_tenir(m9_cache[i], c_peur(m9_cache[i])); feu_ajouter(M9_CACHES[i][0] + (i == 2 ? 4.0f : i ? 0.5f : 4.0f), monde_sol(M9_CACHES[i][0], M9_CACHES[i][1]) + 1.2f, M9_CACHES[i][1] - (i == 1 ? 4.5f : 1.0f), 1.0f, 2.2f); }
	k12_objectif(R_M9_OBJ3); k12_minuteur = 160;
	Perso *l = k12_nomme(N_LUBUAKU), *m = k12_nomme(N_MAKWALA); if (l) p2_tenir(N_LUBUAKU, 35, 12, -2.0f); if (m) p2_tenir(N_MAKWALA, 35, 25, -1.0f);
	Perso *j = k12_nomme(N_JOEL); if (j) { j->etat = E_ALERTE; j->k_suit = 4; } fil_reset(); fil_maj();
}
static void m9_eglise(void) { for (int i = 0; i < p2_nc; i++) p2_abriter(p2_civ[i], 43.5f + (i % 4) * 1.6f, 7.2f - (i / 4) * 1.5f, 3.4f); }   /* le long du mur nord de l'église */
static void m9_poste(void);
static void m9_b_fin(void) { k12_point(1); m9_eglise(); m9_recherche(); m9_poste(); }
static void m9_defense(void) {
	static const float mo[12][2] = {{78, 157}, {60, 125}, {45, 98}, {28, 76}, {20, 52}, {34, 40}, {36, 6}, {28, 0}, {12, 2}, {-12, 8}, {-8, 38}, {20, 52}}, pk[5][2] = {{80, 157}, {62, 128}, {46, 98}, {28, 74}, {15, 50}};
	chemin_def(1, 12, mo); chemin_def(2, 5, pk);
	p2_motos(2, 1, 24, (int)chemins[1].l[4]); p2_pickup(2, 0, 7.5f);
	static const float e[3][2] = {{48, 82}, {30, 66}, {-22, 58}}; vague(e, 3, 4, 5);
	k12_minuteur = -1; k12_dire_ensuite(R_M9_V2); p2_obj(R_M9_OBJ5, M9_PX, M9_PZ, 24); p2_ph(1);
	p2_tenir(N_MAKWALA, 34, 27, 0.2f); p2_tenir(N_LUBUAKU, 37, 9.5f, -1.0f); p2_tenir(N_JOEL, 30, 14, -0.3f);
}
static const Plan M9_C[] = {{R_M9_C1, 2.4f, p2_plan}, {R_M9_C2, 3.6f, p2_plan}, {R_M9_C3, 4.4f, p2_plan}, {-1, 3.0f, p2_plan}};
static const P2Cam M9_C_CAM[] = {P2_DUO(99, 0), P2_DUO(0, 99), P2_DUO(N_MAKWALA, 0), P2_TRAV(2, {30, 2.5f, 26, 40, 1.5f, 16}, {14, 10, 36, 44, 1.5f, 14})};
static void m9_poste(void) {
	static const float ent[3][2] = {{48, 82}, {30, 66}, {-22, 58}}, rt[13][2] = {{78, 157}, {60, 125}, {45, 98}, {28, 76}, {20, 52}, {34, 40}, {36, 6}, {28, 0}, {12, 2}, {-12, 8}, {-8, 38}, {20, 52}, {15, 50}}; poste_autour(34, 21, ent, 3, rt, 13);
}
static void m9_peupler(int e) {
	armer(30, 180, 3); k12_prot_max = 4; memset(m9_cache, 0, sizeof m9_cache); p2_nc = 0; p2_ph(0); p2_danger_t = 5;
	if (e == 0) { patrick->x = -58; patrick->z = -50; } else { patrick->x = 34; patrick->z = 18; }
	patrick->a = e ? -PI2 : 0.7f;
	p2_soldat(N_MAKWALA, patrick->x - 2, patrick->z - 1.5f, 1); p2_soldat(N_JOEL, patrick->x + 1.5f, patrick->z - 2.5f, 2); p2_soldat(N_LUBUAKU, patrick->x + 0.5f, patrick->z + 2.5f, 3);
	if (e == 0) {
		static const float g[9][2] = {{10, 16}, {22, 21}, {17, 37}, {6, 38}, {36, 28}, {33, 6}, {38, 18}, {-14, 12}, {-24, 14}};
		for (int i = 0; i < 9; i++) { Perso *q = k12_m23(g[i][0], g[i][1], i == 6 ? -PI2 : -2.4f + alea(), 0); if (i % 4 == 2) a_la_machette(q); }
		p2_obj(R_M9_OBJ1, 26, 20, 14); return;
	}
	p2_civils(7, M9_GENS, 1); m9_eglise(); for (int i = 0; i < p2_nc; i++) if (p2_civ[i]) m8_poser(p2_civ[i], p2_civ[i]->bx, p2_civ[i]->bz, 3.4f), m9_eglise();
	if (e == 1) m9_recherche(); else m9_defense();
	m9_poste();
}
static void m9_maj(float dt) {
	if (cine_actif) return;
	poste_caisse(dt);
	p2_tph += dt;
	if (k12_etape == 0) {
		if (p2_phase == 0) { p2_ph(1); p2_poser(k12_nomme(N_LUBUAKU), patrick->x + 1.8f, patrick->z + 2.0f, patrick->x, patrick->z); p2_poser(k12_nomme(N_MAKWALA), patrick->x - 0.6f, patrick->z + 2.6f, patrick->x, patrick->z); p2_poser(k12_nomme(N_JOEL), patrick->x - 2.4f, patrick->z + 1.0f, patrick->x, patrick->z); P2_CINE(M9_A, m9_a_fin); return; }
		if (p2_phase == 1 && k12_m23_vivants() == 0) { p2_ph(2); p2_obj(R_M9_OBJ2, M9_PX, M9_PZ, 3.5f); }
		if (p2_phase == 2 && zone(M9_PX, M9_PZ, 4.5f)) {
			p2_ph(3); p2_civils(7, M9_GENS, 1); p2_anonyme = p2_civ[0]; p2_poser(patrick, 36.5f, 18.5f, 41, 18);
			for (int i = 0; i < p2_nc; i++) if (p2_civ[i]) { p2_civ[i]->x = 43.2f + (i % 2) * 0.3f; scr_aller(p2_civ[i], M9_GENS[i][0] - 2.0f, M9_GENS[i][1], 1.1f); }
			p2_poser(k12_nomme(N_MAKWALA), 33.5f, 21, 41, 18); p2_poser(k12_nomme(N_JOEL), 33, 14, 41, 18); p2_poser(k12_nomme(N_LUBUAKU), 31, 17, 20, 20);
			P2_CINE(M9_B, m9_b_fin);
		}
		return;
	}
	if (k12_etape == 1) {
		int suivent = 0, vivants = 0, k = -1; float bd = 1e9f;
		for (int i = 0; i < 3; i++) {
			Perso *q = m9_cache[i]; if (!q || q->etat == E_MORT) continue; vivants++;
			if (q->etat == E_SUIT) { suivent++; continue; }
			float d = dist_p(q); if (d < bd) { bd = d; k = i; }
			if (d < 3.0f) { k12_suivre(q, 1 + i); if (k12_ligne < 0) k12_dire(R_M9_V1); }
		}
		if (k >= 0) p2_obj(R_M9_OBJ3, M9_CACHES[k][0], M9_CACHES[k][1], 1.0f); else if (vivants) p2_obj(R_M9_OBJ4, M9_PX, M9_PZ, 6);
		k12_minuteur -= dt; if (k12_minuteur <= 0 && (k >= 0 || !suivent)) { k12_minuteur = -1; k12_echec_prot = 1; return; }
		if (k12_minuteur < 0.1f) k12_minuteur = 0.1f;
		if ((k < 0 && zone(M9_PX, M9_PZ, 8)) || !vivants) {
			for (int i = 0; i < 3; i++) if (m9_cache[i] && m9_cache[i]->etat != E_MORT && p2_nc < 16) p2_civ[p2_nc++] = m9_cache[i];
			m9_eglise(); k12_minuteur = -1; k12_point(2); m9_defense();
		}
		return;
	}
	if (p2_phase == 1) {
		p2_danger(dt, 47, 8, 16);
		if (p2_tph > 16 || p2_ennemis() <= 2) { static const float e[3][2] = {{48, 82}, {-22, 58}, {70, 48}}; vague(e, 3, 5, 5); p2_ph(2); }
	} else if (p2_phase == 2) {
		p2_danger(dt, 47, 8, 16);
		if (p2_ennemis() == 0 && p2_tph > 3) {
			p2_ph(3); k12_etape = 3; p2_anonyme = 0; for (int i = 0; i < p2_nc && !p2_anonyme; i++) if (p2_civ[i] && p2_civ[i]->etat != E_MORT && p2_civ[i]->vit != 2 && p2_civ[i]->vit != 4) p2_anonyme = p2_civ[i];
			p2_poser(patrick, 38, 9, 41, 8); p2_poser(p2_anonyme, 40.6f, 8.2f, 38, 9); p2_poser(k12_nomme(N_MAKWALA), 37.2f, 11.6f, 38, 9);
			P2_CINE(M9_C, k12_terminer);
		}
	}
}

/* ================================================================ mission 10 : sous les tentes (camps de déplacés) */
#define M10_PX (-22.0f)
#define M10_PZ 43.0f          /* poste de santé : Ebembe */
#define M10_CX 17.5f
#define M10_CZ 46.0f          /* caisse de soins, tente de distribution */
static const float M10_FAM[3][2] = {{-63, 1}, {3, -42}, {52, -3}};
static int m10_prev[3];
static const Plan M10_A[] = {{-1, 3.6f, p2_plan}, {R_M10_A1, 3.2f, p2_plan}, {R_M10_A2, 2.8f, p2_plan}, {R_M10_A3, 3.4f, p2_plan}};
static const P2Cam M10_A_CAM[] = {P2_TRAV(1, {-6, 7, 74, -26, 1, 44}, {-13, 3, 58, -24, 1, 44}), P2_DUO(N_EBEMBE, 0), P2_DUO(0, N_EBEMBE), P2_DUO(N_GRACE, 0)};
static void m10_a_fin(void) { p2_tenir(N_EBEMBE, -24.4f, 43, 1.2f); p2_obj(R_M10_OBJ1, M10_CX, M10_CZ, 2); k12_bidon = 2; k12_bidon_x = M10_CX; k12_bidon_z = M10_CZ; }
static const Plan M10_B[] = {{R_M10_B1, 3.6f, p2_plan}, {R_M10_B2, 3.8f, p2_plan}, {R_M10_B3, 1.8f, p2_plan}, {-1, 2.6f, p2_plan}};
static const P2Cam M10_B_CAM[] = {P2_DUO(N_LUBUAKU, 0), P2_DUO(N_MAKWALA, 0), P2_DUO(0, N_MAKWALA), P2_TRAV(0, {7, 5, -62, 3, 1, -100}, {5, 3, -56, 3, 1, -100})};
static void m10_familles(void) {
	static const int mods[3] = {1, 2, 0}; p2_nc = 0;
	for (int g = 0; g < 3; g++) { m10_prev[g] = 0; for (int i = 0; i < 3; i++) { Perso *q = k12_civil(g == 1 && i == 0 ? 3 : i == 1 && g == 2 ? 4 : mods[i], M10_FAM[g][0] + (i - 1) * 1.5f, M10_FAM[g][1] + (i & 1) * 1.4f, alea() * 6, 1); if (q) scr_tenir(q, c_att(q)); p2_civ[p2_nc++] = q; } }
}
static void m10_abri(int g) { for (int i = 0; i < 3; i++) { int k = g * 3 + i; p2_abriter(p2_civ[k], -37.0f + k * 1.7f, 53.5f + (k % 2) * 1.3f, 3.14f); } }
static void m10_course(void) { m10_familles(); p2_ph(0); k12_minuteur = 95; k12_objectif(R_M10_OBJ3); static const float e[3][2] = {{0, -128}, {-52, -76}, {52, -72}}; vague(e, 3, 5, 6); p2_tenir(N_MAKWALA, -16, 38, 3.14f); p2_tenir(N_LUBUAKU, -33, 39, 3.6f); }
static void m10_b_fin(void) { k12_point(1); m10_course(); fil_reset(); fil_maj(); }
static void m10_defense(int v) {
	k12_minuteur = -1; p2_obj(R_M10_OBJ4, M10_PX, M10_PZ, 24); p2_ph(v ? 3 : 1);
	p2_tenir(N_MAKWALA, -14, 40, 2.8f); p2_tenir(N_LUBUAKU, -38, 42, 3.6f);
	if (!v) { static const float e[3][2] = {{0, -34}, {-44, -16}, {-62, 24}}; k12_dire_ensuite(R_M10_V3); vague(e, 3, 5, 5); }
}
static const Plan M10_C[] = {{R_M10_C1, 2.6f, p2_plan}, {R_M10_C2, 2.4f, p2_plan}, {R_M10_C3, 3.0f, p2_plan}, {R_M10_C4, 4.0f, p2_plan}, {-1, 3.0f, p2_plan}};
static const P2Cam M10_C_CAM[] = {P2_DUO(N_EBEMBE, 0), P2_DUO(N_MERVEILLE, 0), P2_DUO(0, N_MERVEILLE), P2_DUO(N_MAKWALA, 0), P2_TRAV(2, {-14, 3, 52, -24, 1, 44}, {0, 14, 74, -24, 1, 20})};
static void m10_peupler(int e) {
	armer(30, 180, 3); k12_prot_max = 4; p2_nc = 0; p2_ph(0); p2_danger_t = 5; k12_bidon = 0;
	patrick->x = M10_PX + 1; patrick->z = M10_PZ - 1; patrick->a = 3.0f;
	enfants(-28, 58, 0); for (int i = 0; i < 3; i++) { Perso *q = k12_nomme(N_MERVEILLE + i); if (q) { q->k_prot = 0; p2_abriter(q, -24 - i * 1.3f, 56.5f, 3.14f); m8_poser(q, q->bx, q->bz, 3.14f); q->bx = q->x; q->bz = q->z; } }
	p2_soldat(N_EBEMBE, -24.4f, 43, 0); p2_soldat(N_MAKWALA, -17, 41, 0); p2_soldat(N_LUBUAKU, -12, 36, 0);
	if (e == 0) { static const float gens[6][3] = {{-34, 41, 0}, {-36, 43.5f, 1}, {-20, 35, 3}, {-6, 30, 0}, {2, 40, 1}, {24, 43, 3}}; for (int i = 0; i < 6; i++) k12_civil((int)gens[i][2], gens[i][0], gens[i][1], alea() * 6, 0); p2_obj(R_M10_OBJ1, M10_CX, M10_CZ, 2); return; }
	{ static const float ent[3][2] = {{0, -10}, {-62, 24}, {34, 14}}; poste_autour(M10_PX + 2, M10_PZ - 5, ent, 3, 0, 0); }
	if (e == 1) { m10_course(); return; }
	m10_familles(); for (int g = 0; g < 3; g++) m10_abri(g);
	for (int i = 0; i < p2_nc; i++) if (p2_civ[i]) { m8_poser(p2_civ[i], p2_civ[i]->bx, p2_civ[i]->bz, 3.14f); m10_abri(i / 3); }
	m10_defense(e >= 3);
}
static void m10_maj(float dt) {
	if (cine_actif) return;
	poste_caisse(dt);
	p2_tph += dt;
	if (k12_etape == 0) {
		if (p2_phase == 0) { p2_ph(1); p2_poser(patrick, -21.5f, 42, -24, 43); p2_poser(k12_nomme(N_EBEMBE), -24, 43, -21.5f, 42); p2_poser(k12_nomme(N_GRACE), -19.8f, 43.4f, -21.5f, 42); P2_CINE(M10_A, m10_a_fin); return; }
		if (p2_phase == 1 && zone(M10_CX, M10_CZ, 2.0f)) { p2_ph(2); k12_bidon = 0; annoncer("Caisse de soins ramassée", 2); p2_obj(R_M10_OBJ2, M10_PX, M10_PZ, 3); }
		if (p2_phase == 2 && zone(M10_PX, M10_PZ, 3.4f)) {
			p2_ph(3); k12_bidon = 2; k12_bidon_x = -25.0f; k12_bidon_z = 41.8f; Perso *g = k12_nomme(N_GRACE); if (g) p2_abriter(g, -26.6f, 56.5f, 3.14f);
			for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_CIVIL && !persos[i].k_nom) k12_retirer(&persos[i]);
			p2_poser(patrick, -20, 40.5f, -17, 38); p2_poser(k12_nomme(N_LUBUAKU), -17.4f, 38.4f, -20, 40.5f); p2_poser(k12_nomme(N_MAKWALA), -17.2f, 41.6f, -20, 40.5f); p2_tenir(N_EBEMBE, -24.4f, 43, 1.2f);
			P2_CINE(M10_B, m10_b_fin);
		}
		return;
	}
	if (k12_etape == 1) {
		int k = -1; float bd = 1e9f;
		for (int g = 0; g < 3; g++) if (!m10_prev[g]) {
			float dx = patrick->x - M10_FAM[g][0], dz = patrick->z - M10_FAM[g][1], d = sqrtf(dx * dx + dz * dz); if (d < bd) { bd = d; k = g; }
			if (d < 5) { m10_prev[g] = 1; m10_abri(g); k12_dire(R_M10_V1); if (g == 1) k12_dire_ensuite(R_M10_V2); }
		}
		if (k >= 0) p2_obj(R_M10_OBJ3, M10_FAM[k][0], M10_FAM[k][1], 4); else p2_obj(R_M10_OBJ4, M10_PX, M10_PZ, 8);
		k12_minuteur -= dt; if (k12_minuteur <= 0 && k >= 0) { k12_minuteur = -1; k12_echec_prot = 1; return; }
		if (k12_minuteur < 0.1f || k < 0) k12_minuteur = -1;
		for (int g = 0; g < 3; g++) if (!m10_prev[g]) p2_danger(dt * 0.4f, M10_FAM[g][0], M10_FAM[g][1], 14);
		if (k < 0 && zone(M10_PX, M10_PZ, 9)) { k12_point(2); m10_defense(0); }
		return;
	}
	p2_danger(dt, -30, 54, 18);
	if (p2_phase == 1 && p2_ennemis() <= 1 && p2_tph > 4) { static const float e[3][2] = {{0, -34}, {-70, 6}, {34, 14}}; vague(e, 3, 6, 5); p2_ph(2); }
	if (p2_phase == 2 && p2_ennemis() == 0 && p2_tph > 3) { k12_point(3); p2_ph(3); }
	if (p2_phase == 3 && p2_tph > 3) {
		static const float mo[10][2] = {{3, -150}, {3, -60}, {2, 10}, {-4, 38}, {0, 62}, {-20, 72}, {-50, 70}, {-60, 50}, {-30, 72}, {0, 62}}, pk[3][2] = {{3, -120}, {3, -30}, {2, 6}};
		chemin_def(1, 10, mo); chemin_def(2, 3, pk); p2_motos(3, 1, 60, (int)chemins[1].l[4]); p2_pickup(2, 20, 9);
		static const float e[2][2] = {{-62, 24}, {34, 14}}; vague(e, 2, 4, 5); k12_dire_ensuite(R_M10_V4); p2_ph(4);
	}
	if (p2_phase == 4 && p2_ennemis() == 0 && p2_tph > 3) {
		p2_ph(5); k12_etape = 4; p2_poser(patrick, -20.5f, 41.5f, -23, 42.5f); p2_poser(k12_nomme(N_EBEMBE), -23.2f, 42.5f, -20.5f, 41.5f); p2_poser(k12_nomme(N_MERVEILLE), -20.2f, 43.6f, -20.5f, 41.5f); p2_poser(k12_nomme(N_MAKWALA), -17.6f, 41.0f, -20.5f, 41.5f);
		P2_CINE(M10_C, k12_terminer);
	}
}

/* ================================================================ mission 11 : traverser Goma */
static const float M11_ROUTE[12][2] = {{-118, 70}, {-118, 24}, {-114, 14}, {-104, 10.5f}, {30, 10.5f}, {106, 10.5f}, {116, 14}, {120, 24}, {120, 74}, {115, 86}, {104, 90}, {-34, 90}};
static Engin *m11_bar, *m11_chasse; static int m11_motos, m11_emb; static float m11_spawn;
static const Plan M11_A[] = {{-1, 3.2f, p2_plan}, {R_M11_A1, 4.0f, p2_plan}, {R_M11_A2, 4.2f, p2_plan}, {R_M11_A3, 2.8f, p2_plan}};
static const P2Cam M11_A_CAM[] = {P2_TRAV(1, {-26, 3.0f, 14, 10, 1.5f, 10.5f}, {-12, 2.0f, 13, 10, 1.4f, 10.5f}), P2_DUO(N_CHAFU, 0), P2_DUO(N_MAKWALA, 0), P2_DUO(0, N_MAKWALA)};
static void m11_a_fin(void) { p2_tenir(N_CHAFU, -114, 34, 0.8f); p2_suivre_tous(); p2_tenir(N_CHAFU, -114, 34, 0.8f); p2_obj(R_M11_OBJ1, 10, 10.5f, 3); }
static const Plan M11_B[] = {{R_M11_B1, 2.8f, p2_plan}, {R_M11_B2, 3.8f, p2_plan}, {R_M11_B3, 2.6f, p2_plan}, {-1, 2.4f, p2_plan}};
static const P2Cam M11_B_CAM[] = {P2_DUO(N_CHAFU, 0), P2_DUO(N_MAKWALA, 0), P2_DUO(0, N_MAKWALA), P2_TRAV(2, {-110, 2.2f, 48, -118, 1.6f, 56}, {-109, 2.0f, 40, -118, 1.6f, 56})};
static void m11_camion(void) { chemin_def(0, 12, M11_ROUTE); conv = k12_engin(EN_CAMION, -118, 56, 3.14159f); if (conv) { conv->chemin = -1; conv->s = 14; conv->a = 3.14159f; conv->y = monde_sol(conv->x, conv->z); } }
static void m11_marche(void) {   /* les familles qui attendent sous les étals, gardées par quatre hommes */
	static const float f[7][3] = {{-84, -114, 1}, {-81, -116, 3}, {-78, -114, 0}, {-86, -112, 2}, {-76, -116, 1}, {-80, -112, 4}, {-88, -115, 0}};
	p2_civils(7, f, 1); for (int i = 0; i < p2_nc; i++) if (p2_civ[i]) scr_tenir(p2_civ[i], c_peur(p2_civ[i]));
	k12_m23(-74, -96, 0, 0); k12_m23(-88, -92, 0.4f, 0); k12_m23(-60, -106, 0.2f, 0); k12_m23(-104, -104, -0.5f, 0);
	p2_obj(R_M11_OBJ2, -80, -110, 6); m11_emb = 0; p2_ph(0);
}
static void m11_rail(void) {   /* étape 2 : tout le monde sur le plateau ; Patrick tire vers l'arrière */
	for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->type == T_M23 && q->etat != E_MORT) k12_retirer(q); }
	conv->chemin = 0; conv->s = 14; conv->v = 5; chemin_pos(0, 14, &conv->x, &conv->z, &conv->a);
	static const float pl[7][2] = {{-0.8f, -0.8f}, {0.8f, -0.8f}, {0, -0.7f}, {-0.8f, -1.4f}, {0.8f, -1.4f}, {0.0f, -1.3f}, {-0.8f, -1.9f}};
	for (int i = 0; i < p2_nc; i++) if (p2_civ[i] && p2_civ[i]->etat != E_MORT) { p2_civ[i]->k_prot = 0; p2_civ[i]->k_invuln = 1; p2_civ[i]->k_suit = 0; monter(p2_civ[i], conv, pl[i][0], pl[i][1]); p2_civ[i]->k_sfin = c_peur(p2_civ[i]); }
	Perso *c = k12_nomme(N_CHAFU), *m = k12_nomme(N_MAKWALA); if (c) { c->k_suit = 0; monter(c, conv, 0.95f, -2.2f); c->k_sfin = cs_fardc.tir; } if (m) { m->x = m->z = 5000; m->etat = E_MORT; m->sang_t = 99; }   /* Makwala conduit */
	rail_lz = -3.1f; k12_rail = engin_num(conv) + 1; maj_rail(); patrick->a = conv->a + 3.14159f; m11_motos = 0; m11_spawn = 4; m11_chasse = 0; motos_abattues = 0;
	if (reserve < 210) reserve = 210; p2_obj(R_M11_OBJ4, 0, 0, 0); p2_ph(0); cine_noir = 0;
}
static void m11_b_fin(void) { m11_rail(); k12_point(2); }
static const Plan M11_C[] = {{-1, 2.8f, p2_plan}, {R_M11_C1, 3.0f, p2_plan}, {R_M11_C2, 3.4f, p2_plan}, {-1, 2.8f, p2_plan}};
static const P2Cam M11_C_CAM[] = {P2_TRAV(1, {-22, 1.6f, 95, -31, 1.4f, 90}, {-24, 1.8f, 95.5f, -32, 1.3f, 91}), P2_DUO(99, 0), P2_DUO(0, 99), P2_TRAV(2, {-26, 3, 86, -34, 1.5f, 91}, {-20, 16, 78, -40, 1.5f, 100})};
static void m11_peupler(int e) {
	armer(30, 210, 5); k12_prot_max = 4; p2_nc = 0; p2_ph(0); p2_danger_t = 5; m11_bar = m11_chasse = 0; conv = 0;
	patrick->x = -118; patrick->z = e >= 2 ? 50 : 36; patrick->a = 3.0f; m11_camion();
	p2_soldat(N_CHAFU, -114, 34, 0); p2_soldat(N_MAKWALA, -120, 38, 1);
	if (e == 0) {
		m11_bar = p2_pickup(-1, 0, 0); if (m11_bar) { m11_bar->x = 10; m11_bar->z = 10.5f; m11_bar->a = -PI2; m11_bar->y = monde_sol(10, 10.5f); }
		static const float g[6][2] = {{4, 15}, {13, 5}, {20, 15}, {-30, 14}, {-37, -28}, {-40, 62}}; for (int i = 0; i < 6; i++) k12_m23(g[i][0], g[i][1], i == 4 ? 3.1f : i == 5 ? 0 : -PI2, 0);
		p2_obj(R_M11_OBJ1, 10, 10.5f, 3);
	} else if (e == 1) { patrick->x = -20; patrick->z = 8; patrick->a = -PI2; m11_marche(); }
	else { static const float f[7][3] = {{-116, 62, 1}, {-115, 62, 3}, {-114, 62, 0}, {-113, 62, 2}, {-116, 64, 1}, {-115, 64, 4}, {-114, 64, 0}}; p2_civils(7, f, 1); m11_rail(); }
}
static void m11_maj(float dt) {
	if (cine_actif) return;
	p2_tph += dt;
	if (k12_etape == 0) {
		if (p2_phase == 0) { p2_ph(1); p2_poser(patrick, -116, 30, -114, 27); p2_poser(k12_nomme(N_CHAFU), -114, 27.4f, -116, 30); p2_poser(k12_nomme(N_MAKWALA), -117.6f, 27.0f, -116, 30); P2_CINE(M11_A, m11_a_fin); return; }
		if (p2_phase == 1 && m11_bar && m11_bar->detruit) { p2_ph(2); k12_but_r = 0; k12_dire_ensuite(R_M11_V1); }
		if (p2_phase == 2 && p2_tph > 2.5f) { for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_M23 && persos[i].etat != E_MORT && dist_p(&persos[i]) > 60) k12_retirer(&persos[i]); k12_point(1); m11_marche(); }
		return;
	}
	if (k12_etape == 1) {
		if (p2_phase == 0 && zone(-81, -112, 7)) { p2_ph(1); for (int i = 0; i < p2_nc; i++) if (p2_civ[i] && p2_civ[i]->etat != E_MORT) k12_suivre(p2_civ[i], 1 + i); Perso *m = k12_nomme(N_MAKWALA); if (m) m->k_suit = 9; fil_reset(); fil_maj(); k12_dire_ensuite(R_M11_V2); p2_obj(R_M11_OBJ3, -118, 48, 6); }
		if (p2_phase == 1) {
			p2_danger(dt, patrick->x, patrick->z, 13);
			if (!(m11_emb & 1) && zone(-112, -72, 26)) { m11_emb |= 1; static const float e[2][2] = {{-128, -22}, {-60, -70}}; vague(e, 2, 4, 4); }
			if (!(m11_emb & 2) && zone(-118, -28, 18)) { m11_emb |= 2; static const float e[2][2] = {{-60, 8}, {-150, 10}}; vague(e, 2, 5, 4); }
			if (zone(-118, 46, 8) && p2_tph > 5) {
				p2_ph(2); p2_poser(patrick, -114.5f, 48, -116, 45); p2_poser(k12_nomme(N_CHAFU), -116.2f, 45.4f, -114.5f, 48); p2_poser(k12_nomme(N_MAKWALA), -112.6f, 45.6f, -114.5f, 48);
				for (int i = 0; i < p2_nc; i++) if (p2_civ[i] && p2_civ[i]->etat != E_MORT) { m8_poser(p2_civ[i], -114 + (i % 3) * 1.2f, 56 + (i / 3) * 1.3f, 0); scr_aller(p2_civ[i], -116.5f, 60.5f + (i % 3) * 0.6f, 1.4f); }
				for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_M23 && persos[i].etat != E_MORT) k12_retirer(&persos[i]);
				P2_CINE(M11_B, m11_b_fin);
			}
		}
		return;
	}
	if (k12_etape != 2 || !conv) return;
	maj_rail();
	float L = chemin_long(0);
	if (p2_phase == 0) {
		conv->v += ((conv->s > L - 130 ? 7.0f : 8.2f) - conv->v) * dt;
		m11_spawn -= dt;
		if (m11_spawn <= 0 && m11_motos < 10 && moto_vivantes() < 3 && conv->s > 60 && conv->s < L - 90) { m11_spawn = m11_motos < 2 ? 1.2f : 3.2f; Engin *m = k12_engin(EN_MOTO, conv->x, conv->z, conv->a); if (m) { m->chemin = 0; m->s = conv->s - 55; m->v = conv->v + 4; if (m->s < 0) m->s = 0; m->tir_cd = 2; nb_m23_total++; m11_motos++; } }
		for (int i = 0; i < MAX_ENGINS; i++) if (engins[i].actif && engins[i].type == EN_MOTO && engins[i].detruit && engins[i].chute > 9) engins[i].actif = 0;   /* places libérées */
		if (!m11_chasse && conv->s > 235) { m11_chasse = p2_pickup(0, conv->s - 62, 12); k12_dire_ensuite(R_M11_V3); }
		if (m11_chasse && !m11_chasse->detruit && m11_chasse->chemin >= 0) { float v = conv->v + (conv->s - 27 - m11_chasse->s) * 0.5f; m11_chasse->v = v < 0 ? 0 : v > 14 ? 14 : v; }
		if (conv->s > L - 14) p2_ph(1);
	} else if (p2_phase == 1) {
		conv->v -= 5 * dt; if (conv->v > 0 && conv->s < L - 0.5f) return;
		conv->v = 0; conv->chemin = -1; p2_ph(2);
		for (int i = 0; i < MAX_ENGINS; i++) if (engins[i].actif && engins[i].type != EN_CAMION) engins[i].actif = 0;
		for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_M23 && persos[i].etat != E_MORT) k12_retirer(&persos[i]);
		k12_rail = 0; k12_etape = 3; static const float p[7][2] = {{-27, 93}, {-26, 95.2f}, {-29, 94.6f}, {-31, 93.8f}, {-32, 95}, {-30, 95.6f}, {-33.5f, 94}};
		p2_anonyme = 0; for (int i = 0; i < p2_nc; i++) if (p2_civ[i] && p2_civ[i]->etat != E_MORT) { p2_civ[i]->k_mont = 0; p2_poser(p2_civ[i], p[i][0], p[i][1], -28, 90); if (!p2_anonyme && (p2_civ[i]->vit == 3 || p2_civ[i]->vit == 1)) p2_anonyme = p2_civ[i]; }
		if (!p2_anonyme) p2_anonyme = k12_nomme(N_CHAFU);
		p2_poser(patrick, -24.6f, 94, -27, 93); Perso *c = k12_nomme(N_CHAFU); if (c) { c->k_mont = 0; p2_poser(c, -23, 91, -28, 92); }
		P2_CINE(M11_C, k12_terminer);
	}
}

/* ================================================================ mission 12 : la voix sur la colline (Pinga) */
#define M12_RX 50.0f
#define M12_RZ (-127.0f)      /* là où Lemba installe la radio */
#define M12_ZX (-70.0f)
#define M12_ZZ (-66.0f)       /* Zobalazo, derrière la maison de l'ouest */
static int m12_repere; static float m12_brouille; static Engin *m12_jeep;
static const Plan M12_A[] = {{-1, 3.4f, p2_plan}, {R_M12_A1, 4.6f, p2_plan}, {R_M12_A2, 4.4f, p2_plan}, {R_M12_A3, 2.2f, p2_plan}};
static const P2Cam M12_A_CAM[] = {P2_TRAV(1, {-20, 5, -62, 40, 4, -120}, {-8, 4, -74, 48, 4, -126}), P2_DUO(N_LEMBA, 0), P2_DUO(N_ZOBALAZO, 0), P2_DUO(0, N_ZOBALAZO)};
static void m12_a_fin(void) { p2_tenir(N_LEMBA, -30, -58, 1.2f); p2_tenir(N_MAKWALA, -33, -56, 1.2f); p2_tenir(N_ZOBALAZO, -36, -60, 1.2f); if (bras_m_ok) arme = arme_voulue = 1; p2_obj(R_M12_OBJ1, M12_RX, M12_RZ, 12); fil_reset(); fil_maj(); }
static const Plan M12_B[] = {{R_M12_B1, 4.6f, p2_plan}, {R_M12_B2, 2.2f, p2_plan}, {R_M12_B3, 4.4f, p2_plan}, {-1, 2.6f, p2_plan}};
static const P2Cam M12_B_CAM[] = {P2_DUO(N_LEMBA, 0), P2_DUO(N_MAKWALA, N_LEMBA), P2_DUO(N_LEMBA, N_MAKWALA), P2_TRAV(0, {-46, 4, -52, -76, 1, -66}, {-54, 3, -56, -76, 1, -66})};
static void m12_vehicule(void) { m12_jeep = k12_engin(EN_JEEP, -40, -53, 1.9f); if (m12_jeep) monde_boite_ajouter(m12_jeep->x, m12_jeep->z, 0.9f, 2.0f, m12_jeep->a, 1.7f); }
static void m12_recherche(void) {
	k12_retirer(k12_nomme(N_ZOBALAZO)); Perso *z = k12_fardc(M12_ZX, M12_ZZ, 1.0f, N_ZOBALAZO, 1); if (z) scr_tenir(z, cs_fardc.touche >= 0 ? cs_fardc.arme : 0);
	k12_m23(-60, -78, -2.4f, 0); k12_m23(-88, -58, 1.2f, 0); k12_m23(-84, -78, 0.8f, 0); k12_m23(-58, -52, -1.6f, 0); k12_m23(-20, -70, 1.0f, 0);
	p2_ph(0); p2_obj(R_M12_OBJ3, M12_ZX, M12_ZZ, 2); p2_suivre_tous(); if (z) { z->etat = E_SCRIPT; z->k_suit = 0; }
}
static void m12_b_fin(void) { k12_point(2); m12_recherche(); }
static const Plan M12_C[] = {{R_M12_C1, 2.8f, p2_plan}, {R_M12_C2, 4.2f, p2_plan}, {R_M12_C3, 3.8f, p2_plan}, {-1, 3.0f, p2_plan}};
static const P2Cam M12_C_CAM[] = {P2_DUO(N_ZOBALAZO, 0), P2_DUO(0, N_ZOBALAZO), P2_DUO(N_MAKWALA, 0), P2_TRAV(2, {-34, 2.5f, -48, -42, 1.2f, -54}, {-22, 11, -38, -44, 1.2f, -58})};
static void m12_radio(void) {   /* étape 1 : l'émission dure 95 secondes, en pause si un M23 est trop près */
	Perso *l = k12_nomme(N_LEMBA); if (l) { m8_poser(l, M12_RX, M12_RZ, 3.1f); p2_tenir(N_LEMBA, M12_RX, M12_RZ, 3.1f); }
	Perso *m = k12_nomme(N_MAKWALA); if (m) { m8_poser(m, M12_RX - 6, M12_RZ + 5, 0); p2_tenir(N_MAKWALA, M12_RX - 6, M12_RZ + 5, -0.6f); }
	k12_retirer(k12_nomme(N_ZOBALAZO)); if (arme == 1) arme = arme_voulue = 0; k12_minuteur = 95; m12_brouille = 0; p2_ph(0); p2_tph = 14; p2_obj(R_M12_OBJ2, M12_RX, M12_RZ, 14);
}
static void m12_peupler(int e) {
	armer(30, 210, 4); p2_nc = 0; p2_ph(0); m12_repere = 0; m12_jeep = 0; k12_bidon = 0;
	patrick->x = e == 0 ? -33 : M12_RX - 2; patrick->z = e == 0 ? -62 : M12_RZ + 6; patrick->a = e ? 0 : 1.9f; m12_vehicule();
	p2_soldat(N_LEMBA, patrick->x - 2, patrick->z + 2, 0); p2_soldat(N_MAKWALA, patrick->x - 3, patrick->z, 0); p2_soldat(N_ZOBALAZO, patrick->x - 1, patrick->z + 3, 0);
	if (e == 0) {
		static const float g[7][3] = {{22, -96, -1.0f}, {36, -110, -2.3f}, {47, -119, 2.6f}, {60, -112, 0.6f}, {52, -134, 1.2f}, {68, -132, -1.4f}, {40, -139, 0.3f}};
		for (int i = 0; i < 7; i++) { Perso *q = k12_m23(g[i][0], g[i][1], g[i][2], 0); if (q) q->k_sourd = 1; }
		p2_obj(R_M12_OBJ1, M12_RX, M12_RZ, 12);
	} else if (e == 1) m12_radio(); else m12_recherche();
}
static void m12_maj(float dt) {
	if (cine_actif) return;
	p2_tph += dt;
	if (k12_etape == 0) {
		if (p2_phase == 0) { p2_ph(1); p2_poser(patrick, -33, -62, -31, -60); p2_poser(k12_nomme(N_LEMBA), -30.8f, -60.4f, -33, -62); p2_poser(k12_nomme(N_ZOBALAZO), -31.4f, -64.0f, -33, -62); p2_poser(k12_nomme(N_MAKWALA), -35.4f, -60.0f, -33, -62); P2_CINE(M12_A, m12_a_fin); return; }
		int al = 0;
		for (int i = 0; i < nb_persos; i++) {   /* guetteurs : ils n'entendent que les tirs ; ils voient devant eux, de près */
			Perso *q = &persos[i]; if (q->type != T_M23 || q->etat == E_MORT || q->x > 4000) continue;
			if (q->etat == E_ALERTE) { al = 1; continue; }
			float dx = patrick->x - q->x, dz = patrick->z - q->z, d = sqrtf(dx * dx + dz * dz) + 0.01f, cv = (dx * sinf(q->a) + dz * cosf(q->a)) / d;
			if ((d < 3.0f && cv > -0.3f) || (d < 17 && cv > 0.55f && monde_vue_libre(q->x, q->y + 1.5f, q->z, patrick->x, patrick->y + 1.4f, patrick->z))) { q->etat = E_ALERTE; q->abri = 2; al = 1; }
		}
		if (al && !m12_repere) { m12_repere = 1; k12_dire(R_M12_V1); for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_M23 && persos[i].etat == E_CALME) persos[i].etat = E_ALERTE; static const float e[2][2] = {{95, -112}, {78, -92}}; vague(e, 2, 5, 5); p2_tenir(N_MAKWALA, 20, -92, 1.6f); }
		if (p2_phase == 1 && k12_m23_vivants() == 0) { p2_ph(2); k12_dire_ensuite(R_M12_V2); p2_obj(R_M12_OBJ1, M12_RX, M12_RZ, 6); }
		if (p2_phase == 2 && zone(M12_RX, M12_RZ, 7) && p2_tph > 2) { k12_point(1); m12_radio(); }
		return;
	}
	if (k12_etape == 1) {
		static const float e[4][2] = {{12, -98}, {98, -108}, {84, -128}, {26, -150}};
		int pres = m23_proche(M12_RX, M12_RZ, 11, 0, 0) != 0;
		if (pres) { if (m12_brouille <= 0) k12_dire(R_M12_V3); m12_brouille = 8; } else { m12_brouille -= dt; k12_minuteur -= dt; }
		if (k12_minuteur > 8 && p2_tph > 17 && k12_m23_vivants() < 9) { int v = p2_phase; p2_ph(v + 1); vague(&e[v % 3], 2, v == 0 ? 4 : 5, 5); }
		if (k12_minuteur <= 0) {
			k12_minuteur = 0.05f; if (k12_m23_vivants() > 0) return;   /* le message est passé : reste à finir le combat */
			k12_minuteur = -1; k12_etape = 1; p2_poser(patrick, M12_RX - 2, M12_RZ + 1.6f, M12_RX, M12_RZ); p2_poser(k12_nomme(N_LEMBA), M12_RX, M12_RZ, M12_RX - 2, M12_RZ + 1.6f); p2_poser(k12_nomme(N_MAKWALA), M12_RX - 2.6f, M12_RZ - 0.8f, M12_RX, M12_RZ);
			P2_CINE(M12_B, m12_b_fin);
		}
		return;
	}
	Perso *z = k12_nomme(N_ZOBALAZO); if (!z) return;
	if (k12_etape == 2 && p2_phase == 0 && dist_p(z) < 3.2f) {
		p2_ph(1); p2_suivre_tous(); k12_dire_ensuite(R_M12_V4); p2_obj(R_M12_OBJ4, -40, -57, 5);
		static const float mo[11][2] = {{-155, -32}, {-120, -42}, {-92, -48}, {-66, -56}, {-30, -64}, {6, -70}, {14, -78}, {-10, -82}, {-40, -72}, {-60, -60}, {-30, -64}}; chemin_def(1, 11, mo); p2_motos(2, 1, 30, (int)chemins[1].l[4]);
		static const float e[2][2] = {{-108, -46}, {-4, -86}}; vague(e, 2, 4, 5);
	}
	if (k12_etape == 2 && p2_phase == 1 && zone(-40, -57, 6.5f) && p2_ennemis() == 0) {
		p2_ph(2); k12_etape = 3; p2_poser(patrick, -39, -58.2f, -41, -59.6f); p2_poser(z, -41.2f, -59.8f, -39, -58.2f); p2_poser(k12_nomme(N_MAKWALA), -36.6f, -59.0f, -39, -58.2f); p2_poser(k12_nomme(N_LEMBA), -43.4f, -58.2f, -39, -58.2f);
		P2_CINE(M12_C, k12_terminer);
	}
}

/* ================================================================ mission 13 : la dernière barque (rive du lac) */
#define M13_MX (-5.0f)
#define M13_MZ 4.0f
#define M13_BX 141.0f
#define M13_BZ 66.0f
static Engin *m13_barque[3]; static int m13_depart, m13_rue; static Perso *m13_passeur;
static const float M13_QUAI[3][2] = {{134, 81.5f}, {141, 83.0f}, {127.5f, 80.5f}};
static const Plan M13_A[] = {{R_M13_A1, 4.6f, p2_plan}, {R_M13_A2, 4.0f, p2_plan}, {R_M13_A3, 4.0f, p2_plan}, {-1, 2.8f, p2_plan}};
static const P2Cam M13_A_CAM[] = {P2_TRAV(1, {123, 6, 62, 136, 0, 90}, {128, 3.4f, 67, 138, 0, 94}), P2_DUO(N_EBEMBE, 0), P2_DUO(N_MAKWALA, 0), P2_TRAV(0, {-112, 3, -56, -60, 1.5f, -53}, {-104, 2.4f, -55, -40, 1.5f, -52})};
static void m13_a_fin(void) { p2_suivre_tous(); p2_obj(R_M13_OBJ1, -92, -55, 10); }
static const Plan M13_B[] = {{-1, 3.0f, p2_plan}, {R_M13_B1, 3.4f, p2_plan}, {R_M13_B2, 2.2f, p2_plan}, {-1, 2.6f, p2_plan}};
static const P2Cam M13_B_CAM[] = {P2_TRAV(0, {126, 3.0f, 64, 137, 0, 86}, {130, 2.2f, 68, 138, 0, 90}), P2_DUO(99, 0), P2_DUO(0, 99), P2_TRAV(0, {148, 3, 76, 128, 0, 62}, {146, 2.4f, 78, 118, 0, 52})};
static void m13_barques(void) { for (int i = 0; i < 3; i++) { m13_barque[i] = k12_engin(EN_BARQUE, M13_QUAI[i][0], M13_QUAI[i][1], 0.25f - i * 0.12f); if (m13_barque[i]) m13_barque[i]->y = LAC_Y - 0.25f; } }
static void m13_familles(int plage) {
	static const float f[9][3] = {{-8, 6, 1}, {-3, 7, 0}, {-1, 5, 3}, {-9, 3, 2}, {-6, 9, 1}, {-2, 9.5f, 4}, {-10, 7, 0}, {0, 8, 1}, {-5, 7, 3}};
	p2_civils(9, f, 1); for (int i = 0; i < p2_nc; i++) if (p2_civ[i]) { if (plage) { m8_poser(p2_civ[i], 134 + (i % 5) * 1.6f, 72.5f + (i / 5) * 1.6f, 0); p2_abriter(p2_civ[i], p2_civ[i]->x, p2_civ[i]->z, 0); } else scr_tenir(p2_civ[i], c_att(p2_civ[i])); }
	if (plage) { enfants(139, 75, 0); for (int i = 0; i < 3; i++) { Perso *q = k12_nomme(N_MERVEILLE + i); if (q) { m8_poser(q, 140 + i * 1.3f, 74, 0); p2_abriter(q, q->x, q->z, 0); q->k_prot = 0; } } }
	else { enfants(-4, 5, 0); for (int i = 0; i < 3; i++) { Perso *q = k12_nomme(N_MERVEILLE + i); if (q) { m8_poser(q, -6 + i * 1.4f, 2.6f, 3.1f); scr_tenir(q, c_att(q)); q->k_prot = 0; } } }
}
static void m13_poste(void) { static const float ent[3][2] = {{98, 24}, {118, 26}, {150, 20}}, rt[4][2] = {{122, 22}, {98, 24}, {76, 34}, {92, 54}}; poste_autour(M13_BX, M13_BZ - 4, ent, 3, rt, 4); }
static void m13_plage(void) {   /* étape 2 : trois départs, un toutes les 32 secondes */
	m13_depart = 0; k12_minuteur = 32; p2_ph(0); p2_tph = 12; p2_obj(R_M13_OBJ4, M13_BX, M13_BZ, 24);
	p2_tenir(N_MAKWALA, 128, 62, -1.2f); p2_tenir(N_JOEL, 149, 60, -0.4f); p2_tenir(N_EBEMBE, 138, 66, 3.1f);
	for (int i = 0; i < p2_nc; i++) p2_abriter(p2_civ[i], 134 + (i % 5) * 1.6f, 72.5f + (i / 5) * 1.6f, 0);
	for (int i = 0; i < 3; i++) p2_abriter(k12_nomme(N_MERVEILLE + i), 140 + i * 1.3f, 74, 0);
	if (!m13_passeur) { m13_passeur = k12_civil(0, 137, 77, 3.1f, 0); if (m13_passeur) { m13_passeur->k_invuln = 1; scr_tenir(m13_passeur, c_att(m13_passeur)); } }
	fil_reset(); fil_maj();
}
static void m13_b_fin(void) { k12_point(2); m13_plage(); }
static void m13_partir(int k) {   /* la barque k quitte la rive avec trois habitants */
	Engin *b = m13_barque[k]; if (!b) return;
	float c[4][2] = {{b->x, b->z}, {b->x - 3 + k, b->z + 16}, {b->x - 16 + k * 8, b->z + 46}, {b->x - 30 + k * 10, b->z + 120}}; chemin_def(1 + k, 4, (const float (*)[2])c); b->chemin = 1 + k; b->s = 0; b->v = 0.6f;
	for (int i = 0; i < 3; i++) { Perso *q = p2_civ[k * 3 + i]; if (!q || q->etat == E_MORT) continue; q->k_prot = 0; q->k_invuln = 1; monter(q, b, (i - 1) * 0.35f, 1.6f - i * 1.5f); q->k_ma = 0; q->k_sfin = c_peur(q); }
}
static const Plan M13_C[] = {{R_M13_C1, 2.8f, p2_plan}, {R_M13_C2, 2.4f, p2_plan}, {R_M13_C3, 2.4f, p2_plan}, {R_M13_C4, 3.4f, p2_plan}, {R_M13_C5, 4.2f, p2_plan}, {R_M13_C6, 6.0f, p2_plan}};
static const P2Cam M13_C_CAM[] = {P2_DUO(N_GRACE, 0), P2_DUO(0, N_GRACE), P2_DUO(N_MERVEILLE, 0), P2_DUO(0, N_MERVEILLE), P2_DUO(N_MAKWALA, 0), P2_TRAV(2, {134.5f, 2.4f, 70, 127, 0, 88}, {137, 6.5f, 60, 124, 0, 104})};
static void m13_peupler(int e) {
	armer(30, 210, 4); k12_prot_max = 4; p2_nc = 0; p2_ph(0); p2_danger_t = 5; k12_lac = 1; m13_depart = 0; m13_rue = 0; m13_passeur = 0; memset(m13_barque, 0, sizeof m13_barque); m13_barques();
	patrick->x = e == 0 ? -122 : e == 1 ? -8 : 138; patrick->z = e == 0 ? -56 : e == 1 ? -6 : 64; patrick->a = e == 0 ? PI2 : e == 1 ? 0 : 3.1f;
	p2_soldat(N_MAKWALA, patrick->x - 2, patrick->z - 1.6f, 1); p2_soldat(N_JOEL, patrick->x - 3, patrick->z + 1.6f, 2); p2_soldat(N_EBEMBE, patrick->x - 4, patrick->z, 3);
	if (e == 0) { static const float g[4][2] = {{-84, -58}, {-78, -50}, {-66, -57}, {-60, -51}}; for (int i = 0; i < 4; i++) k12_m23(g[i][0], g[i][1], -PI2, 0); p2_obj(R_M13_OBJ1, -92, -55, 10); }
	else if (e == 1) m13_familles(0), p2_obj(R_M13_OBJ2, M13_MX, M13_MZ, 5); else { m13_familles(1); m13_plage(); }
	m13_poste();
}
static void m13_maj(float dt) {
	if (cine_actif && k12_etape == 3 && cine_i == 5 && p2_phase == 9) {   /* dernier plan : les enfants sont à bord, la troisième barque s'en va */
		p2_ph(10); m13_partir(2); Engin *b = m13_barque[2];
		if (b) { b->v = 1.1f; for (int i = 0; i < 3; i++) { Perso *q = k12_nomme(N_MERVEILLE + i); if (q) { monter(q, b, i == 1 ? 0.4f : -0.4f, 0.9f - i * 0.8f); q->k_ma = 3.14159f; q->k_sfin = c_att(q); } } if (m13_passeur) { monter(m13_passeur, b, 0, -2.3f); m13_passeur->k_ma = 0; } }
		p2_poser(patrick, 131.5f, 77.6f, 127.5f, 100); p2_poser(k12_nomme(N_MAKWALA), 133.4f, 76.0f, 127.5f, 100);
	}
	if (cine_actif) { for (int k = 0; k < 3; k++) if (m13_barque[k] && m13_barque[k]->chemin >= 0 && m13_barque[k]->v < 1.7f) m13_barque[k]->v += dt * 0.5f; return; }
	p2_tph += dt; poste_caisse(dt);
	if (k12_etape == 0) {
		if (p2_phase == 0) { p2_ph(1); p2_poser(patrick, -120, -55, -117.4f, -54.4f); p2_poser(k12_nomme(N_EBEMBE), -117.4f, -54.2f, -120, -55); p2_poser(k12_nomme(N_MAKWALA), -118.2f, -57.4f, -120, -55); p2_poser(k12_nomme(N_JOEL), -122.6f, -53.6f, -110, -55); P2_CINE(M13_A, m13_a_fin); return; }
		static const float front[3] = {-60, -18, 8};
		if (m13_rue < 2 && (patrick->x > front[m13_rue] - 32 || k12_m23_vivants() == 0)) {   /* la rue se prend bloc par bloc */
			static const float e1[3][2] = {{-22, -57}, {-16, -50}, {-30, -53}}, e2[3][2] = {{24, -56}, {30, -46}, {14, -52}};
			m13_rue++; if (m13_rue == 1) vague(e1, 3, 5, 4); else { vague(e2, 3, 4, 4); static const float pk[3][2] = {{100, -52}, {60, -52}, {30, -54}}; chemin_def(1, 3, pk); p2_pickup(1, 0, 9); }
		}
		p2_obj(R_M13_OBJ1, m13_rue == 0 ? -72 : m13_rue == 1 ? -26 : 8, -53, 8);
		if (m13_rue == 2 && p2_ennemis() == 0) { k12_point(1); m13_familles(0); p2_ph(0); p2_obj(R_M13_OBJ2, M13_MX, M13_MZ, 5); }
		return;
	}
	if (k12_etape == 1) {
		if (p2_phase == 0 && zone(M13_MX, M13_MZ, 6)) {
			p2_ph(1); for (int i = 0; i < 3; i++) { Perso *q = k12_nomme(N_MERVEILLE + i); k12_suivre(q, 1 + i); } for (int i = 0; i < p2_nc; i++) if (p2_civ[i] && p2_civ[i]->etat != E_MORT) k12_suivre(p2_civ[i], 4 + i);
			for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_FARDC && persos[i].k_suit) persos[i].k_suit += 5; fil_reset(); fil_maj();
			k12_dire_ensuite(R_M13_V1); p2_obj(R_M13_OBJ3, M13_BX, M13_BZ, 8); m13_rue = 0;
		}
		if (p2_phase == 1) {
			p2_danger(dt, patrick->x, patrick->z, 14);
			if (!m13_rue && patrick->x > 28) { m13_rue = 1; static const float e[2][2] = {{78, 6}, {84, 44}}; vague(e, 2, 5, 5); }
			if (m13_rue == 1 && patrick->x > 74) { m13_rue = 2; static const float mo[9][2] = {{112, -48}, {126, -28}, {132, 0}, {122, 22}, {98, 24}, {76, 34}, {92, 54}, {118, 46}, {122, 22}}; chemin_def(1, 9, mo); p2_motos(2, 1, 20, (int)chemins[1].l[3]); static const float e[2][2] = {{134, 10}, {120, 20}}; vague(e, 2, 3, 4); }
			if (zone(M13_BX, M13_BZ, 11) && m13_rue == 2 && p2_ennemis() == 0) {
				p2_ph(2); m13_passeur = k12_civil(0, 137, 77, 3.1f, 0); if (m13_passeur) m13_passeur->k_invuln = 1; p2_anonyme = m13_passeur; p2_poser(m13_passeur, 137, 75.4f, 139, 73.4f); p2_poser(patrick, 139, 73.4f, 137, 75.4f);
				for (int i = 0; i < p2_nc; i++) if (p2_civ[i] && p2_civ[i]->etat != E_MORT) p2_poser(p2_civ[i], 140 + (i % 4) * 1.4f, 69 + (i / 4) * 1.4f, 137, 80); for (int i = 0; i < 3; i++) p2_poser(k12_nomme(N_MERVEILLE + i), 141.2f + i, 73.2f, 137, 80);
				p2_poser(k12_nomme(N_MAKWALA), 134.6f, 72.4f, 120, 40); P2_CINE(M13_B, m13_b_fin);
			}
		}
		return;
	}
	if (k12_etape != 2) return;
	for (int k = 0; k < 3; k++) if (m13_barque[k] && m13_barque[k]->chemin >= 0 && m13_barque[k]->v < 1.7f) m13_barque[k]->v += dt * 0.35f;
	p2_danger(dt, 138, 73, 15);
	static const float e[4][2] = {{98, 40}, {116, 8}, {136, 4}, {100, 62}};
	if (p2_tph > 15 && p2_phase < 5 && k12_m23_vivants() < 10) {
		int v = p2_phase; p2_ph(v + 1); vague(&e[v % 3], 2, v < 2 ? 4 : 5, 6);
		if (v == 2) { static const float pk[4][2] = {{118, -50}, {126, -20}, {130, 12}, {132, 32}}; chemin_def(0, 4, pk); p2_pickup(0, 0, 9); }
		if (v == 3) { static const float pk[3][2] = {{40, 20}, {80, 34}, {104, 44}}; chemin_def(0, 3, pk); p2_pickup(0, 0, 10); }
	}
	k12_minuteur -= dt;
	if (k12_minuteur <= 0 && m13_depart < 2) { m13_partir(m13_depart); k12_dire(m13_depart ? R_M13_V3 : R_M13_V2); m13_depart++; k12_minuteur = 32; }
	if (k12_minuteur <= 0) {
		k12_minuteur = 0.05f; if (p2_ennemis() > 0) return;
		k12_minuteur = -1; k12_etape = 3; p2_ph(9); Engin *b = m13_barque[2];
		for (int i = 6; i < 9; i++) if (p2_civ[i] && p2_civ[i]->etat != E_MORT && b) { p2_civ[i]->k_prot = 0; monter(p2_civ[i], b, (i - 7) * 0.35f, 1.8f - (i - 6) * 1.4f); p2_civ[i]->k_ma = 0; p2_civ[i]->k_sfin = c_peur(p2_civ[i]); }
		p2_poser(patrick, 130.5f, 74.6f, 129, 76); p2_poser(k12_nomme(N_GRACE), 129.2f, 76.2f, 130.5f, 74.6f); p2_poser(k12_nomme(N_MERVEILLE), 131.4f, 76.4f, 130.5f, 74.6f); p2_poser(k12_nomme(N_JUNIOR), 128.2f, 75.2f, 130.5f, 74.6f); p2_poser(k12_nomme(N_MAKWALA), 132.8f, 73.2f, 130.5f, 74.6f); if (m13_passeur) { m8_poser(m13_passeur, 126.4f, 78.2f, 1.2f); scr_tenir(m13_passeur, c_att(m13_passeur)); }
		P2_CINE(M13_C, k12_terminer);
	}
}
