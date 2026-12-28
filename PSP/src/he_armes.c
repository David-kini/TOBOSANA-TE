/* Les armes de Patrick, reprises de la prairie d'essai (prairie/src/armes.c) : modèles, fiches, et ce que fait celui qui les porte : recul, recharge, pompe, changement d'arme.
   Chargeur, réserve, cadence et durée de recharge sont ceux de MAKILA (armes.c, recopiés par heros.c) : l'équilibre des missions ne change pas. La grenade et la bombe, que la prairie n'a pas, tiennent dans la main droite. */
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <malloc.h>
#include <pspkernel.h>
#include "he_moteur.h"

typedef struct { u16 nb_index, nb_tri; void *s; u16 *index; } Piece;
static struct { Tex tex; Piece p[3][3]; } modeles[NB_ARMES]; static float ech; static Tex icones; static int icones_ok;
int balles[NB_ARMES], reserves[NB_ARMES];
/* famille et mesures viennent du fichier ; le reste se règle ici.
   nom, calibre, chargeur, tir (0 coup par coup, 1 rafale, 2 pompe), coups par seconde, recul, relèvement, dispersion, flamme, fumée, impact, recharge (s), son, volume, douille */
Arme armes[NB_ARMES] = {
	[HA_MACHETTE] = {.nom = "Machette", .calibre = "lame de 43 cm", .impact = 1.0f, .icone = 0},
	[HA_AK] = {0, {0}, {0}, {0}, {0}, {0}, {0}, "AK-47", "7,62 x 39 mm", 30, 1, 10.0f, 1.00f, 1.00f, .012f, 1.00f, 1.0f, 1.0f, 2.3f, SON_AK, .80f, 1, 6},
	[HA_SVD] = {0, {0}, {0}, {0}, {0}, {0}, {0}, "Dragunov", "7,62 x 54 mm R, lunette", 10, 0, 2.6f, 1.75f, 1.70f, .002f, 1.15f, 1.2f, 1.45f, 2.5f, SON_TIR_SNIPER, .95f, 2, 10},
	[HA_VSS] = {0, {0}, {0}, {0}, {0}, {0}, {0}, "VSS", "9 x 39 mm, silencieux", 10, 1, 9.0f, .60f, .55f, .005f, .0f, .7f, .85f, 2.2f, SON_TIR_SILENCE, .60f, 1, 11},
	[HA_POMPE] = {0, {0}, {0}, {0}, {0}, {0}, {0}, "Fusil à pompe", "calibre 12", 6, 2, 1.15f, 2.30f, 2.10f, .055f, 1.70f, 2.0f, 1.0f, .52f, SON_TIR_POMPE, 1.0f, 3, 12},
	[HA_SCORPION] = {0, {0}, {0}, {0}, {0}, {0}, {0}, "Scorpion", "7,65 x 17 mm", 20, 1, 14.0f, .42f, .55f, .024f, .60f, .5f, .45f, 1.9f, SON_TIR_PM, .66f, 1, 13},
	[HA_PISTOLET] = {0, {0}, {0}, {0}, {0}, {0}, {0}, "Pistolet", ".45 ACP", 7, 0, 5.0f, .95f, 1.60f, .012f, .75f, .7f, .7f, 1.7f, SON_TIR_PISTOLET, .78f, 1, 14},
	[HA_GRENADE] = {.famille = F_MACHETTE, .bout = {.012f, .30f, .04f}, .fil = {.012f, .27f, 0}, .milieu = {.012f, .29f, .02f}, .nom = "Grenade", .calibre = "", .icone = 15},
	[HA_BOMBE] = {.famille = F_MACHETTE, .bout = {.012f, .30f, .04f}, .fil = {.012f, .27f, 0}, .milieu = {.012f, .29f, .02f}, .nom = "Bombe", .calibre = "", .icone = 16},
};
static const char *const FICHIER[NB_ARMES] = {"machette", "ak", "svd", "vss", "pompe", "scorpion", "pistolet"};      /* noms dans data/heros_armes.bin */

int he_armes_charger(const char *chemin, const char *ic) {
	FILE *f = fopen(chemin, "rb"); if (!f) return -1;
	char tag[4]; u32 n; fread(tag, 1, 4, f); fread(&n, 4, 1, f); fread(&ech, 4, 1, f); if (memcmp(tag, "ARM1", 4) || n > NB_ARMES) { fclose(f); return -2; }
	for (u32 z = 0; z < n; z++) {
		char nom[16]; u32 fam; float v[23]; fread(nom, 1, 16, f); int i = 0; while (i < NB_ARMES && (!FICHIER[i] || strncmp(nom, FICHIER[i], 16))) i++; if (i == NB_ARMES) { fclose(f); return -3; } Arme *a = &armes[i]; fread(&fam, 4, 1, f); fread(v, 4, 23, f); a->famille = fam; memcpy(a->main_g, v, 48); a->visee[0] = v[12]; a->visee[1] = v[13]; a->bout = (V3){v[14], v[15], v[16]}; a->fil = (V3){v[17], v[18], v[19]}; a->milieu = (V3){v[20], v[21], v[22]};
		if (tex_lire(f, &modeles[i].tex, 0)) { fclose(f); return -4; }
		for (int l = 0; l < 3; l++) {
			u32 np; fread(&np, 4, 1, f);
			for (u32 k = 0; k < np; k++) {
				u32 q; u16 h[4]; fread(&q, 4, 1, f); fread(h, 2, 4, f); Piece *p = &modeles[i].p[l][q < 3 ? q : 0]; int t = (h[0] * 14 + 3) & ~3, u = (h[1] * 2 + 3) & ~3; p->nb_index = h[1]; p->nb_tri = h[2]; p->s = memalign(16, t); p->index = memalign(16, u); if (!p->s || !p->index) { fclose(f); return -4; }
				fread(p->s, 1, t, f); fread(p->index, 1, u, f);
				if (!l && q == 1) {                    /* place du chargeur : milieu de la pièce, bas compris */
					float mn[3] = {9, 9, 9}, mx[3] = {-9, -9, -9}; const u8 *s = p->s; for (int j = 0; j < h[0]; j++) { const s16 *w = (const s16 *)(s + j * 14 + 8); for (int c = 0; c < 3; c++) { float x = w[c] * ech / 32768; if (x < mn[c]) mn[c] = x; if (x > mx[c]) mx[c] = x; } }
					a->prise_ch = (V3){(mn[0] + mx[0]) / 2 - .0118f, (mn[1] + mx[1]) / 2, mn[2] + (mx[2] - mn[2]) * .42f};
				}
			}
		}
		if (i == HA_POMPE) a->prise_ch = (V3){0, .372f, -.085f}; balles[i] = a->chargeur;      /* fusil à pompe : les cartouches entrent par-dessous */
	}
	fclose(f); f = fopen(ic, "rb"); if (f) { icones_ok = !tex_lire(f, &icones, 0); fclose(f); } sceKernelDcacheWritebackAll(); return 0;
}

static void poser(const float *m) {
	ScePspFMatrix4 b; b.x.x = m[0] * ech; b.x.y = m[4] * ech; b.x.z = m[8] * ech; b.x.w = 0; b.y.x = m[1] * ech; b.y.y = m[5] * ech; b.y.z = m[9] * ech; b.y.w = 0; b.z.x = m[2] * ech; b.z.y = m[6] * ech; b.z.z = m[10] * ech; b.z.w = 0; b.w.x = m[3]; b.w.y = m[7]; b.w.z = m[11]; b.w.w = 1; sceGumMultMatrix(&b);
}
int he_detonateur;
/* grenade (corps, bouchon, cuillère), bombe (pain, sangle, boîtier) et détonateur (boîtier, bouton, antenne) dans la main droite : des pavés arrondis, sans texture */
static void explosif(int i, const float *W) {
	static const float FORMES[3][3][6] = {{{0, 0, 0, .031f, .042f, .031f}, {0, .047f, 0, .012f, .016f, .012f}, {.024f, .030f, 0, .004f, .032f, .010f}}, {{0, 0, .03f, .035f, .055f, .105f}, {0, 0, .03f, .037f, .057f, .012f}, {.041f, 0, .03f, .010f, .022f, .030f}}, {{0, .010f, 0, .017f, .050f, .024f}, {.002f, .034f, .018f, .010f, .012f, .010f}, {0, .095f, -.014f, .0025f, .048f, .0025f}}};
	static const u32 TEINTES[3][3] = {{0xff3c5434, 0xff585c60, 0xff34444c}, {0xff3c5464, 0xff181c20, 0xff2c3034}, {0xff2a2e32, 0xff2020b0, 0xff505458}}; const int f0 = i == HA_BOMBE && he_detonateur ? 2 : i - HA_GRENADE; enum { M = 8, N = 5 }; typedef struct { u32 c; float nx, ny, nz, x, y, z; } SommetF;
	sceGuDisable(GU_TEXTURE_2D); sceGumPushMatrix(); { ScePspFMatrix4 b; b.x.x = W[0]; b.x.y = W[4]; b.x.z = W[8]; b.x.w = 0; b.y.x = W[1]; b.y.y = W[5]; b.y.z = W[9]; b.y.w = 0; b.z.x = W[2]; b.z.y = W[6]; b.z.z = W[10]; b.z.w = 0; b.w.x = W[3]; b.w.y = W[7]; b.w.z = W[11]; b.w.w = 1; sceGumMultMatrix(&b); }
	SommetF *v = sceGuGetMemory(3 * M * N * 6 * sizeof(SommetF)); int k = 0; const float e = i == HA_GRENADE ? 1 : .35f;      /* 1 : ellipsoïde ; plus petit : coins à peine arrondis */
	for (int p = 0; p < 3; p++) for (int a = 0; a < M; a++) for (int b = 0; b < N; b++) for (int q = 0; q < 6; q++) {
		static const u8 A[6] = {0, 1, 1, 0, 1, 0}, B[6] = {0, 0, 1, 0, 1, 1}; float t = (a + A[q] + .5f) * 2 * PI / M, u = -PI / 2 + (b + B[q]) * PI / N, x = cosf(u) * cosf(t), y = sinf(u), z = cosf(u) * sinf(t); const float *f = FORMES[f0][p]; float s = p ? .35f : e;
		#define ARRONDI(w) ((w) < 0 ? -powf(-(w), s) : powf((w), s))
		v[k++] = (SommetF){TEINTES[f0][p], x, y, z, .020f + f[0] + ARRONDI(x) * f[3], .285f + f[1] + ARRONDI(y) * f[4], .012f + f[2] + ARRONDI(z) * f[5]};
		#undef ARRONDI
	}
	sceGuDisable(GU_CULL_FACE); sceGumDrawArray(GU_TRIANGLES, GU_COLOR_8888 | GU_NORMAL_32BITF | GU_VERTEX_32BITF | GU_TRANSFORM_3D, k, 0, v); sceGuEnable(GU_CULL_FACE); sceGumPopMatrix(); sceGuEnable(GU_TEXTURE_2D);
}
void arme_dessiner(int i, int l, const float *W, float glisse, const float *chargeur, int peinte) {
	if (i < 0 || i >= NB_ARMES) return; if (i >= HA_GRENADE) { if (peinte) explosif(i, W); return; } if (peinte) tex_mettre(&modeles[i].tex, GU_TFX_MODULATE, GU_CLAMP, GU_CLAMP, -.45f);
	for (int k = 0; k < 3; k++) {
		const Piece *p = &modeles[i].p[l][k]; if (!p->s) continue; float m[12]; memcpy(m, k == 1 && chargeur ? chargeur : W, 48);
		if (k == 2 && glisse > 0) { float d = -.085f * glisse; m[3] += m[1] * d; m[7] += m[5] * d; m[11] += m[9] * d; }
		sceGumPushMatrix(); poser(m); stat_appels++; stat_tris += p->nb_tri; sceGumDrawArray(GU_TRIANGLE_STRIP, GU_TEXTURE_16BIT | GU_NORMAL_8BIT | GU_VERTEX_16BIT | GU_INDEX_16BIT | GU_TRANSFORM_3D, p->nb_index, p->index, p->s); sceGumPopMatrix();
	}
}
/* silhouette de l'arme, l pixels de large (2 pour 1) */
void arme_icone(int i, float x, float y, float l, u32 c) {
	if (!icones_ok || i < 0 || (i = armes[i].icone) < 0) return; struct { float u, v; u32 c; float x, y, z; } *w = sceGuGetMemory(2 * sizeof *w); float u = (i % 3) * 85 + .5f, v = (i / 3) * 42 + .5f;
	w[0].u = u; w[0].v = v; w[0].c = c; w[0].x = x; w[0].y = y; w[0].z = 0; w[1].u = u + 84; w[1].v = v + 41; w[1].c = c; w[1].x = x + l; w[1].y = y + l * 41 / 84; w[1].z = 0;
	tex_mettre(&icones, GU_TFX_MODULATE, GU_CLAMP, GU_CLAMP, 0); sceGuTexLevelMode(GU_TEXTURE_CONST, 0); sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0); sceGuDrawArray(GU_SPRITES, GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_2D, 2, 0, w);
}

/* ---- celui qui porte l'arme ---- */
void acteur_prendre(Acteur *a, int i, int tout_de_suite) {
	if (tout_de_suite) { a->arme = a->suivante = i; a->change = a->range = 0; a->vide = 0; a->recharge_t = 0; a->lieu = armes[i].famille == F_LONG; a->coup = -1; acteur_changer(a, armes[i].famille, a->geste, -1); a->melange = 0; a->tient = armes[i].famille == F_LONG; return; }
	if (i == a->suivante) return; a->suivante = i; a->recharge_t = 0; if (a->change > .24f) a->change = .24f;      /* on enchaîne sans revenir en garde */
}
int acteur_recharger(Acteur *a) {
	const Arme *r = &armes[a->arme]; if (r->famille > F_COURT || a->recharge_t > 0 || a->suivante != a->arme || balles[a->arme] >= r->chargeur || reserves[a->arme] <= 0 || a->geste == G_SE_COUCHER || a->geste == G_SE_LEVER) return 0;
	a->recharge_t = .001f; return 1;
}
static float phase(float u, float a, float b) { return adoucir((u - a) / (b - a)); }
#define T_RANGER .26f          /* la main va au dos ou à la hanche */
#define T_PASSER .12f          /* l'arme change ; du dos à la hanche si besoin */
#define T_REVENIR .30f
void acteur_armes_maj(Acteur *a, float dt) {
	if (a->arme < 0) return; const Arme *r = &armes[a->arme]; int g = a->geste, au_sol = g == G_RAMPE || g == G_SE_COUCHER || g == G_SE_LEVER, vise = g == G_VISE || g == G_GENOU || g == G_VISE_MARCHE || g == G_COUCHE; const int joueur = 1;
	/* changement d'arme : ranger, passer, revenir */
	if (a->suivante != a->arme || a->change > 0) {
		float av = a->change; a->change += dt; if (av == 0 && joueur) son_jouer(SONP_CHANGER, .5f, 0);
		if (a->change < T_RANGER) { a->range = a->change / T_RANGER; if (av == 0) a->lieu = r->famille == F_LONG; }
		else if (a->change < T_RANGER + T_PASSER) { a->range = 1; a->vide = 1; float but = armes[a->suivante].famille == F_LONG; a->lieu += (but > a->lieu ? 1 : -1) * dt / T_PASSER * 1.1f; a->lieu = borner(a->lieu, 0, 1); }
		else {
			if (a->suivante != a->arme) { a->arme = a->suivante; r = &armes[a->arme]; a->lieu = r->famille == F_LONG; a->glisse = a->recul = a->recul_v = a->recul_an = a->recul_av = 0; a->coup = -1; acteur_changer(a, r->famille, g, -1); }
			a->vide = 0; a->range = 1 - (a->change - T_RANGER - T_PASSER) / T_REVENIR; if (a->range <= 0) { a->range = 0; a->change = 0; }
		}
	}
	int longue = r->famille == F_LONG; a->epaule += ((longue && vise && a->recharge_t <= 0 ? 1.f : 0.f) - a->epaule) * borner(dt * 9, 0, 1); a->tient += ((longue && !au_sol ? 1.f : 0.f) - a->tient) * borner(dt * 9, 0, 1);
	a->main_g = longue ? (a->tient > .45f ? 0 : 1) : r->famille == F_COURT ? (g == G_ACCROUPI || g == G_ACC_MARCHE || g == G_VISE || g == G_VISE_MARCHE || g == G_GENOU || g == G_COUCHE || g == G_COURSE ? 2 : 1) : g == G_COURSE ? 2 : 1;      /* arme courte : la main gauche ne se referme que sur la crosse */ if (a->recharge > .3f) a->main_g = a->chargeur_main ? 0 : 1;
	/* recul : deux ressorts amortis, l'arme recule et le canon se lève */
	a->recul_v += (-420 * a->recul - 30 * a->recul_v) * dt; a->recul += a->recul_v * dt; a->recul_av += (-300 * a->recul_an - 26 * a->recul_av) * dt; a->recul_an += a->recul_av * dt; if (fabsf(a->recul) < .002f && fabsf(a->recul_v) < .02f) a->recul = a->recul_v = 0; if (fabsf(a->recul_an) < .0004f && fabsf(a->recul_av) < .004f) a->recul_an = a->recul_av = 0;
	if (a->eclair > 0) a->eclair = fmaxf(0, a->eclair - dt * 17);
	/* pompe : la main gauche recule puis revient, la cartouche vide saute */
	if (a->glisse_t > 0) { float v = a->glisse_t; a->glisse_t += dt; float u = a->glisse_t - .24f; a->glisse = u < 0 ? 0 : u < .16f ? adoucir(u / .16f) : 1 - adoucir((u - .16f) / .20f); if (v < .24f && a->glisse_t >= .24f && joueur) son_jouer(SONP_POMPE, .75f, 0); if (v < .40f && a->glisse_t >= .40f) tir_douille(a); if (u > .36f) a->glisse_t = a->glisse = 0; }
	/* recharge : la main gauche ôte le chargeur, en prend un à la ceinture, le remet ; fusil à pompe : une cartouche à la fois */
	if (a->recharge_t > 0) {
		float T = r->recharge, u0 = a->recharge_t / T; a->recharge_t += dt; float u = a->recharge_t / T;
		#define A(x) (u0 < (x) && u >= (x))
		if (r->tir == 2) {
			float debut = .30f / T; int n = r->chargeur - balles[a->arme]; float v = u - debut; a->recharge = phase(u, 0, debut); a->penche_arme = a->recharge; float w = v < 0 ? 0 : v - floorf(v); a->ceinture = v < 0 ? 0 : w < .5f ? phase(w, 0, .45f) : 1 - phase(w, .5f, .95f);
			if (v >= 1 && floorf(u0 - debut) != floorf(v)) { balles[a->arme]++; reserves[a->arme]--; if (joueur) son_jouer(SONP_CHARGEUR_MIS, .5f, 0); if (n <= 1 || reserves[a->arme] <= 0) { a->recharge_t = -1; } }
		} else {
			a->recharge = phase(u, 0, .13f) * (1 - phase(u, .84f, .98f)); a->ceinture = phase(u, .24f, .44f) * (1 - phase(u, .50f, .70f)); a->penche_arme = phase(u, .02f, .16f) * (1 - phase(u, .80f, .96f)); a->chargeur_main = u > .19f && u < .71f;
			if (joueur) { if (A(.19f)) son_jouer(SONP_CHARGEUR_OTE, .6f, -.1f); if (A(.71f)) son_jouer(SONP_CHARGEUR_MIS, .7f, -.1f); if (A(.86f)) son_jouer(SONP_CULASSE, .7f, 0); }
			if (A(.72f)) { int n = r->chargeur - balles[a->arme]; if (n > reserves[a->arme]) n = reserves[a->arme]; balles[a->arme] += n; reserves[a->arme] -= n; } if (u >= 1) a->recharge_t = 0;
		}
		#undef A
		if (a->recharge_t < 0) a->recharge_t = 0; if (a->recharge_t == 0) a->chargeur_main = 0;
	} else { a->recharge = fmaxf(0, a->recharge - dt * 5); a->penche_arme = fmaxf(0, a->penche_arme - dt * 5); a->ceinture = fmaxf(0, a->ceinture - dt * 5); a->chargeur_main = 0; }
}
