#ifndef PSPKERNEL_H
#define PSPKERNEL_H
/* Version portable : les appels système de la PSP dont le jeu se sert (PORTABLE/src/systeme.c). */
#include <psptypes.h>
typedef int SceUID; typedef unsigned int SceSize; typedef long long SceOff;
void gl_a_revoir(void);   /* des données ont changé en mémoire : textures et modèles déjà envoyés seront comparés avant leur prochain dessin */
#define sceKernelDcacheWritebackRange(p, n) ((void)(p), gl_a_revoir())
#define sceKernelDcacheWritebackAll() gl_a_revoir()
unsigned int sceKernelGetSystemTimeLow(void);    /* microsecondes */
unsigned long long sceKernelGetSystemTimeWide(void);
void sceKernelExitGame(void);
#define PSP_MODULE_INFO(a, b, c, d) extern int port_vide
#define PSP_MAIN_THREAD_ATTR(a) extern int port_vide
#define PSP_HEAP_SIZE_KB(a) extern int port_vide
#define PSP_O_RDONLY 1
#define PSP_O_WRONLY 2
#define PSP_O_CREAT 0x200
#define PSP_O_TRUNC 0x400
int sceIoOpen(const char *f, int mode, int droits); int sceIoRead(int f, void *b, unsigned int n); int sceIoWrite(int f, const void *b, unsigned int n);
int sceIoClose(int f); int sceIoRemove(const char *f); int sceIoRename(const char *a, const char *b); int sceIoMkdir(const char *f, int droits);
#endif
