; SMOKE FOLLOWS YOU: everything the shared screens say about this event. Strings, small
; numbers and the ghost records. cards.s / boot.s / game.s build their tables from it.
; Reference for each field: docs/EVENTS.md ("The card file").
fire_name:   .byte "SMOKE FOLLOWS YOU", 0            ; 20 max
fire_place:  .byte "THE FIRE PIT", 0
fire_goal:   .byte "ROAST. EAT. DON'T BREATHE.", 0            ; 27 max: drawn on the sign by tools/art_cards.py
fire_finish: .byte "FIRE'S OUT!", 0            ; ev_fail 0 header, 20 max
fire_fail1:  .byte "COUGHED OUT!", 0            ; ev_fail 1
fire_fail4:  .byte "FELL ASLEEP!", 0            ; ev_fail 4 (idle)

; ev_break rows: base, bonus, penalty (12 max)
fire_base: .byte "MARSHMALLOWS", 0
fire_bonus: .byte "STYLE", 0
fire_pen: .byte "COUGHS", 0
; grey words after those labels (label + words <= 17), finished / failed run; 0 = none
fire_rb = 0
fire_rn = 0
fire_rp = 0
fire_fb = 0
fire_fn = 0
fire_fp = 0
; why a failed run scored what it did, ev_fail 1-4 (26 a line, $0A = second line)
fire_note1: .byte "THREE FITS IS PLENTY", $0A, "WHAT YOU ATE STILL PAYS", 0
fire_note2: .byte "THE FIRE WENT OUT", 0
fire_note3: .byte "WENT TO BED EARLY", $0A, "WHAT YOU ATE STILL PAYS", 0
fire_note4: .byte "10 S OF JUST SITTING", $0A, "VERY NICE. NO POINTS.", 0
; nothing earned at all on the ev_fail bits in STILL: this line instead
fire_STILL = $16
fire_still: .byte "NOBODY FED YOU", 0

; ev_stat labels, and which two the card shows (finish / failed)
fire_stat0: .byte "EATEN", 0
fire_stat1: .byte "PERFECT ONES", 0
fire_stat2: .byte "COUGHING FITS", 0
fire_stat3: .byte "ON FIRE", 0
.define fire_PICK  0, 1
.define fire_PICKF 0, 2
fire_KEEP = 0
fire_KEEPF = 0
fire_MUST = 0
fire_PCOUNT = 0          ; (a fit costs more each time: no "3 AT 200")
fire_PRATE = 0
fire_BSFIX = 0           ; finish base = BSFIX + seconds x BSRATE, itemised
fire_BSRATE = 0
fire_bslab = 0
.define fire_OF 0, 0, 0, 0   ; 1 = print that stat as "N OF ev_stat3"
fire_PARTSTAT = $FF      ; a finish with this ev_stat below PARTNEED gets part ("#" = the stat)
fire_PARTNEED = 0
fire_part = 0

; ev_style sources (14 max)
fire_sty0: .byte "PERFECT ROASTS", 0
fire_sty1: .byte "GOLDEN STREAK", 0
fire_sty2: .byte "SMOKED FRIENDS", 0
fire_sty3: .byte "CAMP TRICKS", 0
fire_sty4: .byte "WHITE RABBITS", 0
fire_styo: .byte "OTHER STYLE", 0

; attract demo: the banner row, and the row trick callouts print on
fire_DEMOROW = 26
fire_TRICKROW = 5

; ghost records, best first (8-letter names)
.macro fire_records
    REC 4500, "SMOKEY"
    REC 3700, "S'MORES"
    REC 2800, "EMBER"
    REC 2000, "GUITAR"
    REC 1200, "COUGHER"
.endmacro

; the controls again, on the pause menu (two lines, 23 max)
fire_key1: .byte TXT_ARROW_L+32, " ", TXT_ARROW_R+32, " WALK ROUND", 0
fire_key2: .byte "A ROAST    B RABBITS!", 0
