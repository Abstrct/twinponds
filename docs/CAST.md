# The cast: who you can be

Players pick one of 24 people at sign-up ("KENJI, WHO ARE YOU?"). The looks come from the photographs: hats,
hair, beards, glasses, colours. **No real names, ever**; the board calls them STRAW HAT, SPECS, THE BUN and the player
types their own. Whoever you picked is who you are in every event, on the stands and at the bonfire.

The game is a present for the people in those photographs. When somebody picks the one who looks like them, they should
see *themselves* do a cannonball. That's the whole point of this work: the likeness has to survive at 14 pixels, tilted,
shouting, mid-air.

## The pieces

| Where | What |
|---|---|
| `tools/headkit.py` | a head as a small solid model, lit in flat steps, boiled to pixels, inked. Any turn, nod, tilt and size |
| `tools/cast.py` | the 24 people (`CAST`), what's on their hats (`pat`), `portrait(i)`, `TAGS`, `SHIRTS` |
| `tools/art_cast.py` | colour tables, the picker's portraits and small heads |
| `src/cast.s` | `player_who`, `player_flags`, `head_palette`, `who_palette`, `who_pick_free` (bank $80, `jsl`) |
| `tools/stands.py`, `src/stands.s` | all of them whole, 32x48 in one palette each: medal stands, menus, the bonfire; and the big winner |
| `tools/heads.py` | the faces on Polar Dive's reaction card: big, 24 different, eyes popping (`card`, `snapshot`) |
| `players + PL_WHO` | who each player is, 0-23. `cur_player` is whoever's up |

    python3 tools/cast.py out.png big          everybody's portrait
    python3 tools/cast.py out.png small 0,8,15 turned, shouting, from the side, from behind, small, big

## Drawing a head

    import cast, headkit as K
    cx, cy = K.place((16, 27), s=8.4, yaw=35, pitch=0, roll=-10)       # put the neck's pin on that pixel of the cell
    a = K.head(cast.CAST[i], s=8.4, yaw=35, pitch=0, roll=-10, face='yell', W=32, H=32, cx=cx, cy=cy, sun=(.5, .7, .5))

* `s` is pixels per unit; the skull is 2 units wide and about 2.4 tall, a straw brim 3.6 wide. `s=8.4` is a 17-pixel face.
* `yaw` 0 looks at you, 90 looks right, 180 is the back of the head. Look left by mirroring the sprite, not by drawing it.
* `pitch` + tips the crown toward you. `roll` turns it on the screen.
* `face`: grin smile smirk flat happy(eyes shut) blink yell laugh yell2(eyes shut) gulp oh ow puff. `None` = that
  person's own. Use their own look for standing about: it's half the likeness.
* `sun` is a direction in screen space (x right, y up, z toward you). Match your event's light.
* It returns palette slots 0-15, outlined. Results are cached in `build/cast_cache`, so only the first build is slow
  (a quarter second a head; use a process pool if you ask for hundreds).

Slots, the same for everybody:

    1 ink   2 3 4 5 skin, light to deep   6 7 8 hair   9 10 11 hat   12 trim   13 lens   14 white   15 glint

If something looks wrong at your size (a mouth that reads as a moustache, an eye lost under a brim), fix it **in your
own frames** first: draw over the pixels after `K.head` returns. If the kit itself is at fault, say so in your report
with a picture and the change you'd make. Don't edit `headkit.py`, `cast.py`, `cast.s` or anything else shared.

## The scheme

A head has fifteen colours of its own, so it's **its own sprite with its own OBJ palette**, laid over (or tucked behind)
the body you already have:

1. take the old hero's head out of the body frames; the neck, collar and shoulders stay;
2. for every frame, note where the neck's pin is and which head pose goes there;
3. draw the distinct poses for all 24 people into `HEADn_<EVENT>` banks (one person's set together, a fixed size, so
   `who * size` finds it);
4. at the start of a turn: `lda cur_player / ldy #slot / jsl head_palette`, and `player_palette` for the body. (Its skin
   and hair are now that person's: `who_body` in `cast.s` has the lot if you carry more tones.)
5. when the pose changes, send that head's tiles with the body's, and put its sprite down with the body's.

Skin on the body must be the *same colours* as the face. No seam at the neck, no head that lags its body by a frame, no
one-pixel jitter between them. If an arm or a racket passes in front of the face, it still has to.

**Bodies.** `jsl player_flags`, bit 0: this one keeps a shirt on. Wherever the old hero was bare-chested, those six wear
a tank top or tee in their sponsor's colour, with a plain, friendly, unsexy build; nothing changes in how they play. Do
it with colours if you can (give the torso its own slots), with a second set of frames if you must.

**Hats stay on.** In the pond, in the air, in the smoke. It's funnier and it's how you know who it is.

**Room.** Four megabytes is the limit. Your banks are in `snes.cfg`, 32 KB each:
`HEAD0-4_BADM  HEAD0-3_KITE  HEAD0-3_FIRE  HEAD0-4_DIVE  HEAD0-2_ARCH  HEAD0-1_PENNY  HEAD0_SUN  HEAD0-3_CER`.
Twenty-four people share them: 5 banks is 6.8 KB each. Distinct poses, not frames; quantise tilts; blank tiles needn't ship.

**The blank.** Uploads have to fit: see "The blank" in ART.md. Measure before and after; no new dropped frames.

**Everybody else.** The opponent, the friends round the fire, whoever's in the good chair next door: if it's cheap, let
them be cast members nobody's playing (`who_pick_free` finds one) rather than the strangers there now. If it isn't
cheap, leave them alone.

## Testing

`poke:players+29:HH` in a pt script (or in `ev` setup) makes player 1 number HH; do it before the event's card. Film at
least these: 00 STRAW HAT (widest), 05 BIG BEARD (chin over the chest), 0B PONYTAIL, 0C TOPKNOT (tallest), 0E CAMO CAP
(long hair), 12 MINT TOQUE, 17 SPF 100 (palest). Then a sheet of all 24 in your event's signature pose, at 3x.

## On the stands

`tools/stands.py` draws everybody whole: a cheer each (`LOOK`: the jump, the can, the wave, the point), four keys, a shrug
for no medal, two for shoulder-to-shoulder. A figure is 768 bytes, streamed to its slot when its pose changes, so eight
different people cost no more room than one. The slot is the sprite palette. `python3 tools/stands.py out.png` shows the
lot. Eight at once is the limit; past that, on a tie, they take turns.

## Changing somebody

Somebody's hat is wrong? Edit their line in `CAST` (tools/cast.py): `hat`, `hair`, `beard`, `specs`, `wear` and the colours,
light to dark. `python3 tools/cast.py out.png big 6` shows number 6. Then `make`: every screen and event follows.
