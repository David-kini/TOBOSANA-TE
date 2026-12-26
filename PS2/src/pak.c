/* pak.c : lecture de MAKILA.PAK. Disque : secteurs lus par le lecteur (libcdvd), ce qu'Open PS2 Loader remplace par la clé USB. Clé ou ordinateur : fichier ordinaire. */
#include <kernel.h>
#include <malloc.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <libcdvd.h>
#include <delaythread.h>
#include <zlib.h>
#include <pspkernel.h>
#include "pak.h"
#define SECT 2048
#define BLOC 48                 /* secteurs lus d'un coup : 96 Ko */
typedef struct { u32 cle, sect, comp, taille; } Entree;   /* comp = 0 : pas compressé */
extern int initVersionCdvdfsv;   /* libcdvd : son essai de version bloque dans les émulateurs sans BIOS ; inutile ici, tous les tampons sont alignés sur 64 octets */
static Entree *table; static int nb; static int disque, fichier = -1; static u32 lsn; static int verrou;
float pak_avance; void (*pak_battement)(void); int pak_erreurs;

static void demander(u32 s, int n, void *d) {
	if (!disque) { lseek(fichier, (s32)(s * SECT), SEEK_SET); int r = read(fichier, d, n * SECT); if (r <= 0) pak_erreurs++; return; }
	sceCdRMode m = {.trycount = 32, .spindlctrl = SCECdSpinNom, .datapattern = SCECdSecS2048};
	SyncDCache(d, (u8 *)d + n * SECT - 1); while (!sceCdRead(lsn + s, n, d, &m)) { sceCdSync(0); DelayThread(2000); }
}
static void finir(u32 s, int n, void *d) {
	if (!disque) return;
	for (int e = 0;; e++) { sceCdSync(0); int q = sceCdGetError(); if (q == SCECdErNO) break; pak_erreurs++; if (e > 20) break; sceCdDiskReady(0); demander(s, n, d); }
	InvalidDCache(d, (u8 *)d + n * SECT - 1);
}
static void prendre(void) { WaitSema(verrou); }
static void rendre(void) { SignalSema(verrou); }
int pak_ouvrir(const char *prog) {
	ee_sema_t q = {.init_count = 1, .max_count = 1}; verrou = CreateSema(&q);
	static u8 tete[SECT] __attribute__((aligned(64))); char c[256]; disque = !prog || !prog[0] || !strncmp(prog, "cdrom", 5);
	if (disque) {
		sceCdInit(SCECdINIT); initVersionCdvdfsv = 0x200; sceCdDiskReady(0); int t = sceCdGetDiskType(); sceCdMmode(t == SCECdPS2DVD || t == SCECdDVDV ? SCECdMmodeDvd : SCECdMmodeCd);
		sceCdlFILE f; int k = 0; while (!sceCdSearchFile(&f, "\\MAKILA.PAK;1")) { if (++k > 40) return -1; sceCdSync(0); DelayThread(50000); sceCdDiskReady(0); } lsn = f.lsn;
	} else {
		strncpy(c, prog, 200); c[200] = 0; char *b = 0; for (char *p = c; *p; p++) if (*p == '/' || *p == '\\' || *p == ':') b = p; strcpy(b ? b + 1 : c, "MAKILA.PAK");
		for (int k = 0; k < 60 && (fichier = open(c, O_RDONLY)) < 0; k++) DelayThread(100000);   /* la clé met parfois plusieurs secondes à répondre */
		if (fichier < 0) return -2;
	}
	demander(0, 1, tete); finir(0, 1, tete); if (memcmp(tete, "MPAK", 4)) return -3;
	nb = *(u32 *)(tete + 4); int ns = (16 + nb * 16 + SECT - 1) / SECT; u8 *t = memalign(64, ns * SECT); demander(0, ns, t); finir(0, ns, t); table = (Entree *)(t + 16); return 0;
}
static u32 cle_de(const char *n) { u32 h = 2166136261u; for (; *n; n++) h = (h ^ (u8)*n) * 16777619u; return h; }
static const Entree *trouver(const char *nom) { if (!table) return 0; u32 c = cle_de(nom); int a = 0, b = nb - 1; while (a <= b) { int m = (a + b) / 2; if (table[m].cle == c) return &table[m]; if (table[m].cle < c) a = m + 1; else b = m - 1; } return 0; }
int pak_existe(const char *nom) { return trouver(nom) != 0; }
int pak_flux(const char *nom, unsigned int *t) { const Entree *e = trouver(nom); if (!e || e->comp) return -1; *t = e->taille; return e->sect * SECT; }
int pak_lire_flux(int p, void *d, int n) { prendre(); demander(p / SECT, n / SECT, d); finir(p / SECT, n / SECT, d); rendre(); return n; }
void *pak_charger(const char *nom, unsigned int *taille) { return pak_charger_dans(nom, 0, 0, taille); }
void *pak_charger_dans(const char *nom, void *tampon, unsigned int max, unsigned int *taille) {
	const Entree *e = trouver(nom); if (!e) return 0; u32 t = e->taille; if (taille) *taille = t;
	int libre = !tampon || t > max; u8 *d = libre ? memalign(64, (t + 1 + 2 * SECT) & ~63) : tampon; if (!d) { printf("memoire : %s, %u octets\n", nom, t); return 0; }
	pak_avance = 0;
	if (!e->comp) { u32 ns = (t + SECT - 1) / SECT; for (u32 s = 0; s < ns; s += BLOC) { int n = ns - s < BLOC ? ns - s : BLOC; prendre(); demander(e->sect + s, n, d + s * SECT); finir(e->sect + s, n, d + s * SECT); rendre(); } d[t] = 0; return d; }
	/* deux tampons : le lecteur remplit l'un pendant que l'autre est décompressé */
	static u8 *tam[2]; if (!tam[0]) for (int i = 0; i < 2; i++) tam[i] = memalign(64, BLOC * SECT);
	z_stream z; memset(&z, 0, sizeof z); inflateInit(&z); z.next_out = d; z.avail_out = t; u32 ns = (e->comp + SECT - 1) / SECT, lu = 0, reste = e->comp; int k = 0, n0 = ns < BLOC ? ns : BLOC, r = Z_OK;
	prendre(); demander(e->sect, n0, tam[0]);
	while (lu < ns) {
		finir(e->sect + lu, n0, tam[k]); u8 *src = tam[k]; u32 dispo = n0 * SECT; if (dispo > reste) dispo = reste; reste -= dispo; lu += n0;
		int n1 = ns - lu < BLOC ? ns - lu : BLOC; k ^= 1; rendre(); prendre(); if (n1) demander(e->sect + lu, n1, tam[k]); n0 = n1;
		z.next_in = src; z.avail_in = dispo; r = inflate(&z, Z_NO_FLUSH); if (r != Z_OK && r != Z_STREAM_END) break;
		pak_avance = (float)lu / ns; if (pak_battement) pak_battement();
	}
	if (disque) sceCdSync(0);
	rendre(); inflateEnd(&z); if (z.total_out != t) { printf("illisible : %s (%d, %lu / %u)\n", nom, r, (unsigned long)z.total_out, t); pak_erreurs++; if (libre) free(d); return 0; }
	d[t] = 0; return d;
}

/* ---- petits fichiers : le jeu garde ses fopen / fread (compat/fichiers.h) ; « ms0: » = carte mémoire (systeme_ps2.c), ses .txt = messages d'essai */
#include <stdarg.h>
struct Fich_ { u8 *d; u32 n, p; char ecrit, nom[80]; };
#include "fichiers.h"
Fich *f_open(const char *nom, const char *mode) {
	Fich *f = calloc(1, sizeof *f); if (!f) return 0; strncpy(f->nom, nom, 79);
	if (mode[0] != 'r') { if (strncmp(nom, "ms0:", 4)) { free(f); return 0; } f->ecrit = strstr(nom, ".txt") ? 2 : 1; f->d = calloc(1, 256); return f; }
	if (!strncmp(nom, "ms0:", 4)) { int h = sceIoOpen(nom, PSP_O_RDONLY, 0); if (h < 0) { free(f); return 0; } f->d = calloc(1, 256); int r = sceIoRead(h, f->d, 256); sceIoClose(h); f->n = r < 0 ? 0 : r; return f; }
	char *x = strrchr(f->nom, 0x2e); if (x && !strcmp(x, ".mkw")) { strcpy(x, ".mkv"); if (!pak_existe(f->nom)) { free(f); return 0; } return f; }   /* carte : on demande seulement si elle est là */
	u32 t; f->d = pak_charger(nom, &t); if (!f->d) { free(f); return 0; } f->n = t; return f;
}
size_t f_read(void *o, size_t s, size_t n, Fich *f) { size_t q = s ? (f->n - f->p) / s : 0; if (q > n) q = n; memcpy(o, f->d + f->p, q * s); f->p += q * s; return q; }
size_t f_write(const void *o, size_t s, size_t n, Fich *f) { if (f->ecrit != 1 || f->n + s * n > 256) return 0; memcpy(f->d + f->n, o, s * n); f->n += s * n; return n; }
int f_printf(Fich *f, const char *m, ...) { va_list a; va_start(a, m); int r = f->ecrit == 2 ? vprintf(m, a) : 0; va_end(a); return r; }
int f_seek(Fich *f, long o, int m) { long p = m == SEEK_SET ? o : m == SEEK_CUR ? (long)f->p + o : (long)f->n + o; if (p < 0 || p > (long)f->n) return -1; f->p = p; return 0; }
long f_tell(Fich *f) { return f->p; }
int f_close(Fich *f) { if (f->ecrit == 1) { int h = sceIoOpen(f->nom, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_TRUNC, 0777); if (h >= 0) { sceIoWrite(h, f->d, f->n); sceIoClose(h); } } free(f->d); free(f); return 0; }
char *f_gets(char *o, int n, Fich *f) { int k = 0; while (k < n - 1 && f->p < f->n) { char c = f->d[f->p++]; o[k++] = c; if (c == '\n') break; } o[k] = 0; return k ? o : 0; }
