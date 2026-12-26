// Banc d'essai sans écran pour l'émulateur PS2 « Play! » (coeur libretro) : lance un ELF ou une ISO,
// appuie sur des touches à des images données, enregistre des captures.
//   essai_play coeur.so jeu.iso --images N [--shot IMAGE:fichier.ppm]... [--press IMAGE:MASQUE:DUREE]... [--stick IMAGE:LX:LY:RX:RY:DUREE]...
// Masque : bits RETRO_DEVICE_ID_JOYPAD_* (B croix=0, Y carré=1, SELECT=2, START=3, UP=4, DOWN=5, LEFT=6, RIGHT=7, A rond=8, X triangle=9, L=10, R=11, L2=12, R2=13).
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GL/glew.h>
#include <cstdarg>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <dlfcn.h>
#include <string>
#include <vector>
#include "libretro.h"

struct Prise { int image; std::string f; };
struct Appui { int image, masque, duree; };
struct Stick { int image, v[4], duree; };
static std::vector<Prise> prises; static std::vector<Appui> appuis; static std::vector<Stick> sticks;
static int image_cour; static GLuint fbo, tex, rbo; static unsigned larg = 640, haut = 448; static retro_hw_render_callback *hw;
static FILE *son; static const char *dossier = "/tmp";
static int facteur = 1;
static uintptr_t fb_courant() { return fbo; }
static retro_proc_address_t adresse(const char *n) { return (retro_proc_address_t)eglGetProcAddress(n); }
static void journal(enum retro_log_level, const char *f, ...) { va_list a; va_start(a, f); vfprintf(stderr, f, a); va_end(a); }
static bool env(unsigned c, void *d) {
	switch(c) {
	case RETRO_ENVIRONMENT_SET_HW_RENDER: hw = (retro_hw_render_callback *)d; hw->get_current_framebuffer = fb_courant; hw->get_proc_address = adresse; return true;
	case RETRO_ENVIRONMENT_SET_PIXEL_FORMAT: return true;
	case RETRO_ENVIRONMENT_GET_LOG_INTERFACE: ((retro_log_callback *)d)->log = journal; return true;
	case RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY: case RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY: *(const char **)d = dossier; return true;
	}
	return false;
}
static void video(const void *, unsigned w, unsigned h, size_t) { larg = w; haut = h; }
static void sonde() {}
static int16_t touche(unsigned port, unsigned dev, unsigned idx, unsigned id) {
	if(port) return 0;
	if((dev & 0xff) == RETRO_DEVICE_JOYPAD) {
		int m = 0; for(auto &a : appuis) if(image_cour >= a.image && image_cour < a.image + a.duree) m |= a.masque;
		return id == RETRO_DEVICE_ID_JOYPAD_MASK ? m : (m >> id) & 1;
	}
	if((dev & 0xff) == RETRO_DEVICE_ANALOG) for(auto &s : sticks) if(image_cour >= s.image && image_cour < s.image + s.duree && idx < 2) return s.v[idx * 2 + id] <= 0 ? -32512 : (s.v[idx * 2 + id] - 128) * 256;   // -32768 déborde dans Play!
	return 0;
}
static size_t audio(const int16_t *d, size_t n) { if(son) fwrite(d, 4, n, son); return n; }

int main(int argc, char **argv) {
	int n = 600; const char *f_son = 0;
	for(int i = 3; i + 1 < argc; i += 2) {
		std::string o = argv[i]; const char *v = argv[i + 1];
		if(o == "--images") n = atoi(v);
		else if(o == "--shot") { const char *p = strchr(v, ':'); prises.push_back({atoi(v), p + 1}); }
		else if(o == "--press") { Appui a; sscanf(v, "%d:%i:%d", &a.image, &a.masque, &a.duree); appuis.push_back(a); }
		else if(o == "--stick") { Stick s; sscanf(v, "%d:%d:%d:%d:%d:%d", &s.image, &s.v[0], &s.v[1], &s.v[2], &s.v[3], &s.duree); sticks.push_back(s); }
		else if(o == "--son") f_son = v;
		else if(o == "--dossier") dossier = v;
	}
	auto obtenir = (PFNEGLGETPLATFORMDISPLAYEXTPROC)eglGetProcAddress("eglGetPlatformDisplayEXT");
	EGLDisplay d = obtenir(EGL_PLATFORM_SURFACELESS_MESA, EGL_DEFAULT_DISPLAY, 0); EGLint a, b; if(!eglInitialize(d, &a, &b)) { puts("EGL"); return 1; }
	eglBindAPI(EGL_OPENGL_API); EGLint ca[] = {EGL_RENDERABLE_TYPE, EGL_OPENGL_BIT, EGL_NONE}; EGLConfig cfg; EGLint nc = 0; eglChooseConfig(d, ca, &cfg, 1, &nc);
	EGLint xa[] = {EGL_CONTEXT_MAJOR_VERSION, 3, EGL_CONTEXT_MINOR_VERSION, 3, EGL_CONTEXT_OPENGL_PROFILE_MASK, EGL_CONTEXT_OPENGL_CORE_PROFILE_BIT, EGL_NONE};
	EGLContext x = eglCreateContext(d, nc ? cfg : (EGLConfig)0, EGL_NO_CONTEXT, xa); if(!eglMakeCurrent(d, EGL_NO_SURFACE, EGL_NO_SURFACE, x)) { puts("contexte"); return 1; }
	glewExperimental = 1; glewInit();
	void *l = dlopen(argv[1], RTLD_NOW); if(!l) { puts(dlerror()); return 1; }
#define F(t, nom) auto nom = (t)dlsym(l, #nom)
	F(void (*)(retro_environment_t), retro_set_environment); F(void (*)(retro_video_refresh_t), retro_set_video_refresh); F(void (*)(retro_input_poll_t), retro_set_input_poll);
	F(void (*)(retro_input_state_t), retro_set_input_state); F(void (*)(retro_audio_sample_batch_t), retro_set_audio_sample_batch); F(void (*)(), retro_init); F(bool (*)(const retro_game_info *), retro_load_game); F(void (*)(), retro_run);
	retro_set_environment(env); retro_set_video_refresh(video); retro_set_input_poll(sonde); retro_set_input_state(touche); retro_set_audio_sample_batch(audio);
	if(f_son) son = fopen(f_son, "wb");
	retro_init(); retro_game_info g = {argv[2], 0, 0, 0}; if(!retro_load_game(&g)) { puts("jeu refusé"); return 1; }
	glGenFramebuffers(1, &fbo); glGenTextures(1, &tex); glGenRenderbuffers(1, &rbo);
	int L = 640 * facteur, H = 512 * facteur;
	glBindTexture(GL_TEXTURE_2D, tex); glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, L, H, 0, GL_RGBA, GL_UNSIGNED_BYTE, 0);
	glBindRenderbuffer(GL_RENDERBUFFER, rbo); glRenderbufferStorage(GL_RENDERBUFFER, GL_DEPTH24_STENCIL8, L, H);
	glBindFramebuffer(GL_FRAMEBUFFER, fbo); glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, tex, 0); glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_DEPTH_STENCIL_ATTACHMENT, GL_RENDERBUFFER, rbo);
	hw->context_reset();
	std::vector<unsigned char> px(L * H * 3);
	for(image_cour = 0; image_cour < n; image_cour++) {
		retro_run(); if(getenv("SUIVI") && image_cour % atoi(getenv("SUIVI")) == 0) { static time_t t0 = time(0); fprintf(stderr, "[image %d, %ld s]\n", image_cour, (long)(time(0) - t0)); }
		for(auto &p : prises) if(p.image == image_cour) {
			glBindFramebuffer(GL_READ_FRAMEBUFFER, fbo); glPixelStorei(GL_PACK_ALIGNMENT, 1); glReadPixels(0, 0, larg, haut, GL_RGB, GL_UNSIGNED_BYTE, px.data());
			FILE *f = fopen(p.f.c_str(), "wb"); fprintf(f, "P6 %u %u 255\n", larg, haut); for(int y = haut - 1; y >= 0; y--) fwrite(&px[y * larg * 3], 3, larg, f); fclose(f);
		}
	}
	fflush(0); _Exit(0);
}
