#ifndef PSPGUM_H
#define PSPGUM_H
#include <pspgu.h>
void sceGumMatrixMode(int m); void sceGumLoadIdentity(void); void sceGumLoadMatrix(const ScePspFMatrix4 *m);
#define sceGumUpdateMatrix() ((void)0)
void sceGumTranslate(const ScePspFVector3 *t); void sceGumScale(const ScePspFVector3 *s);
void sceGumRotateX(float a); void sceGumRotateY(float a); void sceGumRotateZ(float a);
void sceGumPerspective(float fov, float aspect, float pres, float loin);
void sceGumLookAt(ScePspFVector3 *oeil, ScePspFVector3 *vise, ScePspFVector3 *haut);
void gumLoadIdentity(ScePspFMatrix4 *m);
#define sceGumDrawArray(p, t, n, i, s) sceGuDrawArray(p, t, n, i, s)
#endif
