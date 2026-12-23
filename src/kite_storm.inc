; GO FLY A KITE, part 4: the storm's light and its rain.
;
; Every colour out there has a second one, picked by hand for the storm (tools/art_kite.py:
; STORM, SKY_S, CLOUD_S). k_dark, 0-8, is how far over it all is; k_lit is how far it has got.
; A step is done a piece a frame: the land's five palettes, the clouds, the two of them on the
; water, then the sky's own table, the part you can see first. When it has blown over, the way
; back leads to a third set (SKY_A, after): the sun low on wet trees, the sky still dark enough
; for a rainbow.

; the palettes' pieces: how many bytes, where in pal_buf
LP_LAND  = 5                    ; (the first five are the land's)
LP_CLOUD = 5
LP_MEN   = 6                    ; (three: the pilot's, the friend's and the pilot's head's)
LP_SKY   = 9
LP_DONE  = 10

light_init:                     ; the pilot and his friend, in the dry and in the wet
    .a16
    ldx #$0000
@c: ldy #$0000
    cpx #64
    bcc @m
    ldy #(((PAL_HEAD >> 1) & 7) * 32 - 64)      ; (the head's isn't next to the others)
@m: sty tmp1
    txa
    clc
    adc tmp1
    tay
    lda pal_buf+256,y
    sta MEN_D,x
    ldy #SLATE
    sty tmp1
    jsr avg
    ldy MEN_D,x
    sty tmp1
    jsr avg                     ; a quarter of the way to slate
    sta MEN_S,x
    inx
    inx
    cpx #96
    bne @c
    lda #LP_DONE
    sta k_lpc
    jmp cloud_ride
SLATE = 7 | (9 << 5) | (14 << 10)

; A, tmp1 -> A = the colour halfway between them. Uses tmp2
avg:
    .a16
    sta tmp2
    eor tmp1
    and #$7BDE
    lsr a
    pha
    lda tmp2
    and tmp1
    clc
    adc $01,s
    sta tmp2
    pla
    lda tmp2
    rts

.macro LERP1 n                  ; one of k_lit's three bits, the smallest first: halfway to that end
    .local @s, @d, @n
.if n < 2
    lda k_lit                   ; (nothing set so far: we're still at the start)
    and #((2 << n) - 1)
    beq @n
.endif
    lda k_lit
    and #(1 << n)
    beq @d
    lda tmp4
    bra @s
@d: lda tmp0
@s: sta tmp6
    eor tmp1
    and #$7BDE
    lsr a
    sta tmp7
    lda tmp6
    and tmp1
    clc
    adc tmp7
    sta tmp1
@n:
.endmacro
; ptr0 -> colours at one end, ptr1 -> at the other, X = where to, tmp5 = bytes, k_lit = 0-8
lerp:
    .a16
    ldy #$0000
    lda k_lit
    jeq @day
    cmp #8
    jeq @storm
@l:
    lda [ptr0],y
    sta tmp0                    ; one end, and where we are
    sta tmp1
    lda [ptr1],y
    sta tmp4
    LERP1 0
    LERP1 1
    LERP1 2
    lda tmp1
    sta a:$0000,x
    inx
    inx
    iny
    iny
    cpy tmp5
    jne @l
    rts
@day:
    lda [ptr0],y
    sta a:$0000,x
    inx
    inx
    iny
    iny
    cpy tmp5
    bne @day
    rts
@storm:
    lda [ptr1],y
    sta a:$0000,x
    inx
    inx
    iny
    iny
    cpy tmp5
    bne @storm
    rts

; ptr0, ptr1 = the two ends of the land's palettes at this height, A bytes in
land_ends:
    .a16
    sta tmp0
    lda k_dusk                  ; x 160
    asl a
    asl a
    adc k_dusk
    xba
    lsr a
    lsr a
    lsr a
    clc
    adc tmp0
    sta tmp0
    adc #.loword(kg_storm)
    sta ptr1
    lda #.loword(kg_land)
    ldy k_dusk
    bne @d
    ldy k_storm                 ; (down by the pond, once it's over: the sun's out)
    cpy #2
    bne @d
    lda #.loword(kg_after)
@d: clc
    adc tmp0
    sta ptr0
    A8
    lda #^kg_storm
    sta ptr1+2
    lda #^kg_land
    sta ptr0+2
    A16
    rts

; the whole land at once (a new height)
land_now:
    .a16
    lda k_lit
    beq @go
    cmp #8
    beq @go
    stz k_lpc                   ; between the two: a piece a frame, it's nothing you can see yet
    rts
@go:
    lda #$0000
    jsr land_ends
    lda #160
    sta tmp5
    ldx #.loword(pal_buf+64)
    jsr lerp
    ldx #$0000
    jsr shim_put
    ldx #32
    jsr shim_put
    ldx #64
    jsr shim_put
    bra pal_up

; the ripples' three colours at X (a palette's bytes from the land's first), turned as far as they've gone
shim_put:
    .a16
    lda k_dusk
    bne @x
    ldy k_shim
    beq @x
@r: lda pal_buf+64+26,x
    pha
    lda pal_buf+64+28,x
    sta pal_buf+64+26,x
    lda pal_buf+64+30,x
    sta pal_buf+64+28,x
    pla
    sta pal_buf+64+30,x
    dey
    bne @r
@x: rts
pal_up:
    .a16
    A8
    lda #$01
    sta pal_dirty
    A16
    rts

; one piece a frame
light_tick:
    .a16
    lda k_spk                   ; (not in the frames that are busy enough: stars, words going up)
    bne @no
    lda k_ppend
    cmp #2
    beq @no
    lda k_rain                  ; (the rain's going: turn about)
    beq @tick
    lda k_storm
    cmp #2
    bne @tick
    lda k_tick
    lsr a
    bcs @tick
@no:
    rts
@tick:
    jsr past                    ; (nor in one that's nearly over already: it'll keep)
    bcs @no
    lda k_lpc
    cmp #LP_DONE
    bcc @piece
    lda k_lfn                   ; the sky?
    jne @fill
    lda k_dark
    cmp k_lit
    jeq @x
    lda k_storm                 ; (clearing up, two at a time)
    cmp #2
    lda k_lit
    bcc @up
    dec a
    beq @set
    dec a
    bra @set
@up:
    cmp k_dark
    bcs @dn
    inc a
    bra @set
@dn:
    dec a
@set:
    sta k_lit
    stz k_lpc
    lda #1
    sta k_lsky
@x: rts
@piece:
    inc k_lpc
    cmp #LP_LAND
    bcs @cloud
    asl a                       ; x 32: a palette
    asl a
    asl a
    asl a
    asl a
    pha
    jsr land_ends
    lda #32
    sta tmp5
    lda $01,s
    clc
    adc #.loword(pal_buf+64)
    tax
    jsr lerp
    plx
    cpx #96
    bcs @pd
    jsr shim_put
@pd:
    jmp pal_up
@cloud:
    bne @men
    lda #.loword(kt_cloud_day)
    ldy k_storm
    cpy #2
    bne @c1
    lda #.loword(kt_cloud_after)
@c1:
    sta ptr0
    lda #.loword(kt_cloud_storm)
    ldx #.loword(pal_buf+224+2)
    ldy #12
    jsr @both
    jsr cloud_ride
    jmp pal_up
@men:
    cmp #LP_SKY
    bcs @sky
    sbc #(LP_MEN-1)             ; (carry clear: one more) 0, 1 or 2: x 32
    asl a
    asl a
    asl a
    asl a
    asl a
    pha
    clc
    adc #.loword(MEN_D)
    sta ptr0
    adc #96
    sta ptr1
    A8
    lda #$7E
    sta ptr0+2
    sta ptr1+2
    A16
    lda #32
    sta tmp5
    pla
    cmp #64
    bcc @mp
    lda #(((PAL_HEAD >> 1) & 7) * 32)
@mp:
    clc
    adc #.loword(pal_buf+256)
    tax
    jsr lerp
    jmp pal_up
@sky:                           ; the bands' colours, then they go in the table a few a frame
    lda k_lsky
    jeq @x
    stz k_lsky
    lda #.loword(kt_sky_day)
    ldy k_storm
    cpy #2
    bne @s1
    lda #.loword(kt_sky_after)
@s1:
    sta ptr0
    lda #.loword(kt_sky_storm)
    ldx #.loword(BANDS)
    ldy #(KT_BANDS*2)
    jsr @both
    lda #KT_BANDS
    sta k_lfn
    lda #(CAM_MAX-1)            ; from the top of the picture down: a band is 24 lines
    sec
    sbc k_cam
    bpl @s2
    lda #$0000
@s2:
    lsr a
    lsr a
    lsr a
    ldx #$FFFF
    sec
@s3:
    inx
    sbc #3
    bcs @s3
    dex
    bpl @s4
    ldx #$0000
@s4:
    stx k_lfb
    rts
@both:                          ; A = the storm's end, Y = bytes; both are in this bank
    sta ptr1
    sty tmp5
    A8
    phk
    pla
    sta ptr0+2
    sta ptr1+2
    A16
    jmp lerp
@fill:
    lda #4
    ldx k_storm
    cpx #2
    bne @f0
    lda #5
@f0:
    sta tmp3
@f: jsr sky_band
    dec k_lfn
    beq @fx
    inc k_lfb
    lda k_lfb
    cmp #KT_BANDS
    bcc @f1
    stz k_lfb
@f1:
    dec tmp3
    bne @f
@fx:
    rts

; band k_lfb's colour into the sky's table, and its neighbours' into the dashes': the last
; band's along its top half, the next one's along the rest
sky_band:
    .a16
    lda k_lfb
    asl a
    tay
    lda BANDS,y
    sta tmp0
    ldx k_lfb
    beq @t
    lda BANDS-2,y
@t: sta tmp1
    lda BANDS+2,y
    cpx #(KT_BANDS-1)
    bne @b
    lda tmp0
@b: sta tmp2
    tya
    asl a
    tay
    ldx kt_band,y
    lda kt_band+2,y
    pha
    tay
    lda tmp1
    jsr @half
    ply
    lda tmp2
@half:
    sta tmp4
@l: lda tmp0
    sta f:$7E0000 + RAM_BAND + 3,x
    lda tmp4
    sta f:$7E0000 + RAM_BAND + BAND_LEN + 3,x
    txa
    clc
    adc #5
    tax
    dey
    bne @l
    rts

; what the string's palette has of the clouds: the billow it goes into, the scraps round a kite
cloud_ride:
    .a16
    ldx #10
@c: lda pal_buf+224+2,x
    sta pal_buf+480+20,x
    dex
    dex
    bpl @c
    jmp pal_up

; ------------------------------------------------------------------ rain
; sixteen letters of the text layer, falling. It hangs from the bank's underside (k_rtop, a row of
; the text map; never above row 4) and reaches as far as it has got (k_rbot); its top is ragged.
; A row is sent up by itself: the whole map only goes for words.
RAIN_ATTR = $20 | (TP_GREY << 2)
RAIN_LOW  = 4                   ; the first row under the HUD
; A = the row the rain starts at now -> A
rain_from:
    .a16
    lda k_cam
    sec
    sbc #29                     ; the underside, less a little
    bcs @a
    lda #$0000
@a: lsr a
    lsr a
    lsr a
    cmp #RAIN_LOW
    bcs @b
    lda #RAIN_LOW
@b: cmp #28
    bcc @x
    lda #28
@x: rts

rain_tick:
    .a16
    lda k_rain
    bne @go
    rts
@go:
    lda frame                   ; eight pixels a frame
    and #$0007
    xba
    clc
    adc #.loword(kg_rain)
    sta ptr0
    lda #256
    sta tmp0
    ldx #(VRAM_TXTTILES + RAIN_TILE*8)
    A8
    lda #^kg_rain
    sta ptr0+2
    lda #$80
    jsl dma_queue
    A16
    lda k_ppend
    cmp #2
    beq @x
    lda k_rlip                  ; the words have just changed: the rows either side of them
    beq @nl
    dec a
    sta k_rlip
    clc
    adc #(CALL_ROW - 1)
    jmp rain_row
@nl:
    ldx #182                    ; (three rows take a while: not at the end of a long tick)
    jsr past_x
    bcs @x
    lda k_storm
    cmp #2
    beq @off
    lda k_rbot                  ; still on its way down: two rows a frame
    cmp #28
    bcs @top
    lda k_busy
    bne @x
    lda k_rbot
    bne @r1
    jsr rain_dye
    jsr rain_from
    sta k_rtop
    sta k_rbot
@r1:
    jsr @more
@more:
    lda k_rbot
    cmp #28
    bcs @x
    inc k_rbot
    jmp rain_row
@x: rts
@top:                           ; the clouds have moved: so does its top, a row a frame
    lda k_busy
    bne @x
    jsr rain_from
    cmp k_rtop
    beq @x
    bcs @less
    dec k_rtop
    lda k_rtop
    jsr rain_row
    lda k_rtop
    inc a
    jsr rain_row
    lda k_rtop
    inc a
    inc a
    jmp rain_row
@less:
    inc k_rtop
    lda k_rtop
    dec a
    jsr rain_row
    lda k_rtop
    jsr rain_row
    lda k_rtop
    inc a
    jmp rain_row
@off:                           ; it's over: the last of it comes down and is gone
    lda k_tick                  ; (turn about with the light: see light_tick)
    lsr a
    bcs @x
    lda k_rtop
    cmp #28
    bcs @dry
    jsr @o1
    lda k_rtop
    cmp #28
    bcs @x
@o1:
    inc k_rtop
    lda k_rtop
    dec a
    jmp rain_row
@dry:
    stz k_rain
    stz k_rbot
    bra rain_dye
; all of it at once, and the grey letters are grey again
rain_stop:
    .a8
    A16
    lda k_rain
    beq @x
    stz k_rain
    stz k_rbot
    lda #RAIN_LOW
@r: pha
    jsr rain_fill
    pla
    inc a
    cmp #28
    bcc @r
    jsr rain_dye
    A8
    lda #$01
    sta txt_dirty
@x: A8
    rts
    .a16
; the rain's two greys (it borrows the grey letters' palette, which has none to write), or the letters' own
rain_dye:
    ldx #RGB15(17, 21, 25)
    ldy #RGB15(10, 13, 18)
    lda k_rain
    bne @d
    ldx #RGB15(24, 22, 20)
    ldy #RGB15(3, 1, 1)
@d: stx pal_buf + TP_GREY*8 + 2
    sty pal_buf + TP_GREY*8 + 4
    jmp pal_up

; A = a row of the text map: as much rain in it as there should be, and up it goes
rain_row:
    .a16
    cmp #28
    bcc @in
    rts
@in:
    pha
    jsr rain_fill
    pla
    pha
    lda txt_dirty               ; (the whole map's going up anyway)
    and #$00FF
    bne @x0
    lda $01,s
    xba                         ; x 64
    lsr a
    lsr a
    adc #.loword(txt_map)
    sta ptr0
    lda #64
    sta tmp0
    pla
    asl a
    asl a
    asl a
    asl a
    asl a
    clc
    adc #VRAM_BG3MAP
    tax
    A8
    stz ptr0+2
    lda #$80
    jsl dma_queue
    A16
    rts
@x0:
    pla
    rts

; A = row: every cell of it that isn't a word is rain, or isn't
rain_fill:
    .a16
    sta tmp0
    xba                         ; x 64
    lsr a
    lsr a
    tax
    ldy #$0000                  ; no rain up here
    lda tmp0
    cmp k_rbot
    bcs @m
    sec
    sbc k_rtop
    bcc @m
    ldy #$FFFF
    cmp #2
    bcs @m
    asl a                       ; the first two rows are only just starting: not everywhere
    asl a
    eor tmp0
    and #$0007
    asl a
    tay
    lda rain_rag,y
    tay
@m: sty tmp3
    lda tmp0
    and #$0003
    asl a
    asl a
    clc
    adc #(RAIN_TILE | (RAIN_ATTR << 8))
    sta tmp1
    lda tmp0                    ; no words down here, and it's all rain or none: quick
    cmp #(CALL_ROW + 2)         ; (a strip's edges are a row either side of it)
    bcc @slow
    lda tmp3
    beq @none
    inc a
    bne @slow
    ldy #8
@q: lda tmp1
    sta txt_map,x
    inc a
    sta txt_map+2,x
    inc a
    sta txt_map+4,x
    inc a
    sta txt_map+6,x
    txa
    clc
    adc #8
    tax
    dey
    bne @q
    rts
@none:
    ldy #8
    lda #$2000
@z: sta txt_map,x
    sta txt_map+2,x
    sta txt_map+4,x
    sta txt_map+6,x
    pha
    txa
    clc
    adc #8
    tax
    pla
    dey
    bne @z
    rts
@slow:
    lda #32
    sta tmp2
@c: lda txt_map,x
    beq @w                      ; (nothing, or rain: the rest are letters)
    cmp #$2000
    beq @w
    and #$00FF
    cmp #RAIN_TILE
    bcc @n
    cmp #(RAIN_TILE+16)
    bcs @n
@w: lsr tmp3
    bcc @dry
    lda #$8000                  ; (the mask goes round)
    tsb tmp3
    lda tmp2
    eor #$FFFF                  ; 32 - n: the column & 3
    inc a
    and #$0003
    ora tmp1
    bra @p
@dry:
    lda #$2000
@p: sta txt_map,x
    bra @n1
@n: lda tmp3                    ; (keep the mask in step)
    lsr a
    bcc @n0
    ora #$8000
@n0:
    sta tmp3
@n1:
    inx
    inx
    dec tmp2
    bne @c
    rts
; no rain in the rows right over and under the callout
rain_lips:
    .a8
    A16
    ldx #((CALL_ROW - 1)*64)
    jsr @row
    ldx #((CALL_ROW + 1)*64)
    jsr @row
    A8
    rts
@row:
    .a16
    ldy #32
@c: lda txt_map,x
    and #$01FF
    cmp #RAIN_TILE
    bcc @n
    cmp #(RAIN_TILE+16)
    bcs @n
    lda #$2000
    sta txt_map,x
@n: inx
    inx
    dey
    bne @c
    rts
; rows of holes: a first, thin one and a second, thicker
rain_rag:
    .word %0010010001001001, %1001000100100010, %0100100100010010, %1000100100100100
    .word %1101101110110111, %0111011011101101, %1011011101101110, %1110110111011011
