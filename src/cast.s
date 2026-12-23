; Who the players are: tools/cast.py's people, their colours, portraits and heads.
.p816
.smart -
.include "globals.inc"
.include "who.inc"

.global player_offset
.global player_who, player_flags, head_palette, who_palette, who_pick_free
.global who_pals, who_dim, who_body, who_heads, who_cursor, who_frame, who_frame_pal, who_scene_t, who_window_t
.global who_names, who_tags, who_port_bank

.segment "CAST_MENU"
who_pals:       .incbin "who_pals.bin"
who_dim:        .incbin "who_dim.bin"
who_body:       .incbin "who_body.bin"
who_heads:      .incbin "who_heads.bin"
who_cursor:     .incbin "who_cursor.bin"
who_frame:      .incbin "who_frame.bin"
who_frame_pal:  .incbin "who_frame_pal.bin"
                .incbin "who_card_pal.bin"
; HDMA: the snapshot's scene, a colour a line; and the window that opens the backdrop there
SNAP_Y = 39
who_scene_t:
    .byte SNAP_Y, 0, 0, 0, 0
    .incbin "who_scene.bin", 0, 5    ; (its top line twice)
    .incbin "who_scene.bin"
    .byte 1, 0, 0, 0, 0, 0
who_window_t:
    .byte SNAP_Y, 255, 0
    .byte WHO_SCENE + 1, 16, 79
    .byte 1, 255, 0, 0
.include "who_txt.inc"

.segment "CAST_PORT0"
who_port0: .incbin "who_port0.bin"
.segment "CAST_PORT1"
who_port1: .incbin "who_port1.bin"
.segment "CAST_PORT2"
who_port2: .incbin "who_port2.bin"
.segment "CAST_PORT3"
who_port3: .incbin "who_port3.bin"
.assert .loword(who_port0) = $8000 && .loword(who_port3) = $8000, error, "a portrait bank starts its bank"

.segment "CODE"
.a8
.i16
who_port_bank: .byte ^who_port0, ^who_port1, ^who_port2, ^who_port3

; the ones in the background, when nobody's playing (player_palette's $80 + n)
house_who:  .byte 0, 12, 7, 18, 5, 14, 1, 20, 9

; A = player (or $80 + n: one of the house's) -> A = who they are. Keeps X, Y
player_who:
    phx
    cmp #$80
    bcs @house
    jsl player_offset
    lda players+PL_WHO,x
    cmp #NUM_WHO
    bcc @x
    lda #$00
@x:
    plx
    rtl
@house:
    and #$0F
    TAXB
    lda f:house_who,x
    plx
    rtl

; A = player -> A = who_body's flags (bit 0: keeps a shirt on). Keeps X, Y
player_flags:
    jsl player_who
    phx
    A16
    and #$00FF
    asl a
    asl a
    asl a
    asl a
    tax
    A8
    lda f:who_body+14,x
    plx
    rtl

; A = player, Y = sprite palette 0-7: their head's sixteen colours (tools/headkit.py's slots)
head_palette:
    jsl player_who
; A = who, Y = sprite palette
who_palette:
    phx
    A16
    and #$00FF
    asl a
    asl a
    asl a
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
    lda #16
    sta tmp3
@c:
    lda f:who_pals,x
    sta pal_buf+256,y
    inx
    inx
    iny
    iny
    dec tmp3
    bne @c
    A8
    lda #$01
    sta pal_dirty
    plx
    rtl
.a8

; A = who we'd like, tmp1 = how many are signed up -> A = the first from there nobody else is
who_pick_free:
    sta tmp0
@again:
    ldx #$0000
    ldy #$0000
@p:
    tya
    cmp tmp1
    bcs @free
    lda players+PL_WHO,x
    cmp tmp0
    beq @next
    A16
    txa
    clc
    adc #PL_SIZE
    tax
    A8
    iny
    bra @p
@next:
    lda tmp0
    inc a
    cmp #NUM_WHO
    bcc @on
    lda #$00
@on:
    sta tmp0
    bra @again
@free:
    lda tmp0
    rtl
