#ifndef PSPCTRL_H
#define PSPCTRL_H
/* Version portable : clavier, souris, manette et boutons tactiles donnent les boutons de la PSP (PORTABLE/src/systeme.c). */
#include <psptypes.h>
typedef struct { unsigned int TimeStamp, Buttons; unsigned char Lx, Ly; } SceCtrlData;
#define PSP_CTRL_SELECT 0x1
#define PSP_CTRL_START 0x8
#define PSP_CTRL_UP 0x10
#define PSP_CTRL_RIGHT 0x20
#define PSP_CTRL_DOWN 0x40
#define PSP_CTRL_LEFT 0x80
#define PSP_CTRL_LTRIGGER 0x100
#define PSP_CTRL_RTRIGGER 0x200
#define PSP_CTRL_TRIANGLE 0x1000
#define PSP_CTRL_CIRCLE 0x2000
#define PSP_CTRL_CROSS 0x4000
#define PSP_CTRL_SQUARE 0x8000
#define PSP_CTRL_MODE_ANALOG 1
#define sceCtrlSetSamplingCycle(x) ((void)0)
#define sceCtrlSetSamplingMode(x) ((void)0)
int sceCtrlPeekBufferPositive(SceCtrlData *d, int n);
#endif
