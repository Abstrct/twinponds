; SMOKE FOLLOWS YOU: loading, and the smoke.

NUM_ENT  = 4                    ; (evcommon's ev_alloc: unused here)
E_TYPE   = fr_st
.include "evcommon.inc"

; ------------------------------------------------------------------
; lz_1 / lz_2: unpack from GFX_FIRE / GFX2_FIRE. X = source, Y = destination in $7F
; (lz_2s / lz_3s: to $7E, from GFX2 / GFX3); Y comes back past the end.
; Tokens: 0 end; 1-127 that many bytes follow; 128+n: n+3 bytes from a 16-bit distance back.
.macro UNLZ name, src, dst
name:
    phb
    lda #^src
    pha
    plb
@next:
    lda a:$0000,x
    beq @done
    inx
    cmp #$80
    bcs @copy
    A16
    and #$007F
    dec a
    .byte $54, dst, ^src        ; mvn src -> dst
    A8
    lda #^src
    pha
    plb
    bra @next
    .a8
@copy:
    A16
    and #$007F
    inc a
    inc a
    sta tmp1
    lda a:$0000,x
    inx
    inx
    phx
    sta tmp0
    tya
    sec
    sbc tmp0
    tax
    lda tmp1
    .byte $54, dst, dst         ; mvn dst -> dst (overlaps repeat, as they should)
    plx
    A8
    lda #^src
    pha
    plb
    bra @next
@done:
    plb
    rts
.endmacro
    UNLZ lz_1, fz_tiles, $7F
    UNLZ lz_2, fz_frames, $7F
    UNLZ lz_0, fz_map, $7F      ; (the scene's map is in with the code)
    UNLZ lz_2s, fz_frames, $7E
    UNLZ lz_3s, fz_puff1, $7E
    UNLZ lz_h0, fz_who0, $7F
    UNLZ lz_h1, fz_who1, $7F
    UNLZ lz_h2, fz_who2, $7F
    UNLZ lz_h3, fz_who3, $7F
.include "fire_me.inc"
.include "fire_who.inc"

; person's things: X = source, Y = destination in $7F, A = which of the four banks
lz_who:
    phx
    asl a
    TAXB
    A16
    lda a:lz_whos,x
    plx
    pha                         ; (rts goes there)
    A8
    rts
lz_whos: .word .loword(lz_h0)-1, .loword(lz_h1)-1, .loword(lz_h2)-1, .loword(lz_h3)-1

; Friends for the night: in each of the four places by the fire one of the six it suits, its
; first oftener than the rest, and never anybody who's playing.
crew_load:
    lda cur_player
    jsl player_who
    sta me_who
    stz me_who+1
    A16                         ; three bits of the night each
    lda night
    sta tmp5
    A8
    ldx #$0000                  ; X = place
@place:
    phx
    lda a:crew_at,x             ; its six
    sta tmp6
    lda tmp5
    and #$07
    TAXB
    lda a:crew_start,x
    sta tmp7
    lda #6
    sta tmp7+1                  ; (six tries: there are never six of you)
@try:
    lda tmp6
    clc
    adc tmp7
    TAXB
    lda a:crew_who,x
    cmp me_who
    beq @taken
    ldx #$0000
    ldy #$0000
@p:
    pha                         ; (is it any of the players?)
    tya
    cmp num_players
    pla
    bcs @free
    cmp players+PL_WHO,x
    beq @taken
    pha
    A16
    txa
    clc
    adc #PL_SIZE
    tax
    A8
    pla
    iny
    bra @p
@taken:
    lda tmp7
    inc a
    cmp #6
    bcc :+
    lda #$00
:
    sta tmp7
    dec tmp7+1
    bne @try
    lda tmp6
    clc
    adc tmp7
    TAXB
    lda a:crew_who,x
@free:
    plx
    phx
    pha
    ; the colours
    lda a:crew_slot,x
    A16
    and #$00FF
    tay
    lda $01,s
    and #$00FF
    asl a
    asl a
    asl a
    asl a
    asl a
    tax
    lda #16
    sta tmp0
@c:
    lda f:crew_pal,x
    sta pal_buf+256,y
    inx
    inx
    iny
    iny
    dec tmp0
    bne @c
    lda tmp5                    ; (the next three bits)
    lsr a
    lsr a
    lsr a
    sta tmp5
    ; the frames
    lda $02,s
    asl a
    tax
    ldy a:crew_to,x
    A8
    pla
    TAXB
    lda a:in_crew,x
    pha
    A16
    txa
    asl a
    tax
    lda a:at_crew,x
    tax
    A8
    pla
    jsr lz_who
    plx
    inx
    cpx #4
    jne @place
    rts
crew_at:    .byte 0, 6, 12, 18
crew_slot:  .byte 5*32, 6*32, 4*32, 7*32    ; guitar, crackers, lounger, the one on foot: OBJ palettes 4-7, that take the haze
crew_start: .byte 0, 0, 0, 1, 2, 3, 4, 5
crew_to:    .word FRAMES, FRAMES+4*768, FRAMES+8*768, FRAMES+12*768

; VRAM from the $7F workbench: X = VRAM word address, A16 bytes in tmp0
from_7f:
    ldy #UNPACK
    sty ptr0
    lda #$7F
    sta ptr0+2
    jsl vram_load
    rts

.include "fire_vram.inc"

f_init:
    jsl ppu_off
    jsl set_mode1_defaults
    jsl load_text_gfx
    jsr ev_clear
    ldx #.loword(fz_tiles)
    ldy #UNPACK
    jsr lz_1
    ldx #SCENE_BYTES
    stx tmp0
    ldx #VRAM_BGTILES
    jsr from_7f
    ldx #$1000                  ; the smoke's strips, clear (words)
    stx tmp0
    ldx #$0000
    stx tmp1
    ldx #STRIP_A
    jsl vram_fill
    ldx #$0C00
    stx tmp0
    ldx #STRIP_B
    jsl vram_fill
    LDPTR0 fire_gap             ; and the map that shows them (after the sign, cards.s sends it again)
    ldx #2048
    stx tmp0
    ldx #FIRE_BG1MAP
    jsl vram_load
    lda #(STRIP_A >> 12)        ; BG1's characters start there
    sta BG12NBA
    lda #(FIRE_BG1MAP >> 8)     ; one screen each
    sta BG1SC
    lda #(FIRE_BG2MAP >> 8)
    sta BG2SC
    ldx #.loword(fz_map)
    ldy #UNPACK
    jsr lz_0
    ldx #2048
    stx tmp0
    ldx #FIRE_BG2MAP
    jsr from_7f
    ldx #.loword(fz_props)
    ldy #UNPACK
    jsr lz_1
    ldx #(512*32)
    stx tmp0
    ldx #VRAM_OBJTILES
    jsr from_7f
    jsr crew_load
    ldx #.loword(fz_frames)     ; you: a body for anybody, and your own head
    ldy #ME_BODY
    jsr lz_2
    A16
    lda me_who
    asl a
    tax
    ldy a:at_heads,x
    phy
    A8
    ldx me_who
    lda a:in_heads,x
    plx
    ldy #ME_HEAD
    jsr lz_who
    ldx #.loword(fz_puff0)
    ldy #PUFFS
    jsr lz_2s
    ldx #.loword(fz_puff1)
    jsr lz_3s
    ; palettes: scene 2-5 and 7 (the fire's height picks them), smoke 6; fire, props, you, the friends (crew_load)
    lda #10
    sta f_lvl
    sta f_goal
    jsr light
    PLOAD 96, smoke_pal, 16
    PLOAD 128, fire_spr_pal, 32
    lda cur_player
    ldy #$0002                  ; you are OBJ palettes 2, your body, and 3, your head: 4-7 take the smoke's haze, and
    jsl player_palette          ; you're never to be lost sight of
    lda cur_player
    ldy #$0003
    jsl head_palette
    jsr warm_me
    jsr me_shades
    ldx #$0000
    stx s_near
    ; screen: scene, text and sprites; the smoke on the subscreen, added
    lda #$16
    sta tm_sh
    lda #$02
    sta cgwsel_sh
    lda #$72                    ; half and half with BG2, sprites (palettes 4-7) and the backdrop
    sta cgadsub_sh
    lda #$E0
    sta COLDATA
    ; HDMA 5: BG1's horizontal scroll, a ripple that climbs (indirect, two writes)
    lda #$42
    sta $4350
    lda #<BG1HOFS
    sta $4351
    ldx #.loword(hd_tab)
    stx $4352
    lda #$7E
    sta $4354
    lda #^ripple
    sta $4357
    lda #$F0
    sta hd_tab
    sta hd_tab+3
    stz hd_tab+6
    jsr ripple_set
    ; HDMA 6: the smoke's three colours down the screen (haze picks the table)
    lda #$03
    sta $4360
    lda #<CGADD
    sta $4361
    ldx #.loword(fire_tone)
    stx $4362
    lda #^fire_tone
    sta $4364
    ; HDMA 7: sprites stay on screen, whatever the shared screens say (ev_fire's last act)
    stz $4370
    lda #<TM
    sta $4371
    ldx #.loword(tm_on)
    stx $4372
    lda #^tm_on
    sta $4374
    ; the turn
    A16
    lda #$51C7                  ; the same night for everybody in the match
    eor night
    bne :+
    inc a
:
    sta EV_SEED
    xba
    eor #$2D35
    bne :+
    inc a
:
    sta n_seed
    lda night
    and #$0003
    sta k_spot
    lda #TIME_LIMIT
    sta g_time
    lda #$4C00                  ; front, a little left
    sta p_ang
    lda #HEARTS
    sta p_hearts
    lda #SHOUTS
    sta p_shouts
    lda #587
    sta hot_t
    lda #SEAT0_X
    sta fr_x+FR_G
    lda #SEAT0_Y
    sta fr_y+FR_G
    lda #SEAT1_X
    sta fr_x+FR_C
    lda #SEAT1_Y
    sta fr_y+FR_C
    lda #SEAT2_X
    sta fr_x+FR_L
    lda #SEAT2_Y
    sta fr_y+FR_L
    lda #150*256
    sta fr_ang+FR_G
    lda #234*256
    sta fr_ang+FR_C
    lda #103*256
    sta fr_ang+FR_L
    lda #206*256
    sta fr_ang+FR_K
    lda #206
    sta k_goal
    lda #240
    sta k_wait
    sta k_cd
    lda #300
    sta c_cd
    lda #$FFFF
    ldx #$0008
@sl:
    sta sl_have,x
    dex
    dex
    bpl @sl
    lda #F_IDLE0
    sta p_pose
    A8
    lda #$40                    ; the smoke starts out the back, one side or the other of it
    jsr nt_range
    clc
    adc #$A0
    sta s_ang+1
    lda #80
    jsr nt_range
    clc
    adc #160
    TAXB
    stx s_timer
    lda #$50                    ; the hot coals somewhere along the front, left to right
    jsr nt_range
    clc
    adc #$28
    sta hot_ang+1
    jsr k_place
    jsr p_place
    jsr hand_place
    A16
    lda h_x                     ; the stick starts in your hand
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a
    sta m_x
    lda h_y
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a
    sta m_y
    A8
    jsr friends_pose
    ; a plume already up, so the card opens on a living picture
    ldx #(PUFF_LIFE*2)
@warm:
    phx
    jsr puffs_move
    jsr puffs_emit
    plx
    dex
    bne @warm
    ; every person's first pose
    lda #1
    sta load_now
    ldx #$FFFF
    stx me_look
    jsr me_send
    stz load_now
    ldx #$0002
@st:
    phx
    jsr slot_now
    plx
    inx
    inx
    cpx #10
    bne @st
    jmp canvas_init

.define RGB15(r, g, b) ((r) | ((g) << 5) | ((b) << 10))
; your colours by firelight: first your jacket (whoever's name is on it) half as bright again, or it
; goes brown on brown out here; then green x 7/8, blue x 3/4 for what you're wearing, and half as
; much off your hair, your skin and whatever's on your head: those are you, and stay you
ME_PAL  = pal_buf+256+64
HAT_PAL = ME_PAL+32
warm_me:
    A16
    ldx #$0000
@j:
    lda ME_PAL+10,x             ; 5 and 6: the jacket, its shade
    jsr brighter
    sta ME_PAL+10,x
    inx
    inx
    cpx #4
    bne @j
    ldx #$0002
@c:
    lda ME_PAL,x
    sta tmp0
    and #$7C00
    lsr a
    lsr a
    and #$7C00
    sta tmp1
    lda tmp0
    and #$03E0
    lsr a
    lsr a
    lsr a
    and #$03E0
    cpx #10
    bcc @half
    cpx #32
    bcc @all
@half:
    lsr a
    and #$03E0
    pha
    lda tmp1
    lsr a
    and #$7C00
    sta tmp1
    pla
@all:
    ora tmp1
    sta tmp1                    ; what to take off (green and blue apart: no borrow)
    lda tmp0
    sec
    sbc tmp1
    sta ME_PAL,x
    inx
    inx
    cpx #64
    bne @c
    lda #LINE_OFF               ; the same dark line all round, whoever you are and wherever the
    sta ME_PAL+2                ; fire is; a slate vest and charcoal trousers, nothing a fire
    sta HAT_PAL+2               ; ever was (the sleeves are your sponsor's)
    lda #RGB15(9, 8, 11)
    sta ME_PAL+16
    lda #RGB15(5, 4, 7)
    sta ME_PAL+18
    lda #RGB15(11, 17, 24)
    sta ME_PAL+26
    lda #RGB15(6, 9, 17)
    sta ME_PAL+30
    A8
    lda #1
    sta pal_dirty
    rts

; A16 = a colour: each of its red, green and blue half as much again and a bit, so it's
; lighter and no greyer. Uses tmp0-tmp2 and Y
brighter:
    .a16
    asl a
    sta tmp0                    ; blue at the top, then green, then red
    stz tmp1
    ldy #3
@ch:
    lda tmp0
    xba
    lsr a
    lsr a
    lsr a
    and #$001F
    sta tmp2
    lsr a
    adc tmp2                    ; (carry's the odd half)
    clc
    adc #4
    cmp #32
    bcc :+
    lda #31
:
    pha
    lda tmp1
    asl a
    asl a
    asl a
    asl a
    asl a
    ora $01,s
    sta tmp1
    pla
    lda tmp0
    asl a
    asl a
    asl a
    asl a
    asl a
    sta tmp0
    dey
    bne @ch
    lda tmp1
    rts
    .a8

; turned away from the fire, your front's in the dark and it's your back that glows: the
; rim, its outline and the far outline trade colours. A = x, tmp0 = facing left, X = palette
rim:
    .a16
    ldy tmp0
    bne @l
    cmp #(PIT_X+16)             ; facing right: away once you're past it
    bcs @away
    bra @lit
@l:
    cmp #(PIT_X-15)
    bcc @away
@lit:
    lda pal_buf+28,x
    cmp #$475F
    beq @x
    lda #$475F
    sta pal_buf+28,x
    lda #$08AF
    sta pal_buf+30,x
    lda #$0C22
    bra @one
@away:
    lda pal_buf+28,x
    cmp #$2595
    beq @x
    lda #$2595
    sta pal_buf+28,x
    lda #$0C22
    sta pal_buf+30,x
    lda #$0C89
@one:
    sta pal_buf+2,x
    A8
    lda #1
    sta pal_dirty
    A16
@x:
    rts
rims:
    jsr me_shine
    A16
    lda k_face
    sta tmp0
    ldx #480
    lda fr_x+FR_K
    jsr rim
    A8
    rts

; Sprite palettes 4-7 take the smoke, 0-3 don't. The fire has 0: a flame is its own light, and
; half of it with half of the smoke would be pink. What passes in front of it takes a little of
; its colour instead (fire_veil), and down there the smoke's amber (fire_tone).
haze:
    lda s_ang+1                 ; how far off straight at us, in 8 steps of 8
    sec
    sbc #$40
    bcs :+
    eor #$FF
    inc a
:
    cmp #$80
    bcc :+
    eor #$FF
    inc a
:
    lsr a
    lsr a
    lsr a
    sec
    sbc #6
    eor #$FF
    inc a                       ; 6 - that, 0 to 4
    bpl :+
    lda #$00
:
    cmp #4
    bcc :+
    lda #4
:
    cmp s_near
    beq @x
    bcc @less
    inc s_near
    bra @mix
@less:
    dec s_near
@mix:
    lda s_near
    A16
    and #$0007
    asl a
    tax
    lda f:tone_at,x
    sta $4362                   ; (taken up at the top of the next frame)
    txa
    asl a
    asl a
    asl a
    asl a
    tax
    ldy #$0000
@c:
    lda f:fire_veil,x
    sta pal_buf+256,y
    inx
    inx
    iny
    iny
    cpy #32
    bne @c
    A8
    lda #1
    sta pal_dirty
@x:
    rts
tone_at: .repeat 5, I
    .word .loword(fire_tone) + I*TONE_LEN
.endrepeat
tm_on:  .byte $01, $16, $00     ; one line of it: TM stays as it's put

; Your colours, eight ways from behind the fire (lit full in the face) to in front of it
; (your front in shadow, a rim of light all round you): worked out once, used by p_y.
me_shades:
    A16
    ldx #$0000                  ; where to
    stz tmp7                    ; which way, x 6
@l:
    ldy #$0000
@c:
    phx
    phy
    lda ME_PAL,y
    sta tmp0
    lda a:me_dark,y             ; the shades have multipliers of their own
    and #$00FF
    beq :+
    lda #$0003
:
    clc
    adc tmp7
    cpy #10                     ; (your skin and hair go with your head, which has its own)
    bcc @skin
    cpy #32
    bcc @cloth
    clc
@skin:
    adc #48
@cloth:
    tax
    stz tmp1
    lda tmp0                    ; blue, green, red
    xba
    lsr a
    lsr a
    ldy #$0002
    jsr @part
    lda tmp0
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    ldy #$0001
    jsr @part
    lda tmp0
    ldy #$0000
    jsr @part
    ply
    plx
    lda tmp1
    sta f:$7E0000+ME_PALS,x
    inx
    inx
    iny
    iny
    cpy #64
    bne @c
    lda tmp7
    clc
    adc #6
    sta tmp7
    cmp #48
    bne @l
    lda #$FFFF
    sta me_key
    A8
    rts
    ; a channel (A, low 5 bits) x its multiplier / 64, into the bottom of tmp1
@part:
    .a16
    and #$001F
    sta tmp2
    phx
    sty tmp3
    txa
    clc
    adc tmp3
    tax
    A8
    lda tmp2
    sta WRMPYA
    lda a:me_mul,x
    sta WRMPYB
    nop
    nop
    nop
    A16
    lda RDMPYL
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    cmp #$0020
    bcc :+
    lda #$001F
:
    sta tmp2
    lda tmp1
    asl a
    asl a
    asl a
    asl a
    asl a
    ora tmp2
    sta tmp1
    plx
    rts
    .a8
; which of them are shades: 3, 6, 9 and 15 of your body; of your head the dark of skin, hair and hat
me_dark: .word 0, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 1
         .word 0, 0, 0, 0, 1, 1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0
; red, green, blue of the lit colours, then of their shades, / 64
me_mul: .byte 70, 64, 54,  94, 80, 62
    .byte 69, 64, 55,  88, 76, 62
    .byte 67, 63, 58,  78, 71, 62
    .byte 65, 63, 62,  68, 65, 64
    .byte 63, 61, 63,  62, 60, 64
    .byte 60, 58, 63,  58, 56, 64
    .byte 58, 56, 63,  55, 53, 64
    .byte 57, 55, 63,  53, 51, 64
; the same for your head: you're looking at the fire, so what we see of your face has some of it
; even from out here
    .byte 70, 64, 55,  92, 79, 62
    .byte 69, 64, 56,  86, 76, 61
    .byte 68, 63, 56,  79, 71, 60
    .byte 67, 62, 56,  73, 67, 59
    .byte 66, 61, 57,  68, 63, 59
    .byte 65, 60, 57,  65, 60, 58
    .byte 64, 59, 57,  63, 58, 57
    .byte 64, 59, 57,  62, 57, 57

; the colours the light puts round you: the fire's orange down whichever side of you the fire
; is on, front or back, and nothing down the other
me_shine:
    A16
    lda p_y
    sec
    sbc #134
    bpl :+
    lda #$0000
:
    lsr a
    lsr a
    lsr a
    cmp #$0008
    bcc :+
    lda #$0007
:
    sta tmp0
    ldy #$001E                  ; x 10 into me_rims: the fire's out
    lda f_lvl
    and #$00FF
    cmp #$0003
    bcc @k
    ldy #$0000                  ; it's right behind you, or right in front
    lda p_x
    sec
    sbc #(PIT_X-9)
    cmp #19
    bcc @k
    ldy #$000A                  ; it's at your back
    lda p_x
    cmp #PIT_X
    lda p_face                  ; ($40: you face left)
    bcs @lf
    eor #$0040
@lf:
    and #$0040
    beq @k
    ldy #$0014                  ; it's on the side you face
@k:
    tya
    asl a
    asl a
    asl a
    asl a
    ora tmp0
    cmp me_key
    beq @x
    sta me_key
    lda tmp0
    xba
    lsr a
    lsr a
    tax
    phy
    ldy #$0000
@c:
    lda f:$7E0000+ME_PALS,x
    sta ME_PAL,y
    inx
    inx
    iny
    iny
    cpy #64
    bne @c
    ldx me_who                  ; the back of your head: the fire's if it's behind you, else your hat's, or your hair's
    lda a:crown,x
    and #$00FF
    tay
    lda HAT_PAL,y
    plx
    ldy a:me_rims+4,x
    beq @nc
    lda a:me_rims+4,x
@nc:
    sta HAT_PAL+30
    lda a:me_rims,x
    sta ME_PAL+24
    lda a:me_rims+2,x
    sta ME_PAL+28
    A8
    lda #1
    sta pal_dirty
@x:
    A8
    rts
RIM_HOT  = $1EDF                ; orange
RIM_OFF  = $1843                ; nothing: a thicker line
RIM_DIM  = $2595                ; by the embers
LINE_OFF = $0C22
; the rim behind you (12), the one you face (14), the one on the back of your head: only the fire's
; side of you catches it
me_rims:
    .word RIM_HOT, RIM_HOT, RIM_HOT, 0, 0
    .word RIM_HOT, RIM_OFF, RIM_HOT, 0, 0
    .word RIM_OFF, RIM_HOT, 0, 0, 0
    .word RIM_OFF, RIM_DIM, 0, 0, 0

; the scene's palettes for fire height f_lvl (0-15): BG 2-5, and 7 after them
light:
    lda f_lvl
    A16
    and #$000F
    asl a                       ; x 160 bytes
    asl a
    asl a
    asl a
    asl a
    sta tmp0
    asl a
    asl a
    adc tmp0
    tax
    ldy #$0000
@c:
    lda f:fire_pal,x
    sta pal_buf+64,y
    lda f:fire_pal+2,x
    sta pal_buf+66,y
    lda f:fire_pal+4,x
    sta pal_buf+68,y
    lda f:fire_pal+6,x
    sta pal_buf+70,y
    txa
    clc
    adc #8
    tax
    tya
    clc
    adc #8
    tay
    cpy #128
    bne @c
    ldy #$0000
@d:
    lda f:fire_pal,x
    sta pal_buf+224,y
    inx
    inx
    iny
    iny
    cpy #32
    bne @d
    A8
    lda #1
    sta pal_dirty
    rts

; the ripple's two pointers, a line further on every frame
ripple_set:
    A16
    inc s_ripple
    lda s_ripple
    and #$007F
    asl a
    clc
    adc #.loword(ripple)
    sta hd_tab+1
    clc
    adc #224
    sta hd_tab+4
    A8
    rts

; ------------------------------------------------------------------
; The plume moves every frame; its picture is redrawn in what's left of the frame once
; everyone else is done, and gone on with in the next: wipe the canvas, paint, send it up,
; and when four frames are gone, work out the next one. The ripple and the fire keep it
; moving between.
LEFT_WIPE  = 190                ; lines into the frame (from vblank) too late to start on ...
LEFT_PAINT = 234                ; (to be through with a puff by)
LEFT_SEND  = 198
LEFT_LIST  = 175
LEFT_WHO   = 208
smoke_step:
    jsr ripple_set
    jsr smoke_think
    jsr puffs_move
    jsr puffs_emit
    inc s_tick
    lda s_phase
    asl a
    TAXB
    jmp (.loword(@jobs),x)
@jobs: .word .loword(@wipe), .loword(@paint), .loword(@send), .loword(@list), .loword(@who)
@wipe:
    lda #LEFT_WIPE
    jsr late
    bcs @x
    jsr canvas_clear
    jsr canvas_tops
    inc s_phase
@paint:
    jsr canvas_paint
    ldx s_di
    cpx s_dn
    bcc @x
    ldx #$0000
    stx s_sent
    inc s_phase
@send:
    lda #LEFT_SEND
    jsr late
    bcs @x
    jsr canvas_send
    ldx s_sent
    cpx #64
    bcc @x
    jsr smoke_edges
    inc s_phase
@list:
    lda s_tick
    cmp #4
    bcc @x
    lda #LEFT_LIST
    jsr late
    bcs @x
    jsr smoke_list
    stz s_tick
    inc s_phase
@who:                           ; (and no further: the canvas isn't ours till vblank's had it)
    lda #LEFT_WHO
    jsr late
    bcs @x
    stz s_phase
    jmp smoke_who
@x:
    rts

; its map is one screen wide, so the ripple brings a sliver of one edge in at the other:
; an edge with no smoke of its own is masked
smoke_edges:
    ldx #$0000
    lda f:$7E0000+c_max
    bne :+
    ldx #$0004
:
    txa
    sta WH0
    ldx #$00FF
    lda f:$7E0000+c_max+62
    bne :+
    ldx #$00FB
:
    txa
    sta WH1
    rts

; carry set = the frame's further gone than line A from the start of vblank
late:
    sta tmp0
    stz tmp0+1
    jsr line_now
    .a16
    cmp tmp0
    A8
    rts
; how many lines ago vblank began -> A, 16 bits (any data bank)
line_now:
    .a8
    lda f:STAT78
    lda f:SLHV
    lda f:OPVCT
    xba
    lda f:OPVCT
    and #$01
    xba
    A16
    sec
    sbc #225
    bcs :+
    adc #262
:
    rts
    .a8

; ---- the wind has opinions ----
; s_ang swings after s_goal, slow to start and slow to turn; faster as the night goes on.
smoke_think:
    A16
    lda #TIME_LIMIT
    sec
    sbc g_time                  ; frames played
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    clc
    adc #$0050
    sta s_max
    lda s_shove
    beq @ns
    dec s_shove
@ns:
    lda g_state
    and #$00FF
    cmp #ST_END
    bne @on
    lda #$C000                  ; it's over: straight up the back
    sta s_goal
    jmp @swing
@on:
    lda s_timer
    beq @pick
    dec s_timer
    jmp @go
@pick:
    lda s_mode
    and #$00FF
    cmp #SM_FEINT
    beq @lunge
    cmp #SM_SEEK
    bne @seek
    lda g_time                  ; no tricks for the first fourteen seconds
    cmp #(TIME_LIMIT - 14*60)
    bcs @seek
    A8
    jsr ev_rand
    and #$01
    beq @seek8
    ; a feint: off the other way ...
    lda #SM_FEINT
    sta s_mode
    ldx #42
    stx s_timer
    jsr ev_rand
    and #$01
    sta s_side
    A16
    bra @go
@lunge:
    .a16
    A8                          ; ... and then the lunge
    lda #SM_LUNGE
    sta s_mode
    ldx #55
    stx s_timer
    SFX SFX_WHOOSH
    A16
    bra @go
@seek8:
    A16
@seek:
    A8
    lda #SM_SEEK
    sta s_mode
    lda #130
    jsr ev_range
    A16
    and #$00FF
    clc
    adc #110
    sta s_timer
    A8
    jsr ev_rand                 ; and it aims a touch to one side of you, or the other
    A16
    and #$00FF
    asl a
    asl a
    asl a
    sec
    sbc #$0400
    sta s_lean
@go:
    .a16
    lda s_mode
    and #$00FF
    cmp #SM_AWAY
    beq @swing                  ; (s_goal is where it was sent)
    cmp #SM_FEINT
    bne @you
    lda s_side
    and #$0001
    beq @fl
    lda p_ang
    clc
    adc #$4800
    sta s_goal
    bra @swing
@fl:
    lda p_ang
    sec
    sbc #$4800
    sta s_goal
    bra @swing
@you:
    lda p_ang
    clc
    adc s_lean
    sta s_goal
    lda g_time                  ; the second half: it aims ahead of you
    cmp #(TIME_LIMIT/2)
    bcs @swing
    lda p_vel
    asl a
    asl a
    asl a
    asl a
    clc
    adc s_goal
    sta s_goal
@swing:
    ; wanted speed: the gap / 32, at most s_max (a lunge x2, a shove x5)
    lda s_max
    sta tmp1
    lda s_mode
    and #$00FF
    cmp #SM_LUNGE
    bne @nl
    asl tmp1
@nl:
    cmp #SM_AWAY
    bne @na
    lda #$0400
    sta tmp1
@na:
    lda s_goal
    sec
    sbc s_ang
    bmi @neg
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    cmp tmp1
    bcc @want
    lda tmp1
    bra @want
@neg:
    eor #$FFFF
    inc a
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    cmp tmp1
    bcc @n2
    lda tmp1
@n2:
    eor #$FFFF
    inc a
@want:
    sec
    sbc s_vel                   ; an eighth of the way there each frame
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    clc
    adc s_vel
    sta s_vel
    clc
    adc s_ang
    sta s_ang
    ; the wind that blows a puff through your head if you stand there
    xba
    and #$00FF
    asl a
    tax
    lda a:geo_vx,x
    sta wv_x
    lda a:geo_vy,x
    ldy f_lvl-1                 ; (high byte)
    cpy #$0500
    bcs @air
    ldy f_low-1
    cpy #$0100
    bcc @air
    lda frame                   ; the fire's down to nothing: no wind, it goes up in a curl
    and #$0040
    lsr a
    lsr a
    sec
    sbc #8
    sta wv_x
    lda #$FFE4
@air:
    sta wv_y
    jsr sixteenth               ; past you it hardly goes on: 5/16 of the wind
    sta wd_y
    asl a
    asl a
    adc wd_y
    sta wd_y
    lda wv_x
    jsr sixteenth
    sta wd_x
    asl a
    asl a
    adc wd_x
    sta wd_x
    A8
    rts

; every puff drifts, bends to the wind, and slows and climbs once it's past you
puffs_move:
    jsr smoke_over
    A16
    lda #$0001
    bcc :+
    inc a                       ; (the last second: twice as fast, so it's gone before the card)
:
    sta tmp6
    ldx #$0000
@p:
    lda q_age,x
    jeq @next
    clc
    adc tmp6
    cmp #PUFF_LIFE
    bcc @live
    stz q_age,x
    jmp @next
@live:
    sta q_age,x
    cmp #30                     ; coming at us it looms: it swells twice as fast
    bcs @grown
    lda q_y,x
    cmp #(131*64)
    bcc @grown
    inc q_age,x
@grown:
    lda q_x,x
    clc
    adc q_vx,x
    sta q_x,x
    lda q_y,x
    clc
    adc q_vy,x
    sta q_y,x
    txa                         ; steer every other frame, odd and even puffs in turn
    lsr a
    eor frame
    lsr a
    jcs @next
    lda s_shove
    jne @hard
    lda q_age,x
    cmp #46
    bcs @past
    lda wv_x
    sec
    sbc q_vx,x
    jsr sixteenth
    adc q_vx,x
    sta q_vx,x
    lda wv_y
    sec
    sbc q_vy,x
    jsr sixteenth
    adc q_vy,x
    sta q_vy,x
    lda q_y,x                   ; it never comes down to the ground: it rolls up off the
    cmp #(147*64)               ; ring's heat, and out to the sides
    jcc @next
    lda #$FFD0
    sec
    sbc q_vy,x
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    clc
    adc q_vy,x
    sta q_vy,x
    txa
    and #$0002
    beq @lf
    lda q_vx,x
    clc
    adc #4
    bra @sd
@lf:
    lda q_vx,x
    sec
    sbc #4
@sd:
    sta q_vx,x
    bra @next
@past:
    lda wd_x
    sec
    sbc q_vx,x
    jsr sixteenth
    adc q_vx,x
    sta q_vx,x
    lda wd_y
    sec
    sbc q_vy,x
    jsr sixteenth
    adc q_vy,x
    sta q_vy,x
@up:
    lda q_vy,x
    sec
    sbc #4
    sta q_vy,x
    bra @next
@hard:
    lda wv_x                    ; I HATE WHITE RABBITS: the whole plume goes
    asl a
    sec
    sbc q_vx,x
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    clc
    adc q_vx,x
    sta q_vx,x
    lda wv_y
    sec
    sbc q_vy,x
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    clc
    adc q_vy,x
    sta q_vy,x
@next:
    inx
    inx
    cpx #(NP*2)
    jne @p
    A8
    rts

; carry set = the night's all but over: no more smoke
smoke_over:
    lda g_state
    cmp #ST_END
    bne @no
    lda #SMOKE_GONE
    cmp g_timer                 ; (g_timer < 256 by then)
    lda g_timer+1
    bne @no
    rts
@no:
    clc
    rts
SMOKE_GONE = 56

; signed A16 / 16, carry clear on the way out
sixteenth:
    .a16
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    clc
    rts
    .a8

; new puffs off the flames in fours: a clump, a gap, a clump
puffs_emit:
    jsr smoke_over
    bcs @x0
    lda s_emit
    beq @now
    dec s_emit
@x0:
    rts
@now:
    ldx #$0004
    lda s_lump
    inc a
    and #$03
    sta s_lump
    bne @w
    ldx #$000E
@w:
    stx s_emit
    lda f_low
    bne @wisp
    ldx s_next
    jsr nt_rand
    A16
    lda n_seed
    and #$01FF                  ; +-4 px
    sec
    sbc #$0100
    clc
    adc #(PIT_X*64)
    sta q_x,x
    lda #((PIT_Y-32)*64)
    sta q_y,x
    lda n_seed                  ; tossed about, so the plume comes in lumps
    lsr a
    lsr a
    lsr a
    and #$003F
    sec
    sbc #$0020
    clc
    adc wv_x
    sta q_vx,x
    lda n_seed+1
    and #$001F
    sec
    sbc #$0018                  ; a little lift to start with
    clc
    adc wv_y
    sta q_vy,x
    txa                         ; every other one starts out bigger (and dies younger)
    and #$0002
    asl a
    asl a
    inc a
@born:
    sta q_age,x
    inx
    inx
    cpx #(NP*2)
    bne @n
    ldx #$0000
@n:
    stx s_next
    A8
@x:
    rts
@wisp:                          ; the last of it, off the logs
    lda f_lvl
    cmp #3
    bcs @x
    lda #18
    sta s_emit
    ldx s_next
    A16
    lda #((PIT_X-5)*64)
    sta q_x,x
    lda #((PIT_Y-6)*64)
    sta q_y,x
    lda #$0000
    sta q_vx,x
    lda #$FFE8
    sta q_vy,x
    lda #$0001
    bra @born
    .a8

; ---- the painter ----
; The smoke is a real picture: 22 drawings of billows, each at four shifts, painted one over
; another into 32 columns of WRAM, 8 pixels wide and 128 rows tall, a word (two planes) a row.
; A column's strip of VRAM is shorter than the screen, so it sits wherever that column's
; smoke is (c_topy), and the column's map follows it.

; fixed-source DMA of zeros into WRAM $7E:X, Y bytes (channel 1)
wram_zero:
    stx WMADDL
    stz WMADDH
    lda #$08
    sta $4310
    lda #<WMDATA
    sta $4311
    ldx #.loword(zero2)
    stx $4312
    lda #^zero2
    sta $4314
    sty $4315
    lda #$02
    sta MDMAEN
    rts

.macro BANK7E
    phb
    lda #$7E
    pha
    plb
.endmacro

canvas_init:
    ldx #CANV
    ldy #$2000
    jsr wram_zero
    BANK7E
    A16
    ldx #62
@c:
    lda f:st_top,x
    sta a:c_topy,x
    jsr col_place
    lda #$7FFF
    sta a:c_min,x
    sta a:c_omin,x
    stz a:c_max,x
    stz a:c_omax,x
    stz a:c_full,x
    dex
    dex
    bpl @c
    lda #64
    sta s_sent
    stz s_dn
    stz s_di
    lda #LEFT_PAINT
    sta s_late
    stz s_tick
    A8
    lda #$03
    sta s_phase
    plb
    jmp canvas_first

; colp for column X (x2) from its c_topy
col_place:
    .a16
    txa
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a                       ; x 256
    clc
    adc #CANV
    sec
    sbc a:c_topy,x
    sbc a:c_topy,x              ; (never borrows)
    sta a:colp,x
    rts
    .a8

; where every puff will be when it's seen, what it looks like, far to near; and the rows
; each column will need
smoke_list:
    BANK7E
    A16
    ldx #62
@o:
    lda a:c_min,x
    sta a:c_omin,x
    lda a:c_max,x
    sta a:c_omax,x
    lda #$7FFF
    sta a:c_min,x
    stz a:c_max,x
    dex
    dex
    bpl @o
    stz s_dn
    stz s_di
    ldx #$0000
@p:
    lda q_age,x
    jeq @next
    asl a
    tay                         ; age x2
    lsr a
    lsr a
    lsr a
    and #$FFFE
    sta tmp7                    ; how old, x2
    txa
    and #$0002
    beq @one
    lda #PF_AGES*2
@one:
    clc
    adc tmp7
    sta tmp1                    ; which drawing, x2
    lda q_vx,x                  ; it'll be on show four frames from now
    asl a
    asl a
    clc
    adc q_x,x
    jsr by64
    sta tmp2                    ; its middle
    lda q_vy,x
    asl a
    asl a
    clc
    adc q_y,x
    jsr by64
    stx tmp4
    tyx
    sta tmp3
    sec                         ; (coming at us it isn't as far up off its place)
    sbc #128
    bpl :+
    lda #$0000
:
    sec
    sbc f:pf_lift,x
    bmi :+
    lda #$0000
:
    clc
    adc tmp3
    sta tmp3
    ldx tmp1
    sec
    sbc f:pf_ay,x
    sta tmp6                    ; top
    jmi @skip
    clc
    adc f:pf_h,x
    cmp #225
    jcs @skip
    sta tmp5                    ; bottom
    ldy s_dn
    lda tmp6
    sta a:d_y,y
    lda f:pf_cost,x
    sta a:d_cost,y
    lda tmp2
    sta a:d_cx,y
    sec
    sbc f:pf_ax,x
    and #$FFFE
    sta a:d_x,y
    sta tmp0
    ; the columns it touches
    clc
    adc f:pf_w,x
    dec a
    jmi @skip                   ; off the left
    cmp #256
    bcc @r
    lda #255
@r:
    lsr a
    lsr a
    lsr a
    asl a
    sta tmp2                    ; last column, x2
    lda tmp0
    bpl @l
    lda #$0000
@l:
    cmp #256
    jcs @skip
    lsr a
    lsr a
    lsr a
    asl a
    tax
@col:
    lda tmp6
    cmp a:c_min,x
    bcs @c1
    sta a:c_min,x
@c1:
    lda tmp5
    cmp a:c_max,x
    bcc @c2
    sta a:c_max,x
@c2:
    cpx tmp2
    inx
    inx
    bcc @col
    ; its runs, at this shift
    lda tmp0
    and #$0006
    sta tmp0
    lda tmp1
    asl a
    asl a
    adc tmp0
    tax
    lda f:pf_ptr,x
    sta a:d_p,y
    lda tmp3
    sta a:d_cy,y
    ; into its place: the lower it is, the nearer
    tyx
@in:
    cpx #$0000
    beq @here
    ldy a:s_ord-2,x
    lda a:d_cy,y
    cmp tmp3
    bcc @here
    tya
    sta a:s_ord,x
    dex
    dex
    bra @in
@here:
    lda s_dn
    sta a:s_ord,x
    inc s_dn
    inc s_dn
@skip:
    ldx tmp4
@next:
    inx
    inx
    cpx #(NP*2)
    jne @p
    A8
    plb
    rts

; what was painted last round, wiped
canvas_clear:
    lda #$08
    sta $4310
    lda #<WMDATA
    sta $4311
    ldx #.loword(zero2)
    stx $4312
    lda #^zero2
    sta $4314
    stz WMADDH
    ldx #62
@c:
    A16
    lda f:$7E0000+c_omax,x
    sec
    sbc f:$7E0000+c_omin,x
    beq @n
    bmi @n
    asl a
    sta $4315
    lda f:$7E0000+c_omin,x
    asl a
    clc
    adc f:$7E0000+colp,x
    sta WMADDL
    A8
    lda #$02
    sta MDMAEN
@n:
    dex
    dex
    bpl @c
    A8
    rts

; a strip that no longer covers its column's smoke moves
canvas_tops:
    BANK7E
    A16
    stz s_clip
    ldx #62
@c:
    lda a:c_max,x
    beq @n
    lda a:c_min,x
    cmp a:c_topy,x
    bcc @move
    lda a:c_topy,x
    clc
    adc f:st_px,x
    cmp a:c_max,x
    bcs @n
@move:
    ; a row to spare above if there's room for it
    lda a:c_min,x
    and #$FFF8
    sec
    sbc #8
    bpl @t
    lda #$0000
@t:
    sta tmp0
    clc
    adc f:st_px,x
    cmp a:c_max,x
    bcs @ok
    lda a:c_max,x               ; tight: the bottom matters most, it's where people are
    clc
    adc #7
    and #$FFF8
    sec
    sbc f:st_px,x
    sta tmp0
    cmp a:c_min,x
    bcc @ok
    beq @ok
    inc s_clip
@ok:
    lda #224
    sec
    sbc f:st_px,x
    cmp tmp0
    bcs @lo
    sta tmp0
@lo:
    lda tmp0
    sta a:c_topy,x
    jsr col_place
    inc a:c_full,x
@n:
    dex
    dex
    bpl @c
    A8
    plb
    rts

; paints puffs, far to near, for as long as there's time
canvas_paint:
    BANK7E
    A16
cp_puff:
    ldy s_di
    cpy s_dn
    jcs cp_x
    lda a:s_ord,y
    tay
    A8
    jsr line_now
    .a16
    clc
    adc a:d_cost,y
    cmp s_late
    jcs cp_x
    lda a:d_x,y
    jsr by8
    asl a
    sta tmp0                    ; its first column, x2 (may be off the left)
    lda a:d_y,y
    sta tmp1
    ldx a:d_p,y
    lda s_clip
    bne cp_care
cp_run:
    lda a:0,x
    bmi cp_done
    and #$00FF
    clc
    adc tmp0
    cmp #64
    bcs painted
    tay
    lda a:1,x
    and #$00FF
    adc tmp1
    asl a
    adc a:colp,y
    tay
    lda a:2,x
    clc
    adc #.loword(painters)
    sta tmp3
    jmp (tmp3)
painted:
    txa
    clc
    adc a:4,x
    tax
    bra cp_run
cp_done:
    inc s_di
    inc s_di
    bra cp_puff
cp_x:
    A8
    plb
    rts
    ; the same, leaving out what's above its strip
cp_care:
    .a16
    lda a:0,x
    bmi cp_done
    and #$00FF
    clc
    adc tmp0
    cmp #64
    bcs cp_c1
    tay
    lda a:1,x
    and #$00FF
    adc tmp1
    cmp a:c_topy,y
    bcc cp_c1
    asl a
    adc a:colp,y
    tay
    lda a:4,x                   ; (row by row: it's rare)
    sec
    sbc #6
    lsr a
    sta tmp2
    lda a:2,x
    cmp #PF_MASKED*12
    phx
    bcs cp_c3
    lsr tmp2
cp_c2:
    lda a:0,y
    and a:6,x
    ora a:8,x
    sta a:0,y
    iny
    iny
    inx
    inx
    inx
    inx
    dec tmp2
    bne cp_c2
    bra cp_c4
cp_c3:
    lda a:6,x
    sta a:0,y
    iny
    iny
    inx
    inx
    dec tmp2
    bne cp_c3
cp_c4:
    plx
cp_c1:
    txa
    clc
    adc a:4,x
    tax
    bra cp_care

; X = a run (its rows from +6), Y = where they go: jumped into, so many rows from the end
painters:
.repeat PF_MASKED, I
    lda a:0+(PF_MASKED-1-I)*2,y
    and a:6+(PF_MASKED-1-I)*4,x
    ora a:8+(PF_MASKED-1-I)*4,x
    sta a:0+(PF_MASKED-1-I)*2,y
.endrepeat
    jmp painted
.repeat PF_SOLID, I
    lda a:6+(PF_SOLID-1-I)*2,x
    sta a:0+(PF_SOLID-1-I)*2,y
.endrepeat
    jmp painted
    .a8

by8:
    .a16
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    rts
    .a8

; column X's map, for its strip where it is now: 28 rows of the 72 in col_maps, down $4C00
col_queue:
    .a16
    lda #$0000
    sta f:$7E0000+c_full,x
    ldy dmaq_len
    txa
    lsr a
    adc #FIRE_BG1MAP
    sta dmaq,y
    lda f:$7E0000+c_topy,x
    lsr a
    lsr a
    sta tmp0
    lda f:col_map,x
    sec
    sbc tmp0
    sta dmaq+2,y
    lda #56
    sta dmaq+5,y
    A8
    lda #^col_maps
    sta dmaq+4,y
    lda #$81
    sta dmaq+7,y
    A16
    tya
    clc
    adc #8
    sta dmaq_len
    rts
    .a8

; the first picture, painted and sent up while the screen's still dark ...
canvas_first:
    jsr smoke_list
    jsr canvas_tops
    ldx #$7FFF                  ; (all the time in the world)
    stx s_late
    jsr canvas_paint
    ldx #LEFT_PAINT
    stx s_late
    jsr haze
    jsr rims
    lda #$85
    sta VMAIN
    lda #$01
    sta $4310
    lda #<VMDATAL
    sta $4311
    lda #$7E
    sta $4314
    A16
    ldx #62
@c:
    lda f:st_remap,x
    sta VMADDL
    lda f:$7E0000+c_topy,x
    asl a
    adc f:$7E0000+colp,x
    sta $4312
    lda f:st_px,x
    asl a
    sta $4315
    A8
    lda #$02
    sta MDMAEN
    A16
    dex
    dex
    bpl @c
    A8
    lda #$80
    sta VMAIN
    jmp smoke_edges

; ... and, once the card's gone, the maps of the columns that moved for it
canvas_show:
    A16
    ldx #62
@c:
    lda f:$7E0000+c_full,x
    beq @n
    lda dmaq_len
    cmp #(8*20)
    bcs @x                      ; (canvas_send does what's left)
    jsr col_queue
@n:
    dex
    dex
    bpl @c
@x:
    A8
    lda #$03                    ; the smoke shows between WH0 and WH1 (smoke_edges);
                                ; not before the sign: B there leaves for good
    sta W12SEL
    stz WBGLOG
    lda #$01
    sta TSW
    sta ts_sh
    rts

; columns up to VRAM: what's painted now or was before, as many as this vblank has room for,
; going on from s_sent. VMAIN's address remapping and steps of 32 words walk down a strip a
; pixel row at a time, through planes 0 and 1 only.
SEND_ROOM = 4900                ; bytes a frame, with each transfer's own fuss as 90
canvas_send:
    A16
    lda #SEND_ROOM
    sta tmp7
    lda pal_dirty               ; less whatever else is going up
    and #$00FF
    beq @np
    lda #(SEND_ROOM - 600)
    sta tmp7
@np:
    lda txt_dirty
    and #$00FF
    beq @nt
    lda tmp7
    sec
    sbc #2150
    sta tmp7
@nt:
    ldy dmaq_len
    beq @go
@q0:
    tya
    sec
    sbc #8
    tay
    lda tmp7
    sbc dmaq+5,y
    sbc #90
    sta tmp7
    cpy #$0000
    bne @q0
@go:
    ldx s_sent
@c:
    cpx #64
    jcs @x
    lda f:$7E0000+c_full,x
    bne @all
    lda f:$7E0000+c_min,x
    cmp f:$7E0000+c_omin,x
    bcc @a
    lda f:$7E0000+c_omin,x
@a:
    sec
    sbc f:$7E0000+c_topy,x
    bpl @a1
    lda #$0000
@a1:
    sta tmp0                    ; first row
    lda f:$7E0000+c_max,x
    cmp f:$7E0000+c_omax,x
    bcs @b
    lda f:$7E0000+c_omax,x
@b:
    sec
    sbc f:$7E0000+c_topy,x
    cmp f:st_px,x
    bcc @b1
    beq @b1
    jmi @n
    lda f:st_px,x
@b1:
    sec
    sbc tmp0
    jeq @n
    jmi @n
    bra @size
@all:
    stz tmp0
    lda f:st_px,x
@size:
    asl a
    sta tmp1                    ; bytes
    lda tmp7
    sec
    sbc tmp1
    sbc #90
    jmi @x
    sta tmp7
    ldy dmaq_len
    cpy #(8*22)
    jcs @x
    lda tmp0                    ; where to: 32 words a pixel row
    asl a
    asl a
    asl a
    asl a
    asl a
    adc f:st_remap,x
    sta dmaq,y
    lda tmp0                    ; from: this column's canvas
    clc
    adc f:$7E0000+c_topy,x
    asl a
    adc f:$7E0000+colp,x
    sta dmaq+2,y
    lda tmp1
    sta dmaq+5,y
    A8
    lda #$7E
    sta dmaq+4,y
    lda #$85
    sta dmaq+7,y
    A16
    lda f:$7E0000+c_full,x
    beq @q
    tya
    clc
    adc #8
    sta dmaq_len
    jsr col_queue
    ldy dmaq_len
    tya
    sec
    sbc #8                      ; (counted below)
    tay
    lda tmp7
    sec
    sbc #146
    sta tmp7
@q:
    tya
    clc
    adc #8
    sta dmaq_len
@n:
    inx
    inx
    jmp @c
@x:
    stx s_sent
    A8
    rts
col_map: .repeat 32, I
    .word .loword(col_maps) + I*144 + 56
.endrepeat
; the remapped address of a strip's planes 0 and 1: ccccc is the tile's column, x2
st_remap: .repeat 32, I
    .if I >= 8 .and I < 24
    .word STRIP_A + (I-8)*2
    .else
    .word STRIP_B + ((I & 7) | ((I >> 1) & 8))*2
    .endif
.endrepeat

; how many of a ring of spots round (tmp0, tmp1) have smoke painted on them -> A. X = the
; spots (words: across, down), up to $8000. It looks at the canvas that's just gone up, so
; what chokes is what you see, and only that.
smoke_on:
    phb
    lda #$7E
    pha
    plb
    A16
    stz tmp2
@p:
    lda f:$850000,x
    cmp #$8000
    beq @x
    clc
    adc tmp0
    cmp #256
    bcs @n
    sta tmp3
    lda f:$850002,x
    clc
    adc tmp1
    sta tmp4
    phx
    lda tmp3
    lsr a
    lsr a
    lsr a
    asl a
    tax                         ; its column
    lda tmp4
    cmp a:c_topy,x              ; inside the strip that shows it?
    bcc @out
    sec
    sbc a:c_topy,x
    cmp f:st_px,x
    bcs @out
    lda tmp4
    asl a
    adc a:colp,x
    tay
    lda tmp3
    and #$0007
    asl a
    tax
    lda a:0,y
    and f:bit_at,x
    beq @out
    inc tmp2
@out:
    plx
@n:
    inx
    inx
    inx
    inx
    bra @p
@x:
    A8
    plb
    lda tmp2
    rts
.assert ^smoke_on = $85, error, "ev_fire: smoke_on reads its spots from bank $85"
bit_at: .word $8080, $4040, $2020, $1010, $0808, $0404, $0202, $0101

; who's in it: you, by how much of your face it covers, then every friend
smoke_who:
    lda p_size
    asl a
    TAXB
    A16
    lda p_x
    sta tmp0
    lda p_y
    sec
    sbc a:face_up,x
    sta tmp1
    A8
    ldx #.loword(my_face)
    jsr smoke_on
    sta p_smoke
    ldy #$0000
@f:
    phy
    A16
    lda fr_x,y
    sta tmp0
    lda fr_y,y
    sec
    sbc #30
    sta tmp1
    A8
    ldx #.loword(a_face)
    jsr smoke_on
    ply
    cmp #3
    bcc @clear
    lda fr_smk,y
    inc a
    beq @n
    bra @put
@clear:
    lda #$00
@put:
    sta fr_smk,y
@n:
    iny
    iny
    cpy #8
    bne @f
    rts
face_up: .word 35, 32, 29       ; by your size: the middle of your face above your feet
my_face: .word $FFFA,$FFFA, $FFFE,$FFFA, 2,$FFFA, 6,$FFFA
         .word $FFFA,0,     $FFFE,0,     2,0,     6,0
         .word $FFFA,6,     $FFFE,6,     2,6,     6,6
         .word $8000
a_face:  .word $FFFC,$FFFD, 4,$FFFD, $FFFC,4, 4,4, $8000

; the night's dice (n_seed): A8 = 0-255, and 0 to A-1. EV_SEED's are the wind's, and how often
; those are thrown depends on you
nt_rand:
    lda #$00
nt_range:
    A16
    pha
    lda EV_SEED
    pha
    lda n_seed
    sta EV_SEED
    A8
    lda $03,s
    beq @r
    jsr ev_range
    bra @k
@r:
    jsr ev_rand
@k:
    sta $03,s
    A16
    lda EV_SEED
    sta n_seed
    pla
    sta EV_SEED
    pla
    A8
    rts

zero2: .word 0

.include "fire_tab.inc"
.include "fire_puff.inc"
col_maps: .incbin "fire_cols.bin"
fz_map: .incbin "fire_map.lz"

fire_spr_pal: .incbin "fire_spr_pal.bin"
smoke_pal = fire_pal + 16*160
geo:         .incbin "fire_geo.bin"
geo_x  = geo                    ; 1024: the walk
geo_y  = geo + 1024
geo_ox = geo + 2048             ; 256: K's round
geo_oy = geo + 2304
geo_mx = geo + 2560             ; 256: where the marshmallow hangs
geo_my = geo + 2816
geo_mn = geo + 3072
geo_vx = geo + 3328             ; 256 words: the wind
geo_vy = geo + 3840
geo_hx = geo + 4352             ; 256: where the hot coals flare (left edge, top)
geo_hy = geo + 4608
; the ripple: 128 lines of BG1 scroll, and 224 more so any start works
ripple: .incbin "fire_ripple.bin"
