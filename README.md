# TWIN PONDS

*The May 2-4 Games.* A Super Nintendo game about the best weekend of the year: seven events, two ponds, one A-frame,
1 to 12 friends and one controller going round the fire.

## Play

```
make run        # builds the ROM and opens it in its own window
```

Or load `twin_ponds.sfc` in any SNES emulator or flash cart (4 MB, LoROM, battery save).

| Pad | Keyboard in the window |
|---|---|
| D-pad | arrows |
| A | A, X or space |
| B | B or Z |
| X, Y | S, D |
| START | return: pause, and CALL IT A DAY |

Any gamepad works too, and is better.

## The weekend

- **COMPETE IN ALL EVENTS**: sign everyone up (your name, who you are, your sponsor), play all seven, medals after each, then the
  bonfire ceremony and the photo album.
- **COMPETE IN SOME**: pick your events. **PRACTICE ONE EVENT**: just you, as often as you like.
- **THE CABIN WALL**: the best scores ever, kept in the cartridge. **PHOTO ALBUM**: look back any time.

Gold is 5 points, silver 3, bronze 2, and anybody else gets 1. With five or more players the top eight in each event all score
(12, 9, 7, 5, 4, 3, 2, 1; from 16 down with nine or more), so nobody spends the weekend on zero, and a turn that scores nothing still earns a point for showing up.

- **Where everything is:** once everybody's signed up you see the whole place from the air: the A-frame, a pond on
  either side, and all seven events already going on. Press A to skip it.
- **Who goes first:** sign-up order in the first event. After that last place opens and the leader goes last, with
  every score to chase.
- **Last call:** in a match of three events or more, the last event pays double.
- **On your own:** each event's card shows three marks to beat, for gold, silver and bronze.
- **Two controllers:** whichever pad answers the card plays the turn. The other one does nothing, except in badminton,
  where it plays the other side of the net.
- **How long?** PICK YOUR EVENTS says how long your list will take with this many people. All seven is about 35 minutes
  for four players and 1 h 45 for twelve.

## Who are you?

Everybody at Twin Ponds is in here: 24 of the gang, drawn from the photographs, hats, beards, shades and all. Find
yourself on the contact sheet at sign-up (L and R turn the page) and that's who dives, shoots, coughs and cheers for you
all weekend, in your sponsor's jersey. Two people can't be the same person. Nobody's real name is on it: the board
calls them STRAW HAT or SPECS, and you type your own.

## The events

| Event | What you do |
|---|---|
| **Backyard Badminton** | Win rallies, don't spill, and mind the frying pan across the net. A friend on the second pad can press A and pick it up (those scores stay off the cabin wall). |
| **Meadow Archery** | Nine arrows. Hold A until the ring closes, then let go. The last three targets are being towed by an ATV. |
| **Smoke Follows You** | Toast marshmallows. The smoke knows where you are. |
| **Go Fly a Kite** | Reel in, let out before the string snaps, and climb above the clouds until you can see both ponds, one either side of the A-frame. |
| **Penny vs Black Flies** | Be Penny. Chomp everything. |
| **Polar Dive** | Three dives. Look good for the judges, then swim out before you freeze. |
| **SPF Colin** | Squirt it on, rub it in. Colin needs sunscreen. Colin did not ask for this. |

Every event's card shows its buttons. Every event has a trick or three that the card doesn't mention.

## The website

`web/` is https://twinponds.love: the yard at night with the game playing on a bedsheet, a mixtape of the twelve tunes, a
cartridge to download, and a full-screen player for phones and gamepads (`web/play/`). It says almost nothing on purpose, so the
game stays a surprise, and it never lets the title screen run on to its demos. Every push to `main` puts it online
(`.github/workflows/pages.yml`).

```
make web        # after changing the game: copies the tested ROM and soundtrack/ into web/ and checks the site. Commit what it changes
make webart     # after changing the site's pictures (tools/web/yard.py, pictures.py)
make webcore    # rebuilds the player's emulator (Snes9x, needs Emscripten)
node tools/web/fit.mjs   # after changing the player: does everything fit on 21 phones and tablets, both ways up? (needs Chrome)
```

GitHub doesn't build the ROM; the site carries the one that was tested, and `tools/web/check.py` stops the deploy if it and
the player's `game.json` don't match. `tools/web/stamp.py` then marks the site's code
with a version, so nobody gets a new page with old styles just after an update. To look at the
site here: `python3 -m http.server 8644 --directory web`.

To go live the first time, on GitHub: Settings, Pages, set Source to GitHub Actions, and Custom domain to `twinponds.love`.
Once the certificate is ready, tick Enforce HTTPS.

**Not in the repository** (`.gitignore`): the photos in `Memories/`, the pictures made from them in `art/src/`, the model of
the land in `property/`, which has its real position, and anything built. Without `art/src/` a fresh clone can deploy the site
but can't redraw the game's art.

## For the curious

`docs/EVENTS.md` is how an event is built, `docs/CAST.md` how the people are drawn (and how to change one), `tools/pt/README.md` is the playtest harness, `playtests/` is what the
testers said (ten characters played by AI on the real game, not ten real people), and `property/index.html` is a walkable
model of the land, pieced together from the photos. `soundtrack/` has all twelve tunes to listen to without playing, `credits.mp4` is the photo credits on film, `playtests/friends/` is a playtest to run with real people, and
`docs/MUSIC.md` says which song each one nods to and what was checked.
