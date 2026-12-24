# The music

Twelve loops, one for each song on the list. The aim is "almost recognise it, but not quite".

The first soundtrack missed: nobody could tell what the tunes were. Most were in the wrong key with the wrong chords, and
the part you'd know came late. This one is built the way Toronto Games did it:

- **From the original:** key, speed, chords, groove, and how the backing is played, from the first bar.
- **Ours:** the notes of the melody. It comes in where the singer does, on the same sort of phrase (how many words, which
  ones are held, where the breath is), and then goes its own way. No lyrics.
- **Short:** a couple of bars of backing, verse, chorus, round again. Each event starts its tune from the top, so the opening is what people hear most.

Recordings are in `soundtrack/`. The scores are in `tools/songs.py`, the instruments in `tools/audio.py`.

| # | Our tune | Nods to | Where it plays | Key | Our speed | Original's speed | What gives it away |
|---|---|---|---|---|---|---|---|
| 1 | Wheat Kin | The Tragically Hip, "Wheat Kings" | Title | G | 78 | 79.5 | a loon, then one guitar rocking G to C |
| 2 | Wagon Heel | "Wagon Wheel" | Menus | A | 150 | 146 | A E F#m D, A E D D, the fiddle, one long HEY |
| 3 | El Birdio | Weezer, "El Scorcho" | Badminton | Ab | 75, then 150 | 75 | a riff that falls over, shouts in the gaps |
| 4 | The Arrows Are Dead | Flight of the Conchords, "Robots" | Archery | Am | 139 | 140 | a robot on one note, a solo in binary |
| 5 | Wish You Were Smoke-Free | Pink Floyd, "Wish You Were Here" | Campfire | G | 62 | 60 | a guitar on a car radio, and one in the room |
| 6 | High and Not Dry | Radiohead, "High and Dry" | Kite | E | 86 | 87 | drums alone, F#m A E E, the leap to a falsetto |
| 7 | Hide Yo Flies | the Bed Intruder Song | Penny | Gm | 150 | 152 | three notes, three notes, then everybody |
| 8 | O-Freeze-Lia | The Lumineers, "Ophelia" | Polar Dive | F | 75 | 76 | boots, pub piano, a long OH and the name |
| 9 | Too Pale for Everyone | "She's Too Good for Everyone" | Sunscreen | B | 129 | 132 | three chords and the title line |
| 10 | Decent Times | Marcy Playground, "Good Times" | Medal table | D | 75 | 75 | the bass walking down under a picked guitar |
| 11 | The Old A-Frame | Barenaked Ladies, "The Old Apartment" | Bonfire | Bb | 82 | 80 | eight words and seven; two short questions and a long one |
| 12 | Brief Chapter | Mother Mother, "Grief Chapter" | Photo album | C | 139 | 143.5 | the bass going downstairs a half step at a time |

Speeds are beats a minute. The originals' were measured from the recordings; keys and chords come from published chord
charts, checked against the recordings. Number 9 is a Break.com video from 2011, not CollegeHumor.

## What was checked

- **Blind test.** Three AI readers each got the first half minute as plain notes, with no titles and no list. They named
  5, 3 and 6 of the twelve; tunes were reworked after each round. Then two of them got the list: one matched all twelve,
  the other ten (it swapped two songs it said it didn't know). Small fixes were made after the last round and not retested.
- **Named with no help, at least once:** Wish You Were Here, Wagon Wheel, Robots, Wheat Kings, Bed Intruder, Ophelia.
- **Never named without the list:** High and Dry, El Scorcho (one reader did say Weezer), The Old Apartment, and the three
  the readers don't know well: Good Times, Grief Chapter, She's Too Good for Everyone.
- Lead notes on pitch in the recordings: 100% in eleven tunes, 97% in the robot's.
- Eleven of the tunes were recorded from the running game, each in its place. (Not the medal table's.)
- Nothing clips.

## What was not

An AI reading notes is not a friend hearing a song. No person has heard this version yet. To find out,
open `playtests/friends/listen.html`: a blind quiz that plays all twelve without their titles.

## Changing a tune

    python3 tools/songs.py          the scores, with a list of notes that rub
    python3 tools/jukebox.py kite   hear one (build/audio_preview/)
    python3 tools/leadsheet.py --all DIR    write them out for a blind test
    python3 tools/soundtrack.py && python3 tools/listen_page.py    new recordings and quiz
