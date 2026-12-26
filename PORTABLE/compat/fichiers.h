#ifndef FICHIERS_H
#define FICHIERS_H
/* Version portable : les fopen du jeu lisent les données du site ou de l'APK, et gardent les sauvegardes (PORTABLE/src/systeme.c). Inclus d'office (-include). */
#include <stdio.h>
#include <stddef.h>
typedef struct Fich_ Fich;
Fich *f_open(const char *nom, const char *mode); size_t f_read(void *o, size_t s, size_t n, Fich *f); int f_seek(Fich *f, long o, int m); long f_tell(Fich *f); int f_close(Fich *f); size_t f_write(const void *o, size_t s, size_t n, Fich *f); int f_printf(Fich *f, const char *m, ...); char *f_gets(char *o, int n, Fich *f);
#ifdef JEU_PSP
#undef FILE
#define FILE Fich
#define fopen f_open
#define fread f_read
#define fseek f_seek
#define ftell f_tell
#define fclose f_close
#define fgets f_gets
#define fwrite f_write
#define fprintf f_printf
#endif
#endif
