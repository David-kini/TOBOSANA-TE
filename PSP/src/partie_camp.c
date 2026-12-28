/* partie_camp.c (inclus dans kivunda2012.c) : 26/12, demande de dev : la fuite dure, puis la première partie s'arrête au camp assiégé.
   Missions 14 à 18 (numéros internes ; rangs affichés : ORDRE dans main.c). Même moteur que partie2.c.
   14 Les barques de la nuit : la rive, l'embarquement à protéger, la traversée du lac, la plage. Carte passage.
   15 Le ventre de la colline : l'orage, la grotte étroite, la sortie bouchée, la vallée à l'aube. Carte passage.
   16 La piste sous l'orage : les bidons, la conduite, l'arbre en travers, la conduite encore. Carte fuite, route prise à l'envers.
   17 Derrière la clôture : l'entrée au camp, les blessés, la nuit, l'ultimatum. Carte camp_siege.
   18 Les quatre portes : le siège, un chronomètre par porte (mêmes durées à toutes les difficultés), l'armée. Carte camp_siege. */
static void hud_tape(int x, int y, const char *t, float n, int ech, u32 c, int align);
#include "route_passage.h"

/* ================================================================ outils communs */
static void climat_change(const char *nom) { climat_forcer(nom); if (climat) { brume_v = climat_lointain; vue_m = climat->vue; } }
static float eclair_t, eclair_cd, tonnerre_t; static int camp_pierres, camp_arbre, camp_barrieres;
static float camp_arbre_x, camp_arbre_z, camp_arbre_a;
static struct { int actif; float etat, t; } portes[4]; static int portes_hud_on;
static void camp_reset(void) {
	eclair_t = 0; eclair_cd = 6; tonnerre_t = 0; camp_pierres = camp_arbre = camp_barrieres = 0; memset(portes, 0, sizeof portes); portes_hud_on = 0; k12_echec_txt = 0;
	if (camp.mission >= 14 && camp.mission <= 19) climat_change(0);
}
/* ---- pluie et orage */
static void orage_maj(float dt) {
	int pleut = climat && climat->mouille == 2; son_pluie(pleut ? 0.5f : 0); if (!pleut) { eclair_t = tonnerre_t = 0; return; }
	if (eclair_t > 0) eclair_t -= dt;
	if (tonnerre_t > 0 && (tonnerre_t -= dt) <= 0) son_jouer(SON_BOUM, 0.22f + alea() * 0.2f, (alea() - 0.5f) * 1.6f);
	if ((eclair_cd -= dt) <= 0) { eclair_cd = 8 + alea() * 13; eclair_t = 0.34f; tonnerre_t = 0.8f + alea() * 1.8f; }
}
static void pluie_dessiner(float ex, float ey, float ez, float dx, float dz) {   /* traits qui tombent dans une boîte de 16 m autour de l'œil ; mélange activé par l'appelant */
	if (!climat || climat->mouille != 2) return;
	enum { NG = 150 }; static const float B = 16, H = 9; SommetC *v = sceGuGetMemory(2 * NG * sizeof(SommetC)); int n = 0; float t = temps_scene;
	u32 c0 = eclair_t > 0 ? 0x90f8f0e8 : 0x58d0c4b8, c1 = c0 & 0x00ffffff;
	for (int i = 0; i < NG; i++) {
		float gx = i * 7.31f, gz = i * 11.77f, gy = i * 3.17f - t * (15 + i % 5), x = gx - ex, z = gz - ez, y = gy - ey;
		x -= floorf(x / B) * B; z -= floorf(z / B) * B; y -= floorf(y / H) * H; x += ex - B / 2; z += ez - B / 2; y += ey - H * 0.55f;
		float qx = x - ex, qz = z - ez; if (qx * dx + qz * dz < 0.7f) continue;
		v[n++] = (SommetC){c1, x + 0.05f, y + 0.62f, z}; v[n++] = (SommetC){c0, x, y, z};
	}
	sceGuDisable(GU_TEXTURE_2D); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0);
	sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); sceGumUpdateMatrix();
	if (n) sceGuDrawArray(GU_LINES, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D, n, 0, v);
	if (eclair_t > 0) {   /* l'éclair : deux battements qui blanchissent l'image */
		float a = eclair_t > 0.22f ? 0.34f : eclair_t > 0.16f ? 0.06f : 0.24f * eclair_t / 0.16f; SommetC *q = sceGuGetMemory(2 * sizeof(SommetC)); u32 c = (u32)(a * 255) << 24 | 0xfff0e4;
		q[0] = (SommetC){c, 0, 0, 0}; q[1] = (SommetC){c, 480, 272, 0}; sceGuDisable(GU_DEPTH_TEST); sceGuDrawArray(GU_SPRITES, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_2D, 2, 0, q); sceGuEnable(GU_DEPTH_TEST);
	}
}
/* ---- chapitres (écran de mission) */
static void chapitre_titre(int m, float t) {
	static const signed char CH[19] = {0, 1, 1, 1, 1, 2, 2, 2, 3, 0, 0, 0, 0, 0, 2, 2, 2, 3, 3}, ETAPE[19] = {0, 1, 2, 3, 4, 1, 2, 3, 1, 0, 0, 0, 0, 0, 4, 5, 6, 2, 3}, SUR[4] = {0, 4, 6, 3};
	static const char *const NOM[2][4] = {{0, "CHAPITRE 1 : KIVUNDA RÉSISTE", "CHAPITRE 2 : LA FUITE", "CHAPITRE 3 : L'ESPOIR EST NÉ"}, {0, "CHAPITRE 1 : KIVUNDA ETELEMI", "CHAPITRE 2 : KOKIMA", "CHAPITRE 3 : ELIKYA EBOTAMI"}};
	if (m == 19) { hud_tape(40, 44, langue ? "EBANDELI : BITUMBA YA GOMA" : "PROLOGUE : LA BATAILLE DE GOMA", t * 30, 1, 0xff9ab4c4, 0); return; }
	int c = m >= 1 && m <= 18 ? CH[m] : 0; if (!c) return; char b[72]; sprintf(b, "%s   %d / %d", NOM[langue ? 1 : 0][c], ETAPE[m], SUR[c]); hud_tape(40, 44, b, t * 30, 1, 0xff9ab4c4, 0);
}
/* ---- le groupe : sept enfants, Makwala et Joel */
static void groupe_suivre(void) {   /* tout le monde revient derrière Patrick, les deux soldats d'abord */
	for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->etat == E_MORT || q->x > 4000 || q == patrick) continue;
		if (q->k_nom == N_MAKWALA || q->k_nom == N_JOEL) { q->etat = E_ALERTE; q->k_mont = 0; q->k_suit = q->k_nom == N_MAKWALA ? 1 : 2; }
		else if (q->k_pote) { q->k_mont = 0; k12_suivre(q, pote_rang(q) + 1); } else if (q->k_nom >= N_MERVEILLE && q->k_nom <= N_GRACE) { q->k_mont = 0; k12_suivre(q, 2 + q->k_nom); } }
	fil_reset(); fil_maj();
}
static void groupe_creer(void) { enfants(patrick->x, patrick->z, 1); p2_soldat(N_MAKWALA, patrick->x - 1.4f, patrick->z - 1.2f, 1); p2_soldat(N_JOEL, patrick->x + 1.4f, patrick->z - 1.4f, 2); }
static int groupe_enfant(const Perso *q) { return q->type == T_CIVIL && q->x < 4000 && q->etat != E_MORT && (q->k_pote || (q->k_nom >= N_MERVEILLE && q->k_nom <= N_GRACE)); }
static void groupe_poser(float x, float z, float vx, float vz) {   /* cinématique : les enfants en deux rangs autour de (x, z), tournés vers (vx, vz) */
	float a = angle_vers(vx - x, vz - z), c = cosf(a), s = sinf(a); int k = 0;
	for (int i = 0; i < nb_persos; i++) if (groupe_enfant(&persos[i])) { float lx = ((k % 4) - 1.5f) * 0.85f, lz = -(k / 4) * 0.95f; p2_poser(&persos[i], x + lx * c + lz * s, z - lx * s + lz * c, vx, vz); k++; }
}
static void groupe_abriter(float x, float z, float cap) { int k = 0; for (int i = 0; i < nb_persos; i++) if (groupe_enfant(&persos[i])) { p2_abriter(&persos[i], x + (k % 4 - 1.5f) * 0.9f, z + (k / 4) * 1.1f, cap); persos[i].k_mont = 0; k++; } }
static void m23_partis(float d) { for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->type == T_M23 && q->etat != E_MORT && dist_p(q) > d) k12_retirer(q); } }
/* un combattant posé (île, barque) tire sur Patrick : la cinématique et les vagues ne s'en servent pas */
static void camp_tirer(Perso *q, float dt, float portee, float chance) {
	if (!q || q->type != T_M23 || q->etat == E_MORT || q->x > 4000 || cine_actif || (q->tir_cd -= dt) > 0) return;
	float dx = patrick->x - q->x, dz = patrick->z - q->z, d = sqrtf(dx * dx + dz * dz), bx, by, bz, ex, ey, ez; if (d > portee) { q->tir_cd = 0.5f; return; }
	if (q->rafale <= 0) q->rafale = 2 + rand() % 3; q->rafale--; q->tir_cd = q->rafale > 0 ? 0.14f : (1.7f + alea() * 2.0f) * DIF->attente;
	if (q->k_mont) q->k_ma = angle_vers(dx, dz) - engins[q->k_mont - 1].a; else q->a = angle_vers(dx, dz);
	bouche(q, &bx, &by, &bz);
	if (alea() < chance * DIF->precision) { blesser(patrick, 6 + rand() % 4, q->x, q->z); dernier_coup = 0; flash_rouge = 0.35f; ex = patrick->x; ey = patrick->y + 1.0f; ez = patrick->z; son_jouer(SON_TOUCHE, 0.7f, 0); }
	else { ex = patrick->x + (alea() - 0.5f) * 4; ez = patrick->z + (alea() - 0.5f) * 4; ey = patrick->y + alea() * 1.8f; }
	ajouter_trace(bx, by, bz, ex, ey, ez, 0xa040a0ff); k12_trace_son(q->x, q->z, 1);
}
static int hors_du_camp(float x, float z) { return (camp.mission == 17 || camp.mission == 18) && (fabsf(x) > 48 || z > 34 || z < -38 || (fabsf(x) < 7 && z > 8)); }

/* ================================================================ mission 14 : les barques de la nuit */
#define M14_BX (-124.0f)
#define M14_BZ 19.0f
#define M14_TENIR 50.0f
static Engin *m14_b[2], *m14_ch[4]; static int m14_nch, m14_iles; static float m14_L;
static void m14_lac(void) {   /* la nappe d'eau, le trajet des barques, et deux trajets parallèles pour les poursuivants */
	static float p[N_BARQUES + 2][2], q[N_BARQUES + 2][2]; int n = N_BARQUES; memcpy(p, BARQUES, sizeof BARQUES); p[n][0] = 107; p[n++][1] = 25.5f; p[n][0] = 106; p[n++][1] = 21.5f;
	k12_lac = 1; lac_z0 = 8; lac_clair = 0.42f; chemin_def(0, n, p); m14_L = chemin_long(0);
	for (int c = 0; c < 2; c++) {
		for (int i = 0; i < n; i++) { int a = i > 2 ? i - 3 : 0, b = i + 3 < n ? i + 3 : n - 1; float dx = p[b][0] - p[a][0], dz = p[b][1] - p[a][1], l = sqrtf(dx * dx + dz * dz) + 0.01f, e = c ? 9.5f : -9.5f; q[i][0] = p[i][0] + dz / l * e; q[i][1] = p[i][1] - dx / l * e; }
		chemin_def(1 + c, n, q);
	}
}
static Engin *m14_barque(float s) { Engin *e = k12_engin(EN_BARQUE, 0, 0, 0); if (!e) return 0; e->s = s; chemin_pos(0, s, &e->x, &e->z, &e->a); e->y = LAC_Y - 0.22f; return e; }
static void m14_embarquer(void) {   /* les sept enfants et Makwala dans la première barque */
	static const float P[7][2] = {{-0.38f, 0.9f}, {0.38f, 0.7f}, {-0.36f, 0.1f}, {0.38f, -0.1f}, {-0.36f, -0.7f}, {0.36f, -0.9f}, {0, 1.6f}}; int k = 0; Engin *b = m14_b[0]; if (!b) return;
	for (int i = 0; i < nb_persos; i++) if (groupe_enfant(&persos[i]) && k < 7) { Perso *q = &persos[i]; q->k_suit = 0; monter(q, b, P[k][0], P[k][1]); q->k_ma = (k & 1) ? 0.3f : -0.3f; q->k_sfin = c_peur(q); k++; }
	Perso *m = k12_nomme(N_MAKWALA); if (m) { m->k_suit = 0; monter(m, b, 0, 2.3f); m->k_ma = 0; m->k_sfin = cs_fardc.arme; }
}
static const Plan M14_A[] = {{R_M14_A1, 4.6f, p2_plan}, {R_M14_A2, 3.8f, p2_plan}, {R_M14_A3, 3.8f, p2_plan}, {R_M14_A4, 2.4f, p2_plan}, {R_M14_A5, 3.2f, p2_plan}};
static const P2Cam M14_A_CAM[] = {P2_TRAV(1, {2, 5.5f, -10, -14, 0.5f, 20}, {-3, 3.4f, -8, -16, 0.5f, 18}), P2_DUO(N_JOEL, N_MAKWALA), P2_DUO(N_MAKWALA, 0), P2_DUO(N_GRACE, 0), P2_DUO(0, N_GRACE)};
static void m14_a_fin(void) { groupe_suivre(); p2_obj(R_M14_OBJ1, M14_BX, 15, 8); k12_dire_ensuite(R_M14_V1); }
static const Plan M14_B[] = {{R_M14_B1, 3.6f, p2_plan}, {R_M14_B2, 2.8f, p2_plan}, {R_M14_B3, 1.8f, p2_plan}, {R_M14_B4, 3.2f, p2_plan}, {-1, 2.4f, p2_plan}};
static const P2Cam M14_B_CAM[] = {P2_DUO(N_PECHEUR, 0), P2_DUO(0, N_MAKWALA), P2_DUO(N_MERVEILLE, 0), P2_DUO(0, N_MERVEILLE), P2_TRAV(0, {-119, 2.6f, 12, -128, 0, 28}, {-120.5f, 2.2f, 14, -128, 0, 28})};
static const float M14_EST[3][2] = {{-84, 1}, {-86, -8}, {-82, 9}};
static void m14_tenir(void) {   /* étape 1 : ils embarquent, Patrick tient la plage */
	m14_embarquer(); k12_minuteur = M14_TENIR; p2_ph(0); p2_obj(R_M14_OBJ2, -118, 12, 16); k12_dire_ensuite(R_M14_V2); vague_loin(M14_EST, 3, 4, 5, 26, 0); p2_tenir(N_JOEL, -119, 6, PI2);
	Perso *f = k12_nomme(N_PECHEUR); if (f) { scr_aller(f, -126.4f, 24.0f, 2.2f); } fil_reset(); fil_maj();
}
static void m14_b_fin(void) { k12_point(1); m14_tenir(); }
static void m14_ile(float x, float z, int n) { for (int i = 0; i < n; i++) { float a = angle_vers(patrick->x - x, patrick->z - z) + (i - (n - 1) * 0.5f) * 0.7f; Perso *q = k12_m23(x + sinf(a) * 3.6f, z + cosf(a) * 3.6f, a, 0); if (q) { scr_tenir(q, cs_m23.tir); q->tir_cd = 1.5f + i * 0.7f; } } }
static void m14_chaloupe(int chemin, float s) {   /* une barque du M23 : un rameur, deux tireurs */
	if (m14_nch >= 4) return; Engin *e = k12_engin(EN_BARQUE, 0, 0, 0); if (!e) return; e->chemin = chemin; e->s = s < 0 ? 0 : s; e->v = 4; chemin_pos(chemin, e->s, &e->x, &e->z, &e->a); m14_ch[m14_nch++] = e;
	static const float P[3][2] = {{0, 1.7f}, {0.2f, 0.4f}, {0, -1.6f}}; for (int i = 0; i < 3; i++) { Perso *q = k12_m23(e->x, e->z, e->a, 0); if (q) { monter(q, e, P[i][0], P[i][1]); q->k_ma = 0; q->k_sfin = i == 2 ? cs_m23.arme : cs_m23.tir; q->tir_cd = 2.5f + i; } }
}
static void m14_traversee(void) {   /* étape 2 : Patrick, Joel et le deuxième rameur dans la barque de derrière */
	k12_minuteur = -1; m23_partis(-1); m14_embarquer(); Engin *a = m14_b[0], *b = m14_b[1]; if (!a || !b) return; a->chemin = b->chemin = 0; a->s = 15; b->s = 3; a->v = b->v = 1.0f;
	Perso *f = k12_nomme(N_PECHEUR); if (f) { monter(f, a, 0, -2.2f); f->k_ma = 0; f->k_sfin = c_att(f); }
	Perso *r = k12_civil(0, b->x, b->z, 0, 0); if (r) { r->k_invuln = 1; monter(r, b, 0, -2.2f); r->k_ma = 0; r->k_sfin = c_att(r); }
	Perso *j = k12_nomme(N_JOEL); if (j) { j->k_suit = 0; monter(j, b, 0.1f, 1.7f); j->k_ma = 0; j->k_sfin = cs_fardc.tir; }
#ifdef TEST_S14   /* essais : reprendre la traversée plus loin */
	a->s = TEST_S14 + 12; b->s = TEST_S14;
#endif
	m14_nch = m14_iles = 0; rail_lz = -0.2f; k12_rail = engin_num(b) + 1; maj_rail(); patrick->a = b->a + PI; if (reserve < 180) reserve = 180; p2_ph(0); p2_obj(R_M14_OBJ4, 0, 0, 0);
	static const float g[3][2] = {{-117, 15}, {-113, 17}, {-121, 14}}; for (int i = 0; i < 3; i++) { Perso *q = k12_m23(g[i][0], g[i][1], 0, 0); if (q) { scr_tenir(q, cs_m23.tir); q->tir_cd = 1 + i * 0.6f; } }
}
static const Plan M14_C[] = {{-1, 2.6f, p2_plan}, {R_M14_C1, 3.0f, p2_plan}, {R_M14_C2, 2.8f, p2_plan}, {R_M14_C3, 3.0f, p2_plan}, {R_M14_C4, 3.6f, p2_plan}, {-1, 2.8f, p2_plan}};
static const P2Cam M14_C_CAM[] = {P2_TRAV(0, {112, 4.2f, 6, 104, 0.5f, 22}, {108, 2.6f, 5, 102, 0.8f, 16}), P2_DUO(N_MAKWALA, N_JOEL), P2_DUO(N_JOEL, N_MAKWALA), P2_DUO(N_JUNIOR, 0), P2_DUO(N_MAKWALA, 0), P2_TRAV(2, {72, 2.2f, 2, 60, 2.2f, -20}, {68, 2.0f, -3, 60, 2.0f, -22})};
static void m14_plage(void) {   /* étape 3 : la plage d'en face, l'orage éclate */
	climat_change("orage"); eclair_cd = 1.5f; k12_rail = 0; p2_ph(0); p2_obj(R_M14_OBJ5, 98, 8, 14); m14_nch = 0;
	static const float e[3][2] = {{70, 4}, {74, -8}, {66, 10}}; vague_loin(e, 3, 5, 5, 24, 0);
}
static void m14_peupler(int e) {
	armer(30, 180, 3); p2_nc = 0; p2_ph(0); m14_lac(); m14_nch = m14_iles = 0; memset(m14_ch, 0, sizeof m14_ch); m14_b[0] = m14_barque(9); m14_b[1] = m14_barque(1.5f);
	if (e == 0) { patrick->x = -4; patrick->z = -3; patrick->a = -PI2; } else if (e < 3) { patrick->x = -120; patrick->z = 13; patrick->a = PI2; } else { patrick->x = 105; patrick->z = 15; patrick->a = -PI2; }
	groupe_creer();
	if (e < 3) { Perso *f = k12_civil(0, -126, 21.5f, 2.6f, 0); if (f) { f->k_nom = N_PECHEUR; f->k_invuln = 1; scr_tenir(f, c_att(f)); } }
	static const AbriPlan rive[] = {{AB_TRONC, -113, 8, PI2}, {AB_CAISSES, -114.5f, 15.5f, PI2 - 0.2f}, {AB_MUNITIONS, -120.5f, 15, PI2}, {AB_TRONC, -94, 3, -PI2}, {AB_TRONC, -92, -7, -PI2 + 0.2f}}, plage[] = {{AB_TRONC, 97, 11, -PI2}, {AB_TRONC, 97.5f, 2, -PI2 - 0.2f}, {AB_MUNITIONS, 103, 13, 0}, {AB_TRONC, 78, 5, PI2}, {AB_TRONC, 80, -6, PI2 + 0.2f}};
	if (e < 3) ABRIS(rive); else ABRIS(plage);
	if (e == 0) {
		static const float g[7][3] = {{-34, 3, 1.2f}, {-38, -4, 1.8f}, {-63, 1, 0}, {-67, -6, -1.6f}, {-70, 6, 1.6f}, {-96, 4, 1.4f}, {-99, -4, 1.7f}};
		for (int i = 0; i < 7; i++) { Perso *q = k12_m23(g[i][0], g[i][1], g[i][2], 0); if (i == 3) a_la_machette(q); }
		p2_obj(R_M14_OBJ1, M14_BX, 15, 8);
	} else if (e == 1) m14_tenir(); else if (e == 2) m14_traversee();
	else { groupe_abriter(107, 14, -PI2); for (int i = 0; i < 2; i++) if (m14_b[i]) { m14_b[i]->chemin = 0; m14_b[i]->s = m14_L - i * 7; } p2_tenir(N_MAKWALA, 101, 4, -PI2); p2_tenir(N_JOEL, 100, 13, -PI2); m14_plage(); }
}
static void m14_auto(float dt) {   /* essais : abat un tireur toutes les 1,6 s */
#ifdef TEST_AUTO
	static float cd; if ((cd -= dt) > 0) return; cd = 1.6f; Perso *b = 0; for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->type == T_M23 && q->etat != E_MORT && dist_p(q) < 42 && (!b || dist_p(q) < dist_p(b))) b = q; }
	if (b) { patrick->a = angle_vers(b->x - patrick->x, b->z - patrick->z); ajouter_trace(patrick->x, patrick->y + 1.4f, patrick->z, b->x, b->y + 1, b->z, 0xa0a0e0ff); blesser(b, 999, patrick->x, patrick->z); son_jouer(SON_TIR, 0.6f, 0); }
#endif
}
static void m14_maj(float dt) {
	if (cine_actif) return;
	p2_tph += dt; if (!k12_rail) poste_caisse(dt);
	if (k12_etape == 0) {
		if (p2_phase == 0) { p2_ph(1); p2_poser(patrick, -4, -3, -6, -2); p2_poser(k12_nomme(N_MAKWALA), -6.2f, -1.6f, -4, -3); p2_poser(k12_nomme(N_JOEL), -5.4f, -4.6f, -6, -2); groupe_poser(-1.6f, -4.4f, -5, -3); p2_poser(k12_nomme(N_GRACE), -2.4f, -2.0f, -4, -3); P2_CINE(M14_A, m14_a_fin); return; }
		if (p2_phase == 1 && zone(M14_BX, 15, 9)) {
			p2_ph(2); m23_partis(-1); p2_poser(patrick, -122.4f, 17.6f, -124, 20); p2_poser(k12_nomme(N_PECHEUR), -124.2f, 20.2f, -122.4f, 17.6f); p2_poser(k12_nomme(N_MAKWALA), -121.0f, 19.8f, -122.4f, 17.6f); p2_poser(k12_nomme(N_JOEL), -118.6f, 16.0f, -110, 14); groupe_poser(-119.6f, 13.6f, -124, 22); p2_poser(k12_nomme(N_MERVEILLE), -123.9f, 15.8f, -122.4f, 17.6f);
			P2_CINE(M14_B, m14_b_fin);
		}
		return;
	}
	if (k12_etape == 1) {
		if (k12_minuteur > 0) {
			k12_minuteur -= dt; if (k12_minuteur < 0.05f) k12_minuteur = -1;
			if (p2_phase < 3 && p2_tph > 12 && k12_m23_vivants() < 8) { int v = p2_phase; p2_ph(v + 1); vague_loin(M14_EST, 3, 3 + v / 2, 5, 24, 0); }
			if (k12_minuteur < 0) { p2_ph(9); k12_dire(R_M14_V3); p2_obj(R_M14_OBJ3, -127.0f, 22.5f, 3); }
			return;
		}
		if (zone(-127.0f, 22.5f, 3.6f)) { k12_point(2); m14_traversee(); }
		return;
	}
	if (k12_etape == 2) {
		Engin *a = m14_b[0], *b = m14_b[1]; if (!a || !b) return;
		float v = p2_phase >= 4 ? 2.3f : 3.1f; b->v += (v - b->v) * dt * 0.5f; a->v += (b->v + (b->s + 13 - a->s) * 0.2f - a->v) * dt; b->roul += p2_phase >= 4 ? 0.05f : 0;
		static const struct { float s, x, z; int n; } I[4] = {{52, -64, 70, 3}, {122, -20, 122, 2}, {176, 28, 94, 3}, {236, 88, 66, 3}};
		if (m14_iles < 4 && b->s > I[m14_iles].s) { m14_ile(I[m14_iles].x, I[m14_iles].z, I[m14_iles].n); if (m14_iles == 0) k12_dire_ensuite(R_M14_V4); m14_iles++; }
		static const float C[4] = {92, 148, 205, 222}; if (m14_nch < 4 && b->s > C[m14_nch]) { if (m14_nch == 0) k12_dire_ensuite(R_M14_V5); m14_chaloupe(1 + (m14_nch & 1), b->s - 34); }
		for (int i = 0; i < m14_nch; i++) {   /* elles remontent à notre hauteur ; sans équipage, elles dérivent */
			Engin *e = m14_ch[i]; if (!e || !e->actif) continue; int n = engin_num(e) + 1, viv = 0; for (int k = 0; k < nb_persos; k++) { Perso *q = &persos[k]; if (q->k_mont == n && q->type == T_M23 && q->etat != E_MORT) viv++; }
			float but = viv ? b->v + (b->s - 5 - (i & 1) * 4 - e->s) * 0.25f : 0; if (but > 6) but = 6; if (but < 0) but = 0; e->v += (but - e->v) * dt * (viv ? 0.8f : 0.5f);
			if (!viv && e->s < b->s - 60) { for (int k = 0; k < nb_persos; k++) if (persos[k].k_mont == n) { persos[k].k_mont = 0; k12_retirer(&persos[k]); } e->actif = 0; }
		}
		for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->type != T_M23 || q->etat == E_MORT || q->x > 4000) continue; if (!q->k_mont && dist_p(q) > 80) { k12_retirer(q); continue; } camp_tirer(q, dt, 46, q->k_mont ? 0.10f : 0.08f); }
		if (p2_phase == 0 && b->s > 255) { p2_ph(4); k12_dire(R_M14_V6); son_jouer(SON_IMPACT, 1, 0); secousse = 0.5f; }
		if (p2_phase == 4 && b->s > 318) { p2_ph(5); k12_dire(R_M14_V7); }
		if (a->s > m14_L - 0.5f) a->v = 0;
		if (b->s > m14_L - 9) {
			k12_rail = 0; m23_partis(-1); for (int i = 0; i < m14_nch; i++) if (m14_ch[i]) m14_ch[i]->actif = 0; monde_boites_reset();
			static const AbriPlan plage[] = {{AB_TRONC, 97, 11, -PI2}, {AB_TRONC, 97.5f, 2, -PI2 - 0.2f}, {AB_MUNITIONS, 103, 13, 0}, {AB_TRONC, 78, 5, PI2}, {AB_TRONC, 80, -6, PI2 + 0.2f}}; ABRIS(plage);
			m8_poser(patrick, 104, 15.5f, -PI2); m8_poser(k12_nomme(N_MAKWALA), 102, 11, -PI2); m8_poser(k12_nomme(N_JOEL), 101.5f, 15, -PI2); int k = 0; for (int i = 0; i < nb_persos; i++) if (groupe_enfant(&persos[i])) { m8_poser(&persos[i], 107 + (k % 4) * 0.9f, 15 + (k / 4), -PI2); k++; }
			groupe_abriter(107, 14, -PI2); p2_tenir(N_MAKWALA, 101, 4, -PI2); p2_tenir(N_JOEL, 100, 13, -PI2); fil_reset(); fil_maj(); k12_point(3); m14_plage();
		}
		return;
	}
	if (k12_etape != 3) return;
	if (p2_phase == 0 && (p2_tph > 16 || k12_m23_vivants() <= 2)) { p2_ph(1); static const float e[3][2] = {{66, 2}, {72, -10}, {60, 8}}; vague_loin(e, 3, 5, 5, 22, 0); }
	if (p2_phase == 1 && p2_tph > 4 && (k12_m23_vivants() == 0 || p2_tph > 90)) {
		p2_ph(2); k12_etape = 4; m23_partis(-1); p2_poser(patrick, 100, 9, 98, 8); p2_poser(k12_nomme(N_MAKWALA), 97.8f, 8.2f, 100, 9); p2_poser(k12_nomme(N_JOEL), 99.4f, 5.6f, 97.8f, 8.2f); groupe_poser(103.4f, 9.6f, 99, 8); p2_poser(k12_nomme(N_JUNIOR), 101.6f, 7.4f, 100, 9); P2_CINE(M14_C, k12_terminer);
	}
}

/* ================================================================ mission 15 : le ventre de la colline */
#define M15_BOUCHON 140   /* point de la grotte où les pierres ferment le passage */
#define M15_CREUSER 75.0f
static int m15_k, m15_groupe; static float m15_sonne;
static void grot(int k, float lat, float *x, float *z) { if (k < 1) k = 1; if (k > N_GROTTE - 2) k = N_GROTTE - 2; float dx = GROTTE[k + 1][0] - GROTTE[k - 1][0], dz = GROTTE[k + 1][1] - GROTTE[k - 1][1], l = sqrtf(dx * dx + dz * dz) + 1e-3f; *x = GROTTE[k][0] + dz / l * lat; *z = GROTTE[k][1] - dx / l * lat; }
static float grot_cap(int k) { if (k > N_GROTTE - 2) k = N_GROTTE - 2; return angle_vers(GROTTE[k + 1][0] - GROTTE[k][0], GROTTE[k + 1][1] - GROTTE[k][1]); }
static int grot_pres(float x, float z) { int b = 0; float bd = 1e9f; for (int i = 0; i < N_GROTTE; i++) { float dx = GROTTE[i][0] - x, dz = GROTTE[i][1] - z, d = dx * dx + dz * dz; if (d < bd) { bd = d; b = i; } } return b; }
#ifndef PORTABLE
/* 28/12 : vue par-dessus l'épaule : l'objectif reste dans le tube. Largeur et voûte : les formules de outils/plan_passage.py (demi_largeur) et decor_passage.py (profil), au plus étroit de leurs irrégularités */
static float grot_doux(float t, float a, float b) { t = (t - a) / (b - a); t = t < 0 ? 0 : t > 1 ? 1 : t; return t * t * (3 - 2 * t); }
static float grot_large(float k, float x, float z) {
	static const float S[2][3] = {{30, -50, 5.2f}, {-64, -72, 5.6f}}; float w = 2 + .32f * sinf(k * .37f) + .18f * sinf(k * .91f + 1), b = fminf(k, N_GROTTE - 1 - k);
	for (int i = 0; i < 2; i++) w += (S[i][2] - 2) * (1 - grot_doux(hypotf(x - S[i][0], z - S[i][1]), 2, 11)); return w + .7f * (1 - grot_doux(b, 0, 5));
}
static void grotte_camera(float *x, float *y, float *z) {
	int k = grot_pres(patrick->x, patrick->z); if (k <= 1 || k >= N_GROTTE - 2 || hypotf(GROTTE[k][0] - patrick->x, GROTTE[k][1] - patrick->z) > grot_large(k, patrick->x, patrick->z) + .5f) return;      /* il est dehors */
	float m = 1e9f, cx = 0, cz = 0, nx = 0, nz = 0, q = 0; int i0 = k > 5 ? k - 5 : 0, i1 = k < N_GROTTE - 6 ? k + 5 : N_GROTTE - 1;
	for (int i = i0; i < i1; i++) {      /* le point de l'axe le plus proche de l'objectif */
		float ax = GROTTE[i][0], az = GROTTE[i][1], dx = GROTTE[i + 1][0] - ax, dz = GROTTE[i + 1][1] - az, l = dx * dx + dz * dz, t = ((*x - ax) * dx + (*z - az) * dz) / l; t = t < 0 ? 0 : t > 1 ? 1 : t; float px = ax + dx * t, pz = az + dz * t, e = hypotf(*x - px, *z - pz);
		if (e < m) { m = e; cx = px; cz = pz; q = i + t; if (e > 1e-3f) { nx = (*x - px) / e; nz = (*z - pz) / e; } }
	}
	float w = grot_large(q, cx, cz), h = (2.75f + .45f * sinf(q * .53f) + .30f * (w - 2)) * .94f, y0 = monde_sol(cx, cz), hc = *y - y0; if (hc > h * .84f) { hc = h * .84f; *y = y0 + hc; }
	float c = hc < .70f * h ? .95f : .95f - (hc - .70f * h) / (.25f * h) * .37f, large = w * c - .28f; if (large < .3f) large = .3f; if (m > large) { *x = cx + nx * large; *z = cz + nz * large; }
}
#endif
static void grot_m23(int k, int n, int machettes, int alerte) { for (int i = 0; i < n; i++) { float x, z; grot(k + (i / 2) * 2, (i & 1 ? 0.8f : -0.8f) * (n > 1), &x, &z); Perso *q = k12_m23(x, z, grot_cap(k) + PI, alerte); if (!q) continue; if (i < machettes) { a_la_machette(q); q->pv = DIF->pv * 7 / 10; } else q->k_loin = 9; } }
static void m15_pierres(int oui) { monde_boites_reset(); camp_pierres = oui; if (oui) { float x, z; grot(M15_BOUCHON, 0, &x, &z); monde_boite_ajouter(x, z, 3.0f, 0.9f, grot_cap(M15_BOUCHON), 3.2f); } static const AbriPlan s1[] = {{AB_CAISSES, 32.5f, -51.5f, 0.6f}, {AB_SACS, -61.5f, -71.0f, PI2}, {AB_CAISSES, -65.5f, -74.5f, PI2}, {AB_MUNITIONS, 29.5f, -47.2f, 0}}; ABRIS(s1); }
static const Plan M15_A[] = {{R_M15_A1, 4.2f, p2_plan}, {R_M15_A2, 2.8f, p2_plan}, {R_M15_A3, 3.0f, p2_plan}};
static const P2Cam M15_A_CAM[] = {P2_TRAV(1, {112, 3.0f, 9, 100, 1.2f, 10}, {109, 2.2f, 7, 99, 1.2f, 9}), P2_DUO(N_JUNIOR, 0), P2_DUO(0, N_JUNIOR)};
static void m15_a_fin(void) { groupe_suivre(); p2_obj(R_M15_OBJ1, 60, -19.5f, 3); static const float e[3][2] = {{132, 6}, {128, 12}, {134, -2}}; vague_loin(e, 3, 4, 5, 18, 0); }
static void m15_grotte(void) { climat_change("grotte"); m15_groupe = 0; m15_k = 0; float x, z; grot(M15_BOUCHON - 6, 0, &x, &z); p2_obj(R_M15_OBJ2, x, z, 3); }
static const Plan M15_B[] = {{R_M15_B1, 2.8f, p2_plan}, {R_M15_B2, 3.2f, p2_plan}, {R_M15_B3, 3.2f, p2_plan}};
static const P2Cam M15_B_CAM[] = {P2_DUO(N_JOEL, N_MAKWALA), P2_DUO(N_MAKWALA, N_JOEL), P2_DUO(0, N_MAKWALA)};
static void m15_creuser(void) {   /* étape 2 : Joel et Makwala dégagent la sortie, Patrick tient le couloir */
	float x, z; for (int i = 0; i < 2; i++) { grot(M15_BOUCHON - 2, i ? 0.8f : -0.8f, &x, &z); Perso *q = k12_nomme(i ? N_JOEL : N_MAKWALA); if (q) { m8_poser(q, x, z, grot_cap(M15_BOUCHON)); scr_tenir(q, cs_fardc.touche); q->k_suit = 0; } }
	int k = 0; for (int i = 0; i < nb_persos; i++) if (groupe_enfant(&persos[i])) { grot(M15_BOUCHON - 4 - k / 2, k & 1 ? 1.1f : -1.1f, &x, &z); m8_poser(&persos[i], x, z, 0); p2_abriter(&persos[i], x, z, grot_cap(M15_BOUCHON - 4)); k++; }
	k12_minuteur = M15_CREUSER; p2_ph(0); p2_tph = 8; m15_sonne = 0; grot(M15_BOUCHON - 16, 0, &x, &z); p2_obj(R_M15_OBJ3, x, z, 9); fil_reset(); fil_maj();
}
static void m15_b_fin(void) { k12_point(2); m15_creuser(); }
static void m15_vallee(void) { climat_change("aube"); m15_pierres(0); static const float g[6][2] = {{-141, -92}, {-146, -88}, {-141, -74}, {-146, -72}, {-137, -58}, {-142, -54}}; for (int i = 0; i < 6; i++) { Perso *q = k12_m23(g[i][0], g[i][1], PI, 0); if (i == 2) a_la_machette(q); } p2_ph(0); p2_obj(R_M15_OBJ4, -141, -49, 5); }
static const Plan M15_C[] = {{R_M15_C1, 3.0f, p2_plan}, {R_M15_C2, 2.4f, p2_plan}, {R_M15_C3, 4.0f, p2_plan}, {-1, 2.6f, p2_plan}};
static const P2Cam M15_C_CAM[] = {P2_DUO(N_GRACE, 0), P2_DUO(0, N_GRACE), P2_DUO(N_MAKWALA, 0), P2_TRAV(2, {-136, 2.4f, -44, -142, 1.0f, -51}, {-134, 6.5f, -40, -142, 1.0f, -53})};
static void m15_peupler(int e) {
	armer(30, 180, 2); p2_nc = 0; p2_ph(0); k12_lac = 1; lac_z0 = 8; lac_clair = 0.42f; m15_groupe = 0; float x, z;
	if (e == 0) { patrick->x = 100; patrick->z = 9; patrick->a = -PI2; } else { int k = e == 1 ? 4 : e == 2 ? M15_BOUCHON - 14 : N_GROTTE - 8; grot(k, 0, &x, &z); patrick->x = x; patrick->z = z; patrick->a = grot_cap(k) + (e == 2 ? PI : 0); }
	groupe_creer(); if (e) for (int i = 0, k = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q == patrick || q->x > 4000) continue; grot((e == 1 ? 3 : e == 2 ? M15_BOUCHON - 8 : N_GROTTE - 12) - k / 2, k & 1 ? 0.8f : -0.8f, &x, &z); m8_poser(q, x, z, patrick->a); k++; }
	m15_pierres(e < 3);
	if (e == 0) { static const float g[4][2] = {{68, -6}, {55, -8}, {62, -13}, {72, 4}}; for (int i = 0; i < 4; i++) { Perso *q = k12_m23(g[i][0], g[i][1], PI2, 0); if (i == 1) a_la_machette(q); } p2_obj(R_M15_OBJ1, 60, -19.5f, 3); }
	else if (e == 1) m15_grotte(); else if (e == 2) { climat_change("grotte"); m15_creuser(); } else m15_vallee();
}
static void m15_maj(float dt) {
	if (cine_actif) return;
	p2_tph += dt; poste_caisse(dt); m15_k = grot_pres(patrick->x, patrick->z);
	if (k12_etape == 0) {
		if (p2_phase == 0) { p2_ph(1); p2_poser(patrick, 100, 9, 98, 8); p2_poser(k12_nomme(N_MAKWALA), 97.8f, 7.4f, 104, 9); p2_poser(k12_nomme(N_JOEL), 101.4f, 6.2f, 120, 8); groupe_poser(103.0f, 10.6f, 99, 8); p2_poser(k12_nomme(N_JUNIOR), 98.4f, 10.8f, 100, 9); P2_CINE(M15_A, m15_a_fin); return; }
		if (zone(60, -20.5f, 4)) { m23_partis(25); k12_point(1); m15_grotte(); }
		return;
	}
	if (k12_etape == 1) {
		{ int k = m15_k + 9; float x, z; if (k > M15_BOUCHON - 6) k = M15_BOUCHON - 6; grot(k, 0, &x, &z); k12_but(x, z, 3); }   /* le repère avance dans le couloir, il ne traverse pas la roche */
		/* le couloir : des hommes à la machette dans le noir, deux salles où ils ont installé leurs affaires */
		static const struct { int k, spawn, n, mach, rep; } G[8] = {{5, 24, 1, 1, R_M15_V1}, {9, 26, 1, 0, R_M15_V2}, {15, 34, 4, 1, R_M15_V3}, {40, 58, 2, 2, -1}, {54, 72, 2, 1, -1}, {68, 86, 2, 2, -1}, {82, 102, 5, 2, R_M15_V5}, {108, 126, 3, 2, -1}};
		if (m15_groupe < 8 && m15_k >= G[m15_groupe].k) { grot_m23(G[m15_groupe].spawn, G[m15_groupe].n, G[m15_groupe].mach, m15_groupe > 1); if (G[m15_groupe].rep >= 0) k12_dire_ensuite(G[m15_groupe].rep); m15_groupe++; }
		if (p2_phase == 1 || (p2_phase == 0 && m15_k > 30)) { if (p2_phase == 0) { p2_ph(1); k12_dire_ensuite(R_M15_V4); } }
		if (m15_k >= M15_BOUCHON - 8 && m15_groupe >= 8) {
			float x, z, x2, z2; m23_partis(-1); p2_ph(3); grot(M15_BOUCHON - 5, 0, &x, &z); grot(M15_BOUCHON - 3, 0.7f, &x2, &z2); p2_poser(patrick, x, z, x2, z2); p2_poser(k12_nomme(N_MAKWALA), x2, z2, x, z); grot(M15_BOUCHON - 2, -0.8f, &x2, &z2); p2_poser(k12_nomme(N_JOEL), x2, z2, x, z);
			int k = 0; for (int i = 0; i < nb_persos; i++) if (groupe_enfant(&persos[i])) { grot(M15_BOUCHON - 9 - k / 2, k & 1 ? 0.9f : -0.9f, &x2, &z2); p2_poser(&persos[i], x2, z2, x, z); k++; }
			P2_CINE(M15_B, m15_b_fin);
		}
		return;
	}
	if (k12_etape == 2) {
		if (k12_minuteur > 0) {
			k12_minuteur -= dt; m15_sonne -= dt; if (m15_sonne <= 0) { m15_sonne = 1.1f + alea() * 0.8f; float x, z; grot(M15_BOUCHON - 1, (alea() - 0.5f) * 2, &x, &z); son_jouer(SON_IMPACT, 0.35f, 0); feu_poussiere(x, monde_sol(x, z) + 0.8f, z, 0, 0, 0x506070); }
			if (p2_tph > 13 && k12_m23_vivants() < 7 && k12_minuteur > 9) { p2_tph = 0; p2_phase++; grot_m23(M15_BOUCHON - 42, p2_phase < 3 ? 3 : 4, 1 + (p2_phase & 1), 1); if (p2_phase == 4) k12_dire_ensuite(R_M15_V6); }
			if (k12_minuteur < 0.05f) { k12_minuteur = -1; m15_pierres(0); son_jouer(SON_BOUM, 0.5f, 0); secousse = 0.5f; k12_dire(R_M15_V7); groupe_suivre(); p2_ph(20); p2_obj(R_M15_OBJ4, GROTTE[N_GROTTE - 1][0], GROTTE[N_GROTTE - 1][1], 2); }
			return;
		}
		if (m15_k >= N_GROTTE - 6) { m23_partis(12); k12_point(3); m15_vallee(); }
		return;
	}
	if (k12_etape != 3) return;
	if (p2_phase == 0 && patrick->z > -84) { p2_ph(1); static const float e[2][2] = {{-140, -46}, {-144, -50}}; vague_loin(e, 2, 3, 3, 16, 0); }
	if (p2_phase == 1 && zone(-141, -49, 5.5f) && (!m23_proche(patrick->x, patrick->z, 30, 0, 0) || p2_tph > 60)) {
		p2_ph(2); k12_etape = 4; m23_partis(-1); p2_poser(patrick, -141, -51, -140, -53); p2_poser(k12_nomme(N_GRACE), -140.2f, -53.0f, -141, -51); p2_poser(k12_nomme(N_MAKWALA), -143.0f, -52.4f, -141, -51); p2_poser(k12_nomme(N_JOEL), -139.0f, -50.2f, -141, -51); groupe_poser(-142.4f, -55.6f, -141, -50); p2_poser(k12_nomme(N_GRACE), -140.2f, -53.0f, -141, -51);
		P2_CINE(M15_C, k12_terminer);
	}
}

/* ================================================================ mission 16 : la piste sous l'orage (la route de la forêt, prise dans l'autre sens) */
#define M16_DEPART 24.0f
#define M16_ARBRE 820.0f
#define M16_NE 8
#define M16_DEGAGER 60.0f
static const float EPAVES_M16[M16_NE][2] = {{250, 1.6f}, {395, -1.7f}, {560, 1.6f}, {690, -1.7f}, {1000, 1.6f}, {1130, -1.7f}, {1290, 1.6f}, {1420, -1.7f}};
static const float M16_BIDONS[2][2] = {{-31, 71}, {-95, 66}};
static int m16_n, m16_dits; static float m16_fin;
static void m16_monter(void) {   /* les enfants contre la cabine, Makwala et Joel tirent derrière */
	enfants_plateau(); static const struct { int nom; float x, z; } P[5] = {{N_MERVEILLE, -0.75f, -0.6f}, {N_JUNIOR, 0.75f, -0.65f}, {N_GRACE, -0.25f, -0.5f}, {N_MAKWALA, -0.7f, -2.6f}, {N_JOEL, 0.7f, -2.6f}};
	for (int i = 0; i < 5; i++) { Perso *p = k12_nomme(P[i].nom); if (!p) continue; p->k_suit = 0; monter(p, conv, P[i].x, P[i].z); p->k_sfin = i < 3 ? c_peur(p) : cs_fardc.tir; }
}
static void m16_rouler(float s) { monde_boites_reset(); feu_ajouter(0, -50, 0, 0.01f, 0.01f); m16_monter(); m6_s0 = s; vo_pv = 100; m6_motos_lancees = 0; m6_spawn = 9; cm_lances = 0; cm_dits = 1; cm_pause = 6; m16_dits = 0; volant_prendre(s, 0); p2_ph(0); p2_obj(R_M16_OBJ3, 0, 0, 0); }
static const Plan M16_A[] = {{R_M16_A1, 4.4f, p2_plan}, {R_M16_A2, 2.8f, p2_plan}, {R_M16_A3, 3.8f, p2_plan}, {R_M16_A4, 3.6f, p2_plan}};
static P2Cam M16_A_CAM[] = {P2_TRAV(1, {0}, {0}), P2_DUO(N_JUNIOR, 0), P2_DUO(N_JOEL, 0), P2_DUO(N_MAKWALA, 0)};
static void m16_a_fin(void) { p2_tenir(N_MAKWALA, conv->x + 3.4f, conv->z - 3, 0); p2_tenir(N_JOEL, conv->x - 3.4f, conv->z + 2, PI); float x, z; engin_local(conv, 3.2f, 0.5f, &x, &z); groupe_abriter(x, z, conv->a); k12_bidon = 1; k12_bidon_x = M16_BIDONS[0][0]; k12_bidon_z = M16_BIDONS[0][1]; p2_obj(R_M16_OBJ1, k12_bidon_x, k12_bidon_z, 1.8f); }
static const Plan M16_B[] = {{R_M16_B1, 2.8f, p2_plan}, {R_M16_B2, 3.4f, p2_plan}, {R_M16_B3, 2.2f, p2_plan}};
static P2Cam M16_B_CAM[] = {P2_TRAV(0, {0}, {0}), P2_DUO(N_JOEL, 0), P2_DUO(0, N_JOEL)};
static void m16_garer(float s) { conv->chemin = -1; conv->v = 0; conv->s = s; conv->roul = 0; k12_volant = 0; route_pos(s, 0, &conv->x, &conv->z, &conv->a); conv->y = monde_sol(conv->x, conv->z); }
static void m16_arbre(int oui) { camp_arbre = oui; float a; route_pos(M16_ARBRE, 0, &camp_arbre_x, &camp_arbre_z, &a); camp_arbre_a = a + 0.12f; if (oui) monde_boite_ajouter(camp_arbre_x, camp_arbre_z, 5.6f, 0.5f, camp_arbre_a, 1.2f); }
static void m16_abris(void) {
	static const struct { int t; float s, lat; } A[5] = {{AB_TRONC, -27, 3.0f}, {AB_CAISSES, -28, -3.2f}, {AB_TRONC, 9, -2.6f}, {AB_MUNITIONS, -11, 2.6f}, {AB_TRONC, -52, -2.4f}}; monde_boites_reset(); monde_boite_ajouter(conv->x, conv->z, 1.3f, 3.6f, conv->a, 2.4f);
	for (int i = 0; i < 5; i++) { float x, z, a; route_pos(M16_ARBRE + A[i].s, A[i].lat, &x, &z, &a); monde_abri_poser(A[i].t, x, z, a); }
}
static void m16_vague(int cote, int n) { float e[3][2]; for (int i = 0; i < 3; i++) route_pos(M16_ARBRE + (cote ? 58 + i * 5 : -84 - i * 5), (i - 1) * 3.0f, &e[i][0], &e[i][1], 0); vague_loin(e, 3, n, 3, 24, 0); }
static void m16_tenir(void) {   /* étape 2 : à pied autour du camion */
	float x, z; m16_garer(M16_ARBRE - 15); m16_abris(); m16_arbre(1); acc_a = conv->a; m6_debout(); int k = 0;
	for (int i = 0; i < nb_persos; i++) if (groupe_enfant(&persos[i])) { engin_local(conv, 1.9f, 2.2f - k * 0.8f, &x, &z); m8_poser(&persos[i], x, z, conv->a); p2_abriter(&persos[i], x, z, conv->a + PI2); k++; }
	route_pos(M16_ARBRE - 1.5f, 1.2f, &x, &z, 0); Perso *j = k12_nomme(N_JOEL); if (j) { m8_poser(j, x, z, conv->a); scr_tenir(j, cs_fardc.touche); j->k_heros = 1; }
	route_pos(M16_ARBRE - 24, -1.6f, &x, &z, 0); Perso *m = k12_nomme(N_MAKWALA); if (m) { m8_poser(m, x, z, conv->a + PI); p2_tenir(N_MAKWALA, x, z, conv->a + PI); }
	route_pos(M16_ARBRE - 23, 1.4f, &x, &z, 0); m8_poser(patrick, x, z, conv->a + PI); patrick->etat = E_CALME; k12_minuteur = M16_DEGAGER; p2_ph(0); p2_tph = 7; p2_obj(R_M16_OBJ4, x, z, 15); m16_vague(0, 4); fil_reset(); fil_maj();
}
static void m16_b_fin(void) { k12_point(2); m16_tenir(); }
static const Plan M16_C[] = {{R_M16_C1, 3.0f, p2_plan}, {R_M16_C2, 4.0f, p2_plan}, {R_M16_C3, 2.8f, p2_plan}, {R_M16_C4, 3.6f, p2_plan}};
static P2Cam M16_C_CAM[] = {P2_DUO(N_JOEL, N_MAKWALA), P2_DUO(N_MAKWALA, 0), P2_DUO(N_MERVEILLE, 0), P2_DUO_FIN(0, N_MERVEILLE)};
static void m16_peupler(int e) {
	static float r[N_ROUTE_F][2]; for (int i = 0; i < N_ROUTE_F; i++) { r[i][0] = ROUTE_F[N_ROUTE_F - 1 - i][0]; r[i][1] = ROUTE_F[N_ROUTE_F - 1 - i][1]; }
	EPAVES = EPAVES_M16; vo_nep = M16_NE; convoi_modele(); cv[0] = cv[1] = 0; chemin_def(0, N_ROUTE_F, r); m16_fin = chemin_long(0) - 46; m6_kal = 0; m6_pk = 0; m6_corde = 0; m6_barrage = 0; motos_abattues = 0; m16_n = 0; armer(30, 210, 3); p2_nc = 0; p2_ph(0);
	for (int i = 0; i < M16_NE; i++) { float x, z, a; route_pos(EPAVES[i][0], EPAVES[i][1], &x, &z, &a); Engin *g = k12_engin(EN_JEEP, x, z, a + (EPAVES[i][1] > 0 ? 0.9f : -0.8f)); if (g) g->detruit = 1; }
	conv = k12_engin(EN_CAMION, 0, 0, 0); if (!conv) return; m16_garer(e >= 2 ? M16_ARBRE - 15 : M16_DEPART); patrick->x = conv->x + 3; patrick->z = conv->z + 1; patrick->a = 0; groupe_creer();
	if (e == 0) { monde_boite_ajouter(conv->x, conv->z, 1.3f, 3.6f, conv->a, 2.4f);
		static const float g[6][2] = {{-38, 58}, {-28, 80}, {-24, 64}, {-104, 72}, {-88, 58}, {-92, 78}}; for (int i = 0; i < 6; i++) { Perso *q = k12_m23(g[i][0], g[i][1], alea() * 6, 0); if (i % 3 == 1) a_la_machette(q); }
		p2_obj(R_M16_OBJ1, M16_BIDONS[0][0], M16_BIDONS[0][1], 1.8f); return; }
	if (e == 1) { m16_rouler(M16_DEPART); k12_dire_ensuite(R_M16_V2); return; }
	if (e == 2) { m16_tenir(); return; }
	m16_rouler(M16_ARBRE - 13);
}
static void m16_poursuite(float dt, float fin, int camions) {   /* motos, puis camions, tant qu'il reste de la route */
	convoi_maj(dt); m6_tireurs(dt); float reste = fin - vo_s; m6_spawn -= dt;
	if (m6_spawn <= 0 && moto_vivantes() < 2 && reste > 150 && vo_s > m6_s0 + 70) { m6_spawn = 7; m6_moto(vo_s - 48 > 1 ? vo_s - 48 : 1); if (!m16_dits) { m16_dits = 1; k12_dire_ensuite(R_M16_V4); } }
	if (cm_lances < camions + (difficulte > 1) && cm_vivants() < 1 && cm_pause <= 0 && vo_s > m6_s0 + 150 + cm_lances * 60 && reste > 190) { cm_creer(vo_s - 46); cm_pause = 4; }
}
static void m16_maj(float dt) {
	if (cine_actif || !conv) return;
	p2_tph += dt; if (!k12_volant) poste_caisse(dt);
	if (k12_etape == 0) {
		if (p2_phase == 0) {
			p2_ph(1); float x, z, x2, z2; engin_local(conv, 4.6f, 1.0f, &x, &z); p2_poser(patrick, x, z, conv->x, conv->z); engin_local(conv, 2.9f, -0.6f, &x2, &z2); p2_poser(k12_nomme(N_JOEL), x2, z2, x, z); engin_local(conv, 3.6f, 3.0f, &x2, &z2); p2_poser(k12_nomme(N_MAKWALA), x2, z2, x, z); engin_local(conv, 7.4f, -0.4f, &x2, &z2); groupe_poser(x2, z2, x, z); engin_local(conv, 5.4f, -1.4f, &x2, &z2); p2_poser(k12_nomme(N_JUNIOR), x2, z2, x, z);
			P2Cam *c = &M16_A_CAM[0]; float a[2], b[2]; engin_local(conv, 2.4f, 19, &a[0], &a[1]); engin_local(conv, 3.4f, 13, &b[0], &b[1]); c->a[0] = a[0]; c->a[1] = 3.6f; c->a[2] = a[1]; c->b[0] = b[0]; c->b[1] = 2.4f; c->b[2] = b[1]; c->a[3] = c->b[3] = conv->x; c->a[4] = c->b[4] = 1.3f; c->a[5] = c->b[5] = conv->z;
			P2_CINE(M16_A, m16_a_fin); return;
		}
		if (k12_bidon && zone(k12_bidon_x, k12_bidon_z, 2.2f)) {
			m16_n++; k12_bidon = 0; son_jouer(SON_RECHARGE, 0.6f, 0); annoncer(m16_n == 1 ? "Un bidon sur deux" : "Deux bidons sur deux", 2);
			if (m16_n == 1) { k12_bidon = 1; k12_bidon_x = M16_BIDONS[1][0]; k12_bidon_z = M16_BIDONS[1][1]; p2_obj(R_M16_OBJ1, k12_bidon_x, k12_bidon_z, 1.8f); k12_dire_ensuite(R_M16_V1); static const float e[2][2] = {{-60, 40}, {-40, 38}}; vague_loin(e, 2, 3, 4, 22, 0); }
			else { p2_obj(R_M16_OBJ2, conv->x, conv->z, 5); static const float e[2][2] = {{-120, 74}, {-118, 60}}; vague_loin(e, 2, 3, 4, 22, 0); }
		}
		if (m16_n == 2 && zone(conv->x, conv->z, 5.5f)) { m23_partis(-1); k12_point(1); m16_rouler(M16_DEPART); k12_dire(R_M16_V2); k12_dire_ensuite(R_M16_V3); }
		return;
	}
	if (k12_etape == 1) {
		m16_poursuite(dt, M16_ARBRE, 2); if (!camp_arbre && vo_s > M16_ARBRE - 120) m16_arbre(1);
		if (vo_s > M16_ARBRE - 17) {
			m6_retirer_motos(); m16_garer(M16_ARBRE - 15); acc_a = conv->a; m6_debout(); m16_abris(); m16_arbre(1); float x, z, x2, z2; secousse = 0.4f;
			engin_local(conv, 3.2f, 5.0f, &x, &z); p2_poser(patrick, x, z, camp_arbre_x, camp_arbre_z); engin_local(conv, 1.6f, 6.2f, &x2, &z2); p2_poser(k12_nomme(N_JOEL), x2, z2, x, z); engin_local(conv, 4.4f, 6.8f, &x2, &z2); p2_poser(k12_nomme(N_MAKWALA), x2, z2, x, z); engin_local(conv, 3.0f, -1.0f, &x2, &z2); groupe_poser(x2, z2, camp_arbre_x, camp_arbre_z);
			P2Cam *c = &M16_B_CAM[0]; engin_local(conv, 1.2f, -9, &c->a[0], &c->a[2]); engin_local(conv, 1.6f, -5, &c->b[0], &c->b[2]); c->a[1] = 4.6f; c->b[1] = 4.0f; c->a[3] = c->b[3] = camp_arbre_x; c->a[4] = c->b[4] = 0.8f; c->a[5] = c->b[5] = camp_arbre_z; P2_CINE(M16_B, m16_b_fin);
		}
		return;
	}
	if (k12_etape == 2) {
		if (k12_minuteur > 0) {
			k12_minuteur -= dt; if (p2_tph > 14 && p2_phase < 4 && k12_minuteur > 8 && k12_m23_vivants() < 8) { int v = p2_phase; p2_ph(v + 1); m16_vague(v & 1 ? 0 : 1, 3 + (v > 1)); }
			if (k12_minuteur < 0.05f) { k12_minuteur = -1; m16_abris(); m16_arbre(0); son_jouer(SON_MOTEUR_DIESEL, 0.3f, 0); Perso *j = k12_nomme(N_JOEL); if (j) { j->k_heros = 0; j->etat = E_ALERTE; j->ox = conv->x; j->oz = conv->z - 3; } k12_dire(R_M16_V5); p2_obj(R_M16_OBJ5, conv->x, conv->z, 4); }
			return;
		}
		if (zone(conv->x, conv->z, 5.0f)) { m23_partis(-1); k12_point(3); m16_rouler(M16_ARBRE - 13); }
		return;
	}
	if (k12_etape != 3) return;
	m16_poursuite(dt, m16_fin, 3);
	if (vo_s > m16_fin) {
		k12_etape = 4; m6_retirer_motos(); m16_garer(m16_fin); acc_a = conv->a; m6_debout(); climat_change("nuit"); son_pluie(0); float x, z, x2, z2; engin_local(conv, 3.4f, 5.6f, &x, &z); p2_poser(patrick, x, z, x, z + 2); engin_local(conv, 5.0f, 6.6f, &x2, &z2); p2_poser(k12_nomme(N_MAKWALA), x2, z2, x, z); engin_local(conv, 1.8f, 7.0f, &x2, &z2); p2_poser(k12_nomme(N_JOEL), x2, z2, x, z); engin_local(conv, 4.0f, 1.0f, &x2, &z2); groupe_poser(x2, z2, x, z); engin_local(conv, 4.6f, 4.0f, &x2, &z2); p2_poser(k12_nomme(N_MERVEILLE), x2, z2, x, z);
		P2_CINE(M16_C, k12_terminer);
	}
}

/* ================================================================ le camp (missions 17 et 18) : quatre portes, nord, est, sud (la grande), ouest */
static const float PORTES[4][4] = {{0, -45, 0, -1}, {55, 0, 1, 0}, {0, 45, 0, 1}, {-55, 0, -1, 0}};   /* x, z, direction du dehors */
static const char *const PORTE_NOM[4] = {"NORD", "EST", "SUD", "OUEST"};
static void coucher(Perso *q, float a) { if (!q) return; int c = q->type == T_CIVIL ? cc[(int)q->vit].chute : cs_fardc.mort; q->a = a; scr_tenir(q, c); q->clip = q->clip_ant = c; q->t = 9; q->k_invuln = 1; }
static Perso *porte_garde(int g, float lat, float recul, int nom) { const float *p = PORTES[g]; float x = p[0] - p[2] * recul - p[3] * lat, z = p[1] - p[3] * recul + p[2] * lat, a = angle_vers(p[2], p[3]); Perso *q = k12_fardc(x, z, a, nom, nom != N_FARDC); if (q) { q->bx = a; q->k_suit = 0; q->etat = E_ALERTE; } return q; }
static void camp_blesses(void) {   /* sous les auvents et devant la tente : habitants et soldats, couchés */
	static const float L[7][4] = {{-35.4f, 13, 0, 1.5f}, {-32.2f, 13.2f, 1, 1.7f}, {-34.0f, 23, 9, 1.4f}, {-30.8f, 22.8f, 0, 1.6f}, {-35.2f, 33, 3, 1.5f}, {-32.0f, 33.2f, 9, 1.7f}, {-12.4f, 11.5f, 9, 0.2f}};
	for (int i = 0; i < 7; i++) { Perso *q = L[i][2] == 9 ? k12_fardc(L[i][0], L[i][1], 0, 0, 1) : k12_civil((int)L[i][2], L[i][0], L[i][1], 0, 0); coucher(q, L[i][3]); tacher(L[i][0] + 0.3f, L[i][1] + 0.4f, 0.22f); }
}
static void camp_barrieres_poser(int sauf) {   /* une barrière basse en travers de chaque porte (sauf : porte laissée ouverte, -1 aucune) ; caisses de munitions au milieu et aux portes */
	monde_boites_reset(); camp_barrieres = 0;
	for (int g = 0; g < 4; g++) if (g != sauf) { camp_barrieres |= 1 << g; monde_boite_ajouter(PORTES[g][0], PORTES[g][1], 3.5f, 0.35f, g & 1 ? PI2 : 0, 1.15f); }
	monde_abri_poser(AB_MUNITIONS, 2.6f, 5.0f, 0); monde_abri_poser(AB_MUNITIONS, -4.6f, -36.5f, 0); monde_abri_poser(AB_MUNITIONS, 5.4f, 36.5f, 0); monde_abri_poser(AB_MUNITIONS, 46.5f, 4.6f, PI2); monde_abri_poser(AB_MUNITIONS, -46.5f, 4.6f, PI2);
	for (int g = 0; g < 4; g++) { const float *p = PORTES[g]; for (int s = -1; s <= 1; s += 2) { float d = 27 + s * 3, l = s * 6.5f; monde_abri_poser(s > 0 ? AB_TRONC : AB_CAISSES, p[0] + p[2] * d + p[3] * l, p[1] + p[3] * d - p[2] * l, angle_vers(-p[2], -p[3])); } }
}
/* ---- mission 17 : derrière la clôture */
static Perso *m17_sup[10], *m17_b[2], *m17_ot[4], *m17_chef, *m17_bour[4]; static int m17_c, m17_eau;
static const Plan M17_A[] = {{R_M17_A1, 5.4f, p2_plan}, {R_M17_A2, 2.0f, p2_plan}, {R_M17_A3, 4.0f, p2_plan}, {R_M17_A4, 4.2f, p2_plan}};
static const P2Cam M17_A_CAM[] = {P2_TRAV(1, {12, 9, 84, 0, 2.0f, 45}, {7, 5, 74, 0, 2.0f, 42}), P2_DUO(N_FARDC, 0), P2_DUO(N_MAKWALA, N_ILUNGA), P2_DUO(N_ILUNGA, N_MAKWALA)};
static void m17_a_fin(void) { groupe_suivre(); p2_tenir(N_ILUNGA, 4.2f, 38.5f, PI); p2_obj(R_M17_OBJ1, 0, 36, 5); }
static const Plan M17_B[] = {{R_M17_B1, 3.8f, p2_plan}, {R_M17_B2, 3.6f, p2_plan}, {R_M17_B3, 3.8f, p2_plan}, {R_M17_B4, 2.8f, p2_plan}, {R_M17_B5, 3.2f, p2_plan}};
static const P2Cam M17_B_CAM[] = {P2_DUO(N_EBEMBE, 0), P2_TRAV(0, {-3.0f, 1.7f, 24.6f, -8.0f, 1.3f, 25.4f}, {-4.4f, 1.6f, 24.0f, -8.4f, 1.3f, 25.6f}), P2_TRAV(0, {-5.4f, 1.6f, 22.4f, -9.0f, 1.3f, 26.0f}, {-6.0f, 1.55f, 22.9f, -9.0f, 1.3f, 26.0f}), P2_DUO(N_MERVEILLE, 0), P2_DUO(0, N_MERVEILLE)};
static void m17_enfants(void) { int k = 0; for (int i = 0; i < nb_persos; i++) if (groupe_enfant(&persos[i])) { Perso *q = &persos[i]; m8_poser(q, -11.6f + (k % 4) * 0.9f, 18.4f + (k / 4) * 1.0f, 1.2f); scr_tenir(q, c_att(q)); q->k_suit = 0; k++; } }
static void m17_soins(void) { m17_enfants(); m17_c = 0; m17_eau = 0; p2_ph(0); k12_bidon = 2; k12_bidon_x = -27.5f; k12_bidon_z = -36.0f; p2_obj(R_M17_OBJ3, k12_bidon_x, k12_bidon_z, 2); k12_dire_ensuite(R_M17_V1); p2_tenir(N_EBEMBE, -12.6f, 14.6f, 1.2f); p2_tenir(N_MAKWALA, 7.0f, 24.6f, 0.6f); p2_tenir(N_JOEL, 10.2f, 24.6f, -0.4f); p2_tenir(N_MBAYO, 6.0f, -3.0f, -PI2); }
static void m17_b_fin(void) { k12_point(1); for (int i = 0; i < 2; i++) if (m17_b[i]) scr_tenir(m17_b[i], c_att(m17_b[i])); m17_soins(); }
static const Plan M17_C[] = {{R_M17_C1, 4.0f, p2_plan}, {R_M17_C2, 3.4f, p2_plan}, {R_M17_C3, 4.0f, p2_plan}, {R_M17_C4, 3.2f, p2_plan}, {R_M17_C5, 3.8f, p2_plan}, {R_M17_C6, 3.0f, p2_plan}, {R_M17_C7, 6.0f, p2_plan}};
static const P2Cam M17_C_CAM[] = {P2_DUO(0, N_MAKWALA), P2_DUO(N_MAKWALA, 0), P2_DUO(N_MAKWALA, 0), P2_DUO(0, N_MAKWALA), P2_DUO(N_MAKWALA, 0), P2_DUO(N_GRACE, 0), P2_TRAV(2, {12, 2.0f, 30, 8, 0.8f, 26}, {22, 11, 42, 4, 1.5f, 8})};
static void m17_aube(void);
static void m17_c_fin(void) { k12_point(3); m17_aube(); }
static void m17_ranger(void) {   /* au matin, tout le monde est à sa porte ; les enfants sont dans la tente des soins */
	int k = 0; for (int i = 0; i < nb_persos; i++) if (groupe_enfant(&persos[i])) { m8_poser(&persos[i], -10.0f + (k % 4) * 0.9f, 22.0f + (k / 4), 0); p2_abriter(&persos[i], persos[i].x, persos[i].z, 0); k++; }
}
static void m17_aube(void) {
	climat_change(0); m17_ranger(); m8_poser(patrick, 9.0f, 23.0f, 0); patrick->etat = E_CALME; Perso *m = k12_nomme(N_MBAYO); if (m) { m8_poser(m, 6.6f, 24.6f, 2.0f); p2_tenir(N_MBAYO, 6.6f, 24.6f, 2.0f); } p2_tenir(N_MAKWALA, -2.2f, 37.6f, 0); p2_tenir(N_JOEL, 2.4f, 37.2f, 0); p2_tenir(N_ILUNGA, 0.8f, 39.0f, 0);
	p2_ph(0); k12_dire_ensuite(R_M17_V6); p2_obj(R_M17_OBJ8, 0, 36.5f, 4); fil_reset(); fil_maj();
}
/* l'ultimatum : quatre otages, deux hommes et deux femmes ; aucun enfant. Les deux hommes sont tués à l'image, les deux femmes hors champ. */
#define OT_Z 67.0f   /* derrière les chevaux de frise (z = 56 et 60), visibles depuis la porte */
static void m17_otages(void) {
	for (int i = 3; i < 10; i++) if (m17_sup[i]) k12_retirer(m17_sup[i]);   /* leurs places servent au M23 (48 personnes au plus) */
	static const float X[4] = {-2.4f, -0.8f, 0.8f, 2.4f}; static const int mod[4] = {0, 1, 0, 3};
	for (int i = 0; i < 4; i++) { m17_ot[i] = k12_civil(mod[i], X[i], OT_Z, PI, 0); if (m17_ot[i]) { m17_ot[i]->k_invuln = 1; scr_tenir(m17_ot[i], c_peur(m17_ot[i])); } m17_bour[i] = k12_m23(X[i] + 0.35f, OT_Z + 1.15f, PI, 0); if (m17_bour[i]) { a_la_machette(m17_bour[i]); m17_bour[i]->k_invuln = 1; scr_tenir(m17_bour[i], cs_m23m.arme); } }
	m17_chef = k12_m23(-4.2f, OT_Z - 1.0f, PI, 0); if (m17_chef) { m17_chef->k_invuln = 1; scr_tenir(m17_chef, cs_m23.arme); }
	static const float L[5][2] = {{-6, 71}, {-3, 72.5f}, {1.5f, 72.8f}, {5, 71}, {7.5f, 72}}; for (int i = 0; i < 5; i++) { Perso *q = k12_m23(L[i][0], L[i][1], PI, 0); if (q) scr_tenir(q, cs_m23.arme); }
}
static void m17_lever(int i) { Perso *b = m17_bour[i]; if (b) { scr_tenir(b, cs_m23m.tir); b->t = 0; } }
static void m17_frapper(int i, int tete) {
	Perso *q = m17_ot[i]; if (!q || q->etat == E_MORT) return; son_jouer(SON_SWISH, 0.9f, 0); son_jouer(SON_IMPACT, 0.8f, 0);
	if (tete) { Perso av = *q; couper_tete(q, &av, i ? 0.8f : -0.8f, -0.6f); } else gicler(q->x, q->y + 1.0f, q->z, 0, -1, 24, 1.4f);
	q->k_invuln = 0; blesser(q, 999, q->x, q->z + 1); for (int k = 0; k < 5; k++) tacher(q->x + (alea() - 0.5f) * 1.3f, q->z - 0.5f + (alea() - 0.5f) * 1.3f, 0.2f + alea() * 0.3f);
}
static void m17_d(float t, float T, int d) {
	float k = lisse(t / T); fov = 55; cine_noir = 0; Perso *il = k12_nomme(N_ILUNGA), *mk = k12_nomme(N_MAKWALA);
	switch (cine_i) {
	case 0: if (d) m17_otages(); cine_cam_sol(1.6f - k * 0.8f, 2.5f, 57.0f + k * 1.5f, -0.6f, 1.1f, OT_Z); cine_noir = 1 - lisse(t / 0.8f); break;
	case 1: cine_cam_sol(-2.0f - k * 0.5f, 1.45f, OT_Z - 4.6f, -4.2f, 1.45f, OT_Z - 1.0f); break;
	case 2: cine_cam_sol(1.9f, 1.05f, OT_Z - 2.6f + k * 0.3f, 2.4f, 0.85f, OT_Z); break;
	case 3: if (il) { scr_regarder(il, 0, 60); m4_sur(patrick, il); cine_cam_sol(il->x + 1.3f, 1.65f, il->z + 2.3f, il->x, 1.5f, il->z); } break;
	case 4: cine_cam_sol(-1.7f, 1.05f, OT_Z - 2.5f + k * 0.3f, -2.4f, 0.9f, OT_Z); break;
	case 5:   /* par-dessus l'épaule de Patrick, à travers la porte */
		if (EV(0.7f)) m17_lever(0); if (EV(1.17f)) m17_frapper(0, 1);
		cine_cam_sol(patrick->x + 0.7f, 1.75f, patrick->z - 1.4f, -0.8f, 1.0f, OT_Z); fov = 34 - 9 * k; break;
	case 6: if (mk) { if (d) scr_regarder(mk, -10, 20); cine_cam_sol(mk->x - 0.9f, 1.6f, mk->z - 2.4f, mk->x, 1.5f, mk->z); } if (EV(1.3f)) son_jouer(SON_CRI2, 0.6f, 0); break;
	case 7:   /* au ras du sol */
		if (EV(0.4f)) m17_lever(2); if (EV(0.87f)) m17_frapper(2, 1);
		cine_cam_sol(4.6f - k * 0.4f, 0.75f, OT_Z - 4.8f, 0.9f, 0.7f, OT_Z); break;
	case 8:   /* le visage de Patrick : on entend le reste */
		if (EV(0.5f)) { son_jouer(SON_SWISH, 0.8f, 0); son_jouer(SON_IMPACT, 0.7f, 0); } if (EV(1.4f)) { son_jouer(SON_SWISH, 0.8f, 0); son_jouer(SON_IMPACT, 0.7f, 0); m17_frapper(1, 0); m17_frapper(3, 0); }
		cine_cam_sol(patrick->x + 0.5f, 1.62f, patrick->z + 1.5f - k * 0.2f, patrick->x, 1.6f, patrick->z); break;
	case 9:   /* ils s'éloignent ; les quatre corps restent devant la porte */
		if (d) { for (int i = 0; i < 4; i++) if (m17_bour[i]) scr_aller(m17_bour[i], m17_bour[i]->x * 2, 92, 1.8f); if (m17_chef) scr_aller(m17_chef, -8, 94, 1.8f); for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_M23 && persos[i].etat == E_SCRIPT && persos[i].k_sv <= 0) scr_aller(&persos[i], persos[i].x * 1.5f, 96, 1.8f); }
		cine_cam_sol(0.6f, 2.4f + k * 1.6f, OT_Z - 7.5f, 0, 0.4f, OT_Z + 1); break;
	case 10: cine_cam_sol(patrick->x - 0.5f, 1.6f, patrick->z + 1.7f, patrick->x, 1.55f, patrick->z); break;
	default: if (il) { if (d) scr_regarder(il, 0, 20); cine_cam_sol(il->x + 0.8f, 1.7f, il->z - 2.3f, il->x, 1.5f, il->z); } cine_noir = lisse((t - T + 0.9f) / 0.9f);
	}
}
static const Plan M17_D[] = {{R_M17_D1, 4.4f, m17_d}, {R_M17_D2, 3.6f, m17_d}, {R_M17_D3, 3.2f, m17_d}, {R_M17_D4, 4.2f, m17_d}, {R_M17_D5, 3.8f, m17_d}, {-1, 3.0f, m17_d}, {R_M17_D6, 3.0f, m17_d}, {-1, 3.2f, m17_d}, {-1, 3.0f, m17_d}, {-1, 4.0f, m17_d}, {R_M17_D7, 3.0f, m17_d}, {R_M17_D8, 3.8f, m17_d}};
static void m17_fin(void) { fov = 55; k12_enchainer = 1; k12_terminer(); }
static void m17_peupler(int e) {
	armer(30, 180, 2); p2_nc = 0; p2_ph(0); m17_c = 0; m17_eau = 0; memset(m17_ot, 0, sizeof m17_ot); memset(m17_bour, 0, sizeof m17_bour); m17_chef = 0;
	if (e == 0) { patrick->x = 1; patrick->z = 78; patrick->a = PI; } else if (e == 1) { patrick->x = -8; patrick->z = 17; patrick->a = PI; } else { patrick->x = 9; patrick->z = 23; patrick->a = 0; }
	groupe_creer(); monde_abri_poser(AB_MUNITIONS, 2.6f, 5.0f, 0);
	for (int g = 0; g < 4; g++) { porte_garde(g, 2.2f, 3.2f, g == 2 ? N_FARDC : 0); if (g != 2) porte_garde(g, -2.2f, 3.4f, 0); }
	Perso *il = k12_fardc(e == 0 ? 0.4f : 4.2f, e == 0 ? 49.0f : 38.5f, 0, N_ILUNGA, 1); if (il) il->bx = 0; Perso *eb = k12_fardc(-12.6f, 14.6f, 1.2f, N_EBEMBE, 1); if (eb) eb->bx = 1.2f; Perso *mb = k12_fardc(6.0f, -3.0f, -PI2, N_MBAYO, 1); if (mb) mb->bx = -PI2;
	k12_fardc(18, -9.5f, PI, 0, 1); k12_fardc(22.4f, -9.8f, PI, 0, 1); camp_blesses();
	static const float SUP[10][3] = {{3.6f, 26, 0}, {-3.8f, 33, 0}, {4.6f, 32.4f, 0}, {3.4f, 11.6f, 1.2f}, {5.0f, 12.6f, -1.9f}, {-4.4f, -11, 0.6f}, {-3.2f, -9.8f, -2.4f}, {14.5f, -3.6f, 1.4f}, {-15, 3.4f, -1.5f}, {-16.4f, 2.6f, 1.2f}};   /* la garnison, par petits groupes */
	for (int i = 0; i < 10; i++) { Perso *q = m17_sup[i] = k12_fardc(SUP[i][0], SUP[i][1], SUP[i][2], 0, 1); if (q) q->bx = SUP[i][2]; }
	m17_b[0] = k12_civil(1, -4.0f, 30.0f, PI, 0); m17_b[1] = k12_civil(0, -9.2f, 26.0f, 0.6f, 0); for (int i = 0; i < 2; i++) if (m17_b[i]) { m17_b[i]->k_invuln = 1; scr_tenir(m17_b[i], c_att(m17_b[i])); }
	if (e == 0) { p2_obj(R_M17_OBJ1, 0, 36, 5); return; }
	if (m17_b[0]) { m17_b[0]->x = m17_b[0]->bx = -8.0f; m17_b[0]->z = m17_b[0]->bz = 25.4f; scr_regarder(m17_b[0], -9.2f, 26); }
	if (e == 1) { m17_soins(); return; }
	if (e == 2) { climat_change("soir"); m17_enfants(); p2_tenir(N_MAKWALA, 7.0f, 24.6f, 0.6f); p2_tenir(N_JOEL, 10.2f, 24.6f, -0.4f); p2_ph(0); p2_obj(R_M17_OBJ7, 8, 23.6f, 3); Perso *q; if ((q = k12_nomme(N_MAKWALA))) m8_poser(q, 7, 24.6f, 0.6f); return; }
	m17_aube();
}
static void m17_maj(float dt) {
	if (cine_actif) return;
	p2_tph += dt; poste_caisse(dt);
	if (k12_etape == 0) {
		if (p2_phase == 0) { p2_ph(1); p2_poser(patrick, 1.8f, 53.4f, 0, 49); p2_poser(k12_nomme(N_MAKWALA), 0.2f, 52.2f, 0.4f, 49); p2_poser(k12_nomme(N_JOEL), -1.8f, 54.0f, 0, 49); groupe_poser(0.6f, 55.6f, 0, 49); p2_poser(k12_nomme(N_ILUNGA), 0.4f, 49.6f, 0.2f, 52.2f); p2_poser(k12_nomme(N_FARDC), 1.8f, 50.2f, 1.8f, 53.4f); P2_CINE(M17_A, m17_a_fin); return; }
		if (p2_phase == 1 && zone(0, 36, 5.5f)) { p2_ph(2); p2_obj(R_M17_OBJ2, -9.5f, 17, 3); }
		if (p2_phase == 2 && zone(-9.5f, 17, 3.5f)) {
			p2_ph(3); p2_poser(patrick, -9.6f, 16.4f, -12, 15); p2_poser(k12_nomme(N_EBEMBE), -11.8f, 15.0f, -9.6f, 16.4f); p2_poser(k12_nomme(N_MAKWALA), -8.0f, 13.6f, -12, 15); p2_poser(k12_nomme(N_JOEL), -6.4f, 15.4f, -12, 15); m17_enfants(); p2_poser(k12_nomme(N_MERVEILLE), -8.2f, 18.0f, -9.6f, 16.4f);
			if (m17_b[0]) { m8_poser(m17_b[0], -3.0f, 28.6f, -2.0f); scr_aller(m17_b[0], -8.3f, 25.6f, 1.0f); } if (m17_b[1]) scr_regarder(m17_b[1], -3, 28);
			P2_CINE(M17_B, m17_b_fin);
		}
		return;
	}
	if (k12_etape == 1) {
		static const float EAU[2][2] = {{-31.5f, 26.4f}, {-33.4f, 16.6f}};
		if (p2_phase == 0 && zone(k12_bidon_x, k12_bidon_z, 2.2f)) { p2_ph(1); k12_bidon = 0; annoncer("Caisse de soins ramassée", 2); p2_obj(R_M17_OBJ4, -11, 15.6f, 2.6f); }
		if (p2_phase == 1 && zone(-11, 15.6f, 3.0f)) { p2_ph(2); k12_bidon = 0; k12_dire(R_M17_V2); p2_obj(R_M17_OBJ5, 9.5f, 7.2f, 2.4f); }
		if (p2_phase == 2 && zone(9.5f, 7.2f, 2.8f)) { p2_ph(3); annoncer("Bidon rempli", 2); k12_dire_ensuite(R_M17_V5); p2_obj(R_M17_OBJ6, EAU[0][0], EAU[0][1], 2); }
		if (p2_phase == 3 && zone(EAU[0][0], EAU[0][1], 2.4f)) { p2_ph(4); k12_dire(R_M17_V3); p2_obj(R_M17_OBJ6, EAU[1][0], EAU[1][1], 2); }
		if (p2_phase == 4 && zone(EAU[1][0], EAU[1][1], 2.4f)) { p2_ph(5); k12_dire(R_M17_V4); climat_change("soir"); p2_obj(R_M17_OBJ7, 8, 23.6f, 3); k12_point(2); p2_ph(0); }
		return;
	}
	if (k12_etape == 2) {
		if (p2_phase == 0 && zone(8, 23.6f, 3.6f)) {
			p2_ph(1); p2_poser(patrick, 9.4f, 24.8f, 7, 24.6f); p2_poser(k12_nomme(N_MAKWALA), 6.8f, 25.0f, 9.4f, 24.8f); p2_poser(k12_nomme(N_JOEL), 6.6f, 28.4f, 8, 26.5f); groupe_poser(11.4f, 27.6f, 8, 26.5f); p2_poser(k12_nomme(N_GRACE), 10.4f, 26.4f, 9.4f, 24.8f); P2_CINE(M17_C, m17_c_fin);
		}
		return;
	}
	if (k12_etape == 3 && p2_phase == 0 && zone(0, 36.5f, 5)) {
		p2_ph(1); k12_etape = 4; p2_poser(patrick, 0.4f, 40.6f, 0, 60); p2_poser(k12_nomme(N_ILUNGA), -1.6f, 41.6f, 0, 60); p2_poser(k12_nomme(N_MAKWALA), 2.4f, 40.0f, 0, 60); p2_poser(k12_nomme(N_JOEL), -3.0f, 39.4f, 0, 60); p2_poser(k12_nomme(N_MBAYO), 3.4f, 38.0f, 0, 60);
		k12_nfile = 0; k12_ligne = -1; k12_but_r = 0; cine_lancer(M17_D, sizeof M17_D / sizeof *M17_D, m17_fin);
	}
}

/* ================================================================ mission 18 : les quatre portes */
/* durées d'attaque de chaque porte, en secondes : les mêmes en facile, normal et difficile (demande de dev) */
#define M18_NORD 60.0f
#define M18_EST 60.0f
#define M18_OUEST 60.0f
#define M18_DEUX 75.0f
#ifndef TEST_FIN18
#define M18_GRANDE 90.0f
#else   /* essais : aller droit à l'arrivée de l'armée */
#define M18_GRANDE 5.0f
#endif
enum { PN, PE, PS, PO };
static float m18_cd[4], m18_pause; static int m18_mort, m18_armee; static Engin *m18_char[2], *m18_cam; static float m18_obus;
static void portes_hud(void) {   /* une ligne par porte : sa barre, et le temps qui lui reste à tenir */
	if (!portes_hud_on || cine_actif) return; char b[24]; int y = 61, bl = (int)(temps_scene * 3) & 1;
	for (int g = 0; g < 4; g++, y += 13) {
		int a = portes[g].actif; float e = portes[g].etat; u32 c = a && e < 35 ? (bl ? 0xff4c54ff : 0xff9094ff) : a ? 0xff58b0d8 : 0xff788088;
		hud_rect(9, y, a ? 148 : 118, 12, a ? 0x90000000 : 0x58000000); hud_texte(15, y - 1, PORTE_NOM[g], 1, a ? 0xffffffff : 0xffa0a0a0, 0); hud_rect(62, y + 4, 58, 5, 0x90202020); hud_rect(62, y + 4, (int)(e * 0.58f), 5, c);
		if (a) { int s = (int)portes[g].t + 1; sprintf(b, "%d:%02d", s / 60, s % 60); hud_texte(152, y - 1, b, 1, s <= 10 ? 0xff80d0a0 : 0xffffffff, 2); }
	}
}
static int porte_assaillants(int g) { int n = 0; for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->type == T_M23 && q->etat != E_MORT && q->x < 4000 && q->k_assaut == 2 + g) n++; } return n; }
static void porte_assaut(int g, int n) {   /* des combattants sortent de la route et courent à la porte ; un sur quatre reste en arrière et tire */
	const float *p = PORTES[g]; float e[4][2]; for (int i = 0; i < 4; i++) { float l = (i - 1.5f) * 7, d = 44 + (i & 1) * 6; e[i][0] = p[0] + p[2] * d + p[3] * l; e[i][1] = p[1] + p[3] * d - p[2] * l; }
	vague_mach = 5; vague(e, 4, n, 4); vague_mach = 3; as_actif = 1;
	for (int i = 0; i < vague_n; i++) { Perso *q = vague_p[i]; if (!q) continue; q->a = angle_vers(-p[2], -p[3]); q->k_retard = 0; if (q->k_mach) continue; if (i % 4 == 3) { q->k_loin = 22; continue; } q->k_assaut = 2 + g; q->k_loin = 0; }
}
static void porte_ouvrir_attaque(int g, float duree, int n) { portes[g].actif = 1; portes[g].t = duree; if (portes[g].etat < 60) portes[g].etat = 60; 
#ifdef TEST_PORTE   /* essais : une porte presque cassée */
	portes[g].etat = TEST_PORTE;
#endif
	m18_cd[g] = 14; porte_assaut(g, n); char b[48]; sprintf(b, "ATTAQUE : PORTE %s", PORTE_NOM[g]); annoncer(b, 3); }
static int portes_attaquees(void) { int n = 0; for (int g = 0; g < 4; g++) n += portes[g].actif; return n; }
static void portes_maj(float dt) {
	static float cri; if (cri > 0) cri -= dt; float bas = 1e9f; int but = -1;
	for (int g = 0; g < 4; g++) {
		const float *p = PORTES[g]; int n = 0; for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->type != T_M23 || q->etat == E_MORT || q->x > 4000) continue; float dx = q->x - p[0], dz = q->z - p[1]; if (dx * dx + dz * dz < 4.4f * 4.4f) n++; }
		/* sans Patrick à moins de 24 m, la garnison plie : une porte laissée seule tombe avant la fin de son chronomètre ; avec lui, elle est réparée peu à peu */
		float dx = patrick->x - p[0], dz = patrick->z - p[1]; int la = dx * dx + dz * dz < 24 * 24;
		if (n) portes[g].etat -= (1.6f + 1.9f * n) * dt; else if (la || !portes[g].actif) portes[g].etat += 1.5f * dt;
		if (!la && portes[g].actif && porte_assaillants(g)) portes[g].etat -= (portes_attaquees() > 1 ? 1.6f : 1.9f) * dt;
		if (portes[g].etat > 100) portes[g].etat = 100;
		if (n && portes[g].etat < 45 && cri <= 0) { cri = 7; char b[64]; sprintf(b, "La porte %s va céder !", g == PN ? "du nord" : g == PE ? "de l'est" : g == PS ? "du sud" : "de l'ouest"); annoncer(b, 2.5f); }
#ifdef TEST_INVULN
		if (portes[g].etat < 20) portes[g].etat = 20;
#endif
		if (portes[g].etat <= 0) { portes[g].etat = 0; k12_echec_txt = "Une porte est tombée"; k12_echec_prot = 1; return; }
		if (!portes[g].actif) continue;
		portes[g].t -= dt; m18_cd[g] -= dt;
		if (portes[g].t > 9 && m18_cd[g] <= 0 && porte_assaillants(g) < 3) { m18_cd[g] = 13; porte_assaut(g, 3); }
		if (portes[g].t <= 0) { portes[g].actif = 0; portes[g].t = 0; char b[48]; sprintf(b, "PORTE %s : TENUE", PORTE_NOM[g]); annoncer(b, 2.5f); for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->type == T_M23 && q->etat != E_MORT && q->k_assaut == 2 + g) { float dx = q->x - p[0], dz = q->z - p[1]; if (dx * dx + dz * dz > 16 * 16 && dist_p(q) > 20) k12_retirer(q); else { q->k_assaut = 0; q->k_loin = 18; } } } continue; }
		float u = portes[g].etat - n * 18 + (g == PS ? 0 : 1); if (u < bas) { bas = u; but = g; }
	}
	if (but >= 0) k12_but(PORTES[but][0] - PORTES[but][2] * 5, PORTES[but][1] - PORTES[but][3] * 5, 9); else k12_but_r = 0;
}
static const Plan M18_A[] = {{R_M18_A1, 3.8f, p2_plan}, {R_M18_A2, 3.6f, p2_plan}, {R_M18_A3, 2.8f, p2_plan}, {-1, 3.2f, p2_plan}};
static const P2Cam M18_A_CAM[] = {P2_DUO(N_ILUNGA, 0), P2_DUO(N_MAKWALA, 0), P2_DUO(0, N_MAKWALA), P2_TRAV(0, {26, 20, 30, 0, 2, -20}, {14, 15, 22, 0, 2, -40})};
static void m18_places(void) { p2_tenir(N_ILUNGA, 1.6f, 40.2f, 0); p2_tenir(N_MAKWALA, -2.0f, 40.4f, 0); p2_tenir(N_JOEL, 2.0f, -40.2f, PI); p2_tenir(N_MBAYO, 50.6f, -1.8f, PI2); fil_reset(); fil_maj(); }
static void m18_debut(int e) { p2_ph(1); m18_pause = e ? 5 : 3.5f; m18_places(); p2_obj(e == 0 ? R_M18_OBJ1 : e == 1 ? R_M18_OBJ2 : e == 2 ? R_M18_OBJ3 : R_M18_OBJ4, 0, 0, 0); }
static void m18_a_fin(void) { m18_debut(0); }
static void m18_garnison(int e) {   /* trois hommes par porte ; les pertes sont remplacées entre deux attaques */
	for (int g = 0; g < 4; g++) { int n = 0; for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->type != T_FARDC || q->etat == E_MORT || q->x > 4000 || q->k_nom != N_FARDC) continue; float dx = q->ox - PORTES[g][0], dz = q->oz - PORTES[g][1]; if (dx * dx + dz * dz < 144) n++; }
		for (int k = n; k < 3; k++) porte_garde(g, k == 2 ? 5.0f : k ? 2.6f : -2.6f, k == 2 ? 7.5f : 4.8f, N_FARDC); }
	(void)e;
}
static void m18_peupler(int e) {
	armer(30, 210, 4); p2_nc = 0; p2_ph(0); m18_mort = m18_armee = 0; m18_cam = 0; memset(m18_char, 0, sizeof m18_char); memset(m18_cd, 0, sizeof m18_cd); as_actif = 1;
	for (int g = 0; g < 4; g++) { portes[g].actif = 0; portes[g].etat = 100; portes[g].t = 0; as_g[g][0] = PORTES[g][0] + PORTES[g][2] * 1.5f; as_g[g][1] = PORTES[g][1] + PORTES[g][3] * 1.5f; }
	portes_hud_on = 1; camp_barrieres_poser(-1); patrick->x = 0; patrick->z = e == 3 ? 32 : e == 0 ? 30 : 4; patrick->a = e == 3 ? 0 : PI;
	groupe_creer(); m17_ranger(); m18_garnison(e);
	Perso *q = k12_fardc(1.6f, 40.2f, 0, N_ILUNGA, 1); if (e < 2) q = k12_fardc(50.6f, -1.8f, PI2, N_MBAYO, 1); q = k12_nomme(N_MAKWALA); if (q) m8_poser(q, -2.0f, 38.0f, 0); q = k12_nomme(N_JOEL); if (q) m8_poser(q, 2.0f, e ? -39 : 36, PI);
	static const float L[4][2] = {{-35.4f, 13}, {-32.2f, 13.2f}, {-34, 23}, {-30.8f, 22.8f}}; for (int i = 0; i < 4; i++) coucher(i & 1 ? k12_civil(0, L[i][0], L[i][1], 0, 0) : k12_fardc(L[i][0], L[i][1], 0, 0, 1), 1.5f);
	static const float C[4][2] = {{-2.4f, 67}, {-0.8f, 67}, {0.8f, 67}, {2.4f, 67}}; for (int i = 0; i < 4; i++) for (int k = 0; k < 4; k++) tacher(C[i][0] + (alea() - 0.5f), C[i][1] + (alea() - 0.5f), 0.3f);
	if (e) m18_debut(e); else p2_obj(R_M18_OBJ1, 0, 0, 0);
}
static void m18_tomber(int nom) { Perso *q = k12_nomme(nom); if (!q) return; q->k_invuln = 0; q->k_terre = 0; q->etat = E_ALERTE; blesser(q, 999, q->x + sinf(q->bx) * 3, q->z + cosf(q->bx) * 3); }
/* ---- l'armée arrive par la route du sud, derrière le M23 */
static void m18_colonne(void) {
	static const float r[3][5][2] = {{{5, 150}, {5.5f, 120}, {3, 98}, {-5, 84}, {-9, 76}}, {{5, 152}, {6, 120}, {8, 98}, {10, 88}, {11, 80}}, {{4, 156}, {5.6f, 124}, {5, 104}, {3, 96}, {1.5f, 88}}};
	for (int i = 0; i < 3; i++) chemin_def(i, 5, r[i]);
	for (int i = 0; i < 2; i++) { Engin *c = m18_char[i] = k12_engin(EN_CHAR, 0, 0, 0); if (!c) continue; c->seul = 1; c->chemin = i; c->s = i ? 0 : 14; c->v = 6.5f; chemin_pos(i, c->s, &c->x, &c->z, &c->a); c->y = monde_sol(c->x, c->z); }
	Engin *c = m18_cam = k12_engin(EN_CAMION, 0, 0, 0); if (c) { c->chemin = 2; c->s = 0; c->v = 6.0f; chemin_pos(2, 0, &c->x, &c->z, &c->a); for (int i = 0; i < 4; i++) { Perso *q = k12_fardc(c->x, c->z, 0, 0, 1); if (q) { monter(q, c, i & 1 ? 0.6f : -0.6f, -0.9f - (i / 2) * 1.2f); q->k_ma = 0; } } }
	m18_obus = 3; m18_armee = 1;
}
static void m18_colonne_maj(float dt) {
	for (int i = 0; i < 2; i++) { Engin *c = m18_char[i]; if (!c) continue; float L = chemin_long(i); if (L - c->s < 14 && c->v > 1.5f) c->v -= 3 * dt; Perso *v = m23_proche(c->x, c->z, 80, 0, 0); if (v) tourelle_vers(c, v->x, v->z, 1.4f, dt); }
	if (m18_cam) { Engin *c = m18_cam; if (c->chemin >= 0 && chemin_long(2) - c->s < 1) { c->v = 0; c->chemin = -1; int n = engin_num(c) + 1, k = 0; for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->k_mont != n) continue; q->k_mont = 0; float x, z; engin_local(c, (k & 1) ? 2.6f : -2.6f, 1 - k, &x, &z); m8_poser(q, x, z, PI); q->etat = E_ALERTE; q->ox = -7.5f + k * 5; q->oz = 72; q->bx = PI; k++; } } else if (c->chemin >= 0 && chemin_long(2) - c->s < 16 && c->v > 2) c->v -= 2.5f * dt; }
	if ((m18_obus -= dt) <= 0) {   /* un obus à la fois, jamais près de Patrick ni des siens */
		m18_obus = 2.4f + alea() * 1.6f; Engin *c = m18_char[rand() & 1]; if (!c || c->z > 125) return; Perso *v = 0; for (int e = 0; e < 14 && !v; e++) { Perso *q = &persos[rand() % nb_persos]; if (q->type != T_M23 || q->etat == E_MORT || q->x > 4000 || q->z < 52 || dist_p(q) < 11) continue; int bon = 1; for (int i = 0; i < nb_persos; i++) if (persos[i].type != T_M23 && persos[i].etat != E_MORT && persos[i].x < 4000) { float dx = persos[i].x - q->x, dz = persos[i].z - q->z; if (dx * dx + dz * dz < 64) bon = 0; } if (bon) v = q; }
		if (v) { c->tr = ecart_angle(c->a, angle_vers(v->x - c->x, v->z - c->z)); obus(c, v->x, v->z); }
	}
}
static const Plan M18_F[] = {{-1, 3.4f, p2_plan}, {R_M18_F1, 3.4f, p2_plan}, {R_M18_F2, 2.8f, p2_plan}, {R_M18_F3, 4.6f, p2_plan}, {R_M18_F4, 3.0f, p2_plan}, {R_M18_F5, 2.4f, p2_plan}, {R_M18_F6, 3.2f, p2_plan}, {R_M18_F7, 6.4f, p2_plan}};
static const P2Cam M18_F_CAM[] = {P2_TRAV(1, {16, 5, 62, 2, 1.5f, 84}, {12, 3.5f, 58, 0, 1.5f, 82}), P2_DUO(99, N_MAKWALA), P2_DUO(N_MAKWALA, 99), P2_DUO(N_MAKWALA, 0), P2_DUO(0, N_MAKWALA), P2_DUO(N_MERVEILLE, 0), P2_DUO(0, N_MERVEILLE), P2_TRAV(2, {5, 3, 60, 0, 1.6f, 44}, {14, 17, 82, 0, 2, 20})};
static void m18_fin(void) { portes_hud_on = 0; k12_fin_partie = 1; k12_terminer(); }
static void m18_maj(float dt) {
	if (cine_actif) return;
	p2_tph += dt; poste_caisse(dt);
	if (k12_etape == 0 && p2_phase == 0) { p2_ph(1); p2_poser(patrick, 0, 32, -1.4f, 34); p2_poser(k12_nomme(N_ILUNGA), -1.6f, 34.0f, 0, 32); p2_poser(k12_nomme(N_MAKWALA), 1.6f, 34.2f, 0, 32); p2_poser(k12_nomme(N_JOEL), 2.8f, 31.0f, 0, 33); P2_CINE(M18_A, m18_a_fin); return; }
	if (!m18_armee) portes_maj(dt); if (k12_echec_prot) return;
#if defined(TEST_FIN18) && TEST_FIN18 + 0 == 2   /* essais : aller droit à la dernière scène */
	if (p2_phase == 1) { m18_colonne(); p2_ph(4); portes_hud_on = 0; p2_tph = 20; }
#endif
	if (p2_phase == 1) {   /* un répit, puis l'attaque de l'étape */
		if ((m18_pause -= dt) > 0) return; p2_ph(2);
		if (k12_etape == 0) { k12_dire(R_M18_V1); porte_ouvrir_attaque(PN, M18_NORD, 5); }
		else if (k12_etape == 1) { k12_dire(R_M18_V2); porte_ouvrir_attaque(PE, M18_EST, 5); }
		else if (k12_etape == 2) { k12_dire(R_M18_V5); porte_ouvrir_attaque(PN, M18_DEUX, 3); porte_ouvrir_attaque(PS, M18_DEUX, 3); }
		else { k12_dire(R_M18_V6); porte_ouvrir_attaque(PS, M18_GRANDE, 6); static const float pk[4][2] = {{3, 128}, {5, 110}, {6, 92}, {5, 80}}; chemin_def(3, 4, pk); p2_pickup(3, 0, 8); }
		return;
	}
	if (p2_phase == 2) {
		if (k12_etape == 1 && portes[PE].t < 28 && !m18_mort) { m18_mort = 1; k12_dire(R_M18_V3); porte_ouvrir_attaque(PO, M18_OUEST, 4); }
		if (k12_etape == 1 && m18_mort == 1 && portes[PE].t > 0 && portes[PE].t < 9) { m18_mort = 2; m18_tomber(N_MBAYO); k12_dire_ensuite(R_M18_V4); }
		if (k12_etape == 3 && !m18_mort && portes[PS].t < 60) { m18_mort = 1; if (M18_GRANDE > 30) porte_ouvrir_attaque(PE, 40, 3); }
		if (k12_etape == 3 && m18_mort == 1 && portes[PS].t < 32) { m18_mort = 2; m18_tomber(N_ILUNGA); k12_dire(R_M18_V7); }
		if (portes_attaquees()) return;
		if (k12_etape < 3) { p2_ph(3); p2_obj(R_M18_OBJ6, 2.6f, 5, 6); return; }
		/* le dernier assaut : ils sortent tous, et l'armée arrive dans leur dos */
		p2_ph(4); portes_hud_on = 0; static const float e[4][2] = {{-10, 78}, {0, 82}, {10, 78}, {4, 88}}; vague_loin(e, 4, 9, 6, 20, 0); m18_colonne(); k12_dire(R_M18_V8); k12_dire_ensuite(R_M18_V9); camp_barrieres_poser(PS); p2_obj(R_M18_OBJ5, 0, 58, 14); return;
	}
	if (p2_phase == 3) {   /* fin d'une attaque : souffler, recharger */
		if (p2_tph < 3 || (k12_m23_vivants() > 1 && p2_tph < 14)) return; m23_partis(18); for (int g = 0; g < 4; g++) portes[g].etat = portes[g].etat + 35 > 100 ? 100 : portes[g].etat + 35;
		m18_mort = 0; k12_point(k12_etape + 1); m18_garnison(k12_etape); m18_debut(k12_etape); m18_pause = 7; return;
	}
	if (p2_phase != 4) return;
	m18_colonne_maj(dt); if (p2_tph > 3 && p2_tph - dt <= 3) { Perso *m = k12_nomme(N_MAKWALA); if (m) { m->k_suit = 1; } }
	if (p2_tph > 18 && p2_ennemis() == 0) {
		p2_ph(5); k12_etape = 4; m23_partis(-1); if (m18_cam && m18_cam->chemin >= 0) m18_cam->s = chemin_long(2); p2_anonyme = k12_fardc(1.2f, 66, PI, 0, 1); p2_poser(p2_anonyme, 1.4f, 60.2f, 0, 58); p2_poser(patrick, -1.4f, 57.4f, 0, 60); p2_poser(k12_nomme(N_MAKWALA), 0.4f, 57.6f, 1.4f, 60); p2_poser(k12_nomme(N_JOEL), 2.6f, 56.8f, 1.4f, 60);
		groupe_poser(-3.6f, 53.6f, -1, 58); p2_poser(k12_nomme(N_MERVEILLE), -2.6f, 55.4f, -1.4f, 57.4f); P2_CINE(M18_F, m18_fin);
	}
}
/* ---- pierres de la grotte, arbre de la piste, barrières des portes */
static void camp_dessiner(float ex, float ez) {
	if (!camp_pierres && !camp_arbre && !camp_barrieres) return;
	sceGuDisable(GU_LIGHTING); sceGuDisable(GU_TEXTURE_2D); sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); sceGumUpdateMatrix();
	if (camp_pierres) {   /* la pile baisse pendant qu'ils creusent */
		float reste = k12_etape == 2 && k12_minuteur > 0 ? k12_minuteur / M15_CREUSER : 1; float x, z, a = grot_cap(M15_BOUCHON), px, pz; grot(M15_BOUCHON, 0, &x, &z); float y = monde_sol(x, z);
		if ((x - ex) * (x - ex) + (z - ez) * (z - ez) < 40 * 40) for (int i = 0; i < 26; i++) { if (i > 5 + 21 * reste) break; float lat = ((i * 37) % 11 - 5) * 0.46f, h = (i / 6) * 0.56f, r = 0.34f + ((i * 13) % 7) * 0.045f; grot(M15_BOUCHON + (i % 3) - 1, lat, &px, &pz); int g = 34 + (i * 29) % 22; boite3d(px, y, pz, a + i * 0.7f, 0, h + r * 0.7f, 0, r * 1.15f, r * 0.85f, r, 0xff000000 | (g * 6 / 10) << 16 | (g * 8 / 10) << 8 | g); }
	}
	if (camp_arbre) {   /* un tronc et ses branches en travers de la piste */
		float x = camp_arbre_x, z = camp_arbre_z, y = monde_sol(x, z), a = camp_arbre_a; for (int i = 0; i < 6; i++) boite3d(x, y, z, a, -4.8f + i * 1.9f, 0.45f, 0, 0.98f, 0.40f - i * 0.045f, 0.40f - i * 0.045f, i & 1 ? 0xff30465a : 0xff2a3e50);
		for (int i = 0; i < 9; i++) boite3d(x, y, z, a + (i & 1 ? 0.7f : -0.8f), 1.2f + i * 0.42f, 0.7f + (i % 3) * 0.32f, (i & 1 ? 1 : -1) * 0.5f, 0.75f, 0.10f + (i % 3) * 0.12f, 0.32f, i % 3 ? 0xff243c2c : 0xff2c4836);
	}
	for (int g = 0; g < 4; g++) if (camp_barrieres >> g & 1) {
		float x = PORTES[g][0], z = PORTES[g][1], y = monde_sol(x, z), a = g & 1 ? PI2 : 0; if ((x - ex) * (x - ex) + (z - ez) * (z - ez) > 90 * 90) continue;
		for (int i = 0; i < 3; i++) boite3d(x, y, z, a, 0, 0.26f + i * 0.36f, 0, 3.5f, 0.10f, 0.09f, i & 1 ? 0xff4c6a84 : 0xff44607a); for (int i = -1; i <= 1; i++) boite3d(x, y, z, a, i * 2.6f, 0.60f, 0.14f, 0.09f, 0.66f, 0.08f, 0xff36506a);
	}
	sceGuEnable(GU_LIGHTING);
}
