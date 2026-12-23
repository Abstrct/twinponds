; SPF COLIN, part 2: painting on a face.
; Colin's skin is SUN_NCAN tiles of BG1 kept in WRAM (W_CAN, bank $7F), with a
; bit mask of the pixels that take cream (W_MASK). A brush is one of the
; W_STAMPS: 8 phases x 4 columns x 24 rows of bits. Touched tiles are marked
; per canvas row (P_LO/P_HI) and flush_canvas queues them for the next vblank.
; A pixel is a state in planes 2-3 and one of four tones in planes 0-1, so the
; light on his face shows through everything that happens to it (rubbed-in skin has a
; glossier set of its own, sun_tone: white streaks and glints, so it reads in any light):
; 001x wet cream (2 white, 3 edge), 01xx rubbed in, 10xx bare, 11xx burnt, 0001 ink.

P_N      = ptr2                 ; (direct page: the loops run with DB = $7F)
P_WET    = ptr1
SP_RUB   = 0                    ; brushes
SP_DAB_S = 768                  ; a dab: its shaded edge, then its white top
SP_DAB   = 768*2
SP_SML_S = 768*3
SP_SML   = 768*4

; ---- stamp: P_X / P_Y = centre in the picture (words), P_ST = brush,
; P_OP = 0 cream edge, 1 cream, 2 rub. A8 XY16; clobbers tmp0-7
stamp:
    .a8
    A16
    stz P_CNT
    lda P_X
    sec
    sbc #12
    jmi @no
    sta tmp0
    lsr a
    lsr a
    lsr a
    sta P_COL
    lda tmp0
    and #7
    asl a                       ; phase * 96
    asl a
    asl a
    asl a
    asl a
    sta tmp1
    asl a
    clc
    adc tmp1
    adc P_ST
    adc #W_STAMPS
    sta P_SRC
    lda P_Y
    sec
    sbc #12
    jmi @no
    sta tmp0
    and #7
    sta P_YO
    lda tmp0
    lsr a
    lsr a
    lsr a
    sec
    sbc #SUN_CR
    sta P_ROW                   ; may start above the canvas (negative)
    stz P_TR
    lda #32
    sta P_TE
    lda P_OP
    and #$00FF
    cmp #2
    beq @rubs
    lda j_n                     ; a splat: the top half, then the bottom one
    lsr a
    bcc @row16
    lda P_ROW
    inc a
    inc a
    sta P_ROW
    lda #16
    sta P_TR
    bra @row
@row16:
    lda #16
    sta P_TE
    bra @row
@rubs:
    lda rubph                   ; rubbing: a quarter of the brush a frame
    clc
    adc P_ROW
    sta P_ROW
    lda rubph
    asl a
    asl a
    asl a
    sta P_TR
    adc #8
    sta P_TE
@row:
    lda P_ROW
    cmp #SUN_ROWS
    bcs @nextrow
    ; first and last pixel row of the brush inside this tile
    lda P_TR
    bne @f0
    lda P_YO
    bra @f1
@f0:
    lda #0
@f1:
    sta P_Y0
    lda #8
    sta P_Y1
    lda P_TR
    cmp #24
    bcc @l1
    lda P_YO
    beq @nextrow
    sta P_Y1
@l1:
    stz P_C
@col:
    jsr stamp_tile
    lda P_C
    clc
    adc #24
    sta P_C
    cmp #96
    bcc @col
@nextrow:
    inc P_ROW
    lda P_TR
    clc
    adc #8
    sta P_TR
    cmp P_TE
    bcc @row
@no:
    A8
    rts

; one tile of the brush. A16
stamp_tile:
    .a16
    lda P_C                     ; column = P_COL + P_C / 24
    beq @c0
    cmp #48
    bcc @c1
    beq @c2
    lda #3
    bra @c
@c2:
    lda #2
    bra @c
@c1:
    lda #1
    bra @c
@c0:
    lda #0
@c:
    clc
    adc P_COL
    sta tmp0
    ldx P_ROW
    lda sun_r0,x
    and #$00FF
    sta tmp1
    lda tmp0
    sec
    sbc tmp1
    bcs @r1
    rts
@r1:
    sta tmp0                    ; cell in the row
    lda sun_rn,x
    and #$00FF
    cmp tmp0
    beq @out
    bcs @in
@out:
    rts
@in:
    txa
    asl a
    tax
    lda sun_rb,x
    clc
    adc tmp0
    sta P_TILE
    asl a
    asl a
    asl a
    sta tmp1                    ; tile * 8
    ; brush pointer so that [tmp2],y with y = tile*8 + row works
    lda P_SRC
    clc
    adc P_C
    adc P_TR
    sec
    sbc P_YO
    sec
    sbc tmp1
    sta tmp2
    lda tmp1
    clc
    adc P_Y1
    sta tmp3                    ; last y
    lda tmp1
    asl a
    asl a
    adc P_Y0
    adc P_Y0
    tax                         ; canvas offset
    lda tmp1
    adc P_Y0
    tay
    stz P_N
    lda P_LOAD
    sta tmp6
    A8
    lda P_OP
    phb
    pha
    lda #$7F
    pha
    plb
    pla
    beq @edge
    cmp #1
    beq @cream
    jmp @rub

    ; ---- wet cream, darker edge (colour 3); rubbed-in skin stays as it is
@edge:
    lda (tmp2),y
    and a:W_MASK,y
    beq @e9
    sta tmp4
    lda a:W_CAN+16,x            ; rubbed in = 01xx
    eor #$FF
    ora a:W_CAN+17,x
    and tmp4
    beq @e9
    sta tmp4
    ora a:W_CAN,x
    sta a:W_CAN,x
    lda tmp4
    ora a:W_CAN+1,x
    sta a:W_CAN+1,x
    lda tmp4
    eor #$FF
    pha
    and a:W_CAN+16,x
    sta a:W_CAN+16,x
    pla
    and a:W_CAN+17,x
    sta a:W_CAN+17,x
    inc P_N
@e9:
    iny
    inx
    inx
    cpy tmp3
    bne @edge
    jmp @end
    ; ---- its white top: only over the edge colour just laid
@cream:
    lda (tmp2),y
    and a:W_MASK,y
    beq @c9
    and a:W_CAN,x
    and a:W_CAN+1,x
    sta tmp4
    lda a:W_CAN+16,x
    ora a:W_CAN+17,x
    eor #$FF
    and tmp4
    beq @c9
    eor #$FF
    and a:W_CAN,x
    sta a:W_CAN,x
    inc P_N
@c9:
    iny
    inx
    inx
    cpy tmp3
    bne @cream
    jmp @end
    ; ---- rub: wet cream blends in and loads the hand; a loaded hand spreads
    ; it over bare skin
@rub:
    lda (tmp2),y
    and a:W_MASK,y
    jeq @r9
    sta tmp4
    lda a:W_CAN+16,x
    eor #$FF
    ora a:W_CAN+17,x
    and tmp4
    jeq @r9
    sta tmp4                    ; everything here not rubbed in yet
    lda a:W_CAN+16,x
    ora a:W_CAN+17,x
    eor #$FF
    and tmp4
    sta tmp5                    ; ...of that, wet
    beq @dry
    phx
    TAXB
    lda f:sun_pop,x
    sta tmp7
    stz tmp7+1
    plx
    A16
    lda tmp7
    asl a
    asl a
    asl a                       ; a pixel of cream covers eight
    adc tmp6
    sta tmp6
    A8
    lda #1
    sta P_WET
@dry:
    lda tmp4
    eor tmp5
    beq @lay                    ; nothing bare under it
    A16
    lda tmp6
    A8                          ; (keeps the flags)
    beq @wetonly
    bmi @wetonly
    phx
    TAXB
    lda f:sun_pop,x
    plx
    sta tmp7
    stz tmp7+1
    A16
    lda tmp6
    sec
    sbc tmp7
    sta tmp6
    A8
    lda tmp4
    bra @lay
@wetonly:
    lda tmp5
    sta tmp4
@lay:
    lda tmp4
    beq @r8
    ora a:W_CAN+16,x
    sta a:W_CAN+16,x
    lda tmp4
    eor #$FF
    sta tmp5
    and a:W_CAN+17,x
    sta a:W_CAN+17,x
    lda f:sun_tone,x            ; its own light and shade come back, with a gloss on them
    and tmp4
    sta tmp7
    lda a:W_CAN,x
    and tmp5
    ora tmp7
    sta a:W_CAN,x
    lda f:sun_tone+1,x
    and tmp4
    sta tmp7
    lda a:W_CAN+1,x
    and tmp5
    ora tmp7
    sta a:W_CAN+1,x
    phx
    lda tmp4
    TAXB
    lda f:sun_pop,x
    plx
    clc
    adc P_N
    sta P_N
@r8:
@r9:
    iny
    inx
    inx
    cpy tmp3
    jne @rub
@end:
    plb
    A16
    lda tmp6
    sta P_LOAD
    lda P_N
    and #$00FF
    beq @x
    ldx P_TILE
    pha
    lda sun_tz,x
    and #$00FF
    cmp #7
    bcs @free
    asl a
    tax
    lda P_OP
    and #$00FF
    cmp #2
    bne @free
    pla
    pha
    clc
    adc z_cov,x
    sta z_cov,x
@free:
    pla
    clc
    adc P_CNT
    sta P_CNT
    ldx P_TILE
    jsr mark_tile
@x:
    rts
.a8

; X = tile, its row and cell from P_ROW / tmp0: note it for flush_canvas. A16
mark_tile:
    .a16
    ldx P_ROW
    A8
    lda tmp0
    cmp P_LO,x
    bcs @a
    sta P_LO,x
@a:
    cmp P_HI,x
    bcc @b
    sta P_HI,x
@b:
    A16
    rts
.a8

; X = tile (word): mark it by number
mark_num:
    .a8
    A16
    ldy #(SUN_ROWS-1)*2
    txa
@r:
    cmp sun_rb,y
    bcs @got
    dey
    dey
    bra @r
@got:
    sec
    sbc sun_rb,y
    sta tmp3
    tya
    lsr a
    tay
    A8
    lda tmp3
    cmp P_LO,y
    bcs @a
    sta P_LO,y
@a:
    cmp P_HI,y
    bcc @b
    sta P_HI,y
@b:
    rts

; ---- queue the touched tiles, as many rows as Q_LEFT bytes allow
flush_canvas:
    .a8
    ldx #$0000
@r:
    lda P_LO,x
    cmp #$FF
    beq @next
    A16
    phx
    lda P_LO,x
    and #$00FF
    sta tmp0
    lda P_HI,x
    and #$00FF
    sec
    sbc tmp0
    inc a
    asl a
    asl a
    asl a
    asl a
    asl a
    sta tmp2                    ; bytes
    lda Q_LEFT
    sec
    sbc tmp2
    bcc @full
    sta Q_LEFT
    txa
    asl a
    tax
    lda sun_rb,x
    clc
    adc tmp0
    asl a
    asl a
    asl a
    asl a
    tay
    clc
    adc #16                     ; canvas = BG tile 1 on
    sta tmp0
    tya
    asl a
    adc #W_CAN
    sta tmp1
    jsr q_add
    bcs @full
    plx
    A8
    lda #$FF
    sta P_LO,x
    stz P_HI,x
@next:
    .a8
    inx
    cpx #SUN_ROWS
    bne @r
    rts
@full:
    .a16
    plx
    A8
    rts

; tmp0 = VRAM word, tmp1 = source in bank q_bank, tmp2 = bytes. A16; carry = full
q_add:
    .a16
    ldy dmaq_len
    cpy #(8*24)
    bcs @x
    lda tmp0
    sta dmaq,y
    lda tmp1
    sta dmaq+2,y
    lda tmp2
    sta dmaq+5,y
    A8
    lda q_bank
    sta dmaq+4,y
    lda #$80
    sta dmaq+7,y
    A16
    tya
    clc
    adc #8
    sta dmaq_len
    clc
@x:
    rts
.a8

; ---- jobs on a whole zone, a few tiles a frame. f_mode 0 = it's covered:
; whatever is left of it blends in. 1-4 = it burns: the patch grows to that size.
; f_zone = zone + 1 (0 = nothing to do), f_ptr = where in its tile list (tile,
; mask); 8 = every tile. f_wait = zones waiting to be blended in; z_stage = how
; far each has been painted burnt.
fill_tick:
    .a8
    lda busy
    bne @idle
    lda frame                   ; (turn about with a rubbing hand)
    and rubbing+1
    lsr a
    bcs @idle
    lda f_zone
    bne @on
    ldx #$0000                  ; covered ones first
@w:
    lda f_wait,x
    bne @cover
    inx
    cpx #8
    bne @w
    lda w_i                     ; (not while the cream is being wiped off)
    cmp #<SUN_NCAN
    bne @idle
    ldx #$0000                  ; then any that got redder
@b:
    lda z_done,x
    bne @bn
    lda z_burn+1,x
    ldy #$0000
@lv:
    cmp st_min,y
    bcc @lvx
    iny
    cpy #4
    bne @lv
@lvx:
    tya
    cmp z_stage,x
    beq @bn
    bcs @burn
@bn:
    inx
    inx
    cpx #14
    bne @b
@idle:
    rts
@burn:
    sta z_stage,x
    sta f_mode
    A16
    txa
    lsr a
    bra @start
@cover:
    .a8
    stz f_wait,x
    stz f_mode
    A16
    txa
@start:
    .a16
    tay
    asl a
    tax
    stz f_ptr
    cpx #14
    beq @all
    lda sun_zl,x
    sta f_ptr
@all:
    A8
    tya
    inc a
    sta f_zone
@on:
    inc busy
    lda #3
    sta f_n
@t:
    lda f_zone
    cmp #8
    beq @every
    ldy f_ptr
    ldx a:2,y
    stx tmp6                    ; which mask
    ldx a:0,y
    cpx #$FFFF
    beq @done
    iny
    iny
    iny
    iny
    sty f_ptr
    bra @do
@every:
    ldx #$0000
    stx tmp6
    ldx f_ptr
    cpx #SUN_NCAN
    bcs @done
    inx
    stx f_ptr
    dex
@do:
    jsr fill_tile
    dec f_n
    bne @t
    rts
@done:
    stz f_zone
    rts
st_min: .byte 26, 74, 124, RED

; X = tile, tmp6 = zone mask number
fill_tile:
    .a8
    phx
    A16
    lda tmp6
    asl a
    asl a
    asl a
    sta tmp6                    ; zone mask index
    txa
    asl a
    asl a
    asl a
    sta tmp1                    ; mask index
    asl a
    asl a
    sta tmp5                    ; canvas offset
    sta tmp7                    ; burn map index
    A8
    lda #8
    sta f_n+1
@r:
    ldx tmp6
    lda f:sun_zmask,x
    inx
    stx tmp6
    ldx tmp1
    and f:$7F0000+W_MASK,x
    inx
    stx tmp1
    sta tmp4
    lda f_mode
    beq @cover
    ; --- burn: bare pixels inside this size of patch
    cmp #4
    beq @m
    ldx tmp7
    cmp #2
    beq @two
    bcs @three
    lda f:sun_tone+16,x
    and f:sun_tone+24,x
    bra @lev
@two:
    lda f:sun_tone+24,x
    bra @lev
@three:
    lda f:sun_tone+16,x
    ora f:sun_tone+24,x
@lev:
    and tmp4
    sta tmp4
@m:
    ldx tmp5
    lda f:$7F0000+W_CAN+17,x
    and tmp4
    ora f:$7F0000+W_CAN+16,x
    sta f:$7F0000+W_CAN+16,x
    bra @n
@cover:
    ldx tmp5
    lda tmp4
    ora f:$7F0000+W_CAN+16,x
    sta f:$7F0000+W_CAN+16,x
    lda tmp4
    eor #$FF
    sta tmp3
    and f:$7F0000+W_CAN+17,x
    sta f:$7F0000+W_CAN+17,x
    lda f:sun_tone,x
    and tmp4
    sta tmp2
    lda f:$7F0000+W_CAN,x
    and tmp3
    ora tmp2
    sta f:$7F0000+W_CAN,x
    lda f:sun_tone+1,x
    and tmp4
    sta tmp2
    lda f:$7F0000+W_CAN+1,x
    and tmp3
    ora tmp2
    sta f:$7F0000+W_CAN+1,x
@n:
    inx
    inx
    stx tmp5
    ldx tmp7
    inx
    stx tmp7
    dec f_n+1
    jne @r
    plx
    jmp mark_num

; ---- wipe: every wet pixel goes back to bare skin (sneeze, towel), 8 tiles a
; frame while w_i < SUN_NCAN
wipe_tick:
    .a8
    ldx w_i
    cpx #SUN_NCAN
    bcs @no
    lda busy
    beq @on
@no:
    rts
@on:
    inc busy
    lda #12                     ; clean tiles are quick, wet ones cost four
    ldx st
    cpx #ST_TOWEL               ; (a towel is a lot to draw: slower behind it)
    bne @n12
    lda #8
@n12:
    sta f_n
@t:
    A16
    lda w_i
    asl a
    asl a
    asl a
    asl a
    asl a
    tax
    A8
    stz tmp4
    lda #8
    sta tmp5
@r:
    lda f:$7F0000+W_CAN+16,x
    ora f:$7F0000+W_CAN+17,x
    eor #$FF
    and f:$7F0000+W_CAN+1,x
    beq @n
    sta tmp3                    ; wet here
    eor #$FF
    sta tmp2
    inc tmp4
.repeat 4, I
    lda f:$7F0000+W_CAN+(I & 1)+(I >> 1)*16,x
    and tmp2
    sta tmp0
    lda f:sun_bg+32+(I & 1)+(I >> 1)*16,x
    and tmp3
    ora tmp0
    sta f:$7F0000+W_CAN+(I & 1)+(I >> 1)*16,x
.endrepeat
@n:
    inx
    inx
    dec tmp5
    bne @r
    lda tmp4
    beq @clean
    ldx w_i
    jsr mark_num
    lda f_n
    sec
    sbc #3
    beq @last
    bcs @more
@last:
    lda #1
@more:
    sta f_n
@clean:
    ldx w_i
    inx
    stx w_i
    cpx #SUN_NCAN
    bcs @all
    dec f_n
    jne @t
@x:
    rts
@all:                           ; (what was wet under his hat is in the shade now)
    lda hat
    cmp #2
    bne @x
    lda #1
    sta sh_m
    stz sh_i
    rts

; ---- a fresh face, one canvas row a frame while r_i < SUN_ROWS
fresh_tick:
    .a8
    lda r_i
    cmp #SUN_ROWS
    bcc @on
    rts
@on:
    TAXB
    jsr fresh_row
    inc r_i
    rts

; X = canvas row: skin as born, marked for upload
fresh_row:
    .a8
    phx
    stz P_LO,x
    lda sun_rn,x
    dec a
    sta P_HI,x
    A16
    lda sun_rn,x
    and #$00FF
    xba
    lsr a
    lsr a
    lsr a
    dec a
    pha                         ; bytes - 1
    txa
    asl a
    tax
    lda sun_rb,x
    asl a
    asl a
    asl a
    asl a
    asl a
    pha
    clc
    adc #W_CAN
    tay
    pla
    clc
    adc #.loword(sun_bg)+32
    tax
    pla
    phb
    mvn #^sun_bg, #$7F
    plb
    A8
    plx
    rts
