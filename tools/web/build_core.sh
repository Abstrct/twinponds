#!/bin/sh
# Builds the web edition's engine, web/play/core.js + core.wasm: the snes9x
# libretro core and tools/web/core.c, compiled with Emscripten.
#   make webcore      (needs emcc: brew install emscripten)
# The output is committed, so the Pages build doesn't need Emscripten.
set -e
SRC=build/emu/snes9x-src
REV=fae2fea08f74180759ef540ee94259213f503480    # libretro/snes9x, 2026-09-19
if [ ! -d "$SRC" ]; then
    git clone https://github.com/libretro/snes9x.git "$SRC"
fi
git -C "$SRC" fetch -q --depth 1 origin "$REV" 2>/dev/null || true
git -C "$SRC" checkout -q "$REV"

OBJ=build/webcore
mkdir -p "$OBJ"
FLAGS="-O3 -DNDEBUG -D__LIBRETRO__ -DSTATIC_LINKING -DHAVE_STDINT_H -fno-strict-aliasing
  -Wno-everything -I$SRC/libretro -I$SRC/libretro/libretro-common/include -I$SRC -I$SRC/apu -I$SRC/apu/bapu"

C="c4emu msu1 zipfile srtc obc1 bsflash tile bsx spc7110 fxemu sdd1 seta sa1hw dsp filter/snes_ntsc"
CXX="apu/apu apu/bapu/dsp/sdsp apu/bapu/smp/smp apu/bapu/smp/smp_state cheats2 clip controls cpu
  cpuexec cpuops crosshairs dma gfx globals loadzip memmap ppu sa1 sa1cpu snapshot sha256 bml
  fscompat libretro/libretro"
COMMON="compat/compat_posix_string compat/compat_strcasestr compat/compat_snprintf compat/compat_strl
  compat/fopen_utf8 encodings/encoding_utf encodings/encoding_deflate file/file_path file/file_path_io streams/file_stream
  streams/file_stream_transforms string/stdstring time/rtime vfs/vfs_implementation file/retro_dirent"

objs=""
for f in $C; do
    o="$OBJ/$(echo "$f" | tr / _).o"
    [ "$o" -nt "$SRC/$f.c" ] || emcc $FLAGS -c "$SRC/$f.c" -o "$o"
    objs="$objs $o"
done
for f in $COMMON; do
    o="$OBJ/rc_$(echo "$f" | tr / _).o"
    [ "$o" -nt "$SRC/libretro/libretro-common/$f.c" ] || emcc $FLAGS -c "$SRC/libretro/libretro-common/$f.c" -o "$o"
    objs="$objs $o"
done
for f in $CXX; do
    o="$OBJ/$(echo "$f" | tr / _).o"
    [ "$o" -nt "$SRC/$f.cpp" ] || em++ $FLAGS -std=c++14 -c "$SRC/$f.cpp" -o "$o"
    objs="$objs $o"
done
emcc $FLAGS -c tools/web/core.c -o "$OBJ/shim.o"

mkdir -p web/play
em++ -O3 $objs "$OBJ/shim.o" -o web/play/core.js \
    -sMODULARIZE=1 -sEXPORT_NAME=TPCore -sENVIRONMENT=web \
    -sALLOW_MEMORY_GROWTH=1 -sINITIAL_MEMORY=33554432 -sFILESYSTEM=0 \
    -sEXPORTED_RUNTIME_METHODS=HEAPU8,HEAP16,HEAPU32 \
    -sEXPORTED_FUNCTIONS=_malloc,_free
ls -l web/play/core.js web/play/core.wasm
