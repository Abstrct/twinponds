/* The web edition's engine: the snes9x libretro core, built to WebAssembly with
 * this shim around it (tools/web/build_core.sh). The page (web/play/tp.js) calls
 * tp_run once per SNES frame with the pad bits and reads back the picture, the
 * sound, work RAM (to know which screen is up) and battery SRAM (the records).
 * The same ROM runs inside, so the game is the one the cartridge plays.
 */
#include <emscripten.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include "libretro.h"

static unsigned fmt = RETRO_PIXEL_FORMAT_0RGB1555;
static uint32_t rgba[512 * 480];     /* RGBA bytes, little-endian words */
static unsigned fw = 256, fh = 224;
static int16_t abuf[4096 * 2];       /* one frame's stereo samples (~534) */
static unsigned alen;
static uint16_t pad[2];              /* the two controllers: bit n = retropad id n */
static void *rom;

static bool env(unsigned cmd, void *data) {
    switch (cmd) {
    case RETRO_ENVIRONMENT_SET_PIXEL_FORMAT:
        fmt = *(const unsigned *)data;
        return true;
    case RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY:
    case RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY:
        *(const char **)data = "/";
        return true;
    case RETRO_ENVIRONMENT_GET_CAN_DUPE:
        *(bool *)data = true;
        return true;
    default:
        return false;
    }
}

static void video(const void *data, unsigned w, unsigned h, size_t pitch) {
    if (!data) return;               /* a duped frame: keep the last one */
    if (w > 512) w = 512;
    if (h > 480) h = 480;
    fw = w; fh = h;
    for (unsigned y = 0; y < h; y++) {
        uint32_t *o = &rgba[y * w];
        if (fmt == RETRO_PIXEL_FORMAT_XRGB8888) {
            const uint32_t *s = (const uint32_t *)((const uint8_t *)data + y * pitch);
            for (unsigned x = 0; x < w; x++) {
                uint32_t p = s[x];
                o[x] = 0xFF000000u | (p & 0xFF) << 16 | (p & 0xFF00) | (p >> 16 & 0xFF);
            }
        } else {
            const uint16_t *s = (const uint16_t *)((const uint8_t *)data + y * pitch);
            for (unsigned x = 0; x < w; x++) {
                uint16_t p = s[x];
                uint32_t r, g, b;
                if (fmt == RETRO_PIXEL_FORMAT_RGB565) {
                    r = p >> 11 & 31; g = p >> 5 & 63; b = p & 31;
                    g = g << 2 | g >> 4;
                } else {
                    r = p >> 10 & 31; g = p >> 5 & 31; b = p & 31;
                    g = g << 3 | g >> 2;
                }
                r = r << 3 | r >> 2; b = b << 3 | b >> 2;
                o[x] = 0xFF000000u | b << 16 | g << 8 | r;
            }
        }
    }
}

static void audio1(int16_t l, int16_t r) {
    if (alen < 4096) { abuf[alen * 2] = l; abuf[alen * 2 + 1] = r; alen++; }
}
static size_t audiob(const int16_t *d, size_t frames) {
    size_t n = frames;
    if (alen + n > 4096) n = 4096 - alen;
    memcpy(&abuf[alen * 2], d, n * 4);
    alen += n;
    return frames;
}
static void poll(void) {}
static int16_t input(unsigned port, unsigned device, unsigned index, unsigned id) {
    (void)index;
    if (port > 1 || device != RETRO_DEVICE_JOYPAD) return 0;
    if (id == RETRO_DEVICE_ID_JOYPAD_MASK) return (int16_t)pad[port];
    return id < 16 ? (pad[port] >> id) & 1 : 0;
}

EMSCRIPTEN_KEEPALIVE uint8_t *tp_alloc(int n) { return malloc(n); }

/* the ROM bytes are at data (from tp_alloc); 1 = running */
EMSCRIPTEN_KEEPALIVE int tp_load(uint8_t *data, int size) {
    retro_set_environment(env);
    retro_init();
    retro_set_video_refresh(video);
    retro_set_audio_sample(audio1);
    retro_set_audio_sample_batch(audiob);
    retro_set_input_poll(poll);
    retro_set_input_state(input);
    retro_set_controller_port_device(0, RETRO_DEVICE_JOYPAD);
    retro_set_controller_port_device(1, RETRO_DEVICE_JOYPAD);
    rom = data;
    struct retro_game_info gi = { "twin_ponds.sfc", rom, (size_t)size, NULL };
    return retro_load_game(&gi) ? 1 : 0;
}

/* one SNES frame with these buttons held on each controller; returns the stereo sample count */
EMSCRIPTEN_KEEPALIVE int tp_run(int buttons, int buttons2) {
    pad[0] = (uint16_t)buttons;
    pad[1] = (uint16_t)buttons2;
    alen = 0;
    retro_run();
    return (int)alen;
}

EMSCRIPTEN_KEEPALIVE void tp_reset(void) { retro_reset(); }
EMSCRIPTEN_KEEPALIVE uint32_t *tp_video(void) { return rgba; }
EMSCRIPTEN_KEEPALIVE int tp_width(void) { return (int)fw; }
EMSCRIPTEN_KEEPALIVE int tp_height(void) { return (int)fh; }
EMSCRIPTEN_KEEPALIVE int16_t *tp_audio(void) { return abuf; }
EMSCRIPTEN_KEEPALIVE uint8_t *tp_wram(void) { return retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM); }
EMSCRIPTEN_KEEPALIVE uint8_t *tp_sram(void) { return retro_get_memory_data(RETRO_MEMORY_SAVE_RAM); }
EMSCRIPTEN_KEEPALIVE int tp_sram_size(void) { return (int)retro_get_memory_size(RETRO_MEMORY_SAVE_RAM); }
EMSCRIPTEN_KEEPALIVE double tp_sample_rate(void) {
    struct retro_system_av_info av;
    retro_get_system_av_info(&av);
    return av.timing.sample_rate;
}
EMSCRIPTEN_KEEPALIVE double tp_fps(void) {
    struct retro_system_av_info av;
    retro_get_system_av_info(&av);
    return av.timing.fps;
}
