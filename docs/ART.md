# The art standard

The user's bar: **someone who does pixel art for a living should be impressed.** Take the time. "Good for generated
art" is a fail. References studied: Secret of Mana, A Link to the Past, Donkey Kong Country, Yoshi's Island, Pilotwings
(title screens), and Raymond Schlitter's Pixelblog 15 (plants) and 62 (landscapes). Learn from them, copy nothing.

## What separates those from ours

1. **One light, one time of day.** Decide where the sun is; every form has a lit side, a shade side and a cast shadow
   on whatever is behind and under it. Roof eaves, railings, chairs, people and trees all throw shadows.
2. **Hue-shifted ramps.** Shadows go cool and rich (blue, violet, teal), lights go warm (yellow, cream). Never the same
   hue darkened. Brown bark shades to plum; grass shades to blue-green and lights to yellow. 4-5 steps per material,
   colours shared between materials so the picture holds together.
3. **Clusters, never confetti.** No lone pixels except a deliberate glint. Leaves are clumps with a readable edge: a
   dark mass, a mid mass, a few lit clumps on the sun side, sky holes. Reuse similar cluster shapes at a consistent
   scale. Random per-pixel noise (gravel, grass, foliage) is the first thing an expert will spot.
4. **Skies are bands with streaks**, not checkerboard. Break the edge between two bands with long horizontal dashes.
   Ordered dither only for a small glow, if at all.
5. **Depth in planes.** Near: darkest darks, strongest contrast, biggest clusters. Each plane back: less contrast,
   closer to the sky's hue, smaller and simpler clusters. The furthest is a flat silhouette.
6. **Silhouettes first.** Fill any sprite with black: is the pose clear? Exaggerate until it is. No cones for conifers,
   no circles for bushes, no evenly spaced anything.
7. **Outlines are chosen.** Characters: dark coloured outline (never pure black), lighter or dropped on the lit side,
   interior lines in the local shade. Backgrounds: mostly no outline, shapes separate by value.
8. **No banding, no pillow shading, no jaggies.** Shade follows the light, not the edge. Curves have steps that grow and
   shrink evenly (4,3,2,1,1,2,3...), and straight slopes use a regular step (2:1, 3:1).
9. **A focal point and a frame.** One brightest, most saturated, most detailed place, where the player should look. Dark
   foreground shapes at the edges push the eye in. Gameplay sprites must win against the backdrop: calm, lower-contrast
   areas where things fly.
10. **Pixels all one size.** Nothing scaled, rotated or blurred in the shipped art unless you clean it up by hand after.

## Animation

- Keys first: anticipation, contact, follow-through, settle. Hold keys, snap between them; vary the frame times.
- Things have weight: squash on landing, stretch in flight, cloth, hair, ears and tails arrive late.
- Feet that are planted don't slide. Volumes don't wobble between frames. Outlines don't boil.
- Idle life everywhere: blinks, a tail, a flag, a ripple. Different periods, so nothing marches in step.
- Fire, water and smoke loop without a visible reset. Water moves mostly sideways, in dashes that break and rejoin.
- Check back-to-back frames: `film:NAME:16:1`. Flicker, one-frame gaps, popping, sorting errors and tearing are bugs.

## How to work

Rough it in end to end, then spend most of your time looking. Render at 3-4x **and at 1x**, put it beside a reference
of the same subject in your head, name the worst thing, fix it, look again. If it's still off after two or three tweaks,
throw it out and redraw it. Hand-authored pixel clusters (ASCII stamps in your art script) beat procedural noise.

## Tools that already meet the bar (use them)

- `tools/px.py`: `Canvas` paints in material + light level, so cast shadows are "n levels down" and one drawing has day
  and night palettes. `leaves()` builds leaf masses from hand-drawn clumps, `conifer()` builds spruces and cedars from
  boughs, `bands()` makes streaked skies and water, `spread()` scatters without clumping, `TUFT` is grass.
- `tools/scene.py`: the A-frame. `cabin(w, h, ground_y, mode, chairs, front, frame, low, layer)`. The reference for
  light, wood, shingles, chairs and ground.
- `tools/paint.py`: `fit_tiles(..., exact=True, iters=30)` keeps drawn colours exact (the default averages them and
  turns reds to mud). `few_colours(img, k)` first pulls a scene into k shared colours. Give areas with their own look
  (water, sky) their own palette by fitting them separately on a tile boundary.
- See `build/preview/title.png` after `python3 tools/art_title.py` for the finished standard.

## The boards (every menu, card and table)

One family of cedar signs. `tools/art_cards.py` draws the seven control signs and the shared big letters; they take turns
in the 2 KB of VRAM behind the text map (`$4C00`, tiles 384-511), so `cards.s sign_done` / `big_back` put the letters back.
(The campfire keeps smoke tiles there: `fire_gap`.) In code: `BIGC row, pal, label` for a heading inside a box,
`PLATE row, label` for a nameplate over a box's top edge, `ROPES` to hang it, `PLANKS` last, to turn the empty rows into
joints. The people are the cast (`tools/stands.py`, docs/CAST.md): `cast_load` with the screen off, `stand_palette` for their colours, then `cast_put` each frame.
A player keeps one character from sign-up to the podium.
For 2-4 players the winner of a table stands beside it twice the size (`stands.py` `hero_body` and `hero_head`, `cards.s hero_*`).

Words over scenery never float: `txt_strip` (ptr0 = the string, 28 letters at most, X = row*32, A = attribute) puts them
on a strip of cedar, `txt_strip_off` takes it away. The strip's edges sit in the text cells just above and below it (tiles
225-228, only where those cells are empty), so take strips down with `txt_strip_off`, not by writing spaces over them.

## The title screen

The A-frame is the star: it fills the middle of the screen with its peak tucked between TWIN and PONDS. No pond.

- `tools/aframe.py` paints it (256 x 224) from the proportions of the real building; `python3 tools/art_title.py` writes
  `build/preview/title.png`. `tools/solid.py` turns boards in 3-D, which is how the chairs hold together.
- The logo and the house share a palette of browns. Add a colour and something else loses one: look at the fitted
  picture, never only at the painting.
- What moves: the fire (8 drawings) and its light on the ground, the windows, smoke from the pipe, geese (behind the
  roof: `house()` says where), fireflies, and now and then somebody crosses the porch window and raises a can.

## The sign before a turn, and the photo after it

The sign is there to be read in one glance: a pad, and a straight line from each button the event uses to one word (`KEYS`
in `tools/art_cards.py`, seven letters at most). Anything longer than a word is coached during play. The website's key hints
and touch pad read the same `KEYS`, so they always say what the sign says.

The result after a turn has a photo pinned to it: the player's own face (`snapshots()` in `tools/stands.py`, `face_*` in
`src/stands.s`). The photo is a hole in the card with a sprite behind it, so the event itself is the backdrop. Four faces:
waiting, blinking, a good one, a bad one. A result's headline has 20 letters, or it runs under the photo.

## The bonfire and the print

`art_ceremony.py` + `ceremony.s`: the night cabin, a palette swap halfway down the screen (HDMA), stumps for three, one
wide stump for five or more champions. When A is pressed somebody takes the picture (`snapshot`): a flash, and the scene
stands still as a paper print with the champion's name under it. The print is the same scene 32 lines higher, with its own
copies of the HDMA tables (`cer_snap*.bin`) and three paper-edge tiles.

The crowd round the two fires is four of the gang who aren't playing. Each of the four places (`SEATS`) has six people it
suits, all 24 between them, painted into the night with one shared set of colours (`crowded()`); `ceremony.s: crowd` picks
one a place and loads their tiles.

## The album and the title pictures

Every one of the 26 album pages and six of the seven event title pictures is a drawing, made by hand over a real photo.
(Colin's title picture is the event's own drawing of him.)

The map after sign-up (`art/photos/drawn_ev_map.py`) has no photo under it. It puts the A-frame in the middle with a pond
on either side and the drive between them. That's tidier than the real place, on purpose. The kite's view from above
the clouds (`valley()` in `tools/art_kite.py`) uses the same layout, so the two agree.

How a page is built, in `art/photos/`:

1. `plates.py` crops the photo and filters it down to print size: 240x168, or 256x224 for a full page. That is only the
   tracing paper.
2. `drawn_NAME.py` has `draw(o)`, which paints the whole picture over it: sky, trees, people, dogs, light. If the file
   exists it is used, by name; delete it and the filtered photo comes back. The nine dogs share `drawn_dogs.py`.
3. `prints.py` lays the animation on top (flames, smoke, glints, flies, the date stamp) and gives each page its frames.
4. `tools/art_gallery.py` fits it to the console and caches the result in `build/`.

Rolling palettes (`rollpal.py`): every row of 8 pixels has its own fresh palette. While a row is being drawn, the palette
the row above finished with is reloaded for the one six or seven rows down, so a page shows several hundred colours. The
fit takes 200 seconds a picture and is cached; `GAL_SECS=12 make` is the quick draft (`touch tools/art_gallery.py` before a
plain `make` to get the good one afterwards).

Two rules in the fit are worth knowing. A tile takes its colours from the ones it was offered, so near-identical greys in
one drawing get merged and turn up as flecks somewhere else: keep each picture to one grey, one brown, one cream. And the fit
refuses to turn a warm colour (skin, wood) into a leaf green, however close the two are by the numbers: faces next to foliage
used to go green.

A page can carry `shift` in `album.py` to slide its caption sideways when the picture has something worth seeing there.

Page 25 (the whole gang) is 480 pixels wide and pans. It is drawn as a strip of film: `film()` adds the sprocket holes and the edge print.

`brush.py` has the shared brushes: shapes, clouds, spruce, bare maples, grass, and `boughs()` for woods in leaf (solid
lit masses with leaves only at their rims; `leafy()` is for bushes far away, close up it looks like pebbles). Coordinates are read off enlarged
photo panels, so likeness comes from the photo and never from memory. Things we learned the hard way:

- **Faces under 8 pixels wide:** two dark pixels for eyes, one tone for the mouth. White teeth and a dark mouth make a skull.
- **Hands and guitars:** find both hands in the photo first. The strumming hand sits at the sound hole and the fretting
  hand wraps the neck from below.
- **Light first.** Decide where the one light is, then draw everything warm on that side and blue or plum on the other.
- **`FIRST` in `plates.py`** lists the faces the console palettes must keep clean. A new page needs its rectangles.
- **A gap between trees has a shape too.** Look at it from across the room before you call it done.

One page: `python3 art/photos/plates.py NAME`, then `make`. A page takes about ten seconds; everything from cold, a few minutes.

## The blank

Everything sent to VRAM in a frame has to fit in the 37 lines the screen is off: about 5,700 bytes, less 80 for every
transfer queued (`dma_queue`). The text map alone is 2,048, so when a frame is already full it waits for the next one
(`NMI_ROOM` in `src/boot.s`). An event that sends a lot every frame should push its own rows, as the campfire's `row_push` does.
