#include <string.h>
#include <math.h>
#include <malloc.h>
#include <pspkernel.h>
#include <pspgu.h>
#include <stdio.h>
#include <stdlib.h>
#include "hud.h"
#include "gu_base.h"
#ifdef PS2
#include "police_ps2.h"
#else
#include "police_hud.h"
#endif

static u32 *tex;   /* atlas 256 x 256, blanc + alpha (texte lissé) */
typedef struct { float u, v; u32 c; float x, y, z; } SommetT;
typedef struct { u32 c; s16 x, y, z, _p; } SommetR;
typedef struct { u32 c; float x, y, z; } SommetF;

void hud_init(void) {
#ifdef PS2   /* 8 bits et palette de transparence : quatre fois moins à envoyer à chaque image */
	tex = memalign(64, 1024); for (int i = 0; i < 256; i++) tex[i] = (u32)i << 24 | 0xffffff; sceKernelDcacheWritebackRange(tex, 1024); sceKernelDcacheWritebackAll();
#else
	tex = memalign(16, 256 * 256 * 4);
	for (int i = 0; i < 256 * 256; i++) tex[i] = ((u32)police_atlas[i] << 24) | 0xffffff;
	sceKernelDcacheWritebackRange(tex, 256 * 256 * 4);
#endif
}

int hud_appels = 0;   /* v1.3 : nombre de primitives 2D dessinées depuis hud_debut (mesure du coût du HUD) */
void hud_debut(void) {
	hud_appels = 0;
	sceGuDisable(GU_DEPTH_TEST); sceGuDisable(GU_FOG); sceGuDisable(GU_LIGHTING); sceGuDisable(GU_CULL_FACE);
	sceGuDisable(GU_ALPHA_TEST);
	sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0);
}

void hud_rect(int x, int y, int w, int h, u32 c) { hud_appels++;
	sceGuDisable(GU_TEXTURE_2D);
	SommetR *v = sceGuGetMemory(2 * sizeof(SommetR));
	v[0].c = c; v[0].x = x; v[0].y = y; v[0].z = 0;
	v[1].c = c; v[1].x = x + w; v[1].y = y + h; v[1].z = 0;
	sceGuDrawArray(GU_SPRITES, GU_COLOR_8888 | GU_VERTEX_16BIT | GU_TRANSFORM_2D, 2, 0, v);
}

void hud_degrade(int x, int y, int w, int h, u32 haut, u32 bas) { hud_appels++;
	sceGuDisable(GU_TEXTURE_2D);
	SommetR *v = sceGuGetMemory(4 * sizeof(SommetR));
	v[0] = (SommetR){haut, x, y, 0, 0}; v[1] = (SommetR){haut, x + w, y, 0, 0};
	v[2] = (SommetR){bas, x, y + h, 0, 0}; v[3] = (SommetR){bas, x + w, y + h, 0, 0};
	sceGuDrawArray(GU_TRIANGLE_STRIP, GU_COLOR_8888 | GU_VERTEX_16BIT | GU_TRANSFORM_2D, 4, 0, v);
}

void hud_disque(float x, float y, float r, u32 centre, u32 bord) { hud_appels++;
	sceGuDisable(GU_TEXTURE_2D);
	const int N = 24;
	SommetF *v = sceGuGetMemory((N + 2) * sizeof(SommetF));
	v[0] = (SommetF){centre, x, y, 0};
	for (int i = 0; i <= N; i++) { float a = i * 6.2831853f / N; v[i + 1] = (SommetF){bord, x + cosf(a) * r, y + sinf(a) * r, 0}; }
	sceGuDrawArray(GU_TRIANGLE_FAN, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_2D, N + 2, 0, v);
}

void hud_anneau(float x, float y, float r0, float r1, u32 c) { hud_appels++;
	sceGuDisable(GU_TEXTURE_2D);
	const int N = 24;
	SommetF *v = sceGuGetMemory(2 * (N + 1) * sizeof(SommetF));
	for (int i = 0; i <= N; i++) {
		float a = i * 6.2831853f / N, ca = cosf(a), sa = sinf(a);
		v[2 * i] = (SommetF){c, x + ca * r0, y + sa * r0, 0}; v[2 * i + 1] = (SommetF){c, x + ca * r1, y + sa * r1, 0};
	}
	sceGuDrawArray(GU_TRIANGLE_STRIP, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_2D, 2 * (N + 1), 0, v);
}

static int suivant(const unsigned char **p) {
	int c = *(*p)++;
	if (c >= 0xc0 && c < 0xe0 && **p) c = ((c & 0x1f) << 6) | (*(*p)++ & 0x3f);
	else if (c >= 0xe0 && c < 0xf0 && (*p)[0] && (*p)[1]) { c = ((c & 0x0f) << 12) | (((*p)[0] & 0x3f) << 6) | ((*p)[1] & 0x3f); *p += 2; }
	else if (c >= 0xf0) { while (**p && (**p & 0xc0) == 0x80) (*p)++; c = '?'; }
	return c;
}
static int glyphe(int c) {
	for (int i = 0; i < POLICE_NB; i++) if (police_codes[i] == c) return i;
	return '?' - 32;
}
static const Glyphe *police(int e, float *k) {
	if (e <= 1) { *k = 1; return police_petite; }
	*k = e / 2.0f; return police_grande;
}

int hud_largeur(const char *t, int e) {
	float k; const Glyphe *g = police(e, &k);
#ifdef PS2
	float n = 0;
#else
	int n = 0;
#endif
	const unsigned char *p = (const unsigned char *)t;
	while (*p) n += g[glyphe(suivant(&p))].av;
	return (int)(n * k);
}

static void texte_brut(float x, float y, const char *t, int e, u32 c) {
	float k; const Glyphe *g = police(e, &k);
	int n = 0; const unsigned char *p = (const unsigned char *)t;
	while (*p) { suivant(&p); n++; }
	if (!n) return;
	SommetT *v = sceGuGetMemory(2 * n * sizeof(SommetT));
	p = (const unsigned char *)t; int m = 0;
	for (int i = 0; i < n; i++) {
		const Glyphe *q = &g[glyphe(suivant(&p))];
		if (q->l) {
			float x0 = x + q->dx * k, y0 = y + q->dy * k;
#ifdef PS2   /* lettres calées sur les points de l'écran (zone sûre de gu_ps2.c), lues au quart du texel pour ne jamais déborder sur la voisine */
			if (k == 1) { x0 = (floorf((x0 * 0.94f + 14.4f) * (4 / 3.0f) + 0.5f) + 0.05f) * 0.75f; y0 = (floorf((y0 * 0.94f + 8.16f) * (448 / 272.0f) + 0.5f) + 0.05f) * (272 / 448.0f); x0 = (x0 - 14.4f) / 0.94f; y0 = (y0 - 8.16f) / 0.94f; }
			float b = k == 1 ? 0.25f : 0;
			v[2 * m] = (SommetT){q->x + b, q->y + b, c, x0, y0, 0};
			v[2 * m + 1] = (SommetT){q->x + q->l + b, q->y + q->h + b, c, x0 + q->l * k * POLICE_ECH_X, y0 + q->h * k * POLICE_ECH_Y, 0};
			m++; x += q->av * k; continue;
#endif
			v[2 * m] = (SommetT){q->x, q->y, c, x0, y0, 0};
			v[2 * m + 1] = (SommetT){q->x + q->l, q->y + q->h, c, x0 + q->l * k, y0 + q->h * k, 0};
			m++;
		}
		x += q->av * k;
	}
	if (m) sceGuDrawArray(GU_SPRITES, GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_2D, 2 * m, 0, v);
}

void hud_texte(int x, int y, const char *t, int e, u32 c, int align) { hud_appels++;
	if (align) { int w = hud_largeur(t, e); x -= align == 1 ? w / 2 : w; }
	sceGuEnable(GU_TEXTURE_2D);
#ifdef PS2
	sceGuClutLoad(256 / 8, tex); sceGuTexMode(GU_PSM_T8, 0, 0, 0); sceGuTexImage(0, 512, 256, 512, police_atlas);
#else
	sceGuTexMode(GU_PSM_8888, 0, 0, 0);
	sceGuTexImage(0, 256, 256, 256, tex);
#endif
	sceGuTexFunc(GU_TFX_MODULATE, GU_TCC_RGBA);
	sceGuTexFilter(e > 2 ? GU_LINEAR : GU_NEAREST, e > 2 ? GU_LINEAR : GU_NEAREST);
	sceGuTexWrap(GU_CLAMP, GU_CLAMP);
	sceGuTexScale(1.0f, 1.0f); sceGuTexOffset(0, 0);   /* en 2D, UV en texels */
	float d = e > 2 ? 2 : 1;
	texte_brut(x + d, y + d, t, e, (c & 0xff000000) ? ((((c >> 24) * 3 / 4) << 24)) : 0);
	texte_brut(x, y, t, e, c);
	sceGuDisable(GU_TEXTURE_2D);
	sceGuTexScale(1.0f, 1.0f);
}

/* ---- image du jeu (écran titre) */
static u8 *logo_px_[3]; static u32 *logo_clut_[3];   /* v1.3 : 2 images : 0 = affiche du titre, 1 = photo d'ambiance des menus */
#ifdef PS2   /* les grandes images des menus rendent leur mémoire pendant les missions ; hud_image les relit */
void gu_attendre(void); static char image_nom[3][40];
void hud_images_rendre(void) { gu_attendre(); for (int i = 0; i < 3; i++) if (logo_px_[i]) { free(logo_px_[i]); free(logo_clut_[i]); logo_px_[i] = 0; logo_clut_[i] = 0; } }
#endif
#ifdef PS2   /* outils/images_ps2.py */
#define IMG_L 640
#define IMG_H 448
#else
#define IMG_L 512
#define IMG_H 256
#endif
#ifdef PS2   /* au démarrage la mémoire est comptée : l'image n'est lue qu'au premier affichage */
int hud_image_charger(int slot, const char *chemin) { snprintf(image_nom[slot], sizeof image_nom[slot], "%s", chemin); return 0; }
static int image_lire(int slot, const char *chemin) {
#else
int hud_image_charger(int slot, const char *chemin) {
#endif
	FILE *f = fopen(chemin, "rb"); if (!f) return -1;
	char tag[4]; u16 d[2];
	if (fread(tag, 1, 4, f) != 4 || memcmp(tag, "LOGO", 4) || fread(d, 2, 2, f) != 2 || d[0] != IMG_L || d[1] != IMG_H) { fclose(f); return -2; }
	u32 *clut = memalign(16, 1024); fread(clut, 4, 256, f);
	#ifdef PS2
	u8 *px = memalign(64, IMG_L * IMG_H); fread(px, 1, IMG_L * IMG_H, f); fclose(f);
#else
	u8 *tmp = malloc(IMG_L * IMG_H), *px = memalign(16, IMG_L * IMG_H); fread(tmp, 1, IMG_L * IMG_H, f); fclose(f);
	gu_swizzle8(px, tmp, IMG_L, IMG_H); free(tmp);
#endif
	sceKernelDcacheWritebackRange(clut, 1024); sceKernelDcacheWritebackRange(px, IMG_L * IMG_H);
	logo_clut_[slot] = clut; logo_px_[slot] = px;
	return 0;
}
int hud_logo_charger(const char *chemin) { return hud_image_charger(0, chemin); }
void hud_logo(int x, int y, int w, int h, int a) { hud_image(0, x, y, w, h, a); }
void hud_image(int slot, int x, int y, int w, int h, int a) {
#ifdef PS2
	if (!logo_px_[slot] && image_nom[slot][0]) image_lire(slot, image_nom[slot]);
#endif
	u8 *logo_px = logo_px_[slot]; u32 *logo_clut = logo_clut_[slot];
	if (!logo_px) return;
	sceGuEnable(GU_TEXTURE_2D);
	sceGuClutMode(GU_PSM_8888, 0, 0xff, 0); sceGuClutLoad(256 / 8, logo_clut);
	sceGuTexMode(GU_PSM_T8, 0, 0, 1); sceGuTexImage(0, IMG_L, IMG_H, IMG_L, logo_px); sceGuTexFlush();
	sceGuTexFunc(GU_TFX_MODULATE, GU_TCC_RGBA); sceGuTexFilter(GU_LINEAR, GU_LINEAR); sceGuTexWrap(GU_CLAMP, GU_CLAMP);
	sceGuTexScale(1.0f, 1.0f); sceGuTexOffset(0, 0);
	SommetT *v = sceGuGetMemory(2 * sizeof(SommetT));
	u32 c = ((u32)a << 24) | 0xffffff;
	v[0] = (SommetT){0, 0, c, x, y, 0}; v[1] = (SommetT){IMG_L, IMG_H, c, x + w, y + h, 0};
#ifdef PS2
	int plein = !x && !y && w == 480 && h == 272; float b = plein ? 0.25f : 0.5f;   /* plein écran : un point de l'image = un point de l'écran, sans lissage */
	if (plein) sceGuTexFilter(GU_NEAREST, GU_NEAREST);
	v[0].u += b; v[0].v += b; v[1].u += b; v[1].v += b;
#endif
	sceGuDrawArray(GU_SPRITES, GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_2D, 2, 0, v);
	sceGuDisable(GU_TEXTURE_2D);
}

/* ---- vignette du menu de téléchargement : 'VIGN', 256 couleurs ABGR, 128 x 64 octets */
static u8 vign_px[128 * 64] __attribute__((aligned(16))); static u32 vign_clut[256] __attribute__((aligned(16)));
int hud_vignette_charger(const char *chemin) {
	FILE *f = fopen(chemin, "rb"); if (!f) return -1;
	char tag[4]; static u8 tmp[128 * 64] __attribute__((aligned(16)));
	int ok = fread(tag, 1, 4, f) == 4 && !memcmp(tag, "VIGN", 4) && fread(vign_clut, 4, 256, f) == 256 && fread(tmp, 1, sizeof tmp, f) == sizeof tmp; fclose(f); if (!ok) return -2;
	gu_swizzle8(vign_px, tmp, 128, 64); sceKernelDcacheWritebackRange(vign_clut, sizeof vign_clut); sceKernelDcacheWritebackRange(vign_px, sizeof vign_px);
	return 0;
}
void hud_vignette(int x, int y, int w, int h) {
	sceGuEnable(GU_TEXTURE_2D);
	sceGuClutMode(GU_PSM_8888, 0, 0xff, 0); sceGuClutLoad(256 / 8, vign_clut);
	sceGuTexMode(GU_PSM_T8, 0, 0, 1); sceGuTexImage(0, 128, 64, 128, vign_px); sceGuTexFlush();
	sceGuTexFunc(GU_TFX_REPLACE, GU_TCC_RGB); sceGuTexFilter(GU_LINEAR, GU_LINEAR); sceGuTexWrap(GU_CLAMP, GU_CLAMP);
	sceGuTexScale(1.0f, 1.0f); sceGuTexOffset(0, 0);
	SommetT *v = sceGuGetMemory(2 * sizeof(SommetT));
	v[0] = (SommetT){0, 0, 0xffffffff, x, y, 0}; v[1] = (SommetT){128, 64, 0xffffffff, x + w, y + h, 0};
	sceGuDrawArray(GU_SPRITES, GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_2D, 2, 0, v);
	sceGuDisable(GU_TEXTURE_2D);
}
