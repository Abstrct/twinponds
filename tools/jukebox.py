"""Dev helper: hear, record and measure the soundtrack without the game.
Builds a tiny ROM (build/jukebox/jukebox.sfc: src/audio.s, the sound data and
a main loop that takes orders from RAM) and runs it on the snes9x core in
build/emu, so it works whatever state the rest of the game is in.

    python3 tools/jukebox.py                    every song: 30 s to build/audio_preview/,
                                                the sfx reel, and the level table
    python3 tools/jukebox.py -s 60 menu fire    these songs (names or ids), 60 s each
    python3 tools/jukebox.py --full             whole loops, plus the bar after the seam
    python3 tools/jukebox.py --sfx loon chomp   just these effects
    ... --gram                                  a notegram PNG next to each WAV"""
import argparse
import ctypes as C
import os
import re
import subprocess
import sys
import wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BUILD = os.path.join(ROOT, 'build')
CORE = os.path.join(BUILD, 'emu', 'snes9x', 'libretro', 'snes9x_libretro.dylib')
RATE = 32040
FPS = 60.0988

STUB = r'''
.p816
.smart -
.include "globals.inc"
.export spc_blob, spc_blob_end, pitch_table, music_data, song_table, instruments
.segment "ZEROPAGE"
music_on: .res 1
.segment "MAILBOX"
box_song: .res 1            ; $FF nothing, $FE stop, else play it
box_sfx:  .res 1            ; $FF nothing, else play it
box_res:  .res 1            ; $FF nothing, else sfx_result
box_line: .res 2            ; scanline the last tick ended on, and the latest yet
.segment "CODE"
start:
    sei
    clc
    xce
    jml @hi
@hi:
    AXY16
    ldx #$1FFF
    txs
    lda #$0000
    tcd
    A8
    phk
    plb
    lda #$80
    sta INIDISP
    stz NMITIMEN
    ldx #$1EFF
@clr:
    stz $00,x
    dex
    bpl @clr
    lda #$FF
    sta box_song
    sta box_sfx
    sta box_res
    jsl audio_init
@frame:
    lda RDNMI
    bmi @frame
@w:
    lda RDNMI
    bpl @w
    lda box_song
    cmp #$FF
    beq @nosong
    cmp #$FE
    bne @play
    jsl music_stop
    bra @did
@play:
    jsl music_play
@did:
    lda #$FF
    sta box_song
@nosong:
    lda box_sfx
    cmp #$FF
    beq @nosfx
    jsl sfx_play
    lda #$FF
    sta box_sfx
@nosfx:
    lda box_res
    cmp #$FF
    beq @nores
    jsl sfx_result
    lda #$FF
    sta box_res
@nores:
    jsl audio_tick
    lda SLHV                ; how long did that take?
    lda $213D
    xba
    lda $213D
    and #$01
    xba
    A16
    sec
    sbc #225                ; lines since vblank began
    bpl @pos
    clc
    adc #262
@pos:
    A8
    sta box_line
    cmp box_line+1
    bcc @frame
    sta box_line+1
    jmp @frame
irq: rti
.segment "AUDIO"
spc_blob:    .incbin "spc_blob.bin"
spc_blob_end:
pitch_table: .incbin "pitch.bin"
instruments: .incbin "instruments.bin"
song_table:  .incbin "songs.bin"
.segment "MUSIC"
music_data:  .incbin "music.bin"
.segment "HEADER"
    .byte "TWIN PONDS JUKEBOX   ", $20, $00, $08, $00, $01, $00, $00
    .word $FFFF, $0000
    .word 0, 0, .loword(irq), .loword(irq), .loword(irq), .loword(irq), 0, .loword(irq)
    .word 0, 0, .loword(irq), 0, .loword(irq), .loword(irq), .loword(start), .loword(irq)
'''

CFG = '''
MEMORY {
    ZP:   start = $000000, size = $0100, type = rw, define = yes;
    BOX:  start = $000100, size = $0010, type = rw;
    RAM:  start = $000200, size = $1C00, type = rw;
    R0:   start = $808000, size = $8000, type = ro, file = %O, fill = yes, fillval = $FF;
    R1:   start = $818000, size = $8000, type = ro, file = %O, fill = yes, fillval = $FF;
    R2:   start = $828000, size = $8000, type = ro, file = %O, fill = yes, fillval = $FF;
    R3:   start = $838000, size = $8000, type = ro, file = %O, fill = yes, fillval = $FF;
}
SEGMENTS {
    ZEROPAGE: load = ZP, type = zp;
    MAILBOX:  load = BOX, type = bss;
    BSS:      load = RAM, type = bss;
    CODE:     load = R0, type = ro;
    RODATA:   load = R0, type = ro, optional = yes;
    HEADER:   load = R0, type = ro, start = $80FFC0;
    AUDIO:    load = R1, type = ro;
    MUSIC:    load = R2, type = ro;
}
'''


def make_rom():
    d = os.path.join(BUILD, 'jukebox')
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, 'stub.s'), 'w') as f:
        f.write(STUB)
    with open(os.path.join(d, 'jukebox.cfg'), 'w') as f:
        f.write(CFG)
    objs = []
    for src in (os.path.join(d, 'stub.s'), os.path.join(ROOT, 'src', 'audio.s')):
        o = os.path.join(d, os.path.basename(src)[:-2] + '.o')
        subprocess.check_call(['ca65', '--cpu', '65816', '-s', '-I', os.path.join(ROOT, 'src'), '-I', BUILD,
                               '--bin-include-dir', BUILD, '-o', o, src])
        objs.append(o)
    rom = os.path.join(d, 'jukebox.sfc')
    subprocess.check_call(['ld65', '-C', os.path.join(d, 'jukebox.cfg'), '-m', os.path.join(d, 'map.txt'), '-o', rom] + objs)
    return rom


class GameInfo(C.Structure):
    _fields_ = [('path', C.c_char_p), ('data', C.c_void_p), ('size', C.c_size_t), ('meta', C.c_char_p)]


class Player:
    """The jukebox ROM on the libretro core: play(), sfx(), run() -> samples."""

    def __init__(self, rom):
        self.lib = lib = C.CDLL(CORE)
        self.chunks = []
        ENV = C.CFUNCTYPE(C.c_bool, C.c_uint, C.c_void_p)
        VID = C.CFUNCTYPE(None, C.c_void_p, C.c_uint, C.c_uint, C.c_size_t)
        AUD = C.CFUNCTYPE(None, C.c_int16, C.c_int16)
        AUB = C.CFUNCTYPE(C.c_size_t, C.c_void_p, C.c_size_t)
        POL = C.CFUNCTYPE(None)
        INP = C.CFUNCTYPE(C.c_int16, C.c_uint, C.c_uint, C.c_uint, C.c_uint)

        def env(cmd, data):
            if cmd == 3 and data:               # can dupe frames
                C.cast(data, C.POINTER(C.c_bool))[0] = True
                return True
            return cmd == 10                    # any pixel format

        def batch(d, n):
            self.chunks.append(C.string_at(d, n * 4))
            return n
        self.keep = [ENV(env), VID(lambda *a: None), AUD(lambda l, r: None), AUB(batch), POL(lambda: None),
                     INP(lambda *a: 0)]
        for name, cb in zip(('environment', 'video_refresh', 'audio_sample', 'audio_sample_batch', 'input_poll',
                             'input_state'), self.keep):
            getattr(lib, 'retro_set_' + name)(cb)
        lib.retro_init()
        self.rom = open(rom, 'rb').read()
        info = GameInfo(rom.encode(), C.cast(C.c_char_p(self.rom), C.c_void_p), len(self.rom), None)
        lib.retro_load_game.restype = C.c_bool
        assert lib.retro_load_game(C.byref(info)), 'the core refused the ROM'
        lib.retro_get_memory_data.restype = C.c_void_p
        self.ram = C.cast(lib.retro_get_memory_data(2), C.POINTER(C.c_uint8))
        self.run(120)                           # the upload

    def run(self, frames):
        self.chunks = []
        for _ in range(int(frames)):
            self.lib.retro_run()
        return np.frombuffer(b''.join(self.chunks), '<i2').reshape(-1, 2)

    def play(self, song):
        self.ram[0x100] = song

    def stop(self):
        self.ram[0x100] = 0xFE

    def sfx(self, n):
        self.ram[0x101] = n

    def result(self, n):
        self.ram[0x102] = n


def ids(prefix):
    text = open(os.path.join(ROOT, 'src', 'globals.inc')).read()
    return {m.group(1).lower(): int(m.group(2)) for m in re.finditer(r'^%s_(\w+)\s*=\s*(\d+)' % prefix, text, re.M)}


def save(path, pcm):
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm.astype('<i2').tobytes())


def k_weight(x):
    """Roughly BS.1770: high-pass at 60 Hz, a 4 dB shelf above 1.5 kHz."""
    n = len(x)
    F = np.fft.rfft(x, axis=0)
    f = np.fft.rfftfreq(n, 1 / RATE)
    H = (f / 60) ** 2 / (1 + (f / 60) ** 2) * (1 + .585 * (f / 1500) ** 2 / (1 + (f / 1500) ** 2))
    return np.fft.irfft(F * H[:, None], n, axis=0)


def levels(pcm):
    """-> peak (of 32768), loudness in dB (gated), DC offset."""
    x = pcm.astype(float) / 32768
    if not len(x):
        return 0, -99, 0
    y = k_weight(x)
    w = RATE // 5
    n = max(1, len(y) // w)
    p = np.array([(y[i * w:(i + 1) * w] ** 2).sum(axis=1).mean() for i in range(n)]) + 1e-12
    gate = p > p.max() / 100
    return np.abs(x).max(), 10 * np.log10(p[gate].mean()), x.mean()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('names', nargs='*')
    ap.add_argument('-s', '--secs', type=float, default=30)
    ap.add_argument('--full', action='store_true')
    ap.add_argument('--sfx', nargs='*')
    ap.add_argument('--gram', action='store_true')
    ap.add_argument('--out', default=os.path.join(BUILD, 'audio_preview'))
    a = ap.parse_args()
    sys.path.insert(0, HERE)
    import audio
    import songs
    audio.build()
    rom = make_rom()
    os.makedirs(a.out, exist_ok=True)
    S = songs.all_songs()
    song_ids = ids('SONG')
    want = a.names or ([] if a.sfx is not None else list(song_ids))
    p = Player(rom)
    print('%-22s %6s %6s %7s %7s' % ('', 'secs', 'peak', 'loud dB', 'dc'))
    for w in want:
        n = int(w) if w.isdigit() else song_ids[w.lower()]
        s = S[n]
        total = s.frames()[-1]
        if s.loop is None:
            fr = total + 30
        elif a.full:
            fr = total + 200
        else:
            fr = a.secs * FPS
        p.run(30)
        p.play(n)
        pcm = p.run(fr)
        name = '%02d_%s' % (n, re.sub(r'[^a-z0-9]+', '_', s.name.lower()).strip('_'))
        path = os.path.join(a.out, name + '.wav')
        save(path, pcm)
        print('%-22s %6.1f %6.3f %7.1f %7.4f   loop %.1f s' % ((name[:22], len(pcm) / RATE) + levels(pcm) + (total / FPS,)))
        if a.gram:
            subprocess.check_call([sys.executable, os.path.join(HERE, 'notegram.py'), path, path[:-4] + '.png'])
    p.stop()
    p.run(30)
    if a.sfx is not None or not a.names:
        reel = []
        _, frames = audio.sfx_tables()
        for name in (a.sfx or audio.SFX_NAMES):
            name = name.upper()
            p.sfx(audio.SFX_ID[name])
            pcm = p.run(frames[name] + 40)
            reel.append(pcm)
            print('%2d %-19s %6.2f %6.3f %7.1f %7.4f' % ((audio.SFX_ID[name], name, frames[name] / FPS) + levels(pcm)))
        save(os.path.join(a.out, 'sfx_reel.wav'), np.concatenate(reel))


if __name__ == '__main__':
    main()
