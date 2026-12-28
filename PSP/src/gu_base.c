#include <pspkernel.h>
#include <pspdisplay.h>
#include <pspgu.h>
#include <pspgum.h>
#include <pspge.h>
#include "gu_base.h"
#include "graphismes.h"

unsigned int __attribute__((aligned(16))) gu_liste[262144];

unsigned int gu_tampon;   /* adresse, en mémoire vidéo, de l'image en cours de dessin (la lueur du soir de la prairie la relit) */
static unsigned int vram_ptr = 0;
static void *vram_alloc(unsigned int taille) { void *r = (void *)vram_ptr; vram_ptr += taille; return r; }
/* reste de la VRAM (2 Mo) après les images : textures. Renvoie une adresse absolue (NULL si plus de place). */
void *gu_vram_texture(unsigned int taille) {
	taille = (taille + 15) & ~15u;
	if (vram_ptr + taille > 0x200000) return 0;
	void *r = (void *)((unsigned int)sceGeEdramGetAddr() + vram_ptr); vram_ptr += taille; return r;
}
unsigned int gu_vram_libre(void) { return 0x200000 - vram_ptr; }
static unsigned int vram_base = 0;
/* libère toutes les textures en VRAM (changement de carte) : ne garde que les images */
void gu_vram_reset(void) { vram_ptr = vram_base; }
/* swizzle des textures 8 bits : blocs de 16 octets x 8 lignes, ce que la GU lit le plus vite */
void gu_swizzle8(unsigned char *out, const unsigned char *in, unsigned int largeur, unsigned int hauteur) {
	unsigned int bw = largeur / 16, bh = hauteur / 8, pas = (largeur - 16) / 4;
	unsigned int *dst = (unsigned int *)out;
	for (unsigned int by = 0; by < bh; by++) {
		const unsigned char *ys = in + by * largeur * 8;
		for (unsigned int bx = 0; bx < bw; bx++) {
			const unsigned int *src = (const unsigned int *)(ys + bx * 16);
			for (int j = 0; j < 8; j++) { *dst++ = *src++; *dst++ = *src++; *dst++ = *src++; *dst++ = *src++; src += pas; }
		}
	}
}

void gu_demarrer(void) {
	/* image 32 bits (8888) : plus de dégradés en escalier (ciel, brouillard, ombres). 2 x 557 Ko + profondeur 278 Ko < 2 Mo de VRAM */
	void *fb0 = vram_alloc(BUF_WIDTH * SCR_HEIGHT * 4);
	void *fb1 = vram_alloc(BUF_WIDTH * SCR_HEIGHT * 4);
	void *zb = vram_alloc(BUF_WIDTH * SCR_HEIGHT * 2);
	vram_base = vram_ptr;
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

#ifdef TEST_VILLE
#include <psprtc.h>
unsigned long long gu_t_cpu, gu_t_image;
#endif
void gu_fin_image(void) {
#ifdef TEST_VILLE   /* mesure des essais : heure de fin du processeur, puis du dessin */
	sceGuFinish(); sceRtcGetCurrentTick(&gu_t_cpu); sceGuSync(0, 0); sceRtcGetCurrentTick(&gu_t_image);
#else
	sceGuFinish();
	sceGuSync(0, 0);
#endif
	sceDisplayWaitVblankStart();
#ifndef PORTABLE   /* graphismes faibles : 30 images par seconde, régulières (une image déjà longue n'attend pas une fois de plus) */
	{ static unsigned avant; while (gfx->images > 1 && sceDisplayGetVcount() - avant < (unsigned)gfx->images) sceDisplayWaitVblankStart(); avant = sceDisplayGetVcount(); }
#endif
#ifdef PORTABLE
	sceGuSwapBuffers();
#else
	gu_tampon = (unsigned)sceGuSwapBuffers() & 0x1fffff;
#endif
}
