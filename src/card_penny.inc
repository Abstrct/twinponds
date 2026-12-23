; PENNY VS BLACK FLIES: everything the shared screens say about this event. Strings, small
; numbers and the ghost records. cards.s / boot.s / game.s build their tables from it.
; Reference for each field: docs/EVENTS.md ("The card file").
penny_name:   .byte "PENNY VS BLACK FLIES", 0            ; 20 max
penny_place:  .byte "THE YARD", 0
penny_goal:   .byte "CHOMP EVERY LAST ONE", 0            ; 27 max: drawn on the sign by tools/art_cards.py
penny_finish: .byte "GOOD GIRL, PENNY!", 0            ; ev_fail 0 header, 20 max
penny_fail1:  .byte "LAP TIME, PENNY!", 0            ; ev_fail 1
penny_fail4:  .byte "NAP TIME!", 0            ; ev_fail 4 (idle)

; ev_break rows: base, bonus, penalty (12 max)
penny_base: .byte "FLIES", 0
penny_bonus: .byte "COMBO+STYLE", 0
penny_pen: .byte "WASP STINGS", 0
; grey words after those labels (label + words <= 17), finished / failed run; 0 = none
penny_rb = 0
penny_rn = 0
penny_rp = 0
penny_fb = 0
penny_fn = 0
penny_fp = 0
; why a failed run scored what it did, ev_fail 1-4 (26 a line, $0A = second line)
penny_note1: .byte "FIVE WASPS, FIVE TOO MANY", $0A, "FLIES EATEN STILL PAY", 0
penny_note2: .byte "THE FLIES THANK YOU", 0
penny_note3: .byte "CALLED INSIDE", $0A, "FLIES EATEN STILL PAY", 0
penny_note4: .byte "SHE FOUND A SUNBEAM", $0A, "11 S WITHOUT A STEP", 0
; nothing earned at all on the ev_fail bits in STILL: this line instead
penny_STILL = $16
penny_still: .byte "NOT ONE SINGLE FLY", 0

; ev_stat labels, and which two the card shows (finish / failed)
penny_stat0: .byte "FLIES EATEN", 0
penny_stat1: .byte "BEST COMBO", 0
penny_stat2: .byte "WASP STINGS", 0
penny_stat3: .byte "DEER FLIES", 0
.define penny_PICK  0, 1
.define penny_PICKF 0, 2
penny_KEEP = 0
penny_KEEPF = 0
penny_MUST = 0
penny_PCOUNT = 0          ; 1 + ev_stat whose count x PRATE is the penalty
penny_PRATE = 0
penny_BSFIX = 0           ; finish base = BSFIX + seconds x BSRATE, itemised
penny_BSRATE = 0
penny_bslab = 0
.define penny_OF 0, 0, 0, 0   ; 1 = print that stat as "N OF ev_stat3"
penny_PARTSTAT = $FF      ; a finish with this ev_stat below PARTNEED gets part ("#" = the stat)
penny_PARTNEED = 0
penny_part = 0

; ev_style sources (14 max)
penny_sty0: .byte "COMBOS", 0
penny_sty1: .byte "AIR + TRICKS", 0
penny_sty2: .byte "BIG FLIES", 0
penny_sty3: .byte "ZOOMIES", 0
penny_sty4: .byte "SWARM CLEARS", 0
penny_styo: .byte "OTHER STYLE", 0

; attract demo: the banner row, and the row trick callouts print on
penny_DEMOROW = 26
penny_TRICKROW = 4

; ghost records, best first (8-letter names)
.macro penny_records
    REC 5000, "PENNY"
    REC 3900, "BLACKFLY"
    REC 2800, "SKUNK"
    REC 1800, "CHIPMUNK"
    REC 900, "DEERFLY"
.endmacro

; the controls again, on the pause menu (two lines, 23 max)
penny_key1: .byte TXT_ARROW_L+32, " ", TXT_ARROW_R+32, " RUN     ", TXT_ARROW_U+32, " AIM UP", 0
penny_key2: .byte "A CHOMP      B JUMP", 0
