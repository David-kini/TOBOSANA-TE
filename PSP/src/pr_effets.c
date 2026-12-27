/* Étincelles, poussière rousse, reflets du soleil, lueur du soir (bloom) et bords assombris. */
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <malloc.h>
#include <pspkernel.h>
#include <pspge.h>
#include "pr_moteur.h"

typedef struct { float u, v; u32 c; float x, y, z; } SommetE;
#define TYPE_E (GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D)
typedef struct { V3 p, v; float age, vie, t, ph; int braise; } Etincelle;
typedef struct { V3 p, v; float t, dt, a, age, vie; u32 c; u8 image, mir; } Volute;
#define NB_E 74
#define NB_V 34
static Etincelle et[NB_E]; static Volute vo[NB_V];
static Tex halo, fumee, voile; static int pret; static unsigned t1, t2, t3;      /* adresses en mémoire vidéo : 240x136, 120x68, 120x68 */

int effets_charger(const char *chemin) {
	FILE *f = fopen(chemin, "rb"); if (!f) return -1;
	int r = tex_lire(f, &halo, 0); if (!r) r = tex_lire(f, &fumee, 0); if (!r) r = tex_lire(f, &voile, 0); fclose(f); if (r) return -2;
	void *a = gu_vram_texture(256 * 136 * 4), *b = gu_vram_texture(128 * 68 * 4), *c = gu_vram_texture(128 * 68 * 4); t1 = 0;      /* réservées avant les textures de la carte */
	if (a && b && c) { unsigned o = (unsigned)sceGeEdramGetAddr(); t1 = (unsigned)a - o; t2 = (unsigned)b - o; t3 = (unsigned)c - o; }
	sceKernelDcacheWritebackAll(); pret = 1; return 0;
}

void effets_rendre(void) { tex_rendre(&halo); tex_rendre(&fumee); tex_rendre(&voile); pret = 0; t1 = 0; }

/* ---- particules ---- */
static void naitre_e(Etincelle *e, int i) {
	float d = 2.4f + 15 * alea() * alea(), l = (alea() * 2 - 1) * (d * .75f + 1);
	float ax = sinf(cam.cap), az = cosf(cam.cap); e->p.x = cam.pos.x + ax * d - az * l; e->p.z = cam.pos.z + az * d + ax * l;
	e->braise = i < 26; float s = terrain_y(e->p.x, e->p.z); e->p.y = s + (e->braise ? .4f + 1.5f * alea() : .5f + 2.6f * alea());
	e->v = (V3){.25f + .5f * alea(), e->braise ? .22f + .40f * alea() : .03f, (alea() - .5f) * .35f}; e->age = 0; e->vie = 2.6f + 4.2f * alea(); e->ph = alea() * 6.28f;
	e->t = e->braise ? .034f + .040f * alea() * alea() : .010f + .008f * alea();
}
/* sources de poussière : la zone brune de droite, le bord gauche, la crête (comme dans l'image), et la piste de la bataille */
static const struct { float x, z, r; u32 c; float a; } SOURCES[5] = {{27, 12, 15, 0x4a5c90, .30f}, {-33, 20, 14, 0x4c5a86, .24f}, {9, -33, 13, 0x545f86, .22f}, {0, 52, 14, 0x4a5a8c, .20f}, {-8, -30, 16, 0x6e6c80, .16f}};
static void naitre_v(Volute *v, int i, int debut) {
	int k = i % 5 == 4 ? 4 : i % 10 < 5 ? 0 : i % 4; float a = alea() * 6.28f, r = sqrtf(alea()) * SOURCES[k].r;
	v->p.x = SOURCES[k].x + cosf(a) * r; v->p.z = SOURCES[k].z + sinf(a) * r * .7f; v->t = 1.1f + 1.3f * alea(); v->p.y = terrain_y(v->p.x, v->p.z) + v->t * .55f;
	v->v = (V3){.35f + .55f * alea(), .05f + .12f * alea(), (alea() - .5f) * .3f}; v->dt = .28f + .30f * alea(); v->a = SOURCES[k].a * (.6f + .5f * alea()); v->c = SOURCES[k].c; v->vie = 8 + 7 * alea(); v->age = debut ? v->vie * alea() : 0; v->image = (u8)(alea() * 3.99f); v->mir = alea() < .5f;
	if (debut) { v->t += v->dt * v->age; v->p.x += v->v.x * v->age; v->p.y += v->v.y * v->age; }
}
void effets_maj(float dt, float t) {
	static int debut = 1; (void)t;
	for (int i = 0; i < NB_E; i++) {
		Etincelle *e = &et[i]; if (debut) { naitre_e(e, i); e->age = e->vie * alea(); } e->age += dt;
		V3 w = herbe_vent(e->p.x, e->p.z, t); float s = sinf(e->ph + e->age * 2.6f);
		e->p.x += (e->v.x + w.x * .9f) * dt; e->p.y += (e->v.y + .16f * s) * dt; e->p.z += (e->v.z + w.z + .22f * s) * dt;
		float dx = e->p.x - cam.pos.x, dz = e->p.z - cam.pos.z; if (e->age > e->vie || dx * cam.av.x + dz * cam.av.z < -2 || dx * dx + dz * dz > 26 * 26) naitre_e(e, i);
	}
	for (int i = 0; i < NB_V; i++) { Volute *v = &vo[i]; if (debut) naitre_v(v, i, 1); v->age += dt; v->p.x += v->v.x * dt; v->p.y += v->v.y * dt; v->p.z += v->v.z * dt; v->t += v->dt * dt; if (v->age > v->vie) naitre_v(v, i, 0); }
	debut = 0;
}
static SommetE *carre(SommetE *s, V3 p, float r, float h, float u0, float v0, float u1, float v1, u32 c) {   /* carré tourné vers l'oeil */
	V3 a = {cam.dr.x * r, cam.dr.y * r, cam.dr.z * r}, b = {cam.ht.x * h, cam.ht.y * h, cam.ht.z * h};
	SommetE A = {u0, v1, c, p.x - a.x - b.x, p.y - a.y - b.y, p.z - a.z - b.z}, B = {u1, v1, c, p.x + a.x - b.x, p.y + a.y - b.y, p.z + a.z - b.z}, C = {u1, v0, c, p.x + a.x + b.x, p.y + a.y + b.y, p.z + a.z + b.z}, D = {u0, v0, c, p.x - a.x + b.x, p.y - a.y + b.y, p.z - a.z + b.z};
	s[0] = A; s[1] = B; s[2] = C; s[3] = A; s[4] = C; s[5] = D; return s + 6;
}
/* bancs de brume qui dérivent dans la vallée, entre les arbres : la nappe n'est plus un lac plat */
#define NB_B 44
void effets_vallee(float t) {
	static struct { float a, r, y, l, h, al, ph; u8 im, mir; } b[NB_B]; static int fait; static float pr[NB_B], sa[NB_B], ca[NB_B]; static u8 o[NB_B]; static int im;
	if (!pret) return;
	if (!fait) { fait = 1; for (int i = 0; i < NB_B; i++) { o[i] = i; b[i].a = (i + alea()) * 2 * PI / NB_B; b[i].r = 130 + 270 * alea(); b[i].y = -25 + 9 * alea() * alea(); b[i].l = 26 + 34 * alea(); b[i].h = 7 + 7 * alea(); b[i].al = .22f + .24f * alea(); b[i].ph = alea() * 6.28f; b[i].im = (u8)(alea() * 3.99f); b[i].mir = alea() < .5f; } }
	SommetE *v = sceGuGetMemory(NB_B * 6 * sizeof(SommetE)), *s = v; float th = fmodf(t * .11f, 2 * PI), derive = fmodf(t * .0016f, 2 * PI);
	im++; for (int i = 0; i < NB_B; i++) {      /* la dérive est très lente : un banc sur huit est replacé à chaque image */
		if (fait == 1 || ((i ^ im) & 7) == 0) { float a = b[i].a + derive; sa[i] = sinf(a); ca[i] = -cosf(a); } pr[i] = (sa[i] * b[i].r - cam.pos.x) * cam.av.x + (ca[i] * b[i].r - cam.pos.z) * cam.av.z;
	} fait = 2;
	for (int i = 1; i < NB_B; i++) { u8 k = o[i]; int j = i; while (j > 0 && pr[o[j - 1]] < pr[k]) { o[j] = o[j - 1]; j--; } o[j] = k; }
	for (int n = 0; n < NB_B; n++) {
		int i = o[n]; if (pr[i] < 60) continue; V3 p = {sa[i] * b[i].r, b[i].y + .8f * sinf(b[i].ph + th), ca[i] * b[i].r}; if (!cam_voit(p.x, p.y, p.z, b[i].l)) continue;
		float al = b[i].al * (.75f + .25f * sinf(b[i].ph * 1.7f + th)); u32 c = meler(decor_brume(p.x - cam.pos.x, p.z - cam.pos.z), 0xffb8c0d4, .22f);
		float u = (b[i].im & 1) * .5f + .002f, w = (b[i].im >> 1) * .5f + .002f, u2 = u + .496f; if (b[i].mir) { float x = u; u = u2; u2 = x; }
		s = carre(s, p, b[i].l, b[i].h, u, w, u2, w + .496f, (c & 0xffffff) | (u32)(255 * al) << 24);
	}
	if (s == v) return;
	sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); sceGuDisable(GU_CULL_FACE); sceGuDepthMask(1); sceGuDisable(GU_FOG); sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0);
	tex_mettre(&fumee, GU_TFX_MODULATE, GU_CLAMP, GU_CLAMP, 0); dessin(GU_TRIANGLES, TYPE_E, s - v, 0, v);
	sceGuDisable(GU_BLEND); sceGuDepthMask(0); sceGuEnable(GU_CULL_FACE);
}

void effets_dessiner(float t) {
	if (!pret) return;
	sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); sceGuDisable(GU_CULL_FACE); sceGuEnable(GU_DEPTH_TEST); sceGuDepthMask(1); sceGuDisable(GU_FOG); sceGuDisable(GU_LIGHTING); sceGuEnable(GU_BLEND);
	/* poussière, de la plus lointaine à la plus proche */
	u8 o[NB_V]; float pr[NB_V]; for (int i = 0; i < NB_V; i++) { pr[i] = (vo[i].p.x - cam.pos.x) * cam.av.x + (vo[i].p.z - cam.pos.z) * cam.av.z; int j = i; while (j > 0 && pr[o[j - 1]] < pr[i]) { o[j] = o[j - 1]; j--; } o[j] = i; }
	SommetE *v = sceGuGetMemory(NB_V * 6 * sizeof(SommetE)), *s = v; 
	for (int i = 0; i < NB_V; i++) {
		const Volute *q = &vo[o[i]]; float d = pr[o[i]]; if (d < 3.5f || !cam_voit(q->p.x, q->p.y, q->p.z, q->t)) continue;
		float a = q->a * adoucir(q->age / 2.2f) * adoucir((q->vie - q->age) / 4.5f) * borner((d - 3.5f) / 6, 0, 1); int al = (int)(255 * a); if (al < 3) continue;
		float u = (q->image & 1) * .5f + .002f, w = (q->image >> 1) * .5f + .002f, u2 = u + .496f; if (q->mir) { float x = u; u = u2; u2 = x; }
		u32 c = meler(q->c | 0xff000000, decor_brume(q->p.x - cam.pos.x, q->p.z - cam.pos.z), borner(d / 170, 0, .6f)); s = carre(s, q->p, q->t, q->t * .72f, u, w, u2, w + .496f, (c & 0xffffff) | (u32)al << 24);
	}
	if (s != v) { tex_mettre(&fumee, GU_TFX_MODULATE, GU_CLAMP, GU_CLAMP, 0); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0); dessin(GU_TRIANGLES, TYPE_E, s - v, 0, v); }
	/* braises orange et poussières dorées */
	v = s = sceGuGetMemory(NB_E * 6 * sizeof(SommetE));
	for (int i = 0; i < NB_E; i++) {
		const Etincelle *e = &et[i]; float dx = e->p.x - cam.pos.x, dy = e->p.y - cam.pos.y, dz = e->p.z - cam.pos.z, d = sqrtf(dx * dx + dy * dy + dz * dz) + .01f; if (d < 1.0f || !cam_voit(e->p.x, e->p.y, e->p.z, .3f)) continue;
		float a = adoucir(e->age / .7f) * adoucir((e->vie - e->age) / 1.1f), face = borner((dx * SOLEIL.x + dz * SOLEIL.z) / d, 0, 1), k = e->braise ? a * (.72f + .28f * sinf(e->ph + e->age * 11)) : a * (.10f + .55f * face * face);
		float r = e->t * (e->braise ? 2.1f : 1.7f), mini = d * cam.tv / 136 * (e->braise ? 1.9f : 1.1f); if (r < mini) { k *= .55f + .45f * r / mini; r = mini; }
		float maxi = d * cam.tv / 136 * 5.2f; if (r > maxi) { k *= .40f + .60f * maxi / r; r = maxi; }      /* tout près de l'oeil : un point qui passe, pas une boule devant un visage */
		float ciel = adoucir(dy / d * 7); int R = (int)(255 * k), G = (int)((e->braise ? 140 : 200) * k * (1 - .45f * ciel)), B = (int)((e->braise ? 42 : 132) * k * (1 - .55f * ciel));      /* devant le ciel clair : plus rouge, sinon le point paraît vert */ s = carre(s, e->p, r, r, 0, 0, 1, 1, ABGR(255, B, G, R));
	}
	if (s != v) { tex_mettre(&halo, GU_TFX_MODULATE, GU_CLAMP, GU_CLAMP, 0); sceGuBlendFunc(GU_ADD, GU_ONE_MINUS_DST_COLOR, GU_FIX, 0, 0xffffff);   /* éclaircir sans saturer : pas de reflets verts devant le ciel */ dessin(GU_TRIANGLES, TYPE_E, s - v, 0, v); }
	(void)t; sceGuDepthMask(0); sceGuDisable(GU_BLEND); sceGuEnable(GU_CULL_FACE); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0);
}

/* ---- passes plein écran : lueur et bords ---- */
typedef struct { u16 u, v; s16 x, y, z; } Sommet2;
typedef struct { u32 c; s16 x, y, z, _p; } SommetC;
#define ABS(o) ((void *)((unsigned)sceGeEdramGetAddr() + (o)))
static void cible(unsigned o, int pas, int l, int h) { sceGuDrawBufferList(GU_PSM_8888, (void *)o, pas); sceGuOffset(2048 - l / 2, 2048 - h / 2); sceGuViewport(2048, 2048, l, h); sceGuScissor(0, 0, l, h); }
static void source(unsigned o, int pas, int l, int h) { sceGuTexMode(GU_PSM_8888, 0, 0, 0); sceGuTexImage(0, l, h, pas, ABS(o)); sceGuTexFunc(GU_TFX_REPLACE, GU_TCC_RGB); sceGuTexFilter(GU_LINEAR, GU_LINEAR); sceGuTexWrap(GU_CLAMP, GU_CLAMP); sceGuTexFlush(); sceGuTexSync(); }
static void copie(int sl, int sh, int dl, int dh, float ox, float oy) {   /* par bandes : la mémoire des textures de la PSP les lit plus vite */
	int n = (sl + 31) / 32; Sommet2 *v = sceGuGetMemory(2 * n * sizeof(Sommet2));
	for (int i = 0; i < n; i++) { int a = i * 32, b = a + 32; if (b > sl) b = sl; v[2 * i] = (Sommet2){a + ox, oy, a * dl / sl, 0, 0}; v[2 * i + 1] = (Sommet2){b + ox, sh + oy, b * dl / sl, dh, 0}; }
	sceGuDrawArray(GU_SPRITES, GU_TEXTURE_16BIT | GU_VERTEX_16BIT | GU_TRANSFORM_2D, 2 * n, 0, v);
}
static void aplat(int l, int h, u32 c) { SommetC *v = sceGuGetMemory(2 * sizeof(SommetC)); v[0] = (SommetC){c, 0, 0, 0, 0}; v[1] = (SommetC){c, l, h, 0, 0}; sceGuDisable(GU_TEXTURE_2D); sceGuDrawArray(GU_SPRITES, GU_COLOR_8888 | GU_VERTEX_16BIT | GU_TRANSFORM_2D, 2, 0, v); sceGuEnable(GU_TEXTURE_2D); }

void effets_image(int lueur) {
	sceGuDisable(GU_DEPTH_TEST); sceGuDepthMask(1); sceGuDisable(GU_CULL_FACE); sceGuDisable(GU_FOG); sceGuDisable(GU_LIGHTING); sceGuDisable(GU_ALPHA_TEST);
	/* le soleil dans l'objectif : voile doré quand on regarde vers lui */
	float f = SOLEIL.x * cam.av.x + SOLEIL.y * cam.av.y + SOLEIL.z * cam.av.z;
	if (pret && f > .25f) {
		float x = 240 + (SOLEIL.x * cam.dr.x + SOLEIL.z * cam.dr.z) / f / cam.th * 240, y = 136 - (SOLEIL.x * cam.ht.x + SOLEIL.y * cam.ht.y + SOLEIL.z * cam.ht.z) / f / cam.tv * 136;
		float ec = fmaxf(fabsf(x - 240) / 240, fabsf(y - 136) / 136), k = borner(1.9f - ec, 0, 1) * borner((f - .25f) * 3, 0, 1); int R = (int)(52 * k), G = (int)(25 * k), B = (int)(9 * k);
		if (R > 2) { static struct { float u, v; u32 c; float x, y, z; } *v; v = sceGuGetMemory(4 * sizeof *v); u32 c = ABGR(255, B, G, R); float r = 330; for (int i = 0; i < 4; i++) { v[i].u = (i & 1) * 64; v[i].v = (i >> 1) * 64; v[i].c = c; v[i].x = x + (i & 1 ? r : -r); v[i].y = y + (i >> 1 ? r : -r); v[i].z = 0; }
			sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_FIX, GU_FIX, 0xffffff, 0xffffff); tex_mettre(&voile, GU_TFX_MODULATE, GU_CLAMP, GU_CLAMP, 0); sceGuTexLevelMode(GU_TEXTURE_CONST, 0); sceGuDrawArray(GU_TRIANGLE_STRIP, GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_2D, 4, 0, v); }
	}
	if (lueur && t1) {
		unsigned ecran = gu_tampon; sceGuEnable(GU_TEXTURE_2D); sceGuDisable(GU_BLEND); sceGuTexLevelMode(GU_TEXTURE_CONST, 0);
		cible(t1, 256, 240, 136); source(ecran, 512, 512, 512); copie(480, 272, 240, 136, 0, 0);
		cible(t2, 128, 120, 68); source(t1, 256, 256, 256); copie(240, 136, 120, 68, 0, 0);
		/* on ne garde que ce qui dépasse un seuil (herbe éclairée, ciel, reflets) */
		sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_REVERSE_SUBTRACT, GU_FIX, GU_FIX, 0xffffff, 0xffffff); aplat(120, 68, 0xff444a50); sceGuDisable(GU_BLEND);
		/* flou : quatre copies décalées, deux fois, en s'écartant */
		for (int p = 0; p < 4; p++) {
			unsigned a = p & 1 ? t3 : t2, b = p & 1 ? t2 : t3; int e = 1 + p; cible(b, 128, 120, 68); source(a, 128, 128, 128);
			sceGuDisable(GU_BLEND); sceGuTexFunc(GU_TFX_REPLACE, GU_TCC_RGB); copie(120, 68, 120, 68, 0, 0); sceGuEnable(GU_BLEND);
			static const s8 d[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}}; static const u32 q[4] = {0x808080, 0x555555, 0x404040, 0x333333};
			for (int i = 0; i < 4; i++) {   /* moyenne glissante : 1/2, 1/3, 1/4, 1/5 */
				sceGuBlendFunc(GU_ADD, GU_FIX, GU_FIX, q[i], 0xffffff - q[i]); int dx = d[i][0] * e, dy = d[i][1] * e; Sommet2 *v = sceGuGetMemory(2 * sizeof(Sommet2)); int x0 = dx > 0 ? 0 : -dx, y0 = dy > 0 ? 0 : -dy, x1 = dx > 0 ? 120 - dx : 120, y1 = dy > 0 ? 68 - dy : 68;
				v[0] = (Sommet2){x0 + dx, y0 + dy, x0, y0, 0}; v[1] = (Sommet2){x1 + dx, y1 + dy, x1, y1, 0}; sceGuDrawArray(GU_SPRITES, GU_TEXTURE_16BIT | GU_VERTEX_16BIT | GU_TRANSFORM_2D, 2, 0, v);
			}
		}
		cible(ecran, 512, 480, 272); source(t2, 128, 128, 128); sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_FIX, GU_FIX, 0x4c545c, 0xffffff); copie(120, 68, 480, 272, 0, 0);
	}
	/* bords assombris, bas de l'image plus dense */
	enum { NX = 12, NY = 7 }; SommetC *v = sceGuGetMemory(NY * (NX + 1) * 2 * sizeof(SommetC)), *s = v; sceGuDisable(GU_TEXTURE_2D);
	for (int j = 0; j < NY; j++) for (int i = 0; i <= NX; i++) for (int m = 0; m < 2; m++) {
		float x = i / (float)NX, y = (j + m) / (float)NY, dx = (x - .5f) * 1.9f, dy = (y - .46f) * 1.75f, r = dx * dx + dy * dy, k = 1 - .30f * adoucir((r - .22f) / 1.25f) - .24f * adoucir((y - .62f) / .5f) * (.65f + .5f * fabsf(dx)); int g = (int)(255 * borner(k, 0, 1));
		*s++ = (SommetC){ABGR(255, g, (int)(g * .995f), g), (s16)(x * 480 + .5f), (s16)(y * 272 + .5f), 0, 0};
	}
	sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_DST_COLOR, GU_FIX, 0, 0);
	for (int j = 0; j < NY; j++) sceGuDrawArray(GU_TRIANGLE_STRIP, GU_COLOR_8888 | GU_VERTEX_16BIT | GU_TRANSFORM_2D, (NX + 1) * 2, 0, v + j * (NX + 1) * 2);
	sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0); sceGuDepthMask(0); sceGuEnable(GU_CULL_FACE);
}
