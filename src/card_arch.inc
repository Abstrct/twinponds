; MEADOW ARCHERY: everything the shared screens say about this event. Strings, small
; numbers and the ghost records. cards.s / boot.s / game.s build their tables from it.
; Reference for each field: docs/EVENTS.md ("The card file").
arch_name:   .byte "MEADOW ARCHERY", 0            ; 20 max
arch_place:  .byte "THE DANDELION FIELD", 0
arch_goal:   .byte "9 ARROWS. HIT THE GOLD.", 0            ; 27 max: drawn on the sign by tools/art_cards.py
arch_finish: .byte "QUIVER EMPTY!", 0            ; ev_fail 0 header, 20 max
arch_fail1:  .byte "ALL ARROWS LOST!", 0            ; ev_fail 1
arch_fail4:  .byte "FELL ASLEEP!", 0            ; ev_fail 4 (idle)

; ev_break rows: base, bonus, penalty (12 max)
arch_base: .byte "TARGET", 0
arch_bonus: .byte "STYLE", 0
arch_pen: .byte "OOPS", 0
; grey words after those labels (label + words <= 17), finished / failed run; 0 = none
arch_rb = 0
arch_rn = 0
arch_rp = 0
arch_fb = 0
arch_fn = 0
arch_fp = 0
; why a failed run scored what it did, ev_fail 1-4 (26 a line, $0A = second line)
arch_note1: .byte "NINE ARROWS, NO FOAM", $0A, "THE MOWER WILL FIND THEM", 0
arch_note2: .byte "OUT OF DAYLIGHT", $0A, "ONLY ARROWS SHOT PAY", 0
arch_note3: .byte "PUT THE BOW DOWN", $0A, "ONLY ARROWS SHOT PAY", 0
arch_note4: .byte "12 S WITHOUT A BUTTON", $0A, "THE BUGS GOT YOU", 0
; nothing earned at all on the ev_fail bits in STILL: this line instead
arch_STILL = $16
arch_still: .byte "THE TARGET WINS", 0

; ev_stat labels, and which two the card shows (finish / failed)
arch_stat0: .byte "BULLSEYES", 0
arch_stat1: .byte "ARROWS LOST", 0
arch_stat2: .byte "ON TARGET", 0
arch_stat3: .byte "ARROWS SHOT", 0
.define arch_PICK  0, 2
.define arch_PICKF 2, 1
arch_KEEP = 0
arch_KEEPF = 0
arch_MUST = 0
arch_PCOUNT = 0          ; 1 + ev_stat whose count x PRATE is the penalty
arch_PRATE = 0
arch_BSFIX = 0           ; finish base = BSFIX + seconds x BSRATE, itemised
arch_BSRATE = 0
arch_bslab = 0
.define arch_OF 0, 0, 1, 0   ; 1 = print that stat as "N OF ev_stat3"
arch_PARTSTAT = $FF      ; a finish with this ev_stat below PARTNEED gets part ("#" = the stat)
arch_PARTNEED = 0
arch_part = 0

; ev_style sources (14 max)
arch_sty0: .byte "GOLD STREAK", 0
arch_sty1: .byte "ROBIN HOOD", 0
arch_sty2: .byte "WIND READER", 0
arch_sty3: .byte "ATV HITS", 0
arch_sty4: .byte "SURPRISES", 0
arch_styo: .byte "OTHER STYLE", 0

; attract demo: the banner row, and the row trick callouts print on
arch_DEMOROW = 26
arch_TRICKROW = 4

; ghost records, best first (8-letter names)
.macro arch_records
    REC 5200, "BULLSEYE"
    REC 4200, "ROBIN"
    REC 3200, "DEERFLY"
    REC 2200, "DANDY"
    REC 1200, "SPLINTER"
.endmacro

; the controls again, on the pause menu (two lines, 23 max)
arch_key1: .byte "D-PAD AIM", 0
arch_key2: .byte "A HOLD TO DRAW, LET GO", 0
