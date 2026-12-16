#include <string.h>
#include <malloc.h>
#include <pspkernel.h>
#include <pspgu.h>
#include "hud.h"
#include "police_base.h"
#include "police_latin.h"

static u32 *tex;   /* 128 x 128, 16 x 16 caractères */
typedef struct { u16 u, v; u32 c; s16 x, y, z, _p; } SommetT;
typedef struct { u32 c; s16 x, y, z, _p; } SommetR;

void hud_init(void) {
	tex = memalign(16, 128 * 128 * 4);
	memset(tex, 0, 128 * 128 * 4);
	for (int g = 0; g < 224; g++) {
		const unsigned char *b = g < 128 ? font8x8_basic[g] : font8x8_ext_latin[g - 128];
		int ox = (g % 16) * 8, oy = (g / 16) * 8;
		for (int y = 0; y < 8; y++)
			for (int x = 0; x < 8; x++)
				if (b[y] & (1 << x)) tex[(oy + y) * 128 + ox + x] = 0xffffffff;
	}
	sceKernelDcacheWritebackRange(tex, 128 * 128 * 4);
}

void hud_debut(void) {
	sceGuDisable(GU_DEPTH_TEST); sceGuDisable(GU_FOG); sceGuDisable(GU_LIGHTING); sceGuDisable(GU_CULL_FACE);
	sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0);
}

void hud_rect(int x, int y, int w, int h, u32 c) {
	sceGuDisable(GU_TEXTURE_2D);
	SommetR *v = sceGuGetMemory(2 * sizeof(SommetR));
	v[0].c = c; v[0].x = x; v[0].y = y; v[0].z = 0;
	v[1].c = c; v[1].x = x + w; v[1].y = y + h; v[1].z = 0;
	sceGuDrawArray(GU_SPRITES, GU_COLOR_8888 | GU_VERTEX_16BIT | GU_TRANSFORM_2D, 2, 0, v);
}

static int suivant(const unsigned char **p) {
	int c = *(*p)++;
	if (c >= 0xc0 && c < 0xe0 && **p) { c = ((c & 0x1f) << 6) | (*(*p)++ & 0x3f); }
	else if (c >= 0xe0) { while (**p && (**p & 0xc0) == 0x80) (*p)++; c = '?'; }
	if (c == 0x2019) c = '\'';
	return c;
}

int hud_largeur(const char *t, int e) {
	int n = 0; const unsigned char *p = (const unsigned char *)t;
	while (*p) { suivant(&p); n++; }
	return n * 8 * e;
}

static void texte_brut(int x, int y, const char *t, int e, u32 c) {
	int n = 0; const unsigned char *p = (const unsigned char *)t;
	while (*p) { suivant(&p); n++; }
	if (!n) return;
	SommetT *v = sceGuGetMemory(2 * n * sizeof(SommetT));
	p = (const unsigned char *)t;
	for (int i = 0; i < n; i++) {
		int ch = suivant(&p), g;
		if (ch < 128) g = ch; else if (ch >= 0xa0 && ch < 0x100) g = ch - 0xa0 + 128; else g = '?';
		int u = (g % 16) * 8, w = (g / 16) * 8;
		v[2 * i].u = u; v[2 * i].v = w; v[2 * i].c = c; v[2 * i].x = x + i * 8 * e; v[2 * i].y = y; v[2 * i].z = 0;
		v[2 * i + 1].u = u + 8; v[2 * i + 1].v = w + 8; v[2 * i + 1].c = c; v[2 * i + 1].x = x + (i + 1) * 8 * e; v[2 * i + 1].y = y + 8 * e; v[2 * i + 1].z = 0;
	}
	sceGuDrawArray(GU_SPRITES, GU_TEXTURE_16BIT | GU_COLOR_8888 | GU_VERTEX_16BIT | GU_TRANSFORM_2D, 2 * n, 0, v);
}

void hud_texte(int x, int y, const char *t, int e, u32 c, int align) {
	if (align) { int w = hud_largeur(t, e); x -= align == 1 ? w / 2 : w; }
	sceGuEnable(GU_TEXTURE_2D);
	sceGuTexMode(GU_PSM_8888, 0, 0, 0);
	sceGuTexImage(0, 128, 128, 128, tex);
	sceGuTexFunc(GU_TFX_MODULATE, GU_TCC_RGBA);
	sceGuTexFilter(GU_NEAREST, GU_NEAREST);
	sceGuTexWrap(GU_CLAMP, GU_CLAMP);
	sceGuTexScale(1, 1); sceGuTexOffset(0, 0);
	texte_brut(x + e, y + e, t, e, (c & 0xff000000) | 0x000000);
	texte_brut(x, y, t, e, c);
	sceGuDisable(GU_TEXTURE_2D);
}
