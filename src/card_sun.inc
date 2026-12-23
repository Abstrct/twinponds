; SPF COLIN: everything the shared screens say about this event. Strings, small
; numbers and the ghost records. cards.s / boot.s / game.s build their tables from it.
; Reference for each field: docs/EVENTS.md ("The card file").
sun_name:   .byte "SPF COLIN", 0            ; 20 max
sun_place:  .byte "FULL SUN", 0
sun_goal:   .byte "COVER COLIN. HE HATES IT.", 0            ; 27 max: drawn on the sign by tools/art_cards.py
sun_finish: .byte "COLIN IS PROTECTED!", 0            ; ev_fail 0 header, 20 max
sun_fail1:  .byte "COLIN IS A LOBSTER!", 0            ; ev_fail 1
sun_fail4:  .byte "COLIN LEFT!", 0            ; ev_fail 4 (idle)

; ev_break rows: base, bonus, penalty (12 max)
sun_base: .byte "COVERAGE", 0
sun_bonus: .byte "STYLE", 0
sun_pen: .byte "EYES, MOUTH", 0
; grey words after those labels (label + words <= 17), finished / failed run; 0 = none
sun_rb = 0
sun_rn = 0
sun_rp = 0
sun_fb = 0
sun_fn = 0
sun_fp = 0
; why a failed run scored what it did, ev_fail 1-4 (26 a line, $0A = second line)
sun_note1: .byte "YOU HAD ONE JOB. STILL,", $0A, "WHAT YOU COVERED PAID", 0
sun_note2: .byte "THE SUN WON", 0
sun_note3: .byte "LET COLIN GO FREE.", $0A, "WHAT YOU COVERED PAID", 0
sun_note4: .byte "YOU STARED FOR 10 SECONDS", $0A, "HE WENT FOR A SANDWICH", 0
; nothing earned at all on the ev_fail bits in STILL: this line instead
sun_STILL = $06
sun_still: .byte "COLIN WILL REMEMBER THIS", 0

; ev_stat labels, and which two the card shows (finish / failed)
sun_stat0: .byte "COATS", 0
sun_stat1: .byte "EYE HITS", 0
sun_stat2: .byte "BITS COVERED", 0
sun_stat3: .byte "BITS BURNT", 0
.define sun_PICK  0, 1
.define sun_PICKF 2, 3
sun_KEEP = 0
sun_KEEPF = 0
sun_MUST = 0
sun_PCOUNT = 0          ; 1 + ev_stat whose count x PRATE is the penalty
sun_PRATE = 0
sun_BSFIX = 0           ; finish base = BSFIX + seconds x BSRATE, itemised
sun_BSRATE = 0
sun_bslab = 0
.define sun_OF 0, 0, 0, 0   ; 1 = print that stat as "N OF ev_stat3"
sun_PARTSTAT = 0        ; a finish with this ev_stat below PARTNEED gets part ("#" = the stat)
sun_PARTNEED = 1        ; (not one whole coat: he's neither protected nor a lobster)
sun_part: .byte "MEDIUM RARE, COLIN!", 0

; ev_style sources (14 max)
sun_sty0: .byte "CLEAN HITS", 0
sun_sty1: .byte "NICE RUBS", 0
sun_sty2: .byte "NO EYES!", 0
sun_sty3: .byte "BULLSEYES", 0
sun_sty4: .byte "PRANKS", 0
sun_styo: .byte "OTHER STYLE", 0

; attract demo: the banner row, and the row trick callouts print on
sun_DEMOROW = 27
sun_TRICKROW = 25

; ghost records, best first (8-letter names)
.macro sun_records
    REC 4400, "SPF 100"
    REC 3300, "ZINC"
    REC 2300, "PARASOL"
    REC 1500, "TOMATO"
    REC 900, "LOBSTER"
.endmacro

; the controls again, on the pause menu (two lines, 23 max)
sun_key1: .byte "D-PAD AIM   A SQUIRT", 0
sun_key2: .byte "B RUB IT IN", 0
