/* postes.c (inclus par kivunda2012.c) : 24/12, demande de dev : « un endroit précis, pas du désordre » ; des abris des deux côtés, l'ennemi en face à distance, des vagues.
   1. Outils : poser les abris d'un poste, lancer une vague qui se bat de loin puis se rapproche, des assaillants qui courent vers une porte à défendre.
   2. Mission 01 : l'AK, le combat dans l'avenue, les familles qui fuient vers l'église sous la protection de Patrick, puis la porte de l'église à tenir.
   3. Mission 02 : de l'église à l'école, puis l'école à tenir.
   Les M23 : maj_m23 et maj_assaut (main.c). Champs utiles : k_loin (distance à laquelle il reste, elle diminue avec le temps), k_assaut (court vers la porte). */

/* ---- abris */
typedef struct { int type; float x, z, a; } AbriPlan;   /* type >= 10 : épave de l'engin (type - 10) */
#define EPAVE(e) (10 + (e))
static void poste_abris(const AbriPlan *p, int n) {
	for (int i = 0; i < n; i++) {
		if (p[i].type < 10) { monde_abri_poser(p[i].type, p[i].x, p[i].z, p[i].a); continue; }
		Engin *e = k12_engin(p[i].type - 10, p[i].x, p[i].z, p[i].a); if (!e) continue;
		e->detruit = 1; monde_boite_ajouter(e->x, e->z, 0.95f, 2.0f, e->a, 1.6f); feu_ajouter(e->x + sinf(e->a) * 1.3f, e->y + 1.1f, e->z + cosf(e->a) * 1.3f, 0.45f, 0.9f);
	}
}
#define ABRIS(t) poste_abris(t, sizeof t / sizeof *t)
/* poste placé tout seul autour de (px, pz) : un abri pour nous et un pour eux dans la direction de chaque entrée de l'ennemi, là où la place est libre ;
   route : trajet des motos et des pick-up, à laisser dégagé */
static int poste_libre(float x, float z, const float (*route)[2], int nr) {
	for (int i = 0; i < 9; i++) if (!sol_libre(x + (i % 3 - 1) * 1.7f, z + (i / 3 - 1) * 1.7f, 0.5f) || fabsf(monde_sol(x + (i % 3 - 1) * 1.7f, z + (i / 3 - 1) * 1.7f) - monde_sol(x, z)) > 0.75f) return 0;
	for (int i = 0; i + 1 < nr; i++) for (int k = 0; k <= 8; k++) { float dx = route[i][0] + (route[i + 1][0] - route[i][0]) * k / 8 - x, dz = route[i][1] + (route[i + 1][1] - route[i][1]) * k / 8 - z; if (dx * dx + dz * dz < 4.2f * 4.2f) return 0; }
	for (int i = 0; i < nb_persos; i++) { float dx = persos[i].x - x, dz = persos[i].z - z; if (dx * dx + dz * dz < 2.4f * 2.4f) return 0; }
	return 1;
}
static void poste_autour(float px, float pz, const float (*e)[2], int ne, const float (*route)[2], int nr) {
	static const int NOUS[3] = {AB_SACS, AB_CAISSES, AB_SACS}, EUX[4] = {AB_MURET, AB_SACS, AB_TRONC, AB_CAISSES};
	for (int i = 0; i < ne; i++) for (int cote = 0; cote < 2; cote++) {
		float a0 = angle_vers(e[i][0] - px, e[i][1] - pz), l = sqrtf((e[i][0] - px) * (e[i][0] - px) + (e[i][1] - pz) * (e[i][1] - pz)), r0 = cote ? (l * 0.72f > 30 ? 30 : l * 0.72f) : 5.0f; int mis = 0;
		for (int k = 0; k < 20 && !mis; k++) { float a = a0 + ((k & 1) ? -1 : 1) * ((k % 10 + 1) / 2) * 0.16f, r = r0 + (k / 10) * (cote ? -5 : 2.5f), x = px + sinf(a) * r, z = pz + cosf(a) * r;
			if (poste_libre(x, z, route, nr)) { monde_abri_poser(cote ? EUX[i & 3] : NOUS[i % 3], x, z, cote ? a + PI : a); mis = 1; } }
	}
	for (int k = 0; k < 12; k++) { float a = k * 0.5236f, x = px + sinf(a) * 3.0f, z = pz + cosf(a) * 3.0f; if (poste_libre(x, z, route, nr)) { monde_abri_poser(AB_MUNITIONS, x, z, a); break; } }
}
/* caisse de munitions : se servir en passant à côté, une fois toutes les 20 s */
static float caisse_cd;
static void poste_caisse(float dt) {
	if (caisse_cd > 0) { caisse_cd -= dt; return; }
	float x, z; int t; for (int i = 0; (t = monde_abri_pose(i, &x, &z)) >= 0; i++) if (t == AB_MUNITIONS && zone(x, z, 1.9f) && !k12_sans_ak && (reserve < 120 || grenades < 1 || armes_basses())) {
		if (reserve < 180) reserve = 180; if (grenades < 2) grenades = 2; if (armes_fardc) { int b = arme_balles(arme) != &munitions && recharge_t > 0; armes_remplir(); if (b) recharge_t = 0; } caisse_cd = 20; son_jouer(SON_RECHARGE, 0.9f, 0); annoncer("Munitions reprises dans la caisse", 2); return; }
}
/* ---- vagues : n combattants (selon la difficulté), dont « assaut » courent vers la porte (as_x, as_z) ; les autres restent à « loin » mètres et se rapprochent peu à peu */
static void vague_loin(const float (*e)[2], int ne, int n, float disp, float loin, int assaut) {
	vague_mach = assaut > 0 ? 5 : 4; vague(e, ne, n, disp); vague_mach = 3;
	for (int i = 0; i < vague_n; i++) { Perso *q = vague_p[i]; if (!q || q->k_mach) continue; q->k_loin = loin + (i % 3) * 3; if (assaut > 0 && i % 2 == 0) { q->k_assaut = 1; q->k_loin = 0; assaut--; } }
}
static int postes_vague, postes_vagues; static float postes_porte = -1;   /* affichage : vague en cours, porte de 0 à 100 (-1 : pas affichée) */
static int postes_arrives, postes_familles;                              /* affichage : personnes à l'abri */
static void postes_reset(void) { postes_vague = postes_vagues = 0; postes_porte = -1; postes_arrives = postes_familles = 0; caisse_cd = 0; as_actif = 0; }
static void postes_hud(void) {
	portes_hud(); char b[64]; int y = 61;
	if (postes_familles) { sprintf(b, "À L'ABRI  %d / %d", postes_arrives, postes_familles); hud_degrade(8, y, hud_largeur(b, 1) + 12, 13, HUD_PANNEAU_H, HUD_PANNEAU_B); hud_texte(15, y, b, 1, 0xff90d0a0, 0); y += 14; }
	if (postes_vagues) { sprintf(b, "VAGUE  %d / %d", postes_vague, postes_vagues); hud_degrade(8, y, hud_largeur(b, 1) + 12, 13, HUD_PANNEAU_H, HUD_PANNEAU_B); hud_texte(15, y, b, 1, 0xffd0d0d0, 0); y += 14; }
	if (postes_porte >= 0) {
		int w = hud_largeur("PORTE ", 1), l = (int)(postes_porte * 0.8f); hud_degrade(8, y, w + 98, 13, HUD_PANNEAU_H, HUD_PANNEAU_B); hud_texte(15, y, "PORTE", 1, postes_porte < 40 ? 0xff4c54ff : 0xffd0d0d0, 0);
		hud_rect(17 + w, y + 4, 80, 5, 0x90202020); hud_rect(17 + w, y + 4, l, 5, postes_porte < 40 ? 0xff4c54ff : 0xff58b0d8);
	}
}
/* une balle perdue vers les habitants : jamais vers un enfant */
static void tir_sur_habitants(Perso *g, Perso **v, int n, int degats, float chance) {
	if (!g || n <= 0) return; Perso *c = v[rand() % n]; float bx, by, bz; bouche(g, &bx, &by, &bz);
	int touche = alea() < chance; float ex = c->x + (touche ? 0 : (alea() - 0.5f) * 3), ez = c->z + (touche ? 0 : (alea() - 0.5f) * 3), ey = touche ? c->y + 1.0f : monde_sol(ex, ez) + 0.05f;
	ajouter_trace(bx, by, bz, ex, ey, ez, 0xa040a0ff); impact(ex, ey, ez, touche); k12_trace_son(g->x, g->z, 1); if (touche) blesser(c, degats, g->x, g->z);
}
static int habitant_adulte(const Perso *q) { return q->type == T_CIVIL && (int)q->vit != 2 && (int)q->vit != 4; }

/* ================================================================ mission 01 : la première résistance (Kivunda) */
#define EG_X (-10.0f)      /* église : porte sur z = 71,4 ; la nef va de 76 à 100 */
#define EG_Z 71.4f
#define M1_NF 9
static Perso *m1_pillard, *m1_f[M1_NF]; static int m1_wp[M1_NF], m1_renfort; static float m1_bloque[M1_NF], m1_tir, m1_appel, m1_pause, m1_perdu;
/* le poste de l'avenue : la voiture en panne à gauche (elle est dans la carte), des sacs à droite ; en face, une épave et des murets */
static const AbriPlan M1_AVENUE[] = {{AB_SACS, -15.2f, -44, 0}, {AB_CAISSES, -8.6f, -33, 0.15f}, {EPAVE(EN_JEEP), -7.4f, -11.5f, 1.25f}, {AB_MURET, -16.6f, -14, 0.1f}, {AB_SACS, -9.5f, -1.5f, PI}, {AB_MURET, -17.5f, 3.5f, PI - 0.1f}};
/* le poste du carrefour : Patrick à l'ouest du marché, eux derrière des sacs et des caisses entre les étals ; les familles passent dans son dos */
static const AbriPlan M1_CARREFOUR[] = {{AB_SACS, -6.6f, 5.6f, PI2}, {AB_MURET, -6.0f, 17.5f, PI2}, {AB_TRONC, -7.5f, 26.5f, PI2 - 0.15f}, {AB_MUNITIONS, -9.4f, 9.6f, PI2},
	{AB_MURET, 16.5f, 5.5f, -PI2}, {AB_SACS, 22.5f, 16.6f, -PI2}, {AB_CAISSES, 22.0f, 25.6f, -PI2}, {AB_MURET, 13.5f, 36.5f, -PI2 - 0.2f}};
/* la porte de l'église : deux murs de sacs devant le clocher, le plateau à découvert, eux sur la crête */
static const AbriPlan M1_EGLISE[] = {{AB_SACS, -14.6f, 66.8f, PI}, {AB_SACS, -5.4f, 66.8f, PI}, {AB_MUNITIONS, -8.6f, 74.4f, PI},
	{AB_MURET, -15.5f, 43.5f, 0.05f}, {AB_SACS, -7.0f, 40.5f, 0}, {AB_CAISSES, 1.5f, 44.5f, -0.1f}, {AB_TRONC, 9.5f, 51.0f, -0.35f}, {AB_TRONC, -3.4f, 55.0f, 0.12f}};
static const float M1_SORTIE[8][2] = {{-15, -54}, {-12.6f, -38}, {-12.8f, -20}, {-13.2f, -4}, {-14, 22}, {-16, 46}, {-10.2f, 62}, {-10, 69.5f}};
#define M1_NW 11
static void m1_point(int k, int i, float *x, float *z) {   /* k-ième point du chemin de l'habitant i ; à la fin, sa place entre les bancs et l'autel */
	float d = (i % 3 - 1) * 0.95f;
	if (k < 8) { *x = M1_SORTIE[k][0] + (k < 7 ? d : d * 0.3f); *z = M1_SORTIE[k][1]; return; }
	if (k == 8) { *x = EG_X + d * 0.3f; *z = 77.5f; return; }
	if (k == 9) { *x = EG_X + d * 0.4f; *z = 92.8f; return; }
	*x = EG_X + (i - 4) * 1.35f; *z = 94.6f + (i & 1) * 1.1f;
}
static void m1_familles(int dedans) {
	static const float civ[6][3] = {{-39, -55, 0}, {-22, -72, 1}, {-26, -82, 3}, {-6, -83, 0}, {-30, -62, 1}, {-4, -60, 2}};
	for (int i = 0; i < 6; i++) { m1_f[i] = k12_civil(i == 5 ? 3 : (int)civ[i][2], civ[i][0], civ[i][1], alea() * 6, 0); if (m1_f[i]) m1_f[i]->etat = E_PEUR; }
	for (int i = 6; i < M1_NF; i++) m1_f[i] = 0;
	if (dedans) { enfants(-12, -58, 0); m1_f[6] = k12_nomme(N_MERVEILLE); m1_f[7] = k12_nomme(N_JUNIOR); m1_f[8] = k12_nomme(N_GRACE); }
	for (int i = 0; i < M1_NF && dedans; i++) { Perso *p = m1_f[i]; if (!p) continue; p->k_prot = 1; m1_wp[i] = -1; m1_bloque[i] = 0;
		if (dedans == 2) { m1_point(M1_NW - 1, i, &p->x, &p->z); p->y = monde_sol(p->x, p->z); p->bx = p->x; p->bz = p->z; p->etat = E_ABRI; p->cote = PI; m1_wp[i] = M1_NW; } }
}
static void m1_fuite_debut(void); static void m1_siege_debut(int e); static void m1_dans_eglise(void); static const Plan M1_FIN[3];
static void m1_peupler(int e) {
	patrick->x = -13; patrick->z = -68; patrick->a = 0; m1_pillard = 0; m1_renfort = 0; m1_tir = 4; m1_appel = 0; m1_pause = 0; m1_perdu = 0;
	if (e < 2) ABRIS(M1_AVENUE); else if (e == 2) { ABRIS(M1_CARREFOUR); poste_abris(M1_AVENUE + 2, 1); } else ABRIS(M1_EGLISE);
	m1_familles(e >= 3 ? 2 : e == 2);
	if (e == 0) {
		k12_sans_ak = 1; munitions = 0; reserve = 0; grenades = 0; arme = arme_voulue = bras_m_ok ? 1 : 0;
		m1_pillard = k12_m23(-15, -51, 0.3f, 0); if (m1_pillard) { m1_pillard->k_sourd = 1; m1_pillard->pv = 70; }   /* il fouille une maison, dos tourné */
		Perso *a = k12_m23(-4, -12, PI2 * 2, 0), *b = k12_m23(-22, -8, PI2 * 2, 0); if (a) a->k_sourd = 1; if (b) b->k_sourd = 1;
		k12_objectif(R_M1_OBJ1); k12_dire_ensuite(R_M1_P1);
	} else if (e == 1) {
		armer(30, 120, 0); static const float p[4][2] = {{-9, -4}, {-17, -9}, {-11, 8}, {-19, 6}}; vague_loin(p, 4, 4, 2, 26, 0); k12_objectif(R_M1_OBJ3);
	} else if (e == 2) { armer(30, 150, 2); patrick->x = -9.5f; patrick->z = -4; m1_fuite_debut(); }
	else { armer(30, 180, 2); patrick->x = EG_X; patrick->z = 72.6f; patrick->a = PI; m1_siege_debut(e); }
}
/* ---- étape 2 : les familles courent vers l'église, Patrick tient le carrefour */
static const float M1_MARCHE[4][2] = {{36, 10}, {39, 25}, {30, 37}, {24, -3}};
static void m1_fuite_debut(void) { for (int i = 0; i < M1_NF; i++) m1_wp[i] = -1; m1_renfort = 0; postes_familles = M1_NF; postes_arrives = 0; k12_tp = 0; m1_tir = 5; k12_objectif(R_E_OBJ1); k12_dire_ensuite(R_E_1); k12_dire_ensuite(R_E_2); }
static void m1_fuite(float dt) {
	int poste = zone(-9, 8, 13), morts = 0, dehors = 0, dehors_n = 0; Perso *v[M1_NF];
	if (m1_renfort == 0) { k12_tp = 0; if (zone(-9, 4, 15)) { m1_renfort = 1; vague_loin(M1_MARCHE, 4, 5, 4, 30, 0); k12_dire_ensuite(R_E_3); } }
	else {
		static const float quand[3] = {15, 31, 46}; static const int combien[3] = {3, 4, 3};
		if (m1_renfort <= 3 && k12_tp > quand[m1_renfort - 1] && k12_m23_vivants() < 11) { vague_loin(M1_MARCHE + (m1_renfort & 1) * 2, 2, combien[m1_renfort - 1], 5, 28, 0); m1_renfort++; }
	}
	for (int i = 0; i < M1_NF; i++) {
		Perso *p = m1_f[i]; if (!p) { morts++; continue; } if (p->etat == E_MORT) { morts++; continue; }
		if (m1_wp[i] >= M1_NW) continue;
		if (m1_wp[i] < 0) { if (m1_renfort && k12_tp > 1.5f + (i % 3) * 11.0f + (i / 3) * 0.9f) { m1_wp[i] = 0; while (m1_wp[i] < 3 && p->z > M1_SORTIE[m1_wp[i]][1] - 1) m1_wp[i]++; } else continue; }
		float x, z; m1_point(m1_wp[i], i, &x, &z); float dx = x - p->x, dz = z - p->z; m1_bloque[i] += dt;
		if (dx * dx + dz * dz < 1.1f || (m1_bloque[i] > 11 && dist_p(p) > 12)) {
			if (m1_bloque[i] > 11) { p->x = x; p->z = z; } m1_bloque[i] = 0; m1_wp[i]++;
			if (m1_wp[i] == 9) postes_arrives++;
			if (m1_wp[i] >= M1_NW) { p->etat = E_ABRI; p->bx = p->x; p->bz = p->z; p->cote = PI; continue; }
			m1_point(m1_wp[i], i, &x, &z);
		}
		if (p->etat != E_SCRIPT || p->bx != x || p->bz != z) { scr_aller(p, x, z, habitant_adulte(p) ? 4.4f : 4.1f); p->k_sfin = c_peur(p); }
		if (m1_wp[i] < 9) { dehors++; if (habitant_adulte(p)) v[dehors_n++] = p; }
	}
	/* plus il reste de M23 debout, plus les familles sont en danger */
	m1_tir -= dt;
	if (m1_tir <= 0 && dehors_n) { m1_tir = 3.4f * DIF->attente; Perso *g = 0; for (int e = 0; e < 8 && !g; e++) { Perso *q = &persos[rand() % nb_persos]; if (q->type == T_M23 && q->etat == E_ALERTE && !q->k_mach && q->x < 4000 && q->k_cache <= 0) g = q; }
		if (g) { Perso *w[M1_NF]; int k = 0; for (int i = 0; i < dehors_n; i++) { float ax = v[i]->x - g->x, az = v[i]->z - g->z; if (ax * ax + az * az < 50 * 50 && monde_vue_libre(g->x, g->y + 1.5f, g->z, v[i]->x, v[i]->y + 1.2f, v[i]->z)) w[k++] = v[i]; } tir_sur_habitants(g, w, k, 14, 0.40f * DIF->precision); } }
	if (!poste && m1_renfort && dehors) { m1_appel -= dt; if (m1_appel <= 0) { m1_appel = 9; annoncer("Reste au carrefour : les familles passent derrière toi !", 3); } }
	if (m1_renfort && dehors == 0 && morts < M1_NF) {
		int reste = 0; for (int i = 0; i < M1_NF; i++) if (m1_f[i] && m1_f[i]->etat != E_MORT && m1_wp[i] < 9) reste++;
		if (!reste) { if (k12_obj != R_E_OBJ2) { k12_objectif(R_E_OBJ2); k12_dire_ensuite(R_E_4); } if (zone(EG_X, 70.5f, 4.2f)) { m1_dans_eglise(); } }
	}
}
/* ---- cinématique : tout le monde est entré */
static void m1_c1(float t, float T, int d) {   /* depuis l'autel : les familles se serrent, Patrick entre le dernier */
	static const float a[6] = {-13.6f, 2.5f, 97.2f, -10, 1.0f, 86}, b[6] = {-11.8f, 2.1f, 97.6f, -10, 1.3f, 80};
	if (d) { for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_M23 && persos[i].etat != E_MORT) k12_retirer(&persos[i]); patrick->x = EG_X; patrick->z = 73.0f; patrick->a = 0; scr_aller(patrick, EG_X, 82.5f, 3.2f); patrick->k_sfin = cs_patrick.arme; }
	cine_noir = 1 - lisse(t / 0.8f); cine_cam_de(t / T, a, b);
}
static Perso *m1_parle;
static void m1_c2(float t, float T, int d) { if (d) { m1_parle = 0; for (int i = 0; i < 6 && !m1_parle; i++) if (m1_f[i] && m1_f[i]->etat != E_MORT) m1_parle = m1_f[i]; if (m1_parle) { m8_poser(m1_parle, EG_X + 0.5f, 85.0f, PI); scr_tenir(m1_parle, c_att(m1_parle)); } patrick->x = EG_X; patrick->z = 82.5f; scr_tenir(patrick, cs_patrick.arme); patrick->a = 0; } if (m1_parle) m4_sur(patrick, m1_parle); }
static void m1_c3(float t, float T, int d) { if (m1_parle) m4_sur(m1_parle, patrick); }
static void m1_c4(float t, float T, int d) {   /* il ressort dans la porte : le plateau, les sacs, la crête */
	static const float a[6] = {-10, 2.1f, 78.5f, -10, 1.5f, 66}, b[6] = {-10, 1.75f, 75.0f, -10, 1.35f, 58};
	if (d) { patrick->x = EG_X; patrick->z = 78.5f; patrick->a = PI; scr_aller(patrick, EG_X, 72.4f, 2.6f); patrick->k_sfin = cs_patrick.arme; if (m1_parle) { int i = 0; while (i < 6 && m1_f[i] != m1_parle) i++; float x, z; m1_point(M1_NW - 1, i, &x, &z); m1_parle->etat = E_ABRI; m1_parle->bx = x; m1_parle->bz = z; m1_parle->cote = PI; } }
	cine_cam_de(t / T, a, b); if (t > T - 0.5f) cine_noir = 0;
}
static const Plan M1_ENTRER[] = {{R_E_5, 3.6f, m1_c1}, {R_E_6, 3.0f, m1_c2}, {R_E_7, 3.4f, m1_c3}, {R_E_8, 3.4f, m1_c4}};
static void m1_entrer_fin(void) { patrick->x = EG_X; patrick->z = 72.6f; patrick->a = PI; if (reserve < 150) reserve = 150; if (grenades < 2) grenades = 2; k12_point(3); m1_siege_debut(3); }
static void m1_dans_eglise(void) {
	monde_boites_reset(); feu_vider_extra(); memset(engins, 0, sizeof engins); ABRIS(M1_EGLISE); as_actif = 0;
	for (int i = 0; i < M1_NF; i++) if (m1_f[i] && m1_f[i]->etat != E_MORT) { Perso *p = m1_f[i]; m1_wp[i] = M1_NW; m1_point(M1_NW - 1, i, &p->x, &p->z); p->y = monde_sol(p->x, p->z); p->etat = E_ABRI; p->bx = p->x; p->bz = p->z; p->cote = PI; }
	cine_lancer(M1_ENTRER, sizeof M1_ENTRER / sizeof *M1_ENTRER, m1_entrer_fin);
}
/* ---- étapes 3 à 5 : une vague par étape */
static const float M1_CRETE[5][2] = {{-8, 29}, {4, 33}, {-19, 31}, {15, 41}, {-34, 47}};
static void m1_siege_debut(int e) { as_actif = 1; as_x = EG_X; as_z = EG_Z - 0.9f; postes_porte = 100; postes_vagues = 3; postes_vague = e - 2; postes_familles = 0; m1_pause = 5; m1_renfort = 0; k12_objectif(R_E_OBJ3); if (e == 3) k12_dire_ensuite(R_E_9); }
static void m1_siege(float dt) {
	int v = k12_etape - 2, vivants = k12_m23_vivants();
	if (m1_renfort == 0) {
		m1_pause -= dt; if (m1_pause > 0) return;
		static const int N1[3] = {5, 6, 7}, AS[3] = {2, 3, 4}; vague_loin(M1_CRETE, v == 1 ? 3 : v == 2 ? 4 : 5, N1[v - 1], 5, 25, AS[v - 1]); m1_renfort = 1; k12_tp = 0; m1_pause = 0;
		{ char b[40]; sprintf(b, "Vague %d sur 3", v); annoncer(b, 2.5f); } if (v == 2) k12_dire_ensuite(R_E_10); if (v == 3) k12_dire_ensuite(R_E_11);
	} else if (m1_renfort == 1 && (vivants <= 4 || k12_tp > 45)) {   /* la vague se renouvelle avant d'être finie : pas de temps mort */
		static const int N2[3] = {3, 5, 6}; vague_loin(M1_CRETE + 1, 4, N2[v - 1], 5, 23, v); m1_renfort = 2;
	} else if (m1_renfort == 2 && vivants == 0) {
		if (v < 3) { if (postes_porte < 100) { postes_porte += 35; if (postes_porte > 100) postes_porte = 100; } k12_point(k12_etape + 1); postes_vague = k12_etape - 2; m1_renfort = 0; m1_pause = 7; annoncer("Ils reculent. Recharge et reprends des munitions.", 3.5f); }
		else { k12_etape = 6; k12_tp = 0; as_actif = 0; postes_vagues = 0; cine_lancer(M1_FIN, 3, k12_terminer); }
		return;
	}
	/* la porte : chaque M23 qui l'atteint la force ; s'ils entrent, c'est perdu */
	int n = 0; for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->type != T_M23 || q->etat == E_MORT || q->x > 4000) continue; float dx = q->x - EG_X, dz = q->z - EG_Z; if (dx * dx + dz * dz < 3.4f * 3.4f || (q->z > EG_Z && fabsf(dx) < 7)) n++; }
	if (n) {
		postes_porte -= (3.0f + 3.5f * n) * dt; m1_appel -= dt; if (m1_appel <= 0) { m1_appel = 5; annoncer("Ils sont à la porte !", 2); dire(VOIX_SECOURS, EG_X, 80, 3.0f); }
		if (postes_porte <= 0) { postes_porte = 0; k12_echec_prot = 1; }
	} else if (postes_porte < 100) postes_porte += 0.6f * dt;
	if (!zone(EG_X, EG_Z, 20)) { m1_perdu += dt; if (m1_perdu > 4) { m1_perdu = -6; annoncer("Reviens à la porte de l'église !", 3); } } else m1_perdu = 0;
}
static void m1_f1(float t, float T, int d) {   /* le silence revient sur le plateau */
	static const float a[6] = {-4, 3.0f, 62, -10, 1.8f, 71}, b[6] = {-7, 2.0f, 64.5f, -10, 1.6f, 72};
	if (d) { patrick->x = EG_X; patrick->z = 71.8f; patrick->a = PI; scr_tenir(patrick, cs_patrick.arme); } cine_cam_de(t / T, a, b);
}
static void m1_f2(float t, float T, int d) { if (d) { m1_parle = 0; for (int i = 0; i < 6 && !m1_parle; i++) if (m1_f[i] && m1_f[i]->etat != E_MORT) m1_parle = m1_f[i]; patrick->z = 74.6f; patrick->a = 0; if (m1_parle) { m8_poser(m1_parle, EG_X + 0.3f, 77.4f, PI); scr_tenir(m1_parle, c_att(m1_parle)); } } if (m1_parle) m4_sur(patrick, m1_parle); }
static void m1_f3(float t, float T, int d) { if (m1_parle) m4_sur(m1_parle, patrick); cine_noir = lisse((t - T + 0.8f) / 0.8f); }
static const Plan M1_FIN[3] = {{R_E_12, 3.4f, m1_f1}, {R_E_13, 3.4f, m1_f2}, {R_E_14, 4.0f, m1_f3}};
static void m1_maj(float dt) {
	if (cine_actif) return;
	poste_caisse(dt);
	if (k12_etape == 0) {
		if (m1_pillard && m1_pillard->etat == E_MORT && !k12_ak_pose && k12_sans_ak) {   /* le pillard est tombé : son fusil est au sol */
			k12_ak_pose = 1; k12_ak_x = m1_pillard->x + 0.8f; k12_ak_z = m1_pillard->z + 0.3f; m1_pillard->rafale = -1; k12_objectif(R_M1_OBJ2);
		}
		if (m1_pillard && m1_pillard->etat == E_ALERTE && k12_sans_ak) m1_pillard->k_sourd = 0;
		if (k12_ak_pose && zone(k12_ak_x, k12_ak_z, 1.8f)) {
			k12_ak_pose = 0; armer(30, 120, 0); son_jouer(SON_RECHARGE, 0.9f, 0); annoncer("AK-47 ramassé", 2);
			k12_point(1); k12_objectif(R_M1_OBJ3);
			for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_M23 && persos[i].etat != E_MORT) { persos[i].k_sourd = 0; persos[i].etat = E_ALERTE; persos[i].abri = 0; persos[i].k_loin = 28; }
			static const float p[2][2] = {{-11, 10}, {-19, 8}}; vague_loin(p, 2, 3, 3, 28, 0);
			k12_dire_ensuite(R_M1_C1); k12_dire_ensuite(R_M1_P2);
		}
		return;
	}
	if (k12_etape == 1) {   /* le combat de l'avenue : une seconde vague remonte quand la première faiblit */
		if (!m1_renfort && k12_tp > 6 && k12_m23_vivants() <= 2) { m1_renfort = 1; static const float p[3][2] = {{-9, 24}, {-18, 26}, {-13, 32}}; vague_loin(p, 3, 5, 4, 24, 0); annoncer("D'autres arrivent ! Reste à couvert.", 3); }
		else if (m1_renfort && k12_m23_vivants() == 0) {
			if (reserve < 90) reserve = 90;
			k12_point(2); monde_boites_reset(); feu_vider_extra(); memset(engins, 0, sizeof engins); ABRIS(M1_CARREFOUR); poste_abris(M1_AVENUE + 2, 1);
			enfants(-12, -58, 0); m1_f[6] = k12_nomme(N_MERVEILLE); m1_f[7] = k12_nomme(N_JUNIOR); m1_f[8] = k12_nomme(N_GRACE);
			for (int i = 0; i < M1_NF; i++) if (m1_f[i]) { m1_f[i]->k_prot = 1; m1_bloque[i] = 0; }
			m1_fuite_debut();
		}
		return;
	}
	if (k12_etape == 2) { m1_fuite(dt); return; }
	if (k12_etape <= 5) m1_siege(dt);
}

/* ================================================================ mission 02 : protéger les habitants (de l'église à l'école) */
static const float M2_ENTREES[4][2] = {{8, 30}, {-6, -4}, {-14, 62}, {10, 52}};
/* le poste de l'école : trois abris devant la façade, eux de l'autre côté de la rue ; il sert aussi aux missions 03 et 04 */
static const AbriPlan ECOLE_NOUS[] = {{AB_SACS, -41.0f, 31.0f, PI2}, {AB_SACS, -41.4f, 41.0f, PI2 - 0.1f}, {AB_CAISSES, -40.6f, 23.4f, PI2}, {AB_MUNITIONS, -43.6f, 27.4f, PI2}};
static const AbriPlan ECOLE_EUX[] = {{AB_MURET, -16.5f, 23.5f, -PI2}, {AB_TRONC, -16.0f, 47.0f, -PI2 + 0.1f}, {AB_SACS, -26.5f, 46.2f, -PI2}, {AB_CAISSES, -14.5f, 5.5f, -1.9f}};
static const AbriPlan M2_CHEMIN[] = {{AB_TRONC, -18.5f, 54.0f, -1.0f}, {AB_MURET, -33.0f, 24.5f, 0.6f}};
static int m2_vague, m2_en_cours; static float m2_danger;
static void m2_peupler(int e) {
	armer(30, 150, 2); m2_vague = 0; m2_danger = 0; m2_en_cours = 0; ABRIS(ECOLE_NOUS); ABRIS(ECOLE_EUX);
	if (e == 0) {
		ABRIS(M2_CHEMIN); patrick->x = EG_X - 0.5f; patrick->z = 66.5f; patrick->a = PI + 0.5f;   /* ils sortent de l'église */
		static const int mods[6] = {0, 1, 3, 0, 1, 3};
		for (int i = 0; i < 6; i++) { Perso *c = k12_civil(mods[i], EG_X - 0.6f + (i % 2) * 1.2f, 72.6f + (i / 2) * 1.3f, PI, 1); k12_suivre(c, 4 + i); }
		enfants(EG_X, 71, 1);
		static const float p[5][2] = {{-30, 12}, {-20, 26}, {-34, 14}, {-37, 45}, {-24, 48}}; for (int i = 0; i < 5; i++) { Perso *q = k12_m23(p[i][0], p[i][1], i > 2 ? 0.8f : PI2 * 2, 0); if (q) q->k_loin = 20; }
		k12_objectif(R_M2_OBJ1); k12_dire_ensuite(R_M2_C1); k12_dire_ensuite(R_M2_P1); k12_dire_ensuite(R_M2_ENF1);
	} else {
		patrick->x = -43; patrick->z = 30; patrick->a = PI2;
		habitants_refugies(6);
		m2_vague = e - 1; postes_vagues = 3; postes_vague = e;
		k12_objectif(e >= 2 ? R_M2_OBJ3 : R_M2_OBJ2);
	}
}
static void m2_maj(float dt) {
	poste_caisse(dt);
	if (k12_etape == 0) {
		if (zone(-48, 22, 9)) {
			int k = 0; for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_CIVIL && persos[i].etat != E_MORT && persos[i].k_prot) refuge(&persos[i], k++);
			k12_point(1); postes_vagues = 3; postes_vague = 1; k12_objectif(R_M2_OBJ2); k12_dire_ensuite(R_M2_P2);
		}
		return;
	}
	/* trois vagues depuis l'est, de l'autre côté de la rue ; chacune reçoit un renfort avant d'être finie */
	if (m2_en_cours) {
		if (m2_en_cours == 1 && (k12_m23_vivants() <= 4 || k12_tp > 40)) { m2_en_cours = 2; vague_loin(M2_ENTREES + 1, 3, 2 + m2_vague, 5, 26, 0); }
		else if (m2_en_cours == 2 && k12_m23_vivants() == 0) { m2_en_cours = 0; if (m2_vague < 3) { k12_point(1 + m2_vague); annoncer("Ils reculent. Recharge et reprends des munitions.", 3.5f); } else k12_tp = 0; }
	} else if (k12_m23_vivants() == 0) {
		if (m2_vague >= 3) { if (k12_tp > 2.5f) k12_terminer(); }
		else if (k12_tp > (m2_vague == 0 ? 4 : 7)) {
			m2_vague++; postes_vague = m2_vague; vague_loin(M2_ENTREES, 4, 4 + m2_vague, 5, 30, 0); m2_en_cours = 1; k12_tp = 0;
			if (m2_vague == 1) k12_dire_ensuite(R_M2_P3); else k12_dire_ensuite(R_M2_VAGUE);
			if (m2_vague >= 2) k12_objectif(R_M2_OBJ3);
		}
	}
	/* un combattant qui atteint les familles tire sur elles */
	m2_danger -= dt;
	if (m2_danger <= 0) {
		m2_danger = 2.5f;
		Perso *m = m23_proche(REF_X + 3, REF_Z, 13, 0, 0);
		if (m && !m->k_mach) {
			int n = 0; Perso *v[16]; for (int i = 0; i < nb_persos && n < 16; i++) if (persos[i].k_prot && persos[i].etat != E_MORT && habitant_adulte(&persos[i])) v[n++] = &persos[i];
			if (n) { tir_sur_habitants(m, v, n, 40, 1); annoncer(T(R_M2_OBJ3), 2.5f); }
		}
	}
}
