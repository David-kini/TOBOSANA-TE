/* Patrick, repris tel quel de la prairie d'essai (prairie/src/persos.c) : squelette, gestes par famille d'armes, maillages à trois finesses.
   Les gestes sont gardés en rotations : transitions sans écrasement, tête qui suit du regard, visée vers le haut ou le bas, coup porté par le haut du corps pendant que les jambes marchent.
   L'arme suit la main droite ; les bras sont recalculés à chaque image (deux os) pour que la main gauche tombe juste sur chaque arme, pour le recul, la recharge et le changement d'arme.
   La puce graphique déforme elle-même les maillages (morceaux de 8 os au plus). Ce qui change ici : la chute de celui qui meurt, l'habit que l'on peut échanger, l'ombre portée selon le soleil de la carte, les lumières du jeu.
   Fichier : outils/heros/exporter_heros.py */
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <malloc.h>
#include <pspkernel.h>
#include "he_moteur.h"
#include "graphismes.h"

enum { OS_BASSIN, OS_DOS = 7, OS_BUSTE, OS_POITRINE, OS_CLAV_G, OS_CLAV_D = 14, OS_COU = 18, OS_TETE };
typedef struct { u8 os[8], nb_os, poids; u16 nb_sommets, nb_index, nb_tri; void *s; u16 *index; } Morceau;
typedef struct { Tex tex; int nb[3]; Morceau *m[3]; int nbf[5]; Morceau *f[5]; } Element;      /* f : formes des mains, de près (droite : poignée, poing ; gauche : garde-main, relâchée, serrée) */
typedef struct { char nom[24], groupe[28]; int nb, e[8]; } Perso;
typedef struct { char nom[12]; u16 nb, boucle; float ips; V3 *t; s16 (*q)[NB_OS][4]; float moyen[7][4]; } Geste;      /* moyen : jambes, position moyenne sur le cycle */
typedef struct { float q[NB_OS][4]; V3 t; } Pose;
static Element *elements; static Perso *persos; static int nb_elements; static Geste gestes[NB_FAMILLES][NB_GESTES], coups[NB_FAMILLES][NB_COUPS]; static int nb_persos;
static s8 pere[NB_OS]; static V3 loc[NB_OS]; static float inv[NB_OS][12], ech, arme_main[12], prise_d[12], prise_g[12];      /* l'arme dans la main droite ; mains droite et gauche dans le repère de l'arme */
static int persos_finesse = -1, persos_vus;

static void q_norme(float *q) { float l = 1 / sqrtf(q[0] * q[0] + q[1] * q[1] + q[2] * q[2] + q[3] * q[3] + 1e-12f); for (int i = 0; i < 4; i++) q[i] *= l; }
static int lire_maillage(FILE *f, int *nb, Morceau **l) {
	u16 h[2]; fread(h, 2, 2, f); *nb = h[0]; *l = calloc(h[0] ? h[0] : 1, sizeof(Morceau)); if (!*l) return -4;
	for (int k = 0; k < h[0]; k++) {
		Morceau *m = &(*l)[k]; u16 q[4]; fread(m->os, 1, 8, f); fread(q, 2, 4, f); m->nb_os = q[0] & 255; m->poids = q[0] >> 8; m->nb_sommets = q[1]; m->nb_index = q[2]; m->nb_tri = q[3];
		int a = (m->nb_sommets * (m->poids + 14) + 3) & ~3, b = (m->nb_index * 2 + 3) & ~3; m->s = memalign(16, a); m->index = memalign(16, b); if (!m->s || !m->index) return -4;
		fread(m->s, 1, a, f); fread(m->index, 1, b, f);
	}
	return 0;
}
static void rendre_maillage(int nb, Morceau *l) { for (int k = 0; k < nb; k++) { free(l[k].s); free(l[k].index); } free(l); }
static void rendre_habit(void) {
	for (int i = 0; i < nb_elements; i++) { Element *e = &elements[i]; tex_rendre(&e->tex); for (int l = 0; l < 3; l++) if (e->m[l]) rendre_maillage(e->nb[l], e->m[l]); for (int l = 0; l < 5; l++) if (e->f[l]) rendre_maillage(e->nbf[l], e->f[l]); }
	free(elements); free(persos); elements = 0; persos = 0; nb_elements = nb_persos = 0;
}
int persos_charger(const char *chemin) {
	static const char *noms[NB_GESTES] = {"calme", "surveille", "marche", "course", "accroupi", "acc_marche", "vise", "vise_march", "genou", "couche", "rampe", "se_coucher", "se_lever", "mort"}, *suite[NB_FAMILLES] = {"", "_c", "_m"}, *frappe[NB_COUPS] = {"coup_d", "coup_g", "coup_h"};
	FILE *f = fopen(chemin, "rb"); if (!f) return -1;
	char tag[4]; u32 n[4]; fread(tag, 1, 4, f); fread(n, 4, 4, f); fread(&ech, 4, 1, f);
	if (memcmp(tag, "PER2", 4) || n[0] != NB_OS) { fclose(f); return -2; }
	fread(pere, 1, NB_OS, f); fread(loc, sizeof(V3), NB_OS, f); fread(inv, 48, NB_OS, f); fread(arme_main, 4, 12, f); fread(prise_d, 4, 12, f); fread(prise_g, 4, 12, f);
	const int connus = gestes[0][0].q != 0;      /* relu pour l'habit : les gestes sont déjà là */
	for (u32 i = 0; i < n[1]; i++) {
		Geste g; fread(g.nom, 1, 12, f); fread(&g.nb, 2, 2, f); fread(&g.ips, 4, 1, f); if (connus) { fseek(f, g.nb * (sizeof(V3) + NB_OS * 8), SEEK_CUR); continue; }
		g.t = malloc(g.nb * sizeof(V3)); g.q = malloc(g.nb * NB_OS * 8); if (!g.t || !g.q) { fclose(f); return -4; }
		fread(g.t, sizeof(V3), g.nb, f); fread(g.q, NB_OS * 8, g.nb, f); memset(g.moyen, 0, sizeof g.moyen);
		for (int k = 1; k < 7; k++) { float *m = g.moyen[k]; for (int j = 0; j < g.nb; j++) { const s16 *a = g.q[j][k], *b = g.q[0][k]; float s = a[0] * (float)b[0] + a[1] * (float)b[1] + a[2] * (float)b[2] + a[3] * (float)b[3] < 0 ? -1 : 1; for (int l = 0; l < 4; l++) m[l] += a[l] * s; } q_norme(m); }
		for (int x = 0; x < NB_FAMILLES; x++) { char c[24]; for (int k = 0; k < NB_GESTES; k++) { snprintf(c, sizeof c, "%s%s", noms[k], suite[x]); if (!strncmp(g.nom, c, 12)) gestes[x][k] = g; } for (int k = 0; k < NB_COUPS; k++) { snprintf(c, sizeof c, "%s%s", frappe[k], suite[x]); if (!strncmp(g.nom, c, 12)) coups[x][k] = g; } }
	}
	for (int x = 0; x < NB_FAMILLES; x++) for (int k = 0; k < NB_GESTES; k++) { if (!gestes[x][k].q) gestes[x][k] = gestes[0][k]; if (!gestes[x][k].q) { fclose(f); return -5; } }      /* geste absent d'une famille : celui des armes longues */
	rendre_habit(); elements = calloc(n[2], sizeof(Element)); if (!elements) { fclose(f); return -4; } nb_elements = n[2];
	for (u32 i = 0; i < n[2]; i++) {
		Element *e = &elements[i]; if (tex_lire(f, &e->tex, 0)) { fclose(f); return -4; }
		for (int l = 0; l < 3; l++) if (lire_maillage(f, &e->nb[l], &e->m[l])) { fclose(f); return -4; }
		u32 nf = 0; fread(&nf, 4, 1, f); for (u32 l = 0; l < nf && l < 5; l++) if (lire_maillage(f, &e->nbf[l], &e->f[l])) { fclose(f); return -4; }
	}
	nb_persos = n[3]; persos = calloc(nb_persos, sizeof(Perso)); int ok = (int)fread(persos, sizeof(Perso), nb_persos, f) == nb_persos;
	fclose(f); sceKernelDcacheWritebackAll(); return ok ? 0 : -3;
}

/* ---- petits calculs ---- */
static void q_mat(const float *q, float *m) {
	float x = q[0], y = q[1], z = q[2], w = q[3], xx = 2 * x * x, yy = 2 * y * y, zz = 2 * z * z, xy = 2 * x * y, xz = 2 * x * z, yz = 2 * y * z, wx = 2 * w * x, wy = 2 * w * y, wz = 2 * w * z;
	m[0] = 1 - yy - zz; m[1] = xy - wz; m[2] = xz + wy; m[4] = xy + wz; m[5] = 1 - xx - zz; m[6] = yz - wx; m[8] = xz - wy; m[9] = yz + wx; m[10] = 1 - xx - yy;
}
static void q_mul(const float *a, const float *b, float *r) {
	float x = a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], y = a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0], z = a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], w = a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2];
	r[0] = x; r[1] = y; r[2] = z; r[3] = w;
}
static void mul34(const float *a, const float *b, float *r) {
	for (int i = 0; i < 12; i += 4) { float x = a[i], y = a[i + 1], z = a[i + 2]; for (int j = 0; j < 4; j++) r[i + j] = x * b[j] + y * b[4 + j] + z * b[8 + j]; r[i + 3] += a[i + 3]; }
}
/* tourne un os autour de sa propre articulation : cap (autour de la verticale), puis tangage (vers le haut si positif) */
static void tourner(float *G, float cap, float tang) {
	float c = cosf(cap), s = sinf(cap), d = cosf(tang), e = sinf(tang);
	for (int j = 0; j < 3; j++) {
		float x = G[j], y = G[4 + j], z = G[8 + j], y1 = y * d + z * e, z1 = z * d - y * e;
		G[j] = x * c + z1 * s; G[4 + j] = y1; G[8 + j] = z1 * c - x * s;
	}
}

/* ---- gestes ---- */
static int cycle(int g) { return g == G_MARCHE || g == G_COURSE || g == G_ACC_MARCHE || g == G_VISE_MARCHE || g == G_RAMPE; }
static void lire_pose(const Geste *c, float t, Pose *p) {
	float f = t * c->ips; int i = (int)f; float u = f - i; i %= c->nb; int j = i + 1 < c->nb ? i + 1 : c->boucle ? 0 : i;
	for (int k = 0; k < NB_OS; k++) {
		const s16 *a = c->q[i][k], *b = c->q[j][k]; float s = a[0] * (float)b[0] + a[1] * (float)b[1] + a[2] * (float)b[2] + a[3] * (float)b[3] < 0 ? -u : u;
		for (int l = 0; l < 4; l++) p->q[k][l] = a[l] * (1 - u) + b[l] * s; q_norme(p->q[k]);
	}
	p->t = (V3){c->t[i].x + (c->t[j].x - c->t[i].x) * u, c->t[i].y + (c->t[j].y - c->t[i].y) * u, c->t[i].z + (c->t[j].z - c->t[i].z) * u};
}
/* pose de l'instant : geste en cours (pas plus ou moins longs selon la vitesse), plus l'écart avec le geste d'avant, qui s'efface en douceur */
static void pose_actuelle(const Acteur *a, Pose *p) {
	const Geste *c = &gestes[a->famille][a->geste]; lire_pose(c, a->temps, p); float e = a->ampleur - 1;
	if (e > .01f && cycle(a->geste)) { for (int i = 1; i < 7; i++) { const float *m = c->moyen[i]; float *q = p->q[i], s = q[0] * m[0] + q[1] * m[1] + q[2] * m[2] + q[3] * m[3] < 0 ? -e : e; for (int l = 0; l < 4; l++) q[l] += q[l] * e - m[l] * s; q_norme(q); } p->t.y -= .11f * e; }
	if (a->melange > 0) { float k = adoucir(a->melange);
	for (int i = 0; i < NB_OS; i++) { float o[4] = {a->ecart[i][0] * k, a->ecart[i][1] * k, a->ecart[i][2] * k, 1 + (a->ecart[i][3] - 1) * k}; q_norme(o); q_mul(p->q[i], o, p->q[i]); }
	p->t.x += a->ecart_t.x * k; p->t.y += a->ecart_t.y * k; p->t.z += a->ecart_t.z * k; }
	/* un coup : le haut du corps le porte, les jambes aussi quand il est arrêté */
	if (a->coup >= 0 && a->coup_k > .001f && coups[a->famille][a->coup].q) {
		Pose q; lire_pose(&coups[a->famille][a->coup], a->coup_t, &q); float h = adoucir(a->coup_k), j = h * a->coup_jambes;
		for (int i = 0; i < NB_OS; i++) { float w = i >= OS_DOS ? h : j, s = 0; for (int l = 0; l < 4; l++) s += p->q[i][l] * q.q[i][l]; if (s < 0) s = -w; else s = w; for (int l = 0; l < 4; l++) p->q[i][l] = p->q[i][l] * (1 - w) + q.q[i][l] * s; q_norme(p->q[i]); }
		p->t.x += (q.t.x - p->t.x) * j; p->t.y += (q.t.y - p->t.y) * j; p->t.z += (q.t.z - p->t.z) * j;
	}
}
static float duree(const Acteur *a) { const Geste *c = &gestes[a->famille][a->geste]; return c->nb / c->ips; }
float geste_duree(int g) { return gestes[0][g].nb / gestes[0][g].ips; }
float coup_duree(int famille, int n) { const Geste *c = &coups[famille][n]; return c->q ? (c->nb - 1) / c->ips : 0; }
static int bas(int g) { return g == G_ACCROUPI || g == G_ACC_MARCHE || g == G_GENOU; }
static int sol(int g) { return g >= G_COUCHE && g <= G_SE_LEVER; }
void acteur_geste(Acteur *a, int g) { acteur_changer(a, a->famille, g, -1); }
/* passe à un geste (famille d'armes comprise) en partant de la pose de l'instant ; debut : instant où l'on entre dans le geste, -1 : au choix */
void acteur_changer(Acteur *a, int famille, int g, float debut) {
	if (g == a->geste && famille == a->famille) return;
	Pose p, n; int av = a->geste; float d0 = duree(a); Acteur sans = *a; sans.coup = -1; pose_actuelle(&sans, &p);
	a->fondu = sol(g) || sol(av) ? .26f : bas(g) != bas(av) ? .46f : .30f; a->famille = famille; a->geste = g; float d = duree(a);
	a->temps = debut >= 0 ? debut : cycle(g) && cycle(av) ? a->temps / d0 * d : cycle(g) || g >= G_SE_COUCHER ? 0 : g == av ? fmodf(a->temps, d) : alea() * d * .5f; lire_pose(&gestes[famille][g], a->temps, &n);
	for (int i = 0; i < NB_OS; i++) { float c[4] = {-n.q[i][0], -n.q[i][1], -n.q[i][2], n.q[i][3]}, *e = a->ecart[i]; q_mul(c, p.q[i], e); if (e[3] < 0) for (int k = 0; k < 4; k++) e[k] = -e[k]; }
	a->ecart_t = (V3){p.t.x - n.t.x, p.t.y - n.t.y, p.t.z - n.t.z}; a->melange = 1;
}
int acteur_fini(const Acteur *a) { return a->temps >= duree(a) - .02f; }      /* geste qui ne se répète pas arrivé au bout */
void acteur_frapper(Acteur *a, int n) { a->coup = n; a->coup_t = 0; }
/* fait avancer le geste ; en marche, la cadence et la longueur des pas suivent la vitesse (les pieds ne glissent pas). Rend 1 quand un pied se pose */
int acteur_animer(Acteur *a, float dt) {
	static const float nature[NB_GESTES] = {0, 0, .97f, 4.5f, 0, .47f, 0, .97f, 0, 0, .30f}; float allure = 1, am = 1;      /* vitesse naturelle de chaque geste, en m/s */
	if (nature[a->geste] > 0) { float r = borner(fabsf(a->vitesse) / nature[a->geste], .6f, 3.2f); if (a->geste == G_COURSE || a->geste == G_RAMPE) allure = r; else { am = borner(powf(r, .56f), 1, 1.48f); allure = r / am; } if (a->vitesse < 0) allure = -allure; }
	a->ampleur += (am - a->ampleur) * borner(dt * 6, 0, 1); float d = duree(a); int p0 = (int)(a->temps / d * 2 + .15f); a->temps += dt * allure; int p1 = (int)(a->temps / d * 2 + .15f);
	if (a->geste >= G_SE_COUCHER) a->temps = fminf(a->temps, d - .001f); else { while (a->temps >= d) a->temps -= d; while (a->temps < 0) a->temps += d; }
	/* coup : prise rapide, retour plus doux ; les jambes le suivent à l'arrêt */
	if (a->coup >= 0) { float fin = coup_duree(a->famille, a->coup); a->coup_t += dt; float but = a->coup_t > fin - .10f ? 0 : 1; a->coup_k = borner(a->coup_k + (but > .5f ? dt / .07f : -dt / .16f), 0, 1); a->coup_jambes += ((a->vitesse > .3f || a->geste != G_VISE ? 0.f : 1.f) - a->coup_jambes) * borner(dt * 14, 0, 1); if (a->coup_t > fin && a->coup_k <= 0) a->coup = -1; }
	{ float c = (sol(a->geste) && a->geste != G_SE_LEVER) || (a->geste == G_MORT && a->temps > 1.3f) ? 1 : 0; a->couche += (c - a->couche) * borner(dt * 5, 0, 1); if (a->couche < .003f) a->couche = 0; }
	if (a->melange > 0) a->melange -= dt / a->fondu; if (a->melange < 0) a->melange = 0; return cycle(a->geste) && a->geste != G_RAMPE && p0 != p1;
}
/* la tête se tourne vers un point (oui = 1) ou revient droit devant */
void acteur_regarder(Acteur *a, float dt, int oui, V3 p) {
	float c = 0, t = 0;
	if (oui) {
		float dx = p.x - a->pos.x, dz = p.z - a->pos.z; c = fmodf(atan2f(dx, dz) - a->cap, 2 * PI); if (c > PI) c -= 2 * PI; if (c < -PI) c += 2 * PI;
		if (fabsf(c) > 1.9f) c = 0; else { t = borner(atan2f(p.y - a->pos.y - (sol(a->geste) ? .35f : bas(a->geste) ? 1.1f : 1.62f), sqrtf(dx * dx + dz * dz) + .2f), -.42f, .42f); c = borner(c, -1.12f, 1.12f); }
	}
	float k = borner(dt * 4.5f, 0, 1); a->tete_cap += (c - a->tete_cap) * k; a->tete_tang += (t - a->tete_tang) * k;
}

/* ---- les bras : deux os, comme dans outils/persos/anim.py ---- */
static V3 pos_(const float *m) { return (V3){m[3], m[7], m[11]}; }
static V3 moins(V3 a, V3 b) { return (V3){a.x - b.x, a.y - b.y, a.z - b.z}; }
static float scal(V3 a, V3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static V3 croix(V3 a, V3 b) { return (V3){a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static V3 norme(V3 a) { float l = 1 / sqrtf(scal(a, a) + 1e-12f); return (V3){a.x * l, a.y * l, a.z * l}; }
static void rot3(const float *R, float *M) {            /* M (3x4) <- R (3x3) x M, sans toucher à la position */
	for (int j = 0; j < 3; j++) { float x = M[j], y = M[4 + j], z = M[8 + j]; M[j] = R[0] * x + R[1] * y + R[2] * z; M[4 + j] = R[3] * x + R[4] * y + R[5] * z; M[8 + j] = R[6] * x + R[7] * y + R[8] * z; }
}
static void r_vers(V3 u, V3 v, float *R) {              /* rotation la plus courte de u vers v */
	u = norme(u); v = norme(v); V3 w = croix(u, v); float c = scal(u, v), k = 1 / (1.0001f + c);
	R[0] = c + k * w.x * w.x; R[1] = k * w.x * w.y - w.z; R[2] = k * w.x * w.z + w.y; R[3] = k * w.x * w.y + w.z; R[4] = c + k * w.y * w.y; R[5] = k * w.y * w.z - w.x; R[6] = k * w.x * w.z - w.y; R[7] = k * w.y * w.z + w.x; R[8] = c + k * w.z * w.z;
}
static void r_axe(V3 a, float t, float *R) {
	float c = cosf(t), s = sinf(t), k = 1 - c; R[0] = c + k * a.x * a.x; R[1] = k * a.x * a.y - s * a.z; R[2] = k * a.x * a.z + s * a.y; R[3] = k * a.x * a.y + s * a.z; R[4] = c + k * a.y * a.y; R[5] = k * a.y * a.z - s * a.x; R[6] = k * a.x * a.z - s * a.y; R[7] = k * a.y * a.z + s * a.x; R[8] = c + k * a.z * a.z;
}
static void m_quat(const float *m, float *q) {
	float t = m[0] + m[5] + m[10];
	if (t > 0) { float s = sqrtf(t + 1) * 2; q[0] = (m[9] - m[6]) / s; q[1] = (m[2] - m[8]) / s; q[2] = (m[4] - m[1]) / s; q[3] = .25f * s; }
	else if (m[0] > m[5] && m[0] > m[10]) { float s = sqrtf(1 + m[0] - m[5] - m[10]) * 2; q[0] = .25f * s; q[1] = (m[1] + m[4]) / s; q[2] = (m[2] + m[8]) / s; q[3] = (m[9] - m[6]) / s; }
	else if (m[5] > m[10]) { float s = sqrtf(1 + m[5] - m[0] - m[10]) * 2; q[0] = (m[1] + m[4]) / s; q[1] = .25f * s; q[2] = (m[6] + m[9]) / s; q[3] = (m[2] - m[8]) / s; }
	else { float s = sqrtf(1 + m[10] - m[0] - m[5]) * 2; q[0] = (m[2] + m[8]) / s; q[1] = (m[6] + m[9]) / s; q[2] = .25f * s; q[3] = (m[4] - m[1]) / s; }
}
static void inverse34(const float *a, float *r) { for (int i = 0; i < 3; i++) { for (int j = 0; j < 3; j++) r[i * 4 + j] = a[j * 4 + i]; r[i * 4 + 3] = -(a[i] * a[3] + a[4 + i] * a[7] + a[8 + i] * a[11]); } }
/* mélange de deux places (rotation et position) */
static void meler34(const float *a, const float *b, float k, float *r) {
	float p[4], q[4], d = 0; m_quat(a, p); m_quat(b, q); for (int i = 0; i < 4; i++) d += p[i] * q[i]; float s = d < 0 ? -k : k; for (int i = 0; i < 4; i++) p[i] = p[i] * (1 - k) + q[i] * s; q_norme(p);
	float t[3] = {a[3] + (b[3] - a[3]) * k, a[7] + (b[7] - a[7]) * k, a[11] + (b[11] - a[11]) * k}; q_mat(p, r); r[3] = t[0]; r[7] = t[1]; r[11] = t[2];
}
/* amène une main sur sa place (3x4) sans changer la longueur des os ; o : clavicule du bras ; k : part du mouvement ; coude : de quel côté il va si le bras était tendu */
static void bras(float G[NB_OS][12], int o, const float *but, float k, V3 coude) {
	float *H = G[o + 1], *A = G[o + 2], *M = G[o + 3], B[12], R[9]; if (k < .002f) return; if (k > .998f) memcpy(B, but, 48); else meler34(M, but, k, B);
	V3 h = pos_(H), c = pos_(A), m = pos_(M), b = pos_(B), u = moins(c, h), v = moins(m, c), d = moins(b, h); float L1 = sqrtf(scal(u, u)), L2 = sqrtf(scal(v, v)), D = sqrtf(scal(d, d)) + 1e-6f, mx = (L1 + L2) * .998f, mn = fabsf(L1 - L2) + .03f; d = (V3){d.x / D, d.y / D, d.z / D};
	if (D > mx) D = mx; if (D < mn) D = mn; b = (V3){h.x + d.x * D, h.y + d.y * D, h.z + d.z * D};
	float x = (L1 * L1 - L2 * L2 + D * D) / (2 * D), y = sqrtf(fmaxf(L1 * L1 - x * x, 0)), t = scal(u, d); V3 p = {u.x - d.x * t, u.y - d.y * t, u.z - d.z * t}; float l = sqrtf(scal(p, p)), e = borner((l - .02f) / .05f, 0, 1); t = scal(coude, d);
	p = (V3){p.x * e + (coude.x - d.x * t) * .05f * (1 - e), p.y * e + (coude.y - d.y * t) * .05f * (1 - e), p.z * e + (coude.z - d.z * t) * .05f * (1 - e)}; p = norme(p);
	V3 C = {h.x + d.x * x + p.x * y, h.y + d.y * x + p.y * y, h.z + d.z * x + p.z * y}, w;
	r_vers(u, moins(C, h), R); rot3(R, H); rot3(R, A); rot3(R, M); w = (V3){R[0] * v.x + R[1] * v.y + R[2] * v.z, R[3] * v.x + R[4] * v.y + R[5] * v.z, R[6] * v.x + R[7] * v.y + R[8] * v.z}; A[3] = C.x; A[7] = C.y; A[11] = C.z;
	V3 av = moins(b, C); r_vers(w, av, R); rot3(R, A); rot3(R, M); av = norme(av);
	/* l'avant-bras prend la moitié de la torsion de la main : poignet jamais vrillé */
	float I[12], T[12], q[4]; inverse34(M, I); I[3] = I[7] = I[11] = 0; float N[12]; memcpy(N, B, 48); N[3] = N[7] = N[11] = 0; mul34(N, I, T); m_quat(T, q); float an = 2 * atan2f(q[0] * av.x + q[1] * av.y + q[2] * av.z, q[3]); if (an > PI) an -= 2 * PI; if (an < -PI) an += 2 * PI; r_axe(av, an * .5f, R); rot3(R, A);
	memcpy(M, B, 48); M[3] = b.x; M[7] = b.y; M[11] = b.z;
}
static void place(V3 x, V3 y, V3 z, V3 p, float *r) { r[0] = x.x; r[1] = y.x; r[2] = z.x; r[3] = p.x; r[4] = x.y; r[5] = y.y; r[6] = z.y; r[7] = p.y; r[8] = x.z; r[9] = y.z; r[10] = z.z; r[11] = p.z; }
/* place d'une main donnée au repos (corps debout, bras ballants), qui suit un os du corps */
static void au_corps(float G[NB_OS][12], int os, V3 p, V3 doigts, V3 pouce, float *r) { float t = 0, L[12], S[12]; V3 y = norme(doigts); t = scal(pouce, y); V3 z = norme((V3){pouce.x - y.x * t, pouce.y - y.y * t, pouce.z - y.z * t}); place(croix(y, z), y, z, p, L); mul34(G[os], inv[os], S); mul34(S, L, r); }

static void os_monde(const Acteur *a, float G[NB_OS][12], float *W, float *C) {
	Pose p; pose_actuelle(a, &p); float vi = a->visee / 3, to = a->torsion / 3;
	for (int i = 0; i < NB_OS; i++) {
		float L[12]; q_mat(p.q[i], L); V3 t = pere[i] < 0 ? p.t : loc[i]; L[3] = t.x; L[7] = t.y; L[11] = t.z;
		if (pere[i] < 0) memcpy(G[i], L, 48); else mul34(G[pere[i]], L, G[i]);
		if (i >= OS_DOS && i <= OS_POITRINE) { if (fabsf(vi) + fabsf(to) > .002f) tourner(G[i], to, vi); }
		else if (i == OS_COU) tourner(G[i], a->tete_cap * .38f, a->tete_tang * .35f);
		else if (i == OS_TETE) tourner(G[i], a->tete_cap * .62f, a->tete_tang * .65f);
	}
	mul34(G[OS_CLAV_D + 3], arme_main, W); if (a->arme < 0) return;
	const Arme *r = &armes[a->arme]; static const V3 CD = {-.6f, -.8f, -.3f}, CG = {.6f, -.8f, -.2f}; float T[12];
	/* l'arme bouge dans les mains : oeil dans l'axe des organes de visée, recul, penchée pendant la recharge */
	float dy = r->visee[0] * a->epaule - .045f * a->recul, dz = r->visee[1] * a->epaule, an = a->recul_an + .30f * a->penche_arme;
	if (fabsf(dy) + fabsf(dz) + fabsf(an) + a->penche_arme > .0008f) {
		float O[12], X[12], c = cosf(an), s = sinf(an), e = cosf(.42f * a->penche_arme), f = sinf(.42f * a->penche_arme); const float cy = .05f, cz = -.03f;      /* tangage autour de la crosse, puis roulis autour du canon */
		float P[12] = {1, 0, 0, 0, 0, c, -s, cy - c * cy + s * cz, 0, s, c, cz - s * cy - c * cz}, Q[12] = {e, 0, f, .0118f * (1 - e), 0, 1, 0, dy, -f, 0, e, dz + .0118f * f}; mul34(P, Q, O); mul34(W, O, X); memcpy(W, X, 48); mul34(W, prise_d, T); bras(G, OS_CLAV_D, T, 1, CD); mul34(G[OS_CLAV_D + 3], arme_main, W);
	}
	/* changement d'arme : la main va la ranger dans le dos ou à la hanche, puis revient avec l'autre */
	if (a->range > 0) {
		float D[12]; if (a->lieu < .999f) au_corps(G, OS_BASSIN, (V3){-.265f, .985f, -.030f}, (V3){-.05f, -.97f, .22f}, (V3){.10f, .22f, .97f}, T);
		if (a->lieu > .001f) { au_corps(G, OS_POITRINE, (V3){-.205f, 1.545f, -.095f}, (V3){.25f, -.45f, -.86f}, (V3){.75f, .65f, -.10f}, D); if (a->lieu > .999f) memcpy(T, D, 48); else { float M[12]; meler34(T, D, adoucir(a->lieu), M); memcpy(T, M, 48); } }
		bras(G, OS_CLAV_D, T, adoucir(a->range), a->lieu > .5f ? (V3){-.8f, .5f, .3f} : CD); mul34(G[OS_CLAV_D + 3], arme_main, W);
	}
	/* main gauche : sous le garde-main de cette arme (elle suit la pompe), ou au chargeur pendant la recharge */
	if (r->famille == F_LONG) {
		memcpy(T, r->main_g, 48); T[7] -= a->glisse * .085f; float X[12]; mul34(W, T, X); bras(G, OS_CLAV_G, X, a->tient * (1 - a->range), CG);
	}
	if (a->recharge > 0) {
		float X[12], Y[12], Z[12]; memcpy(T, prise_g, 48); T[3] += r->prise_ch.x; T[7] = r->prise_ch.y - .030f; T[11] = r->prise_ch.z - .040f; mul34(W, T, X);      /* paume sous le chargeur */
		au_corps(G, OS_BASSIN, (V3){.235f, 1.005f, .060f}, (V3){-.30f, -.85f, .40f}, (V3){-.55f, .35f, .75f}, Y); meler34(X, Y, adoucir(a->ceinture), Z); bras(G, OS_CLAV_G, Z, adoucir(a->recharge), CG);
		if (C && a->chargeur_main) { float I[12]; inverse34(T, I); mul34(G[OS_CLAV_G + 3], I, C); }
	}
}
V3 acteur_monde(const Acteur *a, V3 p) {
	if (a->couche > 0) { float t = -a->pente_av * a->couche, c = cosf(t), s = sinf(t), u = a->pente_cote * a->couche, d = cosf(u), e = sinf(u); V3 q = {p.x * d - p.y * e, p.x * e + p.y * d, p.z}; p = (V3){q.x, q.y * c - q.z * s, q.y * s + q.z * c}; }
	float s = sinf(a->cap), c = cosf(a->cap); return (V3){a->pos.x + p.x * c + p.z * s, a->pos.y + p.y, a->pos.z + p.z * c - p.x * s};
}
/* des points de l'arme (repère de l'arme) dans la prairie : bouche du canon, douilles, fil de la lame */
void acteur_arme(const Acteur *a, const V3 *l, V3 *r, int n) {
	float G[NB_OS][12], W[12]; os_monde(a, G, W, 0); for (int i = 0; i < n; i++) { V3 p = l[i]; r[i] = acteur_monde(a, (V3){W[0] * p.x + W[1] * p.y + W[2] * p.z + W[3], W[4] * p.x + W[5] * p.y + W[6] * p.z + W[7], W[8] * p.x + W[9] * p.y + W[10] * p.z + W[11]}); }
}
/* position d'un os dans la prairie (caméra sur le visage, essais) */
V3 acteur_os(const Acteur *a, int os) { float G[NB_OS][12], W[12]; os_monde(a, G, W, 0); return acteur_monde(a, (V3){G[os][3], G[os][7], G[os][11]}); }

/* ---- dessin ---- */
static void morceaux(const Morceau *l, int nb, float os[NB_OS][12]) {
	for (int k = 0; k < nb; k++) {
		const Morceau *m = &l[k];
		for (int i = 0; i < m->nb_os; i++) {
			const float *M = os[m->os[i]]; ScePspFMatrix4 b; b.x.x = M[0]; b.x.y = M[4]; b.x.z = M[8]; b.x.w = 0; b.y.x = M[1]; b.y.y = M[5]; b.y.z = M[9]; b.y.w = 0; b.z.x = M[2]; b.z.y = M[6]; b.z.z = M[10]; b.z.w = 0;
			b.w.x = M[3] / ech; b.w.y = M[7] / ech; b.w.z = M[11] / ech; b.w.w = 1; sceGuBoneMatrix(i, &b);
		}
		stat_appels++; stat_tris += m->nb_tri;
		sceGumDrawArray(GU_TRIANGLE_STRIP, GU_WEIGHTS(m->poids) | GU_WEIGHT_8BIT | GU_TEXTURE_16BIT | GU_NORMAL_8BIT | GU_VERTEX_16BIT | GU_INDEX_16BIT | GU_TRANSFORM_3D, m->nb_index, m->index, m->s);
	}
}
static void matrice(const Acteur *a) {
	ScePspFVector3 p = {a->pos.x, a->pos.y, a->pos.z}; sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); sceGumTranslate(&p); sceGumRotateY(a->cap); if (fabsf(a->penche) > .002f) sceGumRotateZ(a->penche); if (a->couche > 0) { sceGumRotateX(-a->pente_av * a->couche); sceGumRotateZ(a->pente_cote * a->couche); }
}
/* finesse du maillage selon la taille à l'écran */
static int finesse(float d) { d *= cam.tv / .4142f / gfx->perso; return persos_finesse >= 0 ? persos_finesse : d < 7.5f ? 0 : d < 21 ? 1 : 2; }

/* ceux que la caméra voit, du plus proche au plus lointain, et la pose de chacun pour cette image */
static Acteur *vus[MAX_ACTEURS]; static float loin[MAX_ACTEURS], peaux[MAX_ACTEURS][NB_OS][12], tenues[MAX_ACTEURS][2][12];      /* tenues : l'arme, et le chargeur dans la main gauche */
void acteurs_preparer(Acteur *const *l, int n) {
	int m = 0; if (!persos) n = 0;
	for (int i = 0; i < n; i++) {
		Acteur *a = l[i]; float dx = a->pos.x - cam.pos.x, dz = a->pos.z - cam.pos.z, q = sqrtf(dx * dx + dz * dz); if (!cam_voit(a->pos.x, a->pos.y + .95f, a->pos.z, q < 20 ? 3.2f : 1.25f)) continue;
		float s = terrain_soleil(a->pos.x, a->pos.z); a->sol = a->sol < 0 ? s : a->sol + (s - a->sol) * .06f;
		int j = m++; while (j > 0 && loin[j - 1] > q) { vus[j] = vus[j - 1]; loin[j] = loin[j - 1]; j--; } vus[j] = a; loin[j] = q;
	}
	persos_vus = m;
	for (int i = 0; i < m; i++) { float G[NB_OS][12]; os_monde(vus[i], G, tenues[i][0], tenues[i][1]); for (int j = 0; j < NB_OS; j++) mul34(G[j], inv[j], peaux[i][j]); }
}

/* ombres au sol : la silhouette couchée sur la pente, une seule fois par pixel même quand les ombres se croisent */
void acteurs_ombres(void) {
	int fait = 0;
	for (int i = 0; i < persos_vus; i++) {
		const Acteur *a = vus[i]; if (loin[i] > 22) break;
		if (!fait) {
			fait = 1; sceGuClearStencil(0); sceGuClear(GU_STENCIL_BUFFER_BIT); sceGuEnable(GU_STENCIL_TEST); sceGuStencilFunc(GU_EQUAL, 0, 0xff); sceGuStencilOp(GU_KEEP, GU_KEEP, GU_INCR);
			sceGuDisable(GU_TEXTURE_2D); sceGuDisable(GU_LIGHTING); sceGuEnable(GU_DEPTH_TEST); sceGuDepthMask(1); sceGuDisable(GU_CULL_FACE); sceGuDisable(GU_FOG); sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0); if (!pr_active) sceGuDepthOffset(160);      /* devant la route et les bosses du sol des villes */
		}
		float k = (.30f + .70f * a->sol) * borner((22 - loin[i]) / 6, 0, 1), sx = he_ombre_x, sz = he_ombre_z; sceGuColor((u32)(118 * k) << 24 | 0x100a0c);
		float px = (terrain_y(a->pos.x + 1.5f, a->pos.z) - terrain_y(a->pos.x - .5f, a->pos.z)) / 2, pz = (terrain_y(a->pos.x, a->pos.z + 1) - terrain_y(a->pos.x, a->pos.z - 1)) / 2; px = borner(px, -.5f, .5f); pz = borner(pz, -.5f, .5f);      /* le bord d'un perron n'est pas une pente */
		ScePspFVector3 p = {a->pos.x, a->pos.y + .05f, a->pos.z}; ScePspFMatrix4 m = {{1, px, 0, 0}, {sx, px * sx + pz * sz, sz, 0}, {0, pz, 1, 0}, {0, 0, 0, 1}};
		sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); sceGumTranslate(&p); sceGumMultMatrix(&m); sceGumRotateY(a->cap); if (a->couche > 0) { sceGumRotateX(-a->pente_av * a->couche); sceGumRotateZ(a->pente_cote * a->couche); }
		const Perso *q = &persos[a->perso]; sceGumPushMatrix(); sceGumScale(&(ScePspFVector3){ech, ech, ech}); for (int j = 0; j < q->nb; j++) { const Element *z = &elements[q->e[j]]; morceaux(z->m[2], z->nb[2], peaux[i]); } sceGumPopMatrix(); if (a->arme >= 0 && !a->vide) arme_dessiner(a->arme, 2, tenues[i][0], 0, 0, 0);
	}
	if (!fait) return;
	sceGuDepthOffset(0); sceGumLoadIdentity(); sceGumUpdateMatrix(); sceGuDisable(GU_STENCIL_TEST); sceGuEnable(GU_TEXTURE_2D); sceGuEnable(GU_DEPTH_TEST); sceGuDepthMask(0); sceGuEnable(GU_CULL_FACE); sceGuEnable(GU_FOG); sceGuDisable(GU_BLEND); sceGuColor(0xffffffff);
}

void acteurs_dessiner(void) {
	if (!persos_vus) return;
	sceGuEnable(GU_LIGHTING); sceGuEnable(GU_LIGHT0); sceGuEnable(GU_LIGHT1); sceGuEnable(GU_LIGHT2); sceGuColorMaterial(GU_AMBIENT | GU_DIFFUSE); sceGuColor(0xffffffff);
	sceGuDisable(GU_BLEND); sceGuDisable(GU_ALPHA_TEST); sceGuEnable(GU_CULL_FACE); sceGuEnable(GU_DEPTH_TEST); sceGuDepthMask(0); sceGuEnable(GU_FOG);
	for (int i = 0; i < persos_vus; i++) {
		const Acteur *a = vus[i]; const Perso *p = &persos[a->perso]; int f = finesse(loin[i]); if (f < a->mini) f = a->mini;
		if (a->eclair > .02f) { float e = .62f * a->eclair, w = a->cap + a->torsion; ScePspFVector3 ec = {sinf(w), .12f, cosf(w)}; sceGuEnable(GU_LIGHT3); sceGuLight(3, GU_DIRECTIONAL, GU_DIFFUSE, &ec); sceGuLightColor(3, GU_DIFFUSE, ABGR(255, (int)(70 * e), (int)(150 * e), (int)(235 * e))); }      /* lueur de son propre coup de feu */
		else sceGuDisable(GU_LIGHT3);
		if (pr_active) sceGuFog(14, 330, decor_brume(a->pos.x - cam.pos.x, a->pos.z - cam.pos.z)); matrice(a);
		for (int j = 0; j < p->nb; j++) { const Element *e = &elements[p->e[j]]; tex_mettre(&e->tex, GU_TFX_MODULATE, GU_CLAMP, GU_CLAMP, -.45f); sceGumPushMatrix(); sceGumScale(&(ScePspFVector3){ech, ech, ech}); morceaux(e->m[f], e->nb[f], peaux[i]); if (!f && e->f[0]) { int d = a->famille >= F_MACHETTE, g = 2 + a->main_g; morceaux(e->f[d], e->nbf[d], peaux[i]); morceaux(e->f[g], e->nbf[g], peaux[i]); } sceGumPopMatrix(); }
		if (a->arme >= 0 && !a->vide) arme_dessiner(a->arme, f, tenues[i][0], a->glisse, a->chargeur_main ? tenues[i][1] : 0, 1);
	}
	sceGumLoadIdentity(); sceGumUpdateMatrix(); sceGuDisable(GU_LIGHTING); sceGuDisable(GU_LIGHT0); sceGuDisable(GU_LIGHT1); sceGuDisable(GU_LIGHT2); sceGuDisable(GU_LIGHT3);
}
