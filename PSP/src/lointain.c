/* lointain.c : décor lointain d'une ville : voir lointain.h. Rien ici ne touche aux collisions ni à la carte. */
#include <pspgu.h>
#include <pspgum.h>
#include <pspkernel.h>
#include <stdlib.h>
#include <malloc.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "lointain.h"
#include "monde.h"
#include "gu_base.h"
typedef struct { float u, v; u32 c; float x, y, z; } S;
typedef struct { u16 w, h, niv, drapeau; u32 *clut; u8 *bloc, *px[4]; } T;
typedef struct { int tex, genre; u32 n; float c[3], r; S *v; } Lot;
#define MAX_T 12
#define MAX_L 40
static T tx[MAX_T]; static Lot lots[MAX_L]; static int nt, nl; int lointain_stat_tris;
int lointain_present(void) { return nl > 0; }
void lointain_liberer(void) {
	for (int i = 0; i < nt; i++) { free(tx[i].clut); free(tx[i].bloc); } for (int i = 0; i < nl; i++) free(lots[i].v);
	memset(tx, 0, sizeof tx); memset(lots, 0, sizeof lots); nt = nl = 0;
}
int lointain_charger(const char *mkw) {
	char nom[128]; lointain_liberer(); int l = strlen(mkw); if (l < 5 || l > 110) return 0;
	memcpy(nom, mkw, l - 4); strcpy(nom + l - 4, "_loin.bin"); FILE *f = fopen(nom, "rb"); if (!f) return 0;
	char tag[4]; u32 k[2]; int ok = fread(tag, 1, 4, f) == 4 && !memcmp(tag, "LOI1", 4) && fread(k, 4, 2, f) == 2 && k[0] <= MAX_T && k[1] <= MAX_L; u8 *tmp = ok ? memalign(16, 512 * 512) : 0; ok = ok && tmp;
	for (u32 i = 0; ok && i < k[0]; i++) {
		T *t = &tx[i]; if (fread(t, 2, 4, f) != 4 || t->w > 512 || t->h > 512 || t->niv > 4) { ok = 0; break; }
		int total = 0; for (int n = 0; n < t->niv; n++) total += (t->w >> n) * (t->h >> n);
		t->clut = memalign(16, 1024); t->bloc = memalign(16, total); nt = i + 1; if (!t->clut || !t->bloc) { ok = 0; break; }
		ok = fread(t->clut, 4, 256, f) == 256; u8 *d = t->bloc;
		for (int n = 0; ok && n < t->niv; n++) { int w = t->w >> n, h = t->h >> n; ok = fread(tmp, 1, w * h, f) == (size_t)(w * h); gu_swizzle8(d, tmp, w, h); t->px[n] = d; d += w * h; }
	}
	for (u32 i = 0; ok && i < k[1]; i++) {
		Lot *o = &lots[i]; ok = fread(o, 4, 7, f) == 7 && o->n < 60000; if (!ok) break;
		o->v = memalign(16, o->n * sizeof(S)); if (!o->v) { ok = 0; break; } nl = i + 1; ok = fread(o->v, sizeof(S), o->n, f) == o->n;
	}
	free(tmp); fclose(f); if (!ok) { lointain_liberer(); return 0; }
	sceKernelDcacheWritebackAll(); return 1;
}
static void poser_tex(int i) {
	if (i < 0) { sceGuDisable(GU_TEXTURE_2D); return; }
	T *t = &tx[i]; sceGuEnable(GU_TEXTURE_2D); sceGuClutMode(GU_PSM_8888, 0, 0xff, 0); sceGuClutLoad(256 / 8, t->clut); sceGuTexMode(GU_PSM_T8, t->niv - 1, 0, 1);
	for (int n = 0; n < t->niv; n++) sceGuTexImage(n, t->w >> n, t->h >> n, t->w >> n, t->px[n]);
	sceGuTexFlush(); sceGuTexFunc(GU_TFX_MODULATE, t->drapeau ? GU_TCC_RGBA : GU_TCC_RGB); sceGuTexFilter(t->niv > 1 ? GU_LINEAR_MIPMAP_LINEAR : GU_LINEAR, GU_LINEAR); sceGuTexLevelMode(GU_TEXTURE_AUTO, 0); sceGuTexScale(1, 1); sceGuTexOffset(0, 0);
	if (t->niv > 1) sceGuTexWrap(GU_REPEAT, GU_REPEAT); else sceGuTexWrap(GU_CLAMP, GU_CLAMP);
}
void lointain_dessiner(float ex, float ey, float ez, float dx, float dz) {
	const int F = GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D; lointain_stat_tris = 0; if (!nl) return;
	float k = monde_tan_h * 1.08f + 0.05f, kr = sqrtf(1 + k * k);
	sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); ScePspFVector3 o = {ex, ey, ez}; sceGumTranslate(&o); sceGumUpdateMatrix();
	sceGuDisable(GU_CULL_FACE); sceGuDisable(GU_ALPHA_TEST); sceGuDisable(GU_FOG); sceGuDepthMask(GU_TRUE); sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0);
	for (int passe = 0; passe < 2; passe++) {
		if (passe) { sceGumLoadIdentity(); sceGumUpdateMatrix(); sceGuDisable(GU_BLEND); sceGuEnable(GU_FOG); sceGuDepthMask(GU_FALSE); }
		for (int i = 0; i < nl; i++) {
			Lot *l = &lots[i]; if ((l->genre == 0) != (passe == 0)) continue;
			float x = l->c[0] - (passe ? ex : 0), z = l->c[2] - (passe ? ez : 0), av = x * dx + z * dz, lat = fabsf(x * dz - z * dx); if (av < -l->r || lat - av * k > l->r * kr) continue;
			poser_tex(l->tex); int dr = l->tex < 0 ? 0 : tx[l->tex].drapeau;
			if (passe) { if (dr == 1) { sceGuEnable(GU_ALPHA_TEST); sceGuAlphaFunc(GU_GREATER, 0x70, 0xff); } else sceGuDisable(GU_ALPHA_TEST); }
			if (l->genre == 2) { float t = (sceKernelGetSystemTimeLow() >> 10 & 0xffff) * (1.0f / 65536); sceGuTexOffset(t * 2, t * 5); }
			sceGuDrawArray(GU_TRIANGLES, F, l->n, 0, l->v); lointain_stat_tris += l->n / 3;
		}
	}
	sceGuTexOffset(0, 0); sceGuDisable(GU_ALPHA_TEST); sceGuDisable(GU_TEXTURE_2D); sceGuEnable(GU_CULL_FACE); monde_tex_oublier();
}
