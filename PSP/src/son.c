#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <pspaudiolib.h>
#include "son.h"

typedef struct { short *e; int n; } Son;
typedef struct { const Son *s; int pos; int gv, dv; int boucle; } Voix;
static Son sons[NB_SONS];
#define NB_VOIX 12
static volatile Voix voix[NB_VOIX];

static void melanger(void *tampon, unsigned int n, void *u) {
	short *o = tampon;
	for (unsigned int i = 0; i < n; i++) {
		int g = 0, d = 0;
		for (int k = 0; k < NB_VOIX; k++) {
			volatile Voix *v = &voix[k];
			if (!v->s) continue;
			int e = v->s->e[v->pos];
			g += (e * v->gv) >> 8; d += (e * v->dv) >> 8;
			if (++v->pos >= v->s->n) { if (v->boucle) v->pos = 0; else v->s = 0; }
		}
		if (g > 32767) g = 32767; if (g < -32768) g = -32768; if (d > 32767) d = 32767; if (d < -32768) d = -32768;
		o[2 * i] = g; o[2 * i + 1] = d;
	}
}

int son_init(const char *chemin) {
	FILE *f = fopen(chemin, "rb");
	if (!f) return -1;
	char tag[4]; unsigned int nb; fread(tag, 1, 4, f); fread(&nb, 4, 1, f);
	for (unsigned int i = 0; i < nb && i < NB_SONS; i++) {
		unsigned int n; fread(&n, 4, 1, f);
		sons[i].e = malloc(2 * n); sons[i].n = n; fread(sons[i].e, 2, n, f);
	}
	fclose(f);
	pspAudioInit();
	pspAudioSetChannelCallback(0, melanger, 0);
	return 0;
}

static float vol_general = 1, vol_voix = 1;   /* v1.2 : réglages du menu Options */
void son_volume(int voix_seulement, float v) { if (v < 0) v = 0; if (v > 1) v = 1; if (voix_seulement) vol_voix = v; else vol_general = v; }
static void lancer(int s, float vol, float pan, int boucle) {
	if (s < 0 || s >= NB_SONS || !sons[s].n) return;
	vol *= vol_general; if ((s >= VOIX_M23_ALERTE && s <= VOIX_VICTOIRE) || s >= VOIX_PTIR0) vol *= vol_voix;
	if (vol <= 0.01f) return;
	int k, libre = -1, plus_vieux = 0, pos_max = -1;
	for (k = 0; k < NB_VOIX; k++) {
		if (!voix[k].s) { libre = k; break; }
		if (!voix[k].boucle && voix[k].pos > pos_max) { pos_max = voix[k].pos; plus_vieux = k; }
	}
	if (libre < 0) libre = plus_vieux;
	if (pan < -1) pan = -1; if (pan > 1) pan = 1; if (vol > 1) vol = 1;
	voix[libre].s = 0;
	voix[libre].pos = 0; voix[libre].boucle = boucle;
	voix[libre].gv = (int)(256 * vol * (pan > 0 ? 1 - pan * 0.7f : 1));
	voix[libre].dv = (int)(256 * vol * (pan < 0 ? 1 + pan * 0.7f : 1));
	voix[libre].s = &sons[s];
}
void son_jouer(int s, float vol, float pan) { lancer(s, vol, pan, 0); }
void son_boucle(int s, float vol) { lancer(s, vol, 0, 1); }
void son_arreter(int s) {
	if (s < 0 || s >= NB_SONS) return;
	for (int k = 0; k < NB_VOIX; k++) if (voix[k].s == &sons[s]) voix[k].s = 0;
}
int son_existe(int s) { return s >= 0 && s < NB_SONS && sons[s].n > 0; }
