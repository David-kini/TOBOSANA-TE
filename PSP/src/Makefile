TARGET = makila
OBJS = main.o perso.o monde.o hud.o son.o gu_base.o callbacks.o
CFLAGS = -O2 -G0 -Wall -Wno-misleading-indentation $(DEFS)
LIBS = -lpspgum -lpspgu -lpsprtc -lpspaudiolib -lpspaudio -lm
EXTRA_TARGETS = EBOOT.PBP
PSP_EBOOT_TITLE = MAKILA - L’Est n’oublie pas
PSPSDK=$(shell psp-config --pspsdk-path)
include $(PSPSDK)/lib/build.mak

# tout recompiler quand une structure change
$(OBJS): perso.h monde.h hud.h son.h gu_base.h
