/* son.c (PS2) : même interface que PSP/src/son.c. Les bruitages sont en ADPCM dans la mémoire du SPU2 (data/sons.adp, outils/convertir_sons.cpp) ;
   la musique (brut s16 mono 22 050 Hz, non compressée dans l'archive) est lue et envoyée par un fil à part : un chargement ne la coupe pas. */
#include <kernel.h>
#include <malloc.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <audsrv.h>
#include <delaythread.h>
#include <pspkernel.h>
#include "son.h"
#include "pak.h"
#define NB_VOIX 24
typedef struct { audsrv_adpcm_t a; float duree; int la; } Son;
typedef struct { int s, vol, pan, boucle; u64 fin; } Voix;   /* s : son en cours, -1 si libre ; fin en microsecondes */
static Son sons[NB_SONS]; static Voix voix[NB_VOIX]; static int pret;
static float vol_general = 1, vol_voix = 1, vol_musique = 0.6f, vol_effets = 1;

/* ---- musique */
#define MORCEAU 2048            /* octets envoyés d'un coup : 46 ms */
#define LECTURE 32768
static volatile int m_demande, m_pause; static char m_nom[2][64];
static u8 *m_tampon; static u8 pile_m[8192] __attribute__((aligned(16)));
static void fil_musique(void *u) {
	(void)u; int vu = 0, pos[2] = {-1, -1}, piste = 0, base = 0, n = 0, p = 0; unsigned int t[2] = {0, 0}; float fondu = 1; static s16 sortie[MORCEAU / 2] __attribute__((aligned(64)));
	for (;;) {
		if (vu != m_demande) { vu = m_demande; for (int i = 0; i < 2; i++) pos[i] = m_nom[i][0] ? pak_flux(m_nom[i], &t[i]) : -1; piste = pos[0] < 0 && pos[1] >= 0; base = n = p = 0; }
		if (pos[piste] < 0 || (m_pause && fondu <= 0)) { DelayThread(20000); continue; }
		if (p >= n) {   /* la suite, par morceaux de 32 Ko */
			if (base >= (int)t[piste]) { base = 0; if (pos[piste ^ 1] >= 0) piste ^= 1; }
			pak_lire_flux(pos[piste] + base, m_tampon, LECTURE); n = t[piste] - base < LECTURE ? t[piste] - base : LECTURE; base += LECTURE; p = 0; if (vu != m_demande) continue;
		}
		int q = n - p < MORCEAU ? (n - p) & ~1 : MORCEAU; if (q <= 0) { p = n; continue; } float g = 0.7f * vol_general * vol_musique, but = m_pause ? 0 : 1; const s16 *e = (const s16 *)(m_tampon + p);
		for (int i = 0; i < q / 2; i++) { if (fondu < but) fondu += 1 / 4410.0f; else if (fondu > but) fondu -= 1 / 4410.0f; sortie[i] = (s16)(e[i] * g * fondu); }
		if (fondu < 0) fondu = 0; if (fondu > 1) fondu = 1; p += q;
		while (audsrv_available() < q + 64) DelayThread(12000);
		audsrv_play_audio((char *)sortie, q);
	}
}
int son_init(const char *chemin) {
	(void)chemin; for (int i = 0; i < NB_VOIX; i++) voix[i].s = -1;
	if (audsrv_init()) { printf("son : pas d'audsrv\n"); return -1; }
	struct audsrv_fmt_t f = {.freq = 22050, .bits = 16, .channels = 1}; audsrv_set_format(&f); audsrv_set_volume(100); audsrv_adpcm_init();
	/* un son à la fois : la mémoire principale n'en garde rien */
	unsigned int t; int f0 = pak_flux("data/sons.adp", &t); static u32 h[1024] __attribute__((aligned(64))); if (f0 >= 0) {
		pak_lire_flux(f0, h, 4096); int nb = h[1]; for (int i = 0; i < nb && i < NB_SONS; i++) {
			u32 deb = h[2 + i * 2], n = h[3 + i * 2]; if (n <= 16) continue; u32 a = deb & ~2047, q = (deb - a + n + 2047) & ~2047; u8 *d = memalign(64, q); if (!d) continue; pak_lire_flux(f0 + a, d, q);
			if (audsrv_load_adpcm(&sons[i].a, d + deb - a, n)) printf("son %d refuse (%u)\n", i, (unsigned)n); else { sons[i].la = 1; sons[i].duree = (n - 16) / 16 * 28 / 44100.0f; } free(d); }
	}
	m_tampon = memalign(64, LECTURE); extern void *_gp; ee_thread_t th = {.func = fil_musique, .stack = pile_m, .stack_size = sizeof pile_m, .gp_reg = &_gp, .initial_priority = 20}; int id = CreateThread(&th); if (id >= 0) StartThread(id, 0);
	pret = 1; return 0;
}
void son_volume(int canal, float v) { if (v < 0) v = 0; if (v > 1) v = 1; if (canal == 1) vol_voix = v; else if (canal == 2) vol_musique = v; else if (canal == 3) vol_effets = v; else vol_general = v; }
void son_musique2(const char *a, const char *b) { m_nom[0][0] = m_nom[1][0] = 0; if (a) strncpy(m_nom[0], a, 63); if (b) strncpy(m_nom[1], b, 63); m_demande++; }
void son_musique(const char *chemin) { son_musique2(chemin, 0); }
void son_musique_pause(int oui) { m_pause = oui; }
void son_musique_maj(void) {}

/* ---- bruitages */
static void regler(int k, float v, float pan) {
	if (v > 1) v = 1; if (pan < -1) pan = -1; if (pan > 1) pan = 1; int a = (int)(v * 100 + 0.5f), b = (int)(pan * 70);
	if (a == voix[k].vol && abs(b - voix[k].pan) < 4) return; voix[k].vol = a; voix[k].pan = b; audsrv_adpcm_set_volume_and_pan(k, a, b);
}
static int libre(int k, u64 t) { return voix[k].s < 0 || (!voix[k].boucle && voix[k].fin < t); }
static void lancer(int s, float vol, float pan, int boucle) {
	if (!pret || s < 0 || s >= NB_SONS || !sons[s].la) return;
	vol *= vol_general; if ((s >= VOIX_M23_ALERTE && s <= VOIX_VICTOIRE) || (s >= VOIX_PTIR0 && s <= VOIX_VICTOIRE2)) vol *= vol_voix; else vol *= vol_effets;
	if (vol <= 0.01f) return;
	u64 t = sceKernelGetSystemTimeWide(); int k, choix = -1; u64 m = ~0ull;
	for (k = 0; k < NB_VOIX; k++) { if (libre(k, t)) { choix = k; break; } if (!voix[k].boucle && voix[k].fin < m) { m = voix[k].fin; choix = k; } }
	if (choix < 0) return; voix[choix].vol = -1; regler(choix, vol, pan);
	voix[choix].s = s; voix[choix].boucle = boucle; voix[choix].fin = t + (u64)(sons[s].duree * 1e6f); audsrv_ch_play_adpcm(choix, &sons[s].a);
}
void son_jouer(int s, float vol, float pan) { lancer(s, vol, pan, 0); }
void son_boucle(int s, float vol) { lancer(s, vol, 0, 1); }
static void taire(int k) { voix[k].vol = 0; audsrv_adpcm_set_volume_and_pan(k, 0, 0); voix[k].s = -1; }
void son_moteur(int s, float vol, float pan) {
	if (!pret) return; int k; for (k = 0; k < NB_VOIX; k++) if (voix[k].s == s && voix[k].boucle) break;
	float v = vol * vol_general * vol_effets; if (v < 0.015f) { if (k < NB_VOIX) taire(k); return; }
	if (k == NB_VOIX) { lancer(s, vol, pan, 1); return; } regler(k, v, pan);
}
void son_arreter(int s) { u64 t = sceKernelGetSystemTimeWide(); for (int k = 0; k < NB_VOIX; k++) if (voix[k].s == s && !libre(k, t)) taire(k); }
int son_existe(int s) { return s >= 0 && s < NB_SONS && sons[s].la; }
/* le jeu n'a pas de voix enregistrées pour ses cinématiques : sous-titres seulement */
float son_voix_fichier(const char *c) { (void)c; return 0; }
void son_voix_maj(void) {}
void son_voix_stop(void) {}
int son_voix_en_cours(void) { return 0; }
