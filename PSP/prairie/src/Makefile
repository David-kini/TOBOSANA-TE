# La prairie au crépuscule : petite zone à part, jouable avec Patrick ou l'un des neuf soldats de l'image.
# Les modules hud.c, son.c et gu_base.c sont ceux du jeu (../../src), sans aucune copie ni modification.
TARGET = prairie
OBJS = main.o base.o decor.o terrain.o herbe.o persos.o joueur.o groupe.o choix.o armes.o tirs.o choix_arme.o effets.o liens.o hud.o son.o gu_base.o callbacks.o
JEU = ../../src
vpath %.c $(JEU)
INCDIR = . $(JEU)
CFLAGS = -O2 -G0 -Wall -Wno-misleading-indentation -ffast-math $(DEFS)
LIBS = -lpspgum -lpspgu -lpsprtc -lpspaudiolib -lpspaudio -lpsppower -lm
EXTRA_TARGETS = EBOOT.PBP
# 52 Mo de mémoire : PSP-2000, 3000, Go et PPSSPP
PSP_LARGE_MEMORY = 1
PSP_EBOOT_TITLE = MAKILA - Prairie au crépuscule
PSP_EBOOT_ICON = ICON0.PNG
PSP_EBOOT_PIC1 = PIC1.PNG
PSPSDK=$(shell psp-config --pspsdk-path)
include $(PSPSDK)/lib/build.mak

$(OBJS): prairie.h $(JEU)/hud.h $(JEU)/son.h $(JEU)/gu_base.h
