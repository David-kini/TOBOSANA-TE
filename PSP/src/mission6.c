/* mission6.c (24/12, demande de dev) : inclus par kivunda2012.c.
   1. « lutte » : l'homme qui se sacrifie se bat d'abord vraiment et abat des M23 (missions 6 et 7) ;
   2. mission 06 : poursuite à moto, Patrick prend le volant sur la route de la forêt, Kalume traîné par la voiture du M23, accident, fuite derrière l'église.
   Carte : data/fuite.mkw (outils/plan_fuite.py) ; tracé de la route : route_fuite.h. */
#include "route_fuite.h"
static Engin *p2_pickup(int chemin, float s, float v);   /* partie2.c */

/* ================================================================ la lutte : il tient, seul, et il en abat trois */
#define LU_N 4
static Perso *lu_g[LU_N]; static int lu_var, lu_fait, lu_nc; static struct { Perso *p; float x, z; } lu_cache[24]; static void (*lu_suite)(void);
static void lu_ranger(int oui) {   /* les M23 de la carte sont mis de côté pendant la scène, puis rendus à leur place : ils tirent toujours sur Patrick */
	if (oui) { lu_nc = 0; for (int i = 0; i < nb_persos && lu_nc < 24; i++) { Perso *q = &persos[i]; if (q->type != T_M23 || q->etat == E_MORT || q->x > 4000 || q->k_mont) continue; lu_cache[lu_nc].p = q; lu_cache[lu_nc].x = q->x; lu_cache[lu_nc++].z = q->z; q->x = 4500; } }
	else { for (int i = 0; i < lu_nc; i++) if (lu_cache[i].p->etat != E_MORT) { lu_cache[i].p->x = lu_cache[i].x; lu_cache[i].p->z = lu_cache[i].z; } lu_nc = 0; }
}
static void lu_trait(const Perso *a, const Perso *b, int touche) {
	float x, y, z; bouche(a, &x, &y, &z); float e = touche ? 0.2f : 1.4f;
	ajouter_trace(x, y, z, b->x + (alea() - 0.5f) * e, b->y + 1.1f + (alea() - 0.5f) * e, b->z + (alea() - 0.5f) * e, a->type == T_M23 ? 0xa040a0ff : 0xa060c0a0);
}
static void lu_tue(int i) { Perso *g = lu_g[i]; if (!g || g->etat == E_MORT) return; lu_trait(m7_reste, g, 1); impact(g->x, g->y + 1.2f, g->z, 1); g->etat = E_ALERTE; blesser(g, 999, m7_reste->x, m7_reste->z); }
static void lu_tirs(float t, float de, float a, int lui) {   /* rafales courtes : trois coups, une pause */
	if (t < de || t > a) return; float u = t - de; int k = (int)(u / 0.11f), av = (int)((u - 1 / 60.0f) / 0.11f); if (k == av || k % 7 > 3) return;
	Perso *g = 0; for (int i = 0; i < LU_N && !g; i++) { Perso *q = lu_g[(i + k) % LU_N]; if (q && q->etat != E_MORT) g = q; } if (!g) return;
	if (lui) { lu_trait(m7_reste, g, 0); son_jouer(SON_TIR, 0.6f, 0); } else { lu_trait(g, m7_reste, 0); son_jouer(SON_TIR_LOIN, 0.7f, 0.2f); impact(m7_reste->x + (alea() - 0.5f) * 2.4f, monde_sol(m7_reste->x, m7_reste->z) + 0.05f, m7_reste->z + (alea() - 0.5f) * 2.4f, 0); }
}
static void lu_1(float t, float T, int d) {   /* par-dessus son épaule : ils arrivent, il tire, les premiers tombent */
	if (d) {
		cine_seuls = 1; m7_reste->k_invuln = 1; m7_reste->k_terre = 0; lu_ranger(1);
		m7_ra = m7_reste->a; float mieux = -1;
		for (int k = 0; k < 12; k++) { float a = k * PI / 6 + 0.2f, n = ami_libre(a + 0.5f, 4.5f) * 3 + ami_libre(a + PI, 14) * 3 + ami_libre(a + PI + 0.3f, 10) + ami_libre(a + PI - 0.3f, 10); if (n > mieux) { mieux = n; m7_ra = a; } }
		m7_reste->a = m7_ra + PI; scr_tenir(m7_reste, cs_fardc.tir); m7_reste->acc = lu_var == 0 ? 0.9f : 0;   /* Kalume, blessé à la jambe, tire un genou à terre */
		float ux = -sinf(m7_ra), uz = -cosf(m7_ra); static const float av[LU_N] = {13, 16, 12, 19}, la[LU_N] = {-1.6f, 1.5f, 3.6f, -3.8f};
		for (int i = 0; i < LU_N; i++) { Perso *g = lu_g[i] = k12_nouveau(T_M23, 0, 0, 0); if (!g) continue; g->k_mach = 0;
			m8_poser(g, m7_reste->x + ux * av[i] - uz * la[i], m7_reste->z + uz * av[i] + ux * la[i], m7_ra); scr_aller(g, m7_reste->x + ux * (av[i] - 5) - uz * la[i], m7_reste->z + uz * (av[i] - 5) + ux * la[i], 1.9f); g->k_sfin = c_tir(g); }
	}
	if (t > T + 0.5f) { lu_tue(0); lu_tue(1); return; }
	lu_tirs(t, 0.3f, T, 1); lu_tirs(t, 0.6f, T, 0);
	if (lu_var == 2) { if (EV(1.55f)) { Perso *g = lu_g[0]; if (g) { ennemi_explose = 1; exploser(g->x, g->y + 0.3f, g->z); ennemi_explose = 0; } lu_tue(0); lu_tue(1); } }   /* Tshibangu garde sa grenade pour eux */
	else { if (EV(0.95f)) lu_tue(0); if (EV(2.0f)) lu_tue(1); }
	float a = m7_ra + 0.5f - 0.2f * lisse(t / T), r = lu_var == 1 ? 4.2f : 3.6f, h = lu_var == 0 ? 1.45f : lu_var == 1 ? 2.3f : 1.75f; fov = 55;
	cine_cam_sol(m7_reste->x + sinf(a) * r, h, m7_reste->z + cosf(a) * r, m7_reste->x - sinf(m7_ra) * 6, 0.9f, m7_reste->z - cosf(m7_ra) * 6); cine_noir = 1 - lisse(t / 0.25f);
}
static void lu_2(float t, float T, int d) {   /* de face : une balle le touche, il reste debout et continue */
	if (t > T + 0.5f) { lu_tue(2); return; }
	if (d) { Perso *g = lu_g[2]; float ux = -sinf(m7_ra), uz = -cosf(m7_ra); if (g) { m8_poser(g, m7_reste->x + ux * 7.2f - uz * 1.3f, m7_reste->z + uz * 7.2f + ux * 1.3f, m7_ra); scr_tenir(g, c_tir(g)); } }
	lu_tirs(t, 0, 0.55f, 0); lu_tirs(t, 1.35f, T - 0.3f, 1);
	if (EV(0.6f)) { ami_sang(16); son_jouer(SON_IMPACT, 0.8f, 0); son_jouer(SON_GEMI, 1, 0); jouer(m7_reste, cs_fardc.touche); m7_reste->k_sfin = m7_reste->k_sclip = cs_fardc.touche; }
	if (EV(1.3f)) { m7_reste->k_sfin = m7_reste->k_sclip = cs_fardc.tir; }
	if (EV(1.9f)) lu_tue(2);
	float k = lisse(t / T), a = m7_ra + PI + (lu_var == 1 ? -0.35f : 0.3f), r = 5.6f - 1.5f * k; fov = 50;
	cine_cam_sol(m7_reste->x + sinf(a) * r, 1.15f + 0.2f * k, m7_reste->z + cosf(a) * r, m7_reste->x, lu_var == 0 ? 0.85f : 1.2f, m7_reste->z);
}
static float vo_s;   /* position de notre camion sur la route */
#ifndef TEST_MI
#define TEST_MI 0
#endif
static float m6_mi = TEST_MI;   /* point de contrôle au milieu de la conduite (après la scène de Kalume) ; 0 : pas encore atteint */
static float lu_depuis;   /* temps écoulé depuis la scène du combat : il se bat encore un bon moment avant de tomber */
static void lu_fin(void) {
	lu_depuis = 0;
	for (int i = 0; i < LU_N; i++) { if (lu_g[i] && lu_g[i]->etat != E_MORT) { lu_g[i]->etat = E_ALERTE; lu_g[i]->abri = 0; lu_g[i]->k_vise = m7_reste; } lu_g[i] = 0; }
	lu_ranger(0); cine_seuls = 0; fov = 55; lu_fait = 1; m7_reste->acc = 0;
	m7_reste->etat = E_ALERTE; m7_reste->ox = m7_reste->x; m7_reste->oz = m7_reste->z; m7_reste->bx = m7_reste->a; m7_reste->k_suit = 0; m7_reste->k_heros = 1;
	if (lu_suite) lu_suite();
}
/* 24/12, dev : « on montre que nous on vient de fuir et l'ami reste » : le groupe court vers la caméra, lui reste derrière et tire */
static void lu_0(float t, float T, int d) {
	static float ux, uz, cx, cz, lat; Perso *r = m7_reste;
	if (d) {
		ux = patrick->x - r->x; uz = patrick->z - r->z; float l = sqrtf(ux * ux + uz * uz) + 0.01f; ux /= l; uz /= l; cine_seuls = 0; lat = 1.6f; float mieux = -1;
		for (int k = 0; k < 6; k++) { float q = (k & 1 ? -1 : 1) * (1.4f + (k >> 1) * 1.6f), x = patrick->x + ux * 8.5f - uz * q, z = patrick->z + uz * 8.5f + ux * q, y = monde_sol(x, z) + 1.9f, n = 0;
			for (int e = 1; e <= 6; e++) n += monde_vue_libre(x, y, z, r->x + (patrick->x - r->x) * e / 6, r->y + 1.3f + (patrick->y - r->y) * e / 6, r->z + (patrick->z - r->z) * e / 6) + 2 * !monde_tronc_proche(x, z, 1.2f, &cx, &cz); if (n > mieux) { mieux = n; lat = q; } }
		cx = patrick->x + ux * 8.5f - uz * lat; cz = patrick->z + uz * 8.5f + ux * lat;
		scr_aller(patrick, patrick->x + ux * 7.5f, patrick->z + uz * 7.5f, 3.6f); patrick->k_sfin = cs_patrick.course;
		r->k_invuln = 1; r->k_terre = 0; r->a = angle_vers(-ux, -uz); scr_tenir(r, cs_fardc.tir);
	}
	if (t > T + 0.5f) return;
#ifdef TEST_AUTO
	if (d || EV(1.5f)) { FILE *f = fopen("ms0:/lu.txt", "a"); if (f) { fprintf(f, "t=%.1f r=%.1f,%.1f,%.1f p=%.1f,%.1f cam=%.1f,%.1f lat=%.1f\n", t, r->x, r->y, r->z, patrick->x, patrick->z, cx, cz, lat); fclose(f); } }
#endif
	if (((int)(t * 8) & 3) != 3 && (int)(t * 8) != (int)(cine_prec * 8)) { float bx, by, bz; bouche(r, &bx, &by, &bz); ajouter_trace(bx, by, bz, r->x - ux * 24 + (alea() - 0.5f) * 5, r->y + 0.8f, r->z - uz * 24 + (alea() - 0.5f) * 5, 0xa060c0a0); k12_trace_son(r->x, r->z, 1); }
	/* d'abord le groupe qui court, puis la caméra va le chercher de loin */
	float k = lisse((t - 1.1f) / 1.2f), dr = sqrtf((r->x - cx) * (r->x - cx) + (r->z - cz) * (r->z - cz)), loin = 2 * atanf(2.6f / dr) * 57.3f, mx = r->x + (patrick->x - r->x) * 0.35f, mz = r->z + (patrick->z - r->z) * 0.35f;
	if (loin > 40) loin = 40; fov = 46 + (loin - 46) * k; cine_cam(cx, monde_sol(cx, cz) + 1.9f, cz, mx + (r->x - mx) * k, monde_sol(r->x, r->z) + 1.15f, mz + (r->z - mz) * k); cine_noir = 1 - lisse(t / 0.25f);
}
/* mission 06 : le camion s'éloigne derrière lui, il se retourne et tire */
static void lu_0c(float t, float T, int d) {
	Perso *r = m7_reste; float ux = sinf(conv->a), uz = cosf(conv->a); static float dx, dz;
	if (d) { cine_seuls = 0; conv->chemin = 0; conv->s = vo_s; conv->v = 6; dx = ux; dz = uz; r->k_invuln = 1; r->k_terre = 0; r->a = angle_vers(-ux, -uz); scr_tenir(r, cs_fardc.tir); }
	if (t < T) conv->v = 6 + t * 1.2f;
	if (t >= T && conv->chemin == 0) { conv->chemin = -1; vo_s = conv->s; } if (t > T + 0.5f) return;
	if (((int)(t * 8) & 3) != 3 && (int)(t * 8) != (int)(cine_prec * 8)) { float bx, by, bz; bouche(r, &bx, &by, &bz); ajouter_trace(bx, by, bz, r->x - dx * 24 + (alea() - 0.5f) * 5, r->y + 0.8f, r->z - dz * 24 + (alea() - 0.5f) * 5, 0xa060c0a0); k12_trace_son(r->x, r->z, 1); }
	fov = 50; cine_cam_sol(r->x - dx * 4.2f + dz * 1.3f, 1.35f + 0.25f * t / T, r->z - dz * 4.2f - dx * 1.3f, r->x + dx * 8, 1.5f, r->z + dz * 8); cine_noir = 1 - lisse(t / 0.25f);
}
static const Plan LUTTE_C[3] = { {-1, 3.8f, lu_0c}, {-1, 3.0f, lu_1}, {-1, 2.7f, lu_2} };
static const Plan LUTTE[3] = { {-1, 3.8f, lu_0}, {-1, 3.0f, lu_1}, {-1, 2.7f, lu_2} };
static void ami_lutter(Perso *r, int var, void (*suite)(void)) { m7_reste = r; lu_var = var; lu_suite = suite; cine_lancer(camp.mission == 6 ? LUTTE_C : LUTTE, 3, lu_fin); cine_noir = 1; }

/* ================================================================ Patrick au volant */
#define VO_L 3.3f            /* demi-largeur de la route */
#define VO_BORD 4.7f         /* au-delà : talus et arbres, le camion cogne */
#define VO_VMAX 12.5f        /* m/s : le temps de voir venir les virages */
#define VO_EPAVES 7   /* la dernière est le barrage : un camion du M23 en travers */
#define BARRAGE_S 1480.0f
static const float EPAVES_M6[VO_EPAVES][2] = {{540, 1.6f}, {650, -1.7f}, {905, 1.6f}, {1040, -1.7f}, {1190, 1.6f}, {1335, -1.7f}, {BARRAGE_S, -1.7f}};   /* véhicules brûlés en travers : distance sur la route, côté (gauche +) */
static const float (*EPAVES)[2] = EPAVES_M6; static int vo_nep = VO_EPAVES;   /* 26/12 : chaque route a ses obstacles */
static float vo_lat, vo_rel, vo_v, vo_pv, vo_choc, vo_cam[3], vo_aide; static int vo_cam_ok;
static int m6_ph; static int m6_barrage; static float m6_spawn; static int m6_motos_lancees; static Engin *m6_pk; static Perso *m6_kal; static int m6_corde; static float m6_tir_cd, m6_s0;
#define M6_REPRISE 440.0f
static void route_pos(float s, float lat, float *x, float *z, float *a) {
	float x0, z0, x1, z1, b; chemin_pos(0, s - 3, &x0, &z0, &b); chemin_pos(0, s + 3, &x1, &z1, &b); float c = atan2f(x1 - x0, z1 - z0); chemin_pos(0, s, x, z, &b);
	*x += cosf(c) * lat; *z -= sinf(c) * lat; if (a) *a = c;
}
static void volant_placer(void) {
	float a; route_pos(vo_s, vo_lat, &conv->x, &conv->z, &a); conv->a = a + vo_rel; conv->s = vo_s; conv->v = vo_v; conv->chemin = -1;
	conv->y = monde_sol(conv->x, conv->z) + (vo_v > 0.5f ? sinf(conv->t * 11) * 0.025f : 0);
	patrick->x = patrick->ox = conv->x; patrick->z = patrick->oz = conv->z; patrick->y = conv->y + PLATEAU_Y; patrick->a = conv->a; patrick->vit = 0; patrick->acc = 0;
}
static void volant_prendre(float s, float v) { k12_volant = 1; vo_s = s; vo_lat = 0; vo_rel = 0; vo_v = v; vo_choc = 0; vo_cam_ok = 0; vo_aide = 9; conv->roul = 0; volant_placer(); }
static int annoncer_camion(void) { annoncer("Le camion est détruit.", 4); return 1; }
static void volant_degats(float d) {   /* balles et chocs : c'est le camion qui encaisse */
	if (cine_actif) return;
#ifdef TEST_INVULN
	d *= 0.05f;
#endif
	if (vo_s < m6_s0 + 25) d *= 0.4f;   /* le temps de comprendre les commandes */
	static const float encaisse[3] = {0.75f, 0.8f, 0.95f}; d *= encaisse[difficulte < 0 ? 0 : difficulte > 2 ? 2 : difficulte];   /* 24/12 : la poursuite dure plus longtemps, le camion doit tenir */
	vo_pv -= d; if (vo_pv <= 0 && annoncer_camion() && patrick->etat != E_MORT) { vo_pv = 0; k12_volant = 0; conv->detruit = 1; ennemi_explose = 1; exploser(conv->x, conv->y + 1, conv->z); ennemi_explose = 0; patrick->k_invuln = 0; blesser(patrick, 999, conv->x, conv->z); patrick->etat = E_MORT; }
}
#define ACC_AVANT 78.0f   /* distance entre l'accident et le bout de la route */
#include "convoi.c"
static void k12_conduire(const SceCtrlData *pad, float dt) {
	float st = (pad->Lx - 128) / 128.0f, sy = (pad->Ly - 128) / 128.0f; if (fabsf(st) < 0.22f) st = 0; else st = (st > 0 ? st - 0.22f : st + 0.22f) / 0.78f;
	int gaz = (pad->Buttons & (PSP_CTRL_RTRIGGER | PSP_CTRL_CROSS)) || sy < -0.45f, frein = (pad->Buttons & (PSP_CTRL_LTRIGGER | PSP_CTRL_SQUARE)) || sy > 0.6f;
#ifdef TEST_AUTO
	{ gaz = vo_v < 11; frein = 0; float but = 0; for (int i = 0; i < vo_nep; i++) if (EPAVES[i][0] > vo_s - 5 && EPAVES[i][0] < vo_s + 34) but = EPAVES[i][1] > 0 ? -1.8f : 1.8f; float voulu = (but - vo_lat) * 0.12f; if (voulu > 0.3f) voulu = 0.3f; if (voulu < -0.3f) voulu = -0.3f; st = (vo_rel - voulu) * 4; if (st > 1) st = 1; if (st < -1) st = -1; }
#endif
#ifdef TEST_IA
	{ static float tl; if ((tl += dt) > 2) { tl = 0; FILE *f = fopen("ms0:/volant.txt", "a"); if (f) { fprintf(f, "s=%.0f lat=%.1f v=%.1f pv=%.0f motos=%d ips=%.0f tris=%d+%d\n", vo_s, vo_lat, vo_v, vo_pv, moto_vivantes(), ips_lisse, monde_stat_tris, perso_stat_tris); fclose(f); } } }
#endif
	if (vo_aide > 0 && (vo_v > 3 || k12_ligne < 0)) vo_aide -= dt;
	float vm = fabsf(vo_lat) > VO_L - 0.6f ? 7.0f : VO_VMAX;
	if (frein) vo_v -= 9 * dt; else if (gaz && vo_v < vm) vo_v += (5.2f - vo_v * 0.22f) * dt; else vo_v -= 1.6f * dt;
	if (vo_v > vm) vo_v -= 7 * dt; if (vo_v < 0) vo_v = 0;
	if (vo_choc > 0) vo_choc -= dt;
	float x, z, a0, a1, ds = vo_v * cosf(vo_rel) * dt; route_pos(vo_s, 0, &x, &z, &a0); route_pos(vo_s + ds, 0, &x, &z, &a1);
	/* le virage écarte le camion : le joueur doit braquer ; une part est aidée, sinon c'est injouable au doigt */
	vo_rel -= ecart_angle(a0, a1) * 0.62f; vo_rel -= st * 0.95f * (vo_v > 5 ? 1 : vo_v / 5) * dt; if (st == 0) vo_rel *= 1 - 1.1f * dt;
	if (vo_rel > 0.65f) vo_rel = 0.65f; if (vo_rel < -0.65f) vo_rel = -0.65f;
	float lat0 = vo_lat; vo_lat += vo_v * sinf(vo_rel) * dt; vo_s += ds;
	conv->roul += (st * 0.035f * vo_v / VO_VMAX + (fabsf(vo_lat) > VO_L - 0.6f ? sinf(conv->t * 17) * 0.02f : 0) - conv->roul) * (dt * 5 > 1 ? 1 : dt * 5);
	if (fabsf(vo_lat) > VO_BORD) {   /* le talus */
		vo_lat = vo_lat > 0 ? VO_BORD : -VO_BORD; if (vo_v > 5 && vo_choc <= 0) { volant_degats(vo_v * 0.5f); vo_choc = 0.8f; secousse = 0.7f; son_jouer(SON_IMPACT, 0.9f, 0); }
		vo_rel = -vo_rel * 0.4f - (vo_lat > 0 ? 0.08f : -0.08f); vo_v *= 0.72f;
	}
	for (int i = 0; i < vo_nep; i++) {   /* épaves : on passe à côté, ou on les pousse en perdant de la vitesse */
		float es = EPAVES[i][0] - vo_s, el = vo_lat - EPAVES[i][1]; if (es < -3.0f || es > 5.0f || fabsf(el) > 2.0f) continue;
		if (fabsf(lat0 - EPAVES[i][1]) > 2.0f && es < 3.6f) { vo_lat = lat0; vo_rel = 0; continue; }
		if (vo_choc <= 0 && vo_v > 2.5f) { volant_degats(vo_v * 1.5f); vo_choc = 1.2f; secousse = 1.0f; son_jouer(SON_BOUM, 0.5f, 0); }
		vo_s -= ds; vo_v *= 0.4f; vo_lat += (EPAVES[i][1] > 0 ? -2.2f : 2.2f) * dt; vo_rel *= 0.5f;
	}
	if (cv[0] && cv[0]->s - vo_s < 8.4f && fabsf(cv[0]->lat - vo_lat) < 2.4f) { vo_s = cv[0]->s - 8.4f; if (vo_v > cv[0]->v) vo_v = cv[0]->v; }   /* on ne traverse pas le camion de devant */
	conv->roue += vo_v * dt / 3.45f;
	for (int i = 0; i < MAX_ENGINS; i++) {   /* une moto trop près : le camion l'écrase contre le bas-côté */
		Engin *m = &engins[i]; if (!m->actif || m->type != EN_MOTO || m->detruit || m->t < 1) continue;
		if (fabsf(m->s - vo_s) < 3.9f && fabsf(m->lat - vo_lat) < 1.55f) { m->pv = 0; secousse = 0.4f; son_jouer(SON_BOUM, 0.35f, 0); if (son_existe(SON_CRI2)) son_jouer(SON_CRI2, 0.5f, 0); }
	}
	volant_placer();
}
static void volant_camera(float dt, float *e, float *c) {   /* derrière et au-dessus, toujours au-dessus de la route : aucun arbre ne passe devant */
	float x, z, a, tx, tz; route_pos(vo_s - 9.5f, vo_lat * 0.75f, &x, &z, &a); float y = monde_sol(x, z) + 4.7f, s = conv->y + 3.9f; if (y < s) y = s;
	if (!vo_cam_ok) { vo_cam[0] = x; vo_cam[1] = y; vo_cam[2] = z; vo_cam_ok = 1; }
	float k = dt * 7 > 1 ? 1 : dt * 7; vo_cam[0] += (x - vo_cam[0]) * k; vo_cam[1] += (y - vo_cam[1]) * k * 0.5f; vo_cam[2] += (z - vo_cam[2]) * k;
	route_pos(vo_s + 9, vo_lat * 0.4f, &tx, &tz, &a); for (int i = 0; i < 3; i++) e[i] = vo_cam[i]; c[0] = tx; c[1] = conv->y + 1.2f; c[2] = tz;
}
static void volant_hud(void) {
	if (!k12_volant) return; char b[48];
	hud_rect(168, 226, 144, 32, 0x80000000); hud_texte(176, 228, "CAMION", 1, 0xffd0d0d0, 0); sprintf(b, "%d km/h", (int)(vo_v * 3.6f)); hud_texte(304, 228, b, 1, 0xffffffff, 2);
	float k = vo_pv / 100; u32 c = k > 0.5f ? 0xff80c8a0 : k > 0.25f ? 0xff4cb0e8 : 0xff4c54ff; hud_rect(176, 247, 128, 5, 0x60ffffff); hud_rect(176, 247, (int)(128 * k), 5, c);
	#ifdef PORTABLE
	static const char *const aide[3][2] = {{"Q et D : tourner      Z : accélérer", "S : freiner      Pousse leurs camions !"}, {"Pouce gauche : tourner      GAZ : accélérer", "FREIN : ralentir      Pousse leurs camions !"}, {"Stick : tourner      RT : accélérer", "LT : freiner      Pousse leurs camions !"}};
	if (vo_aide > 0) { const char *const *a = aide[port_appareil()]; hud_rect(96, 184, 288, 36, 0x90000000); hud_texte_brut(240, 187, a[0], 1, 0xffffffff, 1); hud_texte_brut(240, 202, a[1], 1, 0xffffffff, 1); }
#else
	if (vo_aide > 0) { hud_rect(96, 184, 288, 36, 0x90000000); hud_texte(240, 187, "Stick : tourner      R ou X : accélérer", 1, 0xffffffff, 1); hud_texte(240, 202, "L ou Carré : freiner   Pousse leurs camions !", 1, 0xffffffff, 1); }
#endif
}
/* les hommes du plateau tirent sur ce qui suit le camion */
static void m6_tireurs(float dt) {
	if ((m6_tir_cd -= dt) > 0) return; m6_tir_cd = 0.10f + (alea() < 0.3f ? 0.8f + alea() : 0);
	static Engin *c; static int coups; if (coups <= 0 || !c || !engin_ennemi(c)) { c = 0; coups = 4; int d0 = rand() % MAX_ENGINS; for (int i = 0; i < MAX_ENGINS && !c; i++) { Engin *e = &engins[(i + d0) % MAX_ENGINS]; if (engin_ennemi(e) && fabsf(e->s - vo_s) < 48) c = e; } } coups--; if (!c) return;
	int noms[4] = {N_JOEL, N_BAHATI, N_TSHIBANGU, N_MWAMBA}; Perso *p = k12_nomme(camp.mission == 16 ? (rand() & 1 ? N_JOEL : N_MAKWALA) : noms[rand() & 3]); if (!p || !p->k_mont) return;
	p->k_ma = angle_vers(c->x - p->x, c->z - p->z) - conv->a; float x, y, z; bouche(p, &x, &y, &z); int ok = alea() < 0.22f;
	ajouter_trace(x, y, z, c->x + (ok ? 0 : (alea() - 0.5f) * 3), c->y + 0.9f, c->z + (ok ? 0 : (alea() - 0.5f) * 3), 0xa060c0a0); son_jouer(SON_TIR, 0.35f, 0); if (ok) { c->pv -= c->type == EN_MOTO ? 30 : c->role ? 16 : 8; impact(c->x, c->y + 0.9f, c->z, c->type == EN_MOTO); }
}

/* ================================================================ mission 06 : la poursuite, Kalume, le volant, l'accident, l'église */
#define FORET_X (-70.0f)   /* derrière l'église */
#define FORET_Z 131.0f
#define EGLISE_FOND 113.0f   /* mur du fond de l'église : z = 110,5 */
static int dans_la_foret(void) { return patrick->z > EGLISE_FOND && (zone(FORET_X, FORET_Z, 13) || monde_troncs(patrick->x, patrick->z, 14) >= 5); }
static void m6_passagers(void) {   /* tout le monde sur le plateau, les enfants couchés contre la cabine */
	enfants_plateau();
	static const struct { int nom; float x, z; } P[8] = {{N_MERVEILLE, -0.75f, -0.6f}, {N_JUNIOR, 0.75f, -0.65f}, {N_GRACE, -0.25f, -0.5f}, {N_MAKWALA, -0.9f, -1.9f}, {N_JOEL, 0.9f, -1.9f}, {N_BAHATI, -0.8f, -2.7f}, {N_TSHIBANGU, 0.8f, -2.7f}, {N_MWAMBA, 0, -3.2f}};
	for (int i = 0; i < 8; i++) { Perso *p = k12_nomme(P[i].nom); if (!p) p = i < 3 ? 0 : k12_fardc(conv->x, conv->z, 0, P[i].nom, 1); if (!p) continue; monter(p, conv, P[i].x, P[i].z); p->k_terre = 0; p->k_sfin = i < 3 ? c_peur(p) : cs_fardc.tir; p->acc = 0; }
}
static void m6_m23_route(float s, int n, float disp) { float x, z, a; for (int k = 0; k < n; k++) { route_pos(s - (k / 3) * 5, ((k % 3) - 1) * 3.4f, &x, &z, &a); Perso *q = k12_m23(x + (alea() - 0.5f) * disp, z + (alea() - 0.5f) * disp, a, 1); if (k % 4 == 3) a_la_machette(q); } }
static void m6_moto(float s) { for (int i = 0; i < MAX_ENGINS; i++) { Engin *e = &engins[i]; if (e->actif && e->type == EN_MOTO && e->detruit && e->s < s - 10) e->actif = 0; } Engin *m = k12_engin(EN_MOTO, conv->x, conv->z, conv->a); if (m) { m->chemin = 0; m->s = s; m->v = conv->v + 4; m->tir_cd = 2; route_pos(s, 0, &m->x, &m->z, &m->a); nb_m23_total++; m6_motos_lancees++; } }
static void m6_retirer_motos(void) { for (int i = 0; i < MAX_ENGINS; i++) if (engins[i].actif && engins[i].type == EN_MOTO && !engins[i].detruit) engins[i].actif = 0; cm_retirer(); }
static void m6_retirer_m23(void) { for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_M23 && persos[i].etat != E_MORT && !persos[i].k_mont) k12_retirer(&persos[i]); }

/* ---- le chauffeur est mort, Kalume reste */
static void m6_c1(float t, float T, int d) {   /* tout le monde descend ; Kalume ne peut plus courir */
	if (d) {
		k12_rail = 0; float x, z;
		engin_local(conv, 3.7f, -1.4f, &x, &z); patrick->x = x; patrick->z = z; monde_pousser(&patrick->x, &patrick->z, 0.5f); patrick->y = monde_sol(patrick->x, patrick->z);
		for (int i = 0; i < nb_persos; i++) { Perso *p = &persos[i]; if (p->k_mont != engin_num(conv) + 1) continue; float lx = 2.3f + (p->k_mx + 1.0f) * 0.9f, lz = p->k_mz - 0.6f; engin_local(conv, lx, lz, &x, &z); p->k_mont = 0; p->x = x; p->z = z; monde_pousser(&p->x, &p->z, 0.4f); p->y = monde_sol(p->x, p->z); scr_tenir(p, c_att(p)); }
		static const int noms[4] = {N_MAKWALA, N_BAHATI, N_TSHIBANGU, N_MWAMBA};
		for (int i = 0; i < 4; i++) { engin_local(conv, 2.0f + (i & 1) * 1.4f, 3.5f + (i >> 1) * 1.4f, &x, &z); Perso *f = k12_fardc(x, z, conv->a, noms[i], 1); scr_tenir(f, cs_fardc.arme); }
		engin_local(conv, -2.4f, 2.6f, &x, &z); Perso *c = k12_fardc(x, z, conv->a + 1.2f, 0, 0); if (c) { blesser(c, 999, x + 1, z); c->t = 5; c->melange = 0; }   /* le chauffeur, tombé de sa cabine */
		m6_kal = k12_nomme(N_KALUME); if (m6_kal) { engin_local(conv, 3.0f, -4.7f, &x, &z); m6_kal->x = x; m6_kal->z = z; m6_kal->y = monde_sol(x, z); scr_tenir(m6_kal, cs_fardc.touche); scr_regarder(m6_kal, patrick->x, patrick->z); }
		scr_tenir(patrick, cs_patrick.arme);
	}
	Perso *m = k12_nomme(N_MAKWALA); if (m) { scr_regarder(patrick, m->x, m->z); scr_regarder(m, patrick->x, patrick->z); m4_sur(patrick, m); }
}
static void m6_c1b(float t, float T, int d) { if (!m6_kal) return; scr_regarder(patrick, m6_kal->x, m6_kal->z); m4_sur(patrick, m6_kal); }
static void m6_c2(float t, float T, int d) { if (m6_kal) m4_sur(m6_kal, patrick); }
static void m6_c3(float t, float T, int d) {   /* gros plan lent sur Kalume, du regard de Patrick */
	if (!m6_kal) return; float k = lisse(t / T);
	float dx = m6_kal->x - patrick->x, dz = m6_kal->z - patrick->z, l = sqrtf(dx * dx + dz * dz) + 0.01f; dx /= l; dz /= l;
	float r = 0.3f + k * (l > 2.6f ? l - 2.3f : 0.3f);
	if (d) scr_regarder(m6_kal, patrick->x, patrick->z);
	cine_cam(patrick->x + dx * r + dz * 0.25f, patrick->y + 1.55f, patrick->z + dz * r - dx * 0.25f, m6_kal->x, m6_kal->y + 1.35f, m6_kal->z);
}
static void m6_c4(float t, float T, int d) {   /* les enfants le regardent */
	Perso *g = k12_nomme(N_GRACE); if (!g || !m6_kal) return; if (d) scr_regarder(g, m6_kal->x, m6_kal->z);
	float dx = m6_kal->x - g->x, dz = m6_kal->z - g->z, l = sqrtf(dx * dx + dz * dz) + 0.01f;
	float r = l > 4.4f ? 3.6f : l - 0.8f; if (r < 1.8f) r = 1.8f;   /* 24/12 : ils sont sept, on recule pour les voir tous */
	cine_cam(g->x + dx / l * r, g->y + 1.55f, g->z + dz / l * r, g->x, g->y + 0.8f, g->z);
}
static void m6_c5(float t, float T, int d) {   /* « Je m'appelle Kalume ! » : il se retourne vers la route */
	if (!m6_kal) return;
	if (d) { float x, z; engin_local(conv, -0.6f, -5.6f, &x, &z); scr_aller(m6_kal, x, z, 1.0f); m6_kal->k_sfin = cs_fardc.tir; }
	if (t > 1.5f) m6_kal->a = conv->a + 3.14f;
	float x, z; engin_local(conv, 3.5f, -9.0f, &x, &z); cine_cam_sol(x, 1.3f, z, m6_kal->x, 1.4f, m6_kal->z);
}
static void m6_c6(float t, float T, int d) {   /* « Montez tous ! » : ils courent au plateau, Patrick à la cabine */
	float x, z;
	if (d) { for (int i = 0; i < nb_persos; i++) { Perso *p = &persos[i]; if (p->etat != E_SCRIPT || p->k_mont || p == m6_kal || p == patrick || p->x > 4000) continue; engin_local(conv, 1.2f, -4.4f, &x, &z); scr_aller(p, x, z, 3.0f); } engin_local(conv, 1.9f, 2.2f, &x, &z); scr_aller(patrick, x, z, 3.2f); }
	engin_local(conv, 7.0f, 6.5f, &x, &z); cine_cam_sol(x, 2.4f + t * 0.3f, z, conv->x, 1.3f, conv->z);
}
static void m6_depart(float s) {   /* le jeu reprend : Patrick conduit, Kalume tire derrière, les M23 arrivent */
	float x, z;
	m6_passagers(); m6_s0 = s; m6_ph = 0; vo_pv = 100; m6_corde = 0; m6_pk = 0; lu_fait = 0; m6_motos_lancees = 0; m6_spawn = 5; volant_prendre(s, 0);
	if (!m6_kal) m6_kal = k12_fardc(conv->x, conv->z, 0, N_KALUME, 1);
	if (m6_kal) { route_pos(s - 6.5f, 0.6f, &x, &z, 0); m8_poser(m6_kal, x, z, conv->a + PI); m6_kal->etat = E_ALERTE; m6_kal->ox = x; m6_kal->oz = z; m6_kal->bx = conv->a + PI; m6_kal->k_suit = 0; m6_kal->k_heros = 1; m6_kal->k_mont = 0; }
	cm_lances = cm_dits = 0; cm_pause = 0; m6_barrage = 0; m6_m23_route(s - 50, 7, 3); k12_objectif(R_F6_OBJ1); k12_dire_ensuite(R_F6_8);
}
static void m6_cine_fin(void) { m6_depart(conv->s); k12_point(2); }
static const Plan M6_CINE[] = {
	{R_F6_1, 2.8f, m6_c1}, {R_S1_1, 2.5f, m6_c1b}, {R_S1_2, 2.0f, m6_c2}, {R_S1_3, 2.2f, m6_c3}, {R_S1_4, 2.5f, m6_c3}, {R_S1_5, 3.0f, m6_c4}, {R_S1_6, 2.5f, m6_c5}, {R_F6_2, 2.6f, m6_c6},
};
/* ---- Kalume traîné par la voiture du M23 : elle roule derrière le camion, il est attaché par les pieds */
#define TR_L 7.6f   /* de l'axe du pick-up à son corps */
static float tr_sec; static int tr_n;
static void m6_trainer(float t) {   /* place le corps derrière le pick-up, sur la route, avec les secousses et le sang */
	if (!m6_kal || !m6_pk) return; Perso *p = m6_kal; float x, z, a, x2, z2; route_pos(m6_pk->s - TR_L, sinf(t * 1.9f) * 0.75f, &x, &z, &a); engin_local(m6_pk, 0, -2.4f, &x2, &z2);
	float b = fabsf(sinf(t * 9.0f)) * 0.07f + (sinf(t * 2.7f) > 0.92f ? 0.16f : 0); p->x = p->ox = x; p->z = p->oz = z; p->y = monde_sol(x, z) + 0.02f + b; p->a = angle_vers(x2 - x, z2 - z) + sinf(t * 7.3f) * 0.07f;
	p->etat = E_SCRIPT; p->bx = x; p->bz = z; p->k_sv = 0; p->clip = p->k_sfin = p->k_sclip = cl_sol; p->melange = 0; p->t = 2.6f + 0.9f * (0.5f + 0.5f * sinf(t * 5.1f)) + 0.35f * sinf(t * 11.7f);
	tr_sec += m6_pk->v / 60; while (tr_sec > 0.55f) { tr_sec -= 0.55f; tr_n++; tacher(x + (alea() - 0.5f) * 0.35f, z + (alea() - 0.5f) * 0.35f, 0.10f + alea() * 0.13f); if (tr_n & 1) feu_poussiere(x, monde_sol(x, z) - 0.1f, z, sinf(a) * 1.2f, cosf(a) * 1.2f, 0x7090a4); if (tr_n % 5 == 0) gicler(x, p->y + 0.2f, z, -sinf(a), -cosf(a), 6, 1.2f); }
}
static void m6_corde_dessiner(void) {   /* la corde, du pare-chocs aux chevilles : une bande croisée */
	if (!m6_corde || !m6_kal || !m6_pk || m6_kal->x > 4000) return; float ax, az, s = sinf(m6_kal->a), c = cosf(m6_kal->a), b[3] = {m6_kal->x + s * 0.86f, m6_kal->y + 0.16f, m6_kal->z + c * 0.86f}; engin_local(m6_pk, 0, -2.3f, &ax, &az); float ay = m6_pk->y + 0.62f;
	SommetC *v = sceGuGetMemory(12 * sizeof(SommetC)); int k = 0; u32 co = 0xff5a7c98;
	for (int q = 0; q < 2; q++) { float ux = q ? 0 : c * 0.022f, uy = q ? 0.022f : 0, uz = q ? 0 : -s * 0.022f; SommetC A = {co, ax - ux, ay - uy, az - uz}, B = {co, ax + ux, ay + uy, az + uz}, C = {co, b[0] - ux, b[1] - uy, b[2] - uz}, D = {co, b[0] + ux, b[1] + uy, b[2] + uz}; v[k++] = A; v[k++] = B; v[k++] = C; v[k++] = B; v[k++] = D; v[k++] = C; }
	sceGuDisable(GU_LIGHTING); sceGuDisable(GU_TEXTURE_2D); sceGuDisable(GU_CULL_FACE); sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); sceGumUpdateMatrix(); sceGuDrawArray(GU_TRIANGLES, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D, k, 0, v); sceGuEnable(GU_CULL_FACE); sceGuEnable(GU_LIGHTING);
}
static float tr_t, tr_cam[3];
static void m6_t1(float t, float T, int d) {   /* au bord de la route : la voiture passe, puis lui */
	if (d) {
		m6_retirer_m23(); m6_retirer_motos(); conv->chemin = 0; conv->v = 10.5f; if (m6_pk) { m6_pk->s = vo_s - 55; m6_pk->v = 10.5f; m6_pk->chemin = 0; route_pos(m6_pk->s, 0, &m6_pk->x, &m6_pk->z, &m6_pk->a); }
		ami_charger(); m6_corde = 1; tr_t = 0; tr_sec = 0; if (m6_kal && m7_de_pres()) { m6_kal->m = ami_modele(m6_kal); visage_larmes(m6_kal->m, 1); }
		route_pos(vo_s - 55 + 27, 3.1f, &tr_cam[0], &tr_cam[2], 0);
	}
	if (t > T + 0.5f) return; tr_t += 1 / 60.0f; m6_trainer(tr_t);
	if (EV(1.5f)) son_jouer(SON_KALUME0, 1, 0); if (EV(0.4f) || EV(0.55f) || EV(0.7f) || EV(2.0f) || EV(2.12f)) k12_trace_son(m6_pk->x, m6_pk->z, 1);
	float k = lisse((t - 1.2f) / 1.3f), x = m6_pk->x + (m6_kal->x - m6_pk->x) * k, z = m6_pk->z + (m6_kal->z - m6_pk->z) * k; fov = 55; cine_cam_sol(tr_cam[0], 0.75f, tr_cam[2], x, 0.95f - 0.6f * k, z); cine_noir = 1 - lisse(t / 0.25f);
}
static void m6_t2(float t, float T, int d) {   /* tout près, à sa vitesse : il hurle, la terre lui arrache le dos */
	if (t > T + 0.5f) return; tr_t += 1 / 60.0f; m6_trainer(tr_t);
	if (EV(0.35f)) son_jouer(SON_KALUME1, 1, 0); if (EV(2.1f)) son_jouer(SON_GEMI, 1, 0); static const float b[4] = {0.8f, 1.5f, 2.3f, 3.1f}; for (int i = 0; i < 4; i++) if (EV(b[i])) { son_jouer(SON_IMPACT, 0.6f, 0); ami_choc(m6_kal); }
	float k = lisse(t / T), c = cosf(m6_kal->a), s = sinf(m6_kal->a), l = 1.75f - 0.35f * k, r = -0.9f - 0.5f * k, x = m6_kal->x + c * l + s * r, z = m6_kal->z - s * l + c * r; fov = 55;
	cine_cam(x, monde_sol(x, z) + 0.95f + sinf(t * 31) * 0.012f, z, m6_kal->x - s * 0.45f, m6_kal->y + 0.15f, m6_kal->z - c * 0.45f);
}
static void m6_t3(float t, float T, int d) {   /* la voiture s'éloigne ; il ne crie plus, il reste la trace */
	if (d) { route_pos(m6_pk->s - 13, -1.3f, &tr_cam[0], &tr_cam[2], 0); }
	if (t > T + 0.5f) return; tr_t += 1 / 60.0f; m6_trainer(tr_t); if (m6_kal) m6_kal->t = 5.8f;
	fov = 50; cine_cam_sol(tr_cam[0], 0.85f, tr_cam[2], m6_kal->x, 0.5f, m6_kal->z); cine_noir = lisse((t - T + 0.6f) / 0.6f);
}
static void m6_t_fin(void) {
	fov = 55; m6_corde = 0; if (m6_kal) { k12_retirer(m6_kal); m6_kal = 0; } float s = conv->s; if (s < vo_s) s = vo_s;
	if (m6_pk) { m6_pk->s = s - 42; m6_pk->tir_cd = 3; } volant_prendre(s, 9); vo_aide = 0; m6_ph = 3; m6_spawn = 4;
	m6_mi = s; if (vo_pv < 80) vo_pv = 80; k12_point(2);
}
static const Plan M6_TRAINE[] = { {R_F6_4, 3.6f, m6_t1}, {-1, 3.9f, m6_t2}, {R_F6_5, 2.6f, m6_t3} };
/* ---- l'accident : un pneu éclate, le camion quitte la route et s'écrase contre un arbre, en vue de l'église */
static float acc_cote = 1, acc_x, acc_z, acc_a, acc_dx, acc_dz, acc_da;
static void m6_place_accident(void) {   /* toujours le même arbre : la reprise à pied retrouve le camion au même endroit */
	float x, z, a, tx, tz; route_pos(chemin_long(0) - ACC_AVANT + 15, -7.5f, &x, &z, &a); if (!monde_tronc_proche(x, z, 9, &tx, &tz)) { tx = x; tz = z; }
	route_pos(chemin_long(0) - ACC_AVANT, 0, &x, &z, &a); float b = angle_vers(tx - x, tz - z); acc_a = b; acc_x = tx - sinf(b) * 4.3f; acc_z = tz - cosf(b) * 4.3f;
}
static void m6_epave(void) { conv->chemin = -1; conv->v = 0; conv->x = acc_x; conv->z = acc_z; conv->a = acc_a; conv->roul = 0.16f; conv->y = monde_sol(acc_x, acc_z) - 0.05f; conv->s = -500; }
static void m6_fumee(void) { float x, z; engin_local(conv, 0, 2.9f, &x, &z); if (rand() % 5 == 0) feu_poussiere(x, conv->y + 1.5f, z, 0.2f, 0.2f, 0x303438); }
static void m6_a1(float t, float T, int d) {   /* le coup de feu, le pneu, les roues qui chassent */
	if (d) { k12_volant = 1; acc_dx = conv->x; acc_dz = conv->z; acc_da = conv->a; conv->chemin = -1; conv->v = 0; m6_retirer_motos(); m6_place_accident(); if (m6_pk) { m6_pk->v = 0; m6_pk->s = chemin_long(0) - ACC_AVANT - 62; route_pos(m6_pk->s, 0, &m6_pk->x, &m6_pk->z, &m6_pk->a); } }
	if (t > T + 0.5f) return;
	if (EV(0.25f)) { son_jouer(SON_TIR_LOIN, 1, 0); } if (EV(0.4f)) { float x, z; engin_local(conv, -1.0f, 2.2f, &x, &z); impact(x, conv->y + 0.4f, z, 0); son_jouer(SON_BOUM, 0.6f, 0); secousse = 0.8f; }
	float u = t / 2.2f; if (u > 1) u = 1; float w = u * u * 0.35f + u * 0.65f; conv->x = acc_dx + (acc_x - acc_dx) * w; conv->z = acc_dz + (acc_z - acc_dz) * w; float av = sinf(u * 9) * 0.22f * (1 - u); conv->a = acc_da + ecart_angle(acc_da, acc_a) * lisse(u * 1.3f) + av; conv->y = monde_sol(conv->x, conv->z) + fabsf(sinf(t * 13)) * 0.06f; conv->roul = av * 0.4f + 0.16f * u; conv->roue += 11.0f / 60 / 3.45f;
	patrick->x = conv->x; patrick->z = conv->z; if (t > 0.4f && rand() % 3 == 0) { float x, z; engin_local(conv, -1, 1.5f, &x, &z); feu_poussiere(x, monde_sol(x, z), z, 0, 0, 0x7090a4); }
	float s = sinf(acc_a), c = cosf(acc_a), k = lisse(t / 1.0f);   /* d'abord derrière, puis de côté, pour voir le choc arriver */
	float ex = acc_dx - sinf(acc_da) * 9 * (1 - k) + (acc_x + c * 8.5f + s * 1.0f - acc_dx) * k, ez = acc_dz - cosf(acc_da) * 9 * (1 - k) + (acc_z - s * 8.5f + c * 1.0f - acc_dz) * k; cine_cam_sol(ex, 4.2f - 2.4f * k, ez, conv->x, 1.4f, conv->z); fov = 60;
}
static void m6_a2(float t, float T, int d) {   /* le choc, puis le noir */
	if (d) { convoi_retirer(); m6_epave(); son_jouer(SON_BOUM, 1, 0); son_jouer(SON_IMPACT, 1, 0); secousse = 1.6f; for (int i = 0; i < 6; i++) { float x, z; engin_local(conv, (alea() - 0.5f) * 2, 3.2f, &x, &z); impact(x, conv->y + 1, z, 0); feu_poussiere(x, conv->y + 0.5f, z, (alea() - 0.5f) * 3, (alea() - 0.5f) * 3, 0x606870); } }
	if (t > T + 0.5f) return; cine_noir = t > 0.22f ? 1 : 0; static const float b[3] = {0.9f, 1.6f, 2.3f}; for (int i = 0; i < 3; i++) if (EV(b[i])) son_jouer(SON_COEUR, 0.9f, 0);
}
static void m6_debout(void) {   /* tout le monde hors du camion, du côté de l'église (sinon le camion bouche la vue) */
	float x, z, x2, z2, c; int k = 0; k12_volant = 0; engin_local(conv, 3, 0, &x, &z); engin_local(conv, -3, 0, &x2, &z2); c = (x + 58) * (x + 58) + (z - 70) * (z - 70) < (x2 + 58) * (x2 + 58) + (z2 - 70) * (z2 - 70) ? 1 : -1; acc_cote = c;
	for (int i = 0; i < nb_persos; i++) { Perso *p = &persos[i]; if (p->k_mont != engin_num(conv) + 1 || p->type == T_M23) continue; p->k_mont = 0; engin_local(conv, c * (2.9f + (k % 3) * 1.1f), -2.6f + (k / 3) * 1.7f, &x, &z); k++; m8_poser(p, x, z, acc_a); scr_tenir(p, c_att(p)); }
	engin_local(conv, c * 3.4f, 2.8f, &x, &z); m8_poser(patrick, x, z, acc_a); patrick->k_mont = 0; scr_tenir(patrick, cs_patrick.arme);
}
static void m6_a3(float t, float T, int d) {   /* par ses yeux : couché, l'image revient, le camion fume */
	if (d) { m6_debout(); for (int i = 0; i < nb_persos; i++) if (persos[i].k_nom >= N_MAKWALA && persos[i].etat != E_MORT && persos[i].x < 4000) scr_regarder(&persos[i], patrick->x, patrick->z); }
	if (t > T + 0.5f) return; m6_fumee(); float k = lisse((t - 0.8f) / 1.8f); plan_proche = 0.2f; roulis = 0.55f * (1 - k) + sinf(t * 2.1f) * 0.05f; fov = 66;
	Perso *m = k12_nomme(N_MAKWALA); float x, z; engin_local(conv, acc_cote * 5.6f, 5.4f, &x, &z); cine_cam_sol(x, 0.4f + 0.95f * k, z, m ? m->x : conv->x, 1.0f, m ? m->z : conv->z); cine_noir = 1 - 0.95f * lisse(t / 1.6f) * (0.75f + 0.25f * sinf(t * 5)); if (t > 2.2f) cine_noir = 0;
}
static void m6_a4(float t, float T, int d) {   /* « Derrière l'église ! » : l'église au fond, ils partent */
	if (d) { roulis = 0; plan_proche = 0.3f; scr_regarder(patrick, -62, 84); for (int i = 0; i < nb_persos; i++) { Perso *p = &persos[i]; if (p->etat != E_SCRIPT || p == patrick || p->x > 4000 || p->k_mont || p->type == T_M23) continue; scr_aller(p, p->x + (-58 - p->x) * 0.25f, p->z + (70 - p->z) * 0.25f, 3.2f); } }
	if (t > T + 0.5f) return; m6_fumee(); cine_noir = 0; float ux = -62 - patrick->x, uz = 84 - patrick->z, l = sqrtf(ux * ux + uz * uz); ux /= l; uz /= l; fov = 55;   /* par-dessus l'épaule de Patrick : les siens courent, l'église au fond */
	cine_cam_sol(patrick->x - ux * 1.9f - uz * 0.75f, 1.75f, patrick->z - uz * 1.9f + ux * 0.75f, patrick->x + ux * 30, 3.0f, patrick->z + uz * 30);
}
static void m6_a_pied(void) {
	fov = 55; roulis = 0; plan_proche = 0.3f; k12_volant = 0; m6_corde = 0;
	for (int i = 0; i < nb_persos; i++) {
		Perso *p = &persos[i]; if (p->x > 4000 || p->etat == E_MORT || p->k_mont) continue;
		if (p->k_nom >= N_MERVEILLE && p->k_nom <= N_GRACE) { p->k_prot = 1; k12_suivre(p, p->k_nom); } else if (p->k_pote) k12_suivre(p, 3 + p->k_pote); else if (p->type == T_FARDC) { p->etat = E_ALERTE; p->k_suit = 4 + p->k_nom; }
	}
	patrick->a = angle_vers(-52 - patrick->x, 70 - patrick->z); m6_m23_route(chemin_long(0) - ACC_AVANT - 48, 6, 4); m6_spawn = 11; m6_ph = 0; m6_motos_lancees = 0; k12_objectif(R_F6_OBJ2); k12_dire_ensuite(R_F6_11);
}
static void m6_acc_fin(void) { m6_a_pied(); k12_point(3); }
static const Plan M6_ACCIDENT[] = { {R_F6_6, 2.2f, m6_a1}, {-1, 2.8f, m6_a2}, {-1, 3.6f, m6_a3}, {R_F6_7, 3.2f, m6_a4} };

static void m6_peupler(int e) {
	EPAVES = EPAVES_M6; vo_nep = VO_EPAVES;
	ami_charger(); convoi_modele(); cv[0] = cv[1] = 0; cm_lances = cm_dits = 0; cm_pause = 0; m6_barrage = 0; chemin_def(0, N_ROUTE_F, ROUTE_F); m6_place_accident();
	armer(30, 240, 2); m6_motos_lancees = 0; motos_abattues = 0; m6_spawn = 3; m6_kal = 0; m6_pk = 0; m6_corde = 0; m6_ph = 0;
	{ float x, z, a; route_pos(BARRAGE_S, -2.9f, &x, &z, &a); Engin *g = k12_engin(EN_CAMION, x, z, a + 0.95f); if (g) { g->role = 3; g->s = BARRAGE_S; } }
	for (int i = 0; i < VO_EPAVES - 1; i++) { float x, z, a; route_pos(EPAVES[i][0], EPAVES[i][1], &x, &z, &a); Engin *g = k12_engin(EN_JEEP, x, z, a + (EPAVES[i][1] > 0 ? 0.9f : -0.8f)); if (g) { g->detruit = 1; if (i % 2 == 0) feu_ajouter(x, g->y + 0.8f, z, 0.9f, 1.8f); } }
	conv = k12_engin(EN_CAMION, 0, 0, 0);
	if (e >= 2) { conv->s = M6_REPRISE; route_pos(conv->s, 0, &conv->x, &conv->z, &conv->a); conv->y = monde_sol(conv->x, conv->z); enfants(conv->x, conv->z, 0); }
	if (e < 2) m6_mi = 0;
	if (e == 2 && m6_mi > 0) {   /* reprise après la scène de Kalume */
		conv->s = m6_mi; route_pos(conv->s, 0, &conv->x, &conv->z, &conv->a); conv->y = monde_sol(conv->x, conv->z); m6_depart(m6_mi); convoi_creer(m6_mi);
		m6_retirer_m23(); k12_nfile = 0; k12_ligne = -1; if (m6_kal) { k12_retirer(m6_kal); m6_kal = 0; } lu_fait = 1; m6_ph = 3; m6_s0 = M6_REPRISE; cm_lances = 2; m6_spawn = 7; cm_pause = 9; vo_v = 6; m6_pk = p2_pickup(0, m6_mi - 70, 8); return;
	}
	if (e == 2) { m6_depart(M6_REPRISE); convoi_creer(M6_REPRISE); return; }
	if (e >= 3) { m6_epave(); m6_passagers(); m6_debout(); m6_a_pied(); m6_pk = p2_pickup(0, chemin_long(0) - ACC_AVANT - 62, 0); return; }
	conv->chemin = 0; conv->s = 14; conv->v = 6.6f; route_pos(conv->s, 0, &conv->x, &conv->z, &conv->a);
	convoi_creer(conv->s); plateau(1);
	rail_lz = -3.1f;   /* Patrick tire depuis l'arrière du plateau, les autres devant lui (hors de sa ligne de tir) */
	for (int i = 0; i < nb_persos; i++) { Perso *p = &persos[i]; if (!p->k_mont) continue;
		if (p->k_nom == N_JOEL) { p->k_mx = 0.9f; p->k_mz = -1.9f; } else if (p->k_nom == N_KALUME) { p->k_mx = -0.9f; p->k_mz = -2.3f; }
		else if (p->k_nom == N_MERVEILLE) { p->k_mx = -0.75f; p->k_mz = -0.6f; } else if (p->k_nom == N_JUNIOR) { p->k_mx = 0.75f; p->k_mz = -0.65f; } else if (p->k_nom == N_GRACE) { p->k_mx = -0.25f; p->k_mz = -0.5f; } }
	maj_rail(); patrick->a = conv->a + 3.14f;
	k12_objectif(R_M6_OBJ1);
}
static void m6_maj(float dt) {
	maj_rail(); if (k12_etape < 3) convoi_maj(dt);
	if (k12_etape == 0) {   /* sur le plateau : les motos */
		m6_spawn -= dt;
		if (m6_spawn <= 0 && m6_motos_lancees < 14 && moto_vivantes() < 3) { m6_spawn = m6_motos_lancees < 2 ? 1.5f : 4.5f; m6_moto(conv->s - 50 > 1 ? conv->s - 50 : 1); }
		if (cm_lances < 3 && cm_vivants() == 0 && cm_pause <= 0 && conv->s > 55 && conv->s < 360 && m6_motos_lancees >= 2) cm_creer(conv->s - 48);   /* leur camion se joint aux motos */
		if (motos_abattues == 3 && k12_tp < 900) { k12_dire_ensuite(R_M6_C1); k12_tp = 1000; }
		if (motos_abattues >= 11 || (m6_motos_lancees >= 14 && moto_vivantes() == 0) || conv->s > 425) {
			k12_etape = 1; k12_tp = 0; k12_objectif(R_M6_OBJ2);
			float x, z; engin_local(conv, -8.5f, 3, &x, &z); ennemi_explose = 1; exploser(x, monde_sol(x, z) + 0.3f, z); ennemi_explose = 0; secousse = 0.7f;
		}
	} else if (k12_etape == 1 && !cine_actif) {
		conv->v -= 2.0f * dt;
		if (conv->v <= 0) { conv->v = 0; conv->chemin = -1; m6_retirer_motos(); k12_ligne = -1; k12_nfile = 0; cine_lancer(M6_CINE, sizeof M6_CINE / sizeof *M6_CINE, m6_cine_fin); }
	} else if (k12_etape == 2) {   /* au volant */
		if (cine_actif) return;
		m6_tireurs(dt);
		if (m6_ph == 0 && m6_kal && (vo_s > m6_s0 + 38 || k12_tp > 16) && k12_ligne < 0) { m6_ph = 1; k12_nfile = 0; ami_lutter(m6_kal, 0, 0); return; }
		if (m6_ph == 1 && lu_fait) { m6_ph = 2; k12_dire_ensuite(R_F6_3); m6_spawn = 3; }
		if (m6_ph == 2 && !m6_pk && vo_s > m6_s0 + 95) { m6_retirer_m23(); m6_pk = p2_pickup(0, vo_s - 70, vo_v); }
		if (m6_ph >= 2) for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->type == T_M23 && q->etat != E_MORT && !q->k_mont && dist_p(q) > 75 && (q->x - patrick->x) * sinf(conv->a) + (q->z - patrick->z) * cosf(conv->a) < 0) k12_retirer(q); }
		if (m6_pk) { float v = vo_v + (vo_s - 30 - m6_pk->s) * 0.35f; m6_pk->v = v < 3 ? 3 : v > 15 ? 15 : v; if (m6_pk->s > vo_s - 13) m6_pk->v = vo_v * 0.8f; if (m6_pk->pv < 200) m6_pk->pv = 200; }
		m6_spawn -= dt; int reste = (int)(chemin_long(0) - vo_s);
		if (m6_ph >= 2 && m6_spawn <= 0 && moto_vivantes() < 2 && reste > 190) { m6_spawn = 6.5f; m6_moto(vo_s - 48); }
		{   /* leurs camions : un avant la scène de Kalume, puis un ou deux à la fois */
			int total = m6_ph == 2 ? 2 : m6_ph >= 3 ? 5 + difficulte : 0, ens = m6_ph >= 3 && difficulte ? 2 : 1;
			if (m6_ph >= 2 && cm_lances < total && cm_vivants() < ens && cm_pause <= 0 && vo_s > m6_s0 + 120 + cm_lances * 20 && reste > 230) { cm_creer(vo_s - 46); cm_pause = 3; }
			if (!m6_barrage && vo_s > BARRAGE_S - 85) { m6_barrage = 1; float x, z, a; for (int i = 0; i < 4; i++) { route_pos(BARRAGE_S + 5 + i * 1.5f, i < 3 ? -6.5f + i * 1.5f : 6.5f, &x, &z, &a); k12_m23(x, z, a + PI, 1); } k12_dire_ensuite(R_F6_10); }
		}
		if (m6_ph == 2 && m6_pk && vo_s > 800 && k12_ligne < 0) { k12_nfile = 0; if (m6_kal) { m7_reste = m6_kal; m6_kal->k_heros = 0; } cine_lancer(M6_TRAINE, 3, m6_t_fin); cine_noir = 1; return; }
		if (reste < ACC_AVANT + 1) { k12_ligne = -1; k12_nfile = 0; cine_lancer(M6_ACCIDENT, 4, m6_acc_fin); }
	} else if (k12_etape == 3) {   /* à pied, derrière l'église */
		if (cine_actif) return; m6_fumee();
		if ((m6_spawn -= dt) <= 0 && m6_motos_lancees < 3) { m6_spawn = 14; m6_motos_lancees++; m6_m23_route(chemin_long(0) - ACC_AVANT - 40, 3, 4); }
		if (dans_la_foret()) k12_terminer();
	}
}
