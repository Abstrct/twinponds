# Playtest with real people

Every tester in `r1`, `r2` and `r3` was an AI playing in character. This folder is for the real thing: ten friends,
from people who never play games to people who loved California Games.

## On the night

1. Open `build/Twin Ponds.app`. Pick COMPETE IN ALL and sign everybody up. Twelve can play. All seven events take
   about 1 h 30 with ten.
2. Don't explain anything. If somebody's stuck, wait, and write down where.
3. Watch faces, not the screen. Note when people laugh, when they talk over it, and when they check their phone.
4. Let the photo credits run to the end.
5. Everybody fills in `scorecard.html` on their own, before anybody compares notes. It saves one small file per person
   to Downloads.

## The music, on its own

Open `listen.html`. It plays the twelve tunes in a random order with no titles, asks what each one reminds you of, then
shows the answer. One person needs about 15 minutes. Anybody who was at Twin Ponds for these songs will do, and it
doesn't need the game. "Almost had it" is the verdict we're after. The results save as a small text file.

The tunes are inside the page, so you can send somebody just that one file. If the music changes, rebuild it with
`python3 tools/listen_page.py`.

## Afterwards

Move the saved files into this folder and run:

```bash
python3 tools/pt/panel.py report friends
```

That writes `report.md` and `report.html` here, scored on the same scales as the AI rounds, so you can see where they
disagree. Where they do, believe your friends.
