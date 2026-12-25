/* images_villes.c : les images de l'écran « Choisir la ville » (data/villes_images.bin, outils/images_villes.py).
   Rien n'est en mémoire en dehors de cet écran : images_villes_ouvrir charge les vignettes, images_villes_avancer déplie une grande image à la fois, images_villes_fermer rend tout. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <malloc.h>
#include <pspkernel.h>
#include <pspgu.h>
#include "images_villes.h"
#define STB_IMAGE_IMPLEMENTATION
#define STB_IMAGE_STATIC
#define STBI_ONLY_JPEG
#define STBI_NO_STDIO
#define STBI_NO_LINEAR
#define STBI_NO_HDR
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wunused-function"
#include <stb_image.h>
#pragma GCC diagnostic pop

typedef struct { float u, v; u32 c; float x, y, z; } SommetT;
#define NMAX 8
#define VIGN_L 73
#define VIGN_H 56
static u8 *paquet; static const u8 *jpg[NMAX + 1]; static u32 taille[NMAX + 1]; static int nb;
static u16 *tex[NMAX + 1]; static int rate[NMAX + 1];   /* la dernière case est la bande des vignettes */

static u16 *deplier(int i, int h_tex) {   /* JPEG -> texture 5650 de 512 de large, tramée pour que le ciel reste lisse */
	static const s8 T[4][4] = {{-4, 0, -3, 1}, {2, -2, 3, -1}, {-3, 1, -4, 0}, {3, -1, 2, -2}};
	int l, h, k; u8 *px = stbi_load_from_memory(jpg[i], taille[i], &l, &h, &k, 3); if (!px) return 0;
	u16 *t = l <= 512 && h <= h_tex ? memalign(16, 512 * h_tex * 2) : 0;
	if (t) {
		memset(t, 0, 512 * h_tex * 2);
		for (int y = 0; y < h; y++) for (int x = 0; x < l; x++) {
			const u8 *p = px + (y * l + x) * 3; int d = T[y & 3][x & 3], r = p[0] + d, v = p[1] + d / 2, b = p[2] + d;
			r = r < 0 ? 0 : r > 255 ? 255 : r; v = v < 0 ? 0 : v > 255 ? 255 : v; b = b < 0 ? 0 : b > 255 ? 255 : b;
			t[y * 512 + x] = r >> 3 | v >> 2 << 5 | b >> 3 << 11;
		}
		sceKernelDcacheWritebackRange(t, 512 * h_tex * 2);
	}
	stbi_image_free(px); return t;
}
int images_villes_ouvrir(int n) {
	if (paquet) return 1;
	FILE *f = fopen("data/villes_images.bin", "rb"); if (!f) return 0;
	u32 tete[2 + NMAX + 1], total = 0; int ok = n <= NMAX && fread(tete, 4, 2 + n + 1, f) == (size_t)(2 + n + 1) && !memcmp(tete, "VIMG", 4) && (int)tete[1] == n;
	for (int i = 0; ok && i <= n; i++) { taille[i] = tete[2 + i]; if (taille[i] > 400000) ok = 0; total += taille[i]; }
	if (ok && (paquet = malloc(total)) && fread(paquet, 1, total, f) != total) { free(paquet); paquet = 0; }
	fclose(f); if (!paquet) return 0;
	const u8 *p = paquet; for (int i = 0; i <= n; i++) { jpg[i] = p; p += taille[i]; rate[i] = 0; }
	nb = n; tex[NMAX] = deplier(n, 64); return 1;
}
void images_villes_fermer(void) {
	if (!paquet) return;
	for (int i = 0; i <= NMAX; i++) { free(tex[i]); tex[i] = 0; }
	free(paquet); paquet = 0; nb = 0;
}
int images_villes_prete(int i) { return paquet && i < nb && tex[i]; }
int images_villes_avancer(int i) {
	for (int k = 0; k < nb; k++) { int v = (i + (k & 1 ? (k + 1) / 2 : nb - k / 2)) % nb; if (!tex[v] && !rate[v]) { if (!(tex[v] = deplier(v, 256))) rate[v] = 1; return 1; } }   /* la ville choisie, puis ses voisines */
	return 0;
}
static void quad(const u16 *t, int h_tex, float u0, float v0, float u1, float v1, float x, float y, float l, float h, float pente, u32 c) {
	SommetT *s = sceGuGetMemory(4 * sizeof(SommetT));
	s[0] = (SommetT){u0 + (u1 - u0) * pente / l, v0, c, x + pente, y, 0}; s[1] = (SommetT){u1, v0, c, x + l, y, 0};
	s[2] = (SommetT){u0, v1, c, x, y + h, 0}; s[3] = (SommetT){u1 - (u1 - u0) * pente / l, v1, c, x + l - pente, y + h, 0};
	if (t) {
		sceGuEnable(GU_TEXTURE_2D); sceGuTexMode(GU_PSM_5650, 0, 0, 0); sceGuTexImage(0, 512, h_tex, 512, t); sceGuTexFlush();
		sceGuTexFunc(GU_TFX_MODULATE, GU_TCC_RGBA); sceGuTexFilter(GU_LINEAR, GU_LINEAR); sceGuTexWrap(GU_CLAMP, GU_CLAMP); sceGuTexScale(1, 1); sceGuTexOffset(0, 0);
	} else sceGuDisable(GU_TEXTURE_2D);
	sceGuDrawArray(GU_TRIANGLE_STRIP, GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_2D, 4, 0, s);
	sceGuDisable(GU_TEXTURE_2D);
}
void images_villes_grande(int i, float zoom, int a) {   /* 480 x 256 en haut de l'écran ; tant qu'elle n'est pas dépliée, sa vignette agrandie */
	u32 c = (u32)a << 24 | 0xffffff; float m = (1 - 1 / zoom) / 2;
	if (images_villes_prete(i)) quad(tex[i], 256, 480 * m, 256 * m, 480 * (1 - m), 256 * (1 - m), 0, 0, 480, 256, 0, c);
	else if (paquet && tex[NMAX]) quad(tex[NMAX], 64, i * VIGN_L + 1, 1, (i + 1) * VIGN_L - 1, VIGN_H - 1, 0, 0, 480, 256, 0, c);
}
void images_villes_penche(float x, float y, float l, float h, float pente, u32 c) { quad(0, 0, 0, 0, 0, 0, x, y, l, h, pente, c); }
void images_villes_vignette(int i, float x, float y, float l, float h, float pente, u32 c) {
	if (!paquet || !tex[NMAX]) { images_villes_penche(x, y, l, h, pente, 0xff303030); return; }
	float r = l / h * VIGN_H, m = r < VIGN_L ? (VIGN_L - r) / 2 : 0;   /* recadrée au milieu, jamais écrasée */
	quad(tex[NMAX], 64, i * VIGN_L + m + .5f, .5f, (i + 1) * VIGN_L - m - .5f, VIGN_H - .5f, x, y, l, h, pente, c);
}
