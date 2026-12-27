/* Les personnages : squelette et gestes communs, maillages à trois finesses par élément (tête, haut, gilet, pantalon, fusil).
   Les gestes sont gardés en rotations : transitions sans écrasement, tête qui suit du regard, visée vers le haut ou le bas.
   La puce graphique déforme elle-même les maillages (morceaux de 8 os au plus). Fichier : outils/persos/exporter.py */
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <malloc.h>
#include <pspkernel.h>
#include "prairie.h"

enum { OS_BASSIN, OS_DOS = 7, OS_BUSTE, OS_POITRINE, OS_COU = 18, OS_TETE };
typedef struct { u8 os[8], nb_os, poids; u16 nb_sommets, nb_index, nb_tri; void *s; u16 *index; } Morceau;
typedef struct { Tex tex; int nb[3]; Morceau *m[3]; } Element;
typedef struct { char nom[24], groupe[28]; int nb, e[8]; } Perso;
typedef struct { char nom[12]; u16 nb, boucle; float ips; V3 *t; s16 (*q)[NB_OS][4]; float moyen[7][4]; } Geste;      /* moyen : jambes, position moyenne sur le cycle */
typedef struct { float q[NB_OS][4]; V3 t; } Pose;
static Element *elements; static Perso *persos; static Geste gestes[NB_GESTES]; int nb_persos;
static s8 pere[NB_OS]; static V3 loc[NB_OS]; static float inv[NB_OS][12], ech;
int persos_finesse = -1, persos_vus;

static void q_norme(float *q) { float l = 1 / sqrtf(q[0] * q[0] + q[1] * q[1] + q[2] * q[2] + q[3] * q[3] + 1e-12f); for (int i = 0; i < 4; i++) q[i] *= l; }
int persos_charger(const char *chemin) {
	static const char *noms[NB_GESTES] = {"calme", "surveille", "marche", "course", "accroupi", "acc_marche", "vise", "vise_marche", "genou"};
	FILE *f = fopen(chemin, "rb"); if (!f) return -1;
	char tag[4]; u32 n[4]; fread(tag, 1, 4, f); fread(n, 4, 4, f); fread(&ech, 4, 1, f);
	if (memcmp(tag, "PER1", 4) || n[0] != NB_OS || n[1] != NB_GESTES) { fclose(f); return -2; }
	fread(pere, 1, NB_OS, f); fread(loc, sizeof(V3), NB_OS, f); fread(inv, 48, NB_OS, f);
	for (u32 i = 0; i < n[1]; i++) {
		Geste g; fread(g.nom, 1, 12, f); fread(&g.nb, 2, 2, f); fread(&g.ips, 4, 1, f);
		g.t = malloc(g.nb * sizeof(V3)); g.q = malloc(g.nb * NB_OS * 8); if (!g.t || !g.q) { fclose(f); return -4; }
		fread(g.t, sizeof(V3), g.nb, f); fread(g.q, NB_OS * 8, g.nb, f); memset(g.moyen, 0, sizeof g.moyen);
		for (int k = 1; k < 7; k++) { float *m = g.moyen[k]; for (int j = 0; j < g.nb; j++) { const s16 *a = g.q[j][k], *b = g.q[0][k]; float s = a[0] * (float)b[0] + a[1] * (float)b[1] + a[2] * (float)b[2] + a[3] * (float)b[3] < 0 ? -1 : 1; for (int l = 0; l < 4; l++) m[l] += a[l] * s; } q_norme(m); }
		for (int k = 0; k < NB_GESTES; k++) if (!strncmp(g.nom, noms[k], 12)) gestes[k] = g;
	}
	for (int k = 0; k < NB_GESTES; k++) if (!gestes[k].q) { fclose(f); return -5; }
	elements = calloc(n[2], sizeof(Element));
	for (u32 i = 0; i < n[2]; i++) {
		Element *e = &elements[i]; if (tex_lire(f, &e->tex, 0)) { fclose(f); return -4; }
		for (int l = 0; l < 3; l++) {
			u16 h[2]; fread(h, 2, 2, f); e->nb[l] = h[0]; e->m[l] = calloc(h[0], sizeof(Morceau));
			for (int k = 0; k < h[0]; k++) {
				Morceau *m = &e->m[l][k]; u16 q[4]; fread(m->os, 1, 8, f); fread(q, 2, 4, f); m->nb_os = q[0] & 255; m->poids = q[0] >> 8; m->nb_sommets = q[1]; m->nb_index = q[2]; m->nb_tri = q[3];
				int a = (m->nb_sommets * (m->poids + 14) + 3) & ~3, b = (m->nb_index * 2 + 3) & ~3; m->s = memalign(16, a); m->index = memalign(16, b); if (!m->s || !m->index) { fclose(f); return -4; }
				fread(m->s, 1, a, f); fread(m->index, 1, b, f);
			}
		}
	}
	nb_persos = n[3]; persos = calloc(nb_persos, sizeof(Perso)); int ok = (int)fread(persos, sizeof(Perso), nb_persos, f) == nb_persos;
	fclose(f); sceKernelDcacheWritebackAll(); return ok ? 0 : -3;
}
const char *perso_nom(int i) { return persos[i].nom; }
const char *perso_groupe(int i) { return persos[i].groupe; }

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
static int cycle(int g) { return g == G_MARCHE || g == G_COURSE || g == G_ACC_MARCHE || g == G_VISE_MARCHE; }
static void lire_pose(int g, float t, Pose *p) {
	const Geste *c = &gestes[g]; float f = t * c->ips; int i = (int)f; float u = f - i; i %= c->nb; int j = i + 1 < c->nb ? i + 1 : c->boucle ? 0 : i;
	for (int k = 0; k < NB_OS; k++) {
		const s16 *a = c->q[i][k], *b = c->q[j][k]; float s = a[0] * (float)b[0] + a[1] * (float)b[1] + a[2] * (float)b[2] + a[3] * (float)b[3] < 0 ? -u : u;
		for (int l = 0; l < 4; l++) p->q[k][l] = a[l] * (1 - u) + b[l] * s; q_norme(p->q[k]);
	}
	p->t = (V3){c->t[i].x + (c->t[j].x - c->t[i].x) * u, c->t[i].y + (c->t[j].y - c->t[i].y) * u, c->t[i].z + (c->t[j].z - c->t[i].z) * u};
}
/* pose de l'instant : geste en cours (pas plus ou moins longs selon la vitesse), plus l'écart avec le geste d'avant, qui s'efface en douceur */
static void pose_actuelle(const Acteur *a, Pose *p) {
	lire_pose(a->geste, a->temps, p); float e = a->ampleur - 1;
	if (e > .01f && cycle(a->geste)) { for (int i = 1; i < 7; i++) { const float *m = gestes[a->geste].moyen[i]; float *q = p->q[i], s = q[0] * m[0] + q[1] * m[1] + q[2] * m[2] + q[3] * m[3] < 0 ? -e : e; for (int l = 0; l < 4; l++) q[l] += q[l] * e - m[l] * s; q_norme(q); } p->t.y -= .11f * e; }
	if (a->melange <= 0) return; float k = adoucir(a->melange);
	for (int i = 0; i < NB_OS; i++) { float o[4] = {a->ecart[i][0] * k, a->ecart[i][1] * k, a->ecart[i][2] * k, 1 + (a->ecart[i][3] - 1) * k}; q_norme(o); q_mul(p->q[i], o, p->q[i]); }
	p->t.x += a->ecart_t.x * k; p->t.y += a->ecart_t.y * k; p->t.z += a->ecart_t.z * k;
}
float geste_duree(int g) { return gestes[g].nb / gestes[g].ips; }
static int bas(int g) { return g == G_ACCROUPI || g == G_ACC_MARCHE || g == G_GENOU; }
void acteur_geste(Acteur *a, int g) {
	if (g == a->geste) return;
	Pose p, n; pose_actuelle(a, &p); a->temps = cycle(g) && cycle(a->geste) ? a->temps / geste_duree(a->geste) * geste_duree(g) : cycle(g) ? 0 : alea() * geste_duree(g) * .5f; a->fondu = bas(g) != bas(a->geste) ? .46f : .30f; a->geste = g; lire_pose(g, a->temps, &n);
	for (int i = 0; i < NB_OS; i++) { float c[4] = {-n.q[i][0], -n.q[i][1], -n.q[i][2], n.q[i][3]}, *e = a->ecart[i]; q_mul(c, p.q[i], e); if (e[3] < 0) for (int k = 0; k < 4; k++) e[k] = -e[k]; }
	a->ecart_t = (V3){p.t.x - n.t.x, p.t.y - n.t.y, p.t.z - n.t.z}; a->melange = 1;
}
/* fait avancer le geste ; en marche, la cadence et la longueur des pas suivent la vitesse (les pieds ne glissent pas). Rend 1 quand un pied se pose */
int acteur_animer(Acteur *a, float dt) {
	static const float nature[NB_GESTES] = {0, 0, .97f, 4.5f, 0, .47f, 0, .97f, 0}; float allure = 1, am = 1;      /* vitesse naturelle de chaque geste, en m/s */
	if (nature[a->geste] > 0) { float r = borner(fabsf(a->vitesse) / nature[a->geste], .6f, 3.2f); if (a->geste == G_COURSE) allure = r; else { am = borner(powf(r, .56f), 1, 1.48f); allure = r / am; } if (a->vitesse < 0) allure = -allure; }
	a->ampleur += (am - a->ampleur) * borner(dt * 6, 0, 1); float d = geste_duree(a->geste); int p0 = (int)(a->temps / d * 2 + .15f); a->temps += dt * allure; int p1 = (int)(a->temps / d * 2 + .15f); while (a->temps >= d) a->temps -= d; while (a->temps < 0) a->temps += d;
	if (a->melange > 0) a->melange -= dt / a->fondu; if (a->melange < 0) a->melange = 0; return cycle(a->geste) && p0 != p1;
}
/* la tête se tourne vers un point (oui = 1) ou revient droit devant */
void acteur_regarder(Acteur *a, float dt, int oui, V3 p) {
	float c = 0, t = 0;
	if (oui) {
		float dx = p.x - a->pos.x, dz = p.z - a->pos.z; c = fmodf(atan2f(dx, dz) - a->cap, 2 * PI); if (c > PI) c -= 2 * PI; if (c < -PI) c += 2 * PI;
		if (fabsf(c) > 1.9f) c = 0; else { t = borner(atan2f(p.y - a->pos.y - (bas(a->geste) ? 1.1f : 1.62f), sqrtf(dx * dx + dz * dz) + .2f), -.42f, .42f); c = borner(c, -1.12f, 1.12f); }
	}
	float k = borner(dt * 4.5f, 0, 1); a->tete_cap += (c - a->tete_cap) * k; a->tete_tang += (t - a->tete_tang) * k;
}

static void os_monde(const Acteur *a, float G[NB_OS][12]) {
	Pose p; pose_actuelle(a, &p); float vi = a->visee / 3;
	for (int i = 0; i < NB_OS; i++) {
		float L[12]; q_mat(p.q[i], L); V3 t = pere[i] < 0 ? p.t : loc[i]; L[3] = t.x; L[7] = t.y; L[11] = t.z;
		if (pere[i] < 0) memcpy(G[i], L, 48); else mul34(G[pere[i]], L, G[i]);
		if (i >= OS_DOS && i <= OS_POITRINE) { if (fabsf(vi) > .002f) tourner(G[i], 0, vi); }
		else if (i == OS_COU) tourner(G[i], a->tete_cap * .38f, a->tete_tang * .35f);
		else if (i == OS_TETE) tourner(G[i], a->tete_cap * .62f, a->tete_tang * .65f);
	}
}
/* position d'un os dans la prairie (caméra sur le visage, essais) */
V3 acteur_os(const Acteur *a, int os) {
	float G[NB_OS][12]; os_monde(a, G); float s = sinf(a->cap), c = cosf(a->cap), x = G[os][3], y = G[os][7], z = G[os][11]; return (V3){a->pos.x + x * c + z * s, a->pos.y + y, a->pos.z + z * c - x * s};
}

/* ---- dessin ---- */
static void morceaux(const Element *e, int l, float os[NB_OS][12]) {
	for (int k = 0; k < e->nb[l]; k++) {
		const Morceau *m = &e->m[l][k];
		for (int i = 0; i < m->nb_os; i++) {
			const float *M = os[m->os[i]]; ScePspFMatrix4 b; b.x.x = M[0]; b.x.y = M[4]; b.x.z = M[8]; b.x.w = 0; b.y.x = M[1]; b.y.y = M[5]; b.y.z = M[9]; b.y.w = 0; b.z.x = M[2]; b.z.y = M[6]; b.z.z = M[10]; b.z.w = 0;
			b.w.x = M[3] / ech; b.w.y = M[7] / ech; b.w.z = M[11] / ech; b.w.w = 1; sceGuBoneMatrix(i, &b);
		}
		stat_appels++; stat_tris += m->nb_tri;
		sceGumDrawArray(GU_TRIANGLE_STRIP, GU_WEIGHTS(m->poids) | GU_WEIGHT_8BIT | GU_TEXTURE_16BIT | GU_NORMAL_8BIT | GU_VERTEX_16BIT | GU_INDEX_16BIT | GU_TRANSFORM_3D, m->nb_index, m->index, m->s);
	}
}
static void matrice(const Acteur *a) {
	ScePspFVector3 p = {a->pos.x, a->pos.y, a->pos.z}, e = {ech, ech, ech}; sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); sceGumTranslate(&p); sceGumRotateY(a->cap); if (fabsf(a->penche) > .002f) sceGumRotateZ(a->penche); sceGumScale(&e);
}
/* finesse du maillage selon la taille à l'écran */
static int finesse(float d) { d *= cam.tv / .4142f; return persos_finesse >= 0 ? persos_finesse : d < 7.5f ? 0 : d < 21 ? 1 : 2; }

/* ceux que la caméra voit, du plus proche au plus lointain, et la pose de chacun pour cette image */
static const Acteur *vus[MAX_ACTEURS]; static float loin[MAX_ACTEURS], peaux[MAX_ACTEURS][NB_OS][12];
void acteurs_preparer(Acteur *const *l, int n) {
	int m = 0;
	for (int i = 0; i < n; i++) {
		Acteur *a = l[i]; float dx = a->pos.x - cam.pos.x, dz = a->pos.z - cam.pos.z, q = sqrtf(dx * dx + dz * dz); if (!cam_voit(a->pos.x, a->pos.y + .95f, a->pos.z, q < 20 ? 3.2f : 1.25f)) continue;
		float s = terrain_soleil(a->pos.x, a->pos.z); a->sol = a->sol < 0 ? s : a->sol + (s - a->sol) * .06f;
		int j = m++; while (j > 0 && loin[j - 1] > q) { vus[j] = vus[j - 1]; loin[j] = loin[j - 1]; j--; } vus[j] = a; loin[j] = q;
	}
	persos_vus = m;
	for (int i = 0; i < m; i++) { float G[NB_OS][12]; os_monde(vus[i], G); for (int j = 0; j < NB_OS; j++) mul34(G[j], inv[j], peaux[i][j]); }
}

/* ombres au sol : la silhouette couchée sur la pente, une seule fois par pixel même quand les ombres se croisent */
void acteurs_ombres(int clairiere) {
	int fait = 0;
	for (int i = 0; i < persos_vus; i++) {
		const Acteur *a = vus[i]; if (loin[i] > 22) break;
		if (!fait) {
			fait = 1; sceGuClearStencil(0); sceGuClear(GU_STENCIL_BUFFER_BIT); sceGuEnable(GU_STENCIL_TEST); sceGuStencilFunc(GU_EQUAL, 0, 0xff); sceGuStencilOp(GU_KEEP, GU_KEEP, GU_INCR);
			sceGuDisable(GU_TEXTURE_2D); sceGuDisable(GU_LIGHTING); if (clairiere) sceGuEnable(GU_DEPTH_TEST); else sceGuDisable(GU_DEPTH_TEST); sceGuDepthMask(1); sceGuDisable(GU_CULL_FACE); sceGuDisable(GU_FOG); sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0);
		}
		float k = fmaxf(.30f + .70f * a->sol, a->studio) * borner((22 - loin[i]) / 6, 0, 1), L = clairiere ? .95f : 2.9f, sx = -SOLEIL.x / .9890f * L, sz = -SOLEIL.z / .9890f * L; sceGuColor((u32)((clairiere ? 205 : 118) * k) << 24 | 0x100a0c);
		float px = (terrain_y(a->pos.x + 1.5f, a->pos.z) - terrain_y(a->pos.x - .5f, a->pos.z)) / 2, pz = (terrain_y(a->pos.x, a->pos.z + 1) - terrain_y(a->pos.x, a->pos.z - 1)) / 2;
		ScePspFVector3 p = {a->pos.x, a->pos.y + (clairiere ? .07f : .02f), a->pos.z}, e = {ech, ech, ech}; ScePspFMatrix4 m = {{1, px, 0, 0}, {sx, px * sx + pz * sz, sz, 0}, {0, pz, 1, 0}, {0, 0, 0, 1}};
		sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); sceGumTranslate(&p); sceGumMultMatrix(&m); sceGumRotateY(a->cap); sceGumScale(&e);
		const Perso *q = &persos[a->perso]; for (int j = 0; j < q->nb; j++) morceaux(&elements[q->e[j]], 2, peaux[i]);
	}
	if (!fait) return;
	sceGumLoadIdentity(); sceGumUpdateMatrix(); sceGuDisable(GU_STENCIL_TEST); sceGuEnable(GU_TEXTURE_2D); sceGuEnable(GU_DEPTH_TEST); sceGuDepthMask(0); sceGuEnable(GU_CULL_FACE); sceGuEnable(GU_FOG); sceGuDisable(GU_BLEND); sceGuColor(0xffffffff);
}

void acteurs_dessiner(void) {
	if (!persos_vus) return;
	sceGuEnable(GU_LIGHTING); sceGuEnable(GU_LIGHT0); sceGuEnable(GU_LIGHT1); sceGuEnable(GU_LIGHT2); sceGuColorMaterial(GU_AMBIENT | GU_DIFFUSE); sceGuColor(0xffffffff);
	sceGuDisable(GU_BLEND); sceGuDisable(GU_ALPHA_TEST); sceGuEnable(GU_CULL_FACE); sceGuEnable(GU_DEPTH_TEST); sceGuDepthMask(0); sceGuEnable(GU_FOG);
	ScePspFVector3 so = {SOLEIL.x, SOLEIL.y + .06f, SOLEIL.z}, ci = {.30f, .90f, .32f}, he = {.80f, -.35f, .30f}, fa = {-.62f, .45f, .64f};
	for (int i = 0; i < persos_vus; i++) {
		const Acteur *a = vus[i]; const Perso *p = &persos[a->perso]; int f = finesse(loin[i]); if (f < a->mini) f = a->mini; float st = a->studio, k = .58f + .42f * fmaxf(a->sol, st), c = 1 + .06f * st;
		/* soleil rasant et chaud (à l'ombre d'une bosse, il s'éteint), ciel mauve, léger rebond de l'herbe ; écran de choix : une lumière douce de face */
		sceGuLight(0, GU_DIRECTIONAL, GU_DIFFUSE, &so); sceGuLightColor(0, GU_DIFFUSE, ABGR(255, (int)(128 * k), (int)(196 * k), (int)(255 * k)));
		sceGuLight(1, GU_DIRECTIONAL, GU_DIFFUSE, &ci); sceGuLightColor(1, GU_DIFFUSE, ABGR(255, (int)(84 * c), (int)(76 * c), (int)(74 * c)));
		sceGuLight(2, GU_DIRECTIONAL, GU_DIFFUSE, &he); sceGuLightColor(2, GU_DIFFUSE, ABGR(255, 16, 24, 24)); sceGuAmbient(ABGR(255, (int)(80 * c), (int)(74 * c), (int)(76 * c)));
		if (st > .02f) { sceGuEnable(GU_LIGHT3); sceGuLight(3, GU_DIRECTIONAL, GU_DIFFUSE, &fa); sceGuLightColor(3, GU_DIFFUSE, ABGR(255, (int)(118 * st), (int)(134 * st), (int)(150 * st))); } else sceGuDisable(GU_LIGHT3);
		sceGuFog(14, 330, decor_brume(a->pos.x - cam.pos.x, a->pos.z - cam.pos.z)); matrice(a);
		for (int j = 0; j < p->nb; j++) { const Element *e = &elements[p->e[j]]; tex_mettre(&e->tex, GU_TFX_MODULATE, GU_CLAMP, GU_CLAMP, -.45f); morceaux(e, f, peaux[i]); }
	}
	sceGumLoadIdentity(); sceGumUpdateMatrix(); sceGuDisable(GU_LIGHTING); sceGuDisable(GU_LIGHT0); sceGuDisable(GU_LIGHT1); sceGuDisable(GU_LIGHT2); sceGuDisable(GU_LIGHT3);
}
