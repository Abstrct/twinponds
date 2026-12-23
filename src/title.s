; Title screen: the A-frame at last light, a fire going, somebody in the kitchen; logo slides in, PRESS START
.p816
.smart -
.include "globals.inc"
.include "screens.inc"

.global t_demo                  ; menu.s clears it (a demo cut short to the menu)

.segment "BSS"
t_slide:    .res 2      ; logo distance still to travel (px)
t_walk:     .res 2      ; whoever's in the kitchen: frames since they set off
t_who:      .res 1      ; ...and which of them it is
t_geese:    .res 2
t_call:     .res 2      ; frames to the next loon call
t_ready:    .res 1
t_song:     .res 1      ; sound test: the song on the MUSIC line
t_sfx:      .res 1      ; sound test: the effect on the SOUND line
t_strow:    .res 1      ; sound test: 0 MUSIC line, 1 SOUND line
t_st:       .res 1      ; sound test panel open (no attract while it is)
t_idle:     .res 2      ; frames without a button press (attract mode)
t_att:      .res 1      ; attract panel on screen: 0 none, 2 records
t_demo:     .res 1      ; set when we asked for a demo: the next title starts settled

; Attract loop: title, RECORDS, then title_screen returns
; A = $FF and game_main plays a gameplay demo and comes back here.
; START returns A = 0 (on to the main menu).
ATT_WAIT  = 1200        ; 20 s of title before the first panel
ATT_BACK  = 600         ; after a demo: 10 s of title before the panels
ATT_SHOW  = 480         ; each panel stays up 8 s
TITLE_DEMO = $FF
TP_PROMPT = TP_YELLOW
PROMPT_ROW = 24
.define RGB(r,g,b) ((((b)>>3)<<10)|(((g)>>3)<<5)|((r)>>3))

.segment "SCREENS2"
.a8
.i16

title_screen:
    jsl ppu_off
    jsl set_mode1_defaults
    VLOAD VRAM_BGTILES, title_tiles, .loword(title_tiles_end - title_tiles)
    VLOAD VRAM_BG1MAP, title_bg1, 2048
    VLOAD VRAM_BG2MAP, title_bg2, 2048
    PLOAD 32, title_pal, 96             ; logo, then the skyline's five
    VLOAD VRAM_OBJTILES, spr_title, (spr_title_pal - spr_title)
    PLOAD 128, spr_title_pal, 32
    jsl load_text_gfx
    stz txt_bg
    stz hdma_sh

    ; logo parked on the empty right half of BG1
    ldx #256
    stx t_slide
    stx bg1x
    ldx #(WALK_WAIT - 200)
    stx t_walk
    stz t_who
    ldx #300
    stx t_geese
    ldx #200
    stx t_call
    stz t_ready
    stz t_song
    stz t_sfx
    stz t_strow
    stz t_st
    stz t_att
    ldx #$0000
    stx t_idle
    ; back from a demo: logo already in place, shorter wait for the panels
    lda t_demo
    beq @fresh
    stz t_demo
    stx t_slide
    stx bg1x
    lda #$01
    sta t_ready
    ldx #(ATT_WAIT - ATT_BACK)
    stx t_idle
@fresh:

    jsl fade_in
    lda #SONG_TITLE
    jsl music_play

@loop:
    jsl wait_frame
    jsl oam_clear
    jsr title_sprites
    jsr title_flicker

    ; logo slide: ease out
    A16
    lda t_slide
    beq @slid
    lsr a
    lsr a
    lsr a
    bne @step
    lda #$0001
@step:
    sta tmp0
    lda t_slide
    sec
    sbc tmp0
    sta t_slide
    eor #$FFFF
    inc a
    clc
    adc #512
    and #$01FF
    sta bg1x
    lda t_slide
    bne @not_yet
    stz bg1x
    A8
    SFX SFX_SELECT
    lda #$01
    sta t_ready
    bra @blink
@not_yet:
@slid:
    A8
    lda t_ready
    beq @input
    lda t_st                    ; (the sound test's own line is there)
    bne @input
@blink:
    lda frame
    and #$20
    beq @hide
    PRINTC PROMPT_ROW, TP_PROMPT, str_press
    bra @shown
@hide:
    PRINTC PROMPT_ROW, TP_PROMPT, str_blank
@shown:
    stz txt_bg

@input:
    A16
    lda pad_new
    A8
    bne @pressed
    jsr attract_tick
    jcs @demo
    jmp @loop
@pressed:
    ldx #$0000
    stx t_idle
    lda t_att
    beq @awake
    ; the first press only wakes the title (START still starts)
    jsr attract_off
    A16
    lda pad_new
    and #PAD_START
    A8
    jeq @loop
@awake:
    lda t_st
    beq @no_st
    ; sound test open: it has the pad; START still starts the games
    jsr st_input
    A16
    lda pad_new
    and #PAD_START
    A8
    jeq @loop
    bra @start
@no_st:
    A16
    lda pad_new
    and #PAD_SELECT
    A8
    beq @no_sel
    jsr st_open
    jmp @loop
@no_sel:
    A16
    lda pad_new
    and #(PAD_START | PAD_A)
    A8
    jeq @loop
@start:
    lda t_ready
    bne @go
    ; skip the slide
    ldx #$0000
    stx t_slide
    stx bg1x
    lda #$01
    sta t_ready
    jmp @loop
@go:
    SFX SFX_SELECT
    jsl fade_out
    jsl hdma_off
    jsl music_stop
    lda #$00
    rtl
@demo:
    ; idle cycle done: ask game_main for a gameplay demo
    lda #$01
    sta t_demo
    jsl fade_out
    jsl hdma_off
    jsl music_stop
    lda #TITLE_DEMO
    rtl

; attract mode: after 20 s idle, the records, then a demo.
; Carry set = time for the demo.
attract_tick:
    lda t_ready
    beq @x
    lda t_st
    bne @x
    A16
    inc t_idle
    lda t_idle
    cmp #ATT_WAIT
    beq @records
    cmp #(ATT_WAIT + ATT_SHOW)
    beq @demo
    A8
@x:
    clc
    rts
@records:
    A8
    jsr attract_records
    clc
    rts
@demo:
    stz t_idle
    A8
    sec
    rts

; clear the panel and its frame (rows 2-20, columns 2-29)
attract_off:
    stz t_att
    lda tm_sh
    ora #$01                    ; the logo back
    sta tm_sh
    ldx #(1*32 + 2)
    A16
    lda #$141C                  ; 28 x 20
    sta tmp1
    A8
    stz tmp2
    lda #$00
    jsl txt_fill
    rts

; rows 1-20: one clear row above PRESS START
attract_box:
    ldx #(1*32 + 2)
    A16
    lda #$141C                  ; 28 x 20
    sta tmp1
    A8
    lda #($20 | (TP_ORANGE << 2))
    jsl txt_box
    lda #TXT_WIN
    sta txt_bg
    lda tm_sh
    and #$FE                    ; logo off: no sliver of it above the frame
    sta tm_sh
    rts

attract_records:
    lda #$02
    sta t_att
    jsr attract_box
    BIGC 2, TP_YELLOW, str_att_rec
    stz tmp7
@ev:
    ; row 5 + ev*2
    lda tmp7
    A16
    and #$00FF
    asl a
    clc
    adc #5
    asl a
    asl a
    asl a
    asl a
    asl a
    sta tmp5
    lda tmp7
    and #$00FF
    asl a
    tax
    lda f:ev_names,x
    sta ptr0
    lda tmp5
    clc
    adc #3
    tax
    A8
    lda #^ev_names
    sta ptr0+2
    lda #($20 | (TP_CYAN << 2))
    jsl txt_print
    lda tmp7
    A16
    and #$00FF
    asl a
    asl a
    asl a
    asl a
    tax
    lda records,x
    sta tmp1
    lda tmp5
    clc
    adc #23
    tax
    A8
    ldy #5
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_num
    inc tmp7
    lda tmp7
    cmp #NUM_EVENTS
    bne @ev
    PRINTC 19, TP_WHITE, str_att_rec2
    stz txt_bg
    rts

; ------------------------------------------------------------------
; Sound test: a panel over the title (SELECT). Two lines: MUSIC (the
; songs) and SOUND (the effects). UP / DOWN pick the line, LEFT / RIGHT
; browse and play, A plays the selection again, SELECT is always "next
; song", B closes the panel, START still starts the games.
ST_MUS_ROW = 8
ST_SFX_ROW = 15

; SELECT on the title: open the panel on the next song
st_open:
    lda #$01
    sta t_st
    stz t_strow
    jsr attract_box             ; leaves txt_bg = window
    BIGC 2, TP_YELLOW, str_st_title
    LDPTR0 str_st_music
    ldx #(6*32 + 4)
    lda #($20 | (TP_CYAN << 2))
    jsl txt_print
    LDPTR0 str_st_sound
    ldx #(13*32 + 4)
    lda #($20 | (TP_CYAN << 2))
    jsl txt_print
    PRINTC 18, TP_GREY, str_st_keys
    stz txt_bg
    PRINTC PROMPT_ROW, TP_GREY, str_wipe
    PRINTC PROMPT_ROW, TP_GREY, str_st_hint
    lda #$01
    jmp st_song_step            ; plays it and draws everything

; the pad while the panel is open (START is the caller's)
st_input:
    A16
    lda pad_new
    bit #PAD_SELECT
    bne @select
    bit #PAD_B
    bne @close
    bit #(PAD_UP | PAD_DOWN)
    bne @row
    bit #PAD_RIGHT
    bne @right
    bit #PAD_LEFT
    bne @left
    bit #PAD_A
    bne @play
    A8
    rts
@select:
    A8
    stz t_strow
    lda #$01
    jmp st_song_step
@close:
    A8
    stz t_st
    SFX SFX_BACK
    jsr attract_off
    PRINTC PROMPT_ROW, TP_GREY, str_wipe
    rts
@row:
    A8
    lda t_strow
    eor #$01
    sta t_strow
    jmp st_draw
@right:
    A8
    lda #$01
    bra @step
@left:
    A8
    lda #$FF
@step:
    pha
    lda t_strow
    beq @mus
    pla
    jmp st_sfx_step
@mus:
    pla
    jmp st_song_step
@play:
    A8
    lda t_strow
    bne @fx
    lda t_song
    jsl music_play
    rts
@fx:
    lda t_sfx
    jsl sfx_play
    rts

; A = +1 / $FF: the next / previous song, played and drawn
st_song_step:
    clc
    adc t_song
    bpl @nowrap
    lda #(NUM_SONGS - 1)
@nowrap:
    cmp #NUM_SONGS
    bcc @ok
    lda #$00
@ok:
    sta t_song
    jsl music_play
    jmp st_draw

; A = +1 / $FF: the next / previous effect, played and drawn
st_sfx_step:
    clc
    adc t_sfx
    bpl @nowrap
    lda #(NUM_SFX - 1)
@nowrap:
    cmp #NUM_SFX
    bcc @ok
    lda #$00
@ok:
    sta t_sfx
    jsl sfx_play
    jmp st_draw

; both lines: the counters, the names (the picked line yellow, with
; arrows), the song's band underneath
st_draw:
    lda #TXT_WIN
    sta txt_bg
    ; MUSIC  n OF 12
    lda t_song
    inc a
    A16
    and #$00FF
    sta tmp1
    A8
    ldx #(6*32 + 20)
    ldy #2
    lda #($20 | (TP_WHITE << 2))
    jsl txt_num
    LDPTR0 str_st_of_mus
    ldx #(6*32 + 22)
    lda #($20 | (TP_GREY << 2))
    jsl txt_print
    ; SOUND  n OF 33
    lda t_sfx
    inc a
    A16
    and #$00FF
    sta tmp1
    A8
    ldx #(13*32 + 20)
    ldy #2
    lda #($20 | (TP_WHITE << 2))
    jsl txt_num
    LDPTR0 str_st_of_sfx
    ldx #(13*32 + 22)
    lda #($20 | (TP_GREY << 2))
    jsl txt_print
    ; the song
    lda t_song
    A16
    and #$00FF
    asl a
    tax
    lda f:song_names,x
    sta ptr0
    A8
    lda #^song_names
    sta ptr0+2
    ldx #(ST_MUS_ROW*32)
    lda t_strow
    eor #$01                    ; 1 = this line is picked
    jsr st_line
    ; its band
    lda t_song
    A16
    and #$00FF
    asl a
    tax
    lda f:song_after,x
    sta ptr0
    A8
    lda #^song_after
    sta ptr0+2
    ldx #((ST_MUS_ROW + 2)*32)
    jsr st_clear
    lda #($20 | (TP_GREY << 2))
    jsl txt_print_centre
    ; the effect
    lda t_sfx
    A16
    and #$00FF
    asl a
    tax
    lda f:sfx_names,x
    sta ptr0
    A8
    lda #^sfx_names
    sta ptr0+2
    ldx #(ST_SFX_ROW*32)
    lda t_strow                 ; 1 = this line is picked
    jsr st_line
    stz txt_bg
    rts

; X = row * 32: blank the inside of the panel on that row (keeps X)
st_clear:
    phx
    A16
    txa
    clc
    adc #3
    tax
    lda #$011A                  ; 26 x 1
    sta tmp1
    A8
    lda #(TXT_SPACE + TXT_WIN)
    sta tmp2
    lda #$20
    jsl txt_fill
    plx
    rts

; ptr0 = name, X = row * 32, A = 1 picked / 0 not: the name centred, and
; on the picked line yellow between arrows. txt_bg = window.
st_line:
    sta tmp3
    jsr st_clear
    stx tmp4
    lda tmp3
    beq @white
    lda #($20 | (TP_YELLOW << 2))
    bra @col
@white:
    lda #($20 | (TP_WHITE << 2))
@col:
    jsl txt_print_centre
    lda tmp3
    beq @x
    ; start = (32 - len) / 2; arrows one blank either side of the name
    ldy #$0000
@len:
    lda [ptr0],y
    beq @got
    iny
    bra @len
@got:
    tya
    eor #$FF
    sec
    adc #32
    lsr a
    sta tmp0                    ; first column of the name
    sec
    sbc #2
    cmp #3                      ; the longest names: stay off the frame
    bcs @in_l
    lda #3
@in_l:
    A16
    and #$00FF
    clc
    adc tmp4
    tax
    A8
    lda #(TXT_ARROW_L + TXT_WIN)
    sta tmp2
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_char
    tya
    sec                         ; + 1: one blank cell after the name
    adc tmp0
    cmp #29
    bcc @in_r
    lda #28
@in_r:
    A16
    and #$00FF
    clc
    adc tmp4
    tax
    A8
    lda #(TXT_ARROW_R + TXT_WIN)
    sta tmp2
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_char
@x:
    rts

song_names:
    .addr str_s0, str_s1, str_s2, str_s3, str_s4, str_s5, str_s6, str_s7, str_s8, str_s9, str_s10, str_s11
    .assert (* - song_names) = NUM_SONGS * 2, error, "sound test: every song needs a name"
song_after:
    .addr str_a0, str_a1, str_a2, str_a3, str_a4, str_a5, str_a6, str_a7, str_a8, str_a9, str_a10, str_a11
str_s0: .byte "WHEAT KIN", 0
str_a0: .byte "AFTER THE TRAGICALLY HIP", 0
str_s1: .byte "WAGON HEEL", 0
str_a1: .byte "AFTER OLD CROW MEDICINE", 0
str_s2: .byte "EL BIRDIO", 0
str_a2: .byte "AFTER WEEZER", 0
str_s3: .byte "THE ARROWS ARE DEAD", 0
str_a3: .byte "AFTER THE CONCHORDS", 0
str_s4: .byte "WISH YOU WERE SMOKE-FREE", 0
str_a4: .byte "AFTER PINK FLOYD", 0
str_s5: .byte "HIGH AND NOT DRY", 0
str_a5: .byte "AFTER RADIOHEAD", 0
str_s6: .byte "HIDE YO FLIES", 0
str_a6: .byte "AFTER A LOCAL NEWS CLIP", 0
str_s7: .byte "COLDPATRA", 0
str_a7: .byte "AFTER THE LUMINEERS", 0
str_s8: .byte "TOO PALE FOR EVERYONE", 0
str_a8: .byte "AFTER COLLEGE HUMOUR", 0
str_s9: .byte "DECENT TIMES", 0
str_a9: .byte "AFTER MARCY PLAYGROUND", 0
str_s10: .byte "THE OLD A-FRAME", 0
str_a10: .byte "AFTER BARENAKED LADIES", 0
str_s11: .byte "BRIEF CHAPTER", 0
str_a11: .byte "AFTER MOTHER MOTHER", 0
sfx_names:
    .addr fx0, fx1, fx2, fx3, fx4, fx5, fx6, fx7, fx8, fx9, fx10, fx11, fx12, fx13, fx14, fx15
    .addr fx16, fx17, fx18, fx19, fx20, fx21, fx22, fx23, fx24, fx25, fx26, fx27, fx28, fx29, fx30, fx31
    .addr fx32
    .assert (* - sfx_names) = NUM_SFX * 2, error, "sound test: every effect needs a name"
fx0: .byte "BLIP", 0
fx1: .byte "SELECT", 0
fx2: .byte "BACK", 0
fx3: .byte "JUMP", 0
fx4: .byte "CRASH", 0
fx5: .byte "COIN", 0
fx6: .byte "WHISTLE", 0
fx7: .byte "ATV HORN", 0
fx8: .byte "BARK", 0
fx9: .byte "SPLASH", 0
fx10: .byte "BELL", 0
fx11: .byte "GO!", 0
fx12: .byte "READY", 0
fx13: .byte "FOOTSTEP", 0
fx14: .byte "SIP", 0
fx15: .byte "CHEER", 0
fx16: .byte "TICK", 0
fx17: .byte "GROAN", 0
fx18: .byte "LOON", 0
fx19: .byte "HONK!", 0
fx20: .byte "FIREWORK", 0
fx21: .byte "CHOMP", 0
fx22: .byte "THWACK", 0
fx23: .byte "TWANG", 0
fx24: .byte "THUNK", 0
fx25: .byte "COUGH", 0
fx26: .byte "SUNSCREEN", 0
fx27: .byte "SIZZLE", 0
fx28: .byte "CRACK A COLD ONE", 0
fx29: .byte "YELP", 0
fx30: .byte "WHOOSH", 0
fx31: .byte "POP", 0
fx32: .byte "DRUM ROLL", 0
str_st_title:  .byte "SOUND TEST", 0
str_st_music:  .byte "MUSIC", 0
str_st_sound:  .byte "SOUND", 0
str_st_of_mus: .byte " OF 12", 0
str_st_of_sfx: .byte " OF ", '0' + NUM_SFX / 10, '0' + (NUM_SFX .mod 10), 0
str_st_keys:   .byte TXT_ARROW_U+32, TXT_ARROW_D+32, " PICK  ", TXT_ARROW_L+32, TXT_ARROW_R+32, " CHANGE  A PLAY", 0
str_st_hint:   .byte "B CLOSE    START MENU", 0

; the firelight on the yard, the stones and the chairs: the scene's palettes, four ways (tools/art_title.py)
title_flicker:
    lda frame
    and #$07
    bne @x
    lda frame
    lsr a
    lsr a
    lsr a
    and #$0F
    TAXB
    lda f:flick,x
    A16
    and #$00FF
    xba                         ; 160 bytes each: 128 + 32
    lsr a
    pha
    lsr a
    lsr a
    clc
    adc 1,s
    tax
    pla
    ldy #$0000
@c:
    lda f:title_lit,x
    sta pal_buf + 96,y
    inx
    inx
    iny
    iny
    cpy #160
    bne @c
    A8
    lda #$01
    sta pal_dirty
@x:
    rts
flick: .byte 0, 1, 0, 2, 0, 1, 3, 1, 0, 2, 2, 0, 1, 0, 3, 0

.import sine_table, title_tiles_end

; cattails and lily pads in front, the loon and its reflection, chimney
; smoke, a skein of geese and the fireflies
title_sprites:
    ; a loon calls now and then, from the pond down the hill
    lda t_ready
    beq @nc
    lda t_st
    ora t_att
    bne @nc
    A16
    dec t_call
    A8
    bne @nc
    ldx #1100
    stx t_call
    SFX SFX_LOON
@nc:
    ; the fire: 32 x 48, eight frames; behind the letters if they ever meet
    lda #$01
    sta spr_size
    lda #$32
    sta spr_attr
    lda frame
    lsr a
    lsr a
    TAXB                        ; (no two frames in a row the same)
    lda f:fire_seq,x
    jsr put_fire
    ; its sparks
    jsr put_sparks
    ; and somebody walks past the porch window
    jsr put_walker

    ; the stove's smoke: up out of the pipe, then off to the right on the evening air
    lda #$01                    ; (the sparks are little ones)
    sta spr_size
    lda #$20                    ; behind the logo, and behind the house
    sta spr_attr
    stz tmp2
@puff:
    lda frame
    lsr a
    sta tmp1
    lda frame+1                 ; (a puff lives 256 frames of every two)
    lsr a
    lda tmp1
    bcc @h
    ora #$80
@h:
    clc
    adc tmp2
    sta tmp1                    ; its age
    ldy #10
    cmp #18
    bcc @age
    ldy #12
    cmp #110
    bcc @age
    ldy #14
@age:
    sty spr_tile
    ldy #SMOKE_X
    sty spr_x
    lsr a                       ; along: 3/8 of its age
    lsr a
    sta tmp3
    lsr a
    clc
    adc tmp3
    A16
    and #$00FF
    clc
    adc spr_x
    sta spr_x
    A8
    lda tmp1                    ; up six pixels, and a slow swell after that
    cmp #24
    bcc @up
    lda #24
@up:
    lsr a
    lsr a
    sta tmp3
    lda tmp1
    asl a
    jsl sin8
    cmp #$80
    ror a
    cmp #$80
    ror a
    cmp #$80
    ror a
    cmp #$80
    ror a
    cmp #$80
    ror a
    cmp #$80
    ror a
    sec
    sbc tmp3
    clc
    adc #SMOKE_Y
    sta spr_y
    stz spr_y+1
    jsl oam_put
    lda tmp2
    clc
    adc #32
    sta tmp2
    bne @puff

    ; seven geese in a V, right to left, wings out of step
    A16
    lda frame
    and #$0001
    bne @ng
    dec t_geese
    lda t_geese
    cmp #$FFB0
    bne @ng
    lda #760
    sta t_geese
@ng:
    A8
    ldx #$0000
@goose:
    A16
    lda f:goose_at,x
    clc
    adc t_geese
    sta spr_x
    lda f:goose_at+2,x
    and #$00FF
    sta spr_y
    A8
    lda f:goose_at+3,x          ; its beat
    clc
    adc frame
    lsr a
    lsr a
    and #$07
    phx
    TAXB
    lda f:goose_wing,x
    sta spr_tile
    stz spr_tile+1
    lda #$20
    sta spr_attr
    jsl oam_put
    plx
    inx
    inx
    inx
    inx
    cpx #(7*4)
    bne @goose
    stz spr_size
    lda #$30
    sta spr_attr

    ; fireflies: drift on two sines, glow in and out
    ldx #$0000
@fly:
    phx
    lda f:fly_xy,x
    sta tmp1
    lda f:fly_xy+1,x
    sta tmp1+1
    txa
    asl a
    asl a
    asl a
    asl a
    asl a                       ; its own phase
    sta tmp2
    lda frame
    lsr a
    clc
    adc tmp2
    jsl sin8
    cmp #$80
    ror a
    cmp #$80
    ror a
    cmp #$80
    ror a
    clc
    adc tmp1
    sta spr_x
    stz spr_x+1
    lda frame
    clc
    adc tmp2
    jsl sin8
    cmp #$80
    ror a
    cmp #$80
    ror a
    cmp #$80
    ror a
    cmp #$80
    ror a
    clc
    adc tmp1+1
    sta spr_y
    stz spr_y+1
    ; 64 frames of glow in every 128
    lda frame
    clc
    adc tmp2
    and #$7F
    lsr a
    lsr a
    lsr a
    TAXB
    lda f:fly_glow,x
    beq @dark
    sta spr_tile
    stz spr_tile+1
    jsl oam_put
@dark:
    plx
    inx
    inx
    cpx #(fly_end - fly_xy)
    bne @fly
    rts

; A = frame 0-7: six 16 x 16 sprites from tile 64
put_fire:
    sta tmp1
    and #$03
    asl a
    asl a
    sta tmp0                    ; 4 tiles across a frame
    lda tmp1
    and #$04
    beq @top
    lda #96                     ; the second row of frames: six rows of tiles down
@top:
    clc
    adc tmp0
    A16
    and #$00FF
    clc
    adc #64
    sta tmp0
    A8
    ldx #$0000
@p:
    phx
    A16
    lda f:fire_at,x
    and #$00FF
    sta spr_x
    lda f:fire_at+1,x
    and #$00FF
    sta spr_y
    lda f:fire_at+2,x
    and #$00FF
    clc
    adc tmp0
    sta spr_tile
    lda spr_tile
    and #$0100                  ; (the ninth bit of a tile number lives in the attributes)
    xba
    A8
    ora #$32
    sta spr_attr
    jsl oam_put
    plx
    inx
    inx
    inx
    cpx #18
    bne @p
    rts
fire_at:
    .byte FIRE_X, FIRE_Y, 0,  FIRE_X+16, FIRE_Y, 2
    .byte FIRE_X, FIRE_Y+16, 32,  FIRE_X+16, FIRE_Y+16, 34
    .byte FIRE_X, FIRE_Y+32, 64,  FIRE_X+16, FIRE_Y+32, 66
fire_seq:
    .repeat 8
    .byte 0, 1, 2, 3, 4, 5, 6, 7
    .endrepeat

put_sparks:
    stz spr_size
    lda #$32
    sta spr_attr
    lda #35
    sta spr_tile
    stz spr_tile+1
    ldx #$0000
@s:
    phx
    lda frame                   ; its age, 0-127
    clc
    adc f:spark_at,x
    and #$7F
    cmp #84
    bcs @n                      ; (gone out)
    sta tmp1
    lsr a
    clc
    adc tmp1                    ; up 1 1/2 a frame.. halved
    lsr a
    eor #$FF
    inc a
    clc
    adc #(FIRE_Y + 26)
    sta spr_y
    stz spr_y+1
    lda tmp1
    asl a
    asl a
    clc
    adc f:spark_at,x
    jsl sin8
    cmp #$80
    ror a
    cmp #$80
    ror a
    cmp #$80
    ror a
    cmp #$80
    ror a
    clc
    adc f:spark_at+1,x
    sta spr_x
    stz spr_x+1
    jsl oam_put
@n:
    plx
    inx
    inx
    cpx #8
    bne @s
    rts
spark_at: .byte 0, FIRE_X+14,  37, FIRE_X+9,  71, FIRE_X+19,  102, FIRE_X+12

; past the kitchen window, a pixel every three frames; at the middle of it one of them stops to say cheers
WALK_WAIT = 700
WALK_STOP = (43 - 22) * 3
WALK_STAY = 100
put_walker:
    A16
    inc t_walk
    lda t_walk
    cmp #WALK_WAIT
    bcc @there
    stz t_walk
    A8
    lda t_who
    inc a
    and #$03
    sta t_who
    A16
    lda t_walk
@there:
    cmp #(WALK_STOP + WALK_STAY)
    bcs @after
    cmp #WALK_STOP
    bcc @move
    lda #WALK_STOP              ; standing there
    bra @move
@after:
    sec
    sbc #WALK_STAY
@move:
    ldx #$FFFF
@d:
    inx
    sec
    sbc #3
    bcs @d
    txa
    cmp #(68 - 22)
    bcs @none                   ; out of sight
    clc
    adc #22
    sta spr_x
    lda #112
    sta spr_y
    A8
    ; the window's own bar is in front of them
    lda #$01
    sta spr_size
    ldx spr_x
    phx
    ldx #51
    stx spr_x
    ldx #44
    stx spr_tile
    lda #$22
    sta spr_attr
    jsl oam_put
    plx
    stx spr_x
    lda t_who
    TAXB
    lda f:walk_tile,x
    sta spr_tile
    stz spr_tile+1
    ldx t_walk
    cpx #(WALK_STOP + 24)
    bcc @walk
    cpx #(WALK_STOP + WALK_STAY - 20)
    bcs @walk
    jsl oam_put                 ; cheers
    lda #42
    sta spr_tile
@walk:
    jsl oam_put
@none:
    A8
    rts
walk_tile: .byte 0, 40, 2, 0

FIRE_X  = 181
FIRE_Y  = 152
SMOKE_X = 165
SMOKE_Y = 42
goose_wing: .byte 4, 6, 8, 36, 38, 36, 8, 6     ; a wingbeat, tiles
goose_at:                       ; dx, then y and beat
    .word 0
    .byte 57, 0
    .word 15
    .byte 52, 11
    .word 17
    .byte 62, 21
    .word 31
    .byte 48, 6
    .word 33
    .byte 66, 27
    .word 47
    .byte 43, 17
    .word 50
    .byte 71, 2
fly_xy:
    .byte 10, 158, 92, 176, 140, 180, 226, 150, 160, 186, 184, 142, 240, 120, 30, 190, 214, 132, 132, 214
fly_end:
fly_glow: .byte 34, 34, 33, 33, 33, 33, 34, 34, 0, 0, 0, 0, 0, 0, 0, 0

str_press:   .byte " PRESS START ", 0
str_blank:   .byte "             ", 0
str_wipe:    .byte "                              ", 0
str_att_rec: .byte "THE CABIN WALL", 0
str_att_rec2: .byte "THINK YOU CAN BEAT 'EM?", 0
