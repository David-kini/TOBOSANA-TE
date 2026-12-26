#ifndef PSPTYPES_H
#define PSPTYPES_H
/* PS2 : mêmes noms de types que le kit PSP. */
#include <tamtypes.h>
typedef struct { float x, y, z; } ScePspFVector3;
typedef struct { float x, y, z, w; } ScePspFVector4;
typedef struct { ScePspFVector4 x, y, z, w; } ScePspFMatrix4;
#endif
