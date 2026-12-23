; SPF COLIN, part 3: the head as rubber (BG1 scroll by HDMA), sunbeams
; (windows by HDMA), sprites and picture uploads.

CHIN_SRC = 197                  ; rows in the BG1 picture (art_sun.py)
CHIN_Y   = 193                  ; the chin on screen at rest
HEAD_X   = 118                  ; the head's centre line on screen at rest
UNDER    = 4
HAIR_TOP = 31                   ; first row with hair on it
CEIL     = 27                   ; and the highest it goes: under the HUD's board
SHOULDER = 210                  ; first body row in the picture
NECK_MIN = 6                    ; the least neck there is, however low he ducks
BODY_Y   = 206                  ; and on screen

; A = signed (-127..127, A16), tmp0 low = unsigned byte -> A = product. A16
smul:
    .a16
    cmp #$8000
    bcc @p
    eor #$FFFF
    inc a
    jsr @p
    eor #$FFFF
    inc a
    rts
@p:
    A8
    sta WRMPYA
    lda tmp0
    sta WRMPYB
    nop
    nop
    nop
    A16
    lda RDMPYL
    rts

; ---- the BG1 scroll table: head (stretched by m_sq, sheared by m_ln, bent by
; m_bn), a rubber neck, the body. The pointer takes effect next frame.
build_scroll:
    .a8
    lda hdb
    eor #$01
    sta hdb
    A16
    ldx #W_HD0
    ldy #$0000
    lda hdb
    and #$0001
    beq @t0
    ldx #W_HD1
    ldy #$0002
@t0:
    stx hdt
    ldx hdlast,y                ; last time's tail goes back to two lines a row
    lda f:$7F0000,x
    and #$FF00
    ora #$0002
    sta f:$7F0000,x
    lda f:$7F0005,x
    and #$FF00
    ora #$0002
    sta f:$7F0005,x
    ; chin row
    lda m_hy
    xba
    and #$00FF
    eor #$0080
    sec
    sbc #$0080
    clc
    adc #CHIN_Y
    adc m_shk
    cmp #252
    bcc @c1
    lda #252
@c1:
    sta chin
    and #$FFFE
    sta tmp4
    ; stretch: rows of the picture per two lines, 1/128ths
    lda m_sq
    xba
    and #$00FF
    eor #$0080
    sec
    sbc #$0080
    sta sq
    cmp #$8000                  ; a stretch goes down as much as up
    bcs @c2
    lsr a
    clc
    adc chin
    cmp #252
    bcc @c3
    lda #252
@c3:
    sta chin
    and #$FFFE
    sta tmp4
@c2:                            ; leaning back under the HUD, he foreshortens
    lda #(CHIN_SRC - HAIR_TOP)*256
    sta WRDIVL
    lda chin
    sec
    sbc #CEIL
    A8
    sta WRDIVB
    A16
    nop
    nop
    nop
    nop
    nop
    nop
    lda #256
    sec
    sbc RDDIVL
    sta tmp0                    ; the most stretch there's room for
    sec
    sbc sq
    bpl @c4
    lda tmp0
    sta sq
@c4:
    lda sq
    eor #$FFFF
    inc a
    clc
    adc #256
    sta tmp1
    lda chin
    sta tmp0
    lda sq
    jsr smul                    ; chin * sq
    cmp #$8000
    ror a
    sta tmp5
    lda chin
    xba
    lsr a
    eor #$FFFF
    sec
    adc #CHIN_SRC*128           ; picture row at y = 0
    clc
    adc tmp5
    sta tmp0
    lda tmp1
    asl a
    asl a
    asl a
    sec
    sbc tmp1
    clc
    adc tmp0
    sec
    sbc #14*128
    pha                         ; less the line, at y = 14 (the loop steps first)
    ; lean: hofs per two lines
    lda m_ln
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    sta tmp3
    lda chin
    sec
    sbc #16
    lsr a
    sta tmp0
    lda tmp3
    jsr smul
    sta tmp5
    lda #(128 - HEAD_X)*256
    sec
    sbc m_hx
    sec
    sbc tmp5
    sta tmp2
    pla
    sta tmp0
    lda tmp1
    sec
    sbc #256
    sta tmp1
    ; body: a quarter of the head's sway, and it gives way when he ducks
    lda m_hx
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    sta tmp7
    lda #(128 - HEAD_X)*256
    sec
    sbc tmp7
    sta hbody
    lda chin
    clc
    adc #UNDER+NECK_MIN
    cmp #BODY_Y
    bcs @b1
    lda #BODY_Y
@b1:
    and #$FFFE
    sta bodyy
    lda tmp4                    ; the line under his chin belongs to the head: the
    clc                         ; neck stretches from just below it
    adc #UNDER
    sta tmp4
    ldx hdt
    phb
    A8
    lda #$7F
    pha
    plb
    A16
    lda #16                     ; the sky above him: 16 blank lines
    sta a:0,x
    stz a:1,x
    stz a:3,x
    txa
    clc
    adc #5
    tax
    ldy #16
@sky:                           ; nor is there anything above the picture
    tya
    xba
    lsr a
    clc
    adc tmp0
    bpl @hair
    stz a:1,x
    tya
    eor #$FFFF
    inc a
    sta a:3,x
    lda tmp2
    clc
    adc tmp3
    sta tmp2
    lda tmp0
    clc
    adc tmp1
    sta tmp0
    txa
    clc
    adc #5
    tax
    iny
    iny
    bra @sky
@hair:
    lda f:$7E0000+m_bn
    beq @plain
    jsr rows_bent
    bra @neck
@plain:
    jsr rows
@neck:
    ; the neck: picture rows chin..shoulder over whatever gap there is
    sty tmp6
    lda f:$7E0000+bodyy
    sta tmp4
    sec
    sbc tmp6
    jeq @body
    jcc @body
    lsr a
    sta tmp7                    ; two-line steps
    ; a neck leans a pixel and a half a line at the most: past that his shoulders come along,
    ; so it never tears off them, however far he ducks aside
    asl a
    adc tmp7
    xba
    sta tmp5
    lda f:$7E0000+hbody
    sec
    sbc tmp2
    bpl @right
    clc
    adc tmp5
    bpl @lean                   ; within reach
    lda tmp2
    sec
    sbc tmp5
    bra @drag
@right:
    sec
    sbc tmp5
    bmi @lean
    lda tmp2
    clc
    adc tmp5
@drag:
    sta f:$7E0000+hbody
@lean:
    lda #(SHOULDER - CHIN_SRC - UNDER)*128
    sta f:WRDIVL
    A8
    lda tmp7
    sta f:WRDIVB
    A16
    nop
    nop
    nop
    nop
    nop
    nop
    lda f:RDDIVL
    sec
    sbc #256
    sta tmp1
    lda f:$7E0000+hbody
    sec
    sbc tmp2
    php
    bpl @dp
    eor #$FFFF
    inc a
@dp:
    sta f:WRDIVL
    A8
    lda tmp7
    sta f:WRDIVB
    A16
    nop
    nop
    nop
    nop
    nop
    nop
    lda f:RDDIVL
    plp
    bpl @dq
    eor #$FFFF
    inc a
@dq:
    sta tmp3
    jsr rows
@body:
    sty tmp6
    stx tmp7
    lda #224
    sec
    sbc tmp6
    bcc @end
    beq @end
    sta a:0,x
    lda f:$7E0000+hbody
    xba
    and #$00FF
    eor #$0080
    sec
    sbc #$0080
    sta a:1,x
    lda #SHOULDER
    sec
    sbc tmp6
    sta a:3,x
    txa
    clc
    adc #5
    tax
@end:
    A8
    stz a:0,x
    plb
    lda hdb
    asl a
    TAYB
    A16
    lda tmp7
    sta hdlast,y
    A8
    ldx hdt
    stx $4372
    rts

; table rows from line Y to tmp4 (both even). DB = $7F, A16. tmp0/1 = picture
; row less the line, and its step (1/128), tmp2/3 = hofs and step (8.8). The map
; wraps at 256 both ways, so junk above bit 7 of either register doesn't matter.
; The line counts are all 2 and were written once (hd_init).
rows:
    .a16
    tya                         ; an odd one first, then two at a time
    eor tmp4
    and #2
    beq @pair
    lda tmp2
    clc
    adc tmp3
    sta tmp2
    xba
    sta a:1,x
    lda tmp0
    clc
    adc tmp1
    sta tmp0
    asl a
    xba
    sta a:3,x
    txa
    clc
    adc #5
    tax
    iny
    iny
@pair:
    cpy tmp4
    bcs @x
@l:
    lda tmp2
    clc
    adc tmp3
    sta tmp2
    xba
    sta a:1,x
    lda tmp0
    clc
    adc tmp1
    sta tmp0
    asl a
    xba
    sta a:3,x
    lda tmp2
    clc
    adc tmp3
    sta tmp2
    xba
    sta a:6,x
    lda tmp0
    clc
    adc tmp1
    sta tmp0
    asl a
    xba
    sta a:8,x
    txa
    clc
    adc #10
    tax
    iny
    iny
    iny
    iny
    cpy tmp4
    bcc @l
@x:
    rts

; the same with a curve in it: tmp7 = how much the slope changes per step
rows_c:
    .a16
    cpy tmp4
    bcs @x
@l:
    lda tmp3
    clc
    adc tmp7
    sta tmp3
    clc
    adc tmp2
    sta tmp2
    xba
    sta a:1,x
    lda tmp0
    clc
    adc tmp1
    sta tmp0
    asl a
    xba
    sta a:3,x
    txa
    clc
    adc #5
    tax
    iny
    iny
    cpy tmp4
    bcc @l
@x:
    rts

; the head with a dent in it: 64 lines round m_by lean over by m_bn px (8.8, to
; the right), in four arcs, so it swells and fades without a kink. A = m_bn
rows_bent:
    .a16
    eor #$FFFF
    inc a
.repeat 6                       ; the arcs add up to 64 of these
    cmp #$8000
    ror a
.endrepeat
    cmp #0
    beq @flat
    sta tmp7
    lda tmp4
    sta tmp5                    ; the chin
    lda f:$7E0000+m_by
    and #$00FE
    sec
    sbc #32
    bcs @a
    lda #0
@a:
    sty tmp6
    cmp tmp6
    bcs @b
    tya
@b:
    sta tmp6
    jsr @cut
    jsr rows
    lda #16
    jsr @arc
    jsr @flip
    lda #32
    jsr @arc
    jsr @flip
    lda #16
    jsr @arc
    lda tmp5
    sta tmp4
@flat:
    jmp rows
@arc:
    clc
    adc tmp6
    sta tmp6
    jsr @cut
    jmp rows_c
@cut:
    lda tmp6                    ; never past the chin
    cmp tmp5
    bcc @c
    lda tmp5
@c:
    sta tmp4
    rts
@flip:
    lda tmp7
    eor #$FFFF
    inc a
    sta tmp7
    rts

.a8
hd_init:
    .a8
    phb
    lda #$7F
    pha
    plb
    ldx #$0000
@l:
    lda #2
    sta a:W_HD0,x
    sta a:W_HD1,x
    A16
    txa
    clc
    adc #5
    tax
    A8
    cpx #$0280
    bcc @l
    plb
    ldx #W_HD0
    stx hdlast
    ldx #W_HD1
    stx hdlast+2
    rts

; A = screen row -> A = BG1 hofs there (from this frame's table). A16
hofs_at:
    .a16
    jsr row_index
    lda f:$7F0000+1,x
    and #$00FF
    eor #$0080
    sec
    sbc #$0080
    rts
vofs_at:
    jsr row_index
    lda f:$7F0000+3,x
    rts
row_index:
    sec
    sbc #16
    bcs @a
    lda #0
@a:
    cmp #184
    bcc @b
    lda #184
@b:
    lsr a
    sta tmp7
    asl a
    asl a
    adc tmp7
    adc #5
    adc hdt
    tax
    rts

; a point on his face -> spr_x, spr_y: X = rows above the chin, A = columns
; right of the centre line (signed). A16
feat:
    .a16
    pha
    stx tmp0
    lda sq
    jsr smul
    xba
    and #$00FF
    eor #$0080
    sec
    sbc #$0080
    clc
    adc tmp0
    eor #$FFFF
    sec
    adc chin
    sta spr_y
    jsr hofs_at
    sta tmp7
    pla
    clc
    adc #128
    sec
    sbc tmp7
    sta spr_x
    rts
.a8

; ---- sunbeams -----------------------------------------------------------
; b1x / b2x = where a beam's middle crosses the top of the screen (words, px)
build_beams:
    .a8
    A16
    ldy #W_BT0
    lda hdb
    and #$0001
    beq @t
    ldy #W_BT1
@t:
    lda b1x
    jsr @one
    lda b2x
    jsr @one
    ldy #W_BT0
    lda hdb
    and #$0001
    beq @u
    ldy #W_BT1
@u:
    A8
    sty $4352
    A16
    tya
    clc
    adc #8
    sta $4362
    A8
    rts
@one:
    .a16
    ; first entry = (404 - x) * 2, two bytes each
    eor #$FFFF
    sec
    adc #404
    asl a
    asl a
    clc
    adc #W_BEAM
    pha
    tyx
    A8
    lda #($80 | 112)
    sta f:$7F0000,x
    sta f:$7F0003,x
    lda #0
    sta f:$7F0006,x
    A16
    pla
    sta f:$7F0001,x
    clc
    adc #224
    sta f:$7F0004,x
    tya
    clc
    adc #8
    tay
    rts
.a8

; ---- sprites --------------------------------------------------------------
; dm: Y = oam list (this bank), spr_x / spr_y = where. A16 in and out
; dms: the same for one that reaches 32 px at most from its anchor (it's nearly always
; well on the screen, which is quicker); dmq: for one that is known to be
dms:
    .a16
    lda spr_x
    sec
    sbc #32
    cmp #192
    bcs dm
    lda spr_y
    sbc #31
    cmp #160
    bcs dm
dmq:
    sec
    bra dm0
; dmh: half a hat, 64 px across and 40 up
dmh:
    lda spr_x
    sec
    sbc #64
    cmp #128
    bcs dm
    lda spr_y
    sbc #39
    cmp #160
    bcc dmq
dm:
    clc
dm0:
    .a16
    ldx oamp
    bcc @maybe
    cpx #(512 - 20*4)
    bcs @p
    bra @q
@maybe:
    lda spr_x                   ; well inside the screen: no clipping
    sec
    sbc #64
    cmp #128
    bcs @p
    lda spr_y
    sbc #63
    cmp #96
    bcs @p
    cpx #(512 - 40*4)
    bcs @p
@q:
    lda spr_y
    xba
    ora spr_x
    sta tmp1
@f:
    lda a:0,y
    cmp #$8000
    jeq @done
    clc
    adc tmp1
    sta oam_buf,x
    lda a:2,y
    sta oam_buf+2,x
    lda a:4,y
    sta oamh,x
    txa
    clc
    adc #4
    tax
    tya
    adc #10
    tay
    bra @f
@p:
    lda a:0,y
    cmp #$8000
    beq @done
    lda a:6,y
    clc
    adc spr_x
    clc
    adc #16
    cmp #272
    bcs @skip
    sbc #15                     ; (carry is clear: - 16)
    sta tmp0
    lda a:8,y
    clc
    adc spr_y
    cmp #224
    bcc @y
    cmp #$FFF1
    bcc @skip
@y:
    cpx #512
    bcs @done
    xba
    and #$FF00
    sta tmp1
    lda tmp0
    and #$00FF
    ora tmp1
    sta oam_buf,x
    lda a:2,y
    sta oam_buf+2,x
    lda tmp0
    xba
    and #$0001
    ora a:4,y
    sta oamh,x
    inx
    inx
    inx
    inx
@skip:
    tya
    clc
    adc #10
    tay
    bra @p
@done:
    stx oamp
    rts

; park the sprites left over from last frame, pack the high bits
oam_end:
    .a8
    ldx oamp
    lda #$F0
@park:
    cpx oaml
    bcs @pk
    sta oam_buf+1,x
    stz oamh,x
    inx
    inx
    inx
    inx
    bra @park
@pk:
    ldx oamp
    stx oaml
    stx tmp0
    ldx #$0000
    ldy #$0000
@h:
    lda oamh+12,x
    asl a
    asl a
    ora oamh+8,x
    asl a
    asl a
    ora oamh+4,x
    asl a
    asl a
    ora oamh,x
    sta oam_hi,y
    iny
    A16
    txa
    clc
    adc #16
    tax
    A8
    cpx tmp0                    ; (the parked ones don't matter)
    bcc @h
    rts

; ---- pictures into the sprite slots -----------------------------------------
; w_* = the frame wanted, s_* = the frame in VRAM (and the one drawn).
NSLOT = 8
sl_vram: .word $6000, $6040, $6400, $6460, $64B0, $6B00, $6B40, $7000 ; eye l, eye r, mouth, his hand, friend, nose, your hand, your arm or the bottle
sl_rows: .word 4, 4, 5, 6, 7, 4, 5, 8
sl_len:  .word 128, 128, 192, 160, 160, 128, 160, 160
sl_size: .word 512, 512, 960, 960, 1120, 512, 800, 1280
sl_src:  .word FR_EYE, FR_EYE, FR_MOUTH, FR_CHAND, FR_FRIEND, FR_NOSE, .loword(sun_hand), .loword(sun_swap)
sl_bank: .word $7F, $7F, $7F, $7F, $7F, $7F, ^sun_hand, ^sun_swap

slots:
    .a8
    A16
    ldx #$0000
@s:
    lda w_slot,x
    cmp s_slot,x
    beq @next
    lda sl_size,x
    cmp Q_LEFT
    bcs @next                   ; not this frame
    lda dmaq_len
    cmp #(8*16)
    bcs @next
    lda Q_LEFT
    sec
    sbc sl_size,x
    sta Q_LEFT
    lda w_slot,x
    sta s_slot,x
    ; source = base + frame * size
    tay
    lda sl_src,x
    sta tmp1
@m:
    dey
    bmi @got
    lda tmp1
    clc
    adc sl_size,x
    sta tmp1
    bra @m
@got:
    lda sl_bank,x
    sta q_bank
    lda sl_vram,x
    sta tmp0
    lda sl_len,x
    sta tmp2
    lda sl_rows,x
    sta tmp3
@r:
    jsr q_add
    lda tmp0
    clc
    adc #256
    sta tmp0
    lda tmp1
    clc
    adc tmp2
    sta tmp1
    dec tmp3
    bne @r
    lda #$007F
    sta q_bank
@next:
    inx
    inx
    cpx #(NSLOT*2)
    bne @s
    A8
    ; the speech bubble: two bitplanes in ROM, four in VRAM
    lda busy
    jne @x
    lda w_bub
    cmp s_bub
    jeq @x
    lda bub_st
    jne @up
    ; unpack (one frame), upload (the next)
    lda w_bub
    A16
    and #$00FF
    xba
    asl a                       ; 512 a bubble
    tax
    ldy #$0000
    phb
    A8
    lda #$7F
    pha
    plb
    A16
@t:
.repeat 8, I
    lda f:sun_bub+I*2,x
    sta a:W_BUB+I*2,y
    lda #0
    sta a:W_BUB+16+I*2,y
.endrepeat
    txa
    clc
    adc #16
    tax
    tya
    clc
    adc #32
    tay
    cpy #1024
    bne @t
    A8
    plb
    lda w_bub
    sta u_bub
    inc bub_st
@x:
    rts
@up:
    .a8
    A16
    lda Q_LEFT
    cmp #1024
    bcc @wait
    lda dmaq_len
    cmp #(8*18)
    bcs @wait
    lda Q_LEFT
    sbc #1023
    sta Q_LEFT
    lda #$6080
    sta tmp0
    lda #W_BUB
    sta tmp1
    lda #256
    sta tmp2
    lda #4
    sta tmp3
@u:
    jsr q_add
    lda tmp0
    clc
    adc #256
    sta tmp0
    lda tmp1
    clc
    adc #256
    sta tmp1
    dec tmp3
    bne @u
    A8
    stz bub_st
    lda u_bub
    sta s_bub
    rts
@wait:
    A8
    rts

; ---- somebody you know in the good chair (tools/art_sun.py crowd). In a crowd it's whoever's up
; next; on your own, someone nobody picked. Their pictures go over STRAW HAT's, already unpacked
heckler:
    .a8
    lda num_players
    cmp #2
    bcc @solo
    lda cur_player
    inc a
    cmp num_players
    bcc @next
    lda #$00
@next:
    jsl player_who
    bra @who
@solo:
    lda num_players
    sta tmp1
    stz tmp1+1
    A16
    lda night                   ; (not who's in the badminton)
    and #$7FFF
    clc
    adc #9
@mod:
    cmp #NUM_WHO
    bcc @modded
    sbc #NUM_WHO
    bra @mod
@modded:
    A8
    jsl who_pick_free
@who:
    A16
    and #$00FF
    asl a
    asl a
    asl a
    asl a
    asl a
    tay                         ; a word for where they start, fifteen colours
    lda #.loword(sun_seat)
    sta ptr0
    A8
    lda #^sun_seat
    sta ptr0+2
    lda #$7F
    sta ptr1+2
    A16
    lda [ptr0],y
    pha
    ldx #$0000
@pal:
    iny
    iny
    lda [ptr0],y
    sta pal_buf + (176 + 1)*2,x
    inx
    inx
    cpx #30
    bcc @pal
    ply
    ldx #FR_FRIEND
@op:
    A8
    lda [ptr0],y
    iny
    cmp #$00
    beq @done
    bmi @back
    sta tmp0
@lit:
    lda [ptr0],y
    iny
    sta f:$7F0000,x
    inx
    dec tmp0
    bne @lit
    bra @op
@back:
    and #$7F
    clc
    adc #3
    sta tmp0
    stz tmp0+1
    A16
    lda [ptr0],y
    iny
    iny
    sta tmp1
    lda tmp1
    beq @same
    phy
    txa
    sec
    sbc tmp1
    sta ptr1
    ldy #$0000
    A8
@c:
    lda [ptr1],y
    sta f:$7F0000,x
    iny
    inx
    dec tmp0
    bne @c
    ply
    bra @op
@same:
    txa
    clc
    adc tmp0
    tax
    bra @op
@done:
    rts

; ---- LZSS: sun_blob -> $7F:W_BLOB, BLOB_LEN bytes (art_sun.py pack)
unpack:
    .a8
    phb
    lda #$7F
    pha
    plb
    ldx #$0000                  ; source
    ldy #W_BLOB
@flags:
    lda f:sun_blob,x
    inx
    sta tmp0
    lda #8
    sta tmp0+1
@item:
    lsr tmp0
    bcc @match
    lda f:sun_blob,x
    inx
    sta a:0,y
    iny
@next:
    cpy #(W_BLOB + BLOB_LEN)
    bcs @done
    dec tmp0+1
    bne @item
    bra @flags
@match:
    A16
    lda f:sun_blob,x
    inx
    inx
    phx
    pha
    and #$0FFF
    sta tmp1
    tya
    clc
    sbc tmp1
    tax                         ; y - distance
    pla
    xba
    lsr a
    lsr a
    lsr a
    lsr a
    and #$000F
    clc
    adc #3
    sta tmp1
    A8
@c:
    lda a:0,x
    sta a:0,y
    inx
    iny
    dec tmp1
    bne @c
    plx
    bra @next
@done:
    plb
    rts
