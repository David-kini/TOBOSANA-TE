#ifndef PSPAUDIOLIB_H
#define PSPAUDIOLIB_H
typedef void (*pspAudioCallback_t)(void *tampon, unsigned int n, void *u);
int pspAudioInit(void); void pspAudioSetChannelCallback(int canal, pspAudioCallback_t f, void *u);
#endif
