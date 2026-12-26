#ifndef PSPRTC_H
#define PSPRTC_H
#include <pspkernel.h>
#define sceRtcGetCurrentTick(t) (*(t) = sceKernelGetSystemTimeWide())
#endif
