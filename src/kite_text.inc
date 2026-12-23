; GO FLY A KITE, part 3: words and numbers.
.a8
.i16
str_tension: .byte "TENSION", 0
str_ft:      .byte "FT", 0
str_tm:      .byte "TIME", 0
str_score:   .byte "SCORE", 0

hud_static:
    PRINT 1, 1, TP_WHITE, str_tm
    PRINT 21, 1, TP_WHITE, str_score
    PRINT 1, 2, TP_WHITE, str_tension
    PRINT 29, 2, TP_WHITE, str_ft
    ; the time, the height and the score before the off
    A16
    lda #(PLAY_T / 60)
    sta tmp1
    A8
    ldx #(1*32 + 6)
    ldy #2
    lda #($20 | (TP_WHITE << 2))
    jsl txt_num
    jsr hud_alt
    jsr hud_mul
    jmp hud_pts

; one piece of text a frame, so uploads never pile up
; carry set if it's too late in the tick to write anything: words take longer in the rain. A8
no_time:
    ldx #200
    lda k_rain
    beq :+
    ldx #165
:   jsr past_x
    A8
    rts

hud_tick:
    lda k_state
    cmp #ST_DONE
    bne @go
    rts
@go:
    lda k_busy                  ; (this frame's upload is spoken for)
    beq *+3
    rts
    lda k_ppend
    beq @np
    inc k_ppend                 ; 1: the frame a trick lands on has enough to do
    cmp #1
    bne @line
    rts
@line:
    jsr no_time                 ; (nor if there's no time for it: next time round will do, but six is enough)
    bcc :+
    lda k_ppend
    cmp #9
    bcs :+
    rts
:   stz k_ppend
    jmp say_line
@np:
    jsr no_time
    bcc @ok
    rts
@ok:
    lda k_due
    bne @pts
    A16
    lda k_ptime
    beq @nt
    dec k_ptime
    bne @nt
    A8
    ldx #(CALL_ROW*32)
    jsl txt_strip_off
    jsr rain_call
    ldx #$0000
    stx k_ppts
    rts
@nt:
    A8
    lda k_tick
    and #$07
    beq @alt
    cmp #2
    beq @pts
    cmp #4
    beq @time
    cmp #6
    beq @pts
    cmp #1
    beq @mul
    cmp #3
    bne @x0
    ldx k_paid                  ; the word on the gauge is green while the green pays
    cpx k_payw
    beq @x0
    jmp hud_word
@x0:
    rts
@mul:
    lda k_mult
    cmp k_hmul
    beq @x
    jmp hud_mul
@alt:
    lda k_state
    bne @x
    ldx k_aq+1
    cpx k_hida
    beq @x
    jmp hud_alt
@pts:
    A16
    stz k_due
    jsr sum_tot
    cmp k_hidp
    A8
    beq @x
    jmp hud_pts
@time:
    A16
    lda k_time                  ; (0 means it's over)
    clc
    adc #59
    sta WRDIVL
    A8
    lda #60
    sta WRDIVB
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    lda RDDIVL
    cmp k_hud
    beq @x
    sta k_hud
    sta tmp1
    stz tmp1+1
    ldy #$0000
    cmp #10
    bcs @c
    ldy #(TP_RED << 2)
@c:
    tya
    ora #$20
    ldx #(1*32 + 6)
    ldy #2
    jsl txt_num
@x: rts

hud_alt:
    A16
    lda k_aq+1
    sta k_hida
    bpl @p
    lda #$0000
@p: sta tmp1
    A8
    ldx #(2*32 + 25)
    ldy #3
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_num
    rts
hud_pts:
    A16
    jsr sum_tot
    sta k_hidp
    sta tmp1
    A8
    ldx #(1*32 + 26)
    ldy #5
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_num
    rts

hud_word:
    ldx k_paid
    stx k_payw
    phk
    pla
    sta ptr0+2
    lda word_pal,x
    ldx #.loword(str_tension)
    stx ptr0
    ldx #(2*32 + 1)
    jsl txt_print
    rts
word_pal: .byte $20, $20 | (TP_GREEN << 2), $20 | (TP_RED << 2)

; what a trick is worth just now, in the colour of the height that gives it
hud_mul:
    lda k_mult
    sta k_hmul
    clc
    adc #'0'
    sta LINEB+1
    lda #'X'
    sta LINEB
    stz LINEB+2
    ldx #.loword(LINEB)
    stx ptr0
    lda #$7E
    sta ptr0+2
    lda k_mult
    TAXB
    lda mul_pal,x
    ldx #(2*32 + 22)
    jsl txt_print
    rts
mul_pal: .byte $20, $20, $20 | (TP_GREEN << 2), $20 | (TP_CYAN << 2), $20 | (TP_YELLOW << 2), $20 | (TP_ORANGE << 2), $20 | (TP_PINK << 2)

sum_tot:                        ; A16: -> A = the score as it stands
    .a16
    jsr sum_bonus
    clc
    adc k_base
    sec
    sbc k_pen
    sta k_tot
    rts
    .a8

sum_bonus:
    .a16
    lda k_sty
    clc
    adc k_sty+2
    adc k_sty+4
    adc k_sty+6
    adc k_sty+8
    sta k_bonus
    rts
    .a8

; the callout on its strip, and what it paid on the end of it
say_line:
    A16
    lda k_ptr
    sta ptr0
    A8
    phk
    pla
    sta ptr0+2
    ldy #$0000
@c: lda [ptr0],y
    beq @end
    sta LINEB,y
    iny
    cpy #28
    bne @c
@end:
    ldx k_ppts
    beq @done
    lda #' '
    sta LINEB,y
    iny
    lda #'+'
    sta LINEB,y
    iny
    stz tmp4                    ; (a digit's been written)
    A16
    lda k_ppts
    ldx #$0000
@d: stz tmp0                    ; thousands, hundreds, tens, ones
@s: cmp say_ten,x
    bcc @w
    sbc say_ten,x
    inc tmp0
    bra @s
@w: pha
    A8
    lda tmp0
    ora tmp4
    beq @nz
    lda #$01
    sta tmp4
    lda tmp0
    clc
    adc #'0'
    sta LINEB,y
    iny
@nz:
    A16
    pla
    inx
    inx
    cpx #8
    bne @d
    A8
@done:
    lda #$00
    sta LINEB,y
    ldx #.loword(LINEB)
    stx ptr0
    lda #$7E
    sta ptr0+2
    ldx #(CALL_ROW*32)
    lda k_ppal
    asl a
    asl a
    ora #$20
    pha                         ; (the strip's edges want empty cells: no rain there)
    phx
    lda k_rain
    beq :+
    jsr rain_lips
:
    plx
    pla
    jsl txt_strip
rain_call:                      ; it rains on either side of the words, too, and over and under
    lda k_rain
    beq @x
    lda #3                      ; (the next three frames)
    sta k_rlip
@x: rts
say_ten: .word 1000, 100, 10, 1

; ------------------------------------------------------------------ the result
k_score:
    A16
    jsr sum_bonus
    lda k_base
    sta ev_break
    lda k_bonus
    sta ev_break+2
    lda k_pen
    sta ev_break+4
    jsr sum_tot
    cmp #10000
    bcc @cap
    lda #9999
@cap:
    sta ev_score
    ldx #$0008
@s: lda k_sty,x
    sta ev_style,x
    dex
    dex
    bpl @s
    lda k_best
    sta ev_stat
    lda k_loops
    sta ev_stat+2
    lda k_lost
    sta ev_stat+4
    lda k_up
    sta WRDIVL
    A8
    lda #60
    sta WRDIVB
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    ldx RDDIVL
    stx ev_stat+6
    lda k_quit
    sta ev_fail
    rts

; ------------------------------------------------------------------ callouts (28 at most)
str_l1:     .byte "LOOP!", 0
str_l2:     .byte "DOUBLE LOOP!", 0
str_l3:     .byte "LOOPY LOON!", 0
str_l4:     .byte "LOOP DE DOUBLE LOOP!", 0
str_l5:     .byte "SPIN CYCLE!", 0
str_l6:     .byte "CALL AN ADULT!", 0
str_l7:     .byte "OK, YOU'RE DIZZY", 0
str_old:    .byte "SEEN IT. MIX IT UP!", 0
str_five:   .byte "FIVE DIFFERENT TRICKS!", 0
; (how to do it, not only what it's called: 28 at most)
try_loopr:  .byte "TRY: HOLD ", TXT_ARROW_R+32, " FOR A LOOP", 0
try_loopl:  .byte "TRY: LOOP THE OTHER WAY", 0
try_three:  .byte "TRY: 3 LOOPS IN ONE GO", 0
try_eight:  .byte "TRY: LOOP LEFT, THEN RIGHT", 0
try_close:  .byte "TRY: DIVE AND SKIM THE POND", 0
try_kiss:   .byte "TRY: DIP THE TAIL, PULL UP", 0
try_tree:   .byte "TRY: FLY CLOSE TO THE TREE", 0
try_geese:  .byte "TRY: FLY JUST OVER THE GEESE", 0
try_ring:   .byte "TRY: FLY THROUGH THE RING", 0
try_ball:   .byte "TRY: POP THE BALLOON", 0
try_hat:    .byte "TRY: SNATCH THE STRAW HAT", 0
try_bolt:   .byte "TRY: CATCH THE LIGHTNING", 0
try_plane:  .byte "TRY: PHOTOBOMB THE PLANE", 0
try_t1:     .byte "TRY: CLIMB OVER THE TREES", 0
try_t2:     .byte "TRY: CLIMB OVER THE CLOUDS", 0
try_t3:     .byte "TRY: CLIMB PAST 500 FT", 0
str_eight:  .byte "FIGURE EIGHT!", 0
str_close:  .byte "CLOSE ONE!", 0
str_kiss:   .byte "POND KISS!", 0
str_dare:   .byte "TEASED THE TREE!", 0
str_pop:    .byte "POP!", 0
str_hat:    .byte "HAT TRICK!", 0
str_gothat: .byte "THE HAT! NOW CLIMB!", 0
str_geese:  .byte "BUZZED THE GEESE!", 0
str_therm:  .byte "THERMAL! GOING UP!", 0
str_plane:  .byte "PHOTOBOMBED A PLANE!", 0
str_moon:   .byte "ONE SMALL STEP!", 0
str_bolt:   .byte "LIGHTNING! CATCH IT?", 0
str_ben:    .byte "HYDRO'S OUT!", 0
str_t1:     .byte "TREETOPS: TRICKS X2!", 0
str_t2:     .byte "CLOUDS: TRICKS X3!", 0
str_t3:     .byte "500 FEET: TRICKS X4!", 0
str_storm:  .byte "STORM COMING! HOLD ON!", 0
str_rode:   .byte "RODE OUT THE STORM!", 0
str_gust:   .byte "GUST COMING! GET SET...", 0
str_ca:     .byte "TAP A: CLIMB. KEEP IT GREEN", 0
str_pays:   .byte "GREEN PAYS. STAY IN IT!", 0
str_cb:     .byte "TENSION'S UP! HOLD B", 0
str_cs:     .byte TXT_ARROW_L+32, " AND ", TXT_ARROW_R+32, " STEER THE KITE", 0
str_cl:     .byte "HOLD ", TXT_ARROW_R+32, " TO LOOP THE LOOP", 0
str_red:    .byte "TOO TIGHT! LET OUT: B!", 0
str_ease:   .byte "THAT'LL DO! LET GO OF B", 0
str_low:    .byte "GOING LIMP! PUMP A", 0
str_stall:  .byte "GONE LIMP! PUMP A, PUMP A!", 0
str_saved:  .byte "GOT IT BACK!", 0
str_time:   .byte "TIME! REEL IT IN!", 0
str_idle:   .byte "NOBODY'S FLYING THIS", 0
str_gwarn:  .byte "GEESE! STAY ABOVE THEM", 0
str_bump:   .byte "HONK! MIND THE WINGS!", 0
str_snap:   .byte "SNAP! NEXT STOP: QUEBEC", 0
str_pond:   .byte "SPLOOSH! A SUBMARINE!", 0
str_tree:   .byte "CHOMP! THE TREE SAYS MMM", 0
str_goose:  .byte "HONK! IT'S HER KITE NOW", 0
str_wrap:   .byte "HEY! ONE FRIEND, WRAPPED", 0
str_raft:   .byte "BONK! RIGHT ON THE NOGGIN", 0
str_k1:     .byte "KITE 1: THE GOOD ONE", 0
str_k2:     .byte "KITE 2: THE BED SHEET", 0
str_k3:     .byte "KITE 3: THE PIZZA BOX", 0
