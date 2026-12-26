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
/* v1.3 : musique en flux depuis le Memory Stick (brut s16 mono 22050 Hz), anneau de 32768 échantillons rempli par la boucle principale (son_musique_maj) */
#define ANNEAU 32768
static short anneau[ANNEAU]; static volatile unsigned m_ecrit, m_pos; static volatile int m_actif; static volatile int m_gain;   /* m_pos : échantillons de sortie lus (44,1 kHz) ; m_ecrit : échantillons source écrits */
static volatile int m_pause; static int m_fondu = 8192;   /* pause en fondu (0,2 s) : la musique reprend où elle s'était arrêtée */
void son_musique_pause(int oui) { m_pause = oui; }
static FILE *m_fichier; static char m_chem[2][64]; static int m_idx;   /* playlist : piste 0 puis piste 1 (facultative), en boucle */
/* v1.4 : 2e flux pour les voix enregistrées des cinématiques (data/voix/<langue>/NNN.raw, même format), joué une fois */
#define ANNEAU_V 16384
static short anneau_v[ANNEAU_V]; static volatile unsigned v_ecrit, v_pos; static volatile int v_actif, v_gain; static FILE *v_fichier;

static volatile int p_but; static int p_vol, p_a, p_b; static unsigned p_g = 1;   /* pluie : bruit blanc adouci */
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
		if (v_actif && (v_pos >> 1) < v_ecrit) { int e = (anneau_v[(v_pos >> 1) & (ANNEAU_V - 1)] * v_gain) >> 8; g += e; d += e; v_pos++; }
		if (m_actif && m_fondu && (m_pos >> 1) < m_ecrit) { int e = (((anneau[(m_pos >> 1) & (ANNEAU - 1)] * m_gain) >> 8) * (m_fondu >> 5)) >> 8; g += e; d += e; m_pos++; }
		if (m_pause ? m_fondu > 0 : m_fondu < 8192) m_fondu += m_pause ? -1 : 1;
		if (p_but | p_vol) { p_g = p_g * 1664525u + 1013904223u; p_a += ((int)(p_g >> 17) - 16384 - p_a) >> 1; p_b += (p_a - p_b) >> 5; int e = ((p_a - p_b) * (p_vol >> 6)) >> 9; g += e; d += e; if (p_vol != p_but) p_vol += p_vol < p_but ? 1 : -1; }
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

void son_pluie(float v);
static float vol_general = 1, vol_voix = 1, vol_musique = 0.6f, vol_effets = 1;   /* v1.2 : réglages du menu Options */
static void maj_gain_musique(void) { m_gain = (int)(256 * 0.7f * vol_general * vol_musique); v_gain = (int)(256 * 1.0f * vol_general * vol_voix); }
/* canal : 0 général, 1 voix, 2 musique, 3 effets (tirs, pas, impacts) */
void son_volume(int canal, float v) {
	if (v < 0) v = 0; if (v > 1) v = 1;
	if (canal == 1) vol_voix = v; else if (canal == 2) vol_musique = v; else if (canal == 3) vol_effets = v; else vol_general = v;
	maj_gain_musique();
}
void son_musique2(const char *a, const char *b) {   /* a, puis b, puis a... (b peut être 0) */
	m_actif = 0;
	if (m_fichier) { fclose(m_fichier); m_fichier = 0; }
	m_ecrit = 0; m_pos = 0; m_chem[0][0] = m_chem[1][0] = 0; m_idx = 0;
	if (!a) return;
	strncpy(m_chem[0], a, 63); if (b) strncpy(m_chem[1], b, 63);
	m_fichier = fopen(m_chem[0], "rb"); if (!m_fichier) return;
	maj_gain_musique(); son_musique_maj(); m_actif = 1;
}
void son_musique(const char *chemin) { son_musique2(chemin, 0); }
void son_musique_maj(void) {   /* à appeler à chaque image : garde l'anneau plein, reboucle en fin de fichier */
	if (!m_fichier) return;
	unsigned lu_par_sortie = m_pos >> 1;
	for (int essai = 0; essai < 4; essai++) {
		unsigned libre = ANNEAU - (m_ecrit - lu_par_sortie);
		if (libre < 2048) return;
		unsigned n = libre > 4096 ? 4096 : libre;
		unsigned i0 = m_ecrit & (ANNEAU - 1); if (i0 + n > ANNEAU) n = ANNEAU - i0;
		size_t r = fread(&anneau[i0], 2, n, m_fichier);
		m_ecrit += r;
		if (r < n) {
			if (m_chem[1][0]) { fclose(m_fichier); m_idx ^= 1; m_fichier = fopen(m_chem[m_idx], "rb"); if (!m_fichier) { m_idx ^= 1; m_fichier = fopen(m_chem[m_idx], "rb"); if (!m_fichier) return; } }
			else fseek(m_fichier, 0, SEEK_SET);
		}
	}
}
static void lancer(int s, float vol, float pan, int boucle) {
	if (s < 0 || s >= NB_SONS || !sons[s].n) return;
	vol *= vol_general; if ((s >= VOIX_M23_ALERTE && s <= VOIX_VICTOIRE) || (s >= VOIX_PTIR0 && s <= VOIX_VICTOIRE2)) vol *= vol_voix; else vol *= vol_effets;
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
void son_moteur(int s, float vol, float pan) {
	int k; for (k = 0; k < NB_VOIX; k++) if (voix[k].s == &sons[s] && voix[k].boucle) break;
	float v = vol * vol_general * vol_effets; if (v > 1) v = 1; if (pan < -1) pan = -1; if (pan > 1) pan = 1;
	if (v < 0.015f) { if (k < NB_VOIX) voix[k].s = 0; return; }
	if (k == NB_VOIX) { lancer(s, vol, pan, 1); return; }
	voix[k].gv = (int)(256 * v * (pan > 0 ? 1 - pan * 0.7f : 1)); voix[k].dv = (int)(256 * v * (pan < 0 ? 1 + pan * 0.7f : 1));
}
void son_arreter(int s) {
	if (s < 0 || s >= NB_SONS) return;
	for (int k = 0; k < NB_VOIX; k++) if (voix[k].s == &sons[s]) voix[k].s = 0;
}
void son_pluie(float v) { v *= vol_general * vol_effets; p_but = v <= 0 ? 0 : (int)(v * 16384); }
int son_existe(int s) { return s >= 0 && s < NB_SONS && sons[s].n > 0; }

/* v1.4 : voix des cinématiques en flux ; renvoie sa durée (s), 0 si le fichier n'existe pas */
void son_voix_stop(void) { v_actif = 0; if (v_fichier) { fclose(v_fichier); v_fichier = 0; } v_ecrit = 0; v_pos = 0; }
float son_voix_fichier(const char *chemin) {
	son_voix_stop();
	FILE *f = fopen(chemin, "rb"); if (!f) return 0;
	fseek(f, 0, SEEK_END); long n = ftell(f); fseek(f, 0, SEEK_SET);
	if (n < 2205) { fclose(f); return 0; }
	v_fichier = f; maj_gain_musique(); son_voix_maj(); v_actif = 1;
	return n / 2 / 22050.0f;
}
void son_voix_maj(void) {
	if (!v_fichier) return;
	unsigned lu = v_pos >> 1;
	for (int essai = 0; essai < 4; essai++) {
		unsigned libre = ANNEAU_V - (v_ecrit - lu);
		if (libre < 2048) return;
		unsigned n = libre > 4096 ? 4096 : libre;
		unsigned i0 = v_ecrit & (ANNEAU_V - 1); if (i0 + n > ANNEAU_V) n = ANNEAU_V - i0;
		size_t r = fread(&anneau_v[i0], 2, n, v_fichier);
		v_ecrit += r;
		if (r < n) { fclose(v_fichier); v_fichier = 0; return; }   /* fin : l'anneau se vide puis le flux se tait */
	}
}
int son_voix_en_cours(void) { return v_actif && ((v_pos >> 1) < v_ecrit || v_fichier); }
