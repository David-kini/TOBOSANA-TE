TARGET = makila
OBJS = main.o feu.o campagne.o perso.o monde.o climat.o hud.o son.o gu_base.o callbacks.o
CFLAGS = -O2 -G0 -Wall -Wno-misleading-indentation $(DEFS)
LIBS = -lpspgum -lpspgu -lpsprtc -lpspaudiolib -lpspaudio -lm
EXTRA_TARGETS = EBOOT.PBP
# 52 Mo au lieu de 24 sur PSP-2000/3000/Go et dans PPSSPP (la PSP-1000 garde ses 24 Mo)
PSP_LARGE_MEMORY = 1
PSP_EBOOT_TITLE = MAKILA - L’Est n’oublie pas
PSP_EBOOT_ICON = ICON0.PNG
PSP_EBOOT_PIC1 = PIC1.PNG
PSPSDK=$(shell psp-config --pspsdk-path)
include $(PSPSDK)/lib/build.mak

# tout recompiler quand une structure change
$(OBJS): feu.h campagne.h perso.h monde.h climat.h hud.h son.h gu_base.h
monde.o: maisons.c
main.o: ville.c armurerie.c visee.c machette.c kivunda2012.c partie2.c scenario_textes.h scenario_textes_ln.h
