; POLAR DIVE: putting it on the screen. Own sprite writer (16x16 blocks and
; 8x8 bits straight into oam_buf) because there are a hundred of them.

frame_draw:
    jsr camera
    jsr chill_step
    A16
    stz oam_idx
    A8
    jsr actors_load
    jsr cards_pose
    jsr draw_cards
    jsr draw_prompts
    jsr draw_gauge
    jsr draw_lesson
    jsr draw_hint
    jsr draw_face
    jsr draw_flung
    ldx st                      ; drops go in front of him, but not of a face with its chin in the water
    cpx #ST_GASP
    bcc @front
    cpx #ST_OUT
    bcs @front
    jsr draw_splash
    jsr draw_hero
    jsr draw_parts
    bra @rise
@front:
    jsr draw_parts
    jsr draw_splash
    jsr draw_hero
@rise:
    jsr draw_rise
    jsr draw_judges
    jsr draw_ring
    jsr draw_raft
    jsr draw_far
    jsr spr_end
    jsr glints
    jmp tables

; the light on the water opens, breaks and closes: six colours in each water's
; palette, one step on every 8 frames (near) and 12 (far)
glints:
    lda frame
    and #7
    bne @x
    A16
    inc glintn
    lda glintn
    cmp #6
    bcc @n
    stz glintn
    lda #0
@n:
    ldx #.loword(glint_near)
    ldy #(32+7)*2
    jsr @six
    lda frame                   ; the far water dawdles
    and #8
    bne @y
    inc glintf
    lda glintf
    cmp #6
    bcc @f
    stz glintf
    lda #0
@f:
    ldx #.loword(glint_far)
    ldy #(48+9)*2
    jsr @six
@y:
    A8
    lda #1
    sta pal_dirty
@x:
    rts
.a16
@six:                           ; A = step 0-5, X = its colours, Y = where to
    stx tmp0
    eor #$FFFF                  ; start 6 - A along
    clc
    adc #7
    asl a
    clc
    adc tmp0
    tax
    lda #6
    sta tmp0
@l:
    lda a:0,x
    sta pal_buf,y
    inx
    inx
    iny
    iny
    dec tmp0
    bne @l
    rts
.a8

; ------------------------------------------------------------------ camera
; follow a good dive into the sky; shake; sway
camera:
    A16
    lda #0
    ldx st
    cpx #ST_AIR
    bne @t
    lda hy
    jsr asr6
    eor #$FFFF
    sec
    adc #98
    bpl @c1
    lda #0
@c1:
    cmp #92
    bcc @t
    lda #92
@t:
    sec
    sbc cam
    beq @ok
    bmi @dn
    clc
    adc #3
    lsr a
    lsr a
    bra @mv
@dn:
    cmp #$8000                  ; arithmetic /4, always at least 1
    ror a
    cmp #$8000
    ror a
@mv:
    clc
    adc cam
    sta cam
@ok:
    stz shx
    stz shy
    lda shake
    beq @ns
    ; up to 4 px, dying away
    ldx #1
    cmp #10
    bcc @a
    inx
    cmp #20
    bcc @a
    inx
    inx
@a:
    stx tmp0
    lda frame
    and #2
    beq @sy
    lda tmp0
    eor #$FFFF
    inc a
    sta tmp0
@sy:
    lda tmp0
    sta shy                     ; (up and down only: there's no more pond to the right)
@ns:
    lda #SKY_UP
    sec
    sbc cam
    sec
    sbc shy
    bpl @b2
    lda #0
@b2:
    sta bg2y
    lda cam
    clc
    adc shy
    eor #$FFFF
    inc a
    sta bg1y
    lda shx
    sta bg2x
    clc
    adc #WX
    sta wxs
    ; sprites: screen = world + cam + shake
    lda shy
    clc
    adc cam
    sta shy
    A8
    rts

.a16
asr6:
    .repeat 6
    cmp #$8000
    ror a
    .endrepeat
    rts
.a8

; HDMA table for the near water's sideways ripple: still down to its edge,
; then a new offset every 2 lines. Double buffered.
tables:
    A16
    lda tabsel
    eor #160
    sta tabsel
    ; near water, on BG1
    lda tabsel
    clc
    adc #.loword(tab1)
    tax
    lda #WATER_Y-4
    clc
    adc shy
    ldy shx
    jsr @still
    lda frame
    lsr a
    lsr a
    and #$003F
    tay
    lda tmp1
@near:
    cmp #224
    bcs @e1
    sta tmp1
    A8
    lda #2
    sta a:0,x
    A16
    lda tmp1
    sec
    sbc shy
    cmp #SWAP_Y                 ; (it laps the blanket gently: the edge there can't follow it far)
    lda rip_near,y
    bcc @rn
    lda rip_calm,y
@rn:
    and #$00FF
    clc
    adc shx
    sta a:1,x
    inx
    inx
    inx
    iny
    iny
    lda tmp1
    clc
    adc #2
    bra @near
@e1:
    A8
    stz a:0,x
    A16
    lda tabsel
    clc
    adc #.loword(tab1)
    tax
    stx $4352
    ; and the line his colours change at: the body's just above the water, the head's
    ; just under it (a chin held up out of it is dry)
    ldx #0
    lda tabsel
    beq @t0
    ldx #TAB2_LEN
@t0:
    txa
    clc
    adc #.loword(HX_T2)
    sta $4362
    adc #TAB2_LEN*2
    sta $4332
    lda #WATER_Y+1
    clc
    adc shy
    pha
    jsr @lines
    A8
    sta f:HX_T2+WET_AT,x
    adc #0
    sta f:HX_T2+WET_AT+5,x
    A16
    pla
    clc
    adc #WET_N-1
    jsr @lines
    A8
    sta f:HX_T2+TAB2_LEN*2+WET_AT,x
    adc #0
    sta f:HX_T2+TAB2_LEN*2+WET_AT+5,x
    ; the blanket's palette: put back what it borrowed (15 lines), wait, and borrow it
    A16
    ldx #.loword(swapt)
    lda tabsel
    beq @w0
    ldx #.loword(swapt)+16
@w0:
    stx $4372
    lda #.loword(dv_swap)
    sta a:1,x
    lda #.loword(dv_swap)+14*4  ; (the wait writes the last of them again)
    sta a:4,x
    sta a:7,x
    lda #.loword(dv_swap)+15*4
    sta a:10,x
    lda #SWAP_Y-15-15
    clc
    adc shy
    cmp #224-15
    bcc @w1
    lda #224-15
@w1:
    lsr a
    A8
    sta a:3,x
    adc #0
    sta a:6,x
    lda #$80 + 15
    sta a:0,x
    sta a:9,x
    stz a:12,x
    rts
.a16
@lines:                         ; A = the line it's done by -> A, carry: half the wait
    cmp #224
    bcc @t1
    lda #224
@t1:
    sec
    sbc #WET_N
    lsr a
    rts
; A = lines to hold offset Y for. -> X past them, tmp1 = lines used
@still:
    cmp #224
    bcc @s0
    lda #224
@s0:
    sta tmp1
    sta tmp0
    sty tmp2
@s1:
    lda tmp0
    cmp #101
    bcc @s2
    lda #100
@s2:
    pha
    A8
    sta a:0,x
    A16
    lda tmp2
    sta a:1,x
    inx
    inx
    inx
    lda tmp0
    sec
    sbc 1,s
    sta tmp0
    ply
    lda tmp0
    bne @s1
    rts
.a8
; sines, 64 to a turn and then some, biased to stay positive
rip_calm:
    .repeat 64+64, i
    .byte 3 + ((i .mod 64) > 6 .and (i .mod 64) < 26) - ((i .mod 64) > 38 .and (i .mod 64) < 58)
    .endrepeat
rip_near:
    .repeat 64+64, i
    .byte 3 + ((i .mod 64) > 4 .and (i .mod 64) < 28) + ((i .mod 64) > 9 .and (i .mod 64) < 23) - ((i .mod 64) > 36 .and (i .mod 64) < 60) - ((i .mod 64) > 41 .and (i .mod 64) < 55)
    .endrepeat

; ------------------------------------------------------------------ sprites
; A16: A = tile and attributes, tmp0 = x, tmp1 = y (top left, signed).
; put16 a 16x16, put8 an 8x8. Keep Y
.a16
put16:
    ldx #2
    bra put_
put8:
    ldx #0
put_:
    stx tmp6
    ldx oam_idx
    cpx #512
    bcs @x
    sta oam_buf+2,x
    lda tmp0
    clc
    adc #15
    cmp #271
    bcs @x
    lda tmp1
    clc
    adc #15
    cmp #239
    bcs @x
    A8
    lda tmp0
    sta oam_buf,x
    lda tmp1
    sta oam_buf+1,x
    lda tmp0+1
    and #1
    ora tmp6
    pha
    A16
    txa
    lsr a
    lsr a
    tax
    A8
    pla
    sta hib,x
    A16
    lda oam_idx
    clc
    adc #4
    sta oam_idx
@x:
    rts

; A16: X = frame number, tmp0/tmp1 = its origin on screen, tmp2 = first tile
; and attributes of the slot, tmp3 = flips (HF, VF)
draw_blocks:
    lda fr_n,x
    and #$00FF
    sta tmp7
    txa
    asl a
    tax
    ldy fr_pc,x
    stz tmp5
; ...or just tmp7 of them: Y = their places, tmp5 = twice the number of the first
blocks_:
@l:
    lda a:0,y
    bit tmp3
    bvc @nh
    eor #$FFFF                  ; -dx - 16
    sec
    sbc #15
@nh:
    clc
    adc tmp0
    sta tmp4
    clc
    adc #15
    cmp #271
    bcs @skip
    lda a:2,y
    bit tmp3
    bpl @nv
    eor #$FFFF
    sec
    sbc #15
@nv:
    clc
    adc tmp1
    sta tmp6
    clc
    adc #15
    cmp #239
    bcs @skip
    ldx oam_idx
    cpx #512
    bcs @done
    A8
    lda tmp4
    sta oam_buf,x
    lda tmp6
    sta oam_buf+1,x
    A16
    phx
    ldx tmp5
    lda blk_tile,x
    clc
    adc tmp2
    eor tmp3
    plx
    sta oam_buf+2,x
    txa
    lsr a
    lsr a
    tax
    A8
    lda tmp4+1
    and #1
    ora #2
    sta hib,x
    A16
    lda oam_idx
    clc
    adc #4
    sta oam_idx
@skip:
    iny
    iny
    iny
    iny
    inc tmp5
    inc tmp5
    dec tmp7
    jne @l
@done:
    rts
.a8
blk_tile: .word 0, 2, 4, 6, 8, 10, 12, 14, 32, 34, 36, 38, 40, 42, 44, 46

; park what last frame used and this one doesn't; pack the high bits
spr_end:
    ldx oam_idx
    lda #$F0
@p:
    cpx oamprev
    bcs @pk
    sta oam_buf+1,x
    inx
    inx
    inx
    inx
    bra @p
@pk:
    ldx oam_idx
    stx oamprev
    ldx #0
    ldy #0
@h:
    lda hib+3,x
    asl a
    asl a
    ora hib+2,x
    asl a
    asl a
    ora hib+1,x
    asl a
    asl a
    ora hib,x
    sta oam_hi,y
    inx
    inx
    inx
    inx
    iny
    cpx #128
    bne @h
    rts

; ------------------------------------------------------------------ actors
; send changed frames to VRAM, first come first served, ~2.6 KB a frame.
; An actor is always drawn as the frame its slot really holds.
ac_tile: .word 0, 64, 128, 192, 224, 256

actors_load:
    A16
    lda #2700
    sta budget
    lda heroa
    sta heros
    ldy #0
    lda juryq                   ; the blanket: who's under it?
    beq @a
    jsr send_jury
    lda #1200                   ; (which leaves room for the dog, or both their heads)
    sta budget
    ldy #AC_FX
@a:
    lda acw,y
    cmp acs,y
    beq @n
    tax
    cpx #FR_ICE                 ; into the ice: the head that goes in it has to be there first
    bne @go
    lda acs+AC_FX
    cmp #FR_ICEHD
    bne @n
@go:
    lda fr_n,x
    and #$00FF
    xba
    lsr a                       ; x 128
    cmp budget
    bcs @n
    sta tmp0
    lda tmp0
    eor #$FFFF
    sec
    adc budget
    sta budget
    txa
    sta acs,y
    phy
    jsr @send
    ply
    cpy #AC_HERO
    bne @n
    jsr send_head
@n:
    iny
    iny
    cpy #12
    bne @a
    A8
    rts
.a16
@send:                          ; X = frame, Y = actor
    cpy #AC_RAFT
    bne @tiles
    cpx #FR_HAUL0               ; (the friend, up and pulling, has the raft's place)
    bcs @tiles
    ; in or out of the picture goes the level one, on the same vblank
    ldx #.loword(dv_raft)
    lda acs+AC_RAFT
    cmp #FR_RAFT0
    beq @map
    ldx #.loword(dv_raft) + RAFT_LEN
@map:
    phx
    stx ptr0
    lda #RAFT_LEN
    sta tmp0
    ldx #VRAM_BG2MAP + RAFT_ROW * 32
    A8
    lda #^dv_raft
    sta ptr0+2
    lda #$80
    jsl dma_queue
    A16
    pla
    cmp #.loword(dv_raft)
    bne @tilt
    rts
@tilt:
    ldx acs+AC_RAFT
    ldy #AC_RAFT
@tiles:
    lda ac_tile,y
    asl a
    asl a
    asl a
    asl a
    clc
    adc #VRAM_OBJTILES
    sta tmp1                    ; where
    lda fr_n,x
    and #$00FF
    sta tmp2                    ; blocks to go
    A8
    lda fr_bank,x
    sta ptr0+2
    A16
    txa
    asl a
    tax
    lda fr_src,x
    sta ptr0
@strip:
    lda tmp2
    cmp #9
    bcc @s8
    lda #8
@s8:
    xba
    lsr a
    lsr a
    sta tmp0                    ; x 64: the blocks' top halves, then the bottoms
    jsr @q
    lda tmp1
    clc
    adc #256
    sta tmp1
    jsr @q
    lda tmp1
    clc
    adc #256
    sta tmp1
    lda tmp2
    sec
    sbc #8
    sta tmp2
    beq @sx
    bpl @strip
@sx:
    rts
@q:
    ldx tmp1
    A8
    lda #$80
    jsl dma_queue
    A16
    lda ptr0
    clc
    adc tmp0
    sta ptr0
    rts
.a8

; the diver's body has a new frame: his head goes with it, if that's a new one too
.a16
send_head:
    ldx acs+AC_HERO
    cpx #FR_ICE
    bne @h
    lda #$FFFF                  ; (a block of ice needs all the room there is)
    sta hdcur
    lda #0
    jmp head_at
@h:
    lda hd_k,x
    and #$003F
    cmp hdcur
    beq @x
    sta hdcur
    jsr head_at
    lda hdn
    xba
    lsr a
    lsr a
    sta tmp0
    asl a
    eor #$FFFF
    sec
    adc budget
    sta budget
    A8
    lda #^HX
    sta ptr0+2
    ldx #VRAM_OBJTILES + HEAD_AT*16
    lda #$80
    jsl dma_queue
    A16
    lda ptr0
    clc
    adc tmp0
    sta ptr0
    A8
    ldx #VRAM_OBJTILES + (HEAD_AT+16)*16
    lda #$80
    jsl dma_queue
    A16
@x:
    rts
; A = a pose of the head -> ptr0 (low) = its blocks, hdn, hdpc. Keeps Y
head_at:
    phy
    sta tmp0
    tax
    lda f:HX_N,x
    and #$00FF
    sta hdn
    txa
    asl a
    tax
    lda f:HX_SRC,x
    sta ptr0
    txa                         ; ten bytes each
    asl a
    asl a
    adc tmp0
    adc tmp0
    tax
    ldy #0
@p:
    lda f:HX_PC,x
    and #$00FF
    cmp #$0080
    bcc @w
    ora #$FF00
@w:
    sta hdpc,y
    inx
    iny
    iny
    cpy #20
    bne @p
    ply
    rts
.a8

; juryq 1: the blanket with the friend and the dog gone from it; 2: everybody home.
; Its tiles are the backdrop's 1-55, nobody else's
.a16
send_jury:
    phy
    lda juryq
    dec a
    beq @gone
    stz pull
    lda #$FFFF                  ; (the dog on the rope lay over both their places)
    sta acs+AC_DOG
    ldx #.loword(dv_j0)
    ldy #.loword(dv_jm)
    lda #^dv_j0
    bra @go
@gone:
    lda #1
    sta pull
    ldx #.loword(dv_j1)
    ldy #.loword(dv_jm) + JURY_ROWS*JURY_COLS*2
    lda #^dv_j1
@go:
    phy
    stx ptr0
    A8
    sta ptr0+2
    ldx #55*32
    stx tmp0
    ldx #VRAM_BGTILES + 16
    lda #$80
    jsl dma_queue
    lda #^dv_jm
    sta ptr0+2
    plx
    stx ptr0
    ldx #JURY_COLS*2
    stx tmp0
    ldx #VRAM_BG2MAP + JURY_ROW*32 + JURY_COL
    ldy #JURY_ROWS
@r:
    lda #$80
    jsl dma_queue
    A16
    txa
    clc
    adc #32
    tax
    lda ptr0
    clc
    adc #JURY_COLS*2
    sta ptr0
    A8
    dey
    bne @r
    A16
    stz juryq
    ply
    rts
.a8

; ------------------------------------------------------------------ the cast
; world hx/hy (10.6) -> tmp0/tmp1 on screen
.a16
hero_xy:
    lda hx
    jsr asr6
    sec
    sbc wxs
    sta tmp0
    lda hy
    jsr asr6
    clc
    adc shy
    sta tmp1
    rts
.a8

draw_hero:
    lda heroq
    bne @go
    rts
@go:
    ldx beer
    cpx #1
    bne @nb
    jsr draw_beer
@nb:
    A16
    jsr hero_xy
    lda st
    cmp #ST_SPLASH
    bcs @grd
    cmp #ST_AIR
    beq @air
    lda face
    bra @f
@air:
@grd:
    lda heros
@f:
    sta tmp3
    ldx acs+AC_HERO
    cpx #FR_ICE
    jeq @ice
    lda #AT_HERO
    sta tmp2
    lda hd_nf,x                 ; an arm in front of the face
    and #$00FF
    sta tmp7
    txa
    asl a
    tax
    ldy fr_pc,x
    stz tmp5
    lda tmp7
    beq @head
    jsr blocks_
@head:
    phy
    pei (tmp5)
    pei (tmp0)
    pei (tmp1)
    pei (tmp3)
    ldx acs+AC_HERO             ; the head, on the neck
    lda hd_x,x
    jsr @sx
    bit tmp3
    bvc @x0
    eor #$FFFF
    inc a
@x0:
    clc
    adc tmp0
    sta tmp0
    lda hd_y,x
    jsr @sx
    bit tmp3
    bpl @y0
    eor #$FFFF
    inc a
@y0:
    clc
    adc tmp1
    sta tmp1
    lda hd_k-1,x                ; (its own flips are on top of his)
    and #$C000
    eor tmp3
    sta tmp3
    lda #AT_HEAD
    ldx #22                     ; (blocks 11 to 15 of the diver's place)
    jsr draw_head
    pla
    sta tmp3
    pla
    sta tmp1
    pla
    sta tmp0
    pla
    sta tmp5
    ply
    ldx acs+AC_HERO             ; and the rest of him
    lda #AT_HERO
    sta tmp2
    lda hd_nf,x
    and #$00FF
    sta tmp7
    lda fr_n,x
    and #$00FF
    sec
    sbc tmp7
    sta tmp7
    jsr blocks_
    A8
    rts
.a16
@sx:                            ; a byte -> A16, signed
    and #$00FF
    cmp #$0080
    bcc @s
    ora #$FF00
@s:
    rts
; under glass: the light on it, their head, and the block of ice
@ice:
    lda #128 + AT_ICE - $1000
    sta tmp2
    lda #N_GLARE
    sta tmp7
    lda #10                     ; (after the head's five)
    sta tmp5
    ldy #.loword(pc_glare)
    jsr blocks_
    pei (tmp0)
    pei (tmp1)
    lda tmp0
    clc
    adc #.loword(ICE_HX)
    sta tmp0
    lda tmp1
    clc
    adc #.loword(ICE_HY)
    sta tmp1
    lda #128 + AT_HEAD
    ldx #0
    jsr draw_head
    pla
    sta tmp1
    pla
    sta tmp0
    lda #AT_ICE - $1000
    sta tmp2
    ldx acs+AC_HERO
    jsr draw_blocks
    A8
    rts
; tmp0/tmp1 = where the neck is, tmp3 = flips, A = first tile and attributes, X = twice
; the number of its first block there
.a16
draw_head:
    sta tmp2
    stx tmp5
    lda hdn
    sta tmp7
    ldy #.loword(hdpc)
    jmp blocks_
.a8

; the can: in a fist on the raft, above the hands in the air
draw_beer:
    A16
    jsr hero_xy
    lda st
    cmp #ST_AIR
    beq @air
    cmp #ST_SPLASH
    bcs @x
    lda tmp0
    clc
    adc #7
    ldx face
    beq @r
    sbc #20
@r:
    sta tmp0
    lda tmp1
    sec
    sbc #38
    sta tmp1
    bra @put
@air:
    A8
    lda ang+1
    jsl sin8
    jsr @r26
    A16
    clc
    adc tmp0
    sec
    sbc #4
    sta tmp0
    A8
    lda ang+1
    jsl cos8
    jsr @r26
    A16
    eor #$FFFF
    sec
    adc tmp1
    sec
    sbc #8
    sta tmp1
@put:
    lda #T_CAN + AT_FXL
    jsr put8
    lda tmp1
    clc
    adc #8
    sta tmp1
    lda #T_CAN + 16 + AT_FXL
    jsr put8
@x:
    A8
    rts
; signed A (127 = 1) x 26 or so -> A16
@r26:
    A16
    and #$00FF
    cmp #$0080
    bcc @sp
    ora #$FF00
@sp:
    sta tmp2
    asl a
    clc
    adc tmp2                    ; x3
    jsr asr3
    jsr asr3
    sta tmp3
    lda tmp2                    ; + x 3/16 of it
    asl a
    clc
    adc tmp2
    jsr asr3
    cmp #$8000
    ror a
    clc
    adc tmp3
    ldx pose                    ; arms in: held closer
    beq @arm
    cmp #$8000
    ror a
@arm:
    A8
    rts

; hero_xy leaves tmp0/tmp1; everything below keeps to A16 inside
draw_raft:
    A16
    lda acs+AC_RAFT             ; lying level it's part of the picture
    cmp #FR_RAFT0
    jeq @level
    cmp #FR_HAUL0
    jcs @level
    ; the ladder, over the raft's end
    lda #100
    sec
    sbc wxs
    sta tmp0
    lda #DECK_Y-22
    clc
    adc shy
    ldx acs+AC_RAFT
    cpx #FR_RAFT0
    beq @l0
    inc a
    inc a
    inc a
    cpx #FR_RAFT1
    beq @l0
    inc a
    inc a
    inc a
    inc a
@l0:
    sta tmp1
    ldy #0
@l:
    tya
    asl a
    asl a
    asl a
    asl a
    clc
    adc #T_LADDER + AT_RAFT
    pha
    jsr put16
    lda tmp0
    clc
    adc #16
    sta tmp0
    pla
    inc a
    inc a
    jsr put16
    lda tmp0
    sec
    sbc #16
    sta tmp0
    lda tmp1
    clc
    adc #16
    sta tmp1
    iny
    iny
    cpy #8
    bne @l
    ; the cooler
    lda #18
    sec
    sbc wxs
    sta tmp0
    lda #DECK_Y-15
    clc
    adc shy
    ldx acs+AC_RAFT
    cpx #FR_RAFT0
    beq @c
    dec a
    dec a
    dec a
@c:
    sta tmp1
    lda #T_COOLER + AT_FXL
    jsr put16
    lda beer
    bne @nocan
    lda tmp0
    clc
    adc #4
    sta tmp0
    lda tmp1
    sec
    sbc #9
    sta tmp1
    lda #T_CAN + AT_FXL
    jsr put8
    lda tmp1
    clc
    adc #8
    sta tmp1
    lda #T_CAN + 16 + AT_FXL
    jsr put8
@nocan:
    ; the raft itself, tipping
    lda #RAFT_X
    sec
    sbc wxs
    sta tmp0
    lda #DECK_Y
    clc
    adc shy
    sta tmp1
    lda #64 + AT_RAFT
    sta tmp2
    stz tmp3
    ldx acs+AC_RAFT
    jsr draw_blocks
    A8
    rts
@level:
    .a16
    lda beer                    ; just the can on the cooler
    bne @x
    lda #22
    sec
    sbc wxs
    sta tmp0
    lda #DECK_Y-24
    clc
    adc shy
    sta tmp1
    lda #T_CAN + AT_FXL
    jsr put8
    lda tmp1
    clc
    adc #8
    sta tmp1
    lda #T_CAN + 16 + AT_FXL
    jsr put8
@x:
    A8
    rts

; ------------------------------------------------------------------ the bank
; where each neck meets the blanket (tools/art_dive.py jury_bg)
JX0 = 181
JY0 = 181
JX1 = 206
JY1 = 194
JX2 = 230
JY2 = 184
FEET_FX = 212                   ; and their feet, when they're up and pulling
FEET_FY = 214
FEET_DX = 180
FEET_DY = 217

; a hop's height, 16 frames of it (the friends by the gazebo do half, the heads on
; the blanket a quarter: any more and you'd see they've come off it)
hop_y: .byte 0, 2, 4, 5, 6, 7, 7, 8, 8, 7, 7, 6, 5, 4, 2, 0

; score cards. Up one after another, edge on, turning to face you as they rise.
; Down the same way when they've been read.
cards_pose:
    A16
    ; hops: the friend when pleased, the dog when soaked
    lda cheer
    jsr @hop
    sta jby
    lda hopdog
    beq @hd
    dec hopdog
@hd:
    jsr @hop
    sta jby+2
    stz jby+4
    ldy #4
@c:
    tya                         ; 8 frames apart
    asl a
    asl a
    eor #$FFFF
    sec
    adc cardt
    beq @none
    bmi @none
    cmp #CARD_UP
    bcc @u
    lda #CARD_UP-1
@u:
    tax
    lda cardd
    beq @up
    tya                         ; and 4 apart going down
    asl a
    eor #$FFFF
    sec
    adc cardd
    beq @up
    bmi @up
    cmp #CARD_DN
    bcs @none
    clc
    adc #CARD_UP
    tax
@up:
    lda card_dy,x
    and #$00FF
    cmp #$0080
    bcc @ps
    ora #$FF00
@ps:
    cpy #2                      ; (the dog's hangs from the stick: it drops into place)
    bne @pd
    eor #$FFFF
    inc a
    cmp #$8000
    ror a
@pd:
    clc
    adc jby,y                   ; the card goes with the judge
    sta cdy,y
    lda card_fm,x
    and #$00FF
    sta cfm,y
    lda card_x,y
    sta cdx,y
    lda #1
    sta grip,y
    bra @n
@none:
    lda #$FFFF
    sta cfm,y
    lda #0
    sta grip,y
@n:
    dey
    dey
    bpl @c
    A8
    rts
.a16
@hop:
    and #$000F
    tax
    lda hop_y,x
    and #$00FF
    lsr a
    lsr a
    eor #$FFFF
    inc a
    rts
.a8
CARD_UP = 11
CARD_DN = 8
card_dy: .byte 20, 20, 15, 10, 5, 1, <-3, <-4, <-3, <-1, 0
         .byte 0, <-1, <-2, 1, 5, 10, 15, 20
card_fm: .byte  4,  4,  4,  2, 2, 0, 0, 0, 0, 0, 0
         .byte 0, 0, 0, 2, 2, 4, 4, 4
card_x:  .word 158, 206, 242
card_y:  .word 151, 195, 137
stick_y: .word 14, 0, 14        ; the stick: from here down the card...
stick_n: .word 2, 0, 3          ; ...this many 8s (the dog has its own, crosswise)

; the cards themselves, in front of everybody
draw_cards:
    A16
    ldy #0
@c:
    lda cfm,y
    jmi @n
    pha
    lda card_y,y
    clc
    adc cdy,y
    clc
    adc shy
    sta tmp1
    lda cdx,y
    sec
    sbc shx
    sta tmp0
    pla
    beq @full
    cmp #2
    bne @n                      ; (edge on, it's behind them: draw_sticks)
    lda tmp0
    sec
    sbc #8
    sta tmp0
    lda #T_CARD2 + AT_FX
    jsr put16
    jmp @n
@full:
    ; the number, in front of the card
    lda cards,y
    cmp #10
    bcc @one
    pha
    lda tmp0
    sec
    sbc #8
    sta tmp0
    lda #T_DIG1 + AT_FX
    jsr digit
    pla
    sec
    sbc #10
    pha
    lda tmp0
    clc
    adc #7
    sta tmp0
    pla
    bra @dg
@one:
    pha
    lda tmp0
    sec
    sbc #4
    sta tmp0
    pla
@dg:
    clc
    adc #T_DIG0 + AT_FX
    jsr digit
    lda cdx,y
    sec
    sbc shx
    sta tmp0
    lda #T_CARD + AT_FX
    jsr put16
    lda tmp0
    sec
    sbc #16
    sta tmp0
    lda #T_CARD + AT_FX + HF
    jsr put16
@n:
    iny
    iny
    cpy #6
    jne @c
    A8
    rts
.a16
digit:                          ; A = top tile; 8x16
    pha
    jsr put8
    lda tmp1
    clc
    adc #8
    sta tmp1
    pla
    clc
    adc #16
    jsr put8
    lda tmp1
    sec
    sbc #8
    sta tmp1
    rts
.a8

; ...and their sticks, behind: in a fist, in teeth, under a wing
draw_sticks:
    .a16
    ldy #0
@c:
    lda cfm,y
    bmi @n
    cmp #4
    bne @st
    lda cdx,y                   ; the card, edge on
    sec
    sbc shx
    sbc #4
    sta tmp0
    lda card_y,y
    clc
    adc cdy,y
    clc
    adc shy
    sta tmp1
    lda #T_CARD3 + AT_FX
    jsr digit
@st:
    lda cdx,y
    sec
    sbc shx
    sbc #3
    sta tmp0
    lda card_y,y
    clc
    adc cdy,y
    clc
    adc stick_y,y
    clc
    adc shy
    sta tmp1
    lda stick_n,y
    beq @n
    sta tmp2
@s:
    lda #T_STICK + AT_FX
    jsr put8
    lda tmp1
    clc
    adc #8
    sta tmp1
    dec tmp2
    bne @s
@n:
    iny
    iny
    cpy #6
    bne @c
    rts
.a8

ARM_X  = 152
ARM_Y  = 173
WING_X = 234
WING_Y = 172
draw_judges:
    A16
    ; what is everybody up to?
    ldx #FR_FRIEND0
    lda frame
    and #$01FF
    cmp #70
    bcs @f0
    inx                         ; a sip
@f0:
    lda soak
    beq @f1
    lda cardt
    cmp #20
    bcc @f1
    ldx #FR_FRIEND3
    bra @f2
@f1:
    lda cheer
    beq @f2
    ldx #FR_FRIEND2
@f2:
    lda pull                    ; up, and pulling: do_ice has them
    jne @rescue
    lda st                      ; (heads stay as they are till the rope comes out)
    cmp #ST_ICE
    jeq @sit
    stx acw+AC_FRND
    ldx #FR_DOG0
    lda grip+2
    beq @dn
    ldx #FR_DOGUP0
@dn:
    lda frame
    and #$0010
    beq @d0
    inx
@d0:
    lda grip+2                  ; (a dog can't pant with its mouth full)
    bne @d1
    lda hopdog
    beq @d1
    ldx #FR_DOG2
@d1:
    stx acw+AC_DOG
    ldx #FR_GOOSE_IDLE
    lda honk
    beq @g0
    ldx #FR_GOOSE_HONK
    bra @g1
@g0:
    lda snub
    beq @g1
    dec snub
    ldx #FR_GOOSE_SNUB
@g1:
    stx acw+AC_GOOS
@sit:
    stz tmp3
    ; the friend, and the arm in front
    lda grip
    beq @noarm
    lda #ARM_X
    sec
    sbc shx
    sta tmp0
    lda #ARM_Y
    clc
    adc cdy
    clc
    adc shy
    sta tmp1
    lda #T_ARM + AT_FRND
    jsr put16
@noarm:
    lda #JX0
    sec
    sbc shx
    sta tmp0
    lda jby
    clc
    adc #JY0
    clc
    adc shy
    sta tmp1
    lda #192 + AT_FRND
    sta tmp2
    ldx acs+AC_FRND
    jsr draw_blocks
    lda #JX1
    sec
    sbc shx
    sta tmp0
    lda jby+2
    clc
    adc #JY1
    clc
    adc shy
    sta tmp1
    lda #224 + AT_ZOO
    sta tmp2
    ldx acs+AC_DOG
    jsr draw_blocks
    ; the goose, and its wing in front
    lda grip+4
    beq @nowing
    lda #WING_X
    sec
    sbc shx
    sta tmp0
    lda #WING_Y
    clc
    adc cdy+4
    clc
    adc shy
    sta tmp1
    lda #T_WING + AT_ZOO + HF
    jsr put16
@nowing:
    lda #JX2
    sec
    sbc shx
    sta tmp0
    lda jby+4
    clc
    adc #JY2
    clc
    adc shy
    sta tmp1
    lda #256 + AT_ZOO
    sta tmp2
    ldx acs+AC_GOOS
    jsr draw_blocks
    jsr draw_sticks
@x:
    A8
    rts
@rescue:
    ; the friend on the rope, the dog in front of the friend, the goose in the warm
    .a16
    stz tmp3
    lda #FEET_DX
    sec
    sbc shx
    sta tmp0
    lda #FEET_DY
    clc
    adc shy
    sta tmp1
    lda #192 + AT_ZOO
    sta tmp2
    ldx acs+AC_FRND
    jsr draw_blocks
    lda #FEET_FX
    sec
    sbc shx
    sta tmp0
    lda #FEET_FY
    clc
    adc shy
    sta tmp1
    lda #64 + AT_FRND
    sta tmp2
    ldx acs+AC_RAFT
    jsr draw_blocks
    lda #JX2
    sec
    sbc shx
    sta tmp0
    lda #JY2
    clc
    adc shy
    sta tmp1
    lda #256 + AT_ZOO
    sta tmp2
    ldx acs+AC_GOOS
    jsr draw_blocks
    A8
    rts

; the buttons to press, lit when it's time
SWIM_MID = 9                    ; the middle of him, left of hx
SWIM_UP  = 60                   ; clear of his hair
draw_prompts:
    A16
    lda st
    beq @mark
    cmp #ST_SWIM
    beq @swim
    cmp #ST_CLIMB
    jeq @climb
    A8
    rts
@mark:
    ; over the stripes on the raft: A, here, till he's done it once. Lit when he's on them
    .a16
    lda enter
    bne @x8
    lda pill_k                  ; (or the sign says so again)
    and #$00FF
    cmp #2
    beq @mm
    lda hintd
    and #2
    bne @x8
@mm:
    lda #92
    sec
    sbc wxs
    sta tmp0
    lda frame
    lsr a
    lsr a
    lsr a
    and #3
    tax
    lda bob_y,x
    and #$00FF
    clc
    adc #DECK_Y-82
    clc
    adc shy
    sta tmp1
    lda #T_ABUT0 + AT_FX
    ldx hx
    cpx #((EDGE_X-14)*64)
    bcc @mk
    lda #T_ABUT1 + AT_FX
@mk:
    jsr put16
    lda tmp0
    clc
    adc #4
    sta tmp0
    lda tmp1
    clc
    adc #16
    sta tmp1
    lda #T_DOWN + AT_FX
    jsr put8
@x8:
    A8
    rts
@swim:
    .a16
    jsr hero_xy
    lda tmp1
    sec
    sbc #SWIM_UP
    sta tmp1
    lda tmp0
    sec
    sbc #SWIM_MID + 18
    sta tmp0
    ; LEFT, then RIGHT: the next one lights when the arm is ready
    ldx #0
    jsr @arrow
    ora #HF
    jsr put16
    lda tmp0
    clc
    adc #20
    sta tmp0
    ldx #2
    jsr @arrow
    jsr put16
    A8
    rts
.a16
@arrow:                         ; X = side -> A = tile
    stx tmp2
    lda swnext
    cmp #1
    beq @lit
    cmp tmp2
    bne @dim
    lda gap
    cmp #SWIM_GAP-2
    bcc @dim
@lit:
    lda #T_ARROW1 + AT_FX
    rts
@dim:
    lda #T_ARROW0 + AT_FX
    rts
@climb:
    jsr hero_xy
    lda tmp0
    clc
    adc #22
    sta tmp0
    lda tmp1
    sec
    sbc #62
    sta tmp1
    lda #T_ABUT0 + AT_FX
    ldx slipt
    bne @p
    ldx gap
    cpx #GRIP_GAP-4
    bcc @p
    lda #T_ABUT1 + AT_FX
@p:
    jsr put16
    A8
    rts

bob_y: .byte 0, 1, 2, 1

; tucked: the bar in front of him, out of reach of his hands, 48 px, and a needle on its way to the green
; (needle, release). It stays a moment where he let go
GAUGE_DX = 34
GAUGE_DY = .loword(-3)
draw_gauge:
    A16
    lda st
    cmp #ST_AIR
    bne @x
    lda gauge
    bne @held
    lda pose
    beq @x
    cmp #PO_STAR
    bcs @x
    lda tleft
    cmp #90
    bcs @x
    lda s_t                     ; (not till he's clear of the boards)
    cmp #8
    bcc @x
    jsr needle
    bra @go
@held:
    ldy relq                    ; it was good: it flashes
    beq @hg
    and #4
    beq @x
@hg:
    lda gaugex
@go:
    pha
    jsr hero_xy
    lda tmp0
    clc
    adc #GAUGE_DX
    sta tmp0
    lda tmp1
    clc
    adc #GAUGE_DY
    sta tmp1
    pla
    bra bar_
@x:
    A8
    rts
.a16
; A16: the bar at tmp0, tmp1, its needle at A (0-47)
bar_:
    ldx tmp0
    phx
    clc
    adc tmp0
    sec
    sbc #3
    sta tmp0
    lda tmp1
    pha
    sec
    sbc #5
    sta tmp1
    lda #T_NEEDLE + AT_FX
    jsr put8
    pla
    sta tmp1
    pla
    sta tmp0
    ldy #0
@l:
    tya
    clc
    adc #T_GAUGE + AT_FX
    jsr put8
    lda tmp0
    clc
    adc #8
    sta tmp0
    iny
    cpy #6
    bne @l
    A8
    rts

; the same bar, on the raft, for whoever landed flat: held (the button lit), held,
; and let go in the green
draw_lesson:
    lda st
    bne @x
    lda pill_k
    cmp #4
    bne @x
    A16
    lda s_t
@m:
    cmp #72
    bcc @t
    sbc #72
    bra @m
@t:
    pha
    lda #72
    sta tmp0
    lda #LESSON_Y-5
    sta tmp1
    lda 1,s
    cmp #48
    lda #T_ABUT1 + AT_FX
    bcc @b
    lda #T_ABUT0 + AT_FX
@b:
    jsr put16
    lda #96
    sta tmp0
    lda #LESSON_Y
    sta tmp1
    pla
    cmp #48
    bcc @go
    and #4
    bne @xx
    lda #48
@go:
    lsr a
    clc
    adc #8
    jmp bar_
@xx:
    A8
@x:
    rts
LESSON_Y = 60

; where, and at what angle, this is going to end
draw_hint:
    lda st
    cmp #ST_AIR
    beq @go
@x0:
    rts
@go:
    lda edgeq
    cmp #3
    beq @x0
    lda relq                    ; straight already
    bne @x0
    ldx tleft                   ; too late, or only just off
    cpx #7
    bcc @x0
    ldx s_t
    cpx #10
    bcc @x0
    ldx pose                    ; curled up he has the bar to watch
    cpx #PO_TUCK
    beq @x0
    cpx #PO_PIKE
    beq @x0
    A16
    ; how bad: green a diamond, yellow a square, red a cross, dead flat a star
    lda perr
    bpl @p
    eor #$FFFF
    inc a
@p:
    ldx #T_GOOD + AT_FX
    cmp #13
    bcc @k
    ldx #T_OKAY + AT_FX
    cmp #26
    bcc @k
    ldx #T_BAD + AT_FX
    cmp #54
    bcc @k
    ldx #T_SPARK + AT_FX
@k:
    stx tmp5
    ; landing x = hx + vx * tleft (vx is 32: half a pixel)
    lda vx
    sta tmp0
    lda tleft
    and #$00FF
    sta tmp2
    jsr mul16x8
    clc
    adc hx
    jsr asr6
    sec
    sbc wxs
    sbc #4
    xba
    and #$FF00
    sta tmp3                    ; 8.8
    lda #WATER_Y-10
    clc
    adc shy
    sta tmp4
    cmp #224
    bcs @x
    xba
    and #$FF00
    sta tmp4
    A8
    lda perr
    jsl sin8
    A16
    jsr @sx8
    sta tmp2                    ; 9 px a step or so, 8.8
    A8
    lda perr
    jsl cos8
    A16
    jsr @sx8
    sta tmp7
    ldy #5
@l:
    lda tmp3
    xba
    and #$00FF
    sta tmp0
    lda tmp4
    xba
    and #$00FF
    sta tmp1
    lda tmp5
    jsr put8
    lda tmp3
    clc
    adc tmp2
    sta tmp3
    lda tmp4
    sec
    sbc tmp7
    sta tmp4
    dey
    bne @l
@x:
    A8
    rts
.a16
@sx8:                           ; signed byte x 18
    and #$00FF
    cmp #$0080
    bcc @s
    ora #$FF00
@s:
    sta tmp0
    asl a
    asl a
    asl a
    clc
    adc tmp0
    asl a
    rts
.a8

; the close-up slides in, chatters, and slides out
draw_face:
    lda st
    cmp #ST_GASP
    bcs @go
    rts
@go:
    A16
    lda acs+AC_FX
    cmp #FR_FACE0
    bcc @x
    cmp #FR_ICEHD
    bcs @x
    tax
    lda facex
    sta tmp0
    lda st
    cmp #ST_GASP
    bne @still
    lda s_t
    cmp #26
    bcc @still
    lda frame                   ; brrr
    and #2
    clc
    adc tmp0
    dec a
    sta tmp0
@still:
    lda #98
    sta tmp1
    lda #128 + AT_FACE
    sta tmp2
    stz tmp3
    jsr draw_blocks
@x:
    A8
    rts

; the towel he's just whipped off, on its way out of the picture: a bundle, then streaming, hem first
draw_flung:
    A16
    lda flingt
    beq @x
    cmp #FLING_N+1
    bcs @x
    lda #FLING_N
    sec
    sbc flingt
    asl a
    tay
    lda fling_x,y
    clc
    adc #START_X
    sec
    sbc wxs
    sta tmp0
    lda fling_y,y
    clc
    adc shy
    sta tmp1
    lda #T_FLUNG1 + AT_HERO
    cpy #2*2
    bcc @one
    lda #T_FLUNG0 + AT_HERO
    jsr put16
    lda tmp0
    clc
    adc #16
    sta tmp0
    lda #T_FLUNG0 + 2 + AT_HERO
@one:
    jsr put16
@x:
    A8
    rts
fling_x: .word .loword(-24), .loword(-27), .loword(-38), .loword(-43), .loword(-49), .loword(-56), .loword(-64), .loword(-73), .loword(-83)
fling_y: .word DECK_Y-40, DECK_Y-43, DECK_Y-46, DECK_Y-49, DECK_Y-51, DECK_Y-52, DECK_Y-52, DECK_Y-51, DECK_Y-49
.assert * - fling_y = FLING_N*2, error, "a place for the towel for every frame of it"

; ------------------------------------------------------------------ water, thrown
draw_splash:
    A16
    lda splseq
    beq @waves
    lda acs+AC_FX
    cmp #FR_FACE0
    bcs @waves
    cmp #FR_SPL0
    bcc @waves
    tax
    lda splx
    sec
    sbc wxs
    sta tmp0
    lda #WATER_Y+2
    clc
    adc shy
    sta tmp1
    lda #128 + AT_FX
    sta tmp2
    stz tmp3
    jsr draw_blocks
@waves:
    lda wavet                   ; two crests, once the column is out of their way
    beq @x
    lda acs+AC_FX
    cmp #FR_SPL3
    bcc @x
    lda wavet
    asl a                       ; running
    clc
    adc wavx
    sec
    sbc wxs
    cmp #146                    ; (it breaks on the bank)
    bcs @wl
    sta tmp0
    lda #WATER_Y-13
    clc
    adc shy
    sta tmp1
    jsr @crest
    jsr put16
@wl:
    lda wavet
    asl a
    eor #$FFFF
    sec
    adc wavx
    sec
    sbc wxs
    sec
    sbc #16
    sta tmp0
    lda #WATER_Y-13
    clc
    adc shy
    sta tmp1
    jsr @crest
    ora #HF
    jsr put16
@x:
    A8
    rts
.a16
@crest:
    lda #T_WAVE0 + AT_FX
    ldx wavet
    cpx #24
    bcc @c
    lda #T_WAVE1 + AT_FX
@c:
    rts
.a8

; the last of a splash: a ring of foam going out from it, whole, then in
; bits, then gone. It drifts the way the diver was going
draw_ring:
    A16
    lda splseq                  ; (not with the splash still up: that's a line full)
    bne @no
    lda ringt
    bne @go
@no:
    A8
    rts
@go:
    .a16
    lsr a                       ; half its width: ringr and 5/8 a frame
    sta tmp3
    lsr a
    lsr a
    clc
    adc tmp3
    adc ringr
    sta tmp5
    lda ringt
    lsr a
    lsr a
    lsr a
    clc
    adc ringx
    sec
    sbc wxs
    sta tmp3                    ; its middle
    ldy #0
@l:
    lda ringt                   ; each piece has its own time to go
    cmp ring_end,y
    bcs @n
    lda tmp5                    ; (a small one's all ends)
    cmp ring_min,y
    bcc @n
    lda tmp5
    sta tmp0
    lda ring_x,y                ; -8..8 eighths of the way out
    bmi @left
    tax
    lda #0
@m:
    dex
    bmi @got
    clc
    adc tmp5
    bra @m
@left:
    eor #$FFFF
    tax
    lda #0
@k:
    sec
    sbc tmp5
    dex
    bpl @k
@got:
    jsr asr3
    clc
    adc tmp3
    sec
    sbc #4
    sta tmp0
    lda #WATER_Y+1
    clc
    adc ring_y,y
    clc
    adc shy
    sta tmp1
    ldx ringt
    lda ring_k,y
    cpx #17
    bcc @whole
    clc                         ; breaking up
    adc #T_RING2 - T_RING0
@whole:
    jsr put8
@n:
    iny
    iny
    cpy #RING_N*2
    bne @l
    A8
    rts
RING_N = 9
ring_x:   .word .loword(-8), 8, .loword(-5), .loword(-1), 2, 6, .loword(-6), .loword(-2), 4
ring_y:   .word .loword(-4), .loword(-4), .loword(-5), .loword(-6), .loword(-6), .loword(-5), 2, 4, 3
ring_k:   .word T_RING0 + AT_FX, T_RING0 + AT_FX + HF, T_RING1 + AT_FX, T_RING4 + AT_FX, T_RING1 + AT_FX + HF, T_RING4 + AT_FX, T_RING4 + AT_FX + HF, T_RING1 + AT_FX, T_RING1 + AT_FX + HF
ring_min: .word 0, 0, 14, 22, 26, 22, 14, 18, 24
ring_end: .word 38, 49, 26, 20, 36, 44, 30, 40, 47

; ------------------------------------------------------------------ coming up
; a ripple where he's about to, and round him when he has
draw_rise:
    A16
    lda st
    cmp #ST_GASP
    beq @after
    cmp #ST_SPLASH
    bne @x
    lda s_t
    cmp #SPL_END-9
    bcc @x
    lda splseq                  ; (a big one's still coming down)
    beq @do
@x:
    A8
    rts
@after:
    .a16
    lda s_t
    cmp #14
    bcs @x
@do:
    lda surfx
    sec
    sbc #DOME_DX
    sec
    sbc wxs
    sta tmp0
    jsr @rip
    A8
    rts
.a16
@rip:                           ; round tmp0 + 8, either side. Keeps tmp0, tmp1
    lda tmp1
    pha
    lda tmp0
    pha
    clc
    adc #7
    sta tmp0
    lda #WATER_Y - 10
    clc
    adc shy
    sta tmp1
    lda #T_RIPPLE + AT_FX
    jsr put16
    lda tmp0
    sec
    sbc #15
    sta tmp0
    lda #T_RIPPLE + AT_FX + HF
    jsr put16
    pla
    sta tmp0
    pla
    sta tmp1
    rts
DOME_DX = 5

; --- particles: drops and bubbles ---
draw_parts:
    A16
    stz tmp4                    ; drops falling past the judges: a line of
    ldy #0                      ; sprites only has room for so many
@l:
    lda p_t,y
    beq @n
    lda p_vy,y
    bmi @up
    lda p_y,y
    cmp #((WATER_Y-32)*64)
    bcc @up
    lda tmp4
    cmp #4
    bcc @few
    lda #0
    sta p_t,y
    bra @n
@few:
    inc tmp4
@up:
    lda p_x,y
    jsr asr6
    sec
    sbc wxs
    sta tmp0
    lda p_y,y
    jsr asr6
    clc
    adc shy
    sta tmp1
    lda p_k,y
    jsr put8
@n:
    iny
    iny
    cpy #NPART*2
    bne @l
    A8
    rts

parts_move:
    A16
    ldy #0
@l:
    lda p_t,y
    beq @n
    dec a
    sta p_t,y
    lda p_x,y
    clc
    adc p_vx,y
    sta p_x,y
    lda p_y,y
    clc
    adc p_vy,y
    sta p_y,y
    lda p_k,y
    cmp #T_BUBBLE + AT_FX
    beq @n
    cmp #T_BUBBLES + AT_FX
    beq @n
    lda p_vy,y
    clc
    adc #9
    sta p_vy,y
    bmi @n
    lda p_y,y
    bmi @n
    cmp #((WATER_Y+2)*64)
    bcc @n
    lda #0
    sta p_t,y
@n:
    iny
    iny
    cpy #NPART*2
    bne @l
    A8
    rts

; A = how many drops, from the splash
burst:
    ldx splx
    stx tmp4
    ldx #WATER_Y-4
    stx tmp5
    pha
    A16
    lda wet                     ; harder = higher
    asl a
    asl a
    asl a
    asl a
    asl a
    clc
    adc #90
    sta tmp6
    A8
    pla
    bra burst_
; ...from the diver, thrashing about
burst_surf:
    pha
    A16
    lda hx
    jsr asr6
    sta tmp4
    lda #WATER_Y-3
    sta tmp5
    lda #120
    sta tmp6
    A8
    pla
; A drops at tmp4, tmp5, up to tmp6 fast
burst_:
    sta tmp3
    ldy #0
@l:
    lda tmp3
    jeq @x
    jsr part_new
    jcs @x
    A16
    lda tmp4
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a
    sta p_x,y
    lda tmp5
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a
    sta p_y,y
    lda tmp3                    ; (from all the way up it, not a heap at the bottom)
    and #$0007
    xba
    asl a
    eor #$FFFF
    sec
    adc p_y,y
    sta p_y,y
    A8
    jsl rand                    ; sideways: -128..127 /64
    A16
    and #$00FF
    sec
    sbc #128
    sta p_vx,y
    asl a                       ; and already a little that way
    asl a
    asl a
    clc
    adc p_x,y
    sta p_x,y
    A8
    lda tmp6
    sta tmp0
    jsl rand
    jsl mul8                    ; 0..tmp6 (below 256)
    A16
    lda tmp0
    xba
    and #$00FF
    sta tmp0
    lda tmp6
    cmp #$0100
    bcc @lo
    lda #150
    clc
    adc tmp0
    sta tmp0
@lo:
    lda #.loword(-60)
    sec
    sbc tmp0
    sta p_vy,y
    lda rng
    and #3
    beq @big
    and #1
    clc
    adc #T_DROP2 + AT_FX
    bra @k
@big:
    lda #T_DROP3 + AT_FX
@k:
    sta p_k,y
    ldx st                      ; (off the ice block: bits of it, half of them)
    cpx #ST_ICE
    bne @k2
    and #1
    beq @k2
    lda #T_SHARD + AT_FX
    sta p_k,y
@k2:
    lda #90
    sta p_t,y
    lda tmp6                    ; (feet: a flick of it, no more)
    cmp #40
    bcs @big2
    lda #T_DROP1 + AT_FX
    sta p_k,y
    lda #16
    sta p_t,y
@big2:
    A8
    dec tmp3
    jmp @l
@x:
    rts

; -> Y = a free particle from Y on, or carry set
part_new:
    A16
@l:
    lda p_t,y
    beq @got
    iny
    iny
    cpy #NPART*2
    bcc @l
    A8
    sec
    rts
@got:
    A8
    clc
    rts

bubble:
    jsl rand
    ldy #0
    jsr part_new
    bcs @x
    A16
    lda rng+1                   ; off his nose and his toes
    and #$07FF
    clc
    adc hx
    sec
    sbc #8*64
    sta p_x,y
    lda hy
    sec
    sbc #6*64
    sta p_y,y
    lda rng
    and #$001F
    sec
    sbc #15
    sta p_vx,y
    lda #.loword(-28)
    sta p_vy,y
    lda rng
    and #$0040
    beq @big
    lda #T_BUBBLES - T_BUBBLE
@big:
    clc
    adc #T_BUBBLE + AT_FX
    sta p_k,y
    lda #26
    sta p_t,y
    A8
@x:
    rts

; bare feet on a wet raft / the kick off the end of it
spray_feet:
    ldx #DECK_Y-2
    stx tmp5
    A16
    lda hx
    jsr asr6
    sta tmp4
    lda #30
    sta tmp6
    A8
    lda #1
    jmp burst_
spray_edge:
    ldx #WATER_Y-6
    stx tmp5
    ldx #EDGE_X+2
    stx tmp4
    ldx #140
    stx tmp6
    lda #4
    jmp burst_

; ------------------------------------------------------------------ far away
; two friends along the shore, a loon, black flies, light on the water
draw_far:
    A16
    ldy #0
@f:
    lda far_x,y
    sec
    sbc shx
    sta tmp0
    ldx #0
    lda cheer
    beq @calm
    ldx #2
    clc
    adc far_x,y
    and #$000F
    phx
    tax
    lda hop_y,x
    and #$00FF
    lsr a
    plx
    bra @fy
@calm:
    lda frame
    clc
    adc far_t,y
    and #$01FF
    cmp #60
    bcs @cz
    ldx #2
@cz:
    lda #0
@fy:
    eor #$FFFF
    sec
    adc #SHORE_Y-34
    clc
    adc shy
    sta tmp1
    txa
    clc
    adc far_k,y
    pha
    jsr put16
    lda tmp1
    clc
    adc #16
    sta tmp1
    pla
    clc
    adc #32
    jsr put16
    iny
    iny
    cpy #4
    bne @f
    ; the loon, minding its own business
    lda frame
    and #7
    bne @nl
    inc loonx
    lda loonx
    cmp #245
    bcc @nl
    lda #112
    sta loonx
@nl:
    lda loonx
    cmp #210
    bcs @under
    sec
    sbc shx
    sta tmp0
    lda frame
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    and #1
    clc
    adc #SHORE_Y-6
    clc
    adc shy
    sta tmp1
    lda #T_LOON + AT_FXL
    jsr put16
@under:
    ; flies: three of them, round the judges, forever
    ldy #0
@fl:
    lda frame
    sta tmp2
    tya
    asl a
    asl a
    asl a
    asl a
    asl a
    clc
    adc tmp2
    A8
    jsl sin8
    A16
    and #$00FF
    cmp #$0080
    bcc @s1
    ora #$FF00
@s1:
    jsr asr3
    clc
    adc fly_x,y
    sta tmp0
    tya
    asl a
    asl a
    asl a
    asl a
    clc
    adc tmp2
    adc tmp2
    adc tmp2
    A8
    jsl sin8
    A16
    and #$00FF
    cmp #$0080
    bcc @s2
    ora #$FF00
@s2:
    jsr asr3
    cmp #$8000
    ror a
    clc
    adc fly_y,y
    clc
    adc shy
    sta tmp1
    lda frame
    lsr a
    and #1
    clc
    adc #T_FLY0 + AT_FX
    jsr put8
    iny
    iny
    cpy #6
    bne @fl
    ; glints, each somewhere else every half second (not with somebody in the
    ; air: that line's full enough)
    lda st
    cmp #ST_AIR
    beq @nog
    lda acs+AC_RAFT             ; (nor with the raft up on end)
    cmp #FR_RAFT0
    bne @nog
    ldy #0
@g:
    lda frame
    clc
    adc glint_t,y
    pha
    and #$001F
    cmp #12
    pla
    bcs @gn
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    sta tmp2
    asl a
    asl a
    clc
    adc tmp2
    asl a
    asl a
    asl a
    adc glint_x,y               ; x 40 + its own start
    and #$00FF
    sta tmp0
    lda tmp2
    asl a
    adc tmp2
    and #$001F
    clc
    adc #SHORE_Y+6
    clc
    adc shy
    sta tmp1
    lda #T_SPARK + AT_FXL
    jsr put8
@gn:
    iny
    iny
    cpy #4
    bne @g
@nog:
    ; one of the two on the shore has a camera
    lda flash
    beq @x
    lda #196
    sta tmp0
    lda #SHORE_Y-24
    clc
    adc shy
    sta tmp1
    lda #T_FLASH + AT_FX
    jsr put16
@x:
    A8
    rts
far_x: .word 184, 200          ; (along the shore from the gazebo: he takes off in front of it, and his portrait hangs there)
far_t: .word 0, 200
far_k: .word T_FAR0 + AT_FAR, T_FAR2 + AT_FAR
fly_x: .word 214, 196, 236
fly_y: .word 160, 150, 172
glint_t: .word 0, 9, 17, 26
glint_x: .word 20, 90, 150, 220

; ------------------------------------------------------------------ HUD
; row 1: DIVE 1/3 ... SCORE nnnnn, the real total; row 2: what matters now
hud_all:
    A16
    lda #$FFFF
    sta hudk
    sta hudv
    sta hudd
    sta shscore
    A8
    PRINT 21, 1, TP_WHITE, tx_score
hud:
    ; one thing a frame: the text layer is 2 KB of vblank
    A16
    lda dive
    cmp hudd
    beq @score
    sta hudd
    A8
    PRINT 1, 1, TP_WHITE, tx_dive
    A16
    lda dive
    inc a
    sta tmp1
    A8
    ldx #(1*32 + 6)
    ldy #1
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_num
    rts
@score:
    .a16
    ; the score counts up, quick then slow; down it goes at once
    jsr total
    sta tmp0
    ldx shscore
    cpx #$FFFF
    beq @set
    cmp shscore
    beq @mid
    bcc @set
    lda frame
    and #1
    bne @mid
    lda tmp0
    sec
    sbc shscore
    lsr a
    lsr a
    lsr a
    inc a
    clc
    adc shscore
    sta tmp0
@set:
    lda tmp0
    sta shscore
    sta tmp1
    A8
    ldx #(1*32 + 26)
    ldy #5
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_num
    rts
@mid:
    .a16
    ; row 2: 0 nothing, 1 STRIDE, 2 WARM, 3 SPINS
    lda st
    tax
    lda hud_kind,x
    and #$00FF
    cmp hudk
    beq @same
    sta hudk
    lda #$FFFF
    sta hudv
    A8
    ldx #(2*32 + 1)
    A16
    lda #$0113
    sta tmp1
    A8
    stz tmp2
    lda #$20
    jsl txt_fill
    lda hudk
    beq @x
    asl a
    TAXB
    ldy hud_lab,x
    ldx #(2*32 + 1)
    lda #($20 | (TP_CYAN << 2))
    jsr print_at
@x:
    rts
@same:
    .a16
    cmp #0
    jeq @x16
    cmp #1
    beq @stride
    cmp #2
    beq @cold
    lda shown                   ; whole turns so far
    cmp hudv
    jeq @x16
    sta hudv
    sta tmp1
    A8
    ldx #(2*32 + 7)
    ldy #1
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_num
    rts
@stride:
    .a16
    lda power                   ; 96 -> 24 quarter cells
    lsr a
    lsr a
    bra @meter
@cold:
    lda warmx
    pha
    jsr warmth                  ; A = the meter; and what the dive's worth now
    pla
    ldx st
    cpx #ST_SWIM
    beq @tk
    cpx #ST_CLIMB
    bne @ntk
@tk:
    cmp warmx                   ; there goes a tenth
    beq @ntk
    bcc @ntk
    A8
    SFX SFX_TICK
    A16
@ntk:
    lda tmp0
@meter:
    cmp hudv
    jeq @x16
    sta hudv
    sta tmp3
    ldx #TP_YELLOW << 2
    lda hudk
    cmp #2
    bne @col
    ldx #TP_ORANGE << 2         ; warm is orange, going yellow, going blue
    lda tmp3
    cmp #20
    bcs @col
    ldx #TP_YELLOW << 2
    cmp #10
    bcs @col
    ldx #TP_CYAN << 2
@col:
    stx tmp4
    lda hudk
    cmp #1
    beq @six
    lda #8
    ldx #(2*32 + 6)
    bra @cells
@six:
    lda #6
    ldx #(2*32 + 8)
@cells:
    sta tmp5
    A8
@cl:
    lda tmp3
    cmp #4
    bcc @part
    lda #4
@part:
    pha
    clc
    adc #TXT_METER
    sta tmp2
    lda tmp4
    ora #$20
    jsl txt_char
    lda tmp3
    sec
    sbc 1,s
    sta tmp3
    pla
    inx
    dec tmp5
    bne @cl
    lda hudk
    cmp #2
    bne @nx
    ldx #0                      ; WARM ======== X1.2
    jsr times_
    stz xbuf+4
    ldx #(2*32 + 15)
    ldy #.loword(xbuf)
    lda tmp4
    ora #$20
    jmp print_at
@nx:
    rts
@x16:
    A8
    rts
hud_kind: .byte 1, 1, 3, 3, 2, 2, 2, 0, 0, 0, 0
hud_lab:  .addr 0, tx_stride, tx_cold, tx_spins
tx_dive:   .byte "DIVE  /3", 0
tx_score:  .byte "SCORE", 0
tx_stride: .byte "STRIDE", 0
tx_cold:   .byte "WARM", 0
tx_spins:  .byte "SPINS", 0
