# Twin Ponds playtest: r1

10 of the panel's ten testers took part. They are simulated (AI playing in character on a real frozen build), not real people.

Overall **7.9/10**, "as good as California Games" **7.5/10**, 10 testers, 108 findings.

| Event | fun | clear | fair | feel | funny | looks | would replay |
|---|---|---|---|---|---|---|---|
| badm | 7.3 | 6.8 | 6.3 | 7 | 8.2 | 8.8 | 9 of 10 |
| arch | 8 | 8.2 | 7.8 | 8.1 | 7.5 | 9.1 | 10 of 10 |
| fire | 8.1 | 7.8 | 7 | 7.6 | 8.7 | 9.5 | 10 of 10 |
| kite | 6.5 | 7 | 6.3 | 7.1 | 8 | 8.6 | 6 of 10 |
| penny | 7.6 | 7.2 | 6.7 | 7.6 | 8.3 | 8.9 | 9 of 10 |
| dive | 7.5 | 7 | 7 | 7.1 | 9.1 | 8.5 | 10 of 10 |
| sun | 7.3 | 6.5 | 4.8 | 6.8 | 10 | 9.5 | 10 of 10 |

| Tester | Level | Overall | vs CG | In their words |
|---|---|---|---|---|
| Dot | noob | 8 | 8 | It drew me a picture of the controller and told me which button, every time. Then I pressed START to see it again and it wouldn't. |
| Marcus | noob | 7 | 7 | Best looking thing I've ever been bad at. I pressed A 45 times and it told me I fell asleep. |
| Priya | casual | 8 | 8 | It put all eight of our names in the credits. Now play some music while I hand over the pad. |
| Gord | casual | 8 | 7 | Any game that says PLAY WHEAT KINGS AGAIN and lets me shoot my buddy's tallboy off a post has been to a real cottage. |
| Tess | intermediate | 8 | 7 | The goose gave my belly flop a zero. I went straight back up the dock. |
| Hiro | intermediate | 8 | 8 | I own every port of California Games and none of them has a palette this good. Now make seven HUDs agree on where the score goes. |
| Bea | advanced | 8 | 7 | I spent a night trying to break it and the only thing that fell apart was the arithmetic. |
| Leon | advanced | 8 | 7 | Archery is the best score attack on this cart. Then I found the kite's infinite money and stopped looking up. |
| Sam | expert | 8 | 8 | Two frames from thumb to pixel in every event, then GO! lies to me for forty. |
| Ingrid | expert | 8 | 8 | Chapter one is still California Games. This is the first thing I'd put in chapter two, once somebody gives the bonfire a drum roll. |

## Findings

- **major** design `arch.intro` Player 2's card doesn't say what score there is to beat (p10)
- **major** art `arch.play` Archery's arrow tally records rings as 2-pixel dots told apart only by colour (p06)
- **major** ux `arch.play` Archery: I mashed A 45 times and it told me I FELL ASLEEP, 0 arrows fired, turn over in 14 seconds (p02)
- **major** ux `arch.play` No way to wrap up the night early: CALL IT A DAY only ends one person's go (p03)
- **major** design `arch.play` Archery wind, kite gusts and Colin's pranks are the same script every single time, on every power-on (p07)
- **major** ux `badm.intro` CORRECTED (use this, not p02-card-21701063): player 2's card locks out a masher forever, LET GO OF THE BUTTONS (p02)
- **major** ux `badm.intro` The hand-over card never says who's winning tonight: every player just sees the all-time REC (p03)
- **major** audio `badm.intro` The room goes dead quiet at every hand-over: no music from the result card until the next countdown (p03)
- **major** feel `badm.play` Badminton clock burns 2 s of its 70 after every single point, and A won't skip it (p09)
- **major** ux `badm.play` Badminton hint says GET THE RING UNDER IT while two rings are on screen (white hoop on me, yellow ring on the floor) (p02)
- **major** balance `badm.play` Pad 2 A turns Gord human for the whole turn, and a Gord who stands still is a 2,500-point gift that goes on the Cabin Wall (p07)
- **major** ux `badm.play` The event card does it too: mash A at it and it never starts (3 taps a second is enough to be locked out) (p02)
- **major** ux `badm.play` Badminton coach says GET THE RING UNDER IT while two different rings are on screen (p06)
- **major** balance `badm.play` Badminton: pushing RIGHT on every single shot beats mixing smashes, drops and clears (p05)
- **major** balance `badm.results` Badminton: card says SAVE THE BEER, the score says drink it dry and smash everything (p08)
- **major** ux `badm.results` Gord asks 'YOU OKAY, BUD?' and won't take yes for an answer: 10 quiet seconds kills a whole turn (p03)
- **major** balance `badm.results` Badminton: Gord never lets up. I lost 14 rallies to 4 trying, and standing still mashing A scores about the same (p02)
- **major** audio `badm.results` Dead silence on every results card once the two-second jingle ends (p04)
- **major** design `badm.results` Badminton: Gord thumped me 12-4 and the game never says who won (p04)
- **major** design `ceremony` Finish the whole weekend alone without a medal and you're not even at your own ceremony (p01)
- **major** art `ceremony` Bonfire ceremony, three-way tie: the names run off both sides of the champion sign, third name cut off (p02)
- **major** design `ceremony` The bonfire ceremony gives away the winner on its first frame (p10)
- **major** art `ceremony` Ceremony, sign-up, sponsor, medal table and final standings all draw into CRT overscan (p06)
- **major** design `ceremony` The champion is announced in the first frame of the ceremony: no drum roll, no third, no second (p03)
- **major** ux `dive.intro` Tapping A to retry locks you on the card: 'LET GO OF THE BUTTONS' never clears at 3 taps a second (p05)
- **major** bug `dive.intro` Mash A through the menus and the second card locks up: 60 seconds of mashing, still LET GO OF THE BUTTONS (p09)
- **major** ux `dive.play` Fall off on dive 1 and the game never teaches the dive: no hints on dives 2 or 3 (p01)
- **major** design `dive.play` Polar Dive says LET GO ON GREEN! but green is on screen for 2 to 10 frames, less than a human reaction (p06)
- **major** feel `dive.play` Polar Dive is 46% cutscene and none of it skips (p09)
- **major** design `dive.play` Seven events, seven HUDs: SCORE, PTS or nothing, top right or second row, clock left or right (p06)
- **major** design `dive.play` Polar Dive spends 5 seconds of a 41 second turn in the air (p10)
- **major** ux `fire.play` Pause doesn't show the buttons: once the card is gone there's no way to see it again (p01)
- **major** feel `fire.play` Smoke Follows You: cough meter fills while I'm standing in clean air next to the cloud (p08)
- **major** ux `fire.results` Results card's biggest number is OTHER STYLE: I can't tell what scored (p08)
- **major** balance `kite.play` Kite: 'TOO TIGHT! LET OUT: B!' gives you 0.8 seconds before SNAP: too short to read and find B (p01)
- **major** ux `kite.play` No quick restart in Practice: frame-perfect it's 5 presses and 6.5 to 7.7 s, and only ~20 frames of that is loading Penny (p09)
- **major** design `kite.play` Kite is solved in one evening: same gusts, same geese every run, and one four-loop chain on repeat scores 4120-4135 every time (p05)
- **major** design `kite.play` Kite: 498 feet looks the same as 113 feet, and never steering earns a bronze (p06)
- **major** balance `kite.results` Kite: alternating figure eights just above the pond prints 300 points every 1.6 seconds, forever, with no risk (p08)
- **major** ux `penny.play` Penny: run and mash A for a whole minute = 0 points, and the hint keeps saying PRESS A: CHOMP! (p02)
- **major** feel `penny.play` GO! is a lie: it's up for 40 frames before the pad works, in all seven events (p09)
- **major** balance `penny.play` Penny: one bee took my score from 53 to 3, with no minus number shown and the warning only 18 frames ahead (p06)
- **major** ux `signup` Masher gets stuck forever on ENTER YOUR NAME: 8 letters full, cursor never jumps to END (p02)
- **major** ux `standings` Results tables lock out anyone tapping A: LET GO OF THE BUTTONS, forever (p02)
- **major** ux `standings` Practice never tells me my best or my last score, so I can't see myself getting better (p05)
- **major** bug `sun.play` SPF Colin: SCORE hides a debt, so '+50' pops up and the score doesn't move (p07)
- **major** balance `sun.results` SPF Colin: a sloppy first go ends on a big fat ZERO, and the card says covered spots still pay (p04)
- **major** balance `sun.results` SPF Colin: a beginner ends on 0 nearly every time, and going lobster also takes away the funny points (p02) _repro unverified_
- **major** design `sun.results` The SCORE on screen isn't the score you get: 310 became 87 on Colin, 528 became 378 on the kite (p01)
- **major** balance `sun.results` Lobster wipes the whole go: 260 on the HUD with 4 seconds left becomes 0, and half the room zeroes the finale (p03)
- **major** balance `sun.results` SPF Colin: the last 2 percent of a coat is worth more than the first 98 (p08)
- **major** balance `sun.results` SPF Colin, the last event of the night, scores most casual turns near zero (p10)
- **major** balance `sun.results` SPF Colin: 99% coat, COLIN IS PROTECTED!, and the card pays 263 for coverage (p07)
- **minor** ux `album` SEE YOU NEXT MAY never says press anything, so nobody will find the REMATCH menu behind it (p09)
- **minor** art `album` Credits: THE A-FRAME, the slide that names the players, is drawn in a different style from the rest of the album (p06)
- **minor** art `arch.play` Balloon (and other sky sprites) fly in front of the popup text: GOLD AFTER [balloon] GOLD (p06)
- **minor** feel `arch.play` Archery: A skips every reaction shot but not the two tow-offs, 4.3 s each (p09)
- **minor** ux `arch.play` Archery starts by telling you END 1: I thought it was over (p01)
- **minor** ux `arch.play` Pausing at full draw costs you the arrow: PLAY ON with a tap of A looses it (p07)
- **minor** design `arch.results` Wind, gusts and fly swarms are the same script every single game, so you memorise instead of read (p08)
- **minor** design `badm.intro` Hot seat: the next player's card never says what score to beat (p01)
- **minor** ux `badm.intro` Badminton's card says SAVE THE BEER, but the points come from drinking it (p01)
- **minor** bug `badm.play` Badminton: pressing A on PLAY ON also swings (and serves) for you (p07)
- **minor** art `badm.play` Badminton court is in a redwood forest, and THE GRAVEL DRIVE has no gravel or drive (p04)
- **minor** bug `ceremony` Three-way tie: champions banner runs off its own sign and drops the third name's number (p07)
- **minor** art `ceremony` Ceremony: the moon sits right on top of the runner-up's name line (p04)
- **minor** art `ceremony` Accounting text floats across the bonfire finale, and fireworks wipe out the scores (p10)
- **minor** bug `ceremony` Three-way tie at the bonfire: the names run through the marquee bulbs and the last champ loses their number (p09)
- **minor** ux `ceremony` Ceremony PRESS A is printed on the very last text row, off the bottom of a real TV (p09)
- **minor** ux `dive.play` 'A RIGHT AT THE EDGE!' reads as English, not as button A (p01)
- **minor** ux `dive.play` Polar Dive: A does nothing at all on the dock for 18 seconds of mashing (p02)
- **minor** feel `dive.play` Polar Dive: two seconds of dive, then nine seconds of ladder, three times over (p04)
- **minor** design `dive.results` Freezing on dive 1 of 3 ends the whole Polar Dive turn, so a beginner never sees dives 2 and 3 (p05)
- **minor** design `dive.results` Polar Dive: the swim and ladder take twice as long as the dives and pay 8 percent of the score (p08)
- **minor** balance `final` 12 players: Tommy finishes 100 minutes with 0 points; only the top eight score (p03) _repro unverified_
- **minor** design `final` 12-player FINAL STANDINGS: the four players on 0 points are all '9' and listed 730, 882, 590, 830 (p06)
- **minor** balance `fire.play` Smoke Follows You: PERFECT is half a second wide, so sharp hands earn nothing extra (p08)
- **minor** ux `fire.results` '#5! SO LONG, JO!' on Kate's card when she just came 3rd tonight: wall rank reads as tonight's place (p03)
- **minor** art `fire.results` Smoke Follows You: everyone and the fire blink out of existence for 4 frames before the results card (p09)
- **minor** feel `kite.play` Kite crash locks you out for 4.6 s with the clock running, and mashing does nothing (p09)
- **minor** ux `kite.play` Kite and badminton HUD scores lie: crashes and spills are only charged on the results card (p07)
- **minor** design `kite.play` Go Fly a Kite has no last act: the best line is the same triple loop from second 10 to second 75 (p10)
- **minor** ux `kite.results` Kite: the score on screen says 811, the card says 661, and none of my kites went in the pond (p04)
- **minor** balance `penny.results` Penny goes backwards: one bee costs seven flies, so a casual dog finishes poorer than she was at half time (p03)
- **minor** art `pick` PRACTICE WHICH EVENT? sign is cut up by its own ropes (p01)
- **minor** art `plate` Polar Dive's title picture has nobody in it, and Penny's wordmark covers the owner's cap (p06)
- **minor** balance `records` Solo medal marks climb with the record, so one hot run makes every later gold harder for everybody (p07)
- **minor** ux `signup` Players 10, 11 and 12 all land on OFF!: four identical orange shirts and no line-up (p03)
- **minor** ux `signup` Sign-up can only remove the last player, and once a match starts there is no way out of it (p07)
- **minor** ux `standings` SPF Colin: 'COVERED SPOTS STILL PAY' under a SCORE of 0 (p06)
- **minor** design `standings` Kate waited nine minutes for the kite and was out in 23 seconds with 0 (p03)
- **minor** ux `sun.play` Colin: the crosshair starts on his mouth, so doing what the hint says costs you 50 (p01)
- **minor** balance `sun.play` SPF Colin is the only event that takes your style away when you fail or give up (p07)
- **minor** balance `sun.play` SPF Colin's medal marks sit far above what practised hands score (p05)
- **minor** ux `sun.results` SPF Colin's losing card says COVERED SPOTS STILL PAY over a score of 0, and in my match all three of us got 0 and nobody got a medal (p02)
- **minor** ux `sun.results` Nobody tells you what to do about Colin's hat (p03)
- **minor** balance `sun.results` Solo gold means nothing the same twice: Kite hands it to casual hands, SPF Colin never gave me one (p08)
- **minor** ux `title` Left alone, the title screen never shows anybody playing (p10)
- **note** design `album` Album: DEFINITELY LEAVING NOW is date-stamped the Friday, before anybody's unpacked (p04)
- **note** art `arch.play` RETRACTED: ignore p06-balloon-21050149, the popup text IS drawn in front of the balloon (p06)
- **note** ux `badm.play` CORRECTION to p06-badm-22138659 (two rings): treat it as minor, two claims in it are not supported (p06)
- **note** design `dive.play` CORRECTION to p06-green-21423102 (LET GO ON GREEN): tested it, the cost is about 220 points, not a guaranteed MOSTLY KNEES (p06)
- **note** design `kite.play` CORRECTION to p06-high-22468001 (kite height): measured numbers, and it's minor, not major (p06)
- **note** balance `kite.play` Correction to p05-kite-22429205: a FIGURE EIGHT does pay (+140, +180 chained); the four-loop chain still beats it (p05)
- **note** balance `sun.play` Correction to p05-sun-22730205: practised play made silver in 3 of 12 games, not once (p05)
- **note** balance `sun.results` Solo gold isn't the same climb in every event (p10)
- **note** balance `sun.results` Correction to two of my numbers (p08-coat-22422941, p08-beer-21303094) (p08)
- **note** design `transition` KABOOM says SMELLS LIKE FREEDOM: that's the wrong long weekend (p04)
