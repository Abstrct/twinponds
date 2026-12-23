; SMOKE FOLLOWS YOU: the picture. Sprites go in front to back.

AT_FIRE  = $30                  ; priority 3, OBJ palette 0
AT_PROP  = $32
AT_LOST  = AT_FIRE              ; (its reds and whites do for points that go: art_fire.py, FIRE_AS)
AT_ME    = $34                  ; your body and your head: out of the smoke
AT_HEAD  = $36
AT_L     = $38                  ; the friends, in it
AT_G     = $3A
AT_C     = $3C
AT_K     = $3E

; p16: a 16x16 sprite wholly on screen. A16: tmp4 = x, tmp5 = y, tmp6 = tile | attr<<8
p16:
    .a16
    ldy oam_idx
    cpy #512
    bcs @x
    lda tmp5
    xba
    and #$FF00
    ora tmp4
    sta oam_buf,y
    lda tmp6
    sta oam_buf+2,y
    tya
    lsr a
    lsr a
    and #$0003
    tax
    tya
    lsr a
    lsr a
    lsr a
    lsr a
    tay
    A8
    lda a:big_bits,x
    ora oam_hi,y
    sta oam_hi,y
    A16
    lda oam_idx
    clc
    adc #4
    sta oam_idx
@x:
    rts
    .a8
big_bits: .byte $02, $08, $20, $80

; SPR tile, attr, size: the engine's clipped sprite at spr_x, spr_y (A8)
.macro SPR tile, attr, size
    ldx #(tile)
    stx spr_tile
    lda #(attr)
    sta spr_attr
    lda #(size)
    sta spr_size
    jsl oam_put
.endmacro

f_draw:
    jsl oam_clear
    A16                         ; screen shake
    lda shake
    lsr a
    and #$0003
    tax
    lda a:shake_x,x
    and #$00FF
    cmp #$0080
    bcc @s
    ora #$FF00
@s:
    ldy shake
    bne @s1
    lda #$0000
@s1:
    sta bg2x
    A8
    jsr d_pops
    jsr d_bubbles
    jsr d_mallow
    jsr d_breath
    jsr haze
    jsr rims
    jsr d_sparks
    jsr me_stream
    jsr d_order
    jsr d_floor
    jmp slots_stream
shake_x: .byte 0, 1, $FF, 2     ; 2, 1, 1, 0: two frames each

; ---- score pops ----
d_pops:
    ldx #$0000
@p:
    A16
    lda pop_t,x
    jeq @n
    dec pop_t,x
    ; up to the dark over the roofs, clear of windows and speech, and hang there
    lda pop_y,x
    sec
    sbc f:pop_top,x
    beq @h
    bmi @h
    lsr a
    lsr a
    lsr a
    inc a
    eor #$FFFF
    sec
    adc pop_y,x
    sta pop_y,x
@h:
    lda pop_x,x
    sec
    sbc #19
    sta spr_x
    lda pop_y,x
    sta spr_y
    cpx #$0000
    beq @d0
    ldy #$0005
    bra @d
@d0:
    ldy #$0000
@d:
    A8
    phx
    lda #5
    sta tmp0
@c:
    lda pop_d,y
    cmp #$FF
    beq @sk
    phy
    asl a
    TAXB
    A16
    lda a:dig_tile,x
    sta spr_tile
    lda $03,s                   ; (which pop: X, under the Y just pushed)
    tax
    lda pop_c,x
    beq :+
    lda #(AT_LOST^AT_PROP)
:
    eor #AT_PROP
    A8
    sta spr_attr
    stz spr_size
    jsl oam_put
    ply
@sk:
    A16
    lda spr_x
    clc
    adc #7
    sta spr_x
    A8
    iny
    dec tmp0
    bne @c
    plx
    lda pop_c,x
    beq @n
    jsr d_tab
@n:
    A8
    inx
    inx
    cpx #4
    jne @p
    rts
; points lost: a red tab behind the digits of pop X, just wide enough. Keeps X
d_tab:
    phx
    A16
    lda pop_d+1                 ; a hundreds digit to cover, or only tens? (pop 0's, pop 1's)
    cpx #$0000
    beq :+
    lda pop_d+6
:
    and #$00FF
    eor #$00FF
    cmp #$0001                  ; carry: there's a digit
    lda #$FFF2
    bcs @four
    lda #$FFF9
@four:
    clc
    adc pop_x,x
    sta spr_x
    lda pop_y,x
    sec
    sbc #4
    sta spr_y
    lda pop_x,x
    clc
    adc #2
    pha
    A8
    SPR T_TAB, AT_LOST, 1
    plx
    stx spr_x
    lda #(AT_LOST|$40)
    sta spr_attr
    jsl oam_put
    plx
    rts
pop_top:  .word 57, 66
dig_tile: .word T_DIG0, T_DIG1, T_DIG2, T_DIG3, T_DIG4, T_DIG5, T_DIG6, T_DIG7, T_DIG8, T_DIG9, T_DIGP, T_DIGM

; ---- speech bubbles ----
d_bubbles:
    ldx #$0000
@f:
    A16
    lda fr_bub,x
    beq @n
    sta spr_tile
    lda fr_x,x
    sec
    sbc #8
    sta spr_x
    lda fr_an,x                 ; it bobs
    lsr a
    lsr a
    lsr a
    and #$0001
    clc
    adc fr_y,x
    sec
    sbc #56
    sta spr_y
    cpx #FR_K
    bne @go
    ldy fr_bub+FR_C             ; (one grumble at a time when they're close)
    beq @alone
    lda spr_x
    sec
    sbc fr_x+FR_C
    clc
    adc #32
    cmp #48
    bcc @n
@alone:
    lda spr_y                   ; (on their feet: a head higher)
    sec
    sbc #8
    sta spr_y
@go:
    A8
    lda #AT_PROP
    sta spr_attr
    lda #1
    sta spr_size
    phx
    jsl oam_put
    plx
@n:
    A8
    inx
    inx
    cpx #8
    bne @f
    ; asleep
    lda g_quit
    cmp #FAIL_OWN2
    bne @x
    ldx p_x
    stx spr_x
    A16
    lda p_y
    sec
    sbc #50
    sta spr_y
    A8
    SPR T_ZZZ, AT_PROP, 1
@x:
    rts

; ---- the stick and what's on it ----
d_mallow:
    ldx smr_t                   ; a s'more, held high, clear of your hat (and not while you're bent double)
    beq @ns
    lda g_state
    cmp #ST_FIT
    beq @ns
    A16
    lda p_x
    sec
    sbc #8
    sta spr_x
    lda p_size                  ; on the tips of your fingers, however far off you are; up it goes, twice
    asl a
    tax
    lda smr_t
    and #$0008
    lsr a
    lsr a
    clc
    adc p_y
    sec
    sbc a:smore_up,x
    sta spr_y
    A8
    SPR T_SMOREBIG, AT_PROP, 1
    rts
@ns:
    lda g_state
    cmp #ST_FIT
    beq @no
    cmp #ST_END
    beq @no
    cmp #ST_EAT
    bne @stick
@no:
    rts
@stick:
    A16
    lda m_x
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    sta tmp0                    ; the end, on screen
    lda m_y
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    sta tmp1
    ldx m_none
    jne @bare
    sec
    sbc #8
    sta spr_y
    lda tmp0
    sec
    sbc #8
    sta spr_x
    A8
    lda m_stage
    cmp #2
    bne @fl
    jsr d_count
@fl:
    lda m_stage
    asl a
    TAXB
    ldy a:mal_tile,x
    cpx #4                      ; (and for as long as it's PERFECT, it shines)
    bne @mt
    ldx m_t
    cpx #T_PERF
    bcc @mt
    cpx #T_PERFE
    bcs @mt
    ldy #T_MALP
@mt:
    sty spr_tile
    lda #AT_PROP
    sta spr_attr
    lda #1
    sta spr_size
    jsl oam_put
    lda m_stage
    cmp #4
    bne @nb
    A16
    lda spr_y
    sec
    sbc #8
    sta spr_y
    ldx #T_BURN0
    stx spr_tile
    A8
    lda frame                   ; (one flame, both ways round)
    and #$04
    beq @b
    lda #(AT_PROP|$40)
    sta spr_attr
@b:
    jsl oam_put
@nb:
    A16
@bare:
    .a16
    ; the stick: eights of line from the hand, all on one of 17 slopes, so it never kinks
    ldx #AT_PROP
    lda tmp0
    sec
    sbc h_x
    bpl @ax
    eor #$FFFF
    inc a
    ldx #AT_PROP|$40
@ax:
    sta tmp4                    ; across
    lda tmp1
    sec
    sbc h_y
    bpl @ay
    eor #$FFFF
    inc a
    sta tmp5
    txa
    ora #$0080
    tax
    lda tmp5
@ay:
    sta tmp5                    ; down
    stx tmp6
    cmp tmp4
    bcc @flat
    jsr slope
    lda tmp4                    ; steep: eight down, that many across
    sta tmp2
    lda #$0010
    sec
    sbc tmp4
    tay
    lda #$0008
    sta tmp3
    bra @got
@flat:
    lda tmp4                    ; eight across, that many down
    ldx tmp5
    sta tmp5
    stx tmp4
    jsr slope
    lda tmp4
    sta tmp3
    tay
    bne @fv
    lda tmp6                    ; (dead flat has no up)
    and #$FF7F
    sta tmp6
@fv:
    lda #$0008
    sta tmp2
@got:
    tya
    asl a
    tay
    lda a:stk_tile,y
    sta spr_tile
    lda h_x
    sta spr_x
    lda h_y
    sta spr_y
    lda tmp6
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a
    bpl @vd                     ; up
    lda #$0000
    sec
    sbc tmp3
    sta tmp3
    lda spr_y
    sec
    sbc #8
    sta spr_y
@vd:
    lda tmp6
    and #$0040
    beq @hd
    lda #$0000
    sec
    sbc tmp2
    sta tmp2
    lda spr_x
    sec
    sbc #8
    sta spr_x
@hd:
    lda tmp5                    ; how many
    clc
    adc #2
    lsr a
    lsr a
    lsr a
    beq @none
    cmp #7
    bcc @cnt
    lda #6
@cnt:
    tay
    A8
    lda tmp6
    sta spr_attr
    stz spr_size
@seg:
    phy
    jsl oam_put
    ply
    A16
    lda spr_x
    clc
    adc tmp2
    sta spr_x
    lda spr_y
    clc
    adc tmp3
    sta spr_y
    A8
    dey
    bne @seg
    rts
@none:
    A8
    rts

smore_up: .word 65, 61, 59
; golden, and getting there: four sparkles close in on it, as steady as a clock, to touch it on
; the ding; they sit there, big, for as long as PERFECT lasts, and go (oam_put needs tmp7)
d_count:
    ldx m_t
    cpx #T_PERFE
    bcc :+
    rts
:
    ldy #T_TWK0
    lda #$00
    cpx #T_PERF
    bcs @at
    ldy #T_TWK1
    lda #T_PERF
    sec
    sbc m_t
    cmp #T_TICK
    bcs @far
    ldy #T_TWK0
@far:
    sta tmp5                    ; (three pixels to four units)
    lsr a
    lsr a
    eor #$FF
    sec
    adc tmp5
@at:
    sty spr_tile
    clc
    adc #10
    sta tmp5                    ; how far out
    stz tmp5+1
    lda #AT_PROP
    sta spr_attr
    stz spr_size
    A16
    lda spr_x
    sta tmp6
    lda spr_y
    sta tmp4
    ldx #$0000
@s:
    lda a:count_x,x
    beq @sx
    lda tmp5
    ldy a:count_x,x
    bpl @sx
    eor #$FFFF
    inc a
@sx:
    clc
    adc tmp6
    clc
    adc #4
    sta spr_x
    lda a:count_y,x
    beq @sy
    lda tmp5
    ldy a:count_y,x
    bpl @sy
    eor #$FFFF
    inc a
@sy:
    clc
    adc tmp4
    clc
    adc #5
    sta spr_y
    A8
    phx
    jsl oam_put
    plx
    A16
    inx
    inx
    cpx #8
    bne @s
    lda tmp6
    sta spr_x
    lda tmp4
    sta spr_y
    A8
    rts
count_x: .word 1, $FFFF, 0, 0
count_y: .word 0, 0, 1, $FFFF

; tmp4 = the short side, tmp5 = the long: tmp4 = short * 8 / long, rounded
slope:
    .a16
    lda tmp4
    asl a
    asl a
    asl a
    asl a
    sta tmp7
    stz tmp4
    lda tmp5
    beq @r
@k:
    cmp tmp7
    beq @c
    bcs @r
@c:
    clc
    adc tmp5
    adc tmp5
    inc tmp4
    bra @k
@r:
    rts
    .a8
mal_tile: .word T_MAL0, T_MAL1, T_MAL2, T_MAL3, T_MAL4, T_MAL4
stk_tile: .word T_STK0, T_STK1, T_STK2, T_STK3, T_STK4, T_STK5, T_STK6, T_STK7, T_STK8, T_STK9, T_STK10, T_STK11, T_STK12, T_STK13, T_STK14, T_STK15, T_STK16

; ---- breath, coughs, tears, sparks, the rabbit ----
d_breath:
    ldx pf_t
    beq @r
    ldx pf_x
    stx spr_x
    ldx pf_y
    stx spr_y
    ldx #T_PUFF0
    lda pf_t
    cmp #9
    bcs @f
    ldx #T_PUFF1
@f:
    stx spr_tile
    lda #AT_PROP
    sta spr_attr
    lda #1
    sta spr_size
    jsl oam_put
@r:
    rts

d_sparks:
    ldx #$0000
@p:
    ldy z_t,x
    jeq @n
    A16
    lda z_x,x
    jsr by64
    sec
    sbc #4
    sta spr_x
    lda z_y,x
    jsr by64
    sec
    sbc #4
    sta spr_y
    bmi @out                    ; they wink out below the words
    cmp #49
    bcs @in
@out:
    A8
    bra @n
@in:
    A8
    lda z_k,x
    bne @tear
    lda spr_y                   ; (still in the flames: it can't be seen, and the line's full)
    cmp #120
    bcs @n
    phy
    ldy #T_SPARK2
    lda $01,s
    cmp #16
    bcc @s
    ldy #T_SPARK1
    cmp #44
    bcc @s
    ldy #T_SPARK0
@s:
    sty spr_tile
    ply
    lda #AT_FIRE
    bra @put
@tear:
    ldy #T_TWK0
    cmp #2
    bne :+
    lda z_t,x
    cmp #12
    bcs @t
    ldy #T_TWK1
    bra @t
:
    ldy #T_TEAR
    lda z_vy+1,x
    bpl @t
    ldy #T_DROP
@t:
    sty spr_tile
    lda #AT_PROP
@put:
    sta spr_attr
    stz spr_size
    phx
    jsl oam_put
    plx
@n:
    inx
    inx
    cpx #(NS*2)
    jne @p
    rts
by64:
    .a16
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
    rts
    .a8

; ---- people and the fire, nearest first ----
; 0 you, 1-4 the friends, 5 the fire: an insertion sort on their feet
d_order:
    A16
    lda oam_idx                 ; from a multiple of four sprites
    clc
    adc #15
    and #$FFF0
    sta oam_idx
    lda p_y
    sta ord_y
    lda fr_y+FR_G
    sta ord_y+2
    lda fr_y+FR_C
    sta ord_y+4
    lda fr_y+FR_L
    sta ord_y+6
    lda fr_y+FR_K
    sta ord_y+8
    lda #PIT_Y
    sta ord_y+10
    ldx #$0000
@i:
    txa
    sta ord_i,x
    inx
    inx
    cpx #12
    bne @i
    ldx #$0002
@o:
    stx tmp7
    lda ord_i,x
    sta tmp0
    tay
    lda ord_y,y
    sta tmp1                    ; key
@in:
    ldy ord_i-2,x
    lda ord_y,y
    cmp tmp1
    bcs @set
    tya
    sta ord_i,x
    dex
    dex
    bne @in
@set:
    lda tmp0
    sta ord_i,x
    ldx tmp7
    inx
    inx
    cpx #12
    bne @o
    ldx #$0000
@d:
    phx
    lda ord_i,x
    cmp #10
    bne @who
    A8
    jsr d_fire
    A16
    lda oam_idx
    clc
    adc #15
    and #$FFF0
    sta oam_idx
    bra @n
@who:
    tax
    jsr d_who
@n:
    .a16
    plx
    inx
    inx
    cpx #12
    bne @d
    A8
    rts

; X = who * 2 (A16): you, or six 16x16 sprites from a friend's VRAM slot
d_who:
    .a16
    cpx #$0000
    jeq d_me
    phx
    txa                         ; slot tile = who * 32
    asl a
    asl a
    asl a
    asl a
    sta tmp6
    lda a:who_attr,x
    sta tmp3
    lda fr_x-2,x
    sta tmp0
    lda fr_y-2,x
    sta tmp1
    lda #$0000
    cpx #4
    bne @nc
    lda #$0040                  ; C sits on the right, facing in
@nc:
    cpx #8
    bne @f
    lda k_face
@f:
    xba
    ora tmp3
    ora tmp6
    sta tmp6
    ; three bands of two, straight into OAM (they start on a multiple of four sprites, so
    ; the size bits go in a byte at a time; two of the eight stay parked)
    ldy oam_idx
    cpy #(512-31)
    jcs @out
    lda tmp1
    sec
    sbc #48
    xba
    and #$FF00
    sta tmp5
    lda tmp0                    ; left column, right column
    sec
    sbc #16
    ora tmp5
    sta tmp4
    clc
    adc #16
    sta tmp5
    bit tmp6
    bvc @nofl
    ldx tmp4                    ; mirrored: they change places
    sta tmp4
    stx tmp5
@nofl:
    lda tmp6
    .repeat 6, I
    sta oam_buf+I*4+2,y
    .if I < 5
    inc a
    inc a
    .endif
    .endrepeat
    lda tmp4
    sta oam_buf,y
    clc
    adc #$1000
    sta oam_buf+8,y
    clc
    adc #$1000
    sta oam_buf+16,y
    lda tmp5
    sta oam_buf+4,y
    clc
    adc #$1000
    sta oam_buf+12,y
    clc
    adc #$1000
    sta oam_buf+20,y
    tya
    lsr a
    lsr a
    lsr a
    lsr a
    tax
    lda #$AAAA
    sta oam_hi,x
    tya
    clc
    adc #32
    sta oam_idx
@out:
    plx
    rts
    .a8
who_attr: .word 0, AT_G*256, AT_C*256, AT_L*256, AT_K*256

; You: whatever of an arm goes across your face, then your head, then the rest: as many 16x16s
; as there's something in (art_fire.py: me_data). It's the frame that's in VRAM that's drawn.
; tmp0 = your feet, y:x; tmp1 = blocks to go before the head, tmp2 = after; tmp6 = tile, attributes
d_me:
    .a16
    ldy oam_idx
    cpy #(512-47)
    bcc :+
    rts
:
    lda sl_have
    asl a
    tax
    lda p_y
    xba
    and #$FF00
    ora p_x
    sta tmp0
    lda a:me_num,x
    and #$00FF
    sta tmp1
    lda a:me_num+1,x
    and #$00FF
    sec
    sbc tmp1
    sta tmp2
    lda a:me_look_,x            ; its head
    sta tmp3
    asl a
    adc tmp3
    asl a
    sta tmp3
    lda p_face
    xba
    ora #(AT_ME*256)
    sta tmp6
    bit tmp6
    bvs @left
    lda a:me_pin,x
    clc
    adc tmp0
    sta tmp4
    txa
    asl a
    adc sl_have
    adc sl_have
    asl a                       ; x 12
    adc #.loword(me_xy)
    sta ptr1
    ldx tmp3
    lda f:$7F0000+ME_HEAD,x
    clc
    adc tmp4
    sta tmp4
    lda #$0010
    bra @go
@left:
    lda a:me_nip,x
    clc
    adc tmp0
    sta tmp4
    txa
    asl a
    adc sl_have
    adc sl_have
    asl a
    adc #.loword(me_yx)
    sta ptr1
    ldx tmp3
    lda f:$7F0000+ME_HEAD+2,x
    clc
    adc tmp4
    sta tmp4
    lda #$FFF0
@go:
    sta tmp5
    lda f:$7F0000+ME_HEAD+4,x   ; is it more than sixteen across?
    sta tmp7
    ldx tmp1
    beq @head
    jsr @blocks
@head:
    lda tmp4
    sta oam_buf,y
    clc
    adc #$1000
    sta oam_buf+4,y
    lda tmp6
    and #$FF00
    ora #((AT_HEAD ^ AT_ME)*256 + HEAD_TILE)
    sta oam_buf+2,y
    adc #4
    sta oam_buf+6,y
    ldx tmp7
    beq @thin
    sec
    sbc #2
    sta oam_buf+10,y
    adc #3
    sta oam_buf+14,y
    lda tmp4
    clc
    adc tmp5
    sta oam_buf+8,y
    clc
    adc #$1000
    sta oam_buf+12,y
    tya
    clc
    adc #8
    tay
@thin:
    tya
    clc
    adc #8
    tay
    ldx tmp2
    jsr @blocks
    lda oam_idx
    tay
    lsr a
    lsr a
    lsr a
    lsr a
    tax
    lda #$AAAA
    sta oam_hi,x
    A8
    sta oam_hi+2,x
    A16
    tya
    clc
    adc #48
    sta oam_idx
    rts
; X of them, from ptr1 on
@blocks:
    .a16
    lda (ptr1)
    clc
    adc tmp0
    sta oam_buf,y
    lda tmp6
    sta oam_buf+2,y
    inc tmp6
    inc tmp6
    inc ptr1
    inc ptr1
    iny
    iny
    iny
    iny
    dex
    bne @blocks
    rts
    .a8
HEAD_TILE = 448                 ; (0, 224) on the sheet: your head's four 16x16s

; the frame you're to be next goes up, if there's room before the smoke does
me_stream:
    ldx sl_want
    cpx sl_have
    beq @x
    ldx dmaq_len
    beq me_send
@x:
    rts
me_send:
    A16
    lda sl_want
    sta sl_have
    asl a
    tax
    lda a:me_src,x
    clc
    adc #ME_BODY
    sta ptr0
    lda a:me_num,x              ; blocks x 64: their top halves, and then the bottom ones
    and #$FF00
    lsr a
    lsr a
    sta tmp0
    lda a:me_look_,x
    pha
    ldx #VRAM_OBJTILES
    jsr @put
    ldx #VRAM_OBJTILES+$100
    jsr @put
    pla
    cmp me_look
    beq @r
    sta me_look
    xba                         ; x 384
    lsr a
    sta tmp1
    asl a
    adc tmp1
    adc #ME_HAIR
    sta ptr0
    lda #256
    sta tmp0
    ldx #VRAM_OBJTILES+HEAD_TILE*16
    jsr @put
    lda #128
    sta tmp0
    ldx #VRAM_OBJTILES+HEAD_TILE*16+$100
    jsr @put
@r:
    A8
    rts
; tmp0 bytes from ptr0 to VRAM X, and on to what follows
@put:
    .a16
    A8
    lda #$7F
    sta ptr0+2
    lda load_now
    bne @now
    lda #$80
    jsl dma_queue
    bra @n
@now:
    jsl vram_load
@n:
    A16
    lda ptr0
    clc
    adc tmp0
    sta ptr0
    rts
    .a8

d_fire:
    ; the hot coals leap in front of the logs only dead centre; anywhere else behind, or
    ; they'd cover one cut end, then the other, and the log would seem to turn round
    jsr hot_front
    bcs @fl
    jsr d_hot
@fl:
    lda f_low
    beq @big
    lda f_lvl
    cmp #6
    bcs @big
    cmp #4                      ; then a few last licks along the logs, then embers
    bcs @low
    cmp #2
    jcs last_licks
    rts
@low:
    cmp #5                      ; two low fires side by side, then the one
    beq @two
    lda #(PIT_X-16)
    jsr low_fire
    jmp @back
@two:
    lda #(PIT_X-25)
    jsr low_fire
    lda #(PIT_X-7)
    jsr low_fire
    jmp @back
@big:
    ; six frames, eight ticks each
    lda f_anim+1
    inc a
    cmp #6
    bcc @k
    lda #$00
@k:
    sta f_anim+1
    bne @k2
    lda f_anim
    inc a
    cmp #6
    bcc @k1
    lda #$00
@k1:
    sta f_anim
@k2:
    lda f_anim
    asl a
    TAXB
    A16
    lda a:flame_tile,x
    sta tmp6
    lda oam_idx                 ; (nine, from a multiple of four)
    clc
    adc #15
    and #$FFF0
    tay
    cpy #(512-47)
    jcs @fx
    .repeat 9, I
    .if I = 0
    lda tmp6
    .elseif I .mod 3 = 0
    clc
    adc #28
    .else
    inc a
    inc a
    .endif
    sta oam_buf+I*4+2,y
    .endrepeat
    .repeat 9, I
    lda #((PIT_Y-42+(I/3)*16)*256 + PIT_X-24+(I .mod 3)*16)
    sta oam_buf+I*4,y
    .endrepeat
    tya
    lsr a
    lsr a
    lsr a
    lsr a
    tax
    lda #$AAAA
    sta oam_hi,x
    A8
    sta oam_hi+2,x
    A16
    tya
    clc
    adc #48
    sta oam_idx
@fx:
    A8
@back:
    jsr hot_front
    bcc @x
    jsr d_hot
@x:
    rts

; a low fire with its left edge at A (each one in its own time)
low_fire:
    sta tmp4
    stz tmp4+1
    lsr a
    lsr a
    adc frame
    and #$08
    TAXB
    A16
    lda #PIT_Y-28
    sta tmp5
    ldy #$0002
@row:
    phy
    jsr @half
    lda tmp4
    clc
    adc #16
    sta tmp4
    jsr @half
    lda tmp4
    sec
    sbc #16
    sta tmp4
    lda tmp5
    clc
    adc #16
    sta tmp5
    ply
    dey
    bne @row
    A8
    rts
@half:
    .a16
    phx
    lda a:low_tile,x
    sta tmp6
    jsr p16
    plx
    inx
    inx
    rts
    .a8

last_licks:
    ldx #$0004
@l:
    phx
    A16
    lda f:lick_x,x
    and #$00FF
    sta spr_x
    lda f:lick_y,x
    and #$00FF
    sta spr_y
    ldx #T_LICK0
    lda $01,s                   ; (one of the five is always between breaths)
    adc frame
    and #$000C
    bne @a
    ldx #T_LICK1
@a:
    stx spr_tile
    A8
    lda frame
    and #$04
    asl a
    asl a
    asl a
    asl a
    ora #AT_FIRE
    sta spr_attr
    stz spr_size
    lda $01,s
    asl a
    asl a
    adc frame
    and #$1F
    cmp #$06
    bcc @n
    jsl oam_put
@n:
    plx
    dex
    bpl @l
    rts
lick_x: .byte PIT_X-15, PIT_X-7, PIT_X, PIT_X+6, PIT_X-3
lick_y: .byte PIT_Y-10, PIT_Y-13, PIT_Y-14, PIT_Y-11, PIT_Y-9

; carry clear = the hot coals are right at the front
hot_front:
    lda hot_ang+1
    sec
    sbc #$35
    cmp #$17
    rts
flame_tile: .word MS_FLAME0_BASE|(AT_FIRE*256), MS_FLAME1_BASE|(AT_FIRE*256), MS_FLAME2_BASE|(AT_FIRE*256)
            .word MS_FLAME3_BASE|(AT_FIRE*256), MS_FLAME4_BASE|(AT_FIRE*256), MS_FLAME5_BASE|(AT_FIRE*256)
low_tile:   .word T_LOW0_0|(AT_FIRE*256), T_LOW0_1|(AT_FIRE*256), T_LOW0_2|(AT_FIRE*256), T_LOW0_3|(AT_FIRE*256)
            .word T_LOW0_1|(AT_FIRE*256)|$4000, T_LOW0_0|(AT_FIRE*256)|$4000, T_LOW0_3|(AT_FIRE*256)|$4000, T_LOW0_2|(AT_FIRE*256)|$4000

; a lick of flame at the rim where the coals are hottest
d_hot:
    lda f_low
    bne @x
    lda hot_ang+1
    TAXB
    A16
    lda a:geo_hx,x
    and #$00FF
    sta tmp4
    lda a:geo_hy,x
    and #$00FF
    sta tmp5
    ; it dies down, moves, and grows again
    lda hot_t
    cmp #6
    bcc @s1
    cmp #12
    bcc @s0
    cmp #594
    bcs @s1
    cmp #588
    bcs @s0
    ldx #T_HOT0_0|(AT_FIRE*256)
    lda frame
    and #$0008
    beq @a
    ldx #T_HOT1_0|(AT_FIRE*256)
@a:
    txa
    sta tmp6
    jsr p16
    lda tmp4
    clc
    adc #16
    sta tmp4
    lda tmp6
    clc
    adc #(T_HOT0_1-T_HOT0_0)    ; (the palette bits ride along)
    sta tmp6
    jsr p16
    A8
@x:
    rts
@s0:
    ldx #T_LICK0
    bra @lk
@s1:
    ldx #T_LICK1
@lk:
    .a16
    stx spr_tile
    lda tmp4
    clc
    adc #5
    sta spr_x
    lda tmp5
    clc
    adc #5
    sta spr_y
    A8
    lda frame
    and #$04
    asl a
    asl a
    asl a
    asl a
    ora #AT_FIRE
    sta spr_attr
    stz spr_size
    ldy #$0003
@l3:
    phy
    jsl oam_put
    ply
    A16
    lda spr_x
    clc
    adc #7
    sta spr_x
    A8
    lda spr_attr
    eor #$40
    sta spr_attr
    dey
    bne @l3
    rts

; ---- on the ground: the rabbit, what you dropped, shadows ----
d_floor:
    ldx rab_t
    beq @nr
    A16
    lda rab_x
    sec
    sbc #8
    sta spr_x
    lda rab_t                   ; hop
    and #$000F
    tax
    lda a:hop_y,x
    and #$00FF
    sta tmp0
    lda #129
    sec
    sbc tmp0
    sta spr_y
    ldy #T_RAB0
    lda tmp0
    cmp #5
    bcc @rf
    ldy #T_RAB1
@rf:
    sty spr_tile
    lda s_goal
    clc
    adc #$4000
    A8
    bmi @left
    lda #AT_PROP
    bra @ra
@left:
    lda #AT_PROP|$40
@ra:
    sta spr_attr
    lda #1
    sta spr_size
    jsl oam_put
@nr:
    ldx spl_t
    beq @ns
    A16
    lda spl_x
    sec
    sbc #8
    sta spr_x
    lda spl_y
    sec
    sbc #13
    sta spr_y
    A8
    SPR T_SPLAT, AT_PROP, 1
@ns:
    ; shadows: you and K (the others' are in the picture)
    A16
    stz tmp7
    lda p_x
    ldx p_y
    jsr shadow
    ; K's right beside you: only the end of theirs that sticks out from under yours
    lda fr_y+FR_K
    sec
    sbc p_y
    clc
    adc #3
    cmp #7
    bcs @both
    lda fr_x+FR_K
    sec
    sbc p_x
    clc
    adc #12
    cmp #25
    bcs @both
    ldy #$0001                  ; 1 = the far end, 2 = the near one
    cmp #12
    bcs @out
    iny                         ; (K's to the left of you)
@out:
    lda p_x
    cmp #PIT_X
    bcs @side
    tya
    eor #$0003
    tay
@side:
    sty tmp7
@both:
    lda fr_x+FR_K
    ldx fr_y+FR_K
    jsr shadow
    A8
    rts
; thrown away from the fire: to the right on its right side, else mirrored
shadow:
    .a16
    pha
    txa
    sec
    sbc #5
    sta tmp5
    pla
    cmp #PIT_X
    bcc @left
    sec
    sbc #9
    sta tmp4
    lda #T_SHADE0|(AT_G*256)
    sta tmp6
    ldy tmp7
    cpy #$0001
    beq :+
    jsr p16
:
    lda tmp4
    clc
    adc #16
    sta tmp4
    lda #T_SHADE1|(AT_G*256)
    sta tmp6
    ldy tmp7
    cpy #$0002
    beq @x
    jmp p16
@left:
    sec
    sbc #7
    sta tmp4
    lda #T_SHADE0|(AT_G*256)|$4000
    sta tmp6
    ldy tmp7
    cpy #$0001
    beq :+
    jsr p16
:
    ldy tmp7
    cpy #$0002
    beq @x
    lda tmp4
    sec
    sbc #16
    bmi @x
    sta tmp4
    lda #T_SHADE1|(AT_G*256)|$4000
    sta tmp6
    jmp p16
@x:
    rts
    .a8
hop_y: .byte 0, 2, 4, 6, 7, 8, 9, 9, 9, 8, 7, 6, 4, 2, 0, 0

; ------------------------------------------------------------------
; people into their VRAM slots: one a frame, you first, and not on the frame the smoke's
; map goes up
slots_stream:
    ldx dmaq_len                ; (the smoke's on its way up: people wait)
    bne @x
    ldx #$0002                  ; (you've been: me_stream)
@f:
    A16
    lda sl_want,x
    cmp sl_have,x
    A8
    bne slot_queue
    inx
    inx
    cpx #10
    bne @f
@x:
    rts

; X = slot * 2: queue its frame (two strips of 12 tiles)
slot_queue:
    jsr slot_src
    phx
    lda #$80
    jsl dma_queue
    A16
    lda ptr0
    clc
    adc #384
    sta ptr0
    A8
    plx
    A16
    txa
    clc
    adc #$0100
    tax
    A8
    lda #$80
    jsl dma_queue
    rts

; the same during forced blank
slot_now:
    jsr slot_src
    phx
    jsl vram_load
    A16
    lda ptr0
    clc
    adc #384
    sta ptr0
    A8
    plx
    A16
    txa
    clc
    adc #$0100
    tax
    A8
    jsl vram_load
    rts

; X = slot * 2 -> ptr0 = its frame in $7F, tmp0 = 384, X = VRAM address
slot_src:
    A16
    lda sl_want,x
    sta sl_have,x
    sta tmp1
    asl a
    adc tmp1                    ; x 768
    xba
    and #$FF00
    clc
    adc #FRAMES
    sta ptr0
    txa                         ; slot * 2 * 256
    xba
    clc
    adc #VRAM_OBJTILES
    tax
    lda #384
    sta tmp0
    A8
    lda #$7F
    sta ptr0+2
    rts

; ------------------------------------------------------------------
; HUD, rows 1-2:  TIME 65                 SCORE 1234 / COUGH [meter] hearts    RABBITS 3
f_hud_all:
    PRINT 1, 1, TP_WHITE, hud_time
    PRINT 21, 1, TP_WHITE, hud_score
    PRINT 1, 2, TP_WHITE, hud_cough
    lda #1
    sta hud_d
    ldx #$FFFF
    stx hud_c
    stx hud_s
    jsr f_hud
    lda #1                      ; the whole map this once
    sta txt_dirty
    rts

f_hud:
    stz hud_r
    ldx rab_hi                  ; RABBITS flashes when it's news
    beq @nr
    dex
    stx rab_hi
    txa
    and #$07
    bne @nr
    lda #1
    sta hud_d
@nr:
    ; the meter, in half-pixels of a cell: only when it moves
    lda p_cough+1
    lsr a
    lsr a
    lsr a                       ; 0-31
    cmp hud_c
    beq @t
    sta hud_c
    jsr hud_meter
@t:
    ; seconds
    A16
    lda g_time
    clc
    adc #59
    sta tmp0
    A8
    lda #60
    jsl div16
    lda tmp0
    cmp hud_s
    beq @d
    sta hud_s
    inc hud_r
    ldx tmp0
    stx tmp1
    ldx #(1*32+6)
    ldy #2
    lda #($20|(TP_WHITE<<2))
    ldx tmp0
    cpx #11
    ldx #(1*32+6)
    lda #($20|(TP_WHITE<<2))
    bcs @tc
    pha
    phx
    SFX SFX_TICK
    plx
    pla
    lda #($20|(TP_RED<<2))
@tc:
    jsl txt_num
@d:
    lda hud_d
    beq @push
    stz hud_d
    inc hud_r
    jsr hud_marks
@push:
    lda hud_r
    beq @x
    ldx #(1*32)
    ldy #128
    jmp row_push
@x:
    rts

hud_meter:
    inc hud_r
    ; eight cells, four steps each
    ldx #$0000
    sta tmp0
@c:
    lda tmp0
    cmp #4
    bcc @part
    lda #4
@part:
    pha
    clc
    adc #TXT_METER
    sta txt_map+128+14,x
    ldy #($20|(TP_GREEN<<2))
    lda hud_c
    cmp #14
    bcc @p
    ldy #($20|(TP_ORANGE<<2))
    cmp #23
    bcc @p
    ldy #($20|(TP_RED<<2))
@p:
    tya
    sta txt_map+128+15,x
    pla
    sta tmp1
    lda tmp0
    sec
    sbc tmp1
    sta tmp0
    inx
    inx
    cpx #16
    bne @c
    rts

hud_marks:
    ; hearts
    ldx #$0000
    ldy #$0001
@h:
    lda #TXT_HEART
    sta txt_map+128+32,x
    lda #($20|(TP_RED<<2))
    cpy p_hearts
    beq @hs
    bcc @hs
    lda #($20|(TP_GREY<<2))
@hs:
    sta txt_map+128+33,x
    inx
    inx
    iny
    cpy #HEARTS+1
    bne @h
    ; rabbits, once you've been told what they're for
    lda hud_rk
    beq @norab
    lda rab_hi
    and #$08
    beq @rw
    PRINT 22, 2, TP_YELLOW, hud_rab
    bra @rn
@rw:
    PRINT 22, 2, TP_WHITE, hud_rab
@rn:
    ldx p_shouts
    stx tmp1
    ldx #(2*32+30)
    ldy #1
    lda #($20|(TP_YELLOW<<2))
    jsl txt_num
@norab:
    ; score so far
    A16
    lda g_base
    clc
    adc st_sty
    adc st_sty+2
    adc st_sty+4
    adc st_sty+6
    adc st_sty+8
    sec
    sbc g_pen
    bcs @ok
    lda #$0000
@ok:
    sta tmp1
    A8
    ldx #(1*32+26)
    ldy #5
    lda #($20|(TP_YELLOW<<2))
    jsl txt_num
    rts

hud_cough: .byte "COUGH", 0
hud_time:  .byte "TIME", 0
hud_rab:   .byte "RABBITS", 0
hud_score: .byte "SCORE", 0
