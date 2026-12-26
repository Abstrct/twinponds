# The music

Twelve loops, one for each song on the list. The aim is "almost recognise it, but not quite".

The first soundtrack missed: nobody could tell what the tunes were. Most were in the wrong key with the wrong chords, and
the part you'd know came late. The second was built the way Toronto Games did it, and it
still didn't land with the person it's for:

- **From the original:** key, speed, chords, groove, and how the backing is played, from the first bar.
- **Ours:** the notes of the melody. It comes in where the singer does, on the same sort of phrase (how many words, which
  ones are held, where the breath is), and then goes its own way. No lyrics.
- **Short:** a couple of bars of backing, verse, chorus, round again. Each event starts its tune from the top, so the opening is what people hear most.

**What was wrong with that:** Toronto Games nods to songs with famous riffs. Most of these are songs people sing, so the
right chords under a tune nobody has heard before sounds like any campfire. The best-known part came late (55 seconds in,
for Wheat Kings), and the tune was no louder than the band.

**The third way, now in all twelve:**

- The part everybody sings comes first, within about four and a half seconds.
- The tune starts out with the shape and rhythm of the real one, then takes a wrong turn. Never a whole phrase copied, and
  no lyrics.
- The tune is well ahead of the band (`front=True` in `tools/songs.py`), and its long notes hold instead of dying away.

Recordings are in `soundtrack/`. The scores are in `tools/songs.py`, the instruments in `tools/audio.py`.

| # | Our tune | Nods to | Where it plays | Key | Our speed | Original's speed | What gives it away |
|---|---|---|---|---|---|---|---|
| 1 | Wheat Kin | The Tragically Hip, "Wheat Kings" | Title | G | 78 | 79.5 | one call from a loon, the chorus, then the verse over a rocking guitar |
| 2 | Wagon Heel | "Wagon Wheel" | Menus | A | 150 | 146 | the chorus, one bar in, and one long, low HEY |
| 3 | El Birdio | Weezer, "El Scorcho" | Badminton | Ab | 75, then 150 | 75 | the chorus first: up, hang, and down; a verse with shouts in the gaps |
| 4 | The Arrows Are Dead | Flight of the Conchords, "Robots" | Archery | Am | 139 | 140 | a robot reading out the date on one note, a solo in binary |
| 5 | Wish You Were Smoke-Free | Pink Floyd, "Wish You Were Here" | Campfire | G | 62 | 60 | four notes up on a thin radio guitar, a second guitar answering, then the chorus |
| 6 | High and Not Dry | Radiohead, "High and Dry" | Kite | E | 86 | 87 | a bar of drums, then two small steps and a leap to a falsetto that holds |
| 7 | Hide Yo Flies | the Bed Intruder Song | Penny | Gm | 150 | 152 | three notes down, three up, twice, then everybody |
| 8 | O-Freeze-Lia | The Lumineers, "Ophelia" | Polar Dive | F | 75 | 76 | a long OH and the name over boots and pub piano, then the story |
| 9 | Too Pale for Everyone | "She's Too Good for Everyone" | Sunscreen | B | 129 | 132 | three chords, one stubborn note, and the title line |
| 10 | Decent Times | Marcy Playground, "Good Times" | Medal table | D | 75 | 75 | notes that slide up and fall off; a verse that walks downstairs with the bass |
| 11 | The Old A-Frame | Barenaked Ladies, "The Old Apartment" | Bonfire | Bb | 82 | 80 | a line of words, a bar of band, all the way down the hall; then the questions |
| 12 | Brief Chapter | Mother Mother, "Grief Chapter" | Photo album | C | 139 | 143.5 | two sighs and a run up the scale, then the bass going downstairs a half step at a time |

Speeds are beats a minute. The originals' were measured from the recordings; keys and chords come from published chord
charts, checked against the recordings. Number 9 is a Break.com video from 2011, not CollegeHumor.

## What was checked

- **The tune comes first.** It is 2.4 to 7.5 dB over the band (the robot's is the quietest), and 95 to 100% of its notes are
  the strongest thing sounding when they play.
- **Closer to the real singing, where that could be measured.** 0 to 1, higher is closer; shuffled notes score about 0.4 to 0.5, so
  only the first two are clearly better. These were measured on drafts, and some tunes were touched up after.

  | Tune | Old version | New version | Shuffled notes |
  |---|---|---|---|
  | The Old A-Frame | 0.44 | 0.73 | 0.49 |
  | Brief Chapter | 0.44 | 0.69 | 0.40 |
  | Wagon Heel | 0.45 | 0.54 | 0.39 |
  | High and Not Dry | 0.47 | 0.55 | 0.50 |
  | Smoke-Free, chorus | 0.42 | 0.48 | 0.42 |
  | O-Freeze-Lia, chorus | 0.40 | 0.47 | 0.38 |

- **Blind test with the song list.** An AI reader got the first 32 seconds of each as plain notes, no titles, and a list of 21 songs,
  nine of them decoys. It matched 9 of 12 (a reader of an earlier draft got 7). It missed Decent Times, Too Pale and Brief
  Chapter, and said it doesn't know those three songs well enough to judge.
- **Blind test with no list**, on an earlier draft: 6 of 12, the same six as last time (Wish You Were Here, Wagon Wheel, Robots, Wheat
  Kings, Bed Intruder, Ophelia). It took High and Not Dry for "Free Fallin'", The Old A-Frame for Nickelback, El Birdio for "I'm
  Just Ken", Brief Chapter for "Welcome to the Black Parade" and Too Pale for Dasha's "Austin". All of those but Too Pale have
  been changed since, and not retested that way.
- **Brief Chapter was rewritten after the last blind test**, so nobody, human or AI, has judged this one.
- All twelve were recorded from the running game and match the recordings here. Nothing clips.

## What was not

An AI reading notes is not a friend hearing a song. To find out for real, open `playtests/friends/listen.html`: a blind quiz that
plays all twelve without their titles.

## Changing a tune

    python3 tools/songs.py          the scores, with a list of notes that rub
    python3 tools/jukebox.py kite   hear one (build/audio_preview/)
    python3 tools/leadsheet.py --all DIR    write them out for a blind test
    python3 tools/soundtrack.py && python3 tools/listen_page.py    new recordings and quiz
