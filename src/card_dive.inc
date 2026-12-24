; POLAR DIVE: everything the shared screens say about this event. Strings, small
; numbers and the ghost records. cards.s / boot.s / game.s build their tables from it.
; Reference for each field: docs/EVENTS.md ("The card file").
dive_name:   .byte "POLAR DIVE", 0            ; 20 max
dive_place:  .byte "THE RAFT", 0
dive_goal:   .byte "LOOK GOOD. THEN SURVIVE.", 0            ; 27 max: drawn on the sign by tools/art_cards.py
dive_finish: .byte "STILL ALIVE!", 0            ; ev_fail 0 header, 20 max
dive_fail1:  .byte "POPSICLE!", 0            ; ev_fail 1
dive_fail4:  .byte "CHICKENED OUT!", 0            ; ev_fail 4 (idle)

; ev_break rows: base, bonus, penalty (12 max)
dive_base: .byte "DIVES", 0
dive_bonus: .byte "STYLE", 0
dive_pen: .byte "TOO COLD", 0
; grey words after those labels (label + words <= 17), finished / failed run; 0 = none
dive_rb = 0
dive_rn = 0
dive_rp = 0
dive_fb = 0
dive_fn = 0
dive_fp = 0
; why a failed run scored what it did, ev_fail 1-4 (26 a line, $0A = second line)
dive_note1: .byte "THE LAST DIVE FROZE SOLID", $0A, "FROZEN DIVES PAY NOTHING", 0
dive_note2: .byte "THE SUN WENT DOWN", 0
dive_note3: .byte "NOPE. NOPE. NOPE.", $0A, "DIVES JUDGED STILL PAY", 0
dive_note4: .byte "STOOD ON THE RAFT 11 S", $0A, "EVERYONE SAW", 0
; nothing earned at all on the ev_fail bits in STILL: this line instead
dive_STILL = $16
dive_still: .byte "THE POND IS UNDEFEATED", 0

; ev_stat labels, and which two the card shows (finish / failed)
dive_stat0: .byte "BEST DIVE", 0
dive_stat1: .byte "SPINS", 0
dive_stat2: .byte "BELLY FLOPS", 0
dive_stat3: .byte "SECONDS IN POND", 0
.define dive_PICK  0, 3
.define dive_PICKF 0, 3
dive_KEEP = 0
dive_KEEPF = 0
dive_MUST = 0
dive_PCOUNT = 0          ; 1 + ev_stat whose count x PRATE is the penalty
dive_PRATE = 0
dive_BSFIX = 0           ; finish base = BSFIX + seconds x BSRATE, itemised
dive_BSRATE = 0
dive_bslab = 0
.define dive_OF 0, 0, 0, 0   ; 1 = print that stat as "N OF ev_stat3"
dive_PARTSTAT = $FF      ; a finish with this ev_stat below PARTNEED gets part ("#" = the stat)
dive_PARTNEED = 0
dive_part = 0

; ev_style sources (14 max)
dive_sty0: .byte "TRICKS", 0
dive_sty1: .byte "CLEAN ENTRIES", 0
dive_sty2: .byte "BIG SPLASHES", 0
dive_sty3: .byte "STILL WARM", 0
dive_sty4: .byte "ZERO ELEGANCE", 0
dive_styo: .byte "OTHER STYLE", 0

; attract demo: the banner row, and the row trick callouts print on
dive_DEMOROW = 26
dive_TRICKROW = 5

; ghost records, best first (8-letter names)
.macro dive_records
    REC 4500, "LOON"
    REC 3600, "OTTER"
    REC 2800, "BIG BOMB"
    REC 2100, "SNAPPER"
    REC 1400, "SHRINKY"
.endmacro

; the controls again, on the pause menu (two lines, 23 max)
dive_key1: .byte "A JUMP, TUCK   ", TXT_ARROW_L+32, " ", TXT_ARROW_R+32, " SPIN", 0
dive_key2: .byte "B TWIST X STAR Y PIKE", 0
