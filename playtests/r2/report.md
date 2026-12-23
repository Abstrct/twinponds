# Twin Ponds playtest: r2

6 of the panel's ten testers took part. They are simulated (AI playing in character on a real frozen build), not real people.

Overall **7.8/10**, "as good as California Games" **7.5/10**, 6 testers, 56 findings.

| Event | fun | clear | fair | feel | funny | looks | would replay |
|---|---|---|---|---|---|---|---|
| badm | 7.3 | 7.5 | 6.2 | 7.5 | 8.3 | 9 | 6 of 6 |
| arch | 7.7 | 8.2 | 8.2 | 7.7 | 7.3 | 9 | 6 of 6 |
| fire | 7 | 7.8 | 6.2 | 6.8 | 8.5 | 9 | 6 of 6 |
| kite | 6 | 6 | 5.3 | 6.5 | 7.8 | 9 | 3 of 6 |
| penny | 7.8 | 7.5 | 7.3 | 7.7 | 8.2 | 8.8 | 6 of 6 |
| dive | 7.5 | 7 | 7.3 | 7.5 | 9.2 | 9 | 6 of 6 |
| sun | 7.2 | 6.7 | 6.5 | 6.7 | 9.7 | 9.3 | 6 of 6 |

| Tester | Level | Overall | vs CG | In their words |
|---|---|---|---|---|
| Dot | noob | 8 | 8 | I did exactly what the sign told me and the kite fell in the pond. Then the dogs came on and I forgave everybody. |
| Priya | casual | 8 | 8 | HAND THE PAD TO DEV. TO BEAT: PRIYA 1170. Whoever wrote that card has hosted a party. |
| Hiro | intermediate | 8 | 8 | I own every port of California Games. None of them ever made me stop and zoom in on the fireworks. |
| Bea | advanced | 8 | 7 | I tried for an hour to make the scores not add up. They add up. Then the medal table told me 5 points and 0 points are level. |
| Leon | advanced | 7 | 7 | Gorgeous, funny, and nearly fair. Then I worked out you can win badminton with RIGHT and a beer. |
| Ingrid | expert | 8 | 7 | Epyx never sent me home with an ending this good. Now make the beer dangerous and the water cold. |

## Findings

- **major** design `album` Twelve players: about 12 minutes between your goes, with nothing to do (p03)
- **major** design `arch.intro` Player 1 opens every one of the seven events: the order never rotates (p03)
- **major** design `arch.intro` The same player goes first in all seven events (p10)
- **major** balance `arch.play` Gold means seven different things: archery's falls 10 times in 14, five others never did (p08)
- **major** ux `badm.intro` The best party feature (a friend is Gord on pad 2) is never mentioned in the game (p03)
- **major** balance `badm.play` Beer is a dominant strategy: drain the can and score 70% more, 'don't spill' never bites (p10)
- **major** design `badm.play` Aiming doesn't matter: RIGHT every time scores the same as reading Gord, and LEFT always loses (p10)
- **major** balance `badm.play` Badminton: RIGHT on every swing plus a sip every time Gord has the birdie beats placing the shot (p08)
- **major** bug `badm.play` One tap of A on pad 2 after the final whistle wipes your badminton score off the cabin wall (p07)
- **major** balance `badm.play` A friend as Gord can throw the match: 1695 becomes 4455, and it counts for medals (p07)
- **major** art `ceremony` The winner's keepsake photo falls to pieces as it fades out (p01) _repro unverified_
- **major** balance `ceremony` One zero in Go Fly a Kite cost me the whole weekend: no silver for second place of two (p01) _repro unverified_
- **major** bug `ceremony` Bonfire tells the room the champion won on a tie-break when they won outright (p03)
- **major** ux `dive.play` Polar Dive: hold RIGHT like a beginner and nobody ever tells you to press A (p01)
- **major** design `dive.play` The cold has no stakes: dawdling home costs nothing (p10)
- **major** balance `fire.play` A cough is punished four times, so a first go ends at zero (p10)
- **major** balance `fire.play` Smoke: coughing out is free, so camping beats dodging (p08)
- **major** ux `kite.play` Kite keeps shouting TOO TIGHT! LET OUT: B! after the string has gone slack (p01)
- **major** design `kite.play` Kite: SEEN IT. NEXT TRICK! never says what the next trick is (p06)
- **major** balance `kite.play` Solo medal marks aren't on one scale: archery gold is my average, kite silver is beyond my best (p10)
- **major** balance `kite.play` Kite: loop until you crash scores the same as flying it properly, and gold is nowhere near (p08)
- **major** bug `kite.results` Medal table says LEVEL PTS: GOLDS DECIDE when nobody is level (5 pts v 0) (p07)
- **major** balance `kite.results` Kite: careful flying and wandering about score about the same, and silver is out of reach (p07)
- **major** bug `standings` Medal table says LEVEL PTS: GOLDS DECIDE when nobody is level (5 pts v 0) (p07)
- **major** design `sun.play` Colin: when COAT stalls, nothing tells you which patch is missing (p06)
- **major** ux `sun.play` SPF Colin: forehead white all over, coat stuck at 22% for half a minute, nothing says which patch (p08)
- **minor** art `album` Credits: small yellow caption line has no outline and sinks into the tan wood page (p06)
- **minor** design `arch.intro` Nothing swings late: my match was decided after five events of seven (p10)
- **minor** ux `arch.play` Archery's card and first sign never mention the ring you have to wait for (p01)
- **minor** art `arch.play` Archery: double toasts have no padding, first line is cut flush with the board (p06)
- **minor** balance `arch.play` Archery: the pie and the can are a tax on curiosity (p08)
- **minor** ux `arch.play` A second pad silently controls the current player in the other six events (p03)
- **minor** art `arch.play` Two-line archery messages sit on top of each other and clip the first line (p07)
- **minor** art `badm.play` Badminton and Penny squash the top of the screen: labels touch and the sign sits on the score (p01)
- **minor** design `badm.play` Badminton: losing a rally costs nothing (p08)
- **minor** ux `badm.play` In a match, START, DOWN, A ends your turn for good with no 'are you sure?' (p07)
- **minor** ux `dive.play` The one rule that scores in Polar Dive is taught while you're upside down (p01)
- **minor** balance `dive.play` Dive: getting out fast is worth 5 percent (p08)
- **minor** balance `fire.results` Coughed out: card says WHAT YOU ATE STILL PAYS next to SCORE 0 (p03)
- **minor** art `kite.play` Red penalty numbers vanish into dark or busy backgrounds (p06)
- **minor** balance `kite.play` Kite: doing what the first hint says (HOLD A) snaps the string, and careful flying pays least (p03)
- **minor** balance `kite.results` Kite pays 100 points and a gold medal for not touching the pad (p07)
- **minor** art `penny.play` Penny and Badminton HUD: two text rows jammed together, outlines touching (p06)
- **minor** bug `penny.play` Any button held on pad 2 kills that button on pad 1, in the pause menu and on the event cards (p07)
- **minor** bug `standings` Medal table says LEVEL PTS: GOLDS DECIDE when nobody it placed is level (p03)
- **minor** ux `standings` Standings say LET GO OF THE BUTTONS when nobody is holding one (p03)
- **minor** ux `standings` Standings say LET GO OF THE BUTTONS after you already let go (replaces p03-o-34994332, whose picture is the wrong moment) (p03)
- **minor** art `sun.countdown` SPF Colin's HUD is blank all through 3-2-1 (p07)
- **minor** ux `sun.play` COLIN IS PROTECTED! over a lobster (p10)
- **note** design `arch.play` Archery: the wind and the ATV are the same every game (fair, but you can learn them by heart) (p08)
- **note** balance `arch.play` p08 corrections to p08-arch-34975874, p08-fire-34974358 and p08-sun-34977519 (p08)
- **note** art `badm.play` Hint boards sit at a different height in almost every event (p06)
- **note** bug `badm.play` A half-written save puts four unbeatable blank 65535 scores on the cabin wall (p07)
- **note** ux `fire.play` Smoke: the coughed-out card stops itemising style (p08)
- **note** balance `kite.play` Correction to p10-kite-34683720: the 1669 solo kite run had two crashes (p10)
- **note** bug `sun.play` HUD numbers are missing on the GO! frame in Colin (and Gord's score in Badminton) (p06)
