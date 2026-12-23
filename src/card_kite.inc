; GO FLY A KITE: everything the shared screens say about this event. Strings, small
; numbers and the ghost records. cards.s / boot.s / game.s build their tables from it.
; Reference for each field: docs/EVENTS.md ("The card file").
kite_name:   .byte "GO FLY A KITE", 0            ; 20 max
kite_place:  .byte "OVER THE POND", 0
kite_goal:   .byte "KEEP IT GREEN. MIX TRICKS.", 0            ; 27 max: drawn on the sign by tools/art_cards.py
kite_finish: .byte "REELED IT IN!", 0            ; ev_fail 0 header, 20 max
kite_fail1:  .byte "OUT OF KITES!", 0            ; ev_fail 1
kite_fail4:  .byte "NO WIND, NO WILL!", 0            ; ev_fail 4 (idle)

; ev_break rows: base, bonus, penalty (12 max)
kite_base: .byte "AIRTIME", 0
kite_bonus: .byte "TRICKS", 0
kite_pen: .byte "CRASHES", 0
; grey words after those labels (label + words <= 17), finished / failed run; 0 = none
kite_rb = 0
kite_rn = 0
kite_rp = 0
kite_fb = 0
kite_fn = 0
kite_fp = 0
; why a failed run scored what it did, ev_fail 1-4 (26 a line, $0A = second line)
kite_note1: .byte "THREE KITES, ONE POND", $0A, "TIP: LET OUT IN A GUST", 0
kite_note2: .byte "THE WIND DIED", 0
kite_note3: .byte "TIED IT TO THE DUCK", $0A, "TIP: LOOP UP HIGH", 0
kite_note4: .byte "NOBODY HELD THE STRING", $0A, "TAP A TO CLIMB", 0
; nothing earned at all on the ev_fail bits in STILL: this line instead
kite_STILL = $16
kite_still: .byte "KITES GO UP, USUALLY", 0

; ev_stat labels, and which two the card shows (finish / failed)
kite_stat0: .byte "BEST HEIGHT FT", 0
kite_stat1: .byte "LOOPS", 0
kite_stat2: .byte "KITES LOST", 0
kite_stat3: .byte "SECONDS UP", 0
.define kite_PICK  0, 1
.define kite_PICKF 0, 3
kite_KEEP = 0
kite_KEEPF = 0
kite_MUST = 0
kite_PCOUNT = 3          ; 1 + ev_stat whose count x PRATE is the penalty
kite_PRATE = 50
kite_BSFIX = 0           ; finish base = BSFIX + seconds x BSRATE, itemised
kite_BSRATE = 0
kite_bslab = 0
.define kite_OF 0, 0, 0, 0   ; 1 = print that stat as "N OF ev_stat3"
kite_PARTSTAT = $FF      ; a finish with this ev_stat below PARTNEED gets part ("#" = the stat)
kite_PARTNEED = 0
kite_part = 0

; ev_style sources (14 max)
kite_sty0: .byte "LOOPS", 0
kite_sty1: .byte "POND AND TREE", 0
kite_sty2: .byte "GEESE, BALLOON", 0
kite_sty3: .byte "HEIGHT, STORM", 0
kite_sty4: .byte "MIXING IT UP", 0
kite_styo: .byte "OTHER STYLE", 0

; attract demo: the banner row, and the row trick callouts print on
kite_DEMOROW = 26
kite_TRICKROW = 5

; ghost records, best first (8-letter names)
.macro kite_records
    REC 3600, "NIMBUS"
    REC 2900, "BENJAMIN"
    REC 2200, "OSPREY"
    REC 1600, "TANGLE"
    REC 1000, "TREETOP"
.endmacro

; the controls again, on the pause menu (two lines, 23 max)
kite_key1: .byte TXT_ARROW_L+32, " ", TXT_ARROW_R+32, " STEER     A REEL", 0
kite_key2: .byte "B LET OUT", 0
