/* monde.c (PS2) : même interface que PSP/src/monde.c. La carte (.mkv, outils/convertir.cpp) est lue d'un bloc ; sol et objets sont des paquets
   de bandes de triangles envoyés tels quels au VU1. Collisions, couverts, climat et ombres : repris de la version PSP. */
#include <pspkernel.h>
#include <kernel.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <malloc.h>
#include <pspgu.h>
#include <pspgum.h>
#include "monde.h"
#include "climat.h"
#include "gu_base.h"
#include "gu_ps2.h"
#include "pak.h"
static float sol_terrain(float x, float z);   /* le terrain seul ; monde_sol ajoute le plancher des maisons ouvertes */
typedef struct { float cx, cy, cz, r, ce[3], ech; int g0, ng; u32 _r[2]; } MorceauV;                       /* tel qu'il est dans le fichier */
typedef struct { s16 mat, lod; u32 paq; u16 qwc, genre; float eu, dens, gx, gz; u32 _r; } GroupeV;          /* paq : position dans le fichier, puis adresse */
static int nm, n; static float x0, z0, pas; static const float *haut;
static u8 *carte; static MorceauV *morceaux; static GroupeV *groupes; static const u16 *couleurs;
#define EXTRA_G 6
typedef struct { MorceauV *m; GroupeV g; } GroupeX; static GroupeX *extra; static int nb_extra;            /* maisons ouvertes : ajoutées après coup */
int monde_stat_tris, monde_stat_appels, monde_stat_tex, monde_tex_vram, monde_tex_ram;
typedef struct { int w, h, niv, drapeau; u32 *clut; u8 *px[4]; const u32 *clut0; } Tex;   /* drapeau 1 = découpée, 2 = ombre mélangée, 3 = découpée qui bouge au vent, 4 = posée sur le sol */
static int v4, cm = 8, mat_herbe; static const u8 *herbe;
#define MAX_TEX 24   /* Kivunda avec les packs 01 à 03 : 21 textures */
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
	} else if (t->drapeau == 2) {   /* ombre : mélangée, n'écrit pas la profondeur */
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
	sceGuTexScale(1.0f, 1.0f); sceGuTexOffset(0, 0);
}
void monde_tex_oublier(void) { tex_actuelle = -1; }
float monde_tan_h = 0.95f;   /* tangente du demi-champ horizontal (mise à jour par la caméra) */
#define LOD_PRES 48.0f        /* groupes « près seulement » (touffes, petits bouquets) dessinés à moins de 48 m */

static u32 couleur_sol(float x, float z) {
	float fx = (x - x0) / pas, fz = (z - z0) / pas; int gi = (int)fx, gj = (int)fz; if (gi < 0) gi = 0; if (gj < 0) gj = 0; if (gi > n - 2) gi = n - 2; if (gj > n - 2) gj = n - 2;
	float u = fx - gi, v = fz - gj; if (u < 0) u = 0; if (u > 1) u = 1; if (v < 0) v = 0; if (v > 1) v = 1;
	const u16 *c = &couleurs[gj * n + gi]; float k[4] = {(1 - u) * (1 - v), u * (1 - v), (1 - u) * v, u * v}, r = 0, g = 0, b = 0; const u16 q[4] = {c[0], c[1], c[n], c[n + 1]};
	for (int i = 0; i < 4; i++) { r += (q[i] & 31) * k[i]; g += (q[i] >> 5 & 63) * k[i]; b += (q[i] >> 11) * k[i]; }
	return 0xff000000 | (u32)(b * 8.22f) << 16 | (u32)(g * 4.04f) << 8 | (u32)(r * 8.22f);
}
/* sol très fin (0,5 m) sous la caméra : le VU1 écarte les triangles qui passent derrière elle, avec de petits triangles il ne manque rien de visible */
static void sol_pres(float px, float pz) {
	static SommetT v[17 * 17], b[16 * 34]; static u8 ca[2][16 * 34]; float bx = floorf(px * 2) * 0.5f - 4, bz = floorf(pz * 2) * 0.5f - 4; int nb[2] = {0, 0}, k = 0;
	for (int j = 0; j < 17; j++) for (int i = 0; i < 17; i++) { SommetT *o = &v[j * 17 + i]; o->x = bx + i * 0.5f; o->z = bz + j * 0.5f; o->y = sol_terrain(o->x, o->z) + 0.015f; o->u = o->x / 2.5f; o->v = o->z / 2.5f; o->c = couleur_sol(o->x, o->z); }
	for (int j = 0; j < 16; j++) for (int i = 0; i < 17; i++) {
		int g = 0; if (i && v4) { int gi = (int)((bx + i * 0.5f - 0.25f - x0) / pas), gj = (int)((bz + j * 0.5f + 0.25f - z0) / pas); g = gi >= 0 && gj >= 0 && gi < n - 1 && gj < n - 1 && herbe[gj * (n - 1) + gi]; }
		for (int q = 0; q < 2; q++) { b[k] = v[(j + q) * 17 + i]; ca[g][k] = !i; ca[!g][k] = 1; k++; } if (i) nb[g]++;
	}
	for (int g = 0; g < 2; g++) if (nb[g]) { choisir_tex(g ? mat_herbe : 1); gu_bandes(b, ca[g], k, tex[0].w / 2.5f); }
}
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
int monde_nb_points; PointCarte *monde_points;
float monde_demi;


/* ---- lecture des paquets : une carte reste modifiable (maisons ouvertes, maison qui s'effondre) */
typedef struct { s16 *pos, *uv; u16 *c5; u32 *c8; int n; } Lot;
static u32 *lot_lire(u32 *w, const u32 *fin, int genre, Lot *l) {   /* renvoie la suite, 0 à la fin */
	while (w < fin && *w >> 24 != 0x01) w++;
	if (w >= fin) return 0;
	w++; int k = l->n = *w >> 16 & 255; l->pos = (s16 *)(w + 1); w += 1 + k * 6 / 4; l->uv = (s16 *)(w + 1); w += 1 + k; l->c5 = genre ? 0 : (u16 *)(w + 1); l->c8 = genre ? w + 1 : 0; w += 1 + (genre ? k : k / 2); return w + 2;
}
static u32 lot_couleur(const Lot *l, int k, int mat) { if (l->c5) { u32 q = l->c5[k]; return 0xff000000 | (q & 31) * 255 / 31 | (q >> 5 & 31) * 255 / 31 << 8 | (q >> 10 & 31) * 255 / 31 << 16; } u32 q = l->c8[k]; if (mat) q = q << 1 & 0xfefefe; return 0xff000000 | (q & 0xffffff); }
static void lot_teindre(Lot *l, int k, u32 c, int mat) { if (l->c5) l->c5[k] = (c & 255) >> 3 | (c >> 8 & 255) >> 3 << 5 | (c >> 16 & 255) >> 3 << 10 | 0x8000; else l->c8[k] = (l->c8[k] & 0xff000000) | (mat ? c >> 1 & 0x7f7f7f : c & 0xffffff); }
/* liste de triangles -> paquet (couleurs 8888) ; deux triangles d'un même carré ne prennent que quatre sommets */
static u8 *paquet_liste(const SommetT *v, int nv, const float ce[3], float ech, float *eu, int mat, int *qwc) {
	float mx = 1e-6f, um = floorf(v[0].u), vm = floorf(v[0].v); for (int i = 0; i < nv; i++) { float a = fabsf(v[i].u - um), b = fabsf(v[i].v - vm); if (a > mx) mx = a; if (b > mx) mx = b; } *eu = mx / 32700;
	u32 *d = memalign(64, (nv / 60 + 2) * 40 + nv * 14 + 64 + nv * 2), *w = d; if (!d) return 0; int i = 0;
	while (i < nv) {
		static const SommetT *s[76]; static u8 ca[76]; int k = 0;
		while (i + 2 < nv && k <= 72) {
			const SommetT *q = &v[i]; if (i + 5 < nv && !memcmp(q, q + 3, sizeof *q) && !memcmp(q + 2, q + 4, sizeof *q)) { s[k] = q + 1; s[k + 1] = q; s[k + 2] = q + 2; s[k + 3] = q + 5; ca[k] = ca[k + 1] = 1; ca[k + 2] = ca[k + 3] = 0; k += 4; i += 6; }
			else { s[k] = q; s[k + 1] = q + 1; s[k + 2] = q + 2; ca[k] = ca[k + 1] = 1; ca[k + 2] = 0; k += 3; i += 3; }
		}
		if (!k) break;
		while (k & 3) { s[k] = s[k - 1]; ca[k++] = 1; }
		*w++ = 0x01000103; *w++ = 0x69008000 | k << 16; s16 *p = (s16 *)w; for (int j = 0; j < k; j++) { *p++ = (s16)((s[j]->x - ce[0]) / ech); *p++ = (s16)((s[j]->y - ce[1]) / ech); *p++ = (s16)((s[j]->z - ce[2]) / ech); } w = (u32 *)p;
		*w++ = 0x65008001 | k << 16; p = (s16 *)w; for (int j = 0; j < k; j++) { *p++ = ((s16)((s[j]->u - um) / *eu) & ~1) | ca[j]; *p++ = (s16)((s[j]->v - vm) / *eu); } w = (u32 *)p;
		*w++ = 0x6e00c002 | k << 16; for (int j = 0; j < k; j++) { u32 c = s[j]->c; *w++ = (mat ? c >> 1 & 0x7f7f7f : c & 0xffffff) | ((c >> 24) + 1) >> 1 << 24; }
		*w++ = 0x04000000 | k; *w++ = 0x17000000;
	}
	while ((w - d) & 3) *w++ = 0;
	*qwc = (w - d) / 4; SyncDCache(d, (u8 *)w - 1); return (u8 *)d;
}

static u8 *tampon; static u32 tampon_n;   /* place réservée une fois pour toutes à la plus grande carte */
void monde_reserver(void) { u32 *t = pak_charger("tailles", 0); if (t) { tampon_n = t[0]; free(t); tampon = memalign(64, tampon_n + 64); if (!tampon) printf("memoire : cartes\n"); } }
static u32 reste_deb;   /* sous la plus grande carte, la place réservée n'est pas pleine : les véhicules s'y installent */
u8 *monde_reste(u32 *n) { *n = tampon && carte == tampon && tampon_n > reste_deb + 64 ? tampon_n - reste_deb : 0; return *n ? tampon + reste_deb : 0; }
void monde_reste_pris(u32 n) { reste_deb += (n + 1 + 63) & ~63; }
int monde_dans_reserve(const void *p) { return tampon && (const u8 *)p >= tampon && (const u8 *)p < tampon + tampon_n; }
int monde_charger(const char *chemin) {
	char c[80]; strncpy(c, chemin, 79); c[79] = 0; char *q = strrchr(c, '.'); if (q) strcpy(q, ".mkv"); u32 taille = 0; if (!tampon) monde_reserver();
	carte = pak_charger_dans(c, tampon, tampon_n, &taille); if (!carte) return -1;
	reste_deb = carte == tampon ? (taille + 1 + 63) & ~63 : 0;
	const u32 *h = (const u32 *)carte; const float *hf = (const float *)carte; if (memcmp(carte, "MKV1", 4)) { carte = 0; return -2; }
	nm = h[1]; x0 = hf[2]; z0 = hf[3]; pas = hf[4]; n = h[5]; cm = h[6]; mat_herbe = h[7]; v4 = h[8]; nb_tex = h[9]; monde_demi = -x0 - 2.0f;
	haut = (const float *)(carte + h[10]); herbe = v4 ? carte + h[11] : 0; couleurs = (const u16 *)(carte + h[12]); morceaux = (MorceauV *)(carte + h[14]); groupes = (GroupeV *)(carte + h[15]);
	for (u32 i = 0; i < h[16]; i++) groupes[i].paq += (u32)carte;
	for (int i = 0; i < nb_tex && i < MAX_TEX; i++) {
		Tex *t = &tex[i]; const u16 *e = (const u16 *)(carte + h[13] + 16 * i); t->w = e[0]; t->h = e[1]; t->niv = e[2]; t->drapeau = e[3]; u8 *p = carte + *(const u32 *)(e + 4);
		t->clut0 = (const u32 *)p; t->clut = memalign(64, 1024); memcpy(t->clut, p, 1024); p += 1024; for (int l = 0; l < t->niv; l++) { t->px[l] = p; p += (t->w >> l) * (t->h >> l); monde_tex_ram += (t->w >> l) * (t->h >> l); }
	}
	nb_hor = h[17]; horizon = (SommetC *)(carte + h[18]); nb_boites = nb_boites_carte = h[19]; boites = malloc(sizeof(Boite) * (nb_boites + BOITES_EXTRA)); memcpy(boites, carte + h[20], sizeof(Boite) * nb_boites);
	nb_cercles = h[21]; cercles = (Cercle *)(carte + h[22]); cercles_ranger(); monde_nb_points = h[23]; monde_points = (PointCarte *)(carte + h[24]);
	FlushCache(0); gu_vram_reset(); return 0;
}

/* ---- maison qui s'effondre (v1.6) : on déplace ses sommets et on garde les originaux pour la remettre debout */
typedef struct { s16 *p; void *c; short mat; char c5; s16 o[3]; u32 col; const MorceauV *m; } Ruine;
static Ruine *ruine; static int nb_ruine, cap_ruine; static float ru_x, ru_z, ru_sol;
static float ru_h(int a, int b, int c) { unsigned n = (unsigned)(a * 73856093) ^ (unsigned)(b * 19349663) ^ (unsigned)(c * 83492791); n = (n ^ (n >> 13)) * 1274126177u; return ((n >> 8) & 0xffff) / 65535.0f; }
static void ruine_vider(void) { free(ruine); ruine = 0; nb_ruine = cap_ruine = 0; }
int monde_ruine_preparer(float cx, float cz) {
	if (nb_ruine) return nb_ruine;
	Boite *b = 0; for (int k = 0; k < nb_boites_carte && !b; k++) { float dx = cx - boites[k].cx, dz = cz - boites[k].cz; if (dx * dx + dz * dz < 1.5f * 1.5f && boites[k].h > 2.5f) b = &boites[k]; }
	if (!b) return 0;
	ru_x = b->cx; ru_z = b->cz; ru_sol = monde_sol(b->cx, b->cz);
	for (int passe = 0; passe < 2; passe++) {
		int k = 0;
		for (int m = 0; m < nm; m++) { MorceauV *mo = &morceaux[m]; float dx = mo->cx - b->cx, dz = mo->cz - b->cz; if (dx * dx + dz * dz > (mo->r + 12) * (mo->r + 12)) continue;
			for (int g = 0; g < mo->ng; g++) { GroupeV *gr = &groupes[mo->g0 + g]; if (gr->lod >= 100 || (gr->mat > 0 && gr->mat <= nb_tex && tex[gr->mat - 1].drapeau)) continue;
				Lot l; const u32 *fin = (u32 *)gr->paq + gr->qwc * 4; for (u32 *w = (u32 *)gr->paq; (w = lot_lire(w, fin, gr->genre, &l));) for (int t = 2; t < l.n; t++) { if (l.uv[t * 2] & 1) continue;
					float q[3]; for (int a = 0; a < 3; a++) q[a] = mo->ce[a] + (l.pos[(t - 2) * 3 + a] + l.pos[(t - 1) * 3 + a] + l.pos[t * 3 + a]) * mo->ech / 3;
					float x = q[0] - b->cx, z = q[2] - b->cz, y = q[1] - ru_sol, lx = x * b->c - z * b->s, lz = x * b->s + z * b->c; if (fabsf(lx) > b->hx + 0.9f || fabsf(lz) > b->hz + 0.9f || y < 0.12f) continue;
					for (int j = t - 2; j <= t; j++, k++) if (passe) ruine[k] = (Ruine){&l.pos[j * 3], l.c5 ? (void *)&l.c5[j] : (void *)&l.c8[j], gr->mat, l.c5 != 0, {l.pos[j * 3], l.pos[j * 3 + 1], l.pos[j * 3 + 2]}, l.c5 ? l.c5[j] : l.c8[j], mo}; } } }
		if (!passe) { if (!k) return 0; ruine = malloc(k * sizeof(Ruine)); if (!ruine) return 0; cap_ruine = k; } else nb_ruine = k;
	}
	return nb_ruine;
}
void monde_ruine(float k) {
	if (k < 0) k = 0; if (k > 1) k = 1;
	for (int i = 0; i < nb_ruine; i++) { Ruine *r = &ruine[i]; const MorceauV *m = r->m; float rx = m->ce[0] + r->o[0] * m->ech, ry = m->ce[1] + r->o[1] * m->ech, rz = m->ce[2] + r->o[2] * m->ech;
		int a = (int)floorf(rx / 1.3f), b = (int)floorf(ry / 1.1f), c = (int)floorf(rz / 1.3f);   /* des pans entiers tombent ensemble */
		float h1 = ru_h(a, b, c), h2 = ru_h(b, c, a), h3 = ru_h(c, a, b), h = ry - ru_sol;
		float rr = sqrtf((rx - ru_x) * (rx - ru_x) + (rz - ru_z) * (rz - ru_z)) / 5.4f; if (rr > 1) rr = 1;
		float bas = h * (0.08f + 0.26f * h1 * h1) * (1.7f - 1.45f * rr); if (h < 1.0f) bas = h * (0.55f + 0.4f * h1);   /* le pied des murs reste */
		float u = k * (1.35f - 0.35f * h2); if (u > 1) u = 1; u = u * u;   /* chute accélérée, pans décalés */
		float q = h > 1 ? u : 0, y = ru_sol + h + (bas - h) * u, x = rx + (h1 - 0.5f) * 2.4f * q + (rx - ru_x) * 0.12f * q, z = rz + (h3 - 0.5f) * 2.4f * q + (rz - ru_z) * 0.12f * q;
		r->p[0] = (s16)((x - m->ce[0]) / m->ech); r->p[1] = (s16)((y - m->ce[1]) / m->ech); r->p[2] = (s16)((z - m->ce[2]) / m->ech);
		int s = (int)(256 * (1 - 0.55f * k * (0.5f + 0.5f * h2))); u32 o = r->col;
		if (r->c5) *(u16 *)r->c = 0x8000 | ((o & 31) * s >> 8) | ((o >> 5 & 31) * s >> 8) << 5 | ((o >> 10 & 31) * s >> 8) << 10; else *(u32 *)r->c = (o & 0xff000000) | ((o & 255) * s >> 8) | ((o >> 8 & 255) * s >> 8) << 8 | ((o >> 16 & 255) * s >> 8) << 16;
	}
	FlushCache(0);
}
void monde_ruine_reset(void) { if (!nb_ruine) return; for (int i = 0; i < nb_ruine; i++) { Ruine *r = &ruine[i]; memcpy(r->p, r->o, 6); if (r->c5) *(u16 *)r->c = r->col; else *(u32 *)r->c = r->col; } FlushCache(0); ruine_vider(); }
static void maisons_oublier(void);
void monde_liberer(void) {
	if (!carte) return;
	gu_attendre(); maisons_oublier(); ruine_vider(); for (int i = 0; i < nb_extra; i++) free((void *)extra[i].g.paq); free(extra); extra = 0; nb_extra = 0;
	for (int i = 0; i < nb_tex && i < MAX_TEX; i++) free(tex[i].clut);
	nb_tex = 0; tex_actuelle = -1; monde_tex_vram = monde_tex_ram = 0; gu_vram_reset(); if (carte != tampon) free(carte); carte = 0; morceaux = 0; haut = 0; herbe = 0; v4 = 0; cm = 8;
	horizon = 0; free(boites); boites = 0; cercles = 0; monde_points = 0; nb_boites_carte = 0; nb_hor = nb_boites = nb_cercles = monde_nb_points = 0; nm = 0;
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

/* vent (pack 02) : un seul cisaillement par morceau et par matériau de plantes ; pied fixe, cime qui bouge de 1 à 2 % de sa hauteur */
static void vent_matrice(float sol, float force) {
	ScePspFMatrix4 v; sceGumMatrixMode(GU_MODEL); gumLoadIdentity(&v);
	if (force > 0) {
		float t = (sceKernelGetSystemTimeLow() & 0x3fffffff) * 1e-6f, r = 0.6f + 0.4f * sinf(t * 0.37f);   /* rafales lentes */
		v.y.x = force * r * (0.6f + sinf(t * 1.7f)); v.y.z = force * r * 0.6f * sinf(t * 1.25f + 1.0f); v.w.x = -v.y.x * sol; v.w.z = -v.y.z * sol;
	}
	sceGumLoadMatrix(&v);
}
#define MAX_VUS 128
#define MAX_RANG 2048
static short vus[MAX_VUS]; static float vus_d2[MAX_VUS];
static int lod_visible(int lod, float d2, float r) {
	int pres = d2 < (LOD_PRES + r) * (LOD_PRES + r), tres = d2 < (20 + r) * (20 + r);
	return lod == 0 || (lod == 1 && pres) || (lod == 2 && !pres) || (lod == 3 && tres) || (lod == 4 && pres && !tres) || (lod == 5 && !tres);
}
static void groupe(const MorceauV *m, const GroupeV *g) {
	gu_decor(g->genre ? PROG_DECOR8 : PROG_DECOR, (const void *)g->paq, g->qwc, m->ce, m->ech, g->eu, g->eu, g->dens, 4); monde_stat_tris += g->qwc * (g->genre ? 5 : 6) / 10 * 1; monde_stat_appels++;
}
int monde_dessiner(float px, float pz, float dx, float dz, float vue) {
	int nb = 0; tex_actuelle = -1; monde_stat_tris = monde_stat_appels = monde_stat_tex = 0; sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity();
	float k = monde_tan_h * 1.08f + 0.05f, kr = sqrtf(1 + k * k);
	for (int i = 0; i < nm && nb < MAX_VUS; i++) {
		MorceauV *m = &morceaux[i]; float ex = m->cx - px, ez = m->cz - pz, d2 = ex * ex + ez * ez, lim = vue + m->r;
		if (d2 > lim * lim) continue;
		float av = ex * dx + ez * dz, lat = fabsf(ex * dz - ez * dx); if (av < -m->r || lat - av * k > m->r * kr) continue;   /* derrière la caméra, ou hors du champ latéral */
		vus[nb] = i; vus_d2[nb] = d2; nb++;
	}
	/* sol : terre puis herbe, fin de près, large de loin ; puis le sol sous la caméra, puis rues, chemins et flaques */
	float lp = v4 ? 20 : 24;
	for (int h = 0; h < (v4 ? 2 : 1); h++) { choisir_tex(h ? mat_herbe : 1);
		for (int j = 0; j < nb; j++) { MorceauV *m = &morceaux[vus[j]]; int l = (vus_d2[j] < (lp + m->r) * (lp + m->r) ? 100 : 102) + h; for (int g = 0; g < 4 && g < m->ng; g++) if (groupes[m->g0 + g].lod == l) groupe(m, &groupes[m->g0 + g]); } }
	sol_pres(px, pz);
	/* les groupes visibles sont rangés une fois par matière, au lieu de relire tous les morceaux pour chaque matière */
	static struct { short j, suite; int g; } rang[MAX_RANG]; static short prem[MAX_TEX + 2], dern[MAX_TEX + 2]; int nr = 0; memset(prem, -1, sizeof prem);
	for (int j = 0; j < nb; j++) { const MorceauV *m = &morceaux[vus[j]]; for (int g = 0; g < m->ng && nr < MAX_RANG; g++) {
		const GroupeV *gr = &groupes[m->g0 + g]; int q = gr->mat; if (gr->lod >= 100 || q < 0 || q > nb_tex || !lod_visible(gr->lod, vus_d2[j], m->r)) continue;
		rang[nr].j = j; rang[nr].g = m->g0 + g; rang[nr].suite = -1; if (prem[q] < 0) prem[q] = nr; else rang[dern[q]].suite = nr; dern[q] = nr++; } }
	for (int phase = 0; phase < 4; phase++) {   /* 0 posés sur le sol, 1 opaques, 2 découpés, 3 mélangés */
		if (!phase) sceGuDepthOffset(24);
		for (int mat = 0; mat <= nb_tex; mat++) {
			int dr = mat ? tex[mat - 1].drapeau : 0, vent = dr == 3; if ((dr == 4 ? 0 : dr == 0 ? 1 : dr == 2 ? 3 : 2) != phase) continue; int pris = 0;
			for (int e = prem[mat]; e >= 0;) {
				int j = rang[e].j; MorceauV *m = &morceaux[vus[j]]; int pres = vus_d2[j] < (LOD_PRES + m->r) * (LOD_PRES + m->r), pose = 0;
				for (; e >= 0 && rang[e].j == j; e = rang[e].suite) {
					const GroupeV *gr = &groupes[rang[e].g];
					if (!pris) { choisir_tex(mat); pris = 1; } if (vent && pres && !pose) { vent_matrice(monde_sol(m->cx, m->cz), 0.012f); pose = 1; }
					groupe(m, gr);
				}
				if (pose) vent_matrice(0, 0);
			}
			for (int j = 0; j < nb_extra; j++) { GroupeX *e = &extra[j]; if (e->g.mat != mat) continue; int q = 0; while (q < nb && &morceaux[vus[q]] != e->m) q++; if (q == nb || !lod_visible(e->g.lod, vus_d2[q], e->m->r)) continue; if (!pris) { choisir_tex(mat); pris = 1; } groupe(e->m, &e->g); }
		}
		if (!phase) sceGuDepthOffset(0);
	}
	choisir_tex(0); sceGuDisable(GU_TEXTURE_2D); tex_actuelle = -1; return nb;
}

/* pack 04 : le climat ne touche ni à la géométrie ni aux textures, seulement aux palettes (sol, routes, plantes, murs, ombres) et à la couleur des collines */
#define NB_CRETE (48 * 6)   /* collines : les derniers sommets de la liste « horizon » ; avant eux, l'ancien dôme de ciel s'il y en a un */
void monde_climat(const Climat *c) {
	for (int i = 0; i < nb_tex && i < MAX_TEX; i++) {
		Tex *t = &tex[i];
		const float *g = !c ? 0 : t->drapeau == 4 ? c->g_route : (t->drapeau == 1 || t->drapeau == 3) ? c->g_plante : (i == 0 || (v4 && i + 1 == mat_herbe)) ? c->g_sol : c->g_mur;
		for (int k = 0; k < 256; k++) {
			u32 o = t->clut0[k];
			if (c && t->drapeau == 2) o = (o & 0xffffff) | (u32)((o >> 24) * c->g_ombre) << 24;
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
	for (int k = 0; k < nb_boites; k++) {
		Boite *b = &boites[k];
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
void monde_ombre_engin(float x, float z, float a, float demi_l, float demi_w, float hauteur, float k) {
	float s = sinf(a), c = cosf(a), l = demi_l * 0.5f, d = hauteur * 0.75f * 0.5f;
	/* la texture d'ombre est très douce vers le bord : ellipses 1,5 fois plus grandes que la caisse pour que le bord visible tombe au bon endroit */
	for (int i = -1; i <= 1; i += 2) ombre_ell(x + s * l * i, z + c * l * i, s, c, demi_l * 0.85f, demi_w * 1.45f, (demi_w < 0.5f ? 0.45f : 0.62f) * k);
	ombre_ell(x - 0.747f * d, z - 0.664f * d, s, c, demi_l * 1.35f + d * 0.5f, (demi_w + d * 0.6f) * 1.55f, 0.58f * k);
}
void monde_ombre_perso(float x, float z, float hauteur, float pente, float k) {
	const float sx = -0.747f, sz = -0.664f;   /* à l'opposé du soleil (0,45 ; 0,8 ; 0,4), sur le sol */
	float L = hauteur * pente;                  /* longueur de l'ombre portée */
	ombre_ell(x + sx * L * 0.5f, z + sz * L * 0.5f, sx, sz, L * 0.5f + 0.25f, climat ? 0.42f : 0.32f, (climat ? 0.52f : 0.34f) * k);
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
void monde_boites_reset(void) { nb_boites = nb_boites_carte; nb_abris = 0; }

int monde_boite(int k, Boite *b) { if (k < 0 || k >= nb_boites) return nb_boites; *b = boites[k]; return nb_boites; }
#include "maisons.h"
#include "abris.h"
