#ifndef PSPGU_H
#define PSPGU_H
/* Version portable (navigateur, Android) : la partie de sceGu utilisée par le jeu, refaite sur WebGL 2 / OpenGL ES 3 (PORTABLE/src/gu_gl.c). */
#include <psptypes.h>
#define GU_FALSE 0
#define GU_TRUE 1
enum { GU_POINTS, GU_LINES, GU_LINE_STRIP, GU_TRIANGLES, GU_TRIANGLE_STRIP, GU_TRIANGLE_FAN, GU_SPRITES };
enum { GU_ALPHA_TEST, GU_DEPTH_TEST, GU_SCISSOR_TEST, GU_STENCIL_TEST, GU_BLEND, GU_CULL_FACE, GU_DITHER, GU_FOG, GU_CLIP_PLANES, GU_TEXTURE_2D, GU_LIGHTING,
       GU_LIGHT0, GU_LIGHT1, GU_LIGHT2, GU_LIGHT3, GU_LINE_SMOOTH, GU_NB_ETATS };
enum { GU_PROJECTION, GU_VIEW, GU_MODEL, GU_TEXTURE };
#define GU_TEXTURE_16BIT 0x2
#define GU_TEXTURE_32BITF 0x3
#define GU_COLOR_5650 (4 << 2)
#define GU_COLOR_8888 (7 << 2)
#define GU_WEIGHT_8BIT (1 << 9)
#define GU_WEIGHTS(n) ((((n) - 1) & 7) << 14)
#define GU_NORMAL_32BITF (3 << 5)
#define GU_VERTEX_16BIT (2 << 7)
#define GU_VERTEX_32BITF (3 << 7)
#define GU_INDEX_16BIT (2 << 11)
#define GU_TRANSFORM_3D 0
#define GU_TRANSFORM_2D (1 << 23)
enum { GU_PSM_5650, GU_PSM_5551, GU_PSM_4444, GU_PSM_8888, GU_PSM_T4, GU_PSM_T8 };
enum { GU_NEAREST, GU_LINEAR, GU_NEAREST_MIPMAP_NEAREST = 4, GU_LINEAR_MIPMAP_NEAREST, GU_NEAREST_MIPMAP_LINEAR, GU_LINEAR_MIPMAP_LINEAR };
enum { GU_REPEAT, GU_CLAMP };
enum { GU_TFX_MODULATE, GU_TFX_DECAL, GU_TFX_BLEND, GU_TFX_REPLACE };
enum { GU_TCC_RGB, GU_TCC_RGBA };
enum { GU_NEVER, GU_ALWAYS, GU_EQUAL, GU_NOTEQUAL, GU_LESS, GU_LEQUAL, GU_GREATER, GU_GEQUAL };
enum { GU_ADD };
enum { GU_SRC_ALPHA = 2, GU_ONE_MINUS_SRC_ALPHA = 3, GU_FIX = 10 };
enum { GU_TEXTURE_AUTO };
enum { GU_DIRECTIONAL };
#define GU_AMBIENT 1
#define GU_DIFFUSE 2
#define GU_SPECULAR 4
#define GU_DIFFUSE_AND_SPECULAR 6
#define GU_COLOR_BUFFER_BIT 1
#define GU_DEPTH_BUFFER_BIT 4
void sceGuEnable(int e); void sceGuDisable(int e);
void sceGuDrawArray(int prim, int type, int n, const void *index, const void *sommets);
void *sceGuGetMemory(int octets);
void sceGuBlendFunc(int op, int src, int dst, unsigned int fs, unsigned int fd);
void sceGuAlphaFunc(int f, int ref, int masque);
void sceGuDepthMask(int masque); void sceGuDepthOffset(int o);
void sceGuFog(float pres, float loin, unsigned int couleur);
void sceGuTexMode(int psm, int niv, int a, int swizzle);
void sceGuTexImage(int niveau, int w, int h, int bw, const void *px);
void sceGuTexFunc(int f, int cc); void sceGuTexFilter(int min, int mag); void sceGuTexWrap(int u, int v);
void sceGuTexScale(float u, float v); void sceGuTexOffset(float u, float v); void sceGuTexLevelMode(int m, float biais);
#define sceGuTexFlush() ((void)0)
#define sceGuTerm() ((void)0)
#define sceGuClutMode(a, b, c, d) ((void)0)
void sceGuClutLoad(int blocs, const void *clut);
void sceGuLight(int i, int type, int comp, const ScePspFVector3 *p); void sceGuLightColor(int i, int comp, unsigned int c);
void sceGuAmbient(unsigned int c);
#define sceGuColorMaterial(x) ((void)0)
void sceGuMaterial(int comp, unsigned int c); void sceGuSpecular(float p);
void sceGuClear(int quoi);
void sceGuBoneMatrix(unsigned int i, const ScePspFMatrix4 *m);
#endif
