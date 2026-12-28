#include <pspkernel.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <malloc.h>
#include <pspgu.h>
#include <pspgum.h>
#include "monde.h"
#include "graphismes.h"
#include "climat.h"
#include "gu_base.h"
#include "realisme.h"
static float sol_terrain(float x, float z);   /* le terrain seul ; monde_sol ajoute le plancher des maisons ouvertes */

static int nm, n; static float x0, z0, pas; static float *haut;
static Morceau *morceaux;
int monde_stat_tris, monde_stat_appels, monde_stat_tex, monde_tex_vram, monde_tex_ram;
typedef struct { int w, h, niv, drapeau, vram, court; u32 *clut; u8 *px[4]; u32 *clut0; } Tex;   /* clut0 : palette d'origine de la carte (clut = palette du climat) */   /* px : swizzlé, en VRAM si vram */   /* drapeau 1 = découpée, 2 = ombre mélangée, 3 = découpée qui bouge au vent (pack 02), 4 = posée sur le sol (pack 03) */
/* carte MKW4 (pack 03) : sol à 2 m ; cm = cellules par morceau, herbe[] = 1 si la cellule prend le grain d'herbe (matériau mat_herbe) */
static int v4, cm = 8, mat_herbe; static u8 *herbe;
#define MAX_TEX 31   /* Kivunda avec les packs 01 à 03 : 21 textures */
static Tex tex[MAX_TEX]; static int nb_tex, tex_actuelle = -1;
/* matériau 0 = sans texture ; sinon texture 8 bits à palette (CLUT), avec mipmaps */
static void choisir_tex(int mat) {
	if (mat == tex_actuelle) return;
	tex_actuelle = mat;
	if (mat <= 0 || mat > nb_tex) { sceGuDisable(GU_TEXTURE_2D); sceGuDisable(GU_ALPHA_TEST); sceGuDisable(GU_BLEND); sceGuEnable(GU_CULL_FACE); sceGuDepthMask(GU_FALSE); return; }
	Tex *t = &tex[mat - 1];
	if (t->drapeau == 1 || t->drapeau == 3) {   /* feuillage, herbe : test alpha, vu des deux côtés */
		sceGuEnable(GU_ALPHA_TEST); sceGuAlphaFunc(GU_GREATER, 0x80, 0xff); sceGuDisable(GU_CULL_FACE);
		sceGuDisable(GU_BLEND); sceGuDepthMask(GU_FALSE);
	} else if (t->drapeau == 4) {   /* route, chemins, flaques : mélangés, juste après le sol */
		sceGuDisable(GU_ALPHA_TEST); sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0);
		sceGuDepthMask(GU_TRUE); sceGuEnable(GU_CULL_FACE);
	} else if (t->drapeau == 2 || t->drapeau == 5) {   /* ombre : mélangée, n'écrit pas la profondeur */
		sceGuDisable(GU_ALPHA_TEST); sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0);
		sceGuDepthMask(GU_TRUE); sceGuEnable(GU_CULL_FACE);
	} else {
		sceGuDisable(GU_ALPHA_TEST); sceGuDisable(GU_BLEND); sceGuEnable(GU_CULL_FACE); sceGuDepthMask(GU_FALSE);
	}
	sceGuEnable(GU_TEXTURE_2D);
	sceGuClutMode(GU_PSM_8888, 0, 0xff, 0);
	sceGuClutLoad(256 / 8, t->clut);
	sceGuTexMode(GU_PSM_T8, t->niv - 1, 0, 1);   /* swizzlé */
	for (int l = 0; l < t->niv; l++) sceGuTexImage(l, t->w >> l, t->h >> l, t->w >> l, t->px[l]);
	sceGuTexFlush();
	monde_stat_tex++;
	sceGuTexFunc(GU_TFX_MODULATE, t->drapeau ? GU_TCC_RGBA : GU_TCC_RGB);
	sceGuTexFilter(GU_LINEAR_MIPMAP_LINEAR, GU_LINEAR);
	sceGuTexLevelMode(GU_TEXTURE_AUTO, climat && t == tex ? 0.75f : 0.0f);   /* pack 04 : grain du sol adouci à mi-distance (anneau moucheté autour du joueur) ; texture inchangée */
	sceGuTexWrap(GU_REPEAT, GU_REPEAT);
	sceGuTexScale(1.0f, 1.0f); sceGuTexOffset(0, t->drapeau == 6 ? -fmodf(((sceKernelGetSystemTimeLow() & 0x3fffffff) * 1e-6f) * 0.45f, 1.0f) : 0);   /* 6 : eau d'un ruisseau, la texture descend le courant */
}
void monde_tex_oublier(void) { tex_actuelle = -1; }
float monde_tan_h = 0.95f;   /* tangente du demi-champ horizontal (mise à jour par la caméra) */
/* 27/12 : détail automatique. Grande foule + décor chargé (plus de 130 000 triangles) : les petites herbes et les modèles fins s'arrêtent plus près, peu à peu ; tout revient quand l'image s'allège */
extern int perso_stat_tris; static float detail = 1;
float monde_detail(void) { return detail; }
static void regler_detail(void) {   /* 28/12 : limites selon le réglage « Graphismes » */
	int t = perso_stat_tris + monde_stat_tris; if (t > gfx->tris_haut) detail -= 0.01f; else if (t < gfx->tris_bas) detail += 0.005f;
	if (detail < gfx->detail_min) detail = gfx->detail_min; if (detail > gfx->detail_max) detail = gfx->detail_max;
}
#define LOD_PRES 48.0f        /* groupes « près seulement » (touffes, petits bouquets) dessinés à moins de 48 m */

/* couleur du sol en (x, z), interpolée dans la grille du morceau */
static u32 couleur_sol(float x, float z) {
	int nmc = (int)(sqrtf((float)nm) + 0.5f);
	float fx = (x - x0) / pas, fz = (z - z0) / pas;
	int gi = (int)fx, gj = (int)fz;
	if (gi < 0) gi = 0; if (gj < 0) gj = 0; if (gi > n - 2) gi = n - 2; if (gj > n - 2) gj = n - 2;
	float u = fx - gi, v = fz - gj; if (u < 0) u = 0; if (u > 1) u = 1; if (v < 0) v = 0; if (v > 1) v = 1;
	int mi = gi / cm, mj = gj / cm, L = cm + 1; if (mi >= nmc) mi = nmc - 1; if (mj >= nmc) mj = nmc - 1;
	Morceau *m = &morceaux[mj * nmc + mi];
	int li = gi - mi * cm, lj = gj - mj * cm;
	u32 a = m->sv[lj * L + li].c, b = m->sv[lj * L + li + 1].c, c = m->sv[(lj + 1) * L + li].c, d = m->sv[(lj + 1) * L + li + 1].c;
	u32 r = 0xff000000;
	for (int ch = 0; ch < 24; ch += 8) {
		float ca = (a >> ch) & 255, cb = (b >> ch) & 255, cc = (c >> ch) & 255, cd = (d >> ch) & 255;
		float k = (ca * (1 - u) + cb * u) * (1 - v) + (cc * (1 - u) + cd * u) * v;
		r |= ((u32)k & 255) << ch;
	}
	return r;
}

/* petit morceau de sol très fin (0,5 m) sous la caméra : la PSP écarte les triangles qui passent derrière la caméra
   (trou blanc en bas de l'écran) ; avec de petits triangles, il ne manque plus rien de visible. */
static u16 index_pres[16 * 16 * 6]; static SommetT *pres_v; static float pres_x, pres_z;   /* gardés pour y projeter les ombres (même image) */
int monde_sans_sol;   /* 27/12 : le sol est dessiné ailleurs (la prairie, pr_terrain.c) */
static void sol_pres(float px, float pz) {
	if (monde_sans_sol) return;
	static int pret = 0;
	if (!pret) {
		int k = 0;
		for (int j = 0; j < 16; j++) for (int i = 0; i < 16; i++) {
			int a = j * 17 + i, b = a + 1, c = a + 17, d = c + 1;
			index_pres[k++] = a; index_pres[k++] = c; index_pres[k++] = b; index_pres[k++] = d; index_pres[k++] = b; index_pres[k++] = c;
		}
		pret = 1; sceKernelDcacheWritebackRange(index_pres, sizeof index_pres);
	}
	SommetT *v = sceGuGetMemory(17 * 17 * sizeof(SommetT));
	float bx = floorf(px * 2) * 0.5f - 4, bz = floorf(pz * 2) * 0.5f - 4; pres_v = v; pres_x = bx; pres_z = bz;
	for (int j = 0; j < 17; j++) for (int i = 0; i < 17; i++) {
		SommetT *o = &v[j * 17 + i];
		o->x = bx + i * 0.5f; o->z = bz + j * 0.5f; o->y = sol_terrain(o->x, o->z) + 0.015f;
		o->u = o->x / 2.5f; o->v = o->z / 2.5f; o->c = couleur_sol(o->x, o->z);
	}
	if (v4) {   /* deux grains : terre, puis herbe (mêmes cellules que le sol du morceau) */
		u16 *ix = sceGuGetMemory(16 * 16 * 6 * 2), *t = ix, *h = ix + 16 * 16 * 6;
		for (int j = 0; j < 16; j++) for (int i = 0; i < 16; i++) {
			int gi = (int)((bx + i * 0.5f + 0.25f - x0) / pas), gj = (int)((bz + j * 0.5f + 0.25f - z0) / pas), g = gi >= 0 && gj >= 0 && gi < n - 1 && gj < n - 1 && herbe[gj * (n - 1) + gi];
			u16 *s = &index_pres[(j * 16 + i) * 6]; if (g) h -= 6;
			u16 *o = g ? h : t; for (int k = 0; k < 6; k++) o[k] = s[k];
			if (!g) t += 6;
		}
		const int VI = GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D | GU_INDEX_16BIT; int nt = t - ix;
		if (nt) { choisir_tex(1); sceGuDrawArray(GU_TRIANGLES, VI, nt, ix, v); }
		if (nt < 16 * 16 * 6) { choisir_tex(mat_herbe); sceGuDrawArray(GU_TRIANGLES, VI, 16 * 16 * 6 - nt, h, v); }
		return;
	}
	choisir_tex(1);
	sceGuDrawArray(GU_TRIANGLES, GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D | GU_INDEX_16BIT, 16 * 16 * 6, index_pres, v);
}
static u16 *index_fin;   /* grille 17 x 17 : 512 triangles */
#define FIN 17
static int nb_hor; static SommetC *horizon;
static int nb_boites; static Boite *boites;
static int nb_abris;   /* abris.c */
#define BOITES_EXTRA 44
static int nb_boites_carte;   /* v1.5 : au-delà, obstacles posés par une mission (épaves, véhicules garés) */
static int nb_cercles; static Cercle *cercles;
/* 24/12 : cercles rangés par x : une collision ne regarde que ceux de la bonne bande (la foule fait beaucoup plus d'appels) */
static float cercle_rmax;
static int cercle_ordre(const void *a, const void *b) { float d = ((const Cercle *)a)->x - ((const Cercle *)b)->x; return d < 0 ? -1 : d > 0; }
static void cercles_ranger(void) { qsort(cercles, nb_cercles, sizeof(Cercle), cercle_ordre); cercle_rmax = 0; for (int i = 0; i < nb_cercles; i++) if (cercles[i].r > cercle_rmax) cercle_rmax = cercles[i].r; }
static u8 flaque[MAX_TEX];   /* 1 : cette texture montre de l'eau (flaques) */
static int eau_couleur(u32 o) { int r = o & 255, v = o >> 8 & 255, b = o >> 16 & 255, mx = r > v ? r : v, mn = r < v ? r : v; if (b > mx) mx = b; if (b < mn) mn = b; return (o >> 24) > 0x80 && mx - mn < 20 && b >= r - 8 && mx > 50; }
static u32 *feuille0[MAX_TEX]; static int contre_jour;   /* palettes des feuillages sous le climat du moment (feuilles_soleil) */
int monde_nb_points; PointCarte *monde_points;
float monde_demi;

int monde_charger(const char *chemin) {
	FILE *f = fopen(chemin, "rb");
	if (!f) return -1;
	char tag[4]; fread(tag, 1, 4, f);
	v4 = !memcmp(tag, "MKW4", 4); int v3 = v4 || !memcmp(tag, "MKW3", 4);
	if (memcmp(tag, "MKW2", 4) && !v3) { fclose(f); return -2; }
	u32 u; fread(&u, 4, 1, f); nm = u;
	fread(&x0, 4, 1, f); fread(&z0, 4, 1, f); fread(&pas, 4, 1, f); fread(&u, 4, 1, f); n = u;
	monde_demi = -x0 - 2.0f;
	cm = 8; if (v4) { fread(&u, 4, 1, f); cm = u; fread(&u, 4, 1, f); mat_herbe = u; }
	haut = malloc(4 * n * n); fread(haut, 4, n * n, f);
	if (v4) { herbe = malloc((n - 1) * (n - 1)); fread(herbe, 1, (n - 1) * (n - 1), f); }
	fread(&u, 4, 1, f); nb_tex = u; rl_reserver();
	for (int i = 0; i < nb_tex && i < MAX_TEX; i++) {
		Tex *t = &tex[i];
		u16 h4[4]; fread(h4, 2, 4, f); t->w = h4[0]; t->h = h4[1]; t->niv = h4[2]; t->drapeau = h4[3] & 255; t->court = h4[3] >> 8;   /* 27/12 : court : rien au-delà de 100 m (ombres au sol, pelouse, marquages, trottoirs) */
		t->clut = memalign(16, 1024); fread(t->clut, 4, 256, f); t->clut0 = memalign(16, 1024); memcpy(t->clut0, t->clut, 1024);
		int total = 0; for (int l = 0; l < t->niv; l++) total += (t->w >> l) * (t->h >> l);
		u8 *dest = gu_vram_texture(total), *ecrire;
		t->vram = dest != 0;
		if (!dest) dest = memalign(16, total);
		ecrire = t->vram ? (u8 *)((u32)dest | 0x40000000) : dest;   /* VRAM : écriture sans cache */
		u8 *tmp = memalign(16, t->w * t->h);
		for (int l = 0; l < t->niv; l++) {
			int w = t->w >> l, h = t->h >> l;
			fread(tmp, 1, w * h, f);
			if (!l) { flaque[i] = 0; if (t->drapeau == 4) { int e = 0; for (int k = 0; k < w * h; k++) e += eau_couleur(t->clut0[tmp[k]]); flaque[i] = e > w * h / 25; } }
			if (l < 2 && w * h > 32 * 32 && t->w <= 256 && (t->drapeau == 0 || t->drapeau == 4)) rl_relief(tmp, w, h, t->clut0, i == 0 || t->drapeau == 4 || (v4 && i + 1 == mat_herbe) ? 6 : 12);   /* pas les planches d'enseignes (512) ni les feuillages */
			gu_swizzle8(ecrire, tmp, w, h);
			t->px[l] = dest; dest += w * h; ecrire += w * h;
		}
		free(tmp);
		if (t->vram) monde_tex_vram += total; else { monde_tex_ram += total; sceKernelDcacheWritebackAll(); }
	}
#ifdef TEST_MEM
	extern unsigned rl_us; { FILE *g = fopen("ms0:/rl.txt", "a"); if (g) { fprintf(g, "relief %u ms\n", rl_us / 1000); fclose(g); } } unsigned rl_t0 = sceKernelGetSystemTimeLow(), rl_s = 0;
#endif
	morceaux = calloc(nm, sizeof(Morceau));
	for (int i = 0; i < nm; i++) {
		Morceau *m = &morceaux[i];
		fread(&m->cx, 4, 4, f);
		u16 a[2]; fread(a, 2, 2, f); fread(&u, 4, 1, f);
		m->nsv = a[0]; m->nsi = a[1]; m->ng = u;
		if (v4) fread(m->part, 2, 4, f);
		m->sv = memalign(16, sizeof(SommetT) * m->nsv); fread(m->sv, sizeof(SommetT), m->nsv, f);
#ifdef TEST_MEM
		rl_t0 = sceKernelGetSystemTimeLow();
#endif
		for (int k = 0; k < m->nsv; k++) m->sv[k].c = rl_bruit_sol(m->sv[k].c, m->sv[k].x, m->sv[k].z);
#ifdef TEST_MEM
		rl_s += sceKernelGetSystemTimeLow() - rl_t0; if (i == nm - 1) { FILE *g = fopen("ms0:/rl.txt", "a"); if (g) { fprintf(g, "bruit %u ms\n", rl_s / 1000); fclose(g); } }
#endif
		m->si = memalign(16, 2 * m->nsi + 2); fread(m->si, 2, m->nsi, f);
		if (m->nsi & 1) fseek(f, 2, SEEK_CUR);
		m->g = calloc(m->ng ? m->ng : 1, sizeof(Groupe));
		for (int k = 0; k < m->ng; k++) {
			u32 h2[2]; fread(h2, 4, 2, f); m->g[k].mat = h2[0] & 0xffff; m->g[k].lod = v3 ? h2[0] >> 16 : 0; m->g[k].n = h2[1];
			if (v3 && h2[0] & 0x80000000) {   /* groupe compact */
				m->g[k].lod = (h2[0] >> 16) & 0x7fff; fread(&m->g[k].uv, 4, 1, f);
				m->g[k].c = memalign(16, sizeof(SommetC16) * h2[1]); fread(m->g[k].c, sizeof(SommetC16), h2[1], f); continue;
			}
			m->g[k].v = memalign(16, sizeof(SommetT) * h2[1]); fread(m->g[k].v, sizeof(SommetT), h2[1], f);
		}
	}
	fread(&u, 4, 1, f); nb_hor = u; horizon = memalign(16, sizeof(SommetC) * nb_hor); fread(horizon, sizeof(SommetC), nb_hor, f);
	fread(&u, 4, 1, f); nb_boites = u; nb_boites_carte = nb_boites; boites = malloc(sizeof(Boite) * (nb_boites + BOITES_EXTRA)); fread(boites, sizeof(Boite), nb_boites, f);
	fread(&u, 4, 1, f); nb_cercles = u; cercles = malloc(sizeof(Cercle) * nb_cercles); fread(cercles, sizeof(Cercle), nb_cercles, f); cercles_ranger();
	fread(&u, 4, 1, f); monde_nb_points = u; monde_points = malloc(sizeof(PointCarte) * u); fread(monde_points, sizeof(PointCarte), u, f);
	fclose(f);
	/* sol fin (2 m) des morceaux proches : les grands triangles qui touchent la caméra sont écartés par la PSP (trous) */
	index_fin = memalign(16, 2 * 16 * 16 * 6);
	int k = 0;
	for (int j = 0; j < 16; j++) for (int i = 0; i < 16; i++) {
		int a = j * FIN + i, b = a + 1, c = a + FIN, d = c + 1;
		index_fin[k++] = a; index_fin[k++] = c; index_fin[k++] = b; index_fin[k++] = d; index_fin[k++] = b; index_fin[k++] = c;
	}
	for (int m = 0; m < nm && !v4; m++) {   /* MKW4 : le sol du fichier est déjà à 2 m */
		Morceau *mo = &morceaux[m];
		mo->fin = memalign(16, sizeof(SommetT) * FIN * FIN);
		for (int j = 0; j < FIN; j++) for (int i = 0; i < FIN; i++) {
			int i0 = i / 2, j0 = j / 2, i1 = (i + 1) / 2, j1 = (j + 1) / 2;
			SommetT *a = &mo->sv[j0 * 9 + i0], *b = &mo->sv[j0 * 9 + i1], *c = &mo->sv[j1 * 9 + i0], *d = &mo->sv[j1 * 9 + i1];
			SommetT *o = &mo->fin[j * FIN + i];
			o->x = (a->x + b->x) * 0.5f; o->z = (a->z + c->z) * 0.5f; o->y = monde_sol(o->x, o->z); o->u = o->x / 2.5f; o->v = o->z / 2.5f;
			u32 col = 0xff000000;
			for (int ch = 0; ch < 24; ch += 8) {
				u32 s2 = ((a->c >> ch) & 255) + ((b->c >> ch) & 255) + ((c->c >> ch) & 255) + ((d->c >> ch) & 255);
				col |= ((s2 / 4) & 255) << ch;
			}
			o->c = col;
		}
	}
	return 0;
}

/* ---- maison qui s'effondre (v1.6) : la carte est en RAM, on déplace ses sommets et on garde les originaux pour la remettre debout */
typedef struct { SommetT *v; float x, y, z; u32 c; } Ruine;
static Ruine *ruine; static int nb_ruine, cap_ruine; static float ru_x, ru_z, ru_sol;
static float ru_h(int a, int b, int c) { unsigned n = (unsigned)(a * 73856093) ^ (unsigned)(b * 19349663) ^ (unsigned)(c * 83492791); n = (n ^ (n >> 13)) * 1274126177u; return ((n >> 8) & 0xffff) / 65535.0f; }
static void ruine_vider(void) { free(ruine); ruine = 0; nb_ruine = cap_ruine = 0; }
int monde_ruine_preparer(float cx, float cz) {
	if (nb_ruine) return nb_ruine;
	Boite *b = 0; for (int k = 0; k < nb_boites_carte && !b; k++) { float dx = cx - boites[k].cx, dz = cz - boites[k].cz; if (dx * dx + dz * dz < 1.5f * 1.5f && boites[k].h > 2.5f) b = &boites[k]; }
	if (!b) return 0;
	ru_x = b->cx; ru_z = b->cz; ru_sol = monde_sol(b->cx, b->cz);
	for (int passe = 0; passe < 2; passe++) {
		int n = 0;
		for (int m = 0; m < nm; m++) { Morceau *mo = &morceaux[m]; float dx = mo->cx - b->cx, dz = mo->cz - b->cz; if (dx * dx + dz * dz > (mo->r + 12) * (mo->r + 12)) continue;
			for (int g = 0; g < mo->ng; g++) for (int t = 0; mo->g[g].v && t + 2 < mo->g[g].n; t += 3) { SommetT *v = &mo->g[g].v[t];
				float x = (v[0].x + v[1].x + v[2].x) / 3 - b->cx, z = (v[0].z + v[1].z + v[2].z) / 3 - b->cz, y = (v[0].y + v[1].y + v[2].y) / 3 - ru_sol;
				float lx = x * b->c - z * b->s, lz = x * b->s + z * b->c; if (fabsf(lx) > b->hx + 0.9f || fabsf(lz) > b->hz + 0.9f || y < 0.12f) continue;
				if (passe) for (int j = 0; j < 3; j++) ruine[n + j] = (Ruine){&v[j], v[j].x, v[j].y, v[j].z, v[j].c};
				n += 3; } }
		if (!passe) { if (!n) return 0; ruine = malloc(n * sizeof(Ruine)); if (!ruine) return 0; cap_ruine = n; } else nb_ruine = n;
	}
	return nb_ruine;
}
void monde_ruine(float k) {
	if (k < 0) k = 0; if (k > 1) k = 1;
	for (int i = 0; i < nb_ruine; i++) { Ruine *r = &ruine[i]; SommetT *v = r->v;
		int a = (int)floorf(r->x / 1.3f), b = (int)floorf(r->y / 1.1f), c = (int)floorf(r->z / 1.3f);   /* des pans entiers tombent ensemble */
		float h1 = ru_h(a, b, c), h2 = ru_h(b, c, a), h3 = ru_h(c, a, b), h = r->y - ru_sol;
		float rr = sqrtf((r->x - ru_x) * (r->x - ru_x) + (r->z - ru_z) * (r->z - ru_z)) / 5.4f; if (rr > 1) rr = 1;
		float bas = h * (0.08f + 0.26f * h1 * h1) * (1.7f - 1.45f * rr) ; if (h < 1.0f) bas = h * (0.55f + 0.4f * h1);   /* le pied des murs reste */
		float u = k * (1.35f - 0.35f * h2) ; if (u > 1) u = 1; u = u * u;   /* chute accélérée, pans décalés */
		float q = h > 1 ? u : 0; v->y = ru_sol + h + (bas - h) * u; v->x = r->x + (h1 - 0.5f) * 2.4f * q + (r->x - ru_x) * 0.12f * q; v->z = r->z + (h3 - 0.5f) * 2.4f * q + (r->z - ru_z) * 0.12f * q;
		float s = 1 - 0.55f * k * (0.5f + 0.5f * h2); u32 o = r->c; v->c = (o & 0xff000000) | ((u32)(((o >> 16) & 255) * s) << 16) | ((u32)(((o >> 8) & 255) * s) << 8) | (u32)((o & 255) * s);
	}
	sceKernelDcacheWritebackAll();
}
void monde_ruine_reset(void) { if (!nb_ruine) return; for (int i = 0; i < nb_ruine; i++) { SommetT *v = ruine[i].v; v->x = ruine[i].x; v->y = ruine[i].y; v->z = ruine[i].z; v->c = ruine[i].c; } sceKernelDcacheWritebackAll(); ruine_vider(); }
/* 28/12 : scènes filmées près du sol. Les nouvelles cartes ont beaucoup d'herbes hautes : une touffe pouvait cacher tout le plan. Les plantes basses qui touchent un des
   disques (x, z, rayon) disparaissent le temps du plan : leurs triangles sont repliés sur un point, puis remis. Arbres, troncs, murs et collisions ne changent pas. */
typedef struct { void *v; int compact; union { float f[6]; short s[6]; } p; } Pli;
static Pli *plis; static int nb_plis, cap_plis;
void monde_plantes_remettre(void) {
	if (!nb_plis) return;
	for (int i = 0; i < nb_plis; i++) {
		const Pli *q = &plis[i];
		if (q->compact) { SommetC16 *v = q->v; for (int j = 0; j < 2; j++) { v[j].x = q->p.s[j * 3]; v[j].y = q->p.s[j * 3 + 1]; v[j].z = q->p.s[j * 3 + 2]; } }
		else { SommetT *v = q->v; for (int j = 0; j < 2; j++) { v[j].x = q->p.f[j * 3]; v[j].y = q->p.f[j * 3 + 1]; v[j].z = q->p.f[j * 3 + 2]; } }
	}
	nb_plis = 0; sceKernelDcacheWritebackAll();
}
static void plantes_oublier(void) { free(plis); plis = 0; nb_plis = cap_plis = 0; }
void monde_plantes_ecarter(const float (*d)[3], int nd) {
	monde_plantes_remettre();
	for (int m = 0; m < nm; m++) {
		const Morceau *mo = &morceaux[m]; int pres = 0; const float k = mo->r / 32768;
		for (int i = 0; i < nd; i++) { float dx = mo->cx - d[i][0], dz = mo->cz - d[i][1], r = mo->r + d[i][2]; if (d[i][2] > 0 && dx * dx + dz * dz < r * r) pres = 1; }
		if (!pres) continue;
		for (int g = 0; g < mo->ng; g++) {
			const Groupe *gr = &mo->g[g]; const int dr = gr->mat > 0 && gr->mat <= nb_tex ? tex[gr->mat - 1].drapeau : 0; if ((dr != 1 && dr != 3) || gr->lod == 2 || gr->lod == 5) continue;
			for (int t = 0; t + 2 < gr->n; t += 3) {
				SommetC16 *c = gr->c ? gr->c + t : 0; SommetT *v = gr->c ? 0 : gr->v + t; int dedans = 0;
				const float x = c ? mo->cx + c->x * k : v->x, z = c ? mo->cz + c->z * k : v->z;
				for (int i = 0; i < nd; i++) { float dx = x - d[i][0], dz = z - d[i][1]; if (d[i][2] > 0 && dx * dx + dz * dz < d[i][2] * d[i][2]) dedans = 1; }
				if (!dedans) continue;
				float haut_ = -1e9f; for (int j = 0; j < 3; j++) { float y = c ? mo->cy + c[j].y * k : v[j].y; if (y > haut_) haut_ = y; }
				if (haut_ - monde_sol(x, z) > 2.2f) continue;   /* feuillage d'un arbre : il reste */
				if (nb_plis == cap_plis) { int n2 = cap_plis ? cap_plis * 2 : 256; Pli *q = n2 > 4096 ? 0 : realloc(plis, n2 * sizeof *plis); if (!q) { sceKernelDcacheWritebackAll(); return; } plis = q; cap_plis = n2; }
				Pli *q = &plis[nb_plis++]; q->compact = c != 0;
				if (c) { q->v = c + 1; for (int j = 0; j < 2; j++) { q->p.s[j * 3] = c[j + 1].x; q->p.s[j * 3 + 1] = c[j + 1].y; q->p.s[j * 3 + 2] = c[j + 1].z; c[j + 1].x = c->x; c[j + 1].y = c->y; c[j + 1].z = c->z; } }
				else { q->v = v + 1; for (int j = 0; j < 2; j++) { q->p.f[j * 3] = v[j + 1].x; q->p.f[j * 3 + 1] = v[j + 1].y; q->p.f[j * 3 + 2] = v[j + 1].z; v[j + 1].x = v->x; v[j + 1].y = v->y; v[j + 1].z = v->z; } }
			}
		}
	}
	sceKernelDcacheWritebackAll();
}
/* 28/12 : caméra par-dessus l'épaule (heros.c) : une branche ou un buisson entre l'objectif et Patrick ne doit pas remplir l'écran. Les feuillages qui touchent une des sphères
   (posées de l'objectif jusqu'à lui) se replient ; ils reviennent dès que la caméra s'éloigne. Même méthode que ci-dessus, avec la vraie distance au triangle */
static float triangle_d2(const float *p, const float *a, const float *b, const float *c) {
	const float ab[3] = {b[0] - a[0], b[1] - a[1], b[2] - a[2]}, ac[3] = {c[0] - a[0], c[1] - a[1], c[2] - a[2]}, ap[3] = {p[0] - a[0], p[1] - a[1], p[2] - a[2]};
	#define PS(u, v) ((u)[0] * (v)[0] + (u)[1] * (v)[1] + (u)[2] * (v)[2])
	const float d1 = PS(ab, ap), d2 = PS(ac, ap), aa = PS(ab, ab), cc = PS(ac, ac), bc = PS(ab, ac); float v, w, den = aa * cc - bc * bc;
	v = den > 1e-9f ? (cc * d1 - bc * d2) / den : 0; w = den > 1e-9f ? (aa * d2 - bc * d1) / den : 0;
	if (v < 0) { v = 0; w = cc > 0 ? d2 / cc : 0; } else if (w < 0) { w = 0; v = aa > 0 ? d1 / aa : 0; } else if (v + w > 1) { const float s = v + w; v /= s; w /= s; }
	v = v < 0 ? 0 : v > 1 ? 1 : v; w = w < 0 ? 0 : w > 1 ? 1 : w; if (v + w > 1) { const float s = v + w; v /= s; w /= s; }
	const float q[3] = {ap[0] - v * ab[0] - w * ac[0], ap[1] - v * ab[1] - w * ac[1], ap[2] - v * ab[2] - w * ac[2]}; return PS(q, q);
	#undef PS
}
void monde_feuilles_ecarter(const float (*s)[4], int ns) {
	enum { PORTEE = 3 };      /* un feuillage a son premier sommet à moins de 3 m de ce qu'il cache */
	monde_plantes_remettre(); float x0 = 1e9f, x1 = -1e9f, z0 = 1e9f, z1 = -1e9f;
	for (int i = 0; i < ns; i++) { if (s[i][0] < x0) x0 = s[i][0]; if (s[i][0] > x1) x1 = s[i][0]; if (s[i][2] < z0) z0 = s[i][2]; if (s[i][2] > z1) z1 = s[i][2]; }
	x0 -= PORTEE; x1 += PORTEE; z0 -= PORTEE; z1 += PORTEE; const int avant = nb_plis;
	for (int m = 0; m < nm; m++) {
		const Morceau *mo = &morceaux[m]; if (mo->cx + mo->r < x0 || mo->cx - mo->r > x1 || mo->cz + mo->r < z0 || mo->cz - mo->r > z1) continue;
		const float k = mo->r / 32768; const int ix0 = (int)((x0 - mo->cx) / k), ix1 = (int)((x1 - mo->cx) / k), iz0 = (int)((z0 - mo->cz) / k), iz1 = (int)((z1 - mo->cz) / k);
		for (int g = 0; g < mo->ng; g++) {
			const Groupe *gr = &mo->g[g]; const int dr = gr->mat > 0 && gr->mat <= nb_tex ? tex[gr->mat - 1].drapeau : 0; if ((dr != 1 && dr != 3) || gr->lod == 2 || gr->lod == 5) continue;
			for (int t = 0; t + 2 < gr->n; t += 3) {
				SommetC16 *c = gr->c ? gr->c + t : 0; SommetT *v = gr->c ? 0 : gr->v + t; float p[3][3];
				if (c) { if (c->x < ix0 || c->x > ix1 || c->z < iz0 || c->z > iz1) continue; for (int j = 0; j < 3; j++) { p[j][0] = mo->cx + c[j].x * k; p[j][1] = mo->cy + c[j].y * k; p[j][2] = mo->cz + c[j].z * k; } }
				else { if (v->x < x0 || v->x > x1 || v->z < z0 || v->z > z1) continue; for (int j = 0; j < 3; j++) { p[j][0] = v[j].x; p[j][1] = v[j].y; p[j][2] = v[j].z; } }
				int touche = 0; for (int i = 0; i < ns && !touche; i++) touche = triangle_d2(s[i], p[0], p[1], p[2]) < s[i][3] * s[i][3]; if (!touche) continue;
				if (nb_plis == cap_plis) { int n2 = cap_plis ? cap_plis * 2 : 256; Pli *q = n2 > 4096 ? 0 : realloc(plis, n2 * sizeof *plis); if (!q) goto fini; plis = q; cap_plis = n2; }
				Pli *q = &plis[nb_plis++]; q->compact = c != 0;
				if (c) { q->v = c + 1; for (int j = 0; j < 2; j++) { q->p.s[j * 3] = c[j + 1].x; q->p.s[j * 3 + 1] = c[j + 1].y; q->p.s[j * 3 + 2] = c[j + 1].z; c[j + 1].x = c->x; c[j + 1].y = c->y; c[j + 1].z = c->z; } }
				else { q->v = v + 1; for (int j = 0; j < 2; j++) { q->p.f[j * 3] = v[j + 1].x; q->p.f[j * 3 + 1] = v[j + 1].y; q->p.f[j * 3 + 2] = v[j + 1].z; v[j + 1].x = v->x; v[j + 1].y = v->y; v[j + 1].z = v->z; } }
			}
		}
	}
fini:
	if (nb_plis > avant) sceKernelDcacheWritebackAll();
}
/* 28/12 : part libre du segment a-b avant le premier triangle plein du décor (linteau, plafond, toit, auvent : ce que les boîtes de collision ne disent pas), pour la caméra */
float monde_plein(const float *a, const float *b) {
	const float d[3] = {b[0] - a[0], b[1] - a[1], b[2] - a[2]}; float u = 1, lo[3], hi[3]; for (int j = 0; j < 3; j++) { lo[j] = fminf(a[j], b[j]); hi[j] = fmaxf(a[j], b[j]); }
	for (int m = 0; m < nm; m++) {
		const Morceau *mo = &morceaux[m]; if (mo->cx + mo->r < lo[0] || mo->cx - mo->r > hi[0] || mo->cz + mo->r < lo[2] || mo->cz - mo->r > hi[2] || mo->r <= 0) continue;
		const float k = mo->r / 32768; const int x0 = (int)((lo[0] - mo->cx) / k), x1 = (int)((hi[0] - mo->cx) / k), y0 = (int)((lo[1] - mo->cy) / k), y1 = (int)((hi[1] - mo->cy) / k), z0 = (int)((lo[2] - mo->cz) / k), z1 = (int)((hi[2] - mo->cz) / k);
		for (int g = 0; g < mo->ng; g++) {
			const Groupe *gr = &mo->g[g]; if ((gr->mat > 0 && gr->mat <= nb_tex && tex[gr->mat - 1].drapeau) || gr->lod == 2 || gr->lod == 5) continue;
			for (int t = 0; t + 2 < gr->n; t += 3) {
				float p[3][3];
				if (gr->c) {
					const SommetC16 *c = gr->c + t; if ((c[0].y < y0 && c[1].y < y0 && c[2].y < y0) || (c[0].x < x0 && c[1].x < x0 && c[2].x < x0) || (c[0].x > x1 && c[1].x > x1 && c[2].x > x1) || (c[0].z < z0 && c[1].z < z0 && c[2].z < z0) || (c[0].z > z1 && c[1].z > z1 && c[2].z > z1) || (c[0].y > y1 && c[1].y > y1 && c[2].y > y1)) continue;
					for (int j = 0; j < 3; j++) { p[j][0] = mo->cx + c[j].x * k; p[j][1] = mo->cy + c[j].y * k; p[j][2] = mo->cz + c[j].z * k; }
				} else {
					const SommetT *v = gr->v + t; if ((v[0].y < lo[1] && v[1].y < lo[1] && v[2].y < lo[1]) || (v[0].x < lo[0] && v[1].x < lo[0] && v[2].x < lo[0]) || (v[0].x > hi[0] && v[1].x > hi[0] && v[2].x > hi[0]) || (v[0].z < lo[2] && v[1].z < lo[2] && v[2].z < lo[2]) || (v[0].z > hi[2] && v[1].z > hi[2] && v[2].z > hi[2]) || (v[0].y > hi[1] && v[1].y > hi[1] && v[2].y > hi[1])) continue;
					for (int j = 0; j < 3; j++) { p[j][0] = v[j].x; p[j][1] = v[j].y; p[j][2] = v[j].z; }
				}
				/* segment contre triangle (Möller-Trumbore), des deux côtés */
				const float e[3] = {p[1][0] - p[0][0], p[1][1] - p[0][1], p[1][2] - p[0][2]}, f[3] = {p[2][0] - p[0][0], p[2][1] - p[0][1], p[2][2] - p[0][2]}, h[3] = {d[1] * f[2] - d[2] * f[1], d[2] * f[0] - d[0] * f[2], d[0] * f[1] - d[1] * f[0]};
				const float det = e[0] * h[0] + e[1] * h[1] + e[2] * h[2]; if (fabsf(det) < 1e-7f) continue; const float n = 1 / det, s[3] = {a[0] - p[0][0], a[1] - p[0][1], a[2] - p[0][2]}, v = (s[0] * h[0] + s[1] * h[1] + s[2] * h[2]) * n; if (v < 0 || v > 1) continue;
				const float q[3] = {s[1] * e[2] - s[2] * e[1], s[2] * e[0] - s[0] * e[2], s[0] * e[1] - s[1] * e[0]}, w = (d[0] * q[0] + d[1] * q[1] + d[2] * q[2]) * n; if (w < 0 || v + w > 1) continue;
				const float r = (f[0] * q[0] + f[1] * q[1] + f[2] * q[2]) * n; if (r > 0 && r < u) u = r;
			}
		}
	}
	return u;
}
/* une boîte de plus de 2 m de haut (mur, maison) à moins de m mètres de ce point ? */
int monde_pres_mur(float x, float z, float m) {
	for (int k = 0; k < nb_boites; k++) { const Boite *b = &boites[k]; const float ex = x - b->cx, ez = z - b->cz; if (b->h > 2 && fabsf(ex * b->c - ez * b->s) < b->hx + m && fabsf(ex * b->s + ez * b->c) < b->hz + m) return 1; }
	return 0;
}
static void maisons_oublier(void);
void monde_liberer(void) {
	if (!morceaux) return;
	maisons_oublier();
	ruine_vider(); plantes_oublier();
	for (int m = 0; m < nm; m++) {
		Morceau *mo = &morceaux[m];
		free(mo->sv); free(mo->si); free(mo->fin);
		for (int k = 0; k < mo->ng; k++) { free(mo->g[k].v); free(mo->g[k].c); }
		free(mo->g);
	}
	free(morceaux); morceaux = 0;
	for (int i = 0; i < nb_tex && i < MAX_TEX; i++) { free(tex[i].clut); free(tex[i].clut0); if (!tex[i].vram) free(tex[i].px[0]); }
	rl_oublier(); memset(flaque, 0, sizeof flaque); for (int i = 0; i < MAX_TEX; i++) { free(feuille0[i]); feuille0[i] = 0; } nb_tex = 0; tex_actuelle = -1; monde_tex_vram = monde_tex_ram = 0;
	gu_vram_reset();
	free(herbe); herbe = 0; v4 = 0; cm = 8;
	free(haut); haut = 0; free(horizon); horizon = 0; free(boites); boites = 0; free(cercles); cercles = 0; free(monde_points); monde_points = 0;
	free(index_fin); index_fin = 0; nb_boites_carte = 0; nb_hor = nb_boites = nb_cercles = monde_nb_points = 0; nm = 0;
}

static float maisons_plancher(float x, float z);   /* maisons.c : 0,11 m dans une maison ouverte */
static float sol_terrain(float x, float z) {
	float fx = (x - x0) / pas, fz = (z - z0) / pas;
	int i = (int)fx, j = (int)fz;
	if (i < 0) i = 0; if (j < 0) j = 0; if (i > n - 2) i = n - 2; if (j > n - 2) j = n - 2;
	float u = fx - i, v = fz - j;
	if (u < 0) u = 0; if (u > 1) u = 1; if (v < 0) v = 0; if (v > 1) v = 1;
	float h00 = haut[j * n + i], h10 = haut[j * n + i + 1], h01 = haut[(j + 1) * n + i], h11 = haut[(j + 1) * n + i + 1];
	if (u + v <= 1) return h00 + (h10 - h00) * u + (h01 - h00) * v;
	return h11 + (h01 - h11) * (1 - u) + (h10 - h11) * (1 - v);
}

float monde_sol(float x, float z) { return sol_terrain(x, z) + maisons_plancher(x, z); }

/* vent (pack 02) : un seul cisaillement par morceau et par matériau de plantes, sans toucher aux sommets ; pied fixe, cime qui bouge de 1 à 2 % de sa hauteur */
static void vent_matrice(float sol, float force, const Morceau *m) {   /* m : sommets compacts, replacés autour du centre du morceau */
	ScePspFMatrix4 v; sceGumMatrixMode(GU_MODEL); gumLoadIdentity(&v);
	if (force > 0) {
		float t = (sceKernelGetSystemTimeLow() & 0x3fffffff) * 1e-6f, r = 0.6f + 0.4f * sinf(t * 0.37f);   /* rafales lentes */
		v.y.x = force * r * (0.6f + sinf(t * 1.7f)); v.y.z = force * r * 0.6f * sinf(t * 1.25f + 1.0f); v.w.x = -v.y.x * sol; v.w.z = -v.y.z * sol;
	}
	if (m) {
		float s = m->r;
		v.w.x += m->cx * v.x.x + m->cy * v.y.x + m->cz * v.z.x; v.w.y += m->cx * v.x.y + m->cy * v.y.y + m->cz * v.z.y; v.w.z += m->cx * v.x.z + m->cy * v.y.z + m->cz * v.z.z;
		v.x.x *= s; v.x.y *= s; v.x.z *= s; v.y.x *= s; v.y.y *= s; v.y.z *= s; v.z.x *= s; v.z.y *= s; v.z.z *= s;
	}
	sceGumLoadMatrix(&v); sceGumUpdateMatrix();
}
/* rendu en 2 temps : morceaux visibles (cône du champ réel), puis un passage par matériau
   (une seule texture chargée par matériau et par image) : opaques, découpées (feuillage), ombres mélangées */
#define MAX_VUS 128
static short vus[MAX_VUS]; static float vus_d2[MAX_VUS];
/* un matériau d'objets dans un morceau visible : filtre des distances ; 1 : < 48 m ; 2 : >= 48 m ; 3 : < 20 m ; 4 : 20 à 48 m ; 5 : >= 20 m (distance au morceau) */
static int lod_visible(int lod, float d2, float r) {
	int pres = d2 < (LOD_PRES + r) * (LOD_PRES + r), tres = d2 < (20 + r) * (20 + r);
	return lod == 0 || (lod == 1 && pres) || (lod == 2 && !pres) || (lod == 3 && tres) || (lod == 4 && pres && !tres) || (lod == 5 && !tres);
}
/* sol des cartes MKW4 : terre, herbe, sol fin sous la caméra, puis route, chemins et flaques. Ces derniers sont découpés sur les triangles du sol
   (même limite de distance : 20 m), donc exactement parallèles ; le décalage de profondeur suffit à éviter le scintillement. */
static void dessiner_sol4(int nb, float px, float pz) {
	const int VT = GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D;
	for (int h = 0; h < 2; h++) {
		choisir_tex(h ? mat_herbe : 1);
		for (int j = 0; j < nb; j++) {
			Morceau *m = &morceaux[vus[j]]; int pres = vus_d2[j] < (20 + m->r) * (20 + m->r);
			int d = pres ? 0 : m->part[0] + m->part[1], k = pres ? h : 2 + h; if (h) d += m->part[k - 1];
			if (m->part[k]) { sceGuDrawArray(GU_TRIANGLES, VT | GU_INDEX_16BIT, m->part[k], m->si + d, m->sv); monde_stat_tris += m->part[k] / 3; monde_stat_appels++; }
		}
	}
	sol_pres(px, pz);
}
/* 27/12 : ombres du soleil calculées pour toute la carte (drapeau 5 : 4 images, une par quart de carte), projetées d'en haut sur le sol déjà dessiné :
   les coordonnées de texture viennent de la position du sommet (matrice de texture), donc aucun triangle en plus en mémoire, même dans les pentes */
static void dessiner_ombres_sol(int nb) {
	const int VT = GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D | GU_INDEX_16BIT; int q = -1, nmc = (int)(sqrtf((float)nm) + 0.5f); float t = -x0;
	for (int fin = 1; fin >= 0; fin--) { q = -1;   /* d'abord le petit sol fin, qui écrit sa profondeur : les morceaux, dessinés ensuite un peu plus loin, n'y ajoutent pas une deuxième ombre */
	for (int mat = 1; mat <= nb_tex; mat++) {
		if (tex[mat - 1].drapeau != 5) continue;
		q++; int pris = 0, qi = q & 1, qj = q >> 1;
		for (int j = fin ? nb : 0; j < nb + fin; j++) {   /* j == nb : le petit sol fin sous la caméra */
			int n1 = 0; const u16 *ix; const SommetT *sv;
			if (j < nb) {
				if ((vus[j] % nmc >= nmc / 2) != qi || (vus[j] / nmc >= nmc / 2) != qj) continue;
				Morceau *m = &morceaux[vus[j]]; int pres = vus_d2[j] < (20 + m->r) * (20 + m->r); if (detail < 0.99f && vus_d2[j] > (60 + 450 * (detail - 0.45f) + m->r) * (60 + 450 * (detail - 0.45f) + m->r)) continue;
				n1 = pres ? m->part[0] + m->part[1] : m->part[2] + m->part[3]; ix = m->si + (pres ? 0 : m->part[0] + m->part[1]); sv = m->sv;
			} else {
				if (!pres_v || pres_x + 8 <= (qi - 1) * t || pres_x >= qi * t || pres_z + 8 <= (qj - 1) * t || pres_z >= qj * t) continue;
				u16 *o = sceGuGetMemory(16 * 16 * 6 * 2); ix = o; sv = pres_v;
				for (int b = 0; b < 16; b++) for (int a = 0; a < 16; a++) if ((pres_x + a * 0.5f + 0.25f >= 0) == qi && (pres_z + b * 0.5f + 0.25f >= 0) == qj) { memcpy(o + n1, &index_pres[(b * 16 + a) * 6], 12); n1 += 6; }
			}
			if (!n1) continue;
			if (!pris) {
				pris = 1; choisir_tex(mat); sceGuTexWrap(GU_CLAMP, GU_CLAMP); sceGuDepthOffset(fin ? 60 : 40); sceGuDepthMask(fin ? GU_FALSE : GU_TRUE); sceGuTexFunc(GU_TFX_REPLACE, GU_TCC_RGBA);
				ScePspFMatrix4 k; memset(&k, 0, sizeof k); k.x.x = k.z.y = 1 / t; k.w.x = 1 - qi; k.w.y = 1 - qj; k.w.z = k.w.w = 1;
				sceGumMatrixMode(GU_TEXTURE); sceGumLoadMatrix(&k); sceGumUpdateMatrix(); sceGumMatrixMode(GU_MODEL); sceGuTexMapMode(GU_TEXTURE_MATRIX, 0, 0); sceGuTexProjMapMode(GU_POSITION);
			}
			sceGuDrawArray(GU_TRIANGLES, VT, n1, ix, sv); monde_stat_tris += n1 / 3; monde_stat_appels++;
		}
		if (pris) { sceGuTexMapMode(GU_TEXTURE_COORDS, 0, 0); sceGuTexProjMapMode(GU_UV); sceGuDepthOffset(0); sceGuDepthMask(GU_TRUE); tex_actuelle = -1; }
	} }
	pres_v = 0;
}
/* rues, chemins, flaques (drapeau 4) : juste après le sol, pour toutes les cartes */
static void dessiner_poses(int nb) {
	const int VT = GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D;
	sceGuDepthOffset(24);
	for (int mat = 1; mat <= nb_tex; mat++) {
		if (tex[mat - 1].drapeau != 4) continue;
		int pris = 0;
		for (int j = 0; j < nb; j++) {
			Morceau *m = &morceaux[vus[j]]; if (tex[mat - 1].court && vus_d2[j] > (100 + m->r) * (100 + m->r)) continue;
			for (int g = 0; g < m->ng; g++) {
				Groupe *gr = &m->g[g]; if (gr->mat != mat || !lod_visible(gr->lod, vus_d2[j], m->r)) continue;
				if (!pris) { choisir_tex(mat); pris = 1; }
				sceGuDrawArray(GU_TRIANGLES, VT, gr->n, 0, gr->v); monde_stat_tris += gr->n / 3; monde_stat_appels++;
			}
		}
	}
	sceGuDepthOffset(0);
}
/* 28/12 : feuilles à contre-jour : la lumière les traverse, elles deviennent plus claires et plus jaunes quand on regarde vers le soleil. Seule la palette change, par petits pas */
static void feuilles_soleil(float dx, float dz) {
	float s[3]; int q = 0; if (rl_actif && gfx->realisme && rl_soleil(s)) { float c = (s[0] * dx + s[2] * dz) / (sqrtf(s[0] * s[0] + s[2] * s[2]) + 1e-4f); if (c > 0) q = (int)(c * c * 20 + 0.5f); }
	if (q == contre_jour) return; contre_jour = q;
	for (int i = 0; i < nb_tex && i < MAX_TEX; i++) {
		Tex *t = &tex[i]; if (!feuille0[i]) continue; const float g[3] = {1 + q * 0.014f, 1 + q * 0.015f, 1};
		for (int k = 0; k < 256; k++) { u32 o = feuille0[i][k], r = o & 0xff000000; for (int c = 0; c < 3; c++) { int v = (int)((o >> c * 8 & 255) * g[c]); r |= (u32)(v > 255 ? 255 : v) << c * 8; } t->clut[k] = r; }
		sceKernelDcacheWritebackRange(t->clut, 1024);
	}
}
/* reflet du ciel et des arbres sur les ruisseaux de la carte (drapeau 6) */
static void ruisseaux_reflet(int nb) {
	int pris = 0;
	for (int mat = 1; mat <= nb_tex; mat++) if (tex[mat - 1].drapeau == 6) for (int j = 0; j < nb; j++) {
		Morceau *m = &morceaux[vus[j]]; if (vus_d2[j] > (90 + m->r) * (90 + m->r)) continue;
		for (int g = 0; g < m->ng; g++) {
			Groupe *gr = &m->g[g]; if (gr->mat != mat || !lod_visible(gr->lod, vus_d2[j], m->r)) continue;
			if (!pris) { if (!rl_reflet_debut(1)) return; pris = 1; sceGuDepthOffset(16); sceGuTexFunc(GU_TFX_REPLACE, GU_TCC_RGB); sceGuBlendFunc(GU_ADD, GU_FIX, GU_FIX, 0x5c5c58, 0xb0b0b0); }
			if (gr->c) { rl_reflet_carte(m->cx, m->cy, m->cz, m->r); vent_matrice(0, 0, m); sceGuDrawArray(GU_TRIANGLES, GU_TEXTURE_16BIT | GU_COLOR_5650 | GU_VERTEX_16BIT | GU_TRANSFORM_3D, gr->n, 0, gr->c); vent_matrice(0, 0, 0); }
			else { rl_reflet_carte(0, 0, 0, 1); sceGuDrawArray(GU_TRIANGLES, GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D, gr->n, 0, gr->v); }
		}
	}
	/* flaques des chemins : la partie mouillée de la texture est repérée au pochoir, puis reçoit le reflet */
	for (int mat = 1; mat <= nb_tex; mat++) if (flaque[mat - 1]) {
		static u32 masque[256] __attribute__((aligned(16))); int fait = 0;
		for (int p = 0; p < 2; p++) for (int j = 0; j < nb; j++) {
			Morceau *m = &morceaux[vus[j]]; if (vus_d2[j] > (45 + m->r) * (45 + m->r)) continue;
			for (int g = 0; g < m->ng; g++) {
				Groupe *gr = &m->g[g]; if (gr->mat != mat || gr->c || !lod_visible(gr->lod, vus_d2[j], m->r)) continue;
				if (!pris) { if (!rl_reflet_debut(1)) return; pris = 1; }
				if (fait == p) { fait = p + 1; sceGuEnable(GU_STENCIL_TEST); sceGuDepthOffset(32);
					if (!p) { sceGuTexMapMode(GU_TEXTURE_COORDS, 0, 0); sceGuTexProjMapMode(GU_UV); choisir_tex(mat); for (int k = 0; k < 256; k++) masque[k] = eau_couleur(tex[mat - 1].clut0[k]) ? 0xffffffff : 0; sceKernelDcacheWritebackRange(masque, 1024); sceGuClutLoad(32, masque); sceGuTexFlush();
						sceGuEnable(GU_ALPHA_TEST); sceGuAlphaFunc(GU_GREATER, 0x80, 0xff); sceGuBlendFunc(GU_ADD, GU_FIX, GU_FIX, 0, 0xffffff); sceGuStencilFunc(GU_ALWAYS, 0x5a, 0xff); sceGuStencilOp(GU_KEEP, GU_KEEP, GU_REPLACE); }
					else { sceGuDisable(GU_ALPHA_TEST); rl_reflet_debut(0); sceGuTexFunc(GU_TFX_REPLACE, GU_TCC_RGB); sceGuBlendFunc(GU_ADD, GU_FIX, GU_FIX, 0xa0a0a0, 0x585858); sceGuStencilFunc(GU_EQUAL, 0x5a, 0xff); sceGuStencilOp(GU_KEEP, GU_KEEP, GU_ZERO); rl_reflet_carte(0, 0, 0, 1); } }
				sceGuDrawArray(GU_TRIANGLES, GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D, gr->n, 0, gr->v);
			}
		}
		if (fait) { sceGuDisable(GU_STENCIL_TEST); sceGuDisable(GU_ALPHA_TEST); if (fait == 1) break; }
	}
	if (pris) { sceGuDepthOffset(0); rl_reflet_fin(); }
}
int monde_dessiner(float px, float pz, float dx, float dz, float vue) {
	int nb = 0; tex_actuelle = -1; feuilles_soleil(dx, dz);
	regler_detail(); monde_stat_tris = monde_stat_appels = monde_stat_tex = 0;
	sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); sceGumUpdateMatrix();
	float k = monde_tan_h * 1.08f + 0.05f, kr = sqrtf(1 + k * k);
	for (int i = 0; i < nm && nb < MAX_VUS; i++) {
		Morceau *m = &morceaux[i];
		float ex = m->cx - px, ez = m->cz - pz;
		float d2 = ex * ex + ez * ez, lim = vue + m->r;
		if (d2 > lim * lim) continue;
		float av = ex * dx + ez * dz;
		if (av < -m->r) continue;                         /* derrière la caméra */
		float lat = fabsf(ex * dz - ez * dx);
		if (lat - av * k > m->r * kr) continue;           /* hors du champ latéral */
		vus[nb] = i; vus_d2[nb] = d2; nb++;
	}
	const int VT = GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D;
	if (v4) dessiner_sol4(nb, px, pz);
	else {
	/* sol */
	choisir_tex(1);
	for (int j = 0; j < nb; j++) {
		Morceau *m = &morceaux[vus[j]];
		if (vus_d2[j] < (24 + m->r) * (24 + m->r)) { sceGuDrawArray(GU_TRIANGLES, VT | GU_INDEX_16BIT, 16 * 16 * 6, index_fin, m->fin); monde_stat_tris += 512; }
		else { sceGuDrawArray(GU_TRIANGLES, VT | GU_INDEX_16BIT, m->nsi, m->si, m->sv); monde_stat_tris += m->nsi / 3; }
		monde_stat_appels++;
	}
	sol_pres(px, pz);   /* v1.1 : AVANT les objets (avant, ce morceau opaque dessiné en dernier effaçait les ombres et traces au sol à moins de 4 m du joueur) */
	}
	dessiner_poses(nb); if (v4) dessiner_ombres_sol(nb);
	/* objets, matériau par matériau ; ordre des passes : 0 opaques, 1 découpés, 2 mélangés */
	for (int passe = 0; passe < 3; passe++)
		for (int mat = 0; mat <= nb_tex; mat++) {
			int dr = mat ? tex[mat - 1].drapeau : 0, vent = dr == 3; if (vent) dr = 1; if (dr == 6) dr = 0;
			if (dr != passe) continue;
			int pris = 0;
			for (int j = 0; j < nb; j++) {
				Morceau *m = &morceaux[vus[j]];
				if (mat && tex[mat - 1].court && vus_d2[j] > (100 * detail + m->r) * (100 * detail + m->r)) continue;   /* 27/12 : petites plantes, fruits, cadres de fenêtres : invisibles de si loin */
				if (detail < 0.99f && vus_d2[j] > (120 + 400 * (detail - 0.45f) + m->r) * (120 + 400 * (detail - 0.45f) + m->r)) continue;
				float lp = LOD_PRES * detail + m->r; int pres = vus_d2[j] < lp * lp, pose = 0;
				for (int g = 0; g < m->ng; g++) {
					Groupe *gr = &m->g[g];
					if (gr->mat != mat) continue;
					if (gr->lod) {   /* 1 : < 48 m ; 2 : >= 48 m ; 3 : < 20 m ; 4 : 20 à 48 m ; 5 : >= 20 m (distance au morceau) */
						int tres = vus_d2[j] < (20 * detail + m->r) * (20 * detail + m->r);
						if (gr->lod == 1 && !pres) continue;
						if (gr->lod == 2 && pres) continue;
						if (gr->lod == 3 && !tres) continue;
						if (gr->lod == 4 && (tres || !pres)) continue;
						if (gr->lod == 5 && tres) continue;
					}
					if (!pris) { choisir_tex(mat); pris = 1; }
					int veut = (vent && pres ? 1 : 0) + (gr->c ? 2 : 0);   /* matrice voulue : vent, sommets compacts */
					if (veut != pose) { vent_matrice(veut & 1 ? monde_sol(m->cx, m->cz) : 0, veut & 1 ? 0.012f : 0, gr->c ? m : 0); pose = veut; }
					if (gr->c) { sceGuTexScale(gr->uv, gr->uv); sceGuDrawArray(GU_TRIANGLES, GU_TEXTURE_16BIT | GU_COLOR_5650 | GU_VERTEX_16BIT | GU_TRANSFORM_3D, gr->n, 0, gr->c); sceGuTexScale(1, 1); }
					else sceGuDrawArray(GU_TRIANGLES, VT, gr->n, 0, gr->v);
					monde_stat_tris += gr->n / 3; monde_stat_appels++;
				}
				if (pose) vent_matrice(0, 0, 0);
			}
		}
	ruisseaux_reflet(nb); choisir_tex(0);
	sceGuDisable(GU_TEXTURE_2D); tex_actuelle = -1;
	return nb;
}

/* pack 04 : le climat ne touche ni à la géométrie ni aux textures, seulement aux palettes (sol, routes, plantes, murs, ombres) et à la couleur des collines */
#define NB_CRETE (48 * 6)   /* collines : les derniers sommets de la liste « horizon » ; avant eux, l'ancien dôme de ciel s'il y en a un */
void monde_climat(const Climat *c) { contre_jour = 0;
	for (int i = 0; i < nb_tex && i < MAX_TEX; i++) {
		Tex *t = &tex[i];
		const float *g = !c ? 0 : t->drapeau == 4 ? c->g_route : (t->drapeau == 1 || t->drapeau == 3) ? c->g_plante : (i == 0 || (v4 && i + 1 == mat_herbe)) ? c->g_sol : c->g_mur;
		for (int k = 0; k < 256; k++) {
			u32 o = t->clut0[k];
			if (c && (t->drapeau == 2 || t->drapeau == 5)) o = (o & 0xffffff) | (u32)((o >> 24) * c->g_ombre) << 24;
			else if (c) {
				int r = o & 255, v = o >> 8 & 255, b = o >> 16 & 255, mx = r > v ? r : v, mn = r < v ? r : v; if (b > mx) mx = b; if (b < mn) mn = b;
				if (t->drapeau == 4 && mx - mn < 20 && b >= r - 8 && mx > 50) {   /* eau des flaques : reflet du ciel du moment */
					r = (r * 3 + (c->milieu >> 16 & 255)) / 4; v = (v * 3 + (c->milieu >> 8 & 255)) / 4; b = (b * 3 + (c->milieu & 255)) / 4;
				} else { r *= g[0]; v *= g[1]; b *= g[2]; }
				if (r > 255) r = 255; if (v > 255) v = 255; if (b > 255) b = 255;
				o = (o & 0xff000000) | b << 16 | v << 8 | r;
			}
			t->clut[k] = o;
		}
		sceKernelDcacheWritebackRange(t->clut, 1024);
		if (t->drapeau == 1 || t->drapeau == 3) { if (!feuille0[i]) feuille0[i] = malloc(1024); if (feuille0[i]) memcpy(feuille0[i], t->clut, 1024); } else { free(feuille0[i]); feuille0[i] = 0; }
	}
	if (c && nb_hor >= NB_CRETE) {   /* collines : pied fondu dans le lointain, versants plus verts, sommets plus bleus */
		SommetC *h = horizon + nb_hor - NB_CRETE;
		for (int k = 0; k < NB_CRETE; k++) {
			float f = h[k].y < 0 ? 0 : 0.74f + 0.10f * sinf(h[k].x * 0.021f + h[k].z * 0.034f) - h[k].y * 0.0016f; u32 q = 0xff000000;
			for (int s = 0; s < 24; s += 8) { float a = climat_lointain >> (16 - s) & 255, b = c->relief >> s & 255; q |= (u32)(a + (b - a) * f) << (16 - s); }
			h[k].c = q;
		}
		sceKernelDcacheWritebackRange(h, NB_CRETE * sizeof(SommetC));
	}
}

void monde_dessiner_horizon(float px, float pz) {
	int d = climat && nb_hor > NB_CRETE ? nb_hor - NB_CRETE : 0;   /* avec un climat, seulement les collines : le ciel vient de climat.c */
	sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity();
	ScePspFVector3 t = {px, 0, pz}; sceGumTranslate(&t); sceGumUpdateMatrix();
	sceGuDisable(GU_FOG); sceGuDepthMask(GU_TRUE); sceGuDisable(GU_CULL_FACE);   /* v1.1 : le dôme de ciel est vu de l'intérieur */
	sceGuDrawArray(GU_TRIANGLES, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D, nb_hor - d, 0, horizon + d);
	sceGuDepthMask(GU_FALSE); sceGuEnable(GU_FOG); sceGuEnable(GU_CULL_FACE);
}

int monde_troncs(float x, float z, float r) {
	int n = 0;
	for (int i = 0; i < nb_cercles; i++) { float dx = cercles[i].x - x, dz = cercles[i].z - z; if (dx * dx + dz * dz < r * r) n++; }
	return n;
}
static void pousser_une_passe(float *x, float *z, float r, int *bouge);
/* v1.3 : jusqu'à 3 passes : sortir d'un mur peut pousser dans un autre (bords de la carte, haies de cercles qui se chevauchent), sinon on traversait les haies */
void monde_pousser(float *x, float *z, float r) {
	for (int passe = 0; passe < 3; passe++) { int bouge = 0; pousser_une_passe(x, z, r, &bouge); if (!bouge) break; }
}
static void pousser_une_passe(float *x, float *z, float r, int *bouge) {
	float x_av = *x, z_av = *z;
	for (int k = 0; k < nb_boites; k++) {
		Boite *b = &boites[k];
		float ex = *x - b->cx, ez = *z - b->cz;
		float rb = b->hx + b->hz + r;
		if (ex * ex + ez * ez > rb * rb) continue;
		/* repère local de la boîte (rotation Godot : x' = x cos + z sin, z' = -x sin + z cos) */
		float lx = ex * b->c - ez * b->s, lz = ex * b->s + ez * b->c;
		float qx = lx < -b->hx ? -b->hx : lx > b->hx ? b->hx : lx;
		float qz = lz < -b->hz ? -b->hz : lz > b->hz ? b->hz : lz;
		float vx = lx - qx, vz = lz - qz, d2 = vx * vx + vz * vz;
		if (d2 >= r * r) continue;
		if (d2 > 1e-6f) { float d = sqrtf(d2), k2 = (r - d) / d; lx += vx * k2; lz += vz * k2; }
		else {   /* centre dedans : sortir par le côté le plus proche */
			float ox = b->hx - fabsf(lx), oz = b->hz - fabsf(lz);
			if (ox < oz) lx = (lx < 0 ? -1 : 1) * (b->hx + r); else lz = (lz < 0 ? -1 : 1) * (b->hz + r);
		}
		*x = b->cx + lx * b->c + lz * b->s; *z = b->cz - lx * b->s + lz * b->c;
	}
	float marge = cercle_rmax + r + 0.5f; int debut = 0, fin = nb_cercles;
	while (debut < fin) { int mi = (debut + fin) / 2; if (cercles[mi].x < *x - marge) debut = mi + 1; else fin = mi; }
	for (int k = debut; k < nb_cercles && cercles[k].x < *x + marge; k++) {
		Cercle *c = &cercles[k];
		float ex = *x - c->x, ez = *z - c->z, rr = c->r + r;
		if (fabsf(ex) > rr || fabsf(ez) > rr) continue;
		float d2 = ex * ex + ez * ez;
		if (d2 >= rr * rr || d2 < 1e-6f) continue;
		float d = sqrtf(d2); *x = c->x + ex / d * rr; *z = c->z + ez / d * rr;
	}
	if (*x < -monde_demi) *x = -monde_demi; if (*x > monde_demi) *x = monde_demi;
	if (*z < -monde_demi) *z = -monde_demi; if (*z > monde_demi) *z = monde_demi;
	if (fabsf(*x - x_av) + fabsf(*z - z_av) > 1e-4f) *bouge = 1;
}

int monde_vue_libre(float ax, float ay, float az, float bx, float by, float bz) {
	const float vx = bx - ax, vz = bz - az, lon = sqrtf(vx * vx + vz * vz), x0 = ax < bx ? ax : bx, x1 = ax < bx ? bx : ax, z0 = az < bz ? az : bz, z1 = az < bz ? bz : az;
	for (int k = 0; k < nb_boites; k++) {
		Boite *b = &boites[k];
		/* 28/12 : boîte loin du segment, écartée sans calcul de rotation (même résultat, plusieurs fois plus vite) */
		const float r = b->hx + b->hz, px = b->cx - ax, pz = b->cz - az;
		if (b->cx + r < x0 || b->cx - r > x1 || b->cz + r < z0 || b->cz - r > z1 || fabsf(px * vz - pz * vx) > r * lon + 1e-3f) continue;
		/* segment dans le repère local de la boîte, test de franchissement (méthode des dalles) */
		float ex = ax - b->cx, ez = az - b->cz, fx = bx - b->cx, fz = bz - b->cz;
		float l0x = ex * b->c - ez * b->s, l0z = ex * b->s + ez * b->c;
		float l1x = fx * b->c - fz * b->s, l1z = fx * b->s + fz * b->c;
		float t0 = 0, t1 = 1, d;
		d = l1x - l0x;
		if (fabsf(d) < 1e-6f) { if (fabsf(l0x) > b->hx) continue; }
		else { float u0 = (-b->hx - l0x) / d, u1 = (b->hx - l0x) / d; if (u0 > u1) { float t = u0; u0 = u1; u1 = t; } if (u0 > t0) t0 = u0; if (u1 < t1) t1 = u1; if (t0 > t1) continue; }
		d = l1z - l0z;
		if (fabsf(d) < 1e-6f) { if (fabsf(l0z) > b->hz) continue; }
		else { float u0 = (-b->hz - l0z) / d, u1 = (b->hz - l0z) / d; if (u0 > u1) { float t = u0; u0 = u1; u1 = t; } if (u0 > t0) t0 = u0; if (u1 < t1) t1 = u1; if (t0 > t1) continue; }
		/* hauteur au point d'entrée : au-dessus du toit = vue libre */
		float tm = (t0 + t1) * 0.5f;
		float y = ay + (by - ay) * tm, sx = ax + (bx - ax) * tm, sz = az + (bz - az) * tm;
		if (y < monde_sol(sx, sz) + b->h) return 0;
	}
	/* relief : quelques points le long du segment */
	for (int k = 1; k < 8; k++) {
		float t = k / 8.0f;
		if (ay + (by - ay) * t < monde_sol(ax + (bx - ax) * t, az + (bz - az) * t) + 0.2f) return 0;
	}
	return 1;
}

int monde_abri(float x, float z, float tx, float tz, float rayon, float *ox, float *oz) {
	float meilleur = rayon * rayon; int ok = 0;
	for (int k = 0; k < nb_boites; k++) {
		Boite *b = &boites[k];
		if (b->h < 1.2f) continue;
		float ux = tx - b->cx, uz = tz - b->cz, l = sqrtf(ux * ux + uz * uz) + 1e-3f; ux /= l; uz /= l;
		/* étendue de la boîte dans la direction de la menace */
		float ext = fabsf(ux * b->c - uz * b->s) * b->hx + fabsf(ux * b->s + uz * b->c) * b->hz;
		float px = b->cx - ux * (ext + 0.9f), pz = b->cz - uz * (ext + 0.9f);
		float dx = px - x, dz = pz - z, d2 = dx * dx + dz * dz;
		if (d2 < meilleur) { meilleur = d2; *ox = px; *oz = pz; ok = 1; }
	}
	if (ok) monde_pousser(ox, oz, 0.45f);
	return ok;
}

/* 24/12 : le tronc le plus proche (point de départ, rayon) ; et l'abri derrière un tronc, à l'opposé de la menace */
int monde_tronc_proche(float x, float z, float r, float *ox, float *oz) {
	float m = r * r; int ok = 0;
	for (int i = 0; i < nb_cercles; i++) { float dx = cercles[i].x - x, dz = cercles[i].z - z, d2 = dx * dx + dz * dz; if (d2 < m) { m = d2; *ox = cercles[i].x; *oz = cercles[i].z; ok = 1; } }
	return ok;
}
int monde_abri_tronc(float x, float z, float tx, float tz, float rayon, int graine, float *ox, float *oz) {
	float m = 1e9f; int ok = 0;
	for (int i = 0; i < nb_cercles; i++) {
		if (cercles[i].x < x - rayon) continue; if (cercles[i].x > x + rayon) break;   /* triés par x */
		float dx = cercles[i].x - x, dz = cercles[i].z - z, d2 = dx * dx + dz * dz; if (d2 > rayon * rayon) continue;
		d2 *= 1 + ((i * 7 + graine * 13) & 15) * 0.06f;   /* pas toujours le même arbre */
		if (d2 >= m) continue; m = d2; ok = 1;
		float ux = tx - cercles[i].x, uz = tz - cercles[i].z, l = sqrtf(ux * ux + uz * uz) + 1e-3f; *ox = cercles[i].x - ux / l * (cercles[i].r + 0.6f); *oz = cercles[i].z - uz / l * (cercles[i].r + 0.6f);
	}
	if (ok) monde_pousser(ox, oz, 0.45f);
	return ok;
}

/* ombre ronde sous un personnage (texture d'ombre de la carte) : 3 x 3 carreaux qui suivent le sol */
void monde_ombres_debut(void) {
	int m = 0;
	for (int i = 0; i < nb_tex; i++) if (tex[i].drapeau == 2) m = i + 1;
	tex_actuelle = -1; choisir_tex(m);
	sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); sceGumUpdateMatrix();
	if (climat) sceGuDepthOffset(48);   /* pack 04 : devant la route, elle-même décalée de 24 (sur les routes, l'ombre des personnages et des véhicules était cachée) */
}
void monde_ombre(float x, float z, float r, float force) {
	SommetT *v = sceGuGetMemory(16 * sizeof(SommetT));
	u32 c = ((u32)(force * 255) & 255) << 24;
	for (int j = 0; j < 4; j++) for (int i = 0; i < 4; i++) {
		SommetT *o = &v[j * 4 + i];
		o->u = i / 3.0f; o->v = j / 3.0f; o->c = c;
		o->x = x + (o->u * 2 - 1) * r; o->z = z + (o->v * 2 - 1) * r; o->y = monde_sol(o->x, o->z) + 0.05f;
	}
	static u16 __attribute__((aligned(16))) idx[54]; static int pret;
	if (!pret) { int k = 0; for (int j = 0; j < 3; j++) for (int i = 0; i < 3; i++) { int a = j * 4 + i; idx[k++] = a; idx[k++] = a + 4; idx[k++] = a + 5; idx[k++] = a; idx[k++] = a + 5; idx[k++] = a + 1; } pret = 1; sceKernelDcacheWritebackRange(idx, sizeof idx); }
	sceGuDrawArray(GU_TRIANGLES, GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D | GU_INDEX_16BIT, 54, idx, v);
}
/* ombre d'un personnage (v0.8) : contact doux sous les pieds + ombre allongée à l'opposé du soleil du matin,
   comme celle cuite des maisons et des arbres. Texture gaussienne (dernier matériau « ombre » de la carte). */
static int ombre_loin;   /* 24/12 : de loin, le sol n'est lu qu'aux quatre coins de l'ombre (32 lectures par personnage avant) */
void monde_ombre_loin(int oui) { ombre_loin = oui; }
static void ombre_ell(float x, float z, float ax, float az, float la, float lw, float force) {
	SommetT *v = sceGuGetMemory(16 * sizeof(SommetT));
	u32 c = ((u32)(force * 255) & 255) << 24;
	float q[4]; if (ombre_loin) for (int i = 0; i < 4; i++) { float s = (i & 1 ? 1 : -1) * la, t = (i & 2 ? 1 : -1) * lw; q[i] = monde_sol(x + ax * s - az * t, z + az * s + ax * t) + 0.05f; }
	for (int j = 0; j < 4; j++) for (int i = 0; i < 4; i++) {
		SommetT *o = &v[j * 4 + i];
		o->u = i / 3.0f; o->v = j / 3.0f; o->c = c;
		float s = (o->u * 2 - 1) * la, t = (o->v * 2 - 1) * lw;
		o->x = x + ax * s - az * t; o->z = z + az * s + ax * t; 
		o->y = ombre_loin ? (q[0] + (q[1] - q[0]) * o->u) * (1 - o->v) + (q[2] + (q[3] - q[2]) * o->u) * o->v : monde_sol(o->x, o->z) + 0.05f;
	}
	static u16 __attribute__((aligned(16))) idx[54]; static int pret;
	if (!pret) { int k = 0; for (int j = 0; j < 3; j++) for (int i = 0; i < 3; i++) { int a = j * 4 + i; idx[k++] = a; idx[k++] = a + 5; idx[k++] = a + 4; idx[k++] = a; idx[k++] = a + 1; idx[k++] = a + 5; } pret = 1; sceKernelDcacheWritebackRange(idx, sizeof idx); }
	sceGuDisable(GU_CULL_FACE);
	sceGuDrawArray(GU_TRIANGLES, GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D | GU_INDEX_16BIT, 54, idx, v);
	sceGuEnable(GU_CULL_FACE);
}
float monde_fondu(float d2, float debut, float fin) { float t = (fin - sqrtf(d2)) / (fin - debut); return t < 0 ? 0 : t > 1 ? 1 : t; }
/* pack 04 : véhicule = deux ombres de contact le long de la caisse + une ombre portée à l'opposé du soleil (même nombre de triangles que les trois ronds d'avant) */
static float ombre_sx = -0.747f, ombre_sz = -0.664f, ombre_l = 1;   /* sens et longueur des ombres : à l'opposé du soleil (0,45 ; 0,8 ; 0,4) des cartes, ou du soleil bas du climat */
static void ombres_diriger(void) { ombre_sx = -0.747f; ombre_sz = -0.664f; ombre_l = 1; if (climat && climat->dir[1] > 0) { float l = sqrtf(climat->dir[0] * climat->dir[0] + climat->dir[2] * climat->dir[2]); ombre_sx = -climat->dir[0] / l; ombre_sz = -climat->dir[2] / l; ombre_l = SOLEIL_BAS(climat) ? 2.2f : 1; } }
void monde_ombre_engin(float x, float z, float a, float demi_l, float demi_w, float hauteur, float k) {
	float s = sinf(a), c = cosf(a), l = demi_l * 0.5f, d = hauteur * 0.75f * 0.5f;
	/* la texture d'ombre est très douce vers le bord : ellipses 1,5 fois plus grandes que la caisse pour que le bord visible tombe au bon endroit */
	for (int i = -1; i <= 1; i += 2) ombre_ell(x + s * l * i, z + c * l * i, s, c, demi_l * 0.85f, demi_w * 1.45f, (demi_w < 0.5f ? 0.45f : 0.62f) * k);
	ombres_diriger(); d *= ombre_l; ombre_ell(x + ombre_sx * d, z + ombre_sz * d, s, c, demi_l * 1.35f + d * 0.5f, (demi_w + d * 0.6f) * 1.55f, 0.58f * k);
}
void monde_ombre_perso(float x, float z, float hauteur, float pente, float k) {
	ombres_diriger(); const float sx = ombre_sx, sz = ombre_sz;
	float L = hauteur * pente * ombre_l;                  /* longueur de l'ombre portée */
	if (gfx->ombre_longue) ombre_ell(x + sx * L * 0.5f, z + sz * L * 0.5f, sx, sz, L * 0.5f + 0.25f, climat ? 0.42f : 0.32f, (climat ? 0.52f : 0.34f) * k);
	ombre_ell(x, z, 1, 0, 0.42f, 0.34f, (climat ? 0.50f : 0.42f) * k);   /* contact sous les pieds */
}
/* v0.9 : corps au sol = ombre douce allongée le long du corps (avant : ellipse ronde très noire) */
void monde_ombre_corps(float x, float z, float dx, float dz) {
	ombre_ell(x, z, dx, dz, 1.0f, 0.42f, 0.30f);
}
void monde_ombres_fin(void) { sceGuDepthOffset(0); choisir_tex(0); sceGuDisable(GU_TEXTURE_2D); tex_actuelle = -1; }

/* couvert : obstacle (mur, véhicule, étal) le plus proche à moins de r ; renvoie sa hauteur (0 = aucun).
   n = normale sortante vers le joueur ; t = direction le long de la face ; bp / bm = distance au bord dans +t / -t */
float monde_couvert(float x, float z, float r, float *nx, float *nz, float *tx, float *tz, float *bp, float *bm) {
	float meilleur = r, h = 0;
	for (int k = 0; k < nb_boites; k++) {
		Boite *b = &boites[k];
		float ex = x - b->cx, ez = z - b->cz;
		float rb = b->hx + b->hz + r;
		if (ex * ex + ez * ez > rb * rb) continue;
		float lx = ex * b->c - ez * b->s, lz = ex * b->s + ez * b->c;
		float qx = lx < -b->hx ? -b->hx : lx > b->hx ? b->hx : lx;
		float qz = lz < -b->hz ? -b->hz : lz > b->hz ? b->hz : lz;
		float vx = lx - qx, vz = lz - qz, d = sqrtf(vx * vx + vz * vz);
		if (d >= meilleur) continue;
		meilleur = d; h = b->h;
		/* face la plus proche (en repère local) */
		float lnx, lnz, ltx, ltz, p, m;
		if (fabsf(vx) * b->hz >= fabsf(vz) * b->hx && fabsf(vx) > 1e-4f) { lnx = vx > 0 ? 1 : -1; lnz = 0; ltx = 0; ltz = 1; p = b->hz - lz; m = b->hz + lz; }
		else if (fabsf(vz) > 1e-4f) { lnx = 0; lnz = vz > 0 ? 1 : -1; ltx = 1; ltz = 0; p = b->hx - lx; m = b->hx + lx; }
		else { lnx = 0; lnz = lz > 0 ? 1 : -1; ltx = 1; ltz = 0; p = b->hx - lx; m = b->hx + lx; }
		/* retour au repère monde : x = lx c + lz s ; z = -lx s + lz c */
		*nx = lnx * b->c + lnz * b->s; *nz = -lnx * b->s + lnz * b->c;
		*tx = ltx * b->c + ltz * b->s; *tz = -ltx * b->s + ltz * b->c;
		*bp = p; *bm = m;
	}
	return h;
}

/* v1.5 : obstacle temporaire (épave, véhicule garé) ; cap a comme les engins ; effacé par monde_boites_reset() */
void monde_boite_ajouter(float cx, float cz, float hx, float hz, float a, float h) {
	if (!boites || nb_boites >= nb_boites_carte + BOITES_EXTRA) return;
	boites[nb_boites++] = (Boite){cx, cz, hx, hz, cosf(a), sinf(a), h};
}
void monde_boite_retirer(void) { if (nb_boites > nb_boites_carte) nb_boites--; }
void monde_boites_reset(void) { nb_boites = nb_boites_carte; nb_abris = 0; }

int monde_boite(int k, Boite *b) { if (k < 0 || k >= nb_boites) return nb_boites; *b = boites[k]; return nb_boites; }
#include "maisons.c"
#include "abris.c"
