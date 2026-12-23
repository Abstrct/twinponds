# Twin Ponds playtest: r3

4 of the panel's ten testers took part. They are simulated (AI playing in character on a real frozen build), not real people.

Overall **7.8/10**, "as good as California Games" **7.5/10**, 4 testers, 37 findings.

| Event | fun | clear | fair | feel | funny | looks | would replay |
|---|---|---|---|---|---|---|---|
| badm | 7.8 | 7.8 | 6.5 | 7.2 | 9 | 9 | 4 of 4 |
| arch | 8 | 9 | 8 | 7.5 | 7.2 | 9.2 | 4 of 4 |
| fire | 6.5 | 6.5 | 5.5 | 6.8 | 8.8 | 9 | 3 of 4 |
| kite | 7.8 | 7.2 | 6.8 | 7.2 | 8.5 | 9 | 4 of 4 |
| penny | 7.5 | 7.2 | 6.8 | 7.2 | 8 | 8.5 | 3 of 4 |
| dive | 8.2 | 8 | 7.8 | 7.8 | 9.2 | 9 | 4 of 4 |
| sun | 7.8 | 7.2 | 7 | 7 | 10 | 9.2 | 3 of 4 |

| Tester | Level | Overall | vs CG | In their words |
|---|---|---|---|---|
| Marcus | noob | 7 | 7 | Funniest thing I've ever scored zero in. Tell me which button and I'll stay for all seven. |
| Gord | casual | 8 | 8 | Colin went for a sandwich, the goose gave me a 1, and Bob has beaten me seventeen straight. That's a long weekend. |
| Tess | intermediate | 8 | 7 | Four seconds from RETRY to GO, and the dog gave my TRIPLE REGRET a 9. Now make the hard dives pay and I'll never leave the raft. |
| Sam | expert | 8 | 8 | Two frames from thumb to picture, B cancels the chomp, and then the menu tells me to LET GO OF THE BUTTONS. Buddy. Never. |

## Findings

- **major** balance `badm.results` I have never beaten The Bob: 0 wins in 17 with ordinary hands (p04)
- **major** balance `dive.play` Polar Dive: the hardest dive in the book (B, then Y, then X, then tuck) pays 22 points more than just holding A (p05)
- **major** design `dive.play` Polar Dive says TAP, TAP, TAP RIGHT! but just holding RIGHT is as good, and steady tapping at 5 a second is worse (p05)
- **major** balance `fire.play` Smoke Follows You: do exactly what the signs say and you still cough out, nearly every time (p02)
- **major** ux `fire.play` Smoke Follows You: the sign says AND THE SMOKE LEAVES. WHY? while the smoke is choking you (p02)
- **major** balance `fire.results` Smoke Follows You: do what the signs say and you're coughed out at 49 seconds, every time (p04)
- **major** design `kite.play` Kite: hands off for 12 s with the needle in the green ends your turn, 44 s still on the clock, no warning (p09)
- **major** feel `kite.play` Go Fly a Kite: 'GOING LIMP! HOLD A' for seven seconds while I AM holding A; a lull has no skill in it (p05)
- **major** art `penny.intro` Those aren't black flies: the ones Penny chomps are big teal bluebottles (p04)
- **major** art `penny.play` Those aren't black flies: the ones Penny chomps are big teal bluebottles (p04)
- **major** balance `penny.play` Bronze is a different planet from event to event: a beginner gets it in Archery, Kite and Dive, never in Penny or SPF Colin (p02)
- **major** ux `signup` Sign-up: mash A and you enrol twelve AAAAAAAAs, then START! ignores you without a word (p02)
- **major** ux `standings` Practice forgets you: the RETRY board never shows your last try, your best this sitting, or which try you're on (p05)
- **major** ux `standings` Mashing A to retry locks you out: LET GO OF THE BUTTONS makes practice retry 11.1 s instead of 6.2 s (p09)
- **major** ux `sun.play` SPF Colin: mash A and the nag RUB THAT IN FIRST! hides the only line that names the B button (p02)
- **major** design `sun.results` SPF Colin stops teaching after 'squirt, then rub': being careful, being rushed, a different order and ignoring his pranks all score the same (p05)
- **minor** feel `arch.play` Archery eats a quick A: press inside 7 frames of GO (or of the next arrow) and the draw starts 23 frames late (p09)
- **minor** ux `arch.play` The round 1 tow in archery ignores A; round 2's is skippable (A: STEP ON IT) (p09)
- **minor** ux `badm.intro` Match cards refuse a normal impatient tap: 6 seconds of LET GO OF THE BUTTONS every turn (p02)
- **minor** art `badm.play` Beer bar's empty, BOTTOMS UP! says the sign, and I'm still holding a full pint (p04)
- **minor** ux `badm.play` Badminton: red -10s pop over my head all match and nothing says a missed swing is what spills (p02)
- **minor** ux `badm.play` Badminton: X: SIP. POINTS PAY MORE pops up about 20 times in a 50 second game if you don't drink (p09)
- **minor** art `ceremony` The champion jumps onto the podium with no head: everybody who pops up is wiped from the head down (p04)
- **minor** feel `dive.countdown` 3-2-1 can't be skipped: over half of every practice reset is a countdown with a dead pad (p09)
- **minor** design `dive.play` Polar Dive: TAP, TAP, TAP RIGHT! is worse advice than just holding RIGHT (p02)
- **minor** ux `dive.play` RETRY sends you back to school: every new try replays the whole beginner coach, and it sits on top of the trick names (p05)
- **minor** bug `dive.play` Pause > TRY AGAIN leaves the HUD on brown slabs in Polar Dive (whole turn) and Smoke Follows You (countdown) (p05)
- **minor** balance `dive.results` Polar Dive: mashing every button nearly doubles the score of doing what the signs say (p02)
- **minor** bug `fire.play` Smoke Follows You: after a coughing fit the sign tells you to waste a RABBITS on smoke that's already gone (p02)
- **minor** art `signup` A TAKEN sponsor sign doesn't cover the old sign: a strip of Steam Whistle sticks out the top (p04)
- **minor** ux `signup` PRACTICE ONE EVENT opens a guest list: A = ADD PLAYER, so pressing A signs up player 2, 3, 4... (p09)
- **minor** ux `signup` PRACTICE ONE EVENT asks for a crowd: the cursor lands on ADD PLAYER, not START! (p02)
- **minor** design `standings` The medal table ticker is the one sign in the game with no jokes on it (p04)
- **minor** design `sun.play` Colin pulls the same three gags at the same three seconds for everybody (p04)
- **note** ux `ceremony` PRESS A at the bonfire and the NEXT EVENT / BONFIRE row sit in the bottom 8 scanlines (p09)
- **note** design `kite.play` BEN FRANKLIN? At an Ontario cottage that joke is HYDRO'S OUT (p04)
- **note** design `sun.results` Corrections to three of p05's own findings (Colin, dive taps, dive combos) (p05)
