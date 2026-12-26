#ifndef PSPKERNEL_H
#define PSPKERNEL_H
/* PS2 : les quelques appels système de la PSP dont le jeu se sert (src/systeme_ps2.c). */
#include <psptypes.h>
#include <stddef.h>
typedef int SceUID;
typedef long long SceOff;
void ps2_ecrit(const void *p, unsigned int n);   /* les données sont prêtes pour le processeur graphique */
#define sceKernelDcacheWritebackRange(p, n) ps2_ecrit(p, n)
#define sceKernelDcacheWritebackAll() ps2_ecrit(0, 0)
unsigned int sceKernelGetSystemTimeLow(void);    /* microsecondes */
unsigned long long sceKernelGetSystemTimeWide(void);
void sceKernelDelayThread(unsigned int us);
void sceKernelExitGame(void);
#define PSP_O_RDONLY 1
#define PSP_O_WRONLY 2
#define PSP_O_CREAT 0x200
#define PSP_O_TRUNC 0x400
int sceIoOpen(const char *f, int mode, int droits); int sceIoRead(int f, void *b, unsigned int n); int sceIoWrite(int f, const void *b, unsigned int n);
int sceIoClose(int f); int sceIoRemove(const char *f); int sceIoRename(const char *a, const char *b); int sceIoMkdir(const char *f, int droits);
#endif
