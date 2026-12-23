; GO FLY A KITE, part 2: everything you see. k_frame_draw builds the whole
; sprite table each frame; kite and pilot frames are DMA'd from RAM (1 KB each)
; only when they change.
.a8
.i16

; The sprite table is built by hand: oam_idx runs on, the high table (x bit 8
; and size) is only touched when a sprite needs it, and hi_at / hi_bit say where.
hi_at:                                  ; by oam_idx: .word byte, bit of this sprite
.repeat 128, I
    .word I / 4, 1 << ((I .mod 4) * 2)
.endrepeat

.macro HIBITS shift             ; Y = oam_idx; keeps X, Y
    phx
    ldx hi_at,y
    lda hi_at+2,y
.if shift
    asl a
.endif
    ora oam_hi,x
    sta oam_hi,x
    plx
.endmacro

oam_open:
    .a16
    stz oam_idx
    ldx #30
@h: stz oam_hi,x
    dex
    dex
    bpl @h
    rts
oam_shut:                       ; hide whatever last frame drew beyond this
    ldx oam_idx
    lda #$F000
@l: cpx k_oamn
    bcs @x
    sta oam_buf,x
    inx
    inx
    inx
    inx
    bra @l
@x: ldx oam_idx
    stx k_oamn
    rts

; ms: X = metasprite list, q_px, q_py = origin, A = tile base | attr << 8
ms:
    .a16
    sta q_ta
    ldy oam_idx
@l: lda a:$0000,x
    cmp #$8000
    beq @end
    clc
    adc q_px
    cmp #241
    bcs @edge
    cpy #512
    bcs @end
    sta oam_buf,y
@y: lda a:$0002,x
    clc
    adc q_py
    cmp #224
    bcs @top
@ok:
    sta oam_buf+1,y
    lda a:$0004,x
    clc
    adc q_ta
    sta oam_buf+2,y
    lda a:$0006,x
    beq @s
    HIBITS 1
@s: iny
    iny
    iny
    iny
@n: txa
    clc
    adc #8
    tax
    bra @l
@end:
    sty oam_idx
    rts
@top:
    cmp #$FFF1
    bcs @ok
@none:
    lda #$F000                  ; off the top or bottom: free the slot
    sta oam_buf,y
    bra @n
@edge:                          ; partly off the side
    cmp #256
    bcc @in
    cmp #$FFF1
    bcc @n
    cpy #512
    bcs @end
    sta oam_buf,y
    lda a:$0002,x
    clc
    adc q_py
    cmp #224
    bcc @e1
    cmp #$FFF1
    bcc @none
@e1:
    HIBITS 0
    bra @y
@in:
    cpy #512
    bcs @end
    sta oam_buf,y
    jmp @y

; a streamed frame of 16x16 blocks: X = its (dx, dy) byte pairs, A = first tile | attr << 8,
; q_n = how many at most, sp_fl = the flips
fr:
    eor sp_fl
    sta q_ta
    ldy oam_idx
    lda q_px                    ; all of it on the screen, or below the bottom of it? then there's
    sec                         ; nothing to clip, and it's a good deal quicker (.asserts by art_kite.py:
    sbc #40                     ; a piece is -40 to 24 off)
    cmp #(216 - 40)
    jcs @l
    lda q_py
    sec
    sbc #60
    cmp #(215 - 60)
    bcs @l
    tya                         ; (nor to run out of)
    cmp #(512 - 48)
    bcs @l
    A8
    lda q_px                    ; x = px + dx, or px - 15 + ~dx when it's mirrored
    stz q_fx
    bit sp_fl+1
    bvc @qx
    dec q_fx
    sbc #14                     ; (carry's clear)
@qx:
    sta q_bx
    lda q_py
    stz q_fy
    bit sp_fl+1
    bpl @qy
    dec q_fy
    clc
    sbc #14
@qy:
    sta q_by
@q: lda a:$0000,x
    cmp #$80
    beq @qe
    eor q_fx
    clc
    adc q_bx
    sta oam_buf,y
    lda a:$0001,x
    eor q_fy
    clc
    adc q_by
    sta oam_buf+1,y
    A16
    lda q_ta
    sta oam_buf+2,y
    inc a
    inc a
    sta q_ta
    HIBITS 1
    iny
    iny
    iny
    iny
    inx
    inx
    A8
    dec q_n
    bne @q
@qe:
    A16
    sty oam_idx
    rts
    .a16
@l: lda a:$0000,x
    and #$00FF
    cmp #$0080
    jeq @end
    bcc @px
    ora #$FF00
@px:
    bit sp_fl
    bvc @nf
    eor #$FFFF                  ; mirrored: -dx - 16
    sec
    sbc #15
@nf:
    clc
    adc q_px
    cmp #256
    bcc @in
    cmp #$FFF1
    bcc @n
    sta oam_buf,y
    HIBITS 0
    bra @y
@in:
    sta oam_buf,y
@y: lda a:$0001,x
    and #$00FF
    cmp #$0080
    bcc @py
    ora #$FF00
@py:
    bit sp_fl
    bpl @nv
    eor #$FFFF                  ; upside down: -dy - 16
    sec
    sbc #15
@nv:
    clc
    adc q_py
    cmp #224
    bcc @yo
    cmp #$FFF1
    bcs @yo
    lda #$F000
    sta oam_buf,y
    bra @n
@yo:
    sta oam_buf+1,y
    lda q_ta
    sta oam_buf+2,y
    HIBITS 1
    iny
    iny
    iny
    iny
@n: inc q_ta
    inc q_ta
    inx
    inx
    dec q_n
    jne @l
@end:
    sty oam_idx
    rts

; one 8x8 at q_px, q_py: A = tile | attr << 8
tile8:
    ldy oam_idx
    cpy #512
    bcs @x
    sta oam_buf+2,y
    lda q_px
    cmp #249
    bcs @x
    sta oam_buf,y
    lda q_py
    cmp #224
    bcs @hide
    sep #$20
    .a8
    sta oam_buf+1,y
    rep #$20
    .a16
    iny
    iny
    iny
    iny
    sty oam_idx
@x: rts
@hide:
    lda #$F000
    sta oam_buf,y
    rts

; A = altitude -> screen y
; what's left below as the kite climbs goes down behind the bank, not in front of
; the pond: k_back = the priority bit to flip for a thing at line A
behind:
    ldy #$0000
    cmp #140
    bcc @f
    ldy #$1000
@f: sty k_back
    rts

scr_y:
    eor #$FFFF
    sec
    adc #WY
    clc
    adc k_cam
    rts

; ------------------------------------------------------------------
; carry set if the picture's down past line 156 (past_x: line X - 1): that late in the tick. A8 or A16
past:
    ldx #157
past_x:
    A8
    lda SLHV
    lda $213F
    lda $213D
    xba
    lda $213D
    and #$01
    xba
    A16
    cmp #225
    bcs @no                     ; (still in the blank)
    stx tmp0
    cmp tmp0
    rts
@no:
    clc
    rts

    .a8
k_frame_draw:
    .a8
    A16
    stz k_busy
    jsr oam_open
    jsr scroll
    jsr swap_tick
    jsr land_lines
    lda k_aq+1
    jsr scr_y
    sta k_ky
    lda k_xq+1
    sta k_kx
    lda k_hot                   ; it shudders on the edge of the red
    beq @nj
    lda k_tick
    and #$0002
    dec a
    clc
    adc k_kx
    sta k_kx
@nj:
    jsr pilot_tick
    jsr draw_gauge
    jsr draw_marks
    jsr draw_parts
    lda k_sink                  ; the raft and all on it sink out of the picture
    cmp #96
    bcs @np
    jsr draw_pilot
@np:
    jsr draw_kite
    jsr draw_bolt
    jsr draw_string
    lda k_sink
    cmp #64
    bcs @high
    jsr draw_friend
@high:
    lda k_cam
    cmp #250
    bcc @low
    jsr draw_tiny
@low:
    jsr draw_visitors
    lda k_sink
    cmp #110
    bcs @notree
    jsr draw_tree
@notree:
    jsr draw_wind
    jsr draw_far
    jsr stream
    jsr rain_tick
    jsr draw_bow
    jsr oam_shut
    jsr sky_slide
    jsr past                    ; a tick that started late (the band's busy too) or had a lot to do: the
    bcc @lit                    ; light can wait a frame. Never two running
    lda k_skl
    eor #$0001
    sta k_skl
    bne @dim
@lit:
    stz k_skl
    jsr light
    jsr light_tick
@dim:
    lda k_hp                    ; (now, well past the top of the picture: any sooner and the land would move
    sta $4362                   ; a frame ahead of everything that stands on it)
    lda k_snd                   ; a crash or a cheer, once there's time to start it
    beq @hush
    ldx #180
    jsr past_x
    bcs @hush
    lda k_snd
    dec a
    stz k_snd
    A8
    jsl sfx_play
    rts
@hush:
    A8
    rts

; ------------------------------------------------------------------ camera, scroll, sky, water
camera:
    .a16
    lda k_state
    jeq @f
    cmp #ST_LOST
    beq @lost
    cmp #ST_END                 ; reeling in: follow the kite, if there is one
    bne @home
    lda k_hide
    jeq @f
    bra @home
@lost:
    lda k_st                    ; watch it go
    cmp #26
    bcs @home
    lda k_lk
    beq @snap
    cmp #LK_GOOSE
    bne @home
@h: stz k_camv
    rts
@snap:                          ; it'll be in Quebec by dark: chase it while it's in the picture
    lda k_hide
    beq @f
    bra @h
@home:                          ; nothing to follow: down to the pond, gathering speed and settling
    lda k_cam
    beq @h
    lsr a
    lsr a
    lsr a
    inc a
    cmp #14
    bcc @s0
    lda #14
@s0:
    cmp k_camv
    beq @s1
    bcc @s1                     ; (closer than that: slow down)
    lda k_camv
    inc a
@s1:
    sta k_camv
    lda k_cam
    sec
    sbc k_camv
    sta k_cam
    lda k_ga                    ; what's flying off keeps its place in the picture: it never crosses the words
    sec
    sbc k_camv
    sta k_ga
    lda k_state
    cmp #ST_LOST
    bne @x
    lda k_lk
    beq @tl
    cmp #LK_GOOSE
    bne @x
@tl:
    lda k_aq+1                  ; and its tail with it
    sec
    sbc k_camv
    sta k_aq+1
    lda k_camv
    asl a
    asl a
    asl a
    asl a
    sta tmp0
    ldx #12
@tn: lda TNA,x
    sec
    sbc tmp0
    sta TNA,x
    dex
    dex
    bpl @tn
    rts
@f:
    stz k_camv
    stz tmp0
    lda k_aq+1
    sec
    sbc #CAM_LOW
    bmi @t
    sta tmp0
    lsr a                       ; the kite climbs in the picture too, a foot in four, up to the callouts
    lsr a
    cmp #26
    bcc @r
    lda #26
@r: eor #$FFFF
    sec
    adc tmp0
    cmp #CAM_MAX
    bcc @ok
    lda #CAM_MAX
@ok:
    sta tmp0
@t:
    lda tmp0
    sec
    sbc k_cam
    inc a                       ; a pixel out is near enough: a kite that hovers mustn't rattle the view
    cmp #3
    bcc @x
    dec a
    bmi @dn
    lsr a
    lsr a
    lsr a
    beq @one
    cmp #12
    bcc @add
    lda #12
    bra @add
@one:
    inc a
@add:
    clc
    adc k_cam
    sta k_cam
@x: rts
@dn:
    cmp #$8000
    ror a
    ldx k_aq+1                  ; near the pond it keeps right up: a dive has to be judged
    cpx #230
    bcc @dc
    cmp #$8000
    ror a
    cmp #$8000
    ror a
@dc:
    cmp #$FFF4
    bcs @add
    lda #$FFF4
    bra @add

; The sky's tables have an entry every two lines, so they just slide; on an odd
; line the first entry is cut to one. Called at the end of a frame's work: by
; then the picture is well past the entry that gets cut.
sky_slide:
    .a16
    ldx k_skyp
    lda #CAM_MAX
    sec
    sbc k_cam
    lsr a
    php
    sta tmp1
    asl a
    asl a
    clc
    adc tmp1
    sta k_skyp
    adc #RAM_BAND
    sta $4372
    adc #BAND_LEN
    sta $4352
    plp
    A8
    lda #$02
    sta f:$7E0000 + RAM_BAND,x
    sta f:$7E0000 + RAM_BAND + BAND_LEN,x
    bcc @e
    ldx k_skyp
    lda #$01
    sta f:$7E0000 + RAM_BAND,x
    sta f:$7E0000 + RAM_BAND + BAND_LEN,x
@e: A16
    rts

scroll:
    lda k_cam                   ; how far the shore has sunk. It comes back a little late:
    jsr sink_of                 ; it never rattles between two lines
    cmp k_lean
    bcs @s
    lda k_cam
    clc
    adc #3
    jsr sink_of
    cmp k_lean
    bcs @k
@s: sta k_lean
@k: lda k_lean
    sta k_sink
    stz tmp0
    lda k_shake
    beq @ns
    cmp #4                      ; a knock down and a settle: 2, 1, 1, 0
    bcc @sq
    lda #3
@sq:
    pha
    dec a
    sta k_shake
    pla
    cmp #3
    lda #1
    adc #0
    sta tmp0
@ns:
    lda k_sink                  ; the shake moves the land and all who stand on it
    clc
    adc tmp0
    sta k_sink
    lda #$FFFF
    sec
    sbc k_sink
    sta bg1y
    lda #(CAM_MAX - 1)
    sec
    sbc k_cam
    sta bg2y                    ; (a knock shakes the ground, not the sky)
    ; map rows come in as the camera climbs or drops (two a frame at most)
    jsr @row
@row:
    lda #CAM_MAX
    sec
    sbc k_cam
    lsr a
    lsr a
    lsr a
    sta tmp1
    sec
    sbc #2
    bmi @lo
    cmp k_row
    bcs @lo
    lda k_row                   ; one more on top
    beq @lo
    dec a
    sta k_row
    bra @load
@lo:
    lda k_row
    clc
    adc #(63 - 31)
    cmp tmp1
    bcs @rx
    lda k_row
    cmp #(SKY_ROWS - 64)
    bcs @rx
    inc k_row
    adc #64
@load:
    sta tmp2
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a
    clc
    adc #RAM_SKY
    sta ptr0
    lda #64
    sta tmp0
    lda tmp2
    and #$003F
    asl a
    asl a
    asl a
    asl a
    asl a
    clc
    adc #VRAM_BG2MAP
    tax
    A8
    lda #$7E
    sta ptr0+2
    lda #$80
    jsl dma_queue
    A16
@rx:
    rts

; A = camera -> how far the near shore has gone down (tools/art_kite.py sink)
sink_of:
    cmp #147
    bcs @hi
    sta tmp0
    asl a
    asl a
    sta tmp1                    ; x4
    asl a
    adc tmp1
    adc tmp0                    ; x13
    sta tmp1
    lda tmp0
    xba
    lsr a
    lsr a                       ; x64
    adc tmp1
    xba
    and #$00FF
    rts
@hi:
    sbc #103
    rts

; BG1 is two pictures one above the other in the map: the shore (rows 0-31) and
; the valley (32-47; the rest is bare). This says which shows on which line:
; nothing, the valley from k_ya, then behind the cloud bank's middle the shore
land_lines:
    lda k_cam
    sec
    sbc #200
    bcs @a
    lda #$0000
@a: lsr a
    lsr a
    lsr a
    lsr a
    cmp #16
    bcc @b
    lda #16
@b: clc
    adc #96
    sta k_ya
    lda #200                    ; it comes up from behind the bank as the kite gets clear of it
    sec
    sbc k_cam
    bcc @k
    adc k_ya
    dec a
    sta k_ya
@k:
    lda k_ht
    eor #$0001
    sta k_ht
    asl a
    asl a
    asl a
    asl a
    tax
    clc
    adc #.loword(HTB)
    pha
    lda #$0001                  ; (its tiles aren't all in yet)
.repeat KT_SWAPS1, I
    and SWST+I*2
.endrepeat
    beq @shore
    lda k_cam
    sec
    sbc #SEAM
    bmi @shore
    cmp #224
    bcc @c
    lda #224
@c: sta tmp1                    ; the changeover
    sec
    sbc k_ya
    beq @shore
    bcc @shore
    sta tmp2
    A8
    lda k_ya
    sta HTB,x
    lda tmp2
    sta HTB+3,x
    lda #$7F
    sta HTB+6,x
    A16
    lda #383
    sta HTB+1,x
    lda #255
    sec
    sbc k_ya
    sta HTB+4,x
    lda bg1y
    sta HTB+7,x
    stz HTB+9,x
    ldy tmp1
    cpy #224
    bcc @go
    A8
    stz HTB+6,x
    A16
    bra @go
@shore:
    A8
    lda #$7F
    sta HTB,x
    A16
    lda bg1y
    sta HTB+1,x
    stz HTB+3,x
@go:
    pla
    sta k_hp
    rts

; Half of BG1's tiles belong to the shore below the clouds and to the valley
; above them. They change places a piece a frame, out of sight behind the bank
swap_tick:
    lda k_cam
    sec
    sbc k_camo
    sta tmp1                    ; (two frames ahead)
    bpl @v
    eor #$FFFF
    inc a
@v: ldy #1
    cmp #7
    bcc @one
    iny                         ; two a frame when it's in a hurry
@one:
    sty tmp3
    lda tmp1
    asl a
    clc
    adc k_cam
    bpl @p
    lda #$0000
@p: sta tmp2
    lda k_cam
    sta k_camo
    lda txt_dirty
    and #$00FF
    bne @x
    ldx #$0000
@l: txa
    lsr a
    lsr a
    tay
    lda kt_swaps+6,x
    sec
    sbc tmp2                    ; under 0 or so: the valley
    clc
    adc #2
    sta tmp1
    lda SWST,y
    beq @sh
    lda tmp1                    ; (it's the valley now: a little lower before it goes back)
    sec
    sbc #6
    bmi @n
    lda #$0000
    bra @do
@sh:
    lda tmp1
    bpl @n
    lda #$0001
@do:
    sta SWST,y
    phx
    pha
    lda kt_swaps+2,x
    sta tmp0
    pla
    beq @lo
    lda #.loword(kg_hi)
    bra @src
@lo:
    lda #.loword(kg_lo)
@src:
    clc
    adc kt_swaps+4,x
    sta ptr0
    lda kt_swaps,x
    tax
    A8
    lda #^kg_lo
    sta ptr0+2
    lda #$80
    jsl dma_queue
    A16
    plx
    inc k_busy
    dec tmp3
    beq @x
@n: txa
    clc
    adc #8
    tax
    cpx #(KT_SWAPS*8)
    bne @l
@x: rts
.assert ^kg_lo = ^kg_hi, error, "the two faces of the swapped tiles share a bank"

; the land's five palettes for this height: no more pond, no more shore, then
; the valley's evening; and by the pond the ripples' three colours go round
water_tick:
    lda k_cam
    jsr @of
    cmp k_dusk
    beq @same
    bcs @new
    lda k_cam
    clc
    adc #5
    jsr @of
    cmp k_dusk
    bcs @same
@new:
    sta k_dusk
    jmp land_now
@same:
    lda k_dusk
    bne @x
    lda k_tick
    and #$000F
    cmp #$000A
    bne @x
    lda k_shim                  ; (the storm's light has to know how far they've got)
    inc a
    cmp #3
    bcc @sh
    lda #$0000
@sh:
    sta k_shim
    ldx #(45*2)
@p: lda pal_buf,x
    sta tmp0
    lda pal_buf+2,x
    sta pal_buf,x
    lda pal_buf+4,x
    sta pal_buf+2,x
    lda tmp0
    sta pal_buf+4,x
    txa
    clc
    adc #32
    tax
    cpx #((45+48)*2)
    bne @p
    A8
    lda #$01
    sta pal_dirty
    A16
@x: rts
@of:
    ldx #$0000
    cmp #166
    bcc @ox
    inx
    cmp #235
    bcc @ox
    inx
    sec
    sbc #300
    bcc @ox
@o1:
    sbc #38
    bcc @ox
    inx
    cpx #9
    bne @o1
@ox:
    txa
    rts

; ------------------------------------------------------------------ the light
; COLDATA, line by line: a little shade behind the HUD's two rows (more when the clouds go by
; up there), and in the storm the bank of cloud is heavy underneath
light:
    lda k_ht                    ; (land_lines turned it over)
    beq @t
    lda #NHTC
@t: tax
    clc
    adc #.loword(HTC)
    pha
    lda k_flash
    beq @dark
    dec k_flash                 ; lightning: a wash of white, dying away
    lda k_flash
    asl a
    inc a
    sta tmp1
    A8
    lda #$33                    ; (the string and its billow too)
    sta cgadsub_sh
    lda tmp1
    sta tmp2
    lda #$7F
    jsr @put
    lda #$7F
    jsr @put
    jmp @end
    .a16
@dark:
    ldy #0                      ; the HUD's: a scrap or two of cloud up there,
    lda k_cam
    cmp #18
    bcc @h
    cmp #126
    bcs @h
    ldy #24                     ; ...the whole bank,
    cmp #28
    bcc @h1
    cmp #116
    bcc @h
@h1:
    ldy #12                     ; ...or just its edge
@h: lda k_lit                   ; (the storm's dark enough)
    cmp #4
    bcc @h2
    ldy #36
@h2:
    A8
    lda #$A3
    sta cgadsub_sh
    lda #4
    sta tmp2
    lda #25                     ; 26 lines of it, and it thins out below them: 2, 2, 2
    sta tmp1
@hs:
    lda #1                      ; (a write is two colours: red and green go in on the first line, blue on the next)
    sta HTC,x
    lda hud_dim,y
    sta HTC+1,x
    lda hud_dim+1,y
    sta HTC+2,x
    lda tmp1
    sta HTC+3,x
    lda hud_dim+2,y
    sta HTC+4,x
    sta HTC+5,x
    iny
    iny
    iny
    A16
    txa
    clc
    adc #6
    tax
    A8
    lda #1
    sta tmp1
    dec tmp2
    bne @hs
    A16                         ; the belly of the bank: five steps of eight lines, down to its edge
    lda k_lit
    beq @rest
    lda k_cam
    sec
    sbc #(24 + 40 + 32)         ; lines from here to where that starts
    bcs @b0
    lda #$0000
@b0:
    cmp #192
    bcs @rest
@b1:
    cmp #$0000
    beq @b3
    ldy #100
    cmp #101
    bcs @b2
    tay
@b2:
    sty tmp6
    sec
    sbc tmp6
    pha
    A8
    lda #$00
    jsr @shade
    A16
    pla
    bra @b1
@b3:
    ldy #$0001
@b4:
    sty tmp5
    tya                         ; this step's last line, from the end of the HUD
    asl a
    asl a
    asl a
    clc
    adc k_cam
    sec
    sbc #(24 + 40 + 32)
    bmi @b6
    beq @b6
    cmp #8
    bcc @b5
    lda #8
@b5:
    pha
    lda tmp5
    cmp #5                      ; 1, 2, 3, 4, 4 ... by how far over it is
    bne :+
    lda #4
:   tay
    lda #$0000
:   clc
    adc k_lit
    dey
    bne :-
    lsr a
    lsr a
    lsr a
    ply
    A8
    jsr @shade
    A16
@b6:
    ldy tmp5
    iny
    cpy #6
    bne @b4
@rest:
    A8
    lda #$00
    ldy #$7F
    jsr @shade
@end:
    stz HTC,x
    A16
    pla
    sta $4332
    rts
@shade:                         ; Y lines darker by A; blue goes last: three quarters
    .a8
    sta tmp1
    lsr a
    lsr a
    sta tmp2
    lda tmp1
    sec
    sbc tmp2
    sta tmp2
    tya
@put:                           ; A lines: tmp1 = red and green, tmp2 = blue
    sta HTC,x
    lda tmp1
    ora #$60
    sta HTC+1,x
    lda tmp2
    ora #$80
    sta HTC+2,x
    inx
    inx
    inx
    rts
    .a16

; What the HUD's shade takes away: red most, then green, blue least, so white cloud goes the blue of the
; sky up there and not grey. Four steps each: the bar, and what thins out under it
.macro DIM r, g, b
    .byte $20|(r), $40|(g), $80|(b)
    .byte $20|((r)*3/4), $40|((g)*3/4), $80|((b)*3/4)
    .byte $20|((r)/2), $40|((g)/2), $80|((b)/2)
    .byte $20|((r)/4), $40|((g)/4), $80|((b)/4)
.endmacro
hud_dim:
    DIM 11, 6, 1
    DIM 16, 10, 3
    DIM 20, 14, 5
    DIM 2, 2, 2

; ------------------------------------------------------------------ the rainbow
; after the storm, behind the trees: its tiles go where the plane's banners were (four
; rows, a row a frame), its colours in with the string's, out of the blue
draw_bow:
    lda k_storm
    cmp #2
    bne @x
    lda k_bow
    cmp #4
    bcs @up
    lda k_busy
    ora txt_dirty
    and #$00FF
    bne @x
    stz k_pon
    lda k_bow
    asl a                       ; x 384
    adc k_bow
    xba
    lsr a
    clc
    adc #.loword(kg_bow)
    sta ptr0
    lda #384
    sta tmp0
    lda k_bow
    xba
    clc
    adc #(VR_SHEET + 12*256)
    tax
    A8
    lda #^kg_bow
    sta ptr0+2
    lda #$80
    jsl dma_queue
    A16
    inc k_bow
@x: rts
@up:
    lda k_cam
    cmp #110
    bcs @x
    lda k_lit
    cmp #5
    bcs @x
    lda k_bow
    cmp #(4 + 8*5)
    bcs @full
    inc k_bow
    sec
    sbc #4
    ldy #$FFFF                  ; a step every five frames
@d: iny
    sec
    sbc #5
    bcs @d
    tya
    sta tmp0
    asl a
    asl a
    asl a
    sec
    sbc tmp0
    asl a
    tax                         ; x 14 bytes
    ldy #$0000
@c: lda kg_bowpal,x
    sta pal_buf+480+6,y
    inx
    inx
    iny
    iny
    cpy #14
    bne @c
    A8
    lda #$01
    sta pal_dirty
    A16
@full:
    lda #128
    sta q_px
    lda k_cam
    sta q_py
    ldx #.loword(ms_bow)
    lda #((PAL_ROPE - $10) << 8)
    jmp ms

; ------------------------------------------------------------------ kite and pilot frames to VRAM
stream:
    jsr water_tick
    lda k_hide
    ora k_busy
    bne @p
    lda k_kfw
    cmp k_kf
    beq @p
    sta k_kf
    cmp #FAR_FR
    bcs @far
    xba
    asl a
    asl a
    clc
    adc k_buf
    sta ptr0
    lda #1024
    ldx #VR_KITE
    bra @q
@far:                           ; the small ones: 256 bytes on each of two rows
    sbc #FAR_FR
    xba
    asl a
    clc
    adc #17*1024
    adc k_buf
    sta ptr0
    lda #256
    ldx #VR_KITE
    jsr @q
    lda ptr0
    clc
    adc #256
    sta ptr0
    lda #256
    ldx #(VR_KITE + $100)
@q: sta tmp0
    A8
    lda #$7F
    sta ptr0+2
    lda #$80
    jsl dma_queue
    A16
@p: rts
FAR_FR = 64                     ; k_kfw + this: the kite from far off

; the pilot's tiles go in the queue BEFORE the sprites are laid out: both land
; in the same vblank, so the layout has to be the one the new tiles want. Their head
; goes with them if this frame holds it another way
stream_pilot:
    lda k_sink                  ; (out of sight)
    cmp #96
    bcs @x
    lda txt_dirty               ; (never on top of a text upload)
    ora k_busy
    and #$00FF
    bne @x
    lda k_pf
    cmp k_pfv
    bne @go
    jmp stream_friend           ; (one of them a frame)
@x: rts
@go:
    sta k_pfv
    xba
    asl a
    asl a
    clc
    adc #RAM_PILOT
    sta ptr0
    lda #1024
    sta tmp0
    ldx #VR_PILOT
    A8
    lda #$7E
    sta ptr0+2
    lda #$80
    jsl dma_queue
    A16
    lda k_pfv
    asl a
    asl a
    clc
    adc k_ntab
    tax
    lda a:$0002,x
    and #$00FF
    cmp k_hv
    beq @x
    sta k_hv
    ldy #RAM_HEAD
    ldx #VR_HEAD
; a head, 32x32: A = which, Y = whose, X = where to: two sends of eight tiles
send_head:
    xba
    asl a
    sta ptr0
    tya
    clc
    adc ptr0
    sta ptr0
    lda #256
    sta tmp0
    A8
    lda #$7E
    sta ptr0+2
    lda #$80
    jsl dma_queue
    A16
    lda ptr0
    clc
    adc #256
    sta ptr0
    txa
    clc
    adc #$0100
    tax
    A8
    lda #$80
    jsl dma_queue
    A16
    rts

; the friend's body and head, when they change
stream_friend:
    lda k_pal
    cmp k_palv
    beq @x
    lda k_sink
    cmp #64
    bcs @x
    lda k_pal
    sta k_palv
    asl a
    tax
    lda fbod_t,x
    clc
    adc k_fbod
    sta ptr0
    lda #256
    sta tmp0
    ldx #VR_FRIEND
    A8
    lda #^kg_friend
    sta ptr0+2
    lda #$80
    jsl dma_queue
    A16
    lda ptr0
    clc
    adc #256
    sta ptr0
    lda #128
    sta tmp0
    ldx #(VR_FRIEND + $100)
    A8
    lda #$80
    jsl dma_queue
    A16
    lda k_palv
    asl a
    asl a
    asl a
    tax
    lda kt_fneck+4,x
    cmp k_fhv
    beq @x
    sta k_fhv
    ldy #RAM_HEAD2
    ldx #(VR_HEAD + 8*16)
    jmp send_head
@x: rts
fbod_t: .word 0, 384, 2*384, 0, 3*384

; heading -> 0..63: a quarter turn is drawn, the rest is flips
draw_kite:
    lda k_hide
    beq @go
    rts
@go:
    lda k_cam                   ; it shrinks away inside the cloud: big below, small above
    ldx k_far
    bne @isfar
    cmp #146
    bcc @sz
    bra @puff
@isfar:
    cmp #130
    bcs @sz
@puff:
    lda k_wisp
    bne @sz
    lda #16
    sta k_wisp
@sz:
    lda k_wisp
    beq @nw
    dec k_wisp
    cmp #9
    bne @w1
    lda k_far
    eor #$0001
    sta k_far
@w1:
    jsr draw_wisps
@nw:
    lda k_busy                  ; no room for a new picture this time: the old one stays, way up and all
    beq @new
    lda k_kf
    bpl @old
@new:
    stz k_kfl
    lda k_th+1
    clc
    adc #2
    lsr a
    lsr a
    and #$003F
    cmp #17
    bcc @r
    cmp #33
    bcs @left
    eor #$FFFF                  ; pointing down and right
    sec
    adc #32
    ldx #$8000
    bra @f
@left:
    cmp #48
    bcs @ul
    sbc #31                     ; (carry clear: 32) down and left
    ldx #$C000
    bra @f
@ul:
    eor #$FFFF
    sec
    adc #64
    ldx #$4000
@f: stx k_kfl
@r:
    ldx k_far
    beq @r1
    ora #FAR_FR
@r1:
    sta k_kfw
@old:
    ; its hat, if it's wearing one, on the end of the tail
    lda k_hat
    cmp #1
    bne @nh
    lda TNX+10
    lsr a
    lsr a
    lsr a
    lsr a
    sta q_px
    lda TNA+10
    lsr a
    lsr a
    lsr a
    lsr a
    jsr scr_y
    clc
    adc #6
    sta q_py
    ldx #.loword(ms_hat)
    lda #(MS_HAT_BASE + 64 + ((PAL_PILOT) << 8))
    jsr ms
@nh:
    lda k_kfw
    and #(FAR_FR - 1)
    asl a
    asl a
    asl a
    asl a
    sta tmp0
    lda #8
    sta q_n
    lda k_kind
    asl a
    tax
    lda k_kfw
    cmp #FAR_FR
    lda kf_tab,x
    bcc @big
    lda #4
    sta q_n
    lda kf_far,x
@big:
    clc
    adc tmp0
    tax
    lda k_kx
    sta q_px
    lda k_ky
    sta q_py
    lda k_kfl
    sta sp_fl
    lda k_zap                   ; lit up like a Christmas tree
    beq @pk
    lda frame
    and #$0004
    beq @pk
    lda #(PAL_FX << 8)          ; (the wrong colours: white edges, blue insides)
    bra @pz
@pk:
    lda #(PAL_KITE << 8)
@pz:
    jsr fr
    stz sp_fl
    ; the tail
    lda k_kind
    asl a
    tax
    lda tail_t,x
    sta q_m
    lda tail_t2,x
    sta q_d
    ldx #$0002
@t: phx
    lda TNX,x
    lsr a
    lsr a
    lsr a
    lsr a
    sec
    sbc #4
    sta q_px
    lda TNA,x
    lsr a
    lsr a
    lsr a
    lsr a
    jsr scr_y
    sec
    sbc #4
    sta q_py
    lda q_m
    ldy q_d
    sty q_m
    sta q_d
    jsr tile8
    plx
    inx
    inx
    cpx #12
    bne @t
    rts
kf_tab:  .addr kt_kite0, kt_kite1, kt_kite2
kf_far:  .addr kt_far0, kt_far1, kt_far2
tail_t:  .word T_TAIL0 | (PAL_KITE << 8), T_TAIL1 | (PAL_KITE << 8), T_TAIL2 | (PAL_KITE << 8)
tail_t2: .word T_TAIL3 | (PAL_KITE << 8), T_TAIL1 | ((PAL_KITE | $40) << 8), T_TAIL2 | ((PAL_KITE | $40) << 8)

; the tail: each knot is dragged by the one before, down and downwind
tail_tick:
    ldx #(17*16*2)
    ldy #(6*16)
    lda k_far
    beq @sz
    ldx #(12*16*2)
    ldy #(4*16)
@sz:
    stx tmp3
    sty tmp4
    lda k_th+1
    jsr sine
    lda tmp3
    jsr smul
    sta tmp0
    lda k_xq+1
    asl a
    asl a
    asl a
    asl a
    sec
    sbc tmp0
    sta TNX
    lda k_th+1
    clc
    adc #64
    jsr sine
    lda tmp3
    jsr smul
    sta tmp0
    lda k_aq+1
    asl a
    asl a
    asl a
    asl a
    sec
    sbc tmp0
    sta TNA
    ldx #$0002
@n: txa
    asl a
    asl a
    asl a
    asl a
    sta tmp1
    lda k_tick
    asl a
    asl a
    sec
    sbc tmp1
    phx
    jsr sine
    plx
    xba                         ; a signed byte, x 3/8
    and #$FF00
    cmp #$8000
    ror a
    sta tmp1
    cmp #$8000
    ror a
    clc
    adc tmp1
    cmp #$8000
    ror a
    xba
    and #$00FF
    cmp #$0080
    bcc @ps
    ora #$FF00
@ps:
    clc
    adc #20
    clc
    adc TNX-2,x
    sec
    sbc TNX,x
    cmp #$8000
    ror a
    clc
    adc TNX,x
    sta TNX,x
    lda TNA-2,x
    sec
    sbc tmp4
    sec
    sbc TNA,x
    cmp #$8000
    ror a
    clc
    adc TNA,x
    sta TNA,x
    inx
    inx
    cpx #14
    bne @n
    rts

; ------------------------------------------------------------------ the string
; A curve from the hand to the kite that sags as the tension drops, drawn as
; one unbroken pixel line of 8x8 pieces (T_LINE0..8 steep, 9..17 shallow).
; The kite flies in front of the bank of cloud and the pilot's under it. So the string comes
; down from the kite in front of the cloud, goes into it behind a billow (k_dip), and is out
; again below its underside.
draw_string:
    jsr rope_foot
    stz k_dip
    lda k_state
    beq @fly
    cmp #ST_LOST
    beq @lost
    cmp #ST_END
    beq @end
@no:
    rts
@end:
    lda k_hide
    bne @no
@fly:
    lda #46                     ; how far below the kite that is
    ldx k_far
    beq @bg
    lda #32
@bg:
    clc
    adc k_ky
    sta k_dip
    clc
    adc #(8 + 18)               ; no cloud to speak of between there and the bottom of it
    cmp k_cam
    bcc @dp
    stz k_dip
@dp:
    lda k_kx
    sta q_px
    lda k_ky
    inc a
    inc a
    sta q_py
    lda k_t+1
    and #$00FF
    eor #$FFFF
    sec
    adc #232
    bpl @sg
    lda #$0000
@sg:
    lsr a
    ldx k_stall
    bne @sag
    lsr a
    bra @sag
@lost:
    lda k_lk
    cmp #LK_RAFT
    bne *+3
    rts
    cmp #LK_TREE
    bne @loose
    lda #226
    sta q_px
    lda #146
    sta q_py
    lda #40
    bra @sag
@loose:
    lda k_sx
    sta q_px
    lda k_sy
    sta q_py
    lda k_st                    ; it lies down on the water, no lower
    lsr a
    ldx k_sy
    cpx #WY
    bcc @lo
    cmp #10
    bcc @sag
    lda #10
    bra @sag
@lo:
    cmp #40
    bcc @sag
    lda #40
@sag:
    sta q_c
    ; quadratic, in 1/64 px: P = A + b k/16 + a k^2/256
    ; a = A - 2C + B, b = 2(C - A), C = the middle + the sag
    lda k_ex
    clc
    adc q_px
    adc q_c
    lsr a                       ; (it droops twice as much as it bellies out)
    sta tmp1                    ; Cx
    lda k_hot
    beq @nv
    lda k_tick                  ; it hums, wider and wider
    and #$0002
    beq @hm
    lda k_strain
    clc
    adc tmp1
    bra @hs
@hm:
    lda tmp1
    sec
    sbc k_strain
@hs:
    sta tmp1
@nv:
    lda k_ey
    clc
    adc q_py
    cmp #$8000
    ror a
    clc
    adc q_c
    sta tmp2                    ; Cy
    lda k_ex
    sec
    sbc tmp1
    sec
    sbc tmp1
    clc
    adc q_px
    sta tmp3                    ; ax
    lda k_ey
    sec
    sbc tmp2
    sec
    sbc tmp2
    clc
    adc q_py
    sta tmp4                    ; ay
    lda tmp1
    sec
    sbc k_ex
    asl a
    asl a
    asl a
    sta q_dx                    ; 4b
    lda tmp3
    cmp #$8000
    ror a
    sta q_ddx                   ; a/2
    cmp #$8000
    ror a
    clc
    adc q_dx
    sta q_dx
    lda tmp2
    sec
    sbc k_ey
    asl a
    asl a
    asl a
    sta q_dy
    lda tmp4
    cmp #$8000
    ror a
    sta q_ddy
    cmp #$8000
    ror a
    clc
    adc q_dy
    sta q_dy
    lda k_ex                    ; the sums are unsigned: everything + 96
    sta q_wx
    clc
    adc #96
.repeat 6
    asl a
.endrepeat
    sta tmp5
    lda k_ey
    sta q_wy
    clc
    adc #96
.repeat 6
    asl a
.endrepeat
    sta tmp6
    lda #$FFFF
    sta k_dipx
    lda k_cam                   ; the bank's underside
    sec
    sbc #18
    bcs @bk
    lda #$0000
@bk:
    ldx k_dip
    bne @bk1
    ldx k_state                 ; all of it in front, then (a kite that's flying, that is)
    cpx #ST_LOST
    beq @bk1
    ldx k_cam
    cpx #(18 + 200)
    bcs @bk1
    lda #$0000
@bk1:
    sta q_c
    lda #8                      ; eight straight bits, two steps of the curve each
    sta q_n
    ldy oam_idx                 ; (a place in front of it for the billow)
    sty k_dipo
    cpy #512
    bcs @k
    lda #$F000
    sta oam_buf,y
    iny
    iny
    iny
    iny
@k:
.repeat 2
    lda tmp5
    clc
    adc q_dx
    sta tmp5
    lda q_dx
    clc
    adc q_ddx
    sta q_dx
    lda tmp6
    clc
    adc q_dy
    sta tmp6
    lda q_dy
    clc
    adc q_ddy
    sta q_dy
.endrepeat
    lda tmp5
.repeat 6
    lsr a
.endrepeat
    sec
    sbc #96
    sta q_tx
    lda tmp6
.repeat 6
    lsr a
.endrepeat
    sec
    sbc #96
    sta q_ty
    ; towards (q_tx, q_ty): how far each way, and which ways those are
    ldx #(PAL_ROPE << 8)
    lda q_tx
    sec
    sbc q_wx
    bpl @ax
    eor #$FFFF
    inc a
    ldx #((PAL_ROPE << 8) | $4000)
@ax:
    sta q_rx
    stx q_mf
    lda q_ty
    sec
    sbc q_wy
    beq @ay
    bpl @ay
    eor #$FFFF
    inc a
    tax
    lda q_mf
    ora #$8000
    sta q_mf
    txa
@ay:
    sta q_ry
    bra @walk
@kn:
    dec q_n
    jne @k
    sty oam_idx
    rts
@walk:
    lda q_ry
    cmp q_rx
    bcc @flat
    cmp #8
    bcc @kn
    cmp #32                     ; steep: 8 rows
    bcc @s1
    lda #31
@s1:
    asl a
    asl a
    asl a
    asl a
    asl a
    ora q_rx                    ; (no more than 31 unless both are)
    cmp #(32*32)
    bcc @s2
    lda #(32*32 - 1)
@s2:
    tax
    lda kt_ratio,x
    and #$00FF
    sta tmp3
    adc #T_LINE0                ; (carry's clear: the shifts dropped nothing)
    ora q_mf
    sta q_m
    lda q_rx
    sec
    sbc tmp3
    bcs @s3
    lda #$0000
@s3:
    sta q_rx
    lda q_ry
    sec
    sbc #8
    sta q_ry
    lda #8
    sta tmp4
    bra @emit
@flat:
    lda q_rx
    cmp #8
    bcc @kn
    cmp #32
    bcc @f1
    lda #31
@f1:
    asl a
    asl a
    asl a
    asl a
    asl a
    ora q_ry
    cmp #(32*32)
    bcc @f2
    lda #(32*32 - 1)
@f2:
    tax
    lda kt_ratio,x
    and #$00FF
    sta tmp4
    adc #T_LINE9
    ora q_mf
    sta q_m
    lda q_ry
    sec
    sbc tmp4
    bcs @f3
    lda #$0000
@f3:
    sta q_ry
    lda q_rx
    sec
    sbc #8
    sta q_rx
    lda #8
    sta tmp3
@emit:                          ; tmp3 = step in x, tmp4 = step in y
    bit q_m
    bvs @left
    lda q_wx
    tax
    clc
    adc tmp3
    sta q_wx
    bra @xs
@left:
    lda q_wx
    sec
    sbc #7
    tax
    lda q_wx
    sec
    sbc tmp3
    sta q_wx
@xs:
    cpx #249                    ; (X = its left edge)
    bcs @wk
    stx spr_x
    lda q_m
    bmi @up
    lda q_wy
    tax
    clc
    adc tmp4
    sta q_wy
    txa
    bra @ys
@up:
    lda q_wy
    tax
    sec
    sbc tmp4
    sta q_wy
    txa
    sec
    sbc #7
@ys:
    cmp #224
    bcs @wk1
    cmp q_c                     ; below the clouds it's in front of everything
    bcs @fr
    cmp k_dip                   ; and so it is up by the kite
    bcs @bh
    bit k_dipx
    bpl @fr
    jsr dip_at
    lda oam_tmp
@fr:
    xba
    ora spr_x
    sta oam_buf,y
    lda q_m
    ora #$1000
    bra @bh1
@bh:
    xba
    ora spr_x
    sta oam_buf,y
    lda q_m
@bh1:
    sta oam_buf+2,y
    iny
    iny
    iny
    iny
    cpy #512
    bcs @x
@wk1:
    jmp @walk
@wk:                            ; off the side: on with it all the same
    lda q_wy
    bit q_m
    bmi @wu
    clc
    adc tmp4
    bra @ws
@wu:
    sec
    sbc tmp4
@ws:
    sta q_wy
    jmp @walk
@x: sty oam_idx
    rts

; the first piece of string (from below) that's in front of the cloud: where it crosses the line
; k_dip, a billow. A = the piece's top; k_wx, q_wy are already at its far end. Keeps Y
dip_at:
    sta oam_tmp
    phy
    lda q_wy                    ; how much of the piece is above the line, of its tmp4 rows
    sec
    sbc k_dip
    bcc @s
    lda #$0000
@s: eor #$FFFF
    inc a
    cmp #8
    bcc @s1
    lda #8
@s1:
    ldx tmp4                    ; (a shallow one: near enough)
    cpx #8
    bne @far
    sta tmp1                    ; x * rows / 8
    lda #$0000
    ldx tmp3
    beq @got
@m: clc
    adc tmp1
    dex
    bne @m
    lsr a
    lsr a
    lsr a
@got:
    bit q_m                     ; back along the piece from its end
    bvs @l
    eor #$FFFF
    inc a
@l: clc
    adc q_wx
    bra @x0
@far:
    lda q_wx
@x0:
    sta k_dipx
    bpl @x1
    stz k_dipx                  ; (off the left: nobody sees it)
    bra @no
@x1:
    cmp #248
    bcs @no
    lsr a                       ; is there cloud there at all?
    lsr a
    lsr a
    tax
    lda kt_crest,x
    and #$00FF
    clc
    adc k_cam
    sec
    sbc #(96 - 5)
    bmi @yes
    cmp k_dip
    bcs @no
@yes:
    lda k_dip
    cmp #216
    bcs @no
    ldy k_dipo
    cpy #512
    bcs @no
    sec
    sbc #8
    bmi @no
    xba
    sta tmp1
    lda k_dipx
    sec
    sbc #8
    bmi @no
    ora tmp1
    sta oam_buf,y
    HIBITS 1
    lda k_cam                   ; hardly any way in: a small one
    sec
    sbc #(18 + 22)
    cmp k_dip
    lda #(MS_PUFF_B_BASE + 64 + ((PAL_ROPE + $10) << 8))
    bcs @big
    lda #(MS_PUFF_S_BASE + 64 + ((PAL_ROPE + $10) << 8))
@big:
    sta oam_buf+2,y
@no:
    ply
    rts

; where the string starts, and how it's bearing up
rope_foot:
    lda k_hx
    sta k_ex
    lda k_hy
    sta k_ey
    lda k_cam                   ; off the bottom of the picture it's led over to the tiny raft
    sec
    sbc #200
    bcc @dye
    asl a
    cmp #127
    bcs @raft
    sta tmp7
    lda #(KT_RAFT_X + 1)
    sec
    sbc k_hx
    jsr smul
    asl a
    clc
    adc k_hx
    sta k_ex
    lda k_ya
    clc
    adc #(KT_RAFT_Y - 7)
    sec
    sbc k_hy
    jsr smul
    asl a
    clc
    adc k_hy
    sta k_ey
    bra @dye
@raft:
    lda #(KT_RAFT_X + 1)
    sta k_ex
    lda k_ya
    clc
    adc #(KT_RAFT_Y - 7)
    sta k_ey
@dye:                           ; white, straw, amber, orange, red: then you've had your warning
    ldx #$0000
    lda k_state
    bne @set
    lda k_hot
    bne @red
    lda k_t+1
    and #$00FF
    cmp #180
    bcc @set
    inx
    cmp #196
    bcc @set
    inx
    cmp #212
    bcc @set
    inx
    bra @set
@red:
    lda k_red
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    clc
    adc #4
    cmp #7
    bcc @r1
    lda k_tick                  ; (the last second: it flickers)
    lsr a
    lsr a
    lda #6
    adc #0
@r1:
    tax
@set:
    txa
    cmp k_strain
    bne rope_dye
    rts
rope_dye:                       ; A = 0-7
    sta k_strain
    asl a
    asl a
    tax
    lda rope_cols,x
    sta pal_buf+480+2
    lda rope_cols+2,x
    sta pal_buf+480+4
    A8
    lda #$01
    sta pal_dirty
    A16
    rts
.define RGB15(r, g, b) ((r) | ((g) << 5) | ((b) << 10))
rope_cols:                      ; the line and its shadow
    .word RGB15(31,31,31), RGB15(4,6,12)
    .word RGB15(31,30,22), RGB15(4,6,12)
    .word RGB15(31,28,12), RGB15(6,6,10)
    .word RGB15(31,24,5),  RGB15(8,5,8)
    .word RGB15(31,18,2),  RGB15(10,4,6)
    .word RGB15(31,12,2),  RGB15(12,3,5)
    .word RGB15(31,6,4),   RGB15(13,2,5)
    .word RGB15(31,24,20), RGB15(16,2,4)

; ------------------------------------------------------------------ the pilot
; picks a frame from how hard the kite's pulling, slides and flies accordingly
pilot_tick:
    stz tmp2                    ; feet off the deck
    lda #(PILOT_X*256)
    sta tmp1                    ; where the feet want to be
    lda k_state
    jeq @fly
    cmp #ST_LOST
    jeq @lost
    cmp #ST_NEXT
    beq @next
    ; the end
    lda k_hide
    beq @reel
    lda #PF_SHRUG
    jmp @set
@next:
@hold:
    lda #PF_HOLD
    jmp @set
@reel:
    lda k_st
    cmp #64
    bcs @yay
    jmp @crank
@yay:
    lda k_tick
    lsr a
    lsr a
    lsr a
    and #$0001
    adc #PF_CHEER0
    jmp @set
@lost:
    lda k_lk
    beq @fall
    cmp #LK_RAFT
    beq @fall
    lda k_st
    cmp #36
    bcc @sad
    lda #PF_SHRUG
    jmp @set
@sad:
    lda #PF_SAD
    jmp @set
@fall:
    lda k_px                    ; whoops: over backwards
    sta tmp1
    lda k_st
    cmp #14
    bcs @butt
    lda k_px
    sec
    sbc #$0140
    sta k_px
    lda #5
    sta tmp2
    lda #PF_FALL0
    jmp @set
@butt:
    lda #PF_BUTT
    jmp @set
@fly:
    lda k_zap
    beq @nzap
    lda frame                   ; you can see his bones
    and #$0004
    beq @nzap
    lda #PF_ZAP
    sta k_pf
    stz k_pfh
    jmp @held
@nzap:
    lda k_stall
    bne @run
    lda k_t+1
    and #$00FF
    cmp #T_RED
    jcs @air
    cmp #212
    jcs @drag
    ldx pad
    phx
    pla
    and #PAD_B
    beq @nb
    lda k_tick
    lsr a
    lsr a
    lsr a
    and #$0001
    clc
    adc #PF_OUT0
    jmp @set
@nb:
    lda k_t+1
    and #$00FF
    cmp #186
    bcs @hard
    lda pad
    and #PAD_A
    bne @crank
    lda k_t+1
    and #$00FF
    cmp #146
    bcs @lean
    lda k_tick
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    and #$0001
    adc #PF_CALM0
    jmp @set
@crank:
    lda k_tick
    lsr a
    lsr a
    and #$0003
    clc
    adc #PF_REEL0
    jmp @set
@lean:
    lda k_tick
    lsr a
    lsr a
    lsr a
    lsr a
    and #$0001
    clc
    adc #PF_LEAN0
    jmp @set
@run:
    lda k_tick
    lsr a
    lsr a
    lsr a
    and #$0001
    clc
    adc #PF_RUN0
    ldx #(44*256)
    stx tmp1
    bra @set
@hard:
    lda #(70*256)
    sta tmp1
    lda k_tick
    lsr a
    lsr a
    and #$0001
    clc
    adc #PF_HARD0
    bra @set
@drag:
    lda #(88*256)
    sta tmp1
    lda k_tick
    lsr a
    lsr a
    and #$0001
    clc
    adc #PF_DRAG0
    bra @set
@air:
    lda #(92*256)
    sta tmp1
    lda k_red
    lsr a
    cmp #20
    bcc @a1
    lda #20
@a1:
    clc
    adc #6
    sta tmp2
    lda k_tick
    lsr a
    lsr a
    and #$0001
    clc
    adc #PF_AIR0
@set:
    ldx k_state                 ; a pose holds five frames at least, however fast the thumbs
    bne @now
    ldx k_pfh
    beq @now
    dec k_pfh
    bra @held
@now:
    cmp k_pf
    beq @held
    sta k_pf
    lda #5
    sta k_pfh
@held:
    ; feet: slide a sixteenth of the way a frame
    lda tmp1
    sec
    sbc k_px
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    clc
    adc k_px
    sta k_px
    lda tmp2
    sec
    sbc k_lift
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    bne @lf
    lda tmp2
    cmp k_lift
    beq @ls
    lda #$0001
    bcs @lf
    lda #$FFFF
@lf:
    clc
    adc k_lift
    sta k_lift
@ls:
    jsr stream_pilot
    ; where the hand is
    lda k_pfv
    bpl @pf
    lda k_pf
@pf:
    asl a
    tax
    lda kt_hands,x
    and #$00FF
    cmp #$0080
    bcc @h1
    ora #$FF00
@h1:
    clc
    adc k_px+1
    and #$00FF
    sta k_hx
    lda kt_hands+1,x
    and #$00FF
    ora #$FF00
    clc
    adc #PILOT_Y
    adc k_sink
    sec
    sbc k_lift
    sta k_hy
    rts

draw_pilot:
    lda k_px+1
    and #$00FF
    sta q_px
    lda #PILOT_Y
    clc
    adc k_sink
    sec
    sbc k_lift
    sta q_py
    lda k_pfv
    bpl @g
    lda k_pf
@g:
    asl a
    asl a
    pha
    asl a
    asl a
    clc
    adc k_ptab
    tax
    pla
    clc
    adc k_ntab
    tay
    stz sp_fl
    lda a:$0002,y               ; what's in front of their face
    xba
    and #$00FF
    sta q_n
    eor #$FFFF
    sec
    adc #8
    sta q_c                     ; (and how many are left)
    lda #(32 | (PAL_PILOT << 8))
    sta q_ta
    lda q_n
    beq @bare
    phy
    lda q_ta
    jsr fr
    ply
@bare:
    lda q_ta
    pha
    phx
    lda q_px
    pha
    lda q_py
    pha
    lda a:$0000,y
    jsr head_at
    lda #(T_HEADS | (PAL_HEAD << 8))
    jsr draw_head
    pla
    sta q_py
    pla
    sta q_px
    plx
    lda q_c
    sta q_n
    pla
    jsr fr
    lda #PILOT_Y                ; its shadow stays on the deck, whatever he does
    clc
    adc k_sink
    sta q_py
    ldx #.loword(ms_shade)
    lda #(MS_SHADE_BASE + 64 + (PAL_PILOT << 8))
    jmp ms

; q_px, q_py += the two signed bytes in A
head_at:
    pha
    and #$00FF
    cmp #$0080
    bcc @a
    ora #$FF00
@a: clc
    adc q_px
    sta q_px
    pla
    xba
    and #$00FF
    cmp #$0080
    bcc @b
    ora #$FF00
@b: clc
    adc q_py
    sta q_py
    rts

; a head's four blocks at q_px, q_py: A = its first tile | attr << 8
draw_head:
    ldx #4
    stx q_n
    ldx #.loword(kt_headcell)
    jmp fr

; the two of them from the clouds: hauling when he hauls
draw_tiny:
    lda #KT_RAFT_X
    sec
    sbc #4
    sta q_px
    lda k_ya
    clc
    adc #(KT_RAFT_Y - 9)
    sta q_py
    ldx #$0000
    lda pad
    and #PAD_A
    beq @t
    lda k_tick
    and #$0008
    beq @t
    inx
@t: txa
    clc
    adc #(T_SHORTS0 | ((PAL_PILOT - $10) << 8))
    phx
    jsr tile8
    pla
    clc
    adc #(T_TINY0 | ((PAL_HEAD - $10) << 8))
    jsr tile8
    lda q_px
    clc
    adc #17
    sta q_px
    lda k_tick
    and #$0020
    beq @u
    inc q_py
@u: inc q_py
    inc q_py
    lda #(T_TINYDUCK | ((PAL_PILOT - $10) << 8))
    jsr tile8
    lda #(T_TINYPAL | ((PAL_PAL - $10) << 8))
    jmp tile8

; ------------------------------------------------------------------ the friend in the duck
draw_friend:
    lda k_tick
    asl a
    jsr sine
    lda #$0180
    jsr smul                    ; -1..1: bobbing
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
    adc #(DUCK_Y - 2)
    adc k_sink
    sta q_py
    lda #DUCK_X
    sta q_px
    ldx #.loword(ms_duck)
    lda #(MS_DUCK_BASE + 64 + ((PAL_PILOT) << 8))
    jsr ms
    lda k_hat                   ; the straw hat's on the duck: it suits it
    bne @nh
    lda q_py
    pha
    sec
    sbc #17
    sta q_py
    lda #(DUCK_X + 15)
    sta q_px
    ldx #.loword(ms_hat)
    lda #(MS_HAT_BASE + 64 + ((PAL_PILOT) << 8))
    jsr ms
    pla
    sta q_py
@nh:
    lda #(DUCK_X - 18)          ; the corner of the friend's 32x24
    sta q_px
    lda q_py
    sec
    sbc #(8 + 24)
    sta q_py
    lda k_palv
    bpl @v
    rts                         ; (not here yet)
@v: asl a
    asl a
    asl a
    tax
    lda kt_fneck+6,x            ; arms up: they're in front of the hat
    beq @head
    phx
    jsr @body
    plx
    jmp fhead
@head:
    phx
    jsr @can
    plx
    phx
    jsr fhead
    plx
@body:
    ldx #.loword(ms_float)
    lda #(T_FRIEND | (PAL_PAL << 8))
    jmp ms
@can:
    lda k_palv
    cmp #4
    bcs @nc
    ldx #$0000
    cmp #1
    bne @c1
    inx
    inx
@c1:
    lda q_px
    pha
    lda q_py
    pha
    lda can_t,x
    jsr head_at
    txa
    lsr a
    clc
    adc #(T_CAN0 | (PAL_PILOT << 8))
    jsr tile8
    pla
    sta q_py
    pla
    sta q_px
@nc:
    rts
can_t:  .byte 1, 8, 19, 9
; the friend's head: X = their row of kt_fneck. Puts q_px and q_py back
fhead:
    lda q_px
    pha
    clc
    adc kt_fneck,x
    sta q_px
    lda q_py
    pha
    clc
    adc kt_fneck+2,x
    sta q_py
    stz sp_fl
    lda #((T_HEADS + 8) | (PAL_PAL << 8))
    jsr draw_head
    pla
    sta q_py
    pla
    sta q_px
    rts
ms_float:                       ; 32x24: two blocks, and what's under them, which sits beside them in VRAM
    .word 0, 0, 0, 1
    .word 16, 0, 2, 1
    .word 0, 16, 4, 0
    .word 8, 16, 5, 0
    .word 16, 16, 6, 0
    .word 24, 16, 7, 0
    .word $8000

; ------------------------------------------------------------------ geese, thermal, plane
draw_visitors:
    lda k_bal
    bpl @nb
    lda k_tick
    asl a
    jsr sine
    lda #$0280
    jsr smul
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    clc
    adc k_blx
    sta q_px
    lda k_bla
    jsr scr_y
    sta q_py
    ldx #.loword(ms_ball0)
    lda #(MS_BALL0_BASE + 64 + (PAL_KITE << 8))
    jsr ms
    ldx #.loword(ms_ball1)
    lda #(MS_BALL1_BASE + 64 + (PAL_KITE << 8))
    jsr ms
    ldx #.loword(ms_ball2)
    lda #(MS_BALL2_BASE + 64 + (PAL_KITE << 8))
    jsr ms
@nb:
    lda k_gon
    jeq @ng
    lda k_gx                    ; not here yet: a sign at the edge, at the leader's height
    cmp #266
    bcc @gq
    cmp #$8000
    bcs @gq
    lda k_tick
    and #$0008
    beq @gq
    lda #242
    sta q_px
    lda k_ga
    jsr scr_y
    sta q_py
    ldx #.loword(ms_alert0)
    lda #(MS_ALERT0_BASE + 64 + (PAL_FX << 8))
    jsr ms
    ldx #.loword(ms_alert1)
    lda #(MS_ALERT1_BASE + 64 + (PAL_FX << 8))
    jsr ms
@gq:
    ldx #$0000
@g: phx
    lda k_gx
    clc
    adc goose_dx,x
    sta q_px
    cmp #280                    ; (still off to the right)
    bcc @gv
    cmp #$FFE8
    bcs @gv
    jmp @gz
@gv:
    lda k_ga
    clc
    adc goose_da,x
    jsr scr_y
    sta q_py
    cmp #140                    ; it changes sides over the wood, where there's nothing to see of it
    bcc @fr
    lda q_px
    cmp #262
    bcs @bk
    cmp #194
    bcs @kp
    lda q_py
    cmp #156
    bcs @kp
@bk: lda #$1000
    bra @sb
@fr: lda #$0000
@sb: sta GBK,x
@kp: lda GBK,x
    sta k_back
    txa                         ; each a little behind the last
    asl a
    asl a
    asl a
    clc
    adc k_gph
@mo:
    cmp #40
    bcc @m1
    sbc #40
    bra @mo
@m1:
    lsr a
    lsr a
    tax
    lda goose_beat,x
    and #$00FF
    asl a
    asl a
    asl a
    tax
    lda q_py                    ; the body rides on the wings
    clc
    adc goose_t+4,x
    sta q_py
    dec q_py
    inc q_px
    lda goose_t+2,x
    eor k_back
    pha
    lda goose_t,x
    tax
    pla
    jsr ms
    inc q_py
    dec q_px
    ldx #.loword(ms_goose)
    lda #(MS_GOOSE_BASE + 64 + (PAL_GOOSE << 8))
    eor k_back
    jsr ms
@gz:
    plx
    inx
    inx
    cpx #10
    jne @g
@ng:
    ; the thermal
    lda k_ron
    jeq @nr
    cmp #60
    bcs @r0
    and #$0002                  ; about to fade
    jne @nr
@r0:
    lda k_ra
    jsr scr_y
    sta tmp4
    lda k_tick                  ; four sparks go round it
    asl a
    asl a
    sta tmp5
    ldx #$0004
@r: phx
    lda tmp5
    clc
    adc #64
    sta tmp5
    jsr sine
    lda #(34*2 + 1)
    jsr smul
    clc
    adc k_rx
    sec
    sbc #4
    sta q_px
    lda tmp5
    adc #64
    jsr sine
    lda #(9*2 + 1)
    jsr smul
    clc
    adc tmp4
    sec
    sbc #4
    sta q_py
    cmp #50
    bcc @rn
    lda #(T_PUFF0 | (PAL_FX << 8))
    jsr tile8
@rn:
    plx
    dex
    bne @r
    lda k_rx                    ; the updraft: three hoops, always climbing
    sta q_px
    lda k_tick
    lsr a
    and #$000F
    eor #$FFFF
    clc
    adc tmp4
    adc #26
    sta q_py
    ldx #$0003
@hp:
    phx
    lda q_py
    cmp #56                     ; (not through the HUD)
    bcc @hn
    cmp #240
    bcs @hn
    ldx #.loword(ms_hoop0)
    lda q_py
    jsr behind
    lda #(MS_HOOP0_BASE + 64 + (PAL_FX << 8))
    eor k_back
    jsr ms
    ldx #.loword(ms_hoop1)
    lda #(MS_HOOP1_BASE + 64 + (PAL_FX << 8))
    eor k_back
    jsr ms
@hn:
    lda q_py
    sec
    sbc #16
    sta q_py
    plx
    dex
    bne @hp
@nr:
    lda k_pon
    beq @np
    lda #PLANE_ALT
    jsr scr_y
    sta q_py
    cmp #240
    bcc @pl
    cmp #$FFE0
    bcc @np
@pl:
    lda k_plx
.repeat 2
    cmp #$8000
    ror a
.endrepeat
    sec
    sbc #20
    sta q_px
    lda k_tick
    and #$0002
    beq @p0
    ldx #.loword(ms_prop)
    lda #(MS_PROP_BASE + 64 + ((PAL_BIRD) << 8))
    jsr ms
@p0:
    ldx #.loword(ms_plane0)
    lda #(MS_PLANE0_BASE + 64 + ((PAL_BIRD) << 8))
    jsr ms
    lda q_px
    sec
    sbc #126
    sta q_px
    lda k_banner
    bne @b1
    ldx #.loword(ms_banner0)
    lda #(MS_BANNER0_BASE + 64 + ((PAL_BIRD) << 8))
    jsr ms
    rts
@b1:
    ldx #.loword(ms_banner1)
    lda #(MS_BANNER1_BASE + 64 + ((PAL_BIRD) << 8))
    jsr ms
@np:
    rts
goose_t:                        ; the four wings, and how the body rises and sinks
    .addr ms_wing0
    .word MS_WING0_BASE + 64 + (PAL_GOOSE << 8), 1, 0
    .addr ms_wing1
    .word MS_WING1_BASE + 64 + (PAL_GOOSE << 8), 0, 0
    .addr ms_wing2
    .word MS_WING2_BASE + 64 + (PAL_GOOSE << 8), $FFFF, 0
    .addr ms_wing3
    .word MS_WING3_BASE + 64 + (PAL_GOOSE << 8), 0, 0
goose_beat: .byte 0, 0, 0, 1, 2, 2, 2, 2, 3, 3

; far-off birds, somewhere above the first clouds
draw_far:
    lda k_gon
    ora k_pon
    ora k_ron
    bne @x
    lda k_cam
    cmp #120
    bcc @x
    cmp #520
    bcs @x
    lsr a                       ; they're a long way behind the clouds: half speed
    sec
    sbc #110
    sta tmp5
    ldx #$0000
@b: phx
    lda k_tick
    lsr a
    lsr a
    and #$01FF
    clc
    adc far_x,x
    sta q_px
    lda far_y,x
    clc
    adc tmp5
    sta q_py
    cmp #60
    bcc @n
    cmp #150
    bcs @n
    txa
    asl a
    asl a
    adc k_tick
    and #$0010
    beq @f0
    lda #(T_FAR1 | (PAL_AIR << 8))
    bra @f
@f0:
    lda #(T_FAR0 | (PAL_AIR << 8))
@f: jsr tile8
@n: plx
    inx
    inx
    cpx #10
    bne @b
@x: rts
far_x:  .word $10000 - 20, $10000 - 32, $10000 - 31, $10000 - 45, $10000 - 60
far_y:  .word 80, 74, 87, 69, 65

; ------------------------------------------------------------------ the kite-eating tree
; it watches the kite, always
draw_tree:
    lda k_snap                  ; you came close: it has a go at you
    beq @ns
    lsr a
    lsr a
    lsr a
    bra @jaws
@ns:
    lda k_state
    cmp #ST_LOST
    bne @eyes
    lda k_lk
    cmp #LK_TREE
    bne @eyes
    lda k_kind                  ; two bows of its tail, out of the corner of the mouth
    asl a
    tax
    lda tail_t,x
    pha
    lda #234
    sta q_px
    lda k_st
    and #$0008
    beq *+5
    lda #1
    clc
    adc #148
    adc k_sink
    sta q_py
    pla
    pha
    jsr tile8
    lda #232
    sta q_px
    lda q_py
    clc
    adc #8
    sta q_py
    pla
    jsr tile8
    lda k_st
    lsr a
    lsr a
    lsr a
@jaws:
    pha
    lda #200
    sta q_px
    pla
    and #$0001
    clc
    adc #127
    adc k_sink
    sta q_py
    ldx #.loword(ms_chew)
    lda #(MS_CHEW_BASE + 64 + ((PAL_GOOSE) << 8))
    jsr ms
@eyes:
    lda k_kx
    sec
    sbc #222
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
    cmp #$FFFD
    bcs @ex
    cmp #$8000
    bcc @ex
    lda #$FFFD
@ex:
    sta tmp0
    ldy #$0000                  ; down when the kite's low: that's lunch
    lda k_ky
    cmp #90
    bcc @ey
    cmp #240
    bcs @ey
    iny
    iny
@ey:
    sty tmp1
    lda #(116 - 2)
    clc
    adc tmp1
    adc k_sink
    sta q_py
    lda #(207 - 1)
    clc
    adc tmp0
    sta q_px
    lda #(T_PUPIL | (PAL_FX << 8))
    jsr tile8
    lda q_px
    clc
    adc #28
    sta q_px
    lda #(T_PUPIL | (PAL_FX << 8))
    jmp tile8

; ------------------------------------------------------------------ wind you can see
draw_wind:
    ; the windsock
    lda #2
    ldx k_ws
    cpx #2
    bne @calm
    ldx k_wf
    bmi @lull
    lda #6
    bra @sk
@lull:
    lda #0
    bra @sk
@calm:
    lda k_tick
    and #$0020
    beq @s2
    lda #4
    bra @sk
@s2:
    lda #2
@sk:
    asl a
    tax
    lda sock_t+2,x
    pha
    lda sock_t,x
    tax
    lda #27
    sta q_px
    lda #160
    clc
    adc k_sink
    sta q_py
    pla
    ldy q_py
    cpy #224
    bcs @ss
    jsr ms
@ss:
    ; ambient streaks (nobody sees them for rain)
    lda k_rain
    bne @nostr
    ldx #$0000
@a: phx
    lda S_X,x
    sta q_px
    lda S_Y,x
    sta q_py
    ldx #.loword(ms_streak)
    lda #(MS_STREAK_BASE + 64 + ((PAL_AIR) << 8))
    jsr ms
    plx
    inx
    inx
    cpx #(NSTR*2)
    bne @a
@nostr:
    ; the front
    lda k_ws
    bne @f
@x: rts
@f:
    lda k_fx
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    sta tmp5
    cmp #330
    bcc @on
    cmp #$8000
    bcc @x
@on:
    lda k_wf
    bpl @gust
    jmp @still
@gust:
    ldx #$0000
@g: phx
    lda gust_x,x
    clc
    adc tmp5
    sta q_px
    lda gust_y,x
    sta q_py
    txa
    asl a
    tax
    lda gust_t+2,x
    pha
    lda gust_t,x
    tax
    pla
    jsr ms
    plx
    inx
    inx
    cpx #12
    bne @g
    ; whitecaps under it
    lda k_sink
    cmp #52
    bcc @cs
    rts
@cs:
    ldx #$0000
@c: phx
    lda cap_x,x
    clc
    adc tmp5
    sta q_px
    lda cap_y,x
    clc
    adc k_sink
    sta q_py
    cpx #6                      ; the near ones go behind the raft, more or less
    bcc @cg
    lda q_px
    bmi @cn
    cmp #(RAFT_X1 + 8)
    bcc @cn
@cg:
    txa
    asl a
    asl a
    eor k_tick
    and #$0008
    beq @c1
    ldx #.loword(ms_cap0)
    lda #(MS_CAP0_BASE + 64 + ((PAL_AIR+$10) << 8))
    jsr ms
    bra @cn
@c1:
    ldx #.loword(ms_cap1)
    lda #(MS_CAP1_BASE + 64 + ((PAL_AIR+$10) << 8))
    jsr ms
@cn:
    plx
    inx
    inx
    cpx #12
    bne @c
    rts
@still:                         ; a lull: glassy water, and the leaves just drop
    ldx #$0000
@l: phx
    lda cap_x,x
    clc
    adc tmp5
    sta q_px
    lda cap_y,x
    clc
    adc k_sink
    sta q_py
    lda k_tick
    and #$0010
    beq @l1
    lda #(T_GLINT0 | (PAL_FX << 8))
    bra @l2
@l1:
    lda #(T_GLINT1 | (PAL_FX << 8))
@l2:
    jsr tile8
    plx
    phx
    lda gust_x,x
    clc
    adc tmp5
    sta q_px
    lda k_tick
    clc
    adc gust_y,x
    and #$007F
    clc
    adc #32
    sta q_py
    lda k_tick
    and #$0008
    beq @l3
    lda #(T_LEAF0 | (PAL_FX << 8))
    bra @l4
@l3:
    lda #(T_LEAF1 | (PAL_FX << 8))
@l4:
    jsr tile8
    plx
    inx
    inx
    cpx #12
    bne @l
    rts
sock_t:
    .addr ms_sock0
    .word MS_SOCK0_BASE + 64 + (PAL_SOCK << 8)
    .addr ms_sock1
    .word MS_SOCK1_BASE + 64 + (PAL_SOCK << 8)
    .addr ms_sock2
    .word MS_SOCK2_BASE + 64 + (PAL_SOCK << 8)
    .addr ms_sock3
    .word MS_SOCK3_BASE + 64 + (PAL_SOCK << 8)
gust_x: .word 0, $FFFF+1-34, $FFFF+1-12, $FFFF+1-72, $FFFF+1-92, $FFFF+1-52
gust_y: .word 126, 104, 84, 74, 138, 118
gust_t:                         ; three sizes of curl, never the same one twice running
    .addr ms_gust0
    .word MS_GUST0_BASE + 64 + (PAL_FX << 8)
    .addr ms_gust1
    .word MS_GUST1_BASE + 64 + (PAL_FX << 8)
    .addr ms_gust2
    .word MS_GUST2_BASE + 64 + (PAL_FX << 8)
    .addr ms_gust0
    .word MS_GUST0_BASE + 64 + (PAL_FX << 8)
    .addr ms_gust1
    .word MS_GUST1_BASE + 64 + (PAL_FX << 8)
    .addr ms_gust2
    .word MS_GUST2_BASE + 64 + (PAL_FX << 8)
cap_x:  .word 4, $FFFF+1-26, $FFFF+1-52, $FFFF+1-6, $FFFF+1-36, $FFFF+1-64
cap_y:  .word 174, 180, 176, 192, 200, 210

; ------------------------------------------------------------------ the HUD's gauge
GAUGE_Y = 14
draw_gauge:
    lda k_state                 ; the last frame of all: it goes when the words do
    cmp #ST_DONE
    beq @no
    lda k_quit
    and #$00FF
    beq @on
@no:
    rts
@on:
    ldx #$0000                  ; kites still in the bag
@i: cpx #6
    beq @g
    phx
    txa
    asl a
    asl a
    asl a
    lsr a
    clc
    adc #92
    sta q_px
    lda #8
    sta q_py
    txa
    lsr a
    cmp k_lost
    bcs @have
    lda #(T_ICONX | (PAL_FX << 8))
    bra @it
@have:
    lda #(T_ICON | (PAL_FX << 8))
@it:
    jsr tile8
    plx
    inx
    inx
    bra @i
@g:
    jsr draw_row
    ; needle
    A8
    lda k_t+1
    sta WRMPYA
    lda #90
    sta WRMPYB
    A16
    lda k_state
    beq @fl
    lda #0
    bra @nx
@fl:
    lda RDMPYL
    xba
    and #$00FF
@nx:
    clc
    adc #(70 + 3 - 4)
    sta q_px
    lda #GAUGE_Y
    sta q_py
    lda k_hot
    beq @nw
    lda k_red
    lsr a
    bcc @nw
    dec q_py
@nw:
    lda #(T_NEEDLE0 | (PAL_HUD << 8))
    jsr tile8
    lda #70
    sta q_px
    lda #GAUGE_Y
    sta q_py
    ldx #.loword(ms_gauge)
    lda #(MS_GAUGE_BASE + 64 + ((PAL_HUD) << 8))
    jsr ms
    rts

; the row of five stars, by the kites: one for each different trick
draw_row:
    ldx #$0000
@s: phx
    txa
    asl a
    asl a
    asl a
    clc
    adc #123
    sta q_px
    lda #8
    sta q_py
    lda k_starf                 ; the whole row: a wave along it, on and off
    beq @n
    txa
    asl a
    asl a
    adc k_starf
    and #$0008
    beq @up
    lda #(T_STAR1 | (PAL_FX << 8))
    bra @it
@up:
    dec q_py
    dec q_py
    bra @lit
@n: cpx k_stars
    bcs @dim
    txa                         ; the newest one hops
    inc a
    cmp k_stars
    bne @lit
    lda k_starb
    lsr a
    tax
    lda star_hop,x
    and #$00FF
    eor #$FFFF
    sec
    adc q_py
    sta q_py
@lit:
    lda #(T_STAR0 | (PAL_FX << 8))
    bra @it
@dim:
    lda #(T_SLOT | (PAL_FX << 8))
@it:
    jsr tile8
    plx
    inx
    cpx #5
    bne @s
    rts
star_hop: .byte 0, 1, 2, 4, 5, 4, 2, 0, 0

; ------------------------------------------------------------------ what's written in the air
; the button that would help, by the kite; and what a crash costs, where it happened
draw_marks:
    lda k_mt
    beq @nm
    sec
    sbc #64                     ; it floats up
    cmp #$8000
    ror a
    clc
    adc k_my
    cmp #56                     ; (clear of the callout)
    bcs @m1
    lda #56
@m1:
    cmp #196
    bcc @m2
    lda #196
@m2:
    sta q_py
    lda k_mx
    cmp #230
    bcc @m3
    lda #230
@m3:
    sta q_px
    lda k_mt
    cmp #16
    bcs @m4
    and #$0002
    beq @nm
@m4:
    ldx #.loword(ms_minus)
    lda #(MS_MINUS_BASE + 64 + (PAL_KITE << 8))
    jsr ms
@nm:
    lda go_t                    ; (not under the GO!)
    and #$00FF
    ora k_state
    bne @x
    ldx #.loword(ms_keyb)
    ldy #(MS_KEYB_BASE + 64 + (PAL_FX << 8))
    lda k_hot
    bne @k
    lda k_low                   ; (the first few times: after that it's yours to see)
    beq @nlo
    lda k_lows
    cmp #7
    bcc @a
@nlo:
    lda k_said
    beq @lim
    lda k_ptr
    cmp #.loword(str_cb)
    beq @k
    cmp #.loword(str_ca)
    beq @a
@lim:
    lda k_stall
    beq @x
@a: ldx #.loword(ms_keya)
    ldy #(MS_KEYA_BASE + 64 + (PAL_FX << 8))
@k: lda k_kx                    ; on the roomy side
    cmp #206
    bcs @kl
    adc #32
    bra @kx
@kl:
    sbc #32
@kx:
    sta q_px
    lda k_tick                  ; press, press
    lsr a
    lsr a
    lsr a
    and #$0001
    clc
    adc k_ky
    sec
    sbc #2
    sta q_py
    tya
    jmp ms
@x: rts

; scraps of cloud round a kite that's going through
draw_wisps:
    ldx #$0000
@w: phx
    lda wisp_x,x
    clc
    adc k_kx
    sta q_px
    lda k_wisp                  ; they stream past it
    asl a
    clc
    adc wisp_y,x
    ldy k_far
    bne @dn
    eor #$FFFF
    clc
    adc #$0004
@dn:
    clc
    adc k_ky
    sta q_py
    txa
    and #$0002
    beq @w0
    ldx #.loword(ms_wisp1)
    lda #(MS_WISP1_BASE + 64 + ((PAL_ROPE + $10) << 8))
    bra @w1
@w0:
    ldx #.loword(ms_wisp0)
    lda #(MS_WISP0_BASE + 64 + ((PAL_ROPE + $10) << 8))
@w1:
    jsr ms
    plx
    inx
    inx
    cpx #14
    bne @w
    rts
wisp_x: .word $FFFF+1-19, 18, $FFFF+1-13, $FFFF+1-27, 26, $FFFF+1-16, 14   ; (never across its face)
wisp_y: .word $FFFF+1-16, $FFFF+1-22, $FFFF+1-6, 2, $FFFF+1-2, 10, $FFFF+1-32

; lightning: a sign and a crackle where it's going to be, then there it is
draw_bolt:
    lda k_bt
    bne @go
    rts
@go:
    lda k_bx
    sta q_px
    lda k_bt
    cmp #WARN_T
    bcs @hit
    and #$0008
    bne @cr
    lda #62
    sta q_py
    ldx #.loword(ms_alert0)
    lda #(MS_ALERT0_BASE + 64 + (PAL_FX << 8))
    jsr ms
    ldx #.loword(ms_alert1)
    lda #(MS_ALERT1_BASE + 64 + (PAL_FX << 8))
    jsr ms
@cr:
    ldy #5                      ; sparks down the line it'll take
@s: phy
    jsr rnd
    and #$0007
    clc
    adc k_bx
    sec
    sbc #8
    sta q_px
    jsr rnd
    lsr a
    clc
    adc #74
    sta q_py
    and #$0001
    clc
    adc #(T_STAR0 | (PAL_FX << 8))
    jsr tile8
    ply
    dey
    bne @s
    rts
@hit:
    sbc #WARN_T
    cmp #5                      ; there, gone, there again
    bcc @b
    cmp #8
    bcc @x
    cmp #12
    bcs @x
@b: sta tmp4
    lda k_bx
    sec
    sbc #8
    cmp #241
    bcc @quick
    lda #28                     ; half off the side: the long way round
    sta q_py
@l: lda q_py
    lsr a
    lsr a
    lsr a
    lsr a
    eor tmp4
    and #$0001
    beq @b0
    ldx #.loword(ms_bolt1)
    lda #(MS_BOLT1_BASE + 64 + (PAL_FX << 8))
    bra @b1
@b0:
    ldx #.loword(ms_bolt0)
    lda #(MS_BOLT0_BASE + 64 + (PAL_FX << 8))
@b1:
    jsr ms
    lda q_py
    clc
    adc #16
    sta q_py
    cmp #(WY + 6)
    bcc @l
@x: rts
@quick:                         ; one block under the other: it strikes on the busiest frame there is
    clc
    adc #(28 << 8)
    sta q_px                    ; x | y << 8
    lda tmp4
    lsr a
    lda #(MS_BOLT0_BASE + 64 + (PAL_FX << 8))
    bcs @q0
    eor #(MS_BOLT0_BASE + 64) ^ (MS_BOLT1_BASE + 64)
@q0:
    sta q_ta
    ldy oam_idx
@q: cpy #512
    bcs @qx
    lda q_px
    sta oam_buf,y
    lda q_ta
    sta oam_buf+2,y
    eor #(MS_BOLT0_BASE + 64) ^ (MS_BOLT1_BASE + 64)
    sta q_ta
    HIBITS 1
    iny
    iny
    iny
    iny
    lda q_px
    clc
    adc #$1000
    sta q_px
    cmp #((WY + 6) << 8)
    bcc @q
@qx:
    sty oam_idx
    rts

; ------------------------------------------------------------------ particles
; slots: life, x, y (10.6 screen), speed, gravity, tile
; part: tmp0 x, tmp1 y, tmp2 vx, tmp3 vy, tmp4 gravity, tmp5 tile, tmp6 life
part:
    ldx #$0000
@f: lda P_T,x
    beq @got
    inx
    inx
    cpx #(NPART*2)
    bne @f
    rts
@got:
    lda tmp6
    sta P_T,x
    lda tmp0
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a
    sta P_X,x
    lda tmp1
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a
    sta P_Y,x
    lda tmp2
    sta P_VX,x
    lda tmp3
    sta P_VY,x
    lda tmp4
    sta P_G,x
    lda tmp5
    sta P_K,x
    rts

parts_tick:
    ldx #$0000
@p: lda P_T,x
    beq @n
    dec P_T,x
    lda P_VY,x
    clc
    adc P_G,x
    sta P_VY,x
    clc
    adc P_Y,x
    sta P_Y,x
    lda P_VX,x
    clc
    adc P_X,x
    sta P_X,x
@n: inx
    inx
    cpx #(NPART*2)
    bne @p
    rts

draw_parts:
    jsr sparks
    ; the big splash, for a wet ending
    lda k_state
    cmp #ST_LOST
    jne @fish
    lda k_lk
    cmp #LK_POND
    beq @wet
    cmp #LK_WRAP
    jne @fish
@wet:
    lda k_sx
    sta q_px
    lda #(WY + 8)
    sta q_py
    lda k_st
    cmp #6
    bcc @s0
    cmp #18
    bcc @s1
    cmp #34
    bcs @float
    ldx #.loword(ms_splash2)
    lda #(MS_SPLASH2_BASE + 64 + ((PAL_FX) << 8))
    jsr ms
    bra @fish
@s0:
    ldx #.loword(ms_splash0)
    lda #(MS_SPLASH0_BASE + 64 + ((PAL_FX) << 8))
    jsr ms
    bra @fish
@s1:
    ldx #.loword(ms_splash1)
    lda #(MS_SPLASH1_BASE + 64 + ((PAL_FX) << 8))
    jsr ms
    bra @fish
@float:                         ; what's left: a tail, bobbing
    lda k_lk
    cmp #LK_POND
    bne @fish
    lda k_kind
    asl a
    tax
    lda tail_t,x
    sta q_m
    ldx #$0000
@fl:
    phx
    txa
    asl a
    asl a
    asl a
    clc
    adc k_sx
    sec
    sbc #14
    sta q_px
    txa
    asl a
    asl a
    asl a
    asl a
    asl a
    sta tmp0
    lda k_tick
    asl a
    asl a
    clc
    adc tmp0
    jsr sine
    lda #3
    jsr smul
    clc
    adc #WY
    sta q_py
    lda q_m
    jsr tile8
    plx
    inx
    cpx #3
    bne @fl
@fish:
    lda #$4000
    sta tmp4
    ldx #$0000
@p: lda P_T,x
    beq @n
    phx
    lda P_X,x
.repeat 6
    lsr a
.endrepeat
    sta q_px
    lda P_Y,x
.repeat 6
    lsr a
.endrepeat
    sta q_py
    lda P_K,x
    cmp #$FFFF
    beq @fi
    pha
    lda q_px                    ; drops are born in a heap: one on top of another needn't be drawn
    sec
    sbc tmp4
    inc a
    inc a
    cmp #5
    bcs @ap
    lda q_py
    sec
    sbc tmp5
    inc a
    inc a
    cmp #5
    bcs @ap
    pla
    bra @pn
@ap:
    lda q_px
    sta tmp4
    lda q_py
    sta tmp5
    pla
    jsr tile8
    bra @pn
@fi:
    ldx #.loword(ms_fish0)
    lda #(MS_FISH0_BASE + 64 + ((PAL_FX) << 8))
    jsr ms
@pn:
    plx
@n: inx
    inx
    cpx #(NPART*2)
    bne @p
    rts

; A = how many stars off the kite
sparkle:                        ; A stars off the kite: three a frame, so they trail behind it
    clc
    adc k_spk
    cmp #13
    bcc @c
    lda #12
@c: sta k_spk
    rts
sparks:
    lda k_spk
    beq @x
    ldx #3
    stx q_n
    sec
    sbc #3
    bcs @k
    lda k_spk
    sta q_n
    lda #$0000
@k: sta k_spk
@l: lda k_kx
    sta tmp0
    lda k_ky
    sta tmp1
    jsr rnd
    sec
    sbc #127
    sta tmp2
    jsr rnd
    sec
    sbc #160
    sta tmp3
    lda #3
    sta tmp4
    jsr rnd
    and #$0001
    clc
    adc #T_STAR0
    ora #(PAL_FX << 8)
    sta tmp5
    lda #34
    sta tmp6
    jsr part
    dec q_n
    bne @l
@x: rts

; a thread lets go, half way down the string
fray:
    lda k_kx
    clc
    adc k_ex
    lsr a
    sta tmp0
    lda k_ky
    clc
    adc k_ey
    lsr a
    sta tmp1
    jsr rnd
    sec
    sbc #127
    sta tmp2
    lda #$FFB0
    sta tmp3
    lda #4
    sta tmp4
    lda #(T_FLUFF1 | (PAL_FX << 8))
    sta tmp5
    lda #26
    sta tmp6
    jmp part

spray:
    lda #3
    sta q_n
@l: lda k_kx
    sta tmp0
    lda #(WY - 6)
    sta tmp1
    jsr rnd
    sec
    sbc #127
    sta tmp2
    jsr rnd
    lsr a
    clc
    adc #90
    eor #$FFFF
    sta tmp3
    lda #11
    sta tmp4
    lda #(T_DROP0 | (PAL_FX << 8))
    sta tmp5
    lda #28
    sta tmp6
    jsr part
    dec q_n
    bne @l
    rts

fish_jump:
    lda k_kx
    sta tmp0
    lda #(WY + 2)
    sta tmp1
    lda #$FFE0
    sta tmp2
    lda #$FF10
    sta tmp3
    lda #11
    sta tmp4
    lda #$FFFF
    sta tmp5
    lda #44
    sta tmp6
    jmp part

feathers:
    sta q_n
@l: lda k_kx
    sta tmp0
    lda k_ky
    sta tmp1
    jsr rnd
    sec
    sbc #127
    sta tmp2
    jsr rnd
    lsr a
    sec
    sbc #100
    sta tmp3
    lda #2
    sta tmp4
    jsr rnd
    and #$0001
    clc
    adc #T_FEATHER0
    ora #(PAL_FX << 8)
    sta tmp5
    lda #50
    sta tmp6
    jsr part
    dec q_n
    bne @l
    rts

leaves:
    sta q_n
@l: lda #224
    sta tmp0
    lda #140
    sta tmp1
    jsr rnd
    sec
    sbc #140
    sta tmp2
    jsr rnd
    sec
    sbc #200
    sta tmp3
    lda #4
    sta tmp4
    jsr rnd
    and #$0001
    clc
    adc #T_LEAF0
    ora #(PAL_FX << 8)
    sta tmp5
    lda #40
    sta tmp6
    jsr part
    dec q_n
    bne @l
    rts
.a8
