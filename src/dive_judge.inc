; POLAR DIVE: what the entry was worth, what it's called, and the words.

; ------------------------------------------------------------------ judging
judge:
    A16
    jsr total
    sta tmp7                    ; (what the turn was worth before this)
    pha
    stz repeat
    ; which end first, and how far off straight?
    lda ang
    clc
    adc #$4000
    asl a
    lda #0
    bcs @hd                     ; $4000-$BFFF: head first
    inc a
@hd:
    sta feet
    jsr err_now
    bpl @ep
    eor #$FFFF
    inc a
@ep:
    xba
    and #$00FF
    sta eerr
    ; half somersaults, to the nearest
    lda netrot
    sta tmp0
    lda netrot+2
    sta tmp1
    bpl @rp
    lda #0
    sec
    sbc tmp0
    sta tmp0
    lda #0
    sbc tmp1
    sta tmp1
@rp:
    lda tmp0
    clc
    adc #$4000
    sta tmp0
    lda tmp1
    adc #0
    asl tmp0
    rol a
    cmp #12
    bcc @hc
    lda #12
@hc:
    sta halves
    clc
    adc spins2
    sta spins2
    ; how hard: 0-10 from the speed at the water
    lda vy
    sec
    sbc #275
    bcs @v0
    lda #0
@v0:
    sta tmp0
    A8
    lda #12
    jsl div16
    A16
    lda tmp0
    cmp #11
    bcc @v1
    lda #10
@v1:
    sta tmp6
    ; the kind of entry
    ldx #EN_CANNON
    lda pose
    cmp #PO_TUCK
    bne @e1
    lda tk_t
    cmp #8
    bcs @ent
@e1:
    ldx #EN_FLOP
    lda eerr
    cmp #54
    bcs @ent
    ldx #EN_CLEAN
    cmp #13
    bcc @ent
    inx
    cmp #26
    bcc @ent
    inx
@ent:
    stz unfold
    cpx #EN_MESSY               ; straight, but only just out of his tuck: half open
    bcs @en2
    lda poset
    cmp #10
    bcs @en2
    inc unfold
    ldx #EN_MESSY
@en2:
    stx entry
    jsr school
    txa
    asl a
    tax
    jsr (.loword(@quals),x)
    ; --- what was in it ---
    lda halves
    asl a
    tax
    lda half_pts,x
    sta tmp5
    ldx twists
    beq @tw0
@tw:
    clc
    adc #85
    dex
    bne @tw
@tw0:
    ldx #0
    lsr mods                    ; pike
    bcc @m1
    inx
    adc #64
@m1:
    lsr mods
    bcc @m2
    inx
    clc
    adc #55
@m2:
    lsr mods
    bcc @m3
    inx
@m3:
    ldy halves
    cpy #2
    bcc @m4
    inx
@m4:
    txa                         ; mixing things is the point: every extra one's worth more than the last
    asl a
    tax
    lda mix_pts,x
    clc
    adc tmp5
    sta tmp5
    A8
    jsr mods_again              ; (the shifts ate them)
    lda mods
    beq @m6
    lda #8                      ; (found the other three buttons)
    jsr hint_done
@m6:
    A16
    ; --- have we seen this one? ---
    lda mods
    asl a
    asl a
    asl a
    asl a
    ldx entry
    cpx #EN_CANNON
    beq @k1                     ; (one cannonball is much like another)
    ora halves
@k1:
    sta tmp0
    lda entry
    cmp #EN_FLOP
    bcs @k2
    lda #0
@k2:
    xba
    ora tmp0
    inc a
    ldx #0
@kl:
    cpx dive2
    bcs @kn
    cmp seen,x
    bne @k3
    ldy #1
    sty repeat
@k3:
    inx
    inx
    bra @kl
@kn:
    sta seen,x
    ; --- points: tricks x how it ended / 16 ---
    lda entry
    tax
    lda ent_mult,x
    and #$00FF
    tax
    lda #0
@mu:
    clc
    adc tmp5
    dex
    bne @mu
    lsr a
    lsr a
    lsr a
    lsr a
    ldx repeat
    beq @r1
    lsr a
@r1:
    clc
    adc styl+0
    sta styl+0
    ; --- entries ---
    lda entry
    asl a
    tax
    jsr (.loword(@bonus),x)
    ; --- elegance, or the total lack of it ---
    lda edgeq
    cmp #3
    beq @noel
    lda moon
    beq @nm
    lda styl+8
    clc
    adc #100
    sta styl+8
@nm:
    lda photo
    beq @noel
    lda styl+8
    clc
    adc #80
    sta styl+8
@noel:
    ; --- the cards. A friend: fair, mostly
    lda tmp5
    sta tmp0
    A8
    lda #55
    jsl div16
    A16
    lda tmp0
    cmp #10
    bcc @f1
    lda #10
@f1:
    sec
    adc qual
    lsr a
    bne @f2
    inc a
@f2:
    ldx repeat                  ; seen it
    beq @f3
    lsr a
    inc a
@f3:
    sta cards
    ; the dog: SPLASH
    lda wet
    cmp #3
    bcs @d1
    lda #3
@d1:
    sta cards+2
    ; the goose hates you. Very rarely it forgets to
    ldx soak
    bne @g0
    lda entry                   ; (only ever for a clean one)
    bne @gm
    lda qual
    cmp #9
    bcc @gm
    lda tmp5
    cmp #700
    bcc @gm
    lda #9
    bra @g1
@g0:
    lda #0
    bra @g1
@gm:
    lda cards
    lsr a
    lsr a
@g1:
    sta cards+4
    clc
    adc cards
    adc cards+2
    sta tmp0
    asl a                       ; 13 x (their sum - 7)
    adc tmp0
    asl a
    asl a
    adc tmp0
    sec
    sbc #91
    bcs @b7
    lda #0
    clc
@b7:
    clc
    adc base
    sta base
    jsr total
    sta tmp0
    pla
    eor #$FFFF
    sec
    adc tmp0
    sta dpts
    ; --- the name, and how it ended ---
    lda halves
    lsr a
    sta shown
    A8
    jsr build_name
    stz pq_n
    jsr name_key
    lda pill_k                  ; the name's up there already? A moment more, then
    cmp #PK_SAY
    bne @say
    lda pill_n
    beq @say
    cpx pkey
    bne @say
    ldx pill_a
    A16
    txa
    clc
    adc #10
    cmp #34
    bcs @up
    lda #34
@up:
    sta pill_m
    A8
    bra @named
@say:
    ldx #.loword(rowbuf)
    lda #TP_YELLOW
    ldy #30
    jsr say
@named:
    lda entry
    asl a
    ora feet
    TAXB
    lda verd_pal,x
    pha
    txa
    asl a
    TAXB
    lda verd_txt,x
    sta tmp0
    lda verd_txt+1,x
    sta tmp0+1
    ldx tmp0
    lda unfold
    beq @nuf
    ldx #.loword(tx_unfold)
@nuf:
    lda entry
    cmp #EN_FLOP
    bne @vt
    lda st_t
    cmp #12
    bcc @vt
    ldx #.loword(tx_max)
@vt:
    pla
    ldy #44
    jmp say

.a16
@quals: .addr @q_clean, @q_ok, @q_messy, @q_flop, @q_cannon
@bonus: .addr @b_clean, @b_ok, @b_messy, @b_flop, @b_cannon

@q_clean:
    lda eerr
    lsr a
    lsr a
    clc
    adc feet
    eor #$FFFF
    clc
    adc #11
    ldx #1
    bra @qset
@q_ok:
    ldx #4
    lda #7
    ldy eerr
    cpy #16
    bcc @qset
    lda #5
    bra @qset
@q_messy:
    ldx #7
    lda #4
    ldy eerr
    cpy #38
    bcc @qset
    lda #2
    bra @qset
@q_flop:
    inc flops
    lda tmp6
    lsr a
    clc
    adc #4
    ldx #10
    ldy st_t
    cpy #12
    bcc @qset
    inc a
    ldx #11
    bra @qset
@q_cannon:
    ldx #9
    lda tmp6
    cmp #9
    bcc @nsoak
    ldx #11
    ldy #1
    sty soak
@nsoak:
    lsr a
    clc
    adc #5
@qset:
    stx wet
    ldy edgeq
    cpy #3
    bne @qs
    lda #1                      ; falling in isn't a dive
@qs:
    sta qual
    rts

@b_clean:                       ; 110 + 28 a half turn - 6 a 256th off straight
    lda halves
    cmp #7
    bcc @h7
    lda #7
@h7:
    asl a
    asl a
    sta tmp0
    asl a
    asl a
    asl a
    sec
    sbc tmp0
    sta tmp0
    lda eerr
    asl a
    adc eerr
    asl a
    eor #$FFFF
    sec
    adc #110
    clc
    adc tmp0
    ldx relq                    ; let go dead on the gold: 60 more
    cpx #2
    bne @b1
    clc
    adc #60
    bra @b1
@b_ok:                          ; 30 + 10 a half turn
    lda halves
    asl a
    asl a
    adc halves
    asl a
    adc #30
@b1:
    ldy edgeq
    cpy #3
    beq @b_messy
    cpy #2                      ; off the very edge: 40
    bne @b0
    clc
    adc #40
@b0:
    clc
    adc styl+2
    sta styl+2
@b_messy:
    rts
@b_flop:
    lda tmp6
    asl a
    asl a
    asl a
    clc
    adc #60
    ldy st_t
    cpy #12
    bcc @b2
    adc #49
    bra @b2
@b_cannon:
    lda tmp6
    asl a
    asl a
    asl a
    clc
    adc #30
    ldy soak
    beq @b2
    adc #80
@b2:
    ldy edgeq
    cpy #3
    bne @b3
    lda #20
@b3:
    ldy repeat
    beq @b4
    lsr a
@b4:
    clc
    adc styl+4
    sta styl+4
    rts
.a8

; landed flat without meaning to, or held on all the way down and never yet let go
; right: the green gets another mention, on the raft and in the air. X = entry. Keeps X
.a16
school:
    stz lesson
    lda edgeq                   ; (never got as far as A: that's another lesson)
    cmp #3
    beq @x
    cpx #EN_FLOP
    beq @flat
    bcs @held
    cpx #EN_MESSY               ; in all anyhow, and never tried a thing on the way
    bne @x
    lda mods
    bne @x
    lda tk_t
    cmp #14
    bcs @x
    lda hintd
    and #.loword(~4)
    sta hintd
    bra @x
@held:
    lda hintd
    and #8
    bne @x
    bra @yes
@flat:
    lda st_t                    ; (as flat as he could: he meant it)
    cmp #12
    bcs @x
@yes:
    inc lesson
    lda hintd
    and #.loword(~8)
    ldy tk_t
    cpy #14
    bcs @tk                     ; (and he never curled up at all: that comes first)
    and #.loword(~4)
@tk:
    sta hintd
@x:
    rts
.a8

; mods from what was held (judge shifts them out to count them)
mods_again:
    A16
    stz mods
    lda pk_t
    cmp #12
    bcc @a
    inc mods
@a:
    lda st_t
    cmp #12
    bcc @b
    inc mods
    inc mods
@b:
    lda twists
    beq @c
    lda mods
    ora #4
    sta mods
@c:
    lda dive
    asl a
    sta dive2
    A8
    rts

mix_pts:   .word 0, 0, 140, 760, 1300, 1300
half_pts:  .word 0, 20, 80, 190, 370, 490, 630, 730, 830, 900, 960, 1010, 1050
ent_mult:  .byte 16, 12, 4, 7, 3

; A16: A = everything earned so far
.a16
total:
    lda base
    clc
    adc styl
    adc styl+2
    adc styl+4
    adc styl+6
    adc styl+8
    sec
    sbc lost
    rts
.a8

; the cards are up: how does the bank take it?
verdict_react:
    A16
    lda cards
    cmp #6
    bcc @meh
    lda #70
    sta cheer
    A8
    SFX SFX_CHEER
    bra @dog
@meh:
    .a16
    cmp #4
    bcs @dog16
    A8
    SFX SFX_GROAN
    A16
@dog16:
    A8
@dog:
    lda wet
    cmp #9
    bcc @goose
    A16
    lda #48
    sta hopdog
    A8
    SFX SFX_BARK
@goose:
    A16
    lda #60
    sta snub
    A8
    lda repeat
    beq @r0
    ldx #.loword(tx_seen)
    lda #TP_RED
@say:
    ldy #46
    jmp say
@r0:
    lda soak
    beq @r1
    A16
    lda #60
    sta honk
    A8
    SFX SFX_GOOSE
    ldx #.loword(tx_soak)
    lda #TP_CYAN
    jsl trick_seen
    bra @say
@r1:
    lda beer
    cmp #2
    bne @r2
    ldx #.loword(tx_saved)
    lda #TP_YELLOW
    jsl trick_seen
    bra @say
@r2:
    lda cards+4
    cmp #9
    bne @x
    ldx #.loword(tx_cry)
    lda #TP_PINK
    bra @say
@x:
    rts

; A16 in: how warm he is -> A = steps of the meter left (0-32), warmx = what the dive's
; worth because of it, in tenths. The first dive can't lose by it
.a16
warmth:
    lda cold
    sta tmp0
    A8
    lda dive
    TAXB
    lda cold_step,x
    jsl div16
    A16
    ldx tmp0
    lda warm_x,x
    and #$00FF
    ldy dive
    bne @go
    cmp #10
    bcs @go
    lda #10
@go:
    sta warmx
    txa
    rts
.a8
; by steps of the meter: a dawdle leaves 2 to 9, a brisk swim 19 to 23, flat out 24 and up
warm_x: .byte 8, 8, 8, 9, 9, 9, 9, 9, 9, 10, 10, 10, 10, 10, 10, 10, 10, 11, 11, 11, 11, 11, 11, 11, 12, 12, 12, 13, 13, 13, 13, 13, 13

; back on the raft: the dive, times what's left of the warm. More goes with the style
; points, less with what the cold took. xbuf = "1313 X1.2 WARM!" for warm_text
warm_pay:
    A16
    stz xcut
    lda edgeq                   ; you have to have dived in
    cmp #3
    bne @dived
    A8
    ldx #.loword(tx_noex)
    lda #TP_RED
    ldy #50
    jmp say_now
@dived:
    .a16
    lda dpts                    ; the number
    sta tmp0
    jsr digits_                 ; -> rowbuf+1.., X = how many
    stx tmp4
    ldx #0
    A8
@n:
    lda rowbuf+1,x
    sta xbuf,x
    inx
    cpx tmp4
    bne @n
    stx xcut
    lda #' '
    sta xbuf,x
    inx
    stx tmp4
    A16
    jsr warmth
    A8
    ldx tmp4
    jsr times_
    stx xcut+2
    lda #' '
    sta xbuf,x
    inx
    lda warmx
    sec
    sbc #8
    asl a
    TAYB
    phx
    ldx warm_word,y
    stx ptr0
    plx
    ldy #0
@w:
    lda (ptr0),y
    sta xbuf,x
    beq @sum
    iny
    inx
    bra @w
@sum:
    ; the sum: dpts x (warmx - 10) / 10
    A16
    lda warmx
    sec
    sbc #10
    beq @done
    php
    bpl @p
    eor #$FFFF
    inc a
@p:
    tax
    lda #0
@m:
    clc
    adc dpts
    dex
    bne @m
    sta tmp0
    A8
    lda #10
    jsl div16
    A16
    plp
    bmi @less
    lda tmp0
    clc
    adc styl+6
    sta styl+6
    lda tmp0
    clc
    adc dpts
    sta dpts
    bra @done
@less:
    lda tmp0
    clc
    adc lost
    sta lost
    lda dpts
    sec
    sbc tmp0
    sta dpts
@done:
    A8
    rts

; "X1.2" into xbuf at X
times_:
    .a8
    lda #'X'
    sta xbuf,x
    inx
    ldy #'0'
    lda warmx
    cmp #10
    bcc @u
    iny
    sbc #10
@u:
    pha
    tya
    sta xbuf,x
    inx
    lda #'.'
    sta xbuf,x
    inx
    pla
    clc
    adc #'0'
    sta xbuf,x
    inx
    rts

; it comes up in three goes while he lies there: the dive, what it's times, and why. A16
.a16
warm_text:
    lda xcut
    beq @x
    lda s_t
    ldx xcut
    ldy #SFX_TICK
    cmp #2
    beq @go
    ldx xcut+2
    ldy #SFX_THUNK
    cmp #9
    beq @go
    ldx #31
    ldy #SFX_COIN
    cmp #17
    bne @x
    lda warmx
    cmp #11
    bcs @go
    ldy #SFX_SIZZLE
@go:
    stx tmp4
    A8
    tya
    jsl sfx_play
    ldx #0                      ; what isn't up yet is spaces: the board doesn't grow
@c:
    lda xbuf,x
    beq @e
    cpx tmp4
    bcc @k
    lda #' '
@k:
    sta rowbuf,x
    inx
    bra @c
@e:
    sta rowbuf,x
    lda warmx
    sec
    sbc #8
    TAYB
    lda warm_pal,y
    ldx #.loword(rowbuf)
    ldy #60
    jsr say_now
    A16
@x:
    rts
.a8
warm_word: .addr ww8, ww9, ww10, ww11, ww12, ww13
warm_pal:  .byte TP_RED, TP_RED, TP_CYAN, TP_WHITE, TP_YELLOW, TP_ORANGE
ww8:  .byte "NEARLY A POPSICLE", 0
ww9:  .byte "BLUE LIPS", 0
ww10: .byte "CHILLY", 0
ww11: .byte "WARM ENOUGH", 0
ww12: .byte "WARM!", 0
ww13: .byte "TOASTY!", 0

; tmp0 = a number -> rowbuf+1 on: its digits, X = how many. A16 in and out
.a16
digits_:
    ldx #4
@dg:
    phx
    A8
    lda #10
    jsl div16                   ; tmp0 = the rest, A = the last digit
    plx
    clc
    adc #'0'
    sta rowbuf+1,x
    A16
    dex
    bpl @dg
    A8
    stz rowbuf+6
    ldx #5
@z:
    lda rowbuf+1                ; no noughts in front
    cmp #'0'
    bne @ok
    cpx #1
    beq @ok
    ldy #0
@sh:
    lda rowbuf+2,y
    sta rowbuf+1,y
    iny
    cpy #6
    bne @sh
    dex
    bra @z
@ok:
    A16
    rts
.a8

; ------------------------------------------------------------------ the sum
result:
    A16
    stz bg1x
    stz bg2x
    A8
    A16
    lda redsave                 ; (the card's red is letters)
    beq @nred
    sta pal_buf+(TP_RED*4+1)*2
    lda redsave+2
    sta pal_buf+(TP_RED*4+3)*2
    ldx #1
    stx pal_dirty
@nred:
    lda base
    sta ev_break
    lda styl
    clc
    adc styl+2
    adc styl+4
    adc styl+6
    adc styl+8
    sta ev_break+2
    lda lost
    sta ev_break+4
    lda ev_break
    clc
    adc ev_break+2
    sec
    sbc ev_break+4
    bcs @ok
    lda #0
@ok:
    sta ev_score
    ldx #0
@s:
    lda styl,x
    sta ev_style,x
    inx
    inx
    cpx #10
    bne @s
    lda bestd
    sta ev_stat
    lda spins2
    lsr a
    sta ev_stat+2
    lda flops
    sta ev_stat+4
    lda pondt
    sta tmp0
    A8
    lda #60
    jsl div16
    A16
    lda tmp0
    sta ev_stat+6
    A8
    lda failc
    sta ev_fail
    rts

; ------------------------------------------------------------------ names
; mods + shown (whole somersaults) + how it went in -> rowbuf
build_name:
    A16
    stz tmp4
    lda shown
    cmp #5
    bcc @c
    lda #5
@c:
    asl a
    tax
    lda mods
    bne @mix
    ldy names0,x
    cpx #0
    bne @one
    lda entry                   ; nothing at all in it: say how it went in
    asl a
    ora feet
    asl a
    tax
    ldy names00,x
    lda edgeq
    cmp #3
    bne @one
    ldy #.loword(n_trip)
@one:
    jsr @cat
    bra @end
@mix:
    ldy prefix,x
    jsr @cat
    lda mods
    asl a
    tax
    ldy namesm,x
    jsr @cat
@end:
    ldx tmp4
    A8
    stz rowbuf,x
    rts
.a16
@cat:                           ; Y = string
    A8
    ldx tmp4
@l:
    lda a:0,y
    beq @d
    sta rowbuf,x
    iny
    inx
    bra @l
@d:
    stx tmp4
    A16
    rts
.a8

; ------------------------------------------------------------------ words on screen
;
; One board, one row, one thing at a time. Callouts wait their turn (say) or don't
; (say_now); each stays its least time, longer if nobody's waiting. A note for a
; beginner has the board when no callout wants it, but the three that can't wait
; (A at the stripes, hold it, let go in the green) take it off one after a moment
PILL_MAX = 110
; X = string (this bank or low RAM), A = text palette, Y = the least it stays
say_now:
    stz pq_n
show_:
    phy
    jsr strip_
    ply
    sty pill_m
    ldy #0
    sty pill_a
    sty pill_n
    ldy #PK_SAY
    sty pill_k
    rts

say:
    pha
    phy
    phx
    A16
    lda pq_n
    cmp #3
    bcs @full
    asl a
    tay
    inc pq_n
    pla
    sta pq_p,y
    pla
    sta pq_m,y
    A8
    pla
    sta pq_c,y
    rts
@full:
    .a16
    pla
    pla
    A8
    pla
    rts

strip_:
    asl a
    asl a
    ora #$20
    pha
    stx ptr0
    phk
    pla
    sta ptr0+2
    ldx #(PILL_ROW*32)
    pla
    jsl txt_strip
    rts

; once a frame: what should be on the board?
pills:
    ldx pill_a
    inx
    stx pill_a
    lda pill_k
    cmp #PK_SAY
    bne @free
    lda coach                   ; one of the three that can't wait?
    cmp #2
    bcc @nu
    cmp #5
    bcs @nu
    cpx #26
    bcc @nu
    stz pq_n
    bra @coach
@nu:
    cpx pill_m
    bcc @x
    lda coach                   ; the useful one first: how to swim, how to climb
    cmp #5
    bcs @coach
    lda pq_n
    bne @next
    lda coach
    bne @coach
    cpx #PILL_MAX
    bcc @x
    bra @off
@free:
    lda coach
    cmp #5
    bcs @same
    lda pq_n
    bne @next
    lda coach
@same:
    cmp pill_k
    beq @x
    cmp #0
    bne @coach
@off:
    stz pill_k
    ldx #(PILL_ROW*32)
    jsl txt_strip_off
@x:
    rts
@coach:
    sta pill_k
    asl a
    TAXB
    ldy tx_coach,x
    tyx
    lda #TP_WHITE
    jmp strip_
@next:
    ldx pq_p                    ; the first in the queue; the rest move up
    ldy pq_m
    lda pq_c
    pha
    phx
    A16
    lda pq_p+2
    sta pq_p
    lda pq_p+4
    sta pq_p+2
    lda pq_c+2
    sta pq_c
    lda pq_c+4
    sta pq_c+2
    lda pq_m+2
    sta pq_m
    lda pq_m+4
    sta pq_m+2
    dec pq_n
    A8
    plx
    pla
    jmp show_

; nobody's waiting, and no callout's up
clear_calls:
    stz pq_n
    lda pill_k
    cmp #PK_SAY
    bne @x
    stz pill_k
    ldx #(PILL_ROW*32)
    jsl txt_strip_off
@x:
    rts

; X = cell, Y = string in this bank, A = attribute
print_at:
    sty ptr0
    pha
    phk
    pla
    sta ptr0+2
    pla
    jsl txt_print
    rts

; A = note for a beginner (0 = none). A note stays till the thing's been done once, on
; whichever dive; a fall or a flop brings its own back. 7 is about right now, and
; coach_go is for whoever has done it but still needs telling
coach_set:
    cmp #7
    beq coach_go
    pha
    TAXB
    lda hintd
    and hint_bit,x
    beq @ok
    pla
    lda #0
    bra coach_go
@ok:
    pla
coach_go:
    sta coach
    rts

; A = that one's learned
hint_done:
    TAXB
    lda hintd
    ora hint_bit,x
    sta hintd
    rts
hint_bit: .byte 0, 1, 2, 4, 8, 16, 32, 64, 128

tx_coach: .addr 0, co1, co2, co3, co4, co5, co6, co7, co8
co1: .byte "TAP, TAP, TAP RIGHT!", 0
co2: .byte "PRESS A ON THE STRIPES", 0
co3: .byte "HOLD A: TUCK AND SPIN", 0
co4: .byte "LET GO OF A IN THE GREEN", 0
co5: .byte "SWIM: LEFT, RIGHT, LEFT", 0
co6: .byte "PRESS A AS IT LIGHTS: CLIMB", 0
co7: .byte "SLOWER! WITH THE LIGHTS", 0
co8: .byte "B, X, Y: ADD A TRICK", 0

tx_goose:  .byte "THE GOOSE HAS WAITED ENOUGH", 0
tx_beer:   .byte "ONE FOR THE ROAD", 0
tx_moon:   .byte "MOONWALK!", 0
tx_topple: .byte "THAT WAS THE EDGE", 0
tx_edge:   .byte "RIGHT ON THE EDGE!", 0
tx_photo:  .byte "HOLD IT... CLICK!", 0
tx_gasps:  .addr gs0, gs1, gs2
gs0: .byte "4 C. BREATH: GONE", 0
gs1: .byte "STILL 4 C", 0
gs2: .byte "WHY AGAIN", 0
tx_seen:   .byte "SEEN IT. HALF MARKS", 0
tx_soak:   .byte "THE JUDGES ARE SOAKED!", 0
tx_saved:  .byte "THE BEER SURVIVED!", 0
tx_cry:    .byte "IS THE GOOSE... CRYING?", 0
tx_noex:   .byte "NO BONUS: YOU FELL IN", 0
tx_alive:  .byte "STILL ALIVE!", 0
tx_pops:   .byte "POPSICLE!", 0
tx_gold:   .byte "PERFECT LINE!", 0
tx_green:  .byte "STRAIGHT AS A PLANK", 0
tx_idle:   .byte "THE POND STARED BACK", 0
tx_dusk:   .byte "THE SUN HAS GONE HOME", 0
tx_haul:   .byte "HEAVE! ...HEAVE!", 0
tx_unfold: .byte "STILL UNFOLDING", 0
tx_max:    .byte "MAXIMUM BELLY FLOP!!", 0

verd_txt: .addr vt0, vt1, vt2, vt3, vt4, vt5, vt6, vt6, vt7, vt7
verd_pal: .byte TP_GREEN, TP_GREEN, TP_CYAN, TP_CYAN, TP_ORANGE, TP_ORANGE, TP_RED, TP_RED, TP_CYAN, TP_CYAN
vt0: .byte "CLEAN! BARELY A RIPPLE", 0
vt1: .byte "FEET FIRST, NOT A DROP", 0
vt2: .byte "NEARLY STRAIGHT", 0
vt3: .byte "TOES FIRST, NEARLY", 0
vt4: .byte "SOMEWHAT SIDEWAYS", 0
vt5: .byte "MOSTLY KNEES", 0
vt6: .byte "BELLY FLOP!!", 0
vt7: .byte "CANNONBALL!!", 0

names0:  .addr n_none, n_1, n_2, n_3, n_4, n_5
names00: .addr n_pol, n_pen, n_pol, n_pen, n_fall, n_fall, n_fall, n_fall, n_ball, n_ball
prefix:  .addr p_0, p_1, p_2, p_3, p_4, p_4
namesm:  .addr n_none, m_1, m_2, m_3, m_4, m_5, m_6, m_7
n_none: .byte 0
n_pol:  .byte "THE POLITE DIVE", 0
n_pen:  .byte "THE PENCIL", 0
n_trip: .byte "TRIPPED, BASICALLY", 0
n_fall: .byte "JUST FALLING, REALLY", 0
n_ball: .byte "THE COUCH, DELIVERED", 0
n_1:    .byte "REGRET", 0
n_2:    .byte "DOUBLE REGRET", 0
n_3:    .byte "TRIPLE REGRET", 0
n_4:    .byte "REGRET, FOUR COURSES", 0
n_5:    .byte "FULL MIDLIFE CRISIS", 0
p_0:    .byte "THE ", 0
p_1:    .byte "SPINNING ", 0
p_2:    .byte "DOUBLE ", 0
p_3:    .byte "TRIPLE ", 0
p_4:    .byte "MEGA ", 0
m_1:    .byte "TAX RETURN", 0
m_2:    .byte "FROZEN PEACH", 0
m_3:    .byte "LAWN CHAIR", 0
m_4:    .byte "WRUNG-OUT TOWEL", 0
m_5:    .byte "SOFT PRETZEL", 0
m_6:    .byte "LAWN SPRINKLER", 0
m_7:    .byte "POTATO SALAD", 0
