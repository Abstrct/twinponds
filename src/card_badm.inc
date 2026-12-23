; BACKYARD BADMINTON: everything the shared screens say about this event. Strings, small
; numbers and the ghost records. cards.s / boot.s / game.s build their tables from it.
; Reference for each field: docs/EVENTS.md ("The card file").
badm_name:   .byte "BACKYARD BADMINTON", 0            ; 20 max
badm_place:  .byte "THE GRAVEL DRIVE", 0
badm_goal:   .byte "WIN RALLIES. DON'T SPILL.", 0            ; 27 max: drawn on the sign by tools/art_cards.py
badm_finish: .byte "GAME, SET, DRINK!", 0                ; ev_fail 0 header, 20 max
badm_fail1:  .byte "SKUNKED!", 0            ; ev_fail 1
badm_fail4:  .byte "NODDED OFF!", 0            ; ev_fail 4 (idle)

; ev_break rows: base, bonus, penalty (12 max)
badm_base: .byte "RALLIES", 0
badm_bonus: .byte "STYLE", 0
badm_pen: .byte "SPILLS", 0
; grey words after those labels (label + words <= 17), finished / failed run; 0 = none
badm_rb = 0
badm_rn = 0
badm_rp = 0
badm_fb = 0
badm_fn = 0
badm_fp = 0
; why a failed run scored what it did, ev_fail 1-4 (26 a line, $0A = second line)
badm_note1: .byte "THE PAN WON EVERY RALLY", $0A, "AND WILL MENTION IT", 0
badm_note2: .byte "THE BIRDIE WENT HOME", 0
badm_note3: .byte "WALKED OFF FOR A HOT DOG", $0A, "RALLIES WON STILL PAY", 0
badm_note4: .byte "STOOD VERY STILL", $0A, "WITH A FULL BEER", 0
; nothing earned at all on the ev_fail bits in STILL: this line instead
badm_STILL = $16
badm_still: .byte "RUN TO THE ARROW, SWING: A", 0

; ev_stat labels, and which two the card shows (finish / failed)
badm_stat0: .byte "RALLIES WON", 0
badm_stat1: .byte "LONGEST RALLY", 0
badm_stat2: .byte "BEERS FINISHED", 0
badm_stat3: .byte "OZ SPILLED", 0
.define badm_PICK  0, 2
.define badm_PICKF 1, 3
badm_KEEP = 0
badm_KEEPF = 0
badm_MUST = 0
badm_PCOUNT = 0          ; 1 + ev_stat whose count x PRATE is the penalty
badm_PRATE = 0
badm_BSFIX = 0           ; finish base = BSFIX + seconds x BSRATE, itemised
badm_BSRATE = 0
badm_bslab = 0
.define badm_OF 0, 0, 0, 0   ; 1 = print that stat as "N OF ev_stat3"
; ev_stat 3 on a finish is oz + 1, or 0 when a friend was Gord: it stays off the wall
badm_PARTSTAT = 3        ; a finish with this ev_stat below PARTNEED gets part ("#" = the stat)
badm_PARTNEED = 1
badm_part:   .byte "FRIENDLY: NO RECORDS", 0

; ev_style sources (14 max)
badm_sty0: .byte "LONG RALLIES", 0
badm_sty1: .byte "BIG SHOTS", 0
badm_sty2: .byte "BUZZ BONUS", 0
badm_sty3: .byte "SAVES+TRICKS", 0
badm_sty4: .byte "BEERS FINISHED", 0
badm_styo: .byte "OTHER STYLE", 0

; attract demo: the banner row, and the row trick callouts print on
badm_DEMOROW = 10
badm_TRICKROW = 4

; ghost records, best first (8-letter names)
.macro badm_records
    REC 4500, "SHIRTOFF"
    REC 3300, "SHUTTLE"
    REC 2400, "TALLBOY"
    REC 1600, "GRAVEL"
    REC 1000, "HAT GUY"
.endmacro

; the controls again, on the pause menu (two lines, 23 max)
badm_key1: .byte TXT_ARROW_L+32, " ", TXT_ARROW_R+32, " MOVE     A SWING", 0
badm_key2: .byte "B JUMP    X SIP BEER", 0
