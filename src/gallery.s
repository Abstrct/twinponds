; The photo album, and the credits: a slide show of drawn memories.
;
; Everything here is data-driven: tools/art_gallery.py bakes one 32-byte record
; per picture (GAL_ITEMS) plus ready-made dmaq records, already cut into pieces
; that fit one vblank, so the code never touches a pixel. Pictures loop: each
; step streams its new tiles into slots nobody is looking at, then flips the map.
;
;   A = 1  credits: plays by itself, A next, START to the last card
;   A = 0  album: LEFT/RIGHT browse, B back, plays on by itself when left alone
;
; event_plate shows one more kind: the title picture before an event (records
; GAL_N on), the event's name on BG2 falling in over it.
;
; ...and with A = NUM_EVENTS the map: both ponds and the A-frame, once, after sign-up.
;
; Layers: BG1 the picture, BG2 the album page round it (screen 1 is solid black,
; so pages can slide), BG3 lettering, sprites for stickers and big letters.
.p816
.smart -
.include "globals.inc"
.include "screens.inc"

; item record (tools/art_gallery.py build)
I_FLAGS = 0                     ; 1 full screen, 2 big letters, 4 wider than the screen
I_TRANS = 1
I_SFX   = 2
I_NCARD = 3
I_LOAD  = 4
I_PAL   = 7
I_ANIM  = 10
I_CAP   = 13
I_CARDS = 16
I_NAV   = 19
I_SPR   = 22
I_THUNK = 25
I_PAN0  = 26
I_PAN1  = 28
I_BAND  = 30
I_BEST  = 31                    ; 1-7: ends on who was best at that event tonight
F_FULL  = 1
F_WAVE  = 2
F_WIDE  = 4
F_CAST  = 8                     ; its first card is the players' names

TR_FLASH  = 0
TR_SLIDE  = 1
TR_MOSAIC = 2
TR_IRIS   = 3
TR_HEART  = 4
TR_FADE   = 5

REQ_NONE = 0
REQ_NEXT = 1
REQ_PREV = 2
REQ_EXIT = 3
REQ_LAST = 4

PLATE_HOLD = 250                ; a title picture leaves by itself after this
PLATE_DROP = 16                 ; frames until the name falls in
ALBUM_IDLE = 60*14              ; the album turns its own page after this
CAP_ROW   = 22
CARD_ROW  = 25
G_BG1MAP  = $7000
WIDE_WAIT = 80                  ; a wide picture rests, then drifts (1/256 pixel per frame)
WIDE_V    = $0080
G_BG2MAP  = $5000


.segment "BSS"
g_it:     .res 32               ; the current record
g_idx:    .res 1
g_req:    .res 1
g_quick:  .res 1                ; A was pressed during a transition: hurry
g_live:   .res 1                ; animation, stickers and pan are running
g_time:   .res 2                ; frames since this picture settled
g_idle:   .res 2
; animation
a_on:     .res 1
a_pos:    .res 2                ; offset of the next chunk (bank in g_it+I_ANIM+2)
a_left:   .res 1                ; chunks still to send for the next step
a_wait:   .res 1                ; frames until the flip
a_step:   .res 2                ; steps left in this round
a_rounds: .res 1                ; rounds played (sounds only in the first)
a_sfx:    .res 1
; lettering
c_capn:   .res 1                ; caption columns shown (32 = all, 255 = none)
c_cardn:  .res 1                ; card columns opened from the middle (16 = all)
c_map:    .res 3
c_idx:    .res 1
c_wait:   .res 2
; scroll, band, lights
g_scr:    .res 2                ; page scroll during a slide
g_pan:    .res 2                ; 8.8 fixed point on bg1y
g_pany:   .res 2
w_x:      .res 2                ; a wide picture's drift, 8.8
w_v:      .res 2
w_base:   .res 2
g_band:   .res 1                ; 0..8 how dark the foot of a full picture is
g_k:      .res 2
g_n:      .res 1
band_tab: .res 40
; the players' names, set in the credits' letters
n_who:    .res 1                ; names shown so far
n_slot:   .res 1                ; lettering buffer of this card (0 / 1)
n_x:      .res 2                ; pen
n_ptr:    .res 2                ; the glyph
n_row:    .res 2
n_name:   .res 2
n_dst:    .res 2
n_sh:     .res 1
n_str:    .res 20               ; what they spell

.segment "HIBSS"                ; bank $7E: long addressing only
.export n_buf                   ; (boot.s keeps the text under the PAUSED box in it)
.export n_buf
n_buf:    .res 1024             ; 32 x 2 tiles, two planes (stands.s borrows it all while an event's card is up)
n_map:    .res 192              ; and the card's three rows of map

.segment "SCREENS2"
.a8
.i16

; ------------------------------------------------------------------
photo_album:
    ENTER_BANK
    sta g_mode
    stz g_idx
    jsr begin
    lda #SONG_CREDITS
    jsl music_play
    jsr load_item
    lda #TR_FADE
    jsr tr_in
@show:
    jsr settle
@loop:
    jsr gal_frame
    lda g_req
    bne @asked
    jsr advance                 ; the credits roll, the album waits
    lda g_req
    beq @loop
@asked:
    cmp #REQ_EXIT
    beq @bye
    jsr pick_next
    bcs @bye                    ; past the last card
    jsr peek_trans
    jsr tr_out
    jsr load_item
    lda g_it+I_TRANS
    jsr quick_trans
    jsr tr_in
    bra @show
@bye:
    jsr leave
    LEAVE_BANK
    rtl

; the album's screen, dark and set up; the first picture goes on it
begin:
    stz g_quick
    stz g_live
    stz a_on
    lda inidisp_sh
    bmi @dark
    jsl fade_out
@dark:
    jsl ppu_off
    jsl set_mode1_defaults
    jsl wait_frame              ; the cleared text map
    lda #(G_BG1MAP >> 8)
    sta BG1SC
    lda #((G_BG2MAP >> 8) | 1)
    sta BG2SC
    lda #$60
    sta BG12NBA
    lda #$63                    ; sprites 16x16 and 32x32
    sta OBSEL
    stz VMAIN                   ; BG3 blank tile
    ldx #$0010
    stx tmp0
    ldx #$0000
    stx tmp1
    ldx #VRAM_TXTTILES
    jsl vram_fill
    jsr windows_off
    stz tm_sh
    lda #$0F
    sta inidisp_sh
    rts

; ------------------------------------------------------------------
; the next picture for g_req; carry set = nothing left, go
pick_next:
    lda g_req
    cmp #REQ_PREV
    beq @prev
    cmp #REQ_LAST
    beq @last
    lda g_idx
    inc a
    cmp #GAL_N
    bcc @set
    lda g_mode
    bne @end
    lda #$00
@set:
    sta g_idx
    clc
    rts
@prev:
    lda g_idx
    bne @dec
    lda #GAL_N
@dec:
    dec a
    bra @set
@last:
    lda #(GAL_N-1)
    cmp g_idx
    bne @set
@end:
    sec
    rts

; X = offset of record g_idx
item_x:
    A16
    lda g_idx
    and #$00FF
    asl a
    asl a
    asl a
    asl a
    asl a
    tax
    A8
    rts

peek_trans:
    jsr item_x
    lda f:GAL_ITEMS+I_TRANS,x
    ; a mashed A must not strobe the screen
quick_trans:
    pha
    lda g_quick
    beq @keep
    pla
    lda #TR_FADE
    rts
@keep:
    pla
    rts

; ------------------------------------------------------------------
; once per frame while a picture is up
gal_frame:
    jsr anim_tick
    jsr text_tick
    jsr sprites
    jsr pan_tick
    jsr band_tick
frame_input:
    jsl wait_frame
    ldx g_time
    inx
    stx g_time
    lda g_req
    bne @done
    A16
    lda pad_new
    and #(PAD_A|PAD_B|PAD_START|PAD_LEFT|PAD_RIGHT)
    beq @none
    stz g_idle
    A8
    lda g_mode
    cmp #$02
    bne @book
    ldx g_time                  ; a title picture: anything goes on, once it has been seen
    cpx #12
    bcs @exit
    rts
@book:
    lda pad_new                 ; low byte: A
    and #PAD_A
    bne @next
    lda pad_new+1
    bit #>PAD_START
    bne @start
    lda g_mode
    bne @done                   ; the credits only know A and START
    lda pad_new+1
    bit #>PAD_B
    bne @exit
    bit #>PAD_LEFT
    bne @prev
@next:
    lda #REQ_NEXT
    bra @set
@prev:
    lda #REQ_PREV
    bra @set
@start:
    lda g_mode
    beq @exit
    lda #REQ_LAST
    bra @set
@exit:
    lda #REQ_EXIT
@set:
    sta g_req
    rts
@none:
    .a16
    A8
@done:
    rts

; ------------------------------------------------------------------
; the credits' clock: card after card, then the next picture
advance:
    lda g_mode
    bne @credits
    ldx g_idle
    inx
    stx g_idle
    cpx #ALBUM_IDLE
    bcc @r
    ldx #$0000
    stx g_idle
    lda #REQ_NEXT
    sta g_req
@r:
    rts
@credits:
    lda g_it+I_FLAGS            ; nobody talks over the walk along the line
    and #F_WIDE
    beq @talk
    ldx bg1x
    cpx g_it+I_PAN1
    bne @r
@talk:
    ldx c_wait
    beq @card
    dex
    stx c_wait
    rts
@card:
    lda g_it+I_FLAGS            ; STARRING: whoever signed up, one by one
    and #F_CAST
    beq @plain
    lda c_idx
    bne @plain
    lda n_who
    cmp num_players
    bcs @cast
    jmp name_card
@cast:
    lda n_who                   ; (nobody? then the card says who it always was)
    beq @plain
    inc c_idx
@plain:
    lda c_idx
    cmp g_it+I_NCARD
    bcc @card1
    bne @done
    lda g_it+I_BEST
    beq @done
    jsr best_card               ; (nobody played it, or a tie: no card)
    bcs @done
    inc c_idx
    rts
@card1:
    jsr start_card
    inc c_idx
    rts
@done:
    lda g_idx
    cmp #(GAL_N-1)
    beq @hold                   ; the light stays on until somebody goes
    lda #REQ_NEXT
    sta g_req
@hold:
    rts

; ------------------------------------------------------------------
; player n_who's name as a card: the heading is baked, the letters are set here
name_card:
    lda num_players             ; the last one lands in buffer 0: the next card uses 1
    sec
    sbc n_who
    dec a
    and #$01
    sta n_slot
    ldy #$0000                  ; which heading: first, last, or one of the three between
    lda n_who
    beq @head
    ldy #(GAL_HEAD_N-1)
    inc a
    cmp num_players
    beq @head
    lda n_who
@three:
    cmp #4
    bcc @mid
    sbc #3
    bra @three
@mid:
    TAYB
@head:
    lda n_who
    jsl player_offset
    phy
    ldy #$0000
@nm:
    lda players+PL_NAME,x
    sta n_str,y
    beq @spelt
    inx
    iny
    bra @nm
@spelt:
    ply
    jsr set_card
    lda num_players             ; a crowd goes by quicker
    ldx #150
    cmp #5
    bcc @t
    ldx #110
    cmp #9
    bcc @t
    ldx #84
@t:
    stx c_wait
    inc n_who
    rts

; the best at event I_BEST tonight, by name, with the score. carry set = nobody to name
best_card:
    lda g_it+I_BEST
    dec a
    TAXB
    lda event_on,x
    beq @none
    txa
    asl a
    A16
    and #$00FF
    clc
    adc #PL_SCORES
    sta n_name                  ; their score, from their record
    stz tmp4                    ; the best so far
    A8
    stz tmp5                    ; whose
    stz tmp6
@p:
    lda tmp6
    jsl player_offset
    A16
    txa
    clc
    adc n_name
    tax
    lda players,x
    beq @n
    cmp tmp4
    bcc @n
    beq @tie
    sta tmp4
    A8
    lda tmp6
    sta tmp5
    bra @n
@tie:
    A8
    lda #$FF
    sta tmp5
@n:
    A8
    inc tmp6
    lda tmp6
    cmp num_players
    bcc @p
    ldx tmp4
    beq @none
    lda tmp5
    cmp #$FF
    bne @one
@none:
    sec
    rts
@one:
    jsl player_offset
    ldy #$0000
@nm:
    lda players+PL_NAME,x
    beq @gap
    sta n_str,y
    inx
    iny
    bra @nm
@gap:
    lda #' '
    sta n_str,y
    iny
    sta n_str,y
    iny
    ldx #$0000                  ; the score's digits, last first on the stack
@dig:
    A16
    lda tmp4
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
    pha
    inx
    A16
    lda RDDIVL
    sta tmp4
    A8
    bne @dig
@dg:
    pla
    clc
    adc #'0'
    sta n_str,y
    iny
    dex
    bne @dg
    lda #$00
    sta n_str,y
    lda g_it+I_NCARD            ; (the buffer the last card isn't in)
    and #$01
    sta n_slot
    lda g_it+I_BEST
    clc
    adc #(GAL_HEAD_N - 1)
    TAYB
    jsr set_card
    ldx #230
    stx c_wait
    clc
    rts

; Y = the heading, n_str = the letters under it, into buffer n_slot
set_card:
    A16
    tya
    asl a
    asl a
    asl a
    asl a                       ; two entries of 8 bytes each
    sta tmp0
    lda n_slot
    and #$00FF
    beq @s0
    lda #$0008
@s0:
    clc
    adc tmp0
    tay
    lda #.loword(GAL_HEADS)
    sta ptr0
    A8
    lda #^GAL_HEADS
    sta ptr0+2
    jsr card_entry              ; its tiles are queued, c_map = its map
    ; the map: row 0 from there, rows 1 and 2 the name's own 64 tiles
    ldx c_map
    stx ptr0
    lda c_map+2
    sta ptr0+2
    ldy #$0000
    tyx
    A16
@m0:
    lda [ptr0],y
    sta f:n_map,x
    inx
    inx
    iny
    iny
    cpy #64
    bne @m0
    lda n_slot
    and #$00FF
    beq @t0
    lda #((T_CARD1 + 32) | (1 << 10) | $2000)
    bra @m1
@t0:
    lda #((T_CARD0 + 32) | (1 << 10) | $2000)
@m1:
    sta f:n_map,x
    inc a
    inx
    inx
    cpx #192
    bne @m1
    lda #$0000
    tax
@clr:
    sta f:n_buf,x
    inx
    inx
    cpx #1024
    bne @clr
    A8
    ; how long is it
    ldx #$0000
    stx n_x
@w:
    lda n_str,x
    beq @wide
    phx
    jsr glyph_at
    A16
    lda f:GAL_FONT+2,x
    clc
    adc n_x
    sta n_x
    A8
    plx
    inx
    bra @w
@wide:
    A16
    lda #257                    ; centred (the last gap doesn't count)
    sec
    sbc n_x
    lsr a
    dec a                       ; the shade starts a pixel to the left
    sta n_x
    A8
    lda g_it+I_BEST
    cmp #7
    bne @mid
    A16
    lda n_x                     ; (the rainbow's words stand aside for its reflection)
    clc
    adc #.loword(GAL_BEST_X)
    sta n_x
    A8
@mid:
    ldx #$0000
@put:
    lda n_str,x
    beq @set
    phx
    jsr glyph_put
    plx
    inx
    bra @put
@set:
    ldx dmaq_len                ; the letters go up in the same vblank as the heading
    A16
    lda n_slot
    and #$00FF
    beq @v0
    lda #($4000 + (T_CARD1 + 32) * 8)
    bra @v
@v0:
    lda #($4000 + (T_CARD0 + 32) * 8)
@v:
    sta dmaq,x
    lda #.loword(n_buf)
    sta dmaq+2,x
    lda #1024
    sta dmaq+5,x
    txa
    clc
    adc #8
    sta dmaq_len
    lda #.loword(n_map)
    sta c_map
    A8
    lda #^n_buf
    sta dmaq+4,x
    sta c_map+2
    lda #$80
    sta dmaq+7,x
    rts

; A = character -> X = its index entry
glyph_at:
    sec
    sbc #32
    cmp #59
    bcc @in
    lda #$00
@in:
    A16
    and #$00FF
    asl a
    asl a
    tax
    A8
    rts

; A = character: onto n_buf at n_x, which moves on
glyph_put:
    jsr glyph_at
    A16
    lda f:GAL_FONT+2,x
    pha
    lda f:GAL_FONT,x
    sta n_ptr
    jeq @moved                  ; a space
    lda n_x
    and #$0007
    A8
    sta n_sh
    A16
    lda n_x
    and #$FFF8
    asl a                       ; 16 bytes a tile
    sta n_dst
    stz n_row
@row:
    ldx n_ptr
    lda f:GAL_FONT,x
    jsr shifted
    sta tmp0
    ldx n_ptr
    lda f:GAL_FONT+2,x
    jsr shifted
    sta tmp1
    ldx n_dst
    A8
    lda tmp0+1
    ora f:n_buf,x
    sta f:n_buf,x
    lda tmp1+1
    ora f:n_buf+1,x
    sta f:n_buf+1,x
    lda tmp0
    ora f:n_buf+16,x
    sta f:n_buf+16,x
    lda tmp1
    ora f:n_buf+17,x
    sta f:n_buf+17,x
    A16
    inc n_ptr
    inc n_ptr
    inc n_ptr
    inc n_ptr
    inc n_dst
    inc n_dst
    inc n_row
    lda n_row
    cmp #8
    bne @same
    lda n_dst                   ; the row of tiles below
    clc
    adc #(512 - 16)
    sta n_dst
@same:
    lda n_row
    cmp #16
    bne @row
@moved:
    pla
    clc
    adc n_x
    sta n_x
    A8
    rts

shifted:                        ; A (16 bits) >> n_sh
    .a16
    pha
    lda n_sh
    and #$00FF
    tay
    pla
@s:
    dey
    bmi @r
    lsr a
    bra @s
@r:
    rts
    .a8

; ------------------------------------------------------------------
; card c_idx: queue its letters, open its three rows from the middle
start_card:
    A16
    lda g_it+I_CARDS
    sta ptr0
    lda c_idx
    and #$00FF
    asl a
    asl a
    asl a
    tay
    A8
    lda g_it+I_CARDS+2
    sta ptr0+2
card_entry:                     ; ptr0 + y = entry
    A16
    lda [ptr0],y
    sta ptr1
    iny
    iny
    A8
    lda [ptr0],y
    sta ptr1+2
    iny
    A16
    lda [ptr0],y
    sta c_map
    iny
    iny
    A8
    lda [ptr0],y
    sta c_map+2
    iny
    A16
    lda [ptr0],y
    sta c_wait
    A8
    ldy #$0000
    jsr queue_chunk
    stz c_cardn
    rts

; append the chunk at ptr1+y to the dma queue; y moves past it
queue_chunk:
    lda [ptr1],y
    iny
    sta g_n
    cmp #$00                    ; (iny set the flags)
    beq @r
    ldx dmaq_len
@l:
    lda [ptr1],y
    sta dmaq,x
    iny
    inx
    dec g_n
    bne @l
    stx dmaq_len
@r:
    rts

; ------------------------------------------------------------------
; the loop: send this step's tiles as vblanks allow, flip when it is time
anim_tick:
    lda a_on
    beq @r
    lda txt_dirty
    ora pal_dirty
    bne @r
    A16
    lda g_it+I_ANIM
    sta ptr1
    A8
    lda g_it+I_ANIM+2
    sta ptr1+2
    lda a_wait
    beq @flip
    dec a_wait
    beq @flip
    lda a_left
    cmp #$02
    bcc @r
    ldy a_pos
    jsr queue_chunk
    sty a_pos
    dec a_left
@r:
    rts
@flip:
    ldy a_pos
    jsr queue_chunk
    sty a_pos
    dec a_left
    bne @r                      ; (late: more tiles to come)
    lda a_sfx
    cmp #$FF
    beq @quiet
    lda a_rounds
    bne @quiet
    lda a_sfx
    jsl sfx_play
@quiet:
    ldx a_step
    dex
    stx a_step
    bne anim_head
    ; round again
    lda #$01
    sta a_rounds
anim_start:                     ; (ptr1 set)
    ldy #$0000
    A16
    lda [ptr1],y
    sta a_step
    A8
    ldy #$0002
    sty a_pos
anim_head:
    ldy a_pos
    lda [ptr1],y
    sta a_wait
    iny
    lda [ptr1],y
    sta a_sfx
    iny
    lda [ptr1],y
    sta a_left
    iny
    sty a_pos
    rts

; ------------------------------------------------------------------
; captions are written left to right, cards open from the middle
text_tick:
    lda txt_dirty
    ora pal_dirty
    beq @go
    rts
@go:
    lda c_capn
    cmp #32
    bcs @card
    A16
    and #$00FF
    asl a
    tay
    clc
    adc #(CAP_ROW*64)
    tax
    lda g_it+I_CAP
    sta ptr0
    A8
    lda g_it+I_CAP+2
    sta ptr0+2
    A16
    lda [ptr0],y
    sta txt_map,x
    tya
    clc
    adc #64
    tay
    lda [ptr0],y
    sta txt_map+64,x
    A8
    inc c_capn
    ldx #(CAP_ROW*32)
    ldy #128
    jsr queue_rows
@card:
    lda c_cardn
    cmp #16
    bcs @r
    A16
    lda c_map
    sta ptr0
    A8
    lda c_map+2
    sta ptr0+2
    lda #15
    sec
    sbc c_cardn
    jsr card_col
    lda #16
    clc
    adc c_cardn
    jsr card_col
    inc c_cardn
    ldx #(CARD_ROW*32)
    ldy #192
    jsr queue_rows
@r:
    rts

card_col:                       ; A = column: copy its three cells
    A16
    and #$00FF
    asl a
    tay
    clc
    adc #(CARD_ROW*64)
    tax
    lda [ptr0],y
    sta txt_map,x
    tya
    clc
    adc #64
    tay
    lda [ptr0],y
    sta txt_map+64,x
    tya
    clc
    adc #64
    tay
    lda [ptr0],y
    sta txt_map+128,x
    A8
    rts

; send Y bytes of the text map from cell X
queue_rows:
    stx g_k
    ldx dmaq_len
    A16
    lda g_k
    clc
    adc #VRAM_BG3MAP
    sta dmaq,x
    lda g_k
    asl a
    clc
    adc #.loword(txt_map)
    sta dmaq+2,x
    tya
    sta dmaq+5,x
    txa
    clc
    adc #8
    sta dmaq_len
    A8
    stz dmaq+4,x
    lda #$80
    sta dmaq+7,x
    rts

; ------------------------------------------------------------------
; stickers are slapped on; big letters drop in one by one, then sway
sprites:
    jsl oam_clear
    lda g_live
    beq @r
    lda g_it+I_SPR+2
    bne @some
@r:
    rts
@some:
    sta ptr0+2
    ldx g_it+I_SPR
    stx ptr0
    ldy #$0000
    lda [ptr0],y
    sta g_n
    iny
@one:
    A16
    lda [ptr0],y                ; x, y
    and #$00FF
    sec
    sbc g_scr
    sta spr_x
    iny
    lda [ptr0],y
    and #$00FF
    sta spr_y
    iny
    lda [ptr0],y
    and #$00FF
    sta spr_tile
    iny
    A8
    lda [ptr0],y
    sta spr_attr
    iny
    lda [ptr0],y
    sta spr_size
    iny
    lda [ptr0],y                ; delay
    iny
    phy
    A16
    and #$00FF
    eor #$FFFF
    sec
    adc g_time
    bpl @here
    jmp @later
@here:
    .a16
    cmp #24
    bcs @landed
    tax
    lda f:drop,x                ; one signed byte per frame
    and #$00FF
    cmp #$0080
    bcc @pos
    ora #$FF00
@pos:
    clc
    adc spr_y
    sta spr_y
    A8
    cpx #$0005
    bne @draw
    lda g_it+I_FLAGS
    and #F_WAVE
    bne @tick
    lda g_it+I_THUNK
    jsl sfx_play
    bra @draw
@tick:
    lda #SFX_POP
    jsl sfx_play
    bra @draw
@landed:
    .a16
    A8
    lda g_it+I_FLAGS
    and #F_WAVE
    beq @draw
    ; a slow swell runs through the word
    lda g_time
    clc
    adc spr_x
    jsl sin8
    A16
    and #$00FF
    cmp #$0080
    bcc @p2
    ora #$FF00
@p2:
    clc
    adc #$0040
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
    clc
    adc spr_y
    sta spr_y
    A8
@draw:
    jsl oam_put
@next:
    A8
    ply
    dec g_n
    beq @end
    jmp @one
@end:
    rts
@later:
    .a16
    A8
    bra @next

drop:                           ; falls, squashes past the mark, settles
    .byte <-90, <-62, <-38, <-18, <-5, 3, 5, 3, 0, <-4, <-6, <-6, <-4, <-1, 1, 2, 1, 0, <-1, <-1, 0, 0, 0, 0

; ------------------------------------------------------------------
; a tall picture drifts
pan_tick:
    lda g_live
    beq @r
    lda g_it+I_FLAGS
    and #F_WIDE
    bne pan_wide
    A16
    lda g_it+I_PAN1
    cmp g_it+I_PAN0
    beq @r16
    lda g_time
    and #$0003
    bne @r16
    lda bg1y
    cmp g_it+I_PAN1
    beq @r16
    bcc @down
    dec a
    bra @s
@down:
    inc a
@s:
    sta bg1y
@r16:
    A8
@r:
    rts

; a wide one goes by from left to right: it gathers way, coasts, eases to a stop
pan_wide:
    ldx g_time
    cpx #WIDE_WAIT
    bcc @r
    A16
    lda g_it+I_PAN1
    xba                         ; (under 256: now 8.8)
    sec
    sbc w_x
    beq @r16
    cmp #(WIDE_V*WIDE_V/8)      ; what stopping takes at 4 less per frame
    bcc @slow
    lda w_v
    cmp #WIDE_V
    bcs @go
    adc #4
    bra @set
@slow:
    lda w_v
    cmp #$0011
    bcc @go
    sbc #4
@set:
    sta w_v
@go:
    lda w_v
    clc
    adc w_x
    sta w_x
    bcs @end
    xba
    and #$00FF
    cmp g_it+I_PAN1
    bcc @put
@end:
    lda g_it+I_PAN1
    xba
    sta w_x
    xba
@put:
    sta bg1x
@r16:
    A8
@r:
    rts

; ------------------------------------------------------------------
; full pictures: dim the foot of the screen under the lettering (HDMA on the
; fixed colour, subtracting from BG1)
band_tick:
    lda g_live
    beq @r
    lda g_it+I_BAND
    beq @r
    lda g_band
    cmp #$08
    bcs @r
    inc a
    sta g_band
    ldx #$0000
@l:
    lda f:band_src,x
    sta band_tab,x
    beq @done
    inx
    lda f:band_src,x
    sta WRMPYA
    lda g_band
    sta WRMPYB
    nop
    nop
    nop
    nop
    A16
    lda RDMPYL
    lsr a
    lsr a
    lsr a
    A8
    ora #$E0
    sta band_tab,x
    inx
    bra @l
@done:
    stz $4360
    lda #<COLDATA
    sta $4361
    ldx #.loword(band_tab)
    stx $4362
    stz $4364
    stz cgwsel_sh
    lda #$81                    ; subtract, BG1
    sta cgadsub_sh
    lda hdma_sh
    ora #$40
    sta hdma_sh
@r:
    rts

band_src:                       ; lines, depth
    .byte 127, 0, 56, 0, 2, 1, 1, 0, 1, 2, 1, 1, 2, 2, 1, 3, 1, 2, 2, 3, 1, 4, 1, 3, 2, 4, 1, 5, 1, 4, 40, 5, 0

; ------------------------------------------------------------------
; a picture has arrived: start its clocks
settle:
    lda #$01
    sta g_live
    stz g_req
    stz g_quick
    ldx #$0000
    stx g_time
    stx g_idle
    stx c_wait
    stz c_idx
    stz n_who
    lda g_it+I_FLAGS
    and #F_FULL
    bne @nocap
    stz c_capn                  ; start writing
@nocap:
    lda g_it+I_SFX
    cmp #$FF
    beq @mute
    jsl sfx_play
@mute:
    lda g_mode
    cmp #$01
    beq @credits
    A16                         ; the album's own card: where you are
    lda g_it+I_NAV
    sta ptr0
    A8
    lda g_it+I_NAV+2
    sta ptr0+2
    ldy #$0000
    jmp card_entry
@credits:
    ldx #40                     ; let the picture have the first moment
    lda g_it+I_FLAGS
    and #F_WAVE
    beq @w
    ldx #110
@w:
    stx c_wait
    rts

; ------------------------------------------------------------------
; load record g_idx behind a blank screen (white if the flash is on)
load_item:
    stz a_on
    stz g_live
    lda #$FF
    sta c_capn
    sta c_cardn
    ldx dmaq_len                ; anything half sent goes first
    beq @clean
    jsl wait_frame
@clean:
    stz tm_sh
    jsl oam_clear
    lda hdma_sh                 ; no dim foot, no rolling palettes
    and #$A1
    sta hdma_sh
    stz cg_roll
    lda g_band                  ; (a flash keeps its own arithmetic)
    cmp #$FF
    beq @math
    jsr math_off
@math:
    stz g_band
    jsl txt_clear
    jsl wait_frame
    jsr item_x
    ldy #$0000
@copy:
    lda f:GAL_ITEMS,x
    sta g_it,y
    inx
    iny
    cpy #32
    bne @copy
    ldx g_it+I_PAL
    stx ptr0
    lda g_it+I_PAL+2
    sta ptr0+2
    ldx #$0000
    ldy #$0100
    jsl pal_load
    jsl wait_frame
    ldx g_it+I_LOAD
    stx ptr1
    lda g_it+I_LOAD+2
    sta ptr1+2
    ldy #$0000
    lda [ptr1],y
    sta g_k
    iny
@chunks:
    jsr queue_chunk
    phy
    lda pad_new                 ; A during a change: remember it
    jsr mash
    jsl wait_frame
    ldx g_it+I_LOAD
    stx ptr1
    lda g_it+I_LOAD+2
    sta ptr1+2
    ply
    dec g_k
    bne @chunks
    ldx #$0000
    stx g_scr
    stx bg1x
    stx bg2x
    stx bg3x
    ldx g_it+I_PAN0
    stx bg1y
    lda #(G_BG1MAP >> 8)
    sta BG1SC
    lda g_it+I_FLAGS
    and #F_WIDE
    beq @narrow
    lda #((G_BG1MAP >> 8) | 1)  ; two maps side by side
    sta BG1SC
    ldx g_it+I_PAN0
    stx bg1x
    ldx #$FFFF
    stx bg1y
    ldx #$0000
    stx w_x
    stx w_v
@narrow:
    ldx #$FFFF                  ; the PPU never shows line 0: keep row 0 on screen
    stx bg2y
    stx bg3y
    jsr roll_on
    lda g_it+I_ANIM+2
    beq @still
    sta ptr1+2
    ldx g_it+I_ANIM
    stx ptr1
    jsr anim_start
    stz a_rounds
    lda #$01
    sta a_on
@still:
    rts

; the picture's palettes change as the beam goes down (tools/rollpal.py): four
; tables behind its 256 colours, on channels 1-4
roll_on:
    ldx g_it+I_PAL
    stx ptr0
    lda g_it+I_PAL+2
    sta ptr0+2
    sta $4314
    sta $4324
    sta $4334
    sta $4344
    lda #$03                    ; CGADD, CGADD, CGDATA, CGDATA
    sta $4310
    sta $4320
    sta $4330
    sta $4340
    lda #<CGADD
    sta $4311
    sta $4321
    sta $4331
    sta $4341
    A16
    ldy #512
    lda [ptr0],y
    sta tmp0
    lda ptr0
    clc
    adc #514
    sta $4312
    adc tmp0
    sta $4322
    adc tmp0
    sta $4332
    adc tmp0
    sta $4342
    A8
    lda #$01
    sta cg_roll
    lda hdma_sh
    ora #$1E
    sta hdma_sh
    rts

mash:
    and #PAD_A
    beq @r
    sta g_quick
@r:
    rts

; a transition's frame: the picture keeps moving, A means hurry
tr_frame:
    jsr anim_tick
    jsr sprites_slide
    jsl wait_frame
    lda pad_new
    jmp mash

; the outgoing stickers travel with their page; the incoming ones are not on yet
sprites_slide:
    jmp sprites

; ------------------------------------------------------------------
; A = transition
tr_out:
    A16
    and #$00FF
    asl a
    tax
    A8
    jmp (.loword(out_tab),x)
out_tab:
    .word .loword(out_flash), .loword(out_slide), .loword(out_mosaic), .loword(out_iris), .loword(out_heart), .loword(out_fade)
tr_in:
    A16
    and #$00FF
    asl a
    tax
    A8
    jmp (.loword(in_tab),x)
in_tab:
    .word .loword(in_flash), .loword(in_slide), .loword(in_mosaic), .loword(in_iris), .loword(in_heart), .loword(in_fade)

; ---- flash: the fixed colour washes everything to white and back
flash_on:
    lda hdma_sh
    and #$BF
    sta hdma_sh
    lda #$FF
    sta g_band
    stz cgwsel_sh
    lda #$3F
    sta cgadsub_sh
    rts
out_flash:
    lda #$E0
    sta COLDATA
    jsr flash_on
    ldx #$0000
@l:
    stx g_k
    jsr tr_frame
    ldx g_k
    lda f:flash_up,x
    ora #$E0
    sta COLDATA
    inx
    cpx #6
    bne @l
    jmp tr_frame
flash_up: .byte 5, 12, 20, 26, 30, 31
in_flash:
    lda #$17
    sta tm_sh
    lda #31
@l:
    sta g_k
    jsr tr_frame
    lda g_k
    ora #$E0
    sta COLDATA
    lda g_k
    beq @done
    dec a
    cmp #20                     ; quick out of the white, slow into the picture
    bcc @l
    dec a
    bra @l
@done:
math_off:
    stz cgadsub_sh
    lda #$30
    sta cgwsel_sh
    lda #$E0
    sta COLDATA
    rts

; ---- slide: the projector pushes one page out and pulls the next one in
out_slide:
    SFX SFX_WHOOSH
    ldx bg1x                    ; (a wide picture leaves from where it stopped)
    stx w_base
    lda #$02                    ; letters and picture leave with the page: mask what wraps
    sta W34SEL
    sta W12SEL
    lda #$FF
    sta WH1
    sta WH0
    lda #$05
    sta TMW
    ldx #$0000
@l:
    stx g_k
    A16
    txa
    asl a
    tax
    lda f:slide_o,x
    sta g_scr
    sta bg2x
    sta bg3x
    clc
    adc w_base
    sta bg1x
    A8
    jsr tr_frame
    lda g_scr
    beq @w0
    eor #$FF
    sta WH0
@w0:
    ldx g_k
    inx
    cpx #14
    bne @l
    stz TMW
    stz W34SEL
    stz W12SEL
    rts
slide_o: .word 0, 2, 7, 15, 27, 42, 61, 83, 109, 137, 168, 200, 230, 256
in_slide:
    A16
    lda #$FF00
    sta g_scr
    sta bg1x
    sta bg2x
    A8
    lda #$17
    sta tm_sh
    ldx #$0000
@l:
    stx g_k
    A16
    txa
    asl a
    tax
    lda f:slide_i,x
    sta g_scr
    sta bg1x
    sta bg2x
    A8
    jsr tr_frame
    ldx g_k
    cpx #13
    bne @n
    SFX SFX_THUNK
    ldx g_k
@n:
    inx
    cpx #20
    bne @l
    rts
slide_i:                        ; arrives, knocks against the stop, settles
    .word .loword(-256), .loword(-232), .loword(-208), .loword(-184), .loword(-160), .loword(-136), .loword(-113), .loword(-91)
    .word .loword(-70), .loword(-51), .loword(-34), .loword(-20), .loword(-8), 0, 4, 5, 4, 2, 1, 0

; ---- mosaic: dissolves into big pixels, and out of them
out_mosaic:
    lda #$00
@l:
    sta g_k
    jsr mos_set
    jsr tr_frame
    lda g_k
    inc a
    cmp #16
    bne @l
    rts
in_mosaic:
    lda #$17
    sta tm_sh
    lda #$0F
@l:
    sta g_k
    jsr mos_set
    jsr tr_frame
    lda g_k
    dec a
    bpl @l
    stz mosaic_sh
    lda #$0F
    sta inidisp_sh
    rts
mos_size:                       ; 1, 2, 4 or 8 pixels: a block may not straddle two rows of tiles, their palettes differ
    .byte $07, $17, $17, $17, $37, $37, $37, $37, $77, $77, $77, $77, $77, $77, $77, $77
mos_set:                        ; g_k = 0 sharp .. 15 gone
    A16
    lda g_k
    and #$000F
    tax
    A8
    lda f:mos_size,x
    sta mosaic_sh
    lda #15
    sec
    sbc g_k
    sta inidisp_sh
    rts

; ---- iris and heart: a window table per step, by HDMA
out_iris:
    ldx #$0000
    bra iris_out
out_heart:
    ldx #16
iris_out:
    stx g_pan
    jsr iris_on
    lda #15
@l:
    sta g_k
    jsr iris_set
    jsr tr_frame
    lda g_k
    dec a
    bpl @l
    rts
in_iris:
    ldx #$0000
    bra iris_in
in_heart:
    ldx #16
iris_in:
    stx g_pan
    jsr iris_on
    lda #$17
    sta tm_sh
    lda #$00
@l:
    sta g_k
    jsr iris_set
    jsr tr_frame
    lda g_k
    inc a
    cmp #16
    bne @l
    jmp windows_off

iris_on:
    lda #$33
    sta W12SEL
    lda #$03
    sta W34SEL
    sta WOBJSEL
    stz WBGLOG
    stz WOBJLOG
    lda #$1F
    sta TMW
    lda #$01
    sta $4350
    lda #<WH0
    sta $4351
    lda #^GAL_IRIS
    sta $4354
    lda hdma_sh
    ora #$20
    sta hdma_sh
    rts
iris_set:                       ; step g_k of shape g_pan
    A16
    lda g_k
    and #$00FF
    clc
    adc g_pan
    tax
    lda #.loword(GAL_IRIS)
@m:
    dex
    bmi @got
    clc
    adc #GAL_IRIS_SIZE
    bra @m
@got:
    sta $4352
    A8
    rts
windows_off:
    lda hdma_sh
    and #$DF
    sta hdma_sh
    stz TMW
    stz W12SEL
    stz W34SEL
    stz WOBJSEL
    rts

; ---- fade
out_fade:
    lda #$0F
@l:
    sta g_k
    sta inidisp_sh
    jsr tr_frame
    lda g_k
    sec
    sbc #$02
    bcs @l
    lda #$00
    sta inidisp_sh
    rts
in_fade:
    lda #$17
    sta tm_sh
    lda #$01
@l:
    sta g_k
    sta inidisp_sh
    jsr tr_frame
    lda g_k
    clc
    adc #$01
    cmp #$10
    bcc @l
    lda #$0F
    sta inidisp_sh
    rts

; ------------------------------------------------------------------
; hand the screen back the way the next one expects to find it
leave:
    jsl fade_out
    stz cg_roll
    stz a_on
    stz g_live
    jsr windows_off
    jsl hdma_off
    lda #$E0
    sta COLDATA
    jsl oam_clear
    jsl set_mode1_defaults
    jsl wait_frame
    rts

; ------------------------------------------------------------------
; (last in the file: the harness names a screen by the label before it)
; A = event: its title picture. Any button goes on, and so does waiting.
event_plate:
    ENTER_BANK
    pha
    clc
    adc #GAL_N
    sta g_idx
    lda #$02
    sta g_mode
    stz pause_ok
    jsr begin
    lda #((G_BG2MAP >> 8) | 2)  ; two maps tall: the name waits above the screen
    sta BG2SC
    pla
    cmp #NUM_EVENTS             ; the map of the place comes after the events: the menu's tune carries on
    bcs @tune
    adc #SONG_BADM              ; the event's own tune comes in with the picture
    jsl music_play
@tune:
    jsr load_item
    ldx #PLATE_UP
    stx bg2y
    lda #TR_FADE
    jsr tr_in
    jsr settle
@loop:
    jsr plate_tick
    jsr gal_frame
    lda g_req
    beq @loop
    jsr leave
    jsl ppu_off
    jsl load_text_gfx           ; (the picture sat on the letters)
    LEAVE_BANK
    rtl

PLATE_UP = 95
; the name falls, squashes past its mark, settles; the picture takes the knock
plate_tick:
    ldx g_time
    cpx #PLATE_HOLD
    bcc @on
    lda #REQ_EXIT
    sta g_req
@r:
    rts
@on:
    cpx #PLATE_DROP
    bcc @r
    cpx #(PLATE_DROP + 24)
    bcs @r
    cpx #(PLATE_DROP + 5)
    bne @quiet
    SFX SFX_THUNK
    ldx g_time
@quiet:
    A16
    txa
    sec
    sbc #PLATE_DROP
    tax
    lda f:plate_knock,x
    and #$00FF
    dec a
    sta bg1y
    lda f:drop,x
    and #$00FF
    cmp #$0080
    bcc @pos
    ora #$FF00
@pos:
    eor #$FFFF                  ; -1 - drop: line 0 of the map is screen line 1
    sta bg2y
    A8
    rts
plate_knock: .byte 0, 0, 0, 0, 0, 2, 3, 2, 1, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0

.include "gal_data.inc"
