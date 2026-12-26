/* systeme_ps2.c : ce que le jeu demandait au système de la PSP (temps, boutons, sauvegardes, sortie), avec le matériel de la PS2.
   Sauvegardes : tout tient dans un petit bloc gardé en mémoire, écrit sur la carte mémoire (dossier MAKILA) en alternant deux fichiers :
   si la console est éteinte pendant une écriture, l'autre fichier est intact. */
#include <kernel.h>
#include <sifrpc.h>
#include <iopcontrol.h>
#include <loadfile.h>
#include <sbv_patches.h>
#include <iopheap.h>
#include <libpad.h>
#include <delaythread.h>
#include <libmc.h>
#include <malloc.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <rom0_info.h>
#define NEWLIB_PORT_AWARE
#include <fileXio_rpc.h>
#include <timer.h>
#include <pspkernel.h>
#include <pspctrl.h>
#include "callbacks.h"
#include "pak.h"
#include "gu_ps2.h"
#include "systeme_ps2.h"
#define IRX(n) extern unsigned char n##_irx[]; extern unsigned int size_##n##_irx;
IRX(audsrv) IRX(freesd) IRX(iomanX) IRX(fileXio) IRX(usbd) IRX(bdm) IRX(bdmfs_fatfs) IRX(usbmass_bd) IRX(sio2man) IRX(padman) IRX(mcman) IRX(mcserv)
extern unsigned char icone_icn[]; extern unsigned int size_icone_icn;
extern void *_gp;

/* ---- temps */
unsigned long long sceKernelGetSystemTimeWide(void) { return GetTimerSystemTime() * 125 / 18432; }   /* 147,456 MHz */
unsigned int sceKernelGetSystemTimeLow(void) { return (unsigned int)sceKernelGetSystemTimeWide(); }
void sceKernelDelayThread(unsigned int us) { DelayThread(us); }
int setupCallbacks(void) { return 0; }
int running() { return 1; }

/* ---- manette */
static u8 pad_mem[2][256] __attribute__((aligned(64))); static int pad_ok, pad_etat[2];
static int pad_lire(int port, struct padButtonStatus *b) {
	int s = padGetState(port, 0); if (s == PAD_STATE_DISCONN) { pad_etat[port] = 0; return 0; } if (s != PAD_STATE_STABLE && s != PAD_STATE_FINDCTP1) return 0;
	if (!pad_etat[port]) { int n = padInfoMode(port, 0, PAD_MODETABLE, -1), ds = 0; for (int i = 0; i < n; i++) if (padInfoMode(port, 0, PAD_MODETABLE, i) == PAD_TYPE_DUALSHOCK) ds = 1; if (ds) padSetMainMode(port, 0, PAD_MMODE_DUALSHOCK, PAD_MMODE_LOCK); pad_etat[port] = 1; return 0; }
	return padRead(port, 0, b) != 0;
}
int sceCtrlPeekBufferPositive(SceCtrlData *d, int n) {
	(void)n; static SceCtrlData av = {.Lx = 128, .Ly = 128, .Rx = 128, .Ry = 128}; struct padButtonStatus b; if (!pad_ok || !pad_lire(0, &b)) { *d = av; if (pad_ok && padGetState(0, 0) == PAD_STATE_DISCONN) { memset(d, 0, sizeof *d); d->Lx = d->Ly = d->Rx = d->Ry = 128; av = *d; } return 1; }
	static const struct { u16 ps2; u16 psp; } T[] = {{PAD_SELECT, PSP_CTRL_SELECT}, {PAD_START, PSP_CTRL_START}, {PAD_UP, PSP_CTRL_UP}, {PAD_RIGHT, PSP_CTRL_RIGHT}, {PAD_DOWN, PSP_CTRL_DOWN}, {PAD_LEFT, PSP_CTRL_LEFT}, {PAD_L1, PSP_CTRL_LTRIGGER}, {PAD_R1, PSP_CTRL_RTRIGGER},
		{PAD_L2, PSP_CTRL_LTRIGGER}, {PAD_R2, PSP_CTRL_RTRIGGER}, {PAD_TRIANGLE, PSP_CTRL_TRIANGLE}, {PAD_CIRCLE, PSP_CTRL_CIRCLE}, {PAD_CROSS, PSP_CTRL_CROSS}, {PAD_SQUARE, PSP_CTRL_SQUARE}};
	u32 q = 0xffff ^ b.btns; memset(d, 0, sizeof *d); for (int i = 0; i < 14; i++) if (q & T[i].ps2) d->Buttons |= T[i].psp;
	int ana = b.mode >> 4 == 7 || b.mode >> 4 == 5; d->Lx = ana ? b.ljoy_h : 128; d->Ly = ana ? b.ljoy_v : 128; d->Rx = ana ? b.rjoy_h : 128; d->Ry = ana ? b.rjoy_v : 128; av = *d; return 1;
}

/* ---- sauvegardes */
#define NB_F 20
#define MAX_F 256
typedef struct { char nom[24]; u32 n; u8 d[MAX_F]; } Fic;
typedef struct { char id[4]; u32 suite; Fic f[NB_F]; u32 somme; } Bloc;
static Bloc bloc __attribute__((aligned(64))), copie __attribute__((aligned(64))); static int carte_port = -1, mc_ok; static int sem_ecrire = -1, sem_bloc = -1; static volatile int a_ecrire, en_ecriture;
static u8 pile_s[8192] __attribute__((aligned(16)));
static u32 somme(const Bloc *b) { const u8 *p = (const u8 *)b; u32 h = 2166136261u; for (u32 i = 0; i < sizeof(Bloc) - 4; i++) h = (h ^ p[i]) * 16777619u; return h; }
static int mc_fin(void) { int c, r = -1; while (!mcSync(MC_NOWAIT, &c, &r)) DelayThread(1000); return r; }
static int carte_chercher(void) {
	if (!mc_ok) return -1;
	for (int p = 0; p < 2; p++) { int ty = 0, li = 0, fo = 0; mcGetInfo(p, 0, &ty, &li, &fo); int r = mc_fin(); if (r < -2 || ty != MC_TYPE_PS2 || !fo) continue; if (r == -2) continue; return p; }
	return -1;
}
int ps2_carte_presente(void) { return carte_port >= 0; }
static int mc_lire(int p, const char *n, void *d, int t) { mcOpen(p, 0, n, sceMcFileAttrReadable); int f = mc_fin(); if (f < 0) return f; mcRead(f, d, t); int r = mc_fin(); mcClose(f); mc_fin(); return r; }
static int mc_ecrire(int p, const char *n, const void *d, int t) {
	mcOpen(p, 0, n, sceMcFileCreateFile | sceMcFileAttrWriteable); int f = mc_fin(); if (f < 0) return f; int r = 0; for (int o = 0; o < t && r >= 0; o += 1024) { int q = t - o < 1024 ? t - o : 1024; mcWrite(f, (const u8 *)d + o, q); r = mc_fin(); if (r != q) r = -1; }
	mcFlush(f); mc_fin(); mcClose(f); mc_fin(); return r < 0 ? r : 0;
}
static void dossier_creer(int p) {   /* dossier du jeu, avec son nom et son icône pour le navigateur de la console */
	static mcIcon ic __attribute__((aligned(64))); static u8 essai[64] __attribute__((aligned(64))); if (mc_lire(p, "/MAKILA/icon.sys", essai, 64) == 64) return;
	mcMkDir(p, 0, "/MAKILA"); mc_fin(); memset(&ic, 0, sizeof ic); memcpy(ic.head, "PS2D", 4); ic.nlOffset = 14; ic.trans = 0x60;
	static const int fond[4][4] = {{0x30, 0x20, 0x18, 0}, {0x30, 0x20, 0x18, 0}, {0x60, 0x40, 0x28, 0}, {0x60, 0x40, 0x28, 0}}; memcpy(ic.bgCol, fond, sizeof fond);
	static const float dir[3][4] = {{0.5f, 0.5f, 0.5f, 0}, {0, -0.4f, -0.1f, 0}, {-0.5f, -0.5f, 0.5f, 0}}, col[3][4] = {{0.5f, 0.5f, 0.5f, 0}, {0.4f, 0.4f, 0.4f, 0}, {0.3f, 0.3f, 0.3f, 0}}, amb[4] = {0.5f, 0.5f, 0.5f, 0}; memcpy(ic.lightDir, dir, sizeof dir); memcpy(ic.lightCol, col, sizeof col); memcpy(ic.lightAmbient, amb, sizeof amb);
	/* titre en Shift-JIS pleine largeur, comme l'exige le navigateur */
	const char *t = "MAKILA Partie"; u8 *o = (u8 *)ic.title; for (; *t; t++) { if (*t == ' ') { *o++ = 0x81; *o++ = 0x40; } else if (*t >= 'a') { *o++ = 0x82; *o++ = 0x81 + (*t - 'a'); } else { *o++ = 0x82; *o++ = 0x60 + (*t - 'A'); } }
	strcpy((char *)ic.view, "makila.icn"); strcpy((char *)ic.copy, "makila.icn"); strcpy((char *)ic.del, "makila.icn");
	mc_ecrire(p, "/MAKILA/makila.icn", icone_icn, size_icone_icn); mc_ecrire(p, "/MAKILA/icon.sys", &ic, sizeof ic);
}
static const char *const F_BLOC[2] = {"/MAKILA/SAUVE_A", "/MAKILA/SAUVE_B"};
static void fil_ecriture(void *u) {
	(void)u; for (;;) { WaitSema(sem_ecrire); while (a_ecrire) {
		en_ecriture = 1; DelayThread(60000); a_ecrire = 0; WaitSema(sem_bloc); bloc.suite++; bloc.somme = somme(&bloc); copie = bloc; SignalSema(sem_bloc);
		int p = carte_chercher(); if (p >= 0) { dossier_creer(p); if (mc_ecrire(p, F_BLOC[copie.suite & 1], &copie, sizeof copie)) { printf("carte memoire : ecriture impossible\n"); p = -1; } } carte_port = p; en_ecriture = 0; } }
}
static void blocs_lire(void) {
	carte_port = carte_chercher(); memcpy(bloc.id, "MKP2", 4); if (carte_port < 0) return;
	for (int i = 0; i < 2; i++) if (mc_lire(carte_port, F_BLOC[i], &copie, sizeof copie) == (int)sizeof copie && !memcmp(copie.id, "MKP2", 4) && somme(&copie) == copie.somme && copie.suite >= bloc.suite) bloc = copie;
}
static const char *nom_de(const char *c) { const char *b = strrchr(c, '/'); return b ? b + 1 : c; }
static Fic *fic(const char *chemin, int creer) { const char *n = nom_de(chemin); Fic *l = 0; for (int i = 0; i < NB_F; i++) { if (!strncmp(bloc.f[i].nom, n, 23) && bloc.f[i].nom[0]) return &bloc.f[i]; if (!bloc.f[i].nom[0] && !l) l = &bloc.f[i]; } if (!creer || !l) return 0; memset(l, 0, sizeof *l); strncpy(l->nom, n, 23); return l; }
static struct { Fic *f; u32 p; int w; } ouvert[4];
int sceIoOpen(const char *c, int mode, int droits) {
	(void)droits; int w = mode & PSP_O_WRONLY, h = 0; while (h < 4 && ouvert[h].f) h++; if (h == 4) return -1;
	if (w && carte_port < 0 && (carte_port = carte_chercher()) < 0) return -1;   /* pas de carte : le jeu prévient, la partie continue */
	WaitSema(sem_bloc); Fic *f = fic(c, w); if (f && (mode & PSP_O_TRUNC)) f->n = 0; SignalSema(sem_bloc); if (!f) return -1; ouvert[h].f = f; ouvert[h].p = 0; ouvert[h].w = w; return h + 1;
}
int sceIoRead(int h, void *b, unsigned int n) { h--; Fic *f = ouvert[h].f; u32 q = f->n - ouvert[h].p; if (q > n) q = n; memcpy(b, f->d + ouvert[h].p, q); ouvert[h].p += q; return q; }
int sceIoWrite(int h, const void *b, unsigned int n) { h--; Fic *f = ouvert[h].f; if (ouvert[h].p + n > MAX_F) return -1; WaitSema(sem_bloc); memcpy(f->d + ouvert[h].p, b, n); ouvert[h].p += n; f->n = ouvert[h].p; SignalSema(sem_bloc); return n; }
static void demander(void) { if (sem_ecrire < 0 || !mc_ok) return; a_ecrire = 1; SignalSema(sem_ecrire); }
int sceIoClose(int h) { h--; int w = ouvert[h].w; const char *n = ouvert[h].f->nom, *x = strrchr(n, '.'); ouvert[h].f = 0; if (w && !(x && !strcmp(x, ".NEW"))) demander(); return 0; }
int sceIoRemove(const char *c) { Fic *f = fic(c, 0); if (!f) return -1; WaitSema(sem_bloc); memset(f, 0, sizeof *f); SignalSema(sem_bloc); return 0; }
int sceIoRename(const char *a, const char *b) { Fic *f = fic(a, 0); if (!f) return -1; Fic *g = fic(b, 0); WaitSema(sem_bloc); if (g) memset(g, 0, sizeof *g); memset(f->nom, 0, 24); strncpy(f->nom, nom_de(b), 23); SignalSema(sem_bloc); if (strstr(b, ".BIN")) demander(); return 0; }
int sceIoMkdir(const char *f, int d) { (void)f; (void)d; return 0; }

void sceKernelExitGame(void) {
	for (int i = 0; i < 300 && (a_ecrire || en_ecriture); i++) DelayThread(10000);
	gu_attendre(); static char *arg[1] = {0}; LoadExecPS2("rom0:OSDSYS", 0, arg); for (;;) SleepThread();
}

void ps2_memoire(const char *ou) { struct mallinfo m = mallinfo(); extern int perso_octets; printf("memoire %s : pris %d Ko, tas %d Ko, personnages %d Ko, liste %d o, envois %d o, dessins %d, libre %d Ko\n", ou, (int)m.uordblks >> 10, (int)m.arena >> 10, perso_octets >> 10, gu_stat_chaine, gu_stat_envois, gu_stat_dessins, (int)(((u32)EndOfHeap() - (u32)sbrk(0)) >> 10) + ((int)m.fordblks >> 10)); }
/* ---- démarrage */
int ps2_erreur_pak;
static int charger_irx(const char *nom, void *d, u32 n) { int r = 0, id = SifExecModuleBuffer(d, n, 0, 0, &r); if (id < 0) printf("module %s : %d\n", nom, id); return id; }
#define CHARGER(n) charger_irx(#n, n##_irx, size_##n##_irx)
static int rom(const char *f) { int id = SifLoadModule(f, 0, 0); if (id < 0) printf("module %s : %d\n", f, id); return id; }
void ps2_demarrer(int argc, char **argv) {
	const char *prog = argc > 0 && argv && argv[0] ? argv[0] : ""; int disque = !prog[0] || !strncmp(prog, "cdrom", 5);
	SifInitRpc(0); if (disque || !strncmp(prog, "mass", 4) || !strncmp(prog, "mc", 2)) { while (!SifIopReset("", 0)) ; while (!SifIopSync()) ; SifInitRpc(0); }
	SifInitIopHeap(); SifLoadFileInit(); sbv_patch_enable_lmb(); sbv_patch_disable_prefix_check(); ChangeThreadPriority(GetThreadId(), 64);
	/* l'IOP de la console sert ses propres pilotes de manette et de carte ; ceux du kit prennent le relais s'ils manquent */
	if (rom("rom0:SIO2MAN") >= 0) { rom("rom0:MCMAN"); rom("rom0:MCSERV"); rom("rom0:PADMAN"); mc_ok = mcInit(MC_TYPE_MC) >= 0; } else { CHARGER(sio2man); CHARGER(mcman); CHARGER(mcserv); CHARGER(padman); mc_ok = mcInit(MC_TYPE_XMC) >= 0; }
	pad_ok = padInit(0) >= 0; padPortOpen(0, 0, pad_mem[0]);
	if (!disque && !strncmp(prog, "mass", 4)) { CHARGER(iomanX); CHARGER(fileXio); fileXioInit(); CHARGER(bdm); CHARGER(bdmfs_fatfs); CHARGER(usbd); CHARGER(usbmass_bd); }
	if (rom("rom0:LIBSD") < 0) CHARGER(freesd);
	CHARGER(audsrv); printf("[1]\n");
	int f = open("rom0:ROMVER", O_RDONLY); char v[16] = {0}; if (f >= 0) { read(f, v, 14); close(f); } gu_pal = v[4] == 'E'; printf("[2] %s\n", v);
	ee_sema_t q = {.init_count = 1, .max_count = 1}; sem_bloc = CreateSema(&q); q.init_count = 0; sem_ecrire = CreateSema(&q); blocs_lire(); printf("[3]\n");
	ee_thread_t th = {.func = fil_ecriture, .stack = pile_s, .stack_size = sizeof pile_s, .gp_reg = &_gp, .initial_priority = 30}; int id = CreateThread(&th); if (id >= 0) StartThread(id, 0);
	ps2_erreur_pak = pak_ouvrir(prog); printf("[4] %d\n", ps2_erreur_pak); if (ps2_erreur_pak) printf("MAKILA.PAK introuvable (%d)\n", ps2_erreur_pak);
}
