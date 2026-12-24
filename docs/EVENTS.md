# Building a Twin Ponds event

Twin Ponds is an SNES game: seven summer-games events at a cabin with two ponds, played hot-seat
by 1–12 friends on the May long weekend. It is the spiritual successor to *California Games*.
**Silly, warm, instantly readable, and genuinely fun to get good at.** Every event is one screen of
rules a tipsy friend gets in five seconds, plus tricks someone will still be finding in an hour.

## What you own

Event `X` (badm arch fire kite penny dive sun) is these files and nothing else:

| File | What |
|---|---|
| `src/ev_X.s` | the event (segment `EV_X`, 32 KB of code/data), and its `.incbin`s in `GFX_X` / `GFX2_X` (32 KB each) |
| `src/card_X.inc` | every string and number the shared cards show for it (below) |
| `tools/art_X.py` | builds its graphics into `build/` (`build()` returns a printable summary) |
| `tools/pt/policies_X.py` | its bots: POLICIES, DEFAULTS, CURVE |
| `src/X_*.inc` | optional extra files of your own |

Never edit a shared file. If the engine needs a change, say so in your report with the exact diff.
Work in **your own copy** of the project (your brief says where) and copy only your files back when
they build and play.

## The contract

`src/ev_penny.s` as you find it is a stub showing the frame. An event is one far routine:

1. `ENTER_BANK` (DB = your bank), load the scene during forced blank (`jsl ppu_off`, `jsl set_mode1_defaults`,
   `VLOAD`, `PLOAD`), set `tm_sh` etc.
2. `jsl event_card` (intro card; it fades in over your scene), `jsl event_countdown` (3-2-1-GO).
   Look at a reference event for the exact order, and for how it redraws after the card and starts its song.
3. Play loop: `jsl wait_frame` each frame; if `ev_giveup` is set, end with `ev_fail` 3.
   START-pause and CALL IT A DAY are the engine's.
   `resumed` is 1 on the frame play picks up after a pause: what was held has been let go, don't read it as a release.
   `night` is a word that changes per match (never 0; fixed in the demo): xor it into your seed so no two nights are alike.
4. End: show the result in the scene for a beat (never cut to the card on the same frame), then set
   `ev_score` (0–9999), `ev_fail` (0 finished, 1 your own fail, 2 time, 3 gave up, 4 idle: 10–12 s without input),
   `ev_break` = base, bonus, penalty (words; base+bonus-penalty = score, not below 0), `ev_style` = 5 words summing
   to the bonus word, `ev_stat` = 4 words. `jsl score_card`, `plb`, `rtl`.

Rules every event keeps:

- **Turn length 45–90 s.** One player per turn on pad 1; the same course/seed for every player in a match (`EV_SEED`
  fixed at the start from your own constant, helpers in `evcommon.inc`), so results are fair.
- **Score scale:** no skill (idle, mashing, holding a button) < 400. First-timer who read the card 800–1500. Decent
  1500–2500. Skilled 2500–4500. Superhuman may pass 5000. Points must come from doing the fun thing well.
- **No lag:** `lag` must not grow during play (check with the harness). OAM: 128 sprites, 32 per line. DMA budget:
  use `dma_queue`, at most ~4 KB a frame with everything.
- **60 fps feel:** input answered on the next frame, 8.8 fixed point movement, acceleration, squash, hit-stop (2–5
  frames), little screen shakes, particles, a sound on everything. Anticipation and follow-through on every animation.
- **Readable first:** a big clear player, one thing to look at, HUD in the top text rows 1–2 (keep 8 px clear of
  screen top/bottom), at most ~8 numbers' worth of HUD. Never print text over the action: callouts go on row 5 or so
  in a clear area. Colour is never the only cue.
- **One HUD:** row 1 `TIME nn` (or `DIVE 1/3`) from column 1, `SCORE` at column 21, its number ending in column 30; row 2 the
  meter and a second readout. The number is the true running total: a loss comes off it at once, with a small red `-50`.
- **Callouts and coaching go on cedar:** `txt_strip` / `txt_strip_off` (see docs/ART.md).
- **Anything longer than a second is skippable** with A, except the first time it is seen.
- **Whose pad:** `pad1` is always the player whose turn it is, whichever port they're on (`pad_claim`), and `pad` / `pad_new`
  carry only theirs while the event runs. `pad2` is the other controller. `turn_i` is how many have gone before in this event;
  `cur_player` no longer says who is first.
- **The end:** call `score_card` with the scene as it is. The card drops in over it and hides the text and sprites itself.
- **Two people playing:** if a friend joins in on pad 2, set `ev_guest`. The score still counts tonight, but it stays off the
  cabin wall (`rec_insert`), which is for one pair of hands.
- **Coach the first 10 seconds:** short popups telling a newcomer the next button, only until they've done it.
- **Secrets:** 1–3 tricks that aren't on the card. Named moves call `jsl trick_seen` with their callout.
- **Failure is funny.** Falling, coughing, belly-flopping get the best animations.
- The friends are friends: funny, affectionate, never mean. No real person's likeness. No crude or sexual jokes,
  no swearing beyond "damn". Beer and smokes are props, never the point.
- Pad: A is always the main verb. B/X/Y as on the card. Say it on the event's sign in one word a button (`KEYS` in `tools/art_cards.py`); coach the rest during play.

## Reference code (read-only)

The engine and its seven finished events live in `~/Documents/toronto-games` (an earlier game by the
same person). **Never write there.** Its `src/ev_*.s`, `tools/art_*.py`, `tools/pt/policies_*.py` are the best examples:

- `ev_bike.s` (smallest, scrolling, entities), `ev_cops.s` (side-on running, jumping, beer meter, callouts),
  `ev_park.s` (top-down characters, throwing, dog AI), `ev_subway.s` (balance/sway, trick scoring),
  `ev_sail.s` (wind, water, HDMA tricks), `ev_parking.s` (one precise act judged, replays, verdicts).

Copy techniques, not content. Twin Ponds must not look or read like Toronto.

Engine in short: `src/globals.inc` (all routines, SFX_ and SONG_ ids), `src/macros.inc`, `src/vars.s` (comments on the
result rules), `src/ppu.s`, `src/text.s`, `src/evcommon.inc`, `src/cards.s` (event_popup and friends).
VRAM word map: BG tiles $0000 (1024), text tiles $4000, BG3 map $4800, BG1 map $5000 (64x32), BG2 map $5800,
OBJ tiles $6000 (512, 8x8 + 16x16 sprites). Mode 1 with BG3 text on top. A8/XY16 is the resting state; `tools/modecheck.py`
checks register widths at build time. HDMA ch 7 = sky (colour 0), 4 = cards, 6 and 5 free for you. Your state lives in
`ev_ram` (2 KB); don't add BSS.

CGRAM: BG palettes 0–7 (0–1's first colours are BG3 text: use palettes 2–7 for BG1/BG2 pictures), OBJ palettes 0–7.
Palette 0 of OBJ is the player: `player_palette` (A = player, Y = OBJ palette) patches colours 2–4 (skin/hair) and 5–7
(sponsor jersey). Athletes use the shared layout: 1 outline 2 skin 3 skin shade 4 hair 5 top/trunks 6 shade 7 accent
8 pants 9 pants shade 10 white 11 shoes 12 yellow 13 dark yellow 14 light grey 15 grey.

## Art direction

Real place, real light. Backdrops are **painted from the family's own photos** (already converted to scenery with no
people in it: `art/src/*.png`), brushed and dithered into 15-colour palettes; characters are chunky cartoon people with a
one-pixel dark outline that pop off them. See `art/concept/*.png` (your event has a mock frame there: match its framing or
beat it), the title (`tools/art_title.py`) and the ceremony (`tools/art_ceremony.py`), which are finished examples.

- `tools/paint.py`: `paint(name, crop, size, brush, sat=, con=, bri=, tint=)` → painted picture; `fit_tiles(img, npal, dither)` →
  palettes per tile; `reduce_tiles(ix, lab, pals, budget)` → fits a tile budget by merging lookalikes; `convert(...)` → map;
  `render(...)` for a preview. Draw foreground, ground, props on top with ImageDraw before fitting: a photo alone isn't a
  playfield. Keep the play area calm (low contrast) and the edges rich.
- `tools/figure.py`: `person(sheet, x, y, w, h, POSES[...], rot, scale, shirt=, hat=, item=, ...)`: every human in the game
  comes from here so the gang looks like one gang. Add poses in **your own** art file as dicts; don't edit figure.py.
  Use 48–64 px tall for a side-view hero. Give each move at least 3–4 frames.
- `tools/sprites.py` `Sheet` → metasprites (`ms_name`, `MS_NAME_BASE`) drawn with `oam_meta`; see art_ceremony.py.
- Look at your art often: write previews, open them, and be hard on yourself. Nothing may look like programmer art.
  Water moves, flies buzz, trees sway, somebody in the background has a beer.

## Sound

SFX and songs are listed in `globals.inc`; `SFX SFX_CHOMP` plays one. Your song is `SONG_X`.

## The card file (`src/card_X.inc`)

Already filled in with a first draft; tune it to what you build. Every string is ASCII capitals, digits and
`! ? . , ' - + : / % & $`. Limits are in the comments (goal ≤ 27 characters, notes ≤ 26 a line).

- The sign before each turn is drawn whole by `tools/art_cards.py`: the event's name (`NAME`), its goal (read from
  `X_goal` here) and its controls (`KEYS`: a line from each button to its word). Change controls there.
- Its title picture is `art/photos/plates.py` + `EVENTS` in `art/photos/album.py`, shown by `gallery.s event_plate`.
- `X_base/bonus/pen`: the three sum rows; `X_rb/rn/rp` (finished) and `X_fb/fn/fp` (failed) = optional grey words after
  them (label of a string, or 0). `X_note1..4`: why a failed run scored what it did. `X_STILL`/`X_still`: the line when
  nothing was earned (bit n = ev_fail n).
- `X_stat0..3`: ev_stat labels; `X_PICK`/`X_PICKF`: the two shown after a finish / a failure. `X_OF`: 1 = print as
  "N OF ev_stat3".
- `X_KEEP/KEEPF/MUST`, `X_PCOUNT/PRATE`, `X_BSFIX/BSRATE/bslab`, `X_PARTSTAT/PARTNEED/part`: extra lines and itemised sums;
  read `cards.s` where they're used before turning one on.
- `X_sty0..4`: names of the ev_style sources, `X_styo` for the rest.
- `X_DEMOROW`, `X_TRICKROW`: text rows the attract demo's banner and trick callouts use; keep your HUD off them.
- `X_records`: five ghost scores, best first (the kite's are 3600, 2900, 2200, 1600, 1000). First = something a very good player beats once in a while,
  and it is the solo gold mark for good (silver is the third ghost's score, bronze the fifth's), however high the record climbs.
  Aim for expert hands to beat the first about one run in ten.

## Playing it: the harness

`tools/pt/README.md`. The loop is: build, play, look, fix. `make` builds; then:

```
python3 tools/pt/pt.py new s1 X                          # first frame of control
python3 tools/pt/pt.py do s1 "hRIGHT w20 pA w10 s:shot film:move:12:4 state"
python3 tools/pt/pt.py bot X                              # bots: score spread
python3 tools/pt/pt.py curve X                            # your CURVE bot at human reaction times
python3 tools/pt/pt.py lint X intro:X                     # text overflow, sprites over text
python3 tools/pt/pt.py fuzz -n 6 -f 6000
```

Open every PNG with the Read tool and look at it. A bot that reads `ev_ram` and plays well is worth
writing early: it proves the event can be won, records the attract demo and measures difficulty.

## Done means

- `make` clean, `modecheck` 0 mismatches, lint clean, no lag growth in play.
- idle / hold / mash bots < 400; your skilled bot at 15 frames' latency 2500–4500; the curve rises with skill.
- Every `ev_fail` path, the give-up path, and all four card layouts seen in screenshots.
- A film of ordinary play looks good enough to be the box art.
- Your files copied back to the project, and nothing else touched.
- Report (≤ 350 words): what it plays like, controls, secrets, bot scores, ev_stat meanings, sizes, known weak spots,
  engine changes wanted.
