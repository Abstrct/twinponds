# Twin Ponds - SNES build
#   make        build twin_ponds.sfc
#   make run         play it in its own window
#   make web         put it on the website
#   make clean

ROM  := twin_ponds.sfc
SRC  := $(wildcard src/*.s)
OBJ  := $(patsubst src/%.s,build/obj/%.o,$(SRC))
INC  := $(wildcard src/*.inc)
PY   := $(wildcard tools/*.py)
ART  := $(wildcard art/src/*.png) $(wildcard art/photos/*.py) $(wildcard art/photos/plates/*.png)
SND  := $(wildcard tools/sounds/*.wav)

all: $(ROM)

build/assets.stamp: $(PY) $(SND) $(ART) $(wildcard src/card_*.inc)
	python3 tools/build.py
	@touch $@

build/modecheck.stamp: $(SRC) $(INC) tools/modecheck.py
	@mkdir -p build
	python3 tools/modecheck.py
	@touch $@

build/obj/%.o: src/%.s $(INC) build/assets.stamp build/modecheck.stamp
	@mkdir -p build/obj
	ca65 --cpu 65816 -s -I src -I build --bin-include-dir build -o $@ $<

$(ROM): $(OBJ) snes.cfg tools/fixsum.py
	ld65 -C snes.cfg -o $@ -m build/map.txt -vm --dbgfile build/twin_ponds.dbg $(OBJ)
	python3 tools/fixsum.py $@

# keeps build/emu (the snes9x core) and build/pt (harness sessions, frozen panels, findings)
clean:
	find build -mindepth 1 -maxdepth 1 ! -name emu ! -name pt -exec rm -rf {} +
	rm -f $(ROM)

distclean:
	rm -rf build $(ROM)

.PHONY: all clean distclean web webart webcore app run

# play it: native window around the locally built snes9x libretro core
CORE := build/emu/snes9x/libretro/snes9x_libretro.dylib

build/player: tools/player/player.m
	clang -O2 -fobjc-arc -Wno-deprecated-declarations -I build/emu/snes9x/libretro \
		-framework Cocoa -framework AudioToolbox -framework GameController -o $@ $<

APP := build/Twin Ponds.app

app: $(ROM) build/player
	@mkdir -p "$(APP)/Contents/MacOS" "$(APP)/Contents/Resources"
	cp build/player "$(APP)/Contents/MacOS/Twin Ponds"
	cp $(CORE) "$(APP)/Contents/Resources/snes9x_libretro.dylib"
	cp $(ROM) "$(APP)/Contents/Resources/twin_ponds.sfc"
	cp tools/player/Info.plist "$(APP)/Contents/Info.plist"

# the website (web/, twinponds.love): puts this build's game on it. GitHub Actions puts web/ online.
web: $(ROM)
	cp $(ROM) web/$(ROM)
	mkdir -p web/music && for f in soundtrack/*.m4a; do b=$${f##*/}; cp "$$f" "web/music/$${b%% *}.m4a"; done
	python3 tools/web/gamedata.py $(ROM) web/play/game.json
	python3 tools/web/check.py

# its pictures, painted with the game's own kit
webart:
	python3 tools/web/pictures.py

# its emulator (snes9x as WebAssembly): only when tools/web/core.c changes
webcore:
	sh tools/web/build_core.sh

run: app
	open "$(APP)"

.PHONY: run app

# playtest harness (tools/pt): golden scenes, fuzzing, bot balance, presentation lint, human curves
qa: $(ROM)
	python3 tools/pt/pt.py golden check
	python3 tools/pt/pt.py fuzz -n 12 -f 36000
	python3 tools/pt/pt.py balance -n 6
	python3 tools/pt/pt.py lint
	for e in badm arch fire kite penny dive sun; do python3 tools/pt/pt.py curve $$e -n 6; done

.PHONY: qa
