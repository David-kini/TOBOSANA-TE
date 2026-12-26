/* perso.c (PS2) : même interface que PSP/src/perso.c. Les bandes de triangles partent telles quelles au VU1 ; l'EE ne calcule que les os.
   Textures et animations sont rangées dans l'archive par empreinte (t_xxxxxxxx, c_xxxxxxxx) : chacune n'est en mémoire qu'une fois, avec un compteur. */
#include <kernel.h>
#include <malloc.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <pspgu.h>
#include <pspgum.h>
#include <pspkernel.h>
#include "perso.h"
#include "gu_base.h"
#include "gu_ps2.h"
#include "pak.h"
int perso_stat_tris, perso_stat_appels;
void perso_tex_oublier(void) {}

typedef struct { u32 h; int n; void *d; u32 taille; TexPerso t; } Ressource;
#define MAX_RES 160
static Ressource res[2][MAX_RES];   /* 0 textures, 1 animations */
int perso_octets;                   /* mémoire prise par les personnages */
static Ressource *res_prendre(int g, u32 h) {
	int l = -1; for (int i = 0; i < MAX_RES; i++) { if (res[g][i].n && res[g][i].h == h) { res[g][i].n++; return &res[g][i]; } if (!res[g][i].n && l < 0) l = i; }
	if (l < 0) return 0; Ressource *r = &res[g][l]; char nom[16]; sprintf(nom, "%c_%08x", g ? 'c' : 't', (unsigned)h); r->d = pak_charger(nom, &r->taille); if (!r->d) return 0;
	r->h = h; r->n = 1; perso_octets += r->taille;
	if (!g) { u32 *e = r->d; r->t.w = e[0]; r->t.niv = e[1]; r->t.clut = (u32 *)((u8 *)r->d + 64); u8 *p = (u8 *)r->d + 64 + 1024; for (int k = 0; k < r->t.niv; k++) { r->t.px[k] = p; p += (r->t.w >> k) * (r->t.w >> k); } SyncDCache(r->d, (u8 *)r->d + r->taille - 1); }
	return r;
}
static void res_rendre(int g, const void *cle) { for (int i = 0; i < MAX_RES; i++) if (res[g][i].n && (g ? (const void *)((u8 *)res[g][i].d + 16) : (const void *)&res[g][i].t) == cle) { if (!--res[g][i].n) { if (!g) ps2_ecrit(res[g][i].t.px[0], 1), ps2_ecrit(res[g][i].t.clut, 1024); free(res[g][i].d); perso_octets -= res[g][i].taille; } return; } }

typedef struct { char id[4]; u32 np, nos, ncl, ntex, m3; float ep, eu; u32 op, oc, taille, _r[5]; struct { u32 h, t; } tex[]; } Entete;
typedef struct { u8 os[8]; u8 nb_os, arme; s16 tex; u32 paq; u16 qwc, quatre; u32 tris; float dens; u32 _r; } PartieF;
typedef struct { char nom[16]; u16 h[4]; u32 emp, taille; } ClipF;
u8 *monde_reste(u32 *n); void monde_reste_pris(u32 n); int monde_dans_reserve(const void *p);   /* monde.c */
static int geometrie(Modele *m, const char *chemin, int clips) {
	char c[80]; strncpy(c, chemin, 79); c[79] = 0; char *q = strrchr(c, '.'); if (q) strcpy(q, ".mkp"); u32 taille, libre = 0; u8 *place = clips < 0 ? monde_reste(&libre) : 0;
	Entete *e = pak_charger_dans(c, place, libre, &taille); if (!e) return -1; if (place && (u8 *)e == place) monde_reste_pris(taille);
	if (memcmp(e->id, "MKP1", 4)) { free(e); return -2; }
	if (!m->paresseux) m->paresseux = strdup(chemin);
	SyncDCache(e, (u8 *)e + taille - 1); perso_octets += taille;
	m->blob = e; m->ep = e->ep; m->eu = e->eu; m->nb_os = e->nos; m->nb_tex = e->ntex; m->m3 = e->m3; m->nb_parties = e->np;
	m->tx = calloc(e->ntex + 1, sizeof *m->tx); for (u32 i = 0; i < e->ntex; i++) { Ressource *r = res_prendre(0, e->tex[i].h); m->tx[i] = r ? &r->t : 0; }
	if (!m->p) m->p = calloc(e->np, sizeof(PartiePeau));
	const PartieF *f = (const PartieF *)((u8 *)e + e->op);
	for (u32 i = 0; i < e->np; i++) { PartiePeau *p = &m->p[i]; memcpy(p->os, f[i].os, 8); p->nb_os = f[i].nb_os; p->arme = f[i].arme; p->tex = f[i].tex; p->paquet = (u8 *)e + f[i].paq; p->qwc = f[i].qwc; p->quatre = f[i].quatre; p->nb_tris = f[i].tris; p->densite = f[i].dens; }
	if (!clips) { if (clips == 0) m->nb_clips = e->ncl; return 0; }
	m->nb_clips = e->ncl; m->clips = calloc(e->ncl, sizeof(Clip)); const ClipF *k = (const ClipF *)((u8 *)e + e->oc);
	for (u32 i = 0; i < e->ncl; i++) { Clip *d = &m->clips[i]; memcpy(d->nom, k[i].nom, 16); d->nb = k[i].h[0]; d->ips = k[i].h[1]; d->boucle = k[i].h[2]; Ressource *r = res_prendre(1, k[i].emp); if (!r) return -3; d->er = ((float *)r->d)[0]; d->et = ((float *)r->d)[1]; d->m = (const s16 *)((u8 *)r->d + 16); }
	return 0;
}
int modele_charger(Modele *m, const char *chemin) { return geometrie(m, chemin, 1); }
static void rendre_geo(Modele *m) {
	gu_attendre(); for (int i = 0; i < m->nb_tex; i++) if (m->tx[i]) res_rendre(0, m->tx[i]); free(m->tx); m->tx = 0; m->nb_tex = 0;
	if (m->blob) { if (!monde_dans_reserve(m->blob)) { perso_octets -= malloc_usable_size(m->blob); free(m->blob); } m->blob = 0; } for (int i = 0; i < m->nb_parties && m->p; i++) m->p[i].qwc = 0;
}
void modele_vider(Modele *m) { if (m->blob) rendre_geo(m); }
void modele_endormir(Modele *m) { for (Modele *q = m; q; q = q == m ? m->loin : 0) if (q->blob && q->paresseux) { rendre_geo(q); q->dort = 1; } }
void modele_reveiller(Modele *m) { for (Modele *q = m; q; q = q == m ? m->loin : 0) if (q->dort) { q->dort = 0; geometrie(q, q->paresseux, -1); } }
static void clips_rendre(Modele *m) { for (int i = 0; i < m->nb_clips; i++) res_rendre(1, m->clips[i].m); free(m->clips); }

int modele_charger_loin(Modele *base, const char *chemin) {
	Modele *l = calloc(1, sizeof(Modele)); if (geometrie(l, chemin, 0)) { free(l); return -1; }
	if (l->nb_os != base->nb_os || l->nb_clips != base->nb_clips) { rendre_geo(l); free(l->p); free(l); return -1; }
	l->clips = base->clips; base->loin = l; return 0;
}
void modele_alleger(Modele *m) {
	const Modele *q = m->proche; if (!q || !q->moyen || !q->moyen->loin || q->nb_os != m->nb_os || q->nb_clips != m->nb_clips) return;
	for (int i = 0; i < m->nb_clips; i++) if (strncmp(m->clips[i].nom, q->clips[i].nom, 16)) return;
	clips_rendre(m); m->clips = q->clips; rendre_geo(m); free(m->p); m->p = 0; m->nb_parties = 0;
}
Modele *modele_charger_lod(const Modele *ref, const char *chemin) {
	Modele *l = calloc(1, sizeof(Modele)); if (geometrie(l, chemin, 0)) { free(l); return 0; }
	if (l->nb_os != ref->nb_os || l->nb_clips != ref->nb_clips) { rendre_geo(l); free(l->p); free(l); return 0; }
	l->clips = ref->clips; return l;
}
int modele_charger_tenue(Modele *m, const char *chemin, const Modele *clips, const Modele *const *autres, int n) {
	(void)autres; (void)n; if (geometrie(m, chemin, 0)) { memset(m, 0, sizeof *m); return -1; }
	m->clips = clips->clips; m->nb_clips = clips->nb_clips; if (m->nb_os != clips->nb_os) { m->nb_parties = 0; return -2; } return 0;
}
/* parcourt les lots d'un paquet : position des sommets et couleurs 5551 (peau : 5 ou 6 blocs par sommet) */
int modele_teindre(Modele *d, const Modele *o, u32 (*f)(u32, float, const void *), const void *u) {
	*d = *o; if (!o->nb_parties) return 1; if (!o->m3) return 0;
	PartiePeau *p = malloc(o->nb_parties * sizeof *p); if (!p) return 0; memcpy(p, o->p, o->nb_parties * sizeof *p); d->p = p;
	for (int i = 0; i < o->nb_parties; i++) {
		if (p[i].tex >= 0 || !p[i].qwc) continue; int oct = p[i].qwc * 16, change = 0; u8 *b = memalign(64, (oct + 63) & ~63); if (!b) return 0; memcpy(b, p[i].paquet, oct);
		u32 *w = (u32 *)b, *fin = (u32 *)(b + oct);
		while (w < fin) { if ((*w >> 24) != 0x01) { w++; continue; }   /* STCYCL : début d'un lot */
			w++; int n = *w >> 16 & 255; s16 *pos = (s16 *)(w + 1); w += 1 + n * 6 / 4; w += 1 + n; w += 1 + n; u16 *c = (u16 *)(w + 1); w += 1 + n / 2; w += 1 + n; if (p[i].quatre) w += 1 + n;
			for (int k = 0; k < n; k++) { u32 q = c[k], v = (q & 31) * 255 / 31 | (q >> 5 & 31) * 255 / 31 << 8 | (q >> 10 & 31) * 255 / 31 << 16, r = f(v, pos[k * 3 + 1] * o->ep, u); if (r != v) { change = 1; c[k] = (r & 255) >> 3 | (r >> 8 & 255) >> 3 << 5 | (r >> 16 & 255) >> 3 << 10 | 0x8000; } }
			w += 2; }
		if (!change) { free(b); continue; } SyncDCache(b, b + oct - 1); p[i].paquet = b; perso_octets += oct;
	}
	return 1;
}
int modele_clip(const Modele *m, const char *nom) { for (int i = 0; i < m->nb_clips; i++) if (!strncmp(m->clips[i].nom, nom, 15)) return i; return 0; }
float clip_duree(const Modele *m, int clip) { return (float)m->clips[clip].nb / m->clips[clip].ips; }

static int pose_simple; void modele_simple(int oui) { pose_simple = oui; }
static void pose_os(const Modele *m, int clip, float t, int j, float *out) {
	const Clip *c = &m->clips[clip]; float pos = t * c->ips, u; int f0, f1;
	if (!c->boucle && pos >= c->nb - 1) { f0 = f1 = c->nb - 1; u = 0; }
	else { if (pos < 0) pos = 0; f0 = (int)pos; u = pos - f0; f0 %= c->nb; f1 = (f0 + 1) % c->nb; if (!c->boucle && f1 < f0) f1 = f0; }
	if (pose_simple) { if (u >= 0.5f) f0 = f1; u = 0; }
	const s16 *a = c->m + (f0 * m->nb_os + j) * 12, *b = c->m + (f1 * m->nb_os + j) * 12; float ka = (1 - u) * c->er, kb = u * c->er, ta = (1 - u) * c->et, tb = u * c->et;
	for (int k = 0; k < 12; k += 4) { out[k] = a[k] * ka + b[k] * kb; out[k + 1] = a[k + 1] * ka + b[k + 1] * kb; out[k + 2] = a[k + 2] * ka + b[k + 2] * kb; out[k + 3] = a[k + 3] * ta + b[k + 3] * tb; }
}
#include "pose_commune.h"
#define OS_MAX 96
static float os_fait[OS_MAX][12]; static u8 os_ok[OS_MAX];
void modele_dessiner_melange(const Modele *m, int ca, float ta, int cb, float tb, float k) {
	if (m->dort) modele_reveiller((Modele *)m);
	memset(os_ok, 0, m->nb_os); float P[2][3], A[12]; int acc = acc_k > 0.01f && m->nb_os >= 54; if (acc) acc_preparer(m, ca, ta, cb, tb, k);
	for (int c = 0; c < nb_coupes; c++) { os_melange(m, ca, ta, cb, tb, k, coupes[c].os, A); os_point(A, coupes[c].p, P[c]); }   /* point de coupe dans la pose en cours */
	int tex_av = -2;
	for (int i = 0; i < m->nb_parties; i++) {
		const PartiePeau *p = &m->p[i]; if ((p->arme && p->arme != m->arme) || !p->qwc) continue; static float L[8][12]; int vu = !nb_coupes;
		for (int j = 0; j < p->nb_os; j++) {
			int o = p->os[j], c = 0; while (c < nb_coupes && !(coupes[c].caches >> o & 1)) c++;
			if (c < nb_coupes) { memset(L[j], 0, 48); L[j][3] = P[c][0]; L[j][7] = P[c][1]; L[j][11] = P[c][2]; continue; }
			vu = 1; if (!os_ok[o]) { os_melange(m, ca, ta, cb, tb, k, o, os_fait[o]); if (acc) acc_os(o, os_fait[o]); os_ok[o] = 1; }
			memcpy(L[j], os_fait[o], 48);
		}
		if (!vu) continue;
		perso_stat_tris += p->nb_tris; perso_stat_appels++; const TexPerso *t = p->tex >= 0 && p->tex < m->nb_tex ? m->tx[p->tex] : 0;
		if (p->tex != tex_av) { tex_av = p->tex; if (t) {
			sceGuEnable(GU_TEXTURE_2D); sceGuClutLoad(32, t->clut); sceGuTexMode(GU_PSM_T8, t->niv - 1, 0, 1); for (int l = 0; l < t->niv; l++) sceGuTexImage(l, t->w >> l, t->w >> l, t->w >> l, t->px[l]);
			sceGuTexFunc(GU_TFX_MODULATE, GU_TCC_RGB); sceGuTexFilter(GU_LINEAR_MIPMAP_LINEAR, GU_LINEAR); sceGuTexLevelMode(GU_TEXTURE_AUTO, 0.0f); sceGuTexWrap(GU_REPEAT, GU_REPEAT); sceGuTexScale(1, 1); sceGuTexOffset(0, 0);
		} else sceGuDisable(GU_TEXTURE_2D); }
		gu_peau(p->quatre ? PROG_PEAU4 : PROG_PEAU2, p->paquet, p->qwc, p->nb_os, (const float (*)[12])L, m->ep, m->eu, p->densite);
	}
	sceGuDisable(GU_TEXTURE_2D);
}
void modele_dessiner(const Modele *m, int clip, float t) { modele_dessiner_melange(m, clip, t, clip, t, 0); }
