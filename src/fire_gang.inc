; SMOKE FOLLOWS YOU: the friends, the rabbit, sparks, the fire's temper, the song's beat,
; and everything that gets said.

; Y = frames: everybody who isn't coughing cheers (or laughs)
all_happy:
    A16
    ldx #$0000
@f:
    lda fr_st,x
    cmp #FS_COUGH
    beq @n
    lda #FS_HAPPY
    sta fr_st,x
    tya
    sta fr_t,x
@n:
    inx
    inx
    cpx #8
    bne @f
    A8
    rts

; A = a spot round the ring (0-255) -> A = how far you are from it
near:
    sec
    sbc p_ang+1
    bpl @x
    eor #$FF
    inc a
@x:
    rts

k_place:
    lda fr_ang+FR_K+1
    TAXB
    A16
    lda a:geo_ox,x
    and #$00FF
    sta fr_x+FR_K
    lda a:geo_oy,x
    and #$00FF
    sta fr_y+FR_K
    A8
    rts

friends_tick:
    jsr k_walk
    A16
    DOWN1 c_cd
    ldx #$0000
@f:
    lda fr_cd,x
    beq @a
    dec fr_cd,x
@a:
    lda fr_lure,x
    beq @b
    dec fr_lure,x
@b:
    lda fr_bt,x
    beq @b1
    dec fr_bt,x
    bne @b1
    stz fr_bub,x
@b1:
    lda fr_t,x
    beq @c
    dec fr_t,x
    bne @c
    stz fr_st,x
@c:
    inc fr_an,x
    ; stood still beside them: you're bait
    lda p_still
    cmp #8
    A8
    bcc @d
    lda fr_ang+1,x
    jsr near
    cmp #26
    bcs @d
    lda #170
    sta fr_lure,x
@d:
    ; and there it is
    lda fr_smk,x
    cmp #5
    bcc @n
    lda fr_st,x
    cmp #FS_COUGH
    beq @n
    A16
    lda #FS_COUGH
    sta fr_st,x
    lda #T_GRR
    sta fr_bub,x
    lda #110
    sta fr_t,x
    sta fr_bt,x
    A8
    phx
    SFX SFX_COUGH
    plx
    lda g_state
    cmp #ST_END
    beq @n
    ldy fr_cd,x
    bne @n
    ldy fr_lure,x
    beq @n
    lda p_smoke
    cmp #SMK_IN
    bcs @n
    jsr smoked
@n:
    A16
    inx
    inx
    cpx #8
    jne @f
    A8
    jmp friends_pose

; X = the friend you just led it onto (kept)
smoked:
    phx
    A16
    lda #540
    sta fr_cd,x
    lda st_sty+STY_SMOKED
    clc
    adc #P_SMOKED
    sta st_sty+STY_SMOKED
    lda fr_x,x
    sta tmp0
    lda fr_y,x
    sec
    sbc #70
    sta tmp1
    A8
    ldx #P_SMOKED
    jsr pop_at
    SAY str_smoked, TP_GREEN, 80
    SFX SFX_GROAN
    ldy #90                     ; the others think that's hilarious
    jsr all_happy
    plx
    rts

; K does the rounds with the cans
k_walk:
    A16
    DOWN1 k_cd
    lda fr_st+FR_K
    bne @x
    lda k_wait
    beq @walk
    dec k_wait
    bne @offer
    A8
    lda k_spot                  ; (the round's the same all night, whoever's up)
    inc a
    and #$03
    sta k_spot
    TAXB
    lda a:k_spots,x
    sta k_goal
    rts
@x:
    A8
    rts
@walk:
    .a16
    lda k_goal                  ; the short way, which never crosses the front
    xba
    and #$FF00
    sec
    sbc fr_ang+FR_K
    bmi @dn
    cmp #$00C0
    bcc @there
    ldx #$0000                  ; clockwise: to the right along the back
    lda #$0060
    bra @step
@dn:
    cmp #$FF40
    bcs @there
    ldx #$0040
    lda #$FFA0
@step:
    stx k_face
    clc
    adc fr_ang+FR_K
    sta fr_ang+FR_K
    A8
    jmp k_place
@there:
    .a16
    lda #260
    sta k_wait
    A8
    rts
@offer:
    ; standing: turned to the fire, a cold one for whoever needs it
    .a16
    ldx #$0040
    lda fr_x+FR_K
    cmp #PIT_X
    bcs @f
    ldx #$0000
@f:
    stx k_face
    A8
    ldx k_cd
    bne @no
    lda p_cough+1
    cmp #70
    bcc @no
    ldx #T_CAN
    stx fr_bub+FR_K
    ldx #4
    stx fr_bt+FR_K
    ldx #30                     ; (waits for you)
    cpx k_wait
    bcc @w
    stx k_wait
@w:
    lda g_state
    bne @no
    lda fr_ang+FR_K+1
    jsr near
    cmp #17
    bcs @no
    ldx #600
    stx k_cd
    lda p_cough+1
    sec
    sbc #130
    bcs @c
    lda #$00
@c:
    sta p_cough+1
    SAY str_can, TP_CYAN, 80
    SFX SFX_CAN
    ldx #FS_HAPPY
    stx fr_st+FR_K
    ldx #40
    stx fr_t+FR_K
@no:
    rts
k_spots: .byte 178, 206, 184, 214   ; all round the back: never in your way

; the frame every friend shows
friends_pose:
    ldx #G_G_COUGH              ; G strums the song
    lda fr_st+FR_G
    cmp #FS_COUGH
    beq @g
    cmp #FS_HAPPY
    bne @gs
    ldx #G_G_SING
    lda fr_an+FR_G
    and #$10
    bne @g
@gs:
    ldx #G_G_STRUM1
    lda bt_step
    and #$02
    beq @g
    dex
@g:
    stx sl_want+2
    lda fr_st+FR_G              ; a note on every beat when you come and stand by him
    bne @gx
    ldx sing_t
    bne @gx
    ldx p_still
    cpx #20
    bcc @gx
    lda #150
    jsr near
    cmp #20
    bcs @gx
    ldx #T_NOTE
    lda bt_age
    cmp #9
    bcc @gn
    ldx #$0000
@gn:
    stx fr_bub+FR_G
    ldx #3
    stx fr_bt+FR_G
@gx:
    ldx #G_C_COUGH              ; C and the crackers
    lda fr_st+FR_C
    cmp #FS_COUGH
    beq @c
    cmp #FS_HAPPY
    bne @cs
    ldx #G_C_SIT
    lda fr_an+FR_C
    and #$08
    beq @c
    ldx #G_C_HAPPY
    bra @c
@cs:
    ldx #G_C_SIT
    ldy c_cd
    bne @c
    lda g_state
    cmp #ST_END
    beq @c
    ldx #G_C_OFFER
    lda fr_an+FR_C              ; every so often: "anyone?"
    cmp #90
    bcs @c
    ldy #T_SMORE
    sty fr_bub+FR_C
    ldy #3
    sty fr_bt+FR_C
@c:
    stx sl_want+4
    ldx #G_L_COUGH              ; L, supine
    lda fr_st+FR_L
    cmp #FS_COUGH
    beq @l
    ldx #G_L_LAUGH
    cmp #FS_HAPPY
    bne @ls
    lda fr_an+FR_L
    and #$08
    beq @l
    ldx #G_L_SIT
    bra @l
@ls:
    ldx #G_L_SIT
    lda fr_an+FR_L
    cmp #170
    bcc @l
    cmp #230
    bcs @l
    inx                         ; a sip
@l:
    stx sl_want+6
    ldx #G_K_COUGH
    lda fr_st+FR_K
    cmp #FS_COUGH
    beq @k
    ldx #G_K_CHEER
    cmp #FS_HAPPY
    beq @k
    ldx #G_K_WALK0
    ldy k_wait
    bne @kst
    lda fr_an+FR_K              ; four frames of walk
    lsr a
    lsr a
    lsr a
    and #$03
    A16
    and #$0003
    clc
    adc #G_K_WALK0
    tax
    A8
    bra @k
@kst:
    ldx #G_K_STAND
    ldy fr_bub+FR_K
    cpy #T_CAN
    bne @k
    inx
@k:
    stx sl_want+8
    ldx p_pose                  ; and you
    stx sl_want
    A16
    lda p_size
    and #$00FF
    asl a
    tay
    cpx #F_NAP
    beq @nap
    lda sl_want
    clc
    adc me_base,y
    sta sl_want
@nap:
    A8
    rts
me_base: .word 0, FI_ME, FI_ME*2-1   ; (one nap between the three sizes)

; ------------------------------------------------------------------
; one white rabbit, as named, leaving
rabbit_tick:
    ldx rab_t
    beq @x
    inx
    stx rab_t
    A16
    ldy #$0003
    lda s_goal                  ; the way the smoke went (or just away)
    clc
    adc #$4000
    bpl @r
    ldy #$FFFD
@r:
    sty tmp0
    lda rab_x
    clc
    adc tmp0
    sta rab_x
    clc
    adc #24
    cmp #300
    bcc @y
    stz rab_t
@y:
    A8
@x:
    rts

; ------------------------------------------------------------------
; sparks: X = a free one, carry set when there's none
spark_slot:
    ldx #$0000
@f:
    ldy z_t,x
    beq @got
    inx
    inx
    cpx #(NS*2)
    bne @f
    sec
    rts
@got:
    clc
    rts

sparks_tick:
    lda f_low
    bne @mv
    jsl rand
    cmp #26
    bcs @mv
    jsr spark_slot
    bcs @mv
    jsl rand
    A16
    lda rng
    and #$07FF
    clc
    adc #(PIT_X-16)*64
    sta z_x,x
    lda #(PIT_Y-26)*64
    sta z_y,x
    lda rng
    and #$001F
    sec
    sbc #$0010
    clc
    adc wv_x                    ; they lean the way the smoke's going
    cmp #$8000
    ror a
    sta z_vx,x
    lda #$FFB0
    sta z_vy,x
    lda #70
    sta z_t,x
    stz z_k,x
@mv:
    A16
    ldx #$0000
@p:
    lda z_t,x
    beq @n
    dec z_t,x
    lda z_x,x
    clc
    adc z_vx,x
    sta z_x,x
    lda z_y,x
    clc
    adc z_vy,x
    sta z_y,x
    lda z_k,x
    beq @sp
    lda z_vy,x                  ; tears fall
    clc
    adc #8
    sta z_vy,x
    bra @n
@sp:
    lda frame
    and #$0007
    bne @n
    txa                         ; sparks wander
    asl a
    asl a
    asl a
    eor frame
    and #$0008
    sec
    sbc #4
    clc
    adc z_vx,x
    sta z_vx,x
@n:
    inx
    inx
    cpx #(NS*2)
    bne @p
    A8
    rts

tear:
    jsr spark_slot
    bcs @x
    A16
    lda p_y
    sec
    sbc #34
    jsr x64
    sta z_y,x
    lda #$FFC0
    sta z_vy,x
    lda p_face
    beq @r
    lda p_x
    sec
    sbc #6
    jsr x64
    sta z_x,x
    lda #$FFC4
    bra @k
@r:
    lda p_x
    clc
    adc #5
    jsr x64
    sta z_x,x
    lda #$003C
@k:
    sta z_vx,x
    lda #24
    sta z_t,x
    lda #1
    sta z_k,x
    A8
@x:
    rts

; sparks off the marshmallow, six ways
burst:
    ldy #$0000
@l:
    phy
    jsr spark_slot
    ply
    bcs @x
    A16
    lda m_x
    sta z_x,x
    lda m_y
    sta z_y,x
    lda a:burst_v,y
    sta z_vx,x
    lda a:burst_v+2,y
    sta z_vy,x
    lda #26
    sta z_t,x
    lda #2                      ; (they fall, and they shine)
    sta z_k,x
    A8
    iny
    iny
    iny
    iny
    cpy #24
    bne @l
@x:
    rts
burst_v: .word $0060, $FFD0, $FFA0, $FFD0, $0030, $FF98, $FFD0, $FF98, $0070, $0010, $FF90, $0010

; ------------------------------------------------------------------
; the fire: its height jitters, everything it lights goes with it; the hot coals move
fire_tick:
    lda f_low
    beq @burning
    lda frame                   ; down it goes
    and #$07
    bne @x
    lda f_lvl
    beq @x
    dec f_lvl
    jmp light
@burning:
    ldx hot_t
    beq @mv
    dex
    stx hot_t
    bra @fl
@mv:
    ldx #600
    stx hot_t
    lda #150
    jsr nt_range
    clc
    adc #53
    clc
    adc hot_ang+1
    sta hot_ang+1
    sec                         ; never right behind the bonfire, where nobody can see them
    sbc #$A0
    cmp #$40
    bcs @seen
    adc #$E0                    ; (carry clear) on round to its right shoulder
    sta hot_ang+1
@seen:
    SFX SFX_SIZZLE
@fl:
    lda frame
    and #$03
    bne @x
    lda f_lvl
    cmp f_goal
    beq @new
    bcc @up
    dec f_lvl
    jmp light
@up:
    inc f_lvl
    jmp light
@new:
    lda #7
    jsl rand_range
    clc
    adc #9
    sta f_goal
@x:
    rts

; ------------------------------------------------------------------
; the song's own clock: 16th notes, even and odd ones a frame apart in some songs
beat_start:
    A16
    lda f:song_table+SONG_FIRE*2
    tax
    lda f:music_data+12,x       ; its first tempo pair (audio.s, HDR_TEMPO)
    sta bt_t0                   ; (and bt_t1)
    and #$00FF
    sta tmp0
    lda bt_t1
    and #$00FF
    clc
    adc tmp0
    asl a
    sta bt_len
    lda #$FFFF
    sta bt_step
    lda #1
    sta bt_wait
    lda #20
    sta bt_age
    lda frame
    sta bt_fr
    A8
    rts
; once a frame; the first time it catches up with the song, which began before the count-in
beat_tick:
    A16
    lda frame
    sec
    sbc bt_fr
    beq @y
    cmp #1000
    bcc @n
    lda #1
@n:
    tay
    lda frame
    sta bt_fr
@again:
    A8
    jsr beat_step
    dey
    bne @again
    rts
@y:
    A8
    rts
beat_step:
    A16
    inc bt_age
    dec bt_wait
    bne @x
    inc bt_step
    lda bt_step
    lsr a
    lda bt_t0
    bcc @w
    lda bt_t1
@w:
    and #$00FF
    sta bt_wait
    lda bt_step
    and #$0003
    bne @x
    stz bt_age
@x:
    A8
    rts

; ------------------------------------------------------------------
; talk. ptr0 = line (28 at most), Y = palette, X = frames. On a strip of board, row 5.
say:
    stx say_t
    lda #1
    sta say_kind
    stz co_now
say_put:
    lda #^str_tan
    sta ptr0+2
    tya
    asl a
    asl a
    ora #$20
    ldx #(5*32)
    jsl txt_strip
    bra say_push
say_wipe:
    ldx #(5*32)
    jsl txt_strip_off
    bra say_push

; row 5 and the strip's edges over and under it to VRAM (not the whole text map)
say_push:
    ldx #(4*32)
    ldy #192
; X = first cell, Y = bytes
row_push:
    lda txt_was                 ; (somebody else's words still go up whole: GO! coming down, say)
    sta txt_dirty
    sty tmp0
    A16
    txa
    asl a
    clc
    adc #.loword(txt_map)
    sta ptr0
    txa
    clc
    adc #VRAM_BG3MAP
    tax
    A8
    lda #$7E
    sta ptr0+2
    lda #$80
    jsl dma_queue
    rts

say_tick:
    ldx say_t
    beq @x
    dex
    stx say_t
    bne @x
    stz say_kind
    bra say_wipe
@x:
    rts

; coaching: each line's there whenever it's any use, until you've done what it says once,
; and gives way to a callout
coach_tick:
    lda say_kind
    bne @x
    lda g_state
    bne @x
    ldx co_t
    inx
    stx co_t
    ldx co_now                  ; each has its time, all told, whether you did as it said or not
    beq @cp
    cpx #6
    bcs @cp
    lda frame
    and #$03
    bne @cp
    lda a:co_cap,x
    beq @cp
    inc co_n,x
    cmp co_n,x
    bcs @cp
    lda a:co_bit,x
    tsb tips
@cp:
    jsr coach_pick
    cmp co_now
    beq @x
    ldy co_now                  ; (up long enough to be read, unless there's a new one)
    beq @new
    cmp #0
    bne @new
    ldy co_t
    cpy #40
    bcc @x
@new:
    sta co_now
    ldx #$0000
    stx co_t
    cmp #6                      ; (and there they are, on the HUD)
    bne @nk
    jsr rab_show
    lda #6
@nk:
    asl a
    jeq say_wipe
    TAXB
    ldy a:co_line,x
    sty ptr0
    ldy #TP_CYAN
    jmp say_put
@x:
    rts
co_line: .addr 0, tip_hold, tip_gold, tip_smoke, tip_hot, tip_perf, tip_rab1, tip_rab2, tip_rab3, tip_back

co_cap:  .byte 0, 0, 120, 75, 0, 45      ; fours of frames; 0 = for as long as it's true
co_bit:  .byte 0, TIP_HOLD, TIP_GOLD, TIP_WALK, TIP_HOT, TIP_PERF

; RABBITS 3 joins the HUD, flashing, the moment there's a use for it
rab_show:
    lda #1
    sta hud_d
    lda hud_rk
    bne @x
    inc hud_rk
    ldx #180
    stx rab_hi
@x:
    rts

; -> A = the line for right now, 0 none
coach_pick:
    ; you've just shouted for the first time: the smoke leaves. Why?
    lda co_rab
    cmp #2
    bcc @r
    bne @a8
    lda co_now
    cmp #7
    bne @a7
    ldx co_t
    cpx #110
    bcc @a7
    inc co_rab
@a8:
    lda co_now
    cmp #8
    bne @s8
    ldx co_t
    cpx #110
    bcc @s8
    stz co_rab
    bra @1
@s8:
    lda #8
    rts
@a7:
    lda #7
    rts
@r: ; choking, never used a rabbit: which button, for as long as you're in it
    lda tips
    and #TIP_RAB
    bne @1
    lda p_cough+1
    cmp #110
    bcc @r0
    lda #1
    sta co_rab
@r0:
    lda co_rab
    beq @1
    lda p_cough+1
    cmp #16
    bcc @r1
    lda p_smoke
    cmp #SMK_IN
    bcs @r6
    lda co_now                  ; (the smoke's gone: a moment to finish reading, no more)
    cmp #6
    bne @1
    ldx co_t
    cpx #50
    bcs @1
@r6:
    lda #6
    rts
@r1:
    stz co_rab
@1: ; in it: get out of it
    lda tips
    and #TIP_WALK
    bne @back
    lda p_smoke
    cmp #SMK_IN
    bcc @out
    lda #3
    rts
@back: ; and it comes after you: the way to lose it is back underneath it
    lda tips
    and #TIP_BACK
    bne @2
    lda co_now
    cmp #9
    bne @b1
    ldx co_t
    cpx #150
    bcc @b2
    KNOWS TIP_BACK
    bra @2
@b1:
    lda p_smoke
    cmp #SMK_IN
    bcc @2
@b2:
    lda #9
    rts
@out:
    lda co_now                  ; (walked clear: that's how)
    cmp #3
    bne @2
    ldx p_vel
    beq @2
    KNOWS TIP_WALK
@2: ; the marshmallow
    ldx m_none
    bne @none
    lda tips
    and #TIP_HOLD
    bne @3
    lda #1
    rts
@3:
    ldx m_hold
    beq @none
    ldx m_t
    cpx #(T_GOLD+T_TICK*4)
    bcs @none
    lda tips
    and #TIP_GOLD
    bne @4
    lda #2
    rts
@4:
    lda tips
    and #TIP_HOT
    bne @5
    lda m_hot
    beq @5
    lda co_now                  ; (told once is told)
    cmp #4
    bne @h
    ldx co_t
    cpx #90
    bcc @h
    KNOWS TIP_HOT
    bra @5
@h:
    lda #4
    rts
@5:
    lda tips
    and #TIP_PERF
    bne @none
    ldx m_t                     ; (they come in once it's golden: a second and a half's notice)
    cpx #(T_GOLD-46)
    bcc @none
    lda #5
    rts
@none:
    lda #0
    rts

; X points float up from over your head / from tmp0, tmp1
pop_me:
    A16
    lda p_x
    sta tmp0
    lda p_y
    sec
    sbc #62
    sta tmp1
    A8
pop_at:
    ldy #$0000                  ; the older of the two makes way
    lda pop_t
    cmp pop_t+2
    bcc @o
    iny
    iny
@o:
    A16
    lda pop_neg
    and #$00FF
    sta pop_c,y
    lda #54
    sta pop_t,y
    lda tmp0
    sta pop_x,y
    lda tmp1
    sta pop_y,y
    stx tmp0
    cpy #$0000
    beq @d0
    ldy #$0005
@d0:
    A8
    lda #$FF
    sta pop_d,y
    ldx #$0000                  ; '+' (or a red '-') right before the first digit
    stz tmp3
@dig:
    stz tmp2
    A16
@s:
    lda tmp0
    sec
    sbc f:pow10,x
    bcc @e
    sta tmp0
    inc tmp2
    bra @s
@e:
    A8
    iny
    lda tmp2
    bne @nz
    lda tmp3
    bne @zero
    lda #$FF
    bra @p
@nz:
    lda tmp3
    bne @zero
    inc tmp3
    lda pop_neg
    clc
    adc #10
    sta pop_d-1,y
@zero:
    lda tmp2
@p:
    sta pop_d,y
    inx
    inx
    cpx #8
    bne @dig
    stz pop_neg
    rts
pow10: .word 1000, 100, 10, 1
