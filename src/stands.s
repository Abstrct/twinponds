; The cast, whole: on the medal stands, the boards, the menus (tools/stands.py). A figure
; is 32x48, streamed into its slot's 24 tiles when its pose changes; the slot is its sprite palette.
.p816
.smart -
.include "globals.inc"
.include "screens.inc"

.global stand_put, stand_palette, metal, stand_reset, hero_palette
.global stand_kind, cast_base, gang_who, hero_at, st_sent, st_frame
.import player_who, head_palette
.global ms_medal_g
.import MEDAL_TILE

SLOT_TILE = 96                  ; the figures' room, from cast_base: rows 6 on
POSES = 7
SENDS = 2                       ; figures a frame, at most

.segment "BSS"
cast_base: .res 2               ; first tile of the odds and ends (the medal), and the slots after them
st_has:    .res 8               ; what's in each slot: who * 7 + pose ($FF nothing)
st_n:      .res 2
st_x:      .res 2
st_y:      .res 2
st_t:      .res 2
st_i:      .res 2
st_frame:  .res 1
st_sent:   .res 1
gang_who:  .res 8               ; who's behind $80 + n (the menus' own dancers)

.segment "HERO3"
.assert .loword(*) = $8000, error, "HERO3 starts its bank"
hero_head1:   .incbin "hero_head1.bin"
stand_pal:    .incbin "stand_pal.bin"
hero_pal:     .incbin "hero_pal.bin"
stand_pieces: .incbin "stand_pieces.bin"
stand_medal:  .incbin "stand_medal.bin"
stand_kind:   .incbin "stand_kind.bin"       ; cheer * 2 + shorts
hero_at:      .incbin "hero_at.bin"
.segment "GFX_HERO"
hero_body0:   .incbin "hero_body0.bin"
.segment "HERO1"
hero_body1:   .incbin "hero_body1.bin"
.segment "HERO2"
hero_head0:   .incbin "hero_head0.bin"
.global hero_body0, hero_body1, hero_head0, hero_head1
.segment "HEAD0_CER"
stand0: .incbin "stand0.bin"
.segment "HEAD1_CER"
stand1: .incbin "stand1.bin"
.segment "HEAD2_CER"
stand2: .incbin "stand2.bin"
.segment "HEAD3_CER"
stand3: .incbin "stand3.bin"
.assert .loword(stand0) = $8000 && .loword(stand1) = $8000 && .loword(stand2) = $8000 && .loword(stand3) = $8000, error, "the figures start their banks"
.assert .loword(hero_body0) = $8000 && .loword(hero_body1) = $8000 && .loword(hero_head0) = $8000, error, "the winner starts a bank"

.segment "FACE0"
card_face0: .incbin "card_face0.bin"
.segment "FACE1"
card_face1: .incbin "card_face1.bin"
card_pal:   .incbin "card_pal.bin"
.assert .loword(card_face0) = $8000 && .loword(card_face1) = $8000, error, "the faces start their banks"

.segment "HERO3"
.a8
.i16
stand_bank: .byte ^stand0, ^stand1, ^stand2, ^stand3
slot_tile:  .word 96, 100, 104, 108, 192, 196, 200, 204
gang_shirt: .byte 0, 8, 3, 1, 5, 2, 7, 6
.assert SLOT_TILE = 96, error, "slot_tile"

; nothing's in the slots (a screen has just loaded its tiles)
stand_reset:
    lda #$FF
    ldx #$0007
@s:
    sta st_has,x
    dex
    bpl @s
    stz st_sent
    rtl

; A = player, or $80 + n one of the gang -> A = who. Keeps X, Y
whose:
    cmp #$80
    bcs @gang
    jsl player_who
    rts
@gang:
    phx
    and #$07
    TAXB
    lda gang_who,x
    plx
    rts

; stand_put: A = player (or $80 + n), tmp0 = pose (0-3 cheering, 4 a shrug, 5 6 shoulder to shoulder),
; tmp3 = medal (0-2, $FF none), tmp5 = attributes (the palette is the slot), spr_x / spr_y = where the feet are
stand_put:
    jsr whose
    A16
    and #$00FF
    sta st_t
    asl a
    asl a
    asl a
    sec
    sbc st_t                    ; who * 7
    sta st_t
    lda tmp0
    and #$00FF
    clc
    adc st_t
    sta st_n
    lda spr_x
    sta st_x
    lda spr_y
    sta st_y
    A8
    lda tmp5
    lsr a
    and #$07
    TAXB
    lda st_n
    cmp st_has,x
    beq @have
    lda frame                   ; so many a frame
    cmp st_frame
    beq @same
    sta st_frame
    stz st_sent
@same:
    lda st_sent
    cmp #SENDS
    bcs @old
    inc st_sent
    lda st_n
    sta st_has,x
    jsr stand_send
    bra @have
@old:
    lda st_has,x                ; not this time: their last pose will do, if it's them
    sec
    sbc st_t
    cmp #POSES
    bcc @last
    rtl
@last:
    lda st_has,x
    sta st_n
@have:
    A16
    txa
    asl a
    tax
    lda f:slot_tile,x
    clc
    adc cast_base
    sta st_t                    ; their first tile
    A8
    lda tmp3
    bmi @body
    ; the medal first (in front), hung from the shoulders
    A16
    lda st_n
    asl a
    tax
    lda f:stand_medal,x
    pha
    and #$00FF
    cmp #$0080
    bcc @pos
    ora #$FF00
@pos:
    clc
    adc st_x
    sta spr_x
    pla
    xba
    and #$00FF
    eor #$FFFF
    sec
    adc st_y
    sta spr_y
    lda #.loword(ms_medal_g)
    sta ptr1
    lda #MEDAL_TILE
    clc
    adc cast_base
    sta tmp6
    A8
    lda #^ms_medal_g
    sta ptr1+2
    lda tmp5
    pha
    jsl oam_meta
    pla
    sta tmp5
@body:
    A16
    lda st_n                    ; * 16
    asl a
    asl a
    asl a
    asl a
    sta st_i
    A8
    lda tmp5
    sta spr_attr
@p:
    ldx st_i
    lda f:stand_pieces,x
    cmp #$FF
    beq @x
    pha
    and #$01
    sta spr_size
    pla
    A16
    and #$00FF
    pha
    and #$0006                  ; column * 2
    asl a
    asl a                       ; ...* 8
    clc
    adc st_x
    sec
    sbc #16
    sta spr_x
    pla
    pha
    and #$0038                  ; row * 8
    clc
    adc st_y
    sec
    sbc #46
    sta spr_y
    lda 1,s
    and #$0038
    asl a                       ; row * 16
    sta spr_tile
    pla
    and #$0006
    lsr a
    ora spr_tile
    clc
    adc st_t
    sta spr_tile
    A8
    jsl oam_put
    ldx st_i
    inx
    stx st_i
    bra @p
@x:
    rtl

; A = who * 7 + pose, X = slot: six rows of four tiles, next blank. Keeps X
stand_send:
    phx
    ldy #$0000
@b:
    cmp #(6*POSES)
    bcc @in
    sbc #(6*POSES)
    iny
    bra @b
@in:
    sta tmp1
    asl a
    adc tmp1
    ora #$80                    ; * 768 from the bank's start
    sta ptr0+1
    stz ptr0
    phx
    tyx
    lda f:stand_bank,x
    sta ptr0+2
    plx
    A16
    txa
    asl a
    tax
    lda f:slot_tile,x
    clc
    adc cast_base
    asl a
    asl a
    asl a
    asl a
    clc
    adc #VRAM_OBJTILES
    tax
    lda #128
    sta tmp0
    A8
    ldy #$0006
@r:
    lda #$80
    jsl dma_queue
    A16
    lda ptr0
    clc
    adc #128
    sta ptr0
    txa
    clc
    adc #256                    ; the next row of tiles
    tax
    A8
    dey
    bne @r
    plx
    rts

; A = player (or $80 + n), Y = sprite palette 0-7: a figure's colours, a sponsor's jersey on it
stand_palette:
    ldx #$0000
    bra pal_go
; ...and the big winner's (cards.s hero_load), whose head is a sprite of its own
hero_palette:
    ldx #.loword(hero_pal - stand_pal)
pal_go:
    stx tmp1
    sta tmp4
    jsr whose
    A16
    and #$00FF
    asl a
    asl a
    asl a
    asl a
    asl a
    clc
    adc tmp1
    tax
    tya
    and #$0007
    asl a
    asl a
    asl a
    asl a
    asl a
    tay
    phy
    lda #16
    sta tmp0
@c:
    lda f:stand_pal,x
    sta pal_buf+256,y
    inx
    inx
    iny
    iny
    dec tmp0
    bne @c
    A8
    lda tmp4
    bmi @gang
    jsl player_offset
    lda players+PL_SPONSOR,x
    bra @shirt
@gang:
    and #$07
    TAXB
    lda f:gang_shirt,x
@shirt:
    A16
    and #$00FF
    sta tmp0
    asl a
    adc tmp0
    asl a
    tax
    ply
    lda f:jerseys,x
    sta pal_buf+256+10,y
    lda f:jerseys+2,x
    sta pal_buf+256+12,y
    lda f:jerseys+4,x
    sta pal_buf+256+14,y
    A8
    lda #$01
    sta pal_dirty
    rtl

; A = medal (0 gold, 1 silver, 2 bronze, anything else gold), Y = sprite palette: what the medal's made of
metal:
    cmp #$03
    bcc @m
    lda #$00
@m:
    A16
    and #$00FF
    asl a
    asl a
    tax
    tya
    and #$0007
    asl a
    asl a
    asl a
    asl a
    asl a
    tay
    lda f:metals,x
    sta pal_buf+256+24,y
    lda f:metals+2,x
    sta pal_buf+256+26,y
    A8
    lda #$01
    sta pal_dirty
    rtl
metals: .word (31 | (26 << 5) | (4 << 10)), (21 | (15 << 5) | (2 << 10))
        .word (26 | (28 << 5) | (31 << 10)), (15 | (17 << 5) | (23 << 10))
        .word (28 | (17 << 5) | (10 << 10)), (19 | (9 << 5) | (5 << 10))

; ------------------------------------------------------------------
; Whose go it is, on the cards: their face, in a photo pinned to the sign
; before a turn and to the result after it (tools/stands.py), the event itself behind them. Cards hide the event's sprites, so
; there's only this; what it borrows (16 tiles, a palette, the sprite list) is kept and put back.
FACE_TILE = 0                   ; one face at a time: four tiles by four
FACE_PAL  = 3
.export face_open, face_result, face_close, face_tick
.import n_buf, glow_pal
face_vram = n_buf               ; 512   (the album's and the ceremony's: neither is ever on
face_oam  = n_buf + 512         ; 544    at the same time as an event's card)
face_cols = glow_pal            ; 32
.segment "BSS"
face_on:   .res 1               ; 1 = up
face_t:    .res 1
face_src:  .res 3               ; their four faces
face_kind: .res 1               ; 0 waiting, 1 a good one, 2 a bad one
face_x:    .res 2
face_y:    .res 2
face_up_f: .res 1               ; which of their faces is up
face_kept: .res 1               ; the event wants its things back

.segment "HERO3"
.a8
.i16
; with the screen dark, before a turn: keep what the event has there, then show them
face_open:
    jsl wait_frame              ; (anything queued for the card goes first)
    lda inidisp_sh
    pha
    lda #$80
    sta inidisp_sh
    sta INIDISP
    sta VMAIN
    ldx #$0000
    ldy #$0000
@row:
    A16
    tya
    clc
    adc #(VRAM_OBJTILES + FACE_TILE*16)
    sta VMADDL
    lda $2139             ; (the first read is stale)
    A8
@w:
    A16
    lda $2139
    sta f:face_vram,x
    A8
    inx
    inx
    txa
    and #$7F
    bne @w                      ; 128 bytes a row
    A16
    tya
    clc
    adc #256
    tay
    A8
    cpx #512
    bne @row
    pla
    sta inidisp_sh
    ldx #542
@o:
    A16
    lda oam_buf,x
    sta f:face_oam,x
    A8
    dex
    dex
    bpl @o
    ldx #30
@p:
    A16
    lda pal_buf+256+FACE_PAL*32,x
    sta f:face_cols,x
    A8
    dex
    dex
    bpl @p
    lda #$01
    sta face_kept
    ldx #200                    ; in the photo on the sign (tools/art_cards.py)
    ldy #64
    lda #$00
    bra face_up

; after a turn, once the card has landed: A = 0 so-so, 1 a good one, 2 a bad one
face_result:
    stz face_kept
    ldx #24                     ; in the one on the card (cards.s, photo_frame)
    ldy #8
face_up:
    sta face_kind
    stx face_x
    sty face_y
    stz face_t
    ; what they've got on: a palette of its own
    lda cur_player
    jsl player_who
    A16
    and #$00FF
    asl a
    asl a
    asl a
    asl a
    asl a
    tax
    ldy #$0000
@pal:
    lda f:card_pal,x
    sta pal_buf+256+FACE_PAL*32,y
    inx
    inx
    iny
    iny
    cpy #32
    bne @pal
    A8
    lda #$01
    sta pal_dirty
    ; the two faces this wants
    lda cur_player
    jsl player_who
    cmp #16
    bcs @h1
    ldx #^card_face0
    bra @h
@h1:
    ldx #^card_face1
@h:
    pha
    txa
    sta ptr0+2
    pla
    and #$0F                    ; 2 KB each: four faces of 512
    asl a
    asl a
    asl a
    ora #$80
    sta ptr0+1
    stz ptr0
    ldx ptr0
    stx face_src
    lda ptr0+2
    sta face_src+2
    lda #$FF
    sta face_up_f
    lda #$01
    sta face_on
    jsl face_tick
    lda tm_sh
    ora #$10
    sta tm_sh
    rtl
face_a: .byte 0, 1,  2, 0,  3, 1   ; waiting, blinking; laughing; ow, and a wince

; A = which of their faces: into the tiles next blank, if it isn't there already
face_send:
    cmp face_up_f
    beq @x
    sta face_up_f
    ldx face_src
    stx ptr0
    pha
    lda face_src+2
    sta ptr0+2
    pla
    asl a                       ; 512 bytes each
    clc
    adc ptr0+1
    sta ptr0+1
    ldx #128
    stx tmp0
    ldx #(VRAM_OBJTILES + FACE_TILE*16)
    ldy #$0004
@r:
    lda #$80
    jsl dma_queue
    A16
    lda ptr0
    clc
    adc #128
    sta ptr0
    txa
    clc
    adc #256
    tax
    A8
    dey
    bne @r
@x:
    rts

; every frame a card's up: they blink, bounce or shake their head
face_tick:
    lda face_on
    bne @on
    rtl
@on:
    jsl oam_clear
    ldx face_x
    stx spr_x
    ldx face_y
    stx spr_y
    ldx #$0000
    stx st_t                    ; 0 = the first of this mood's two faces
    inc face_t
    lda face_kind
    beq @wait
    cmp #$01
    beq @good
    ; a bad one: no, no, no; then just takes it
    lda face_t
    cmp #64
    bcs @blinks
    lsr a
    lsr a
    lsr a
    and #$01
    beq @put
    inc spr_x
    bra @put
@good:                          ; laughing, and bouncing with it
    lda face_t
    lsr a
    lsr a
    lsr a
    and #$01
    beq @put
    dec spr_y
    bra @put
@wait:
    lda face_t
    bit #$20                    ; (breathing)
    beq @blinks
    inc spr_y
@blinks:
    lda face_t
    and #$7F
    cmp #$78
    bcc @put
    inc st_t
@put:
    lda face_kind
    asl a
    ora st_t
    TAXB
    lda f:face_a,x
    jsr face_send
    lda #($30 | (FACE_PAL << 1))
    sta spr_attr
    lda #$01
    sta spr_size
    A16
    lda spr_x
    sta st_x
    lda spr_y
    sta st_y
    A8
    ldx #$0000
@q:
    phx
    A16
    lda f:quad_x,x
    and #$00FF
    clc
    adc st_x
    sta spr_x
    lda f:quad_y,x
    and #$00FF
    clc
    adc st_y
    sta spr_y
    lda f:quad_t,x
    and #$00FF
    clc
    adc #FACE_TILE
    sta spr_tile
    A8
    jsl oam_put
    plx
    inx
    cpx #$0004
    bne @q
    rtl
quad_x: .byte 0, 16, 0, 16
quad_y: .byte 0, 0, 16, 16
quad_t: .byte 0, 2, 32, 34

; the card's going: the event gets its sprites back (still hidden: card_restore shows them)
face_close:
    lda face_on
    bne @on
    rtl
@on:
    stz face_on
    lda tm_sh
    and #$EF
    sta tm_sh
    lda face_kept
    bne @kept
    rtl
@kept:
    ldx #542
@o:
    A16
    lda f:face_oam,x
    sta oam_buf,x
    A8
    dex
    dex
    bpl @o
    ldx #30
@p:
    A16
    lda f:face_cols,x
    sta pal_buf+256+FACE_PAL*32,x
    A8
    dex
    dex
    bpl @p
    lda #$01
    sta pal_dirty
    ldx #.loword(face_vram)
    stx ptr0
    lda #^face_vram
    sta ptr0+2
    ldx #128
    stx tmp0
    ldx #(VRAM_OBJTILES + FACE_TILE*16)
    ldy #$0004
@r:
    lda #$80
    jsl dma_queue
    A16
    lda ptr0
    clc
    adc #128
    sta ptr0
    txa
    clc
    adc #256
    tax
    A8
    dey
    bne @r
    jsl wait_frame
    rtl
