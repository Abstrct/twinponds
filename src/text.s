; BG3 text: everything is drawn into txt_map (32x32 words) and pushed by NMI.
; Inputs come in A/X/Y, ptr0, tmp1 and tmp2; all other scratch is private,
; so callers' tmp0 and tmp3-tmp7 survive every call here.
.p816
.smart -
.include "globals.inc"

.segment "ZEROPAGE"
t_attr: .res 1
t_line: .res 2
t_off:  .res 2
t_cnt:  .res 1
t_lip:  .res 1                 ; strip_lips
t_endx: .res 2
t_x2:   .res 2
t_word: .res 2
t_rows: .res 1
t_type: .res 1
t_w:    .res 1
t_seen: .res 1
t_val:  .res 2
t_dig:  .res 5
t_low:  .res 1                  ; txt_big: attr of the letters' lower half

.segment "BSS"
wood_on:    .res 1              ; the menus: their boards are lit (wood_light)
wood_dirty: .res 1              ; a board was drawn: work the light out again
wood_row:   .res 32             ; each text row: 1 a board's top edge, 2 a joint, 4 wood, 7 the bottom edge
wood_w:     .res 32             ; how wide that board is (the widest on a row counts)
wood_ln:    .res 1
wood_sub:   .res 1
wood_pos:   .res 1
wood_cnt:   .res 1
wood_half:  .res 1
wood_gr:    .res 1
wood_top:   .res 1              ; a squeezed list (cards.s row_stretch): its first line,
wood_n:     .res 1              ; and its height: 10 px a row, 0 for none
wood_m:     .res 1

.segment "CODE"
.a8
.i16

; ------------------------------------------------------------------
; Light on the boards. Every plank is a little rounded: bright under its upper
; joint, dark at its foot. It costs no tiles and no colours: the PPU adds a warm
; amount to the text layer (and BG1's board cells) line by line, from an HDMA
; table worked out from where the joints are. wood_light: for menu_setup.
WOOD_TAB = $7E2800              ; (no event is loaded while a menu is up)
wood_light:
    lda #$01
    sta wood_on
    sta wood_dirty
    stz wood_n
    stz cgwsel_sh
    lda #$05                    ; BG3 and BG1
    sta cgadsub_sh
    lda #$E0
    sta COLDATA
    rtl

; txt_box: A = the row's kind (t_type + 1), at t_off, tmp1 cells wide
wood_note:
    pha
    lda #$01
    sta wood_dirty
    A16
    lda t_off
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    and #$001F
    tax
    A8
    lda tmp1
    cmp wood_w,x
    bcc @x
    sta wood_w,x
    pla
    sta wood_row,x
    rts
@x:
    pla
    rts

wood_build:
    stz wood_dirty
    lda #$80
    sta COLDATA                 ; (no blue)
    lda bg3y
    ldx wood_top                ; (and wood_n)
    cpx #$0100
    bcc @whole
    lda #$00                    ; row_stretch sets the scroll itself, from 0
@whole:
    sta wood_ln
    lda #15
    sta wood_pos
    lda #2
    sta wood_half
    ldx #$0000
@half:
    lda #$F0                    ; 112 lines, each its own
    sta f:WOOD_TAB,x
    inx
    lda #112
    sta wood_cnt
@line:
    phx
    lda wood_ln
    sec
    sbc wood_top
    bcc @rows
    cmp wood_n
    bcs @rows
    cmp #$00
    beq @ten
    lda wood_m
    inc a
    cmp #10
    bcc @ten
    lda #$00
@ten:
    sta wood_m
    TAXB
    lda f:wood_10,x
    sta wood_pos
    bra @lit
@rows:
    lda wood_ln
    and #$07
    sta wood_sub
    lda wood_ln
    lsr a
    lsr a
    lsr a
    TAXB
    lda wood_row,x
    beq @dark
    cmp #4
    beq @lit
    cmp #2
    beq @joint
    cmp #1
    beq @top
    lda wood_sub                ; the bottom edge; another board may start on it
    cmp #3
    bcc @lit
    cmp #4
    bne @dark
    lda wood_row+1,x
    cmp #4
    beq @seam
    bra @dark
@top:
    lda wood_sub
    cmp #4
    bcc @dark
    beq @seam
    bra @lit
@joint:
    lda wood_sub
    cmp #3
    bne @lit
@seam:
    stz wood_pos
@dark:
    plx
    lda #$20
    sta f:WOOD_TAB,x
    inx
    lda #$40
    bra @put
@lit:
    lda wood_pos
    cmp #15
    bcs @sat
    inc wood_pos
@sat:
    TAXB
    lda f:wood_g,x
    sta wood_gr
    lda f:wood_r,x
    plx
    sta f:WOOD_TAB,x
    inx
    lda wood_gr
@put:
    sta f:WOOD_TAB,x
    inx
    inc wood_ln
    dec wood_cnt
    jne @line
    dec wood_half
    jne @half
    lda #$00
    sta f:WOOD_TAB,x
    lda #$02                    ; one register, written twice: red, green
    sta $4330
    lda #<COLDATA
    sta $4331
    ldx #.loword(WOOD_TAB)
    stx $4332
    lda #^WOOD_TAB
    sta $4334
    lda hdma_sh
    ora #$08
    sta hdma_sh
    rtl
wood_10: .byte 13, 0, 1, 2, 4, 6, 8, 10, 11, 12       ; (from the row's second line on)
wood_r: .byte $23, $26, $26, $25, $25, $24, $24, $23, $23, $22, $22, $21, $20, $20, $20, $20
wood_g: .byte $41, $43, $43, $42, $42, $42, $42, $41, $41, $41, $41, $40, $40, $40, $40, $40

txt_clear:
    ldx #$0000
@l:
    stz txt_map,x
    inx
    cpx #2048
    bne @l
    ldx #$0000
@w:
    stz wood_row,x              ; (and wood_w)
    inx
    cpx #64
    bne @w
    lda #$01
    sta txt_dirty
    rtl

; txt_print: ptr0 = zero-terminated string, X = cell (row*32+col), A = attr.
; $0A starts a new line under the first column. Codes 96+ reach the icon
; tiles (code = tile + 32). txt_bg is added to every tile.
txt_print:
    sta t_attr
    stx t_line
    A16
    txa
    asl a
    tax
    A8
    ldy #$0000
@loop:
    lda [ptr0],y
    beq @done
    iny
    cmp #$0A
    bne @char
    A16
    lda t_line
    clc
    adc #32
    sta t_line
    asl a
    tax
    A8
    bra @loop
@char:
    sec
    sbc #$20
    clc
    adc txt_bg
    sta txt_map,x
    lda t_attr
    sta txt_map+1,x
    inx
    inx
    bra @loop
@done:
    lda #$01
    sta txt_dirty
    rtl

; txt_print_centre: like txt_print but X = row*32; centres the first line
txt_print_centre:
    pha
    ldy #$0000
@len:
    lda [ptr0],y
    beq @got
    cmp #$0A
    beq @got
    iny
    cpy #32
    bne @len
@got:
    A16
    tya
    eor #$FFFF
    sec
    adc #32
    lsr a
    sta t_off
    txa
    clc
    adc t_off
    tax
    A8
    pla
    jml txt_print

; A callout over the scenery: the words on a strip of board, centred, the rest
; of the row clear. ptr0 = string (28 characters at most), X = row*32, A = attr.
txt_strip:
    sta t_attr
    stx t_line
    ldy #$0000
@len:
    lda [ptr0],y
    beq @got
    iny
    cpy #28
    bne @len
@got:
    A16
    tya
    eor #$FFFF
    sec
    adc #32
    lsr a
    dec a
    clc
    adc t_line
    asl a
    sta t_off                   ; the left cap's offset
    lda t_line
    asl a
    tax
    A8
    lda #32
    sta t_cnt
@clear:
    lda #TXT_SPACE
    sta txt_map,x
    lda #$20
    sta txt_map+1,x
    inx
    inx
    dec t_cnt
    bne @clear
    ldx t_off
    lda #TXT_CAP
    sta txt_map,x
    lda t_attr
    sta txt_map+1,x
    ldy #$0000
@l:
    inx
    inx
    lda [ptr0],y
    beq @end
    iny
    clc
    adc #(TXT_WIN - $20)
    sta txt_map,x
    lda t_attr
    sta txt_map+1,x
    bra @l
@end:
    lda #(TXT_CAP + 1)
    sta txt_map,x
    lda t_attr
    sta txt_map+1,x
    stx t_endx                  ; (the right cap's offset)
    lda #TXT_LIP
    jsr strip_lips
    lda #$01
    sta txt_dirty
    rtl

; The strip's edges: two lines of board on the row above it and two below, in cells nobody else is
; using. A = TXT_LIP to draw them from t_off to t_endx, 0 = take them away. t_line = the strip's row.
strip_lips:
    sta t_lip
    ldy t_line
    beq @below                  ; (the top row has nothing above it)
    A16
    lda t_line
    sec
    sbc #32
    jsr @row
@below:
    A16
    lda t_line
    clc
    adc #32
    ldy t_lip - 1               ; (high byte: t_lip)
    cpy #$0100
    bcc @row
    inc t_lip
    inc t_lip
; A = the row's first cell. Up to the left cap bare, a lip end, lips, the other end, bare
@row:
    .a16
    asl a
    tax
    clc
    adc #64
    sta t_x2                    ; where the row ends
    lda t_lip
    and #$00FF
    beq @bare
    lda t_off                   ; (left cap: the same column here)
    and #$003F
    lsr a
    tay
    lda #$2000 | TXT_SPACE
    jsr @run
    lda t_attr
    xba
    and #$FF00
    sta t_word
    lda t_lip
    and #$00FF
    ora t_word
    ldy #1
    jsr @run
    lda t_endx
    sec
    sbc t_off
    lsr a
    dec a
    tay
    lda t_word
    inc a
    jsr @run
    lda t_word
    dec a
    ora #$4000
    ldy #1
    jsr @run
@bare:
    txa
    eor #$FFFF
    sec
    adc t_x2
    lsr a
    tay
    lda #$2000 | TXT_SPACE
    jsr @run
    A8
    rts
; Y cells from X get A, but for the ones with something else in them
@run:
    .a16
    sta t_word
    cpy #$0000
    beq @x
@c:
    lda txt_map,x
    and #$01FF                  ; (tile bit 8: a big letter's)
    beq @put
    cmp #TXT_LIP
    bcc @n
    cmp #(TXT_LIP + 4)
    bcs @n
@put:
    lda t_word
    sta txt_map,x
@n:
    inx
    inx
    dey
    bne @c
@x:
    rts
    .a8

; X = row*32: that row bare again
txt_strip_off:
    stx t_line
    lda #$00
    jsr strip_lips
    A16
    lda t_line
    asl a
    tax
    A8
    lda #32
    sta t_cnt
@l:
    lda #TXT_SPACE
    sta txt_map,x
    lda #$20
    sta txt_map+1,x
    inx
    inx
    dec t_cnt
    bne @l
    lda #$01
    sta txt_dirty
    rtl

; txt_num: tmp1 = value, X = cell, A = attr, Y = width (1-5; +$80 = zero pad)
txt_num:
    sta t_attr
    tya
    sta t_w
    A16
    txa
    asl a
    sta t_off
    lda tmp1
    sta t_val
    A8
    ldx #$0000
@div:
    A16
    lda t_val
    sta WRDIVL
    A8
    lda #10
    sta WRDIVB
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    lda RDMPYL
    sta t_dig,x
    A16
    lda RDDIVL
    sta t_val
    A8
    inx
    cpx #5
    bne @div
    lda t_w
    and #$07
    TAXB
    ldy t_off
    stz t_seen
@out:
    dex
    lda t_dig,x
    bne @nz
    cpx #$0000
    beq @nz
    lda t_seen
    bne @zero
    bit t_w
    bmi @zero
    lda #TXT_SPACE
    bra @put
@zero:
    lda #$00
@nz:
    pha
    lda #$01
    sta t_seen
    pla
    clc
    adc #('0' - 32)
@put:
    clc
    adc txt_bg
    sta txt_map,y
    lda t_attr
    sta txt_map+1,y
    iny
    iny
    cpx #$0000
    bne @out
    lda #$01
    sta txt_dirty
    rtl

; txt_char: X = cell, A = attr, tmp2 low = tile (keeps X)
txt_char:
    phx
    pha
    A16
    txa
    asl a
    tax
    A8
    lda tmp2
    sta txt_map,x
    pla
    sta txt_map+1,x
    lda #$01
    sta txt_dirty
    plx
    rtl

; txt_fill: X = top-left cell, tmp1 = width (lo) / height (hi), tmp2 = tile, A = attr
txt_fill:
    sta t_attr
    A16
    txa
    asl a
    sta t_off
    A8
    lda tmp1+1
    sta t_rows
@row:
    lda tmp2
    bne @kept
    lda tmp1
    cmp #28
    bcc @kept
    lda tmp1
    pha
    lda #$FF                    ; (wider than any)
    sta tmp1
    lda #0
    jsr wood_note
    stz wood_w,x
    pla
    sta tmp1
@kept:
    ldx t_off
    lda tmp1
    sta t_cnt
@col:
    lda tmp2
    sta txt_map,x
    lda t_attr
    sta txt_map+1,x
    inx
    inx
    dec t_cnt
    bne @col
    A16
    lda t_off
    clc
    adc #64
    sta t_off
    A8
    dec t_rows
    bne @row
    lda #$01
    sta txt_dirty
    rtl

; txt_box: X = top-left cell, tmp1 = width (lo) / height (hi), A = attr.
; Frame tiles TXT_BOX+0..8 (TL T TR / L fill R / BL B BR).
txt_box:
    sta t_attr
    A16
    txa
    asl a
    sta t_off
    A8
    lda tmp1+1
    sta t_rows
    stz t_type                  ; 0 top, 3 middle, 6 bottom
@row:
    lda t_rows
    cmp #$01
    bne @not_last
    lda #6
    sta t_type
@not_last:
    lda t_type
    inc a
    jsr wood_note
    ldx t_off
    lda tmp1
    sta t_cnt
    lda t_type
    clc
    adc #TXT_BOX
    jsr @put
@mid:
    lda t_cnt
    cmp #$02
    bcc @right
    lda t_type
    clc
    adc #(TXT_BOX+1)
    jsr @put
    bra @mid
@right:
    lda t_type
    clc
    adc #(TXT_BOX+2)
    jsr @put
    A16
    lda t_off
    clc
    adc #64
    sta t_off
    A8
    lda #3
    sta t_type
    dec t_rows
    bne @row
    lda #$01
    sta txt_dirty
    rtl
@put:
    sta txt_map,x
    lda t_attr
    sta txt_map+1,x
    inx
    inx
    dec t_cnt
    rts

; ------------------------------------------------------------------
; The big letters (tools/art_cards.py): 8 x 16, on the board's own colour, for
; headings inside a txt_box. A = attr; yellow ones turn orange at the foot.
.include "bigfont.inc"

; txt_big: ptr0 = zero-terminated string, X = its top left cell
txt_big:
    pha
    ora #>TXT_BIG
    sta t_attr
    sta t_low
    pla
    cmp #($20 | (TP_YELLOW << 2))
    bne @one
    lda #($20 | (TP_ORANGE << 2) | >TXT_BIG)
    sta t_low
@one:
    A16
    txa
    asl a
    tax
    A8
    ldy #$0000
@l:
    lda [ptr0],y
    beq @done
    iny
    stx t_off
    sec
    sbc #32
    TAXB
    lda f:big_index,x
    ldx t_off
    cmp #$FF
    beq @space
    asl a
    clc
    adc #<TXT_BIG
    sta txt_map,x
    inc a
    sta txt_map+64,x
    lda t_attr
    sta txt_map+1,x
    lda t_low
    sta txt_map+65,x
    bra @next
@space:
    lda #TXT_WIN
    sta txt_map,x
    sta txt_map+64,x
    lda t_attr
    and #$FC
    sta txt_map+1,x
    sta txt_map+65,x
@next:
    inx
    inx
    bra @l
@done:
    lda #$01
    sta txt_dirty
    rtl

; t_cnt = the length of ptr0's string
big_len:
    ldy #$0000
@l:
    lda [ptr0],y
    beq @got
    iny
    bra @l
@got:
    tya
    sta t_cnt
    rts

; X = the row's first cell
txt_big_centre:
    pha
    jsr big_len
    lda #32
    sec
    sbc t_cnt
    lsr a
    sta t_off
    stz t_off+1
    A16
    txa
    clc
    adc t_off
    tax
    A8
    pla
    jmp txt_big

; txt_plate: ptr0's string on a small board of its own, four rows tall and as
; wide as it needs, X = the top row's first cell. (Uses tmp1.)
txt_plate:
    jsr big_len
    lda t_cnt
    clc
    adc #4
    sta tmp1
    lda #4
    sta tmp1+1
    lda #28
    sec
    sbc t_cnt
    lsr a
    sta t_off
    stz t_off+1
    A16
    txa
    clc
    adc t_off
    tax
    A8
    phx
    lda #($20 | (TP_ORANGE << 2))
    jsl txt_box
    A16
    pla
    clc
    adc #34
    tax
    A8
    lda #($20 | (TP_YELLOW << 2))
    jmp txt_big

; txt_planks: call once a board's words are on it. X = its first inside cell,
; tmp1 = inside width, tmp1+1 = rows to look at: each row that is still bare
; board, unless the one above it just got one, becomes a joint between planks.
BARE = (($20 | (TP_ORANGE << 2)) << 8) | (TXT_BOX+4)
txt_planks:
    lda tmp1+1
    sta t_rows
    stz t_type                  ; 1: the row above is a joint
    A16
    txa
    asl a
    sta t_off
    A8
@row:
    lda t_type
    stz t_type
    cmp #$00
    bne @skip
    ldx t_off
    lda tmp1
    sta t_cnt
@look:
    A16
    lda txt_map,x
    cmp #BARE
    A8
    bne @skip
    inx
    inx
    dec t_cnt
    bne @look
    ; the frame's two cells, then the joint, with the grain from anywhere in its run
    inc t_type
    phx
    lda tmp1
    pha
    inc tmp1                    ; (the board's own width)
    inc tmp1
    lda #2
    jsr wood_note
    pla
    sta tmp1
    plx
    lda #<(TXT_JOINT+5)
    sta txt_map,x
    lda #($20 | (TP_ORANGE << 2) | >TXT_JOINT)
    sta txt_map+1,x
    ldx t_off
    sta txt_map-1,x
    lda #<(TXT_JOINT+4)
    sta txt_map-2,x
    lda t_rows
    asl a
    asl a
    adc t_rows
    asl a
    and #31
    sta t_low
    lda tmp1
    sta t_cnt
@put:
    phx
    lda t_low
    TAXB
    inc a
    and #31
    sta t_low
    lda f:joint_run,x
    plx
    sta txt_map,x
    lda #($20 | (TP_ORANGE << 2) | >TXT_JOINT)
    sta txt_map+1,x
    inx
    inx
    dec t_cnt
    bne @put
@skip:
    A16
    lda t_off
    clc
    adc #64
    sta t_off
    A8
    dec t_rows
    jne @row
    lda #$01
    sta txt_dirty
    rtl

; txt_ropes: X = the left one's top cell, A = columns to the other, Y = rows
txt_ropes:
    asl a
    sta t_off
    stz t_off+1
    A16
    txa
    asl a
    tax
@row:
    lda #((($20 | (TP_ORANGE << 2)) << 8) | TXT_ROPE)
    sta txt_map,x
    phx
    pha
    txa
    clc
    adc t_off
    tax
    pla
    sta txt_map,x
    pla
    clc
    adc #64
    tax
    dey
    bne @row
    A8
    lda #$01
    sta txt_dirty
    rtl
