; Closing ceremony: bonfire night by the A-frame, log podium and fireworks,
; then the final standings table.
.p816
.smart -
.include "globals.inc"
.include "screens.inc"
.include "cer_fire.inc"
.import cer_fire, cer_guests

.import cer_tiles_end
.import cer_hdma0, cer_hdma1, cer_snaps, cer_snap0, cer_snap1
.global ms_medal_g
.export MEDAL_TILE : absolute = MS_MEDAL_G_BASE
.global stand_put, stand_palette, metal, stand_reset, stand_kind, cast_base
.import c_order, c_place, c_champs, why_line, podium_line, split_line
.import place_names, place_pts, solo_haul, solo_star
.import cer_fw, cer_win, cer_snapw

NUM_FW  = 4
FW_LIFE = 86                    ; frames: rocket, spark, bloom, sag, fall, embers
; podium step tops (tools/art_ceremony.py STEP*_Y) and the plaza
STEP1_Y = 188
STEP2_Y = 196
STEP3_Y = 201
GROUND_Y = 214
; A string of patio lanterns round the headline: bulbs on rows 0 and 5, cols 2..29
MQ_L = 2
MQ_R = 29
BULB_TILE = 100                 ; spare BG3 tile (the countdown's, unused here)
PAPER_TILE = 101                ; ...and three more: the edges of the print (snapshot)
PRESS_AT  = 240                 ; frames before PRESS A shows and A works (~4 s)
WINNER_LEN = 50                 ; frames of friends cheering before the song and fireworks
WIDE_MIN  = 5                   ; co-champions from here on share one wide top step

.segment "BSS"
fw_x:     .res NUM_FW*2
fw_y:     .res NUM_FW*2
fw_t:     .res NUM_FW*2
fw_pal:   .res NUM_FW*2
fw_next:  .res 2
cer_wait: .res 2
cer_i:    .res 2
cer_m:    .res 1
cer_k:    .res 1
cer_n:    .res 1                ; athletes on the podium (0-8)
cer_pr:   .res 1                ; PRESS A shown
cer_wide: .res 1                ; 1 = the podium is one wide gold step (a mass tie)
cer_st:   .res 1                ; the evening's order (stage)
cer_t:    .res 2                ; ...frames left of this part
cer_vis:  .res 1                ; steps from this one down are taken (3 = none yet, 0 = all)
cer_rt:   .res 1                ; frames since the last one came up (stops at 60)
cer_ft:   .res 2                ; the sign's bottom line: frames
cer_fi:   .res 1                ; ...and which it is
cer_cyc:  .res 1                ; 1 = co-champions by turns
cer_ct:   .res 2
cer_ci:   .res 1
cer_up:   .res 2
cer_tot:  .res 1                ; everybody there's a place for: past eight they take turns
cer_turn: .res 2                ; ...whose place goes next, and who has it (cer_nx)
cer_nx:   .res 1
cer_air:  .res 1                ; how far off the stump this one is
pod_who:  .res MAX_PLAYERS      ; c_order's index of whoever's in each place
pod_step: .res MAX_PLAYERS      ; 0 gold step, 1 silver, 2 bronze
pod_x:    .res MAX_PLAYERS*2
pod_y:    .res MAX_PLAYERS*2
cast_sad: .res 1               ; cast_put: whoever has no medal shrugs

.segment "HIBSS"
.export glow_pal
glow_pal: .res 128              ; sprite palettes 0-3 before the flash

.segment "SCREENS2"
.a8
.i16

; -> A = 0 rematch (same players, same events), 1 one more event, 2 new game
ceremony:
    jsl final_sort
    jsr podium_scene
    lda #$80                    ; the table, just to read
    jsl final_table
    lda #$01                    ; the credits: the photo album
    jsl photo_album
    lda #$00                    ; the table again, and what now: the cursor on REMATCH (TITLE asks first)
    jsl final_table
    rtl

; Who came to the party: in each of the four places by the fires, one of the six it suits
; (tools/art_ceremony.py SEATS) who isn't playing. The screen's off.
.include "cer_guests.inc"
crowd:
    stz tmp7                    ; the place
    stz tmp7+1
@seat:
    lda #GUESTS
    jsl rand_range
    sta tmp6
    lda #GUESTS
    sta tmp6+1                  ; (all six playing? then the last of them's in two places)
@try:
    lda tmp7
    asl a
    clc
    adc tmp7
    asl a
    adc tmp6
    TAXB
    lda f:seat_who,x
    sta tmp5
    ldx #$0000
    ldy #$0000
@p:
    tya
    cmp num_players
    bcs @free
    lda players+PL_WHO,x
    cmp tmp5
    beq @taken
    A16
    txa
    clc
    adc #PL_SIZE
    tax
    A8
    iny
    bra @p
@taken:
    lda tmp6
    inc a
    cmp #GUESTS
    bcc :+
    lda #$00
:
    sta tmp6
    dec tmp6+1
    bne @try
@free:
    lda tmp7                    ; the place's things
    asl a
    clc
    adc tmp7
    asl a
    TAXB
    A16
    lda f:seat_tab+2,x
    asl a
    sta tmp4                    ; two bytes a cell
    lda f:seat_tab+4,x
    clc
    adc #.loword(cer_guests)
    sta ptr1                    ; which cells
    adc tmp4
    sta ptr0                    ; and what's in them, person by person
    lda tmp6
    and #$00FF
    tay
    beq @there
@skip:
    lda tmp4                    ; (34 bytes a cell)
    asl a
    asl a
    asl a
    asl a
    adc tmp4
    adc ptr0
    sta ptr0
    dey
    bne @skip
@there:
    A8
    lda #^cer_guests
    sta ptr0+2
    sta ptr1+2
    lda #$80
    sta VMAIN
    A16
    ldy #$0000
@cell:
    lda [ptr1],y
    clc
    adc #VRAM_BG2MAP
    sta VMADDL
    lda [ptr0],y
    sta VMDATAL
    iny
    iny
    cpy tmp4
    bne @cell
    lda ptr0
    clc
    adc tmp4
    sta ptr0
    lda tmp4
    asl a
    asl a
    asl a
    asl a
    sta tmp0
    lda f:seat_tab,x
    asl a
    asl a
    asl a
    asl a
    clc
    adc #VRAM_BGTILES
    tax
    A8
    jsl vram_load
    inc tmp7
    lda tmp7
    cmp #4
    jne @seat
    rts

podium_scene:
    ldx #$0000
    stx cast_base
    jsl stand_reset
    jsl ppu_off
    jsl set_mode1_defaults
    jsl load_text_gfx
    VLOAD VRAM_BGTILES, cer_tiles, .loword(cer_tiles_end - cer_tiles)
    VLOAD VRAM_BG1MAP, cer_bg1, 2048
    VLOAD VRAM_BG2MAP, cer_bg2, 2048
    jsr crowd
    PLOAD 32, cer_pal, 96
    VLOAD VRAM_OBJTILES, cer_spr, (cer_spr_pal - cer_spr)
    VLOAD (VRAM_TXTTILES + BULB_TILE*8), bulb_tile, 16
    VLOAD (VRAM_TXTTILES + PAPER_TILE*8), paper_tiles, 48
    lda c_order
    ldy #$0000
    jsl stand_palette           ; (the fireworks want slot 0 even with no medals)
    jsr pod_layout              ; who stands where, in their sponsors' colours
    lda #$17
    sta tm_sh
    stz txt_bg
    ; night sky
    lda #$03
    sta $4370
    lda #<CGADD
    sta $4371
    ldx #.loword(cer_sky)
    stx $4372
    lda #^cer_sky
    sta $4374
    ; two palettes change colours behind the porch rail (art_ceremony.py)
    lda #$03
    sta $4350
    sta $4360
    lda #<CGADD
    sta $4351
    sta $4361
    ldx #.loword(cer_hdma0)
    stx $4352
    ldx #.loword(cer_hdma1)
    stx $4362
    lda #^cer_hdma0
    sta $4354
    lda #^cer_hdma1
    sta $4364
    ; the house's outline, a line at a time: fireworks go up behind it, not over it
    lda #$04
    sta $4320
    lda #<WH0
    sta $4321
    ldx #.loword(cer_win)
    stx $4322
    lda #^cer_win
    sta $4324
    lda #$0A
    sta WOBJSEL
    lda #$10
    sta TMW
    lda #$E4
    sta hdma_sh
    VLOAD (VRAM_OBJTILES + 384*16), cer_fw, 4096
    ldx #$FFFA                  ; the sign hangs 6 px clear of the top of the screen
    stx bg3y
    stz cer_vis
    stz cer_cyc
    stz cer_fi
    lda #60
    sta cer_rt
    lda #ST_WON
    sta cer_st
    lda num_players
    cmp #$01
    beq @solo
    lda c_champs
    beq @nobody
    ; somebody won: not a word about it yet
    lda #3
    sta cer_vis                 ; (nobody on the stumps)
    stz cer_st
    ldx #HUSH_LEN
    stx cer_t
    LDPTR0 str_ponds
    jsr marquee_title
    LDPTR0 str_bonfire
    jsr marquee_name
    LDPTR0 str_gather
    jsr marquee_foot
    bra @titled
@nobody:
    LDPTR0 str_ponds
    jsr marquee_title
    LDPTR0 str_nobody
    jsr marquee_name
    LDPTR0 str_next_year
    jsr marquee_foot
    bra @titled
@solo:
    ; going solo: no "champion" over nobody, just their name in lights
    LDPTR0 str_solo
    jsr marquee_title
    jsr champ_lines
@titled:
    ; fireworks
    ldx #$0000
@clr:
    stz fw_t,x
    inx
    cpx #(NUM_FW*2)
    bne @clr
    ldx #6
    stx fw_next
    ldx #$0000
    stx cer_wait
    stx cer_ft
    stz cer_pr
    jsr bulbs
    jsr draw_podium
    jsl fade_in
    lda cer_st
    cmp #ST_WON
    bne @loop
    lda c_champs
    beq @sigh
    jsr yell
    bra @loop
@sigh:
    lda #SONG_PODIUM
    jsl music_play
    SFX SFX_GROAN               ; the sigh: nobody won a thing
@loop:
    jsl wait_frame
    lda cer_rt
    cmp #60
    beq @risen
    inc cer_rt
@risen:
    lda cer_st
    cmp #ST_WON
    beq @won
    jsr stage                   ; third, second, the roll...
    jsr draw_podium
    jsr lamps
    A16
    inc cer_wait
    A8
    bra @loop
@won:
    lda c_champs                ; a winner: the song once the cheer is out
    beq @sung
    lda cer_pr                  ; (and never again if cer_wait wraps under PRESS A)
    bne @sung
    ldx cer_wait
    cpx #WINNER_LEN
    bne @sung
    lda #SONG_PODIUM
    jsl music_play
@sung:
    lda c_champs
    beq @nofw
    jsr fireworks
@nofw:
    jsr draw_podium
    jsr lamps
    jsr foot_step
    jsr name_step
    A16
    inc cer_wait
    lda cer_wait
    cmp #PRESS_AT
    A8
    bcc @loop
    lda cer_pr
    bne @in
    inc cer_pr
    LDPTR0 str_press            ; on a board at the foot of the stumps
    ldx #(26*32)
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_strip
@in:
    A16
    lda pad_new
    and #(PAD_A | PAD_START)
    A8
    jeq @loop
    jsr snapshot
    lda #$0F                    ; the print fades as it is: palettes 6 and 7 back to their
@fade:                          ; first colours every frame, and nothing moves until it's dark
    sta inidisp_sh
    pha
    lda #$01
    sta pal_dirty
    jsl wait_frame
    pla
    dec a
    bpl @fade
    lda #$80
    sta inidisp_sh
    jsl wait_frame
    jsl hdma_off
    ldx #$0000
    stx bg1y
    stx bg2y
    stx bg3y
    rts

; ------------------------------------------------------------------
; Before anybody goes: somebody takes the picture. SAY CHEESE! on the sign, a
; flash, and the evening stands still as a print, their name written under it.
SNAP_DY   = 32                  ; the picture moves up this much (tools/art_ceremony.py)
SAY_LEN   = 44
SNAP_LEN  = 540                 ; the print goes by itself after nine seconds
SNAP_ATTR = $20 | (TP_PINK << 2) ; the paper's own ink (palette 7 is rewritten)

snapshot:
    ldx #(26*32)
    jsl txt_strip_off
    SFX SFX_SELECT
    LDPTR0 str_ready
    jsr marquee_title
    LDPTR0 str_cheese
    jsr marquee_name
    LDPTR0 str_nothing
    jsr marquee_foot
    ldx #SAY_LEN
@say:
    phx
    jsl wait_frame
    lda c_champs
    beq @nofw
    jsr fireworks
@nofw:
    jsr draw_podium
    jsr lamps
    plx
    dex
    bne @say
    SFX SFX_POP
    stz cgwsel_sh               ; the flash: everything adds up to white
    lda #$3F
    sta cgadsub_sh
    ldx #$0000
@keep:
    A16
    lda pal_buf+256,x           ; (sprite palettes 0-3 take no part in the PPU's sums:
    sta f:glow_pal,x            ; obj_glow adds the white to them)
    A8
    inx
    inx
    cpx #128
    bne @keep
    ldx #$0000
@up:
    phx
    lda f:flash_w,x
    jsr obj_glow
    jsl wait_frame
    plx
    lda f:flash_w,x
    ora #$E0
    sta COLDATA
    inx
    cpx #4
    bne @up
    jsl wait_frame
    ; behind the white: the sign comes down, the paper goes round the picture
    lda #$00
    sta hdma_sh
    jsl wait_frame
    ldx #.loword(cer_snaps)
    stx $4372
    ldx #.loword(cer_snap0)
    stx $4352
    ldx #.loword(cer_snap1)
    stx $4362
    ldx #.loword(cer_snapw)     ; (all of them share a bank with their evening tables)
    stx $4322
    ldx #SNAP_DY
    stx bg1y
    stx bg2y
    ldx #$0000
    stx bg3y
    A16
@oam:
    lda oam_buf,x               ; everybody up with it
    sec
    sbc #(SNAP_DY << 8)
    sta oam_buf,x
    inx
    inx
    inx
    inx
    cpx #512
    bne @oam
    ldx #$0006
@ink:
    lda f:paper_pal,x
    sta pal_buf + 7*8,x
    dex
    dex
    bpl @ink
    A8
    jsl txt_clear
    lda #$01
    sta pal_dirty
    ldx #(0*32)                 ; paper above, below and at the sides
    ldy #(32 | (2 << 8))
    jsr paper
    ldx #(23*32)
    ldy #(32 | (6 << 8))        ; (one more: the picture's last line is row 28's)
    jsr paper
    jsr paper_edges
    jsr snap_words
    lda #^cer_snapw
    sta $4324
    lda #$E4
    sta hdma_sh
    ldx #8
@white:
    phx
    jsl wait_frame
    lda #$01
    sta pal_dirty               ; (palettes 6 and 7 change halfway down: back again)
    plx
    dex
    bne @white
    SFX SFX_TICK                ; the film winds on
    lda #31
@down:
    pha
    jsr obj_glow
    jsl wait_frame
    pla
    pha
    ora #$E0
    sta COLDATA
    pla
    beq @clear
    dec a
    cmp #20
    bcc @down
    dec a
    bra @down
@clear:
    stz cgadsub_sh
    lda #$30
    sta cgwsel_sh
    ldx #SNAP_LEN
@hold:
    phx
    jsl wait_frame
    lda #$01
    sta pal_dirty
    plx
    dex
    beq @x
    cpx #(SNAP_LEN - 40)
    bcs @hold
    A16
    lda pad_new
    and #(PAD_A | PAD_B | PAD_START)
    A8
    beq @hold
@x:
    rts
flash_w: .byte 9, 20, 28, 31

; A = 0-31: that much white on sprite palettes 0-3, off next blank
obj_glow:
    A16
    and #$001F
    sta tmp0                    ; red
    asl a
    asl a
    asl a
    asl a
    asl a
    sta tmp1                    ; green
    asl a
    asl a
    asl a
    asl a
    asl a
    sta tmp2                    ; blue
    ldx #126
@c:
    lda f:glow_pal,x
    and #$001F
    clc
    adc tmp0
    cmp #$0020
    bcc @r
    lda #$001F
@r:
    sta tmp3
    lda f:glow_pal,x
    and #$03E0
    clc
    adc tmp1
    cmp #$0400
    bcc @g
    lda #$03E0
@g:
    ora tmp3
    sta tmp3
    lda f:glow_pal,x
    and #$7C00
    clc
    adc tmp2
    bpl @b
    lda #$7C00
@b:
    ora tmp3
    sta pal_buf+256,x
    dex
    dex
    bpl @c
    A8
    lda #$01
    sta pal_dirty
    rts

; X = first cell, Y = width | height << 8
paper:
    sty tmp1
    lda #(TXT_SPACE + TXT_WIN)
    sta tmp2
    lda #SNAP_ATTR
    jsl txt_fill
    rts

; the shadow line round the picture: rows 1 and 23, columns 0 and 31
paper_edges:
    ldx #((1*32 + 1)*2)
    ldy #30
@h:
    lda #PAPER_TILE
    sta txt_map,x
    sta txt_map+22*64,x
    lda #SNAP_ATTR
    sta txt_map+1,x
    lda #(SNAP_ATTR | $80)
    sta txt_map+22*64+1,x
    inx
    inx
    dey
    bne @h
    ldx #((2*32)*2)
    ldy #21
@v:
    lda #(PAPER_TILE + 1)
    sta txt_map,x
    sta txt_map+31*2,x
    lda #SNAP_ATTR
    sta txt_map+1,x
    lda #(SNAP_ATTR | $40)
    sta txt_map+31*2+1,x
    A16
    txa
    clc
    adc #64
    tax
    A8
    dey
    bne @v
    lda #(PAPER_TILE + 2)
    sta txt_map+(1*32)*2
    sta txt_map+(1*32 + 31)*2
    sta txt_map+(23*32)*2
    sta txt_map+(23*32 + 31)*2
    lda #SNAP_ATTR
    sta txt_map+(1*32)*2+1
    lda #(SNAP_ATTR | $40)
    sta txt_map+(1*32 + 31)*2+1
    lda #(SNAP_ATTR | $80)
    sta txt_map+(23*32)*2+1
    lda #(SNAP_ATTR | $C0)
    sta txt_map+(23*32 + 31)*2+1
    rts

; who it is, and when
snap_words:
    lda num_players
    cmp #$02
    bcs @field
    lda c_order                 ; alone: just their name
    jsl player_offset
    A16
    txa
    clc
    adc #.loword(players)
    sta ptr0
    A8
    stz ptr0+2
    jsr @big
    LDPTR0 str_s_night
    bra @small
@field:
    lda c_champs
    bne @won
    LDPTR0 str_s_gang
    jsr @big
    LDPTR0 str_s_nobody
    bra @small
@won:
    lda #$00
    jsl place_names
    jsr @big
    LDPTR0 str_s_champ
    lda c_champs
    cmp #$01
    beq @small
    LDPTR0 str_s_champs
@small:
    lda #TXT_WIN
    sta txt_bg
    ldx #(26*32)
    lda #SNAP_ATTR
    jsl txt_print_centre
    stz txt_bg
    rts
@big:
    ldx #(24*32)
    lda #SNAP_ATTR
    jsl txt_big_centre
    rts

str_ready:    .byte "EVERYBODY, OVER HERE", 0
str_cheese:   .byte "SAY CHEESE!", 0
str_nothing:  .byte " ", 0
str_s_night:  .byte "BONFIRE NIGHT, TWIN PONDS", 0
str_s_gang:   .byte "THE WHOLE GANG", 0
str_s_nobody: .byte "NOBODY WON. GREAT NIGHT", 0
str_s_champ:  .byte "CHAMPION OF TWIN PONDS", 0
str_s_champs: .byte "CHAMPIONS OF TWIN PONDS", 0
paper_pal:    .word $0000, (6 | (5 << 5) | (9 << 10)), (25 | (23 << 5) | (20 << 10)), (30 | (29 << 5) | (26 << 10))
paper_tiles:  .incbin "cer_paper.bin"

lamps:
    lda cer_st                  ; the lanterns run faster under the drum roll
    cmp #ST_ROLL
    beq @fast
    lda frame
    and #$03
    bne @x
@fast:
    jmp bulbs
@x:
    rts

; ------------------------------------------------------------------
; The evening's order: a hush, third place, second place, the lamps go down
; for a drum roll, and the champion. Each comes up from behind their stump.
; A goes straight to the champion (once the hush has been seen).
ST_HUSH  = 0
ST_THIRD = 1
ST_SECOND = 2
ST_ROLL  = 3
ST_WON   = 4
HUSH_LEN = 110
PLACE_LEN = 110
ROLL_LEN = 124
stage:
    ldx cer_wait
    cpx #40
    bcc @run
    A16
    lda pad_new
    and #(PAD_A | PAD_START)
    A8
    beq @run
    jmp crown
@run:
    lda cer_st
    cmp #ST_ROLL
    bne @t
    lda cer_t                   ; the light goes: 15 down to 6
    lsr a
    lsr a
    lsr a                       ; 15 .. 0 over the roll
    cmp #6
    bcs @lit
    lda #6
@lit:
    sta inidisp_sh
@t:
    A16
    dec cer_t
    A8
    beq @next
    rts
@next:
    inc cer_st
    lda cer_st
    cmp #ST_ROLL
    beq @roll
    bcc @place
    jmp crown
@place:
    lda #3                      ; stage 1 is place 2 (third), stage 2 place 1
    sec
    sbc cer_st
    pha
    jsl place_names
    pla
    bcc @next                   ; nobody on that step (a tie above took it)
    sta cer_vis
    stz cer_rt
    cmp #$01
    beq @sil
    LDPTR0 str_third
    bra @ti
@sil:
    LDPTR0 str_second
@ti:
    jsr marquee_title
    lda cer_vis
    jsl place_names
    jsr marquee_name
    jsl place_pts
    jsr marquee_foot
    SFX SFX_CHEER
    ldx #PLACE_LEN
    stx cer_t
    rts
@roll:
    LDPTR0 str_andthe
    lda c_champs
    cmp #$02
    bcc @one
    LDPTR0 str_andthes
@one:
    jsr marquee_title
    LDPTR0 str_dots
    jsr marquee_name
    SFX SFX_ROLL
    ldx #ROLL_LEN
    stx cer_t
    rts

; the champion, the lights, everything at once
crown:
    lda #ST_WON
    sta cer_st
    stz cer_vis
    stz cer_rt
    lda #$0F
    sta inidisp_sh
    lda c_champs
    cmp #$01
    bne @co
    LDPTR0 str_champ
    jsr marquee_title
    jsr champ_lines
    bra @yell
@co:
    LDPTR0 str_cochamps
    jsr marquee_title
    lda #$00                    ; everybody's name on one line if it fits,
    jsl place_names             ; else one after the other (name_step)
    lda c_champs
    cmp #$04
    bcs @cyc
    ldy #$0000
@w:
    lda [ptr0],y
    beq @fits
    iny
    cpy #27
    bne @w
@cyc:
    lda #$01
    sta cer_cyc
    ldx #$0001
    stx cer_ct
    stz cer_ci
    bra @why
@fits:
    lda c_champs                ; ("3 TIED FOR GOLD" fits too, but names are the point)
    cmp #$02
    beq @both
    lda [ptr0]
    cmp #'A'
    bcc @cyc
@both:
    jsr marquee_name
@why:
    lda #$00                    ; "TIED ON 13 PTS AND MEDALS"
    jsl why_line
    bcc @yell
    jsr marquee_foot
@yell:
    ldx #$0000
    stx cer_wait
    stx cer_ft
    ; falls through
; everybody yells and the first two go up; the song comes in under it
yell:
    SFX SFX_CHEER
    SFX SFX_LOON
    ldx #1
    stx fw_next
    rts

; co-champions whose names don't fit one line: one after another, big
name_step:
    lda cer_cyc
    beq @x
    A16
    dec cer_ct
    A8
    bne @x
    ldx #90
    stx cer_ct
    ldx #(2*32 + MQ_L + 1)
    A16
    lda #($0200 | (MQ_R - MQ_L - 1))
    sta tmp1
    A8
    jsr wipe
    lda cer_ci
    TAXB
    lda c_order,x
    jsl player_offset
    A16
    txa
    clc
    adc #.loword(players)
    sta ptr0
    A8
    stz ptr0+2
    jsr marquee_name
    inc cer_ci
    lda cer_ci
    cmp c_champs
    bcc @x
    stz cer_ci
@x:
    rts

; X = first cell, tmp1 = size: that part of the sign is bare board again
wipe:
    lda #TXT_WIN
    sta tmp2
    lda #$20
    jsl txt_fill
    rts

; the sign's bottom line takes turns: who they played for, how it was won,
; second and third, a tie explained; solo, their medals and their best event
FOOT_LEN = 130
foot_step:
    A16
    inc cer_ft
    lda cer_ft
    cmp #FOOT_LEN
    A8
    bcc @x
    ldx #$0000
    stx cer_ft
    stz cer_k
@try:
    inc cer_fi                  ; the next one that has something to say
    lda cer_fi
    cmp #7
    bcc @in
    stz cer_fi
@in:
    inc cer_k
    lda cer_k
    cmp #9
    beq @x
    jsr foot_item
    bcc @try
    ldy #$0000                  ; (and fits)
@w:
    lda [ptr0],y
    beq @put
    iny
    cpy #27
    bne @w
    bra @try
@put:
    A16
    lda ptr0
    pha
    A8
    lda ptr0+2
    pha
    ldx #(4*32 + MQ_L + 1)
    A16
    lda #($0100 | (MQ_R - MQ_L - 1))
    sta tmp1
    A8
    jsr wipe
    pla
    sta ptr0+2
    A16
    pla
    sta ptr0
    A8
    jmp marquee_foot
@x:
    rts

; cer_fi -> carry set, ptr0 = that line; carry clear = nothing to say
foot_item:
    lda num_players
    cmp #$01
    beq @solo
    lda c_champs
    beq @no
    lda cer_fi
    beq @spons
    cmp #1
    beq @why
    cmp #2
    beq @p1
    cmp #3
    beq @p2
    cmp #4
    beq @split
@no:
    clc
    rts
@spons:
    lda c_champs
    cmp #$01
    bne @no
    jsr champ_sponsor
    sec
    rts
@why:
    lda #$01
    jsl why_line
    rts
@p1:
    lda #$01
    jsl podium_line
    rts
@p2:
    lda #$02
    jsl podium_line
    rts
@split:                         ; (who split a tie further down is for the table: under the
    clc                         ; champion's name it read as if they'd only just won)
    rts
@solo:
    lda cer_fi
    beq @ss
    cmp #5
    beq @haul
    cmp #6
    bne @no
    jsl solo_star
    rts
@ss:
    jsr champ_sponsor
    sec
    rts
@haul:
    lda c_champs
    beq @none
    jsl solo_haul
    sec
    rts
@none:
    LDPTR0 str_next_year
    sec
    rts

str_bonfire:   .byte "BONFIRE NIGHT", 0
str_gather:    .byte "GATHER ROUND, EVERYBODY", 0
str_third:     .byte "IN THIRD PLACE", 0
str_second:    .byte "IN SECOND PLACE", 0
str_andthe:    .byte "AND THE CHAMPION IS", 0
str_andthes:   .byte "AND THE CHAMPIONS ARE", 0
str_dots:      .byte ". . .", 0
str_champ:     .byte "CHAMPION OF TWIN PONDS", 0
str_cochamps:  .byte "CO-CHAMPS OF TWIN PONDS", 0
str_ponds:     .byte "THE TWIN PONDS GAMES", 0
str_nobody:    .byte "NO MEDALS TODAY", 0
str_next_year: .byte "THERE'S ALWAYS NEXT MAY", 0
str_solo:      .byte "THE PONDS SALUTE YOU", 0
str_press:     .byte "PRESS A", 0

; the champion's name in the big letters, their sponsor under it
champ_lines:
    lda c_order
    jsl player_offset
    A16
    txa
    clc
    adc #.loword(players)
    sta ptr0
    A8
    stz ptr0+2
    jsr marquee_name
    jsr champ_sponsor
    ; (falls through)
; the marquee's bottom line, ptr0
marquee_foot:
    lda #TXT_WIN
    sta txt_bg
    ldx #(4*32)
    lda #($20 | (TP_CYAN << 2))
    jsl txt_print_centre
    stz txt_bg
    rts

champ_sponsor:                  ; ptr0 = the champion's sponsor
    lda c_order
    jsl player_offset
    lda players+PL_SPONSOR,x
    A16
    and #$00FF
    asl a
    tax
    lda f:sponsor_names,x
    sta ptr0
    A8
    lda #^sponsor_names
    sta ptr0+2
    rts

; the marquee's middle, ptr0: big if it fits (26), else a plain line
marquee_name:
    ldy #$0000
@l:
    lda [ptr0],y
    beq @got
    iny
    bra @l
@got:
    cpy #27
    bcs @long
    ldx #(2*32)
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_big_centre
    rts
@long:
    lda #TXT_WIN
    sta txt_bg
    ldx #(3*32)
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_print_centre
    stz txt_bg
    rts

; a marquee bulb on the window colour (2bpp: 1 lamp, 2 rim, 3 window)
bulb_tile:
    .byte $FF, $FF, $DB, $E7, $BD, $C3, $7E, $81, $7E, $81, $BD, $C3, $DB, $E7, $FF, $FF

; the headline (ptr0) on row 2 inside the marquee
marquee_title:
    phb
    ldx #(1*32 + MQ_L + 1)
    A16
    lda #($0400 | (MQ_R - MQ_L - 1))
    sta tmp1
    A8
    lda #TXT_WIN
    sta tmp2
    lda #$20
    jsl txt_fill
    lda #TXT_WIN
    sta txt_bg
    ldx #(1*32)
    lda #($20 | (TP_WHITE << 2))
    jsl txt_print_centre
    stz txt_bg
    plb
    rts

; the lanterns chase round the marquee: every third bulb lit
bulbs:
    lda frame
    lsr a
    lsr a
    sta cer_k                   ; phase
    ; clockwise: top row, right end, bottom row, left end
    ldx #$0000                  ; bulb number
@b:
    stx cer_i
    A16
    txa
    asl a
    tax
    lda f:bulb_cell,x
    asl a
    tay
    A8
    lda cer_i
    clc
    adc cer_k
    sta WRDIVL
    stz WRDIVH
    lda #3
    sta WRDIVB
    lda #BULB_TILE
    sta txt_map,y
    nop
    nop
    nop
    nop
    nop
    nop
    lda RDMPYL
    bne @off
    lda #($20 | (TP_YELLOW << 2))
    bra @put
@off:
    lda #($20 | (TP_RED << 2))
@put:
    sta txt_map+1,y
    ldx cer_i
    inx
    cpx #64
    bne @b
    lda #$01
    sta txt_dirty
    rts
bulb_cell:
.repeat 28, i
    .word MQ_L + i
.endrepeat
.repeat 4, i
    .word (1+i)*32 + MQ_R
.endrepeat
.repeat 28, i
    .word 5*32 + MQ_R - i
.endrepeat
.repeat 4, i
    .word (4-i)*32 + MQ_L
.endrepeat

; ------------------------------------------------------------------
; pod_layout: everyone placed 1st-3rd who won a medal (up to all eight)
; goes on the step of their place; a solo player stands on the step of
; their best medal. Up to four share a step (two on 2nd / 3rd); a bigger
; crowd spills along the podium and onto the square. Palettes: slot = order.
pod_layout:
    stz cer_n
    stz cer_wide
    stz cer_tot
    ldx #$0000
    stx cer_turn
@own:
    txa
    sta pod_who,x
    inx
    cpx #MAX_PLAYERS
    bne @own
    lda #$08
    sta cer_nx
    lda c_champs
    bne @any
    ; not one medal: everybody stands down at the front anyway
@fl0:
    lda cer_n
    cmp num_players
    bcs @fl1
    cmp #$08
    bcs @fl1
    TAXB
    lda #$FF
    sta pod_step,x
    lda c_order,x
    ldy cer_n                   ; (cer_n's neighbour is 0: cer_pr)
    jsl stand_palette
    inc cer_n
    bra @fl0
@fl1:
    ldx #$0000
@fx:
    A16
    txa
    asl a                       ; x = 128 - 8(n-1) + 16k
    asl a
    asl a
    asl a
    sta tmp0
    lda cer_n
    and #$00FF
    dec a
    asl a
    asl a
    asl a
    eor #$FFFF
    sec
    adc #128
    clc
    adc tmp0
    sta tmp0
    phx
    txa
    asl a
    tax
    lda tmp0
    sta pod_x,x
    lda #GROUND_Y+2
    sta pod_y,x
    A8
    plx
    inx
    txa
    cmp cer_n
    bne @fx
    rts
@any:
    ; five or more co-champions: one wide gold step instead of 1-2-3, so
    ; nobody who tied for first stands on a 2 or a 3 (or on the pavement)
    cmp #WIDE_MIN
    bcc @steps
    lda num_players
    cmp #$02
    bcc @steps
    inc cer_wide
    VLOAD (VRAM_BG1MAP + 23*32), cer_wide_rows, (5*64)
@steps:
    stz cer_i
@who:
    lda cer_i
    cmp num_players
    jcs @placed
    TAXB
    lda c_order,x
    jsl player_offset
    A16
    lda players+PL_POINTS,x
    A8
    beq @placed
    lda num_players
    cmp #$01
    bne @rank
    ; solo: best medal
    lda players+PL_GOLD,x
    bne @s0
    lda players+PL_SILVER,x
    bne @s1
    lda #$02
    bra @st
@s1:
    lda #$01
    bra @st
@s0:
    lda #$00
    bra @st
@rank:
    lda cer_i
    TAXB
    lda c_place,x
    cmp #3
    bcs @placed
@st:
    pha
    lda cer_i
    TAXB
    pla
    sta pod_step,x
    lda cer_i                   ; (eight at once: a sprite palette each)
    cmp #$08
    bcs @dressed
    lda c_order,x
    ldy cer_i
    jsl stand_palette
    lda cer_i
    TAXB
    lda pod_step,x
    ldy cer_i
    jsl metal
    inc cer_n
@dressed:
    inc cer_tot
    inc cer_i
    jmp @who
@placed:
    ; positions
    stz cer_i
@pos:
    lda cer_i
    cmp cer_n
    bcc @p1
    rts
@p1:
    ; m = athletes on this step, k = this one's index among them
    TAXB
    lda pod_step,x
    sta tmp3                    ; step
    stz cer_m
    stz cer_k
    ldx #$0000
@cnt:
    txa
    cmp cer_n
    bcs @counted
    lda pod_step,x
    cmp tmp3
    bne @cn
    inc cer_m
    txa
    cmp cer_i
    bcs @cn
    inc cer_k
@cn:
    inx
    bra @cnt
@counted:
    lda tmp3
    beq @gold
    ; 2nd / 3rd: two fit on the step, more fan out away from the middle
    lda cer_m
    cmp #3
    bcs @fan
    jsr table_dx
    lda tmp3
    asl a
    TAXB
    A16
    lda f:step_x,x
    clc
    adc tmp0
    pha
    lda f:step_y,x
    jmp @set
@fan:
    A16
    lda cer_k
    and #$00FF
    asl a
    asl a
    asl a
    asl a                       ; k*16
    sta tmp0
    A8
    lda tmp3
    cmp #$01
    A16
    bne @right
    lda #104
    sec
    sbc tmp0
    jmp @surf
@right:
    lda #152
    clc
    adc tmp0
    jmp @surf
@gold:
    .a8
    lda cer_wide
    bne @wide
    lda cer_m
    cmp #5
    jcs @crowd
    cmp #3
    bcc @near
    ; three or four level on gold: nobody else has a step, so they take all three
    asl a
    asl a
    clc
    adc cer_k                   ; m*4 + k
    TAXB
    lda f:all_x - 12,x
    A16
    and #$00FF
    jmp @surf
@near:
    .a8
    jsr table_dx
    A16
    lda #128
    clc
    adc tmp0
    pha
    lda #STEP1_Y
    jmp @set
@wide:
    .a8
    ; x = wide_x0[m] + k * wide_sp[m], all on the wide top step
    lda cer_m
    sec
    sbc #WIDE_MIN
    TAXB
    lda f:wide_x0,x
    sta tmp0
    stz tmp0+1
    lda f:wide_sp,x
    sta tmp1
    ldx #$0000
@wk:
    txa
    cmp cer_k
    beq @wset
    lda tmp0
    clc
    adc tmp1
    sta tmp0
    inx
    bra @wk
@wset:
    A16
    lda tmp0
    pha
    lda #STEP1_Y
    jmp @set
@crowd:
    ; x = 128 - 8(m-1) + 16k, standing on whatever is under them
    A16
    lda cer_m
    and #$00FF
    dec a
    asl a
    asl a
    asl a
    eor #$FFFF
    inc a
    clc
    adc #128
    sta tmp0
    lda cer_k
    and #$00FF
    asl a
    asl a
    asl a
    asl a
    clc
    adc tmp0
@surf:
    pha
    jsr surface_y
@set:
    .a16
    sta tmp0
    lda cer_i
    and #$00FF
    asl a
    tax
    lda tmp0
    sta pod_y,x
    pla
    sta pod_x,x
    A8
    inc cer_i
    jmp @pos

; A16 = x -> A16 = y of the top of whatever is under it
.a16
surface_y:
    cmp #80
    bcc @g
    cmp #112
    bcc @s2
    cmp #144
    bcc @s1
    cmp #176
    bcc @s3
@g:
    lda #GROUND_Y
    rts
@s1:
    lda #STEP1_Y
    rts
@s2:
    lda #STEP2_Y
    rts
@s3:
    lda #STEP3_Y
    rts
.a8

; tmp0 = podium_dx[m-1][k] (signed word)
table_dx:
    lda cer_m
    dec a
    asl a
    asl a
    clc
    adc cer_k
    asl a
    TAXB
    A16
    lda f:podium_dx,x
    sta tmp0
    A8
    rts

all_x: .byte 96, 128, 160, 0,  96, 118, 138, 160

; the wide step (80..176): m = 5..8 co-champions
wide_x0: .byte 96, 88, 86, 86
wide_sp: .byte 16, 16, 14, 12
; BG1 rows 23-27 of the one-wide-step podium (tools/art_ceremony.py)
cer_wide_rows: .incbin "cer_bg1w.bin", 23*64, 5*64

step_x: .word 128, 96, 160
step_y: .word STEP1_Y, STEP2_Y, STEP3_Y
; x offset for the k-th of m athletes sharing a step: [m-1][k]
podium_dx: .word 0, 0, 0, 0
           .word $FFF8, 8, 0, 0
           .word $FFF4, 0, 12, 0
           .word $FFEE, $FFFA, 6, 18

; the champions, each with their medal on the chest: themselves (tools/stands.py),
; four keys of cheering, 8 frames each. The jumpers jump. Six or more on the podium
; stand slim, shoulder to shoulder (the sprite hardware only draws so much on one
; line); past eight, whoever's been up longest makes room for the next.
SLIM_MIN = 6
draw_podium:
    jsl oam_clear
    jsr take_turns
    stz cer_i
@p:
    lda cer_i
    cmp cer_n
    bcc @in
    jsr burn
    jmp draw_fireworks
@in:
    asl a
    TAXB
    A16
    lda pod_x,x
    sta spr_x
    lda pod_y,x
    sta spr_y
    A8
    lda cer_i
    TAXB
    lda pod_step,x
    sta tmp3
    ldx #$0000
    stx cer_up
    cmp cer_vis                 ; not called yet
    bcs @there
    inc cer_i
    jmp @p
@there:
    bne @posd                   ; just called: up from behind the stump
    lda cer_rt
    cmp #RISE_N
    bcs @posd
    TAXB
    lda f:rise_y,x
    A16
    and #$00FF
    sec
    sbc #12
    clc
    adc spr_y
    sta spr_y
    A8
    lda cer_rt
    cmp #RISE_FRONT
    bcs @posd
    inc cer_up                  ; (still behind it)
@posd:
    stz cer_air
    ; everyone a little out of step with their neighbour
    lda cer_i
    asl a
    asl a
    asl a
    asl a
    sec
    sbc cer_i                   ; 15 frames apart
    clc
    adc frame
    and #$1F
    sta tmp1                    ; where in the 32-frame cheer
    lsr a
    lsr a
    lsr a
    sta tmp0                    ; key 0-3
    lda cer_n
    cmp #SLIM_MIN
    bcc @big
    lda tmp0
    and #$01
    clc
    adc #5
    sta tmp0
    bra @posed
@big:
    jsr who_there
    jsl player_who
    TAXB
    lda f:stand_kind,x
    and #$FE
    bne @posed                  ; (0 = a jumper)
    lda tmp1                    ; the jump: off the stump and back
    TAXB
    lda f:hop_y,x
    sta cer_air
    A16
    and #$00FF
    sta tmp1
    lda spr_y
    sec
    sbc tmp1
    sta spr_y
    A8
@posed:
    ; palette slot = order, priority 3 (in front of the podium)
    lda cer_i
    and #$07
    asl a
    ora #$30
    ldx cer_up
    beq @front
    and #$EF                    ; behind the podium, in front of the yard
@front:
    sta tmp5
    stz tmp5+1
    lda tmp5
    pha
    jsr who_there
    jsl stand_put
    pla
    ldx cer_up
    bne @on
    xba
    lda cer_air
    beq @on
    xba
    jsr air_shadow
@on:
    inc cer_i
    jmp @p

; A = the attributes of whoever's in the air over place cer_i: their shadow on the stump
SHADOW_TILE = 5
air_shadow:
    sta spr_attr
    ldx #SHADOW_TILE
    stx spr_tile
    stz spr_size
    lda cer_i
    asl a
    TAXB
    A16
    lda pod_y,x
    dec a
    dec a
    sta spr_y
    lda pod_x,x
    sec
    sbc #8
    sta spr_x
    A8
    jsl oam_put
    A16
    lda spr_x
    clc
    adc #8
    sta spr_x
    A8
    lda spr_attr
    ora #$40
    sta spr_attr
    jsl oam_put
    rts

; -> A = the player in place cer_i
who_there:
    lda cer_i
    TAXB
    lda pod_who,x
    TAXB
    lda c_order,x
    rts

; more than eight to a podium: a new face every two seconds
TURN_LEN = 112
take_turns:
    lda cer_tot
    cmp #$09
    bcc @x
    inc cer_turn+1
    lda cer_turn+1
    cmp #TURN_LEN
    bcc @x
    stz cer_turn+1
    lda cer_turn
    TAXB
    lda cer_nx
    sta pod_who,x
    TAXB
    lda c_order,x
    pha
    lda cer_turn
    TAYB
    pla
    jsl stand_palette
    lda cer_turn
    inc a
    and #$07
    sta cer_turn
    lda cer_nx
    inc a
    cmp cer_tot
    bcc @n
    lda #$00
@n:
    sta cer_nx
@x:
    rts

; up from behind a stump: 12 = standing on it
RISE_N = 24
RISE_FRONT = 13
rise_y: .byte 60, 54, 47, 40, 33, 26, 20, 14, 9, 5, 2, 0, 0, 0, 1, 2, 4, 6, 9, 12, 14, 13, 12, 12

; ------------------------------------------------------------------
; The same people on the menus' boards. cast_load (screen off) puts the medal and the
; figures' room in the second half of the sprites' tiles; then, each frame,
; cast_put: A = player (or $80 + n: one of the gang), X = medal (0-2, $FF none), tmp5 = attributes (its
; palette is the figure's room too), spr_x / spr_y = where the feet are. Off the frame counter, each their own way.
CAST_TILE = 128
cast_load:
    VLOAD (VRAM_OBJTILES + CAST_TILE*16), cer_spr, (cer_spr_pal - cer_spr)
    stz cast_sad
    jsl stand_reset
    rtl

; after cast_load, for a screen that shows who won what: whoever has no medal shrugs
cast_shrug:
    lda #$01
    sta cast_sad
    rtl

cast_put:
    stx tmp3
    pha
    asl a                       ; each a little out of step
    asl a
    asl a
    sta tmp0
    asl a
    adc tmp0
    adc frame
    lsr a
    lsr a
    lsr a
    and #$03
    sta tmp0
    lda cast_sad
    beq @any
    lda tmp3
    bpl @any
    lda #$04
    sta tmp0
@any:
    ldx #CAST_TILE
    stx cast_base
    pla
    jsl stand_put
    ldx #$0000
    stx cast_base
    rtl

hop_y:      .byte 0, 0, 0, 0, 0, 0, 0, 1, 3, 5, 6, 8, 9, 10, 11, 11
            .byte 12, 12, 11, 11, 10, 9, 8, 6, 4, 2, 0, 0, 0, 0, 0, 0

; the bonfires: the next frame of the left one's 25 tiles, and two frames later the right one's,
; three pictures ahead
burn:
    ldx #(VRAM_BGTILES + CER_FIRE_TILE*16)
    lda frame
    and #$03
    beq @go
    cmp #$02
    bne @x
    ldx #(VRAM_BGTILES + CER_FIRE_TILE*16 + 25*16)
    lda #(3*4)
@go:
    clc
    adc frame
    lsr a
    lsr a
    and #(CER_FIRE_N - 1)
    phx
    A16
    and #$00FF
    tax
    lda #.loword(cer_fire)
@f:
    cpx #$0000
    beq @at
    clc
    adc #(25*32)
    dex
    bra @f
@at:
    sta ptr0
    lda #(25*32)
    sta tmp0
    A8
    lda #^cer_fire
    sta ptr0+2
    plx
    lda #$80
    jsl dma_queue
@x:
    rts


; launch, burst, fade: each firework in one of the podium athletes' colours
fireworks:
    A16
    dec fw_next
    A8
    jne @age
    lda #20
    jsl rand_range
    clc
    adc #12
    sta fw_next
    stz fw_next+1
    ; find a free burst
    ldx #$0000
@f:
    lda fw_t,x
    beq @new
    inx
    inx
    cpx #(NUM_FW*2)
    bne @f
    bra @age
@new:
    stx cer_i
    lda #174                    ; (never on the moon: it's at 23-40)
    jsl rand_range
    clc
    adc #68
    ldx cer_i
    sta fw_x,x
    stz fw_x+1,x
    lda #26                     ; y 74..99: under the sign, over the roof
    jsl rand_range
    clc
    adc #74
    ldx cer_i
    sta fw_y,x
    stz fw_y+1,x
    ; and never over the marquee or a banner: try again in a moment
    jsr fw_clear
    bcc @launch
    lda #2
    sta fw_next
    bra @age
@launch:
    ldx cer_i
    lda #FW_LIFE
    sta fw_t,x
    lda cer_n
    jsl rand_range
    and #$07
    asl a
    ora #$20                    ; priority 2: in front of the trees
    ldx cer_i
    sta fw_pal,x
    SFX SFX_FIREWORK
@age:
    ldx #$0000
@a:
    lda fw_t,x
    beq @n
    dec fw_t,x
@n:
    inx
    inx
    cpx #(NUM_FW*2)
    bne @a
    rts

; carry set = the heart of burst cer_i (fw_x, fw_y) would sit on text: the
; marquee, a banner, or where PRESS A will go. (Its needles may go behind
; them: the letters are always in front.)
fw_clear:
    ldx cer_i
    A16
    lda fw_y,x
    sec
    sbc #6
    lsr a
    lsr a
    lsr a
    sta tmp1                    ; first row
    sta tmp6
    lda fw_y,x
    clc
    adc #6
    lsr a
    lsr a
    lsr a
    sta tmp2                    ; last row
    lda fw_x,x
    sec
    sbc #12
    bpl @l0
    lda #$0000
@l0:
    lsr a
    lsr a
    lsr a
    sta tmp3                    ; first column
    lda fw_x,x
    clc
    adc #12
    lsr a
    lsr a
    lsr a
    cmp #32
    bcc @r0
    lda #31
@r0:
    sta tmp4                    ; last column
@row:
    lda tmp1
    asl a
    asl a
    asl a
    asl a
    asl a
    clc
    adc tmp3
    asl a
    tax
    lda tmp3
    sta tmp5
@col:
    lda txt_map,x
    bne @hit
    inx
    inx
    lda tmp5
    inc a
    sta tmp5
    cmp tmp4
    bcc @col
    beq @col
    lda tmp1
    inc a
    sta tmp1
    cmp tmp2
    bcc @row
    beq @row
@ok:
    A8
    clc
    rts
@hit:
    A8
    sec
    rts

draw_fireworks:
    ldx #$0000
@d:
    lda fw_t,x
    bne @live
    jmp @n
@live:
    stx cer_i
    A16
    lda fw_x,x
    sta spr_x
    lda fw_y,x
    sta spr_y
    A8
    lda fw_pal,x
    sta tmp5
    stz tmp5+1
    ; by age: 86..77 rocket, 76..73 a spark, 72..69 opening, 68..56 in bloom,
    ; 55..36 the arms sag, 35..16 they fall, 15..1 embers
    lda fw_t,x
    cmp #77
    bcc @f1
    ; rocket rising
    sbc #77
    asl a
    asl a
    asl a
    A16
    and #$00FF
    clc
    adc spr_y
    sta spr_y
    cmp #134                    ; (still behind the porch)
    A8
    bcc @up
    jmp @n
@up:
    LDPTR1 ms_rocket
    ldx #MS_ROCKET_BASE
    bra @go
@f1:
    cmp #73
    bcc @fq
    LDPTR1 ms_fw1
    ldx #MS_FW1_BASE
    bra @go
@fq:
    cmp #69
    bcc @f2
    LDPTR1 ms_fwq
    ldx #MS_FWQ_BASE
    bra @go
@f2:
    ldx #MS_FWB0_BASE
    cmp #56
    bcc @f3
    LDPTR1 ms_fwb0
    bra @go
@f3:
    cmp #36
    bcc @f4
    LDPTR1 ms_fwb1
    bra @go
@f4:
    cmp #16
    bcc @f5
    LDPTR1 ms_fwb2
    bra @go
@f5:
    LDPTR1 ms_fwb3
@go:
    stx tmp6
    jsl oam_meta
    ldx cer_i
@n:
    inx
    inx
    cpx #(NUM_FW*2)
    beq @x
    jmp @d
@x:
    rts

.include "cer_meta.inc"
