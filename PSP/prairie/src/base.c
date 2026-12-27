#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <malloc.h>
#include <pspkernel.h>
#include <pspdisplay.h>
#include "prairie.h"

const V3 SOLEIL = {-0.9674f, 0.1478f, -0.2056f};   /* ouest, un peu au nord, 8,5 degrés au-dessus de l'horizon (outils/carte.py) */
Camera cam;
int stat_tris, stat_appels;
unsigned image_tampon;

/* comme gu_debut_image / gu_fin_image du jeu, en gardant l'adresse de l'image dessinée (la lueur du soir la relit) */
void image_debut(u32 couleur) { gu_debut_image(couleur); }
void image_fin(void) { sceGuFinish(); sceGuSync(0, 0); sceDisplayWaitVblankStart(); image_tampon = (unsigned)sceGuSwapBuffers() & 0x1fffff; }

int tex_lire(FILE *f, Tex *t, int vram) {
	u16 e[8]; memset(t, 0, sizeof *t);
	if (fread(e, 2, 8, f) != 8) return -1;
	t->l = e[0]; t->h = e[1]; t->niv = e[2]; t->fmt = e[3];
	if (t->niv < 1 || t->niv > 8 || t->l > 512 || t->h > 512) return -2;
	if (t->fmt == 0) { t->clut = memalign(16, 1024); if (!t->clut || fread(t->clut, 1, 1024, f) != 1024) return -3; }
	for (int i = 0; i < t->niv; i++) {
		int h = t->h >> i; if (h < 8) h = 8;
		int o = (t->l >> i) * h * (t->fmt ? 4 : 1);
		if (vram) t->px[i] = gu_vram_texture(o);
		if (t->px[i]) t->vram = 1; else t->px[i] = memalign(16, o);
		if (!t->px[i] || (int)fread(t->px[i], 1, o, f) != o) return -4;
	}
	return 0;
}

void tex_mettre(const Tex *t, int fonction, int bu, int bv, float biais) {
	sceGuEnable(GU_TEXTURE_2D);
	if (t->fmt == 0) { sceGuClutMode(GU_PSM_8888, 0, 0xff, 0); sceGuClutLoad(256 / 8, t->clut); }
	sceGuTexMode(t->fmt ? GU_PSM_8888 : GU_PSM_T8, t->niv - 1, 0, 1);
	for (int i = 0; i < t->niv; i++) { int h = t->h >> i; sceGuTexImage(i, t->l >> i, h < 1 ? 1 : h, t->l >> i, t->px[i]); }
	sceGuTexFunc(fonction, GU_TCC_RGBA);
	sceGuTexFilter(t->niv > 1 ? GU_LINEAR_MIPMAP_LINEAR : GU_LINEAR, GU_LINEAR);
	sceGuTexLevelMode(GU_TEXTURE_AUTO, biais);
	sceGuTexWrap(bu, bv); sceGuTexScale(1, 1); sceGuTexOffset(0, 0);
	sceGuTexFlush();
}

void cam_regler(V3 p, float cap, float tang, float fov) {
	float ct = cosf(tang), st = sinf(tang), sc = sinf(cap), cc = cosf(cap);
	cam.pos = p; cam.cap = cap; cam.tang = tang; cam.fov = fov;
	cam.av = (V3){sc * ct, st, cc * ct};
	cam.dr = (V3){-cc, 0, sc};                                    /* avant x haut */
	cam.ht = (V3){-sc * st, ct, -cc * st};
	cam.tv = tanf(fov * PI / 360); cam.th = cam.tv * SCR_WIDTH / SCR_HEIGHT;
}
void cam_matrices(void) {
	sceGumMatrixMode(GU_PROJECTION); sceGumLoadIdentity(); sceGumPerspective(cam.fov, (float)SCR_WIDTH / SCR_HEIGHT, PLAN_PRES, PLAN_LOIN);
	ScePspFVector3 o = {cam.pos.x, cam.pos.y, cam.pos.z}, c = {cam.pos.x + cam.av.x, cam.pos.y + cam.av.y, cam.pos.z + cam.av.z}, h = {0, 1, 0};
	sceGumMatrixMode(GU_VIEW); sceGumLoadIdentity(); sceGumLookAt(&o, &c, &h);
	sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity();
}
int cam_voit(float x, float y, float z, float r) {
	x -= cam.pos.x; y -= cam.pos.y; z -= cam.pos.z;
	float d = x * cam.av.x + y * cam.av.y + z * cam.av.z;
	if (d < -r || d > PLAN_LOIN + r) return 0;
	float a = fabsf(x * cam.dr.x + y * cam.dr.y + z * cam.dr.z), b = fabsf(x * cam.ht.x + y * cam.ht.y + z * cam.ht.z);
	return a <= d * cam.th + r * sqrtf(1 + cam.th * cam.th) && b <= d * cam.tv + r * sqrtf(1 + cam.tv * cam.tv);
}
static u32 graine = 12345;
float alea(void) { graine = graine * 1664525u + 1013904223u; return (graine >> 8) * (1.0f / 16777216.0f); }
float borner(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
float adoucir(float x) { x = borner(x, 0, 1); return x * x * (3 - 2 * x); }
float vers_angle(float a, float but, float pas) {
	float d = fmodf(but - a, 2 * PI); if (d > PI) d -= 2 * PI; if (d < -PI) d += 2 * PI;
	return a + borner(d, -pas, pas);
}
u32 meler(u32 a, u32 b, float k) {
	int q = (int)(borner(k, 0, 1) * 256); u32 o = 0;
	for (int i = 0; i < 32; i += 8) { int x = a >> i & 255, y = b >> i & 255; o |= (u32)(x + (((y - x) * q) >> 8)) << i; }
	return o;
}
void dessin(int prim, int type, int nb, const void *index, const void *sommets) {
	stat_appels++; stat_tris += prim == GU_TRIANGLES ? nb / 3 : prim == GU_TRIANGLE_STRIP ? nb - 2 : nb;
	sceGumDrawArray(prim, type, nb, index, sommets);
}
