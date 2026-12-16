#include <pspkernel.h>
#include <pspdisplay.h>
#include <pspgu.h>
#include <pspgum.h>
#include "gu_base.h"

unsigned int __attribute__((aligned(16))) gu_liste[262144];

static unsigned int vram_ptr = 0;
static void *vram_alloc(unsigned int taille) { void *r = (void *)vram_ptr; vram_ptr += taille; return r; }

void gu_demarrer(void) {
	/* image 32 bits (8888) : plus de dégradés en escalier (ciel, brouillard, ombres). 2 x 557 Ko + profondeur 278 Ko < 2 Mo de VRAM */
	void *fb0 = vram_alloc(BUF_WIDTH * SCR_HEIGHT * 4);
	void *fb1 = vram_alloc(BUF_WIDTH * SCR_HEIGHT * 4);
	void *zb = vram_alloc(BUF_WIDTH * SCR_HEIGHT * 2);
	sceGuInit();
	sceGuStart(GU_DIRECT, gu_liste);
	sceGuDrawBuffer(GU_PSM_8888, fb0, BUF_WIDTH);
	sceGuDispBuffer(SCR_WIDTH, SCR_HEIGHT, fb1, BUF_WIDTH);
	sceGuDepthBuffer(zb, BUF_WIDTH);
	sceGuOffset(2048 - (SCR_WIDTH / 2), 2048 - (SCR_HEIGHT / 2));
	sceGuViewport(2048, 2048, SCR_WIDTH, SCR_HEIGHT);
	sceGuDepthRange(65535, 0);
	sceGuScissor(0, 0, SCR_WIDTH, SCR_HEIGHT);
	sceGuEnable(GU_SCISSOR_TEST);
	sceGuDepthFunc(GU_GEQUAL);
	sceGuEnable(GU_DEPTH_TEST);
	sceGuFrontFace(GU_CCW);
	sceGuShadeModel(GU_SMOOTH);
	sceGuEnable(GU_CULL_FACE);
	sceGuEnable(GU_CLIP_PLANES);
	sceGuDisable(GU_DITHER);
	sceGuFinish();
	sceGuSync(0, 0);
	sceDisplayWaitVblankStart();
	sceGuDisplay(GU_TRUE);
}

void gu_debut_image(unsigned int ciel) {
	sceGuStart(GU_DIRECT, gu_liste);
	sceGuClearColor(ciel);
	sceGuClearDepth(0);
	sceGuClear(GU_COLOR_BUFFER_BIT | GU_DEPTH_BUFFER_BIT);
}

void gu_fin_image(void) {
	sceGuFinish();
	sceGuSync(0, 0);
	sceDisplayWaitVblankStart();
	sceGuSwapBuffers();
}
