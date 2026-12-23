; EVENT 5: PENNY VS BLACK FLIES
; You are Penny. LEFT/RIGHT run, B jump (hold = higher), A chomp (UP+A chomps
; up), X bark, DOWN sit. 60 seconds, two screens of yard, friends in chairs.
;
; Flies come in swarms, one after another (plan: tonight's order, drawn from the
; match's `night`, so it changes from match to match and is the same for everybody
; in one): when one is gone the next is sent, so the faster you clear them the more
; you meet. A fly pays FLY_PTS x the multiplier; every chomp that lands adds one to
; the multiplier (X6 at most) and restarts its clock (the bar by it). A chomp in the
; air pops her back up a little, so a good dog can stay up there. A clack on nothing
; costs 16 frames and scares the swarm up out of reach; two in a row with no fly near
; them lose the combo and most of the swarm's patience, so mashing earns next to
; nothing. Deer fly: 150, quick.
; Wasps are the one thing not to bite. Each is announced a second and a half before
; it shows (a sign at the edge it will come from, a horn), then has to settle in
; before it can sting: 20 off the first time, 50 after that, and no chomping for a bit.
; Five of those and she's carried to a lap (ev_fail 1).
; ZOOMIES: chomps fill the meter; full = 5 s of laps where whatever she touches
; is lunch, wasps too.
; The last ten seconds: the sun's down, the string of lights comes on, the wasps go
; home and the biggest fly in the county comes for the hot dogs. Five bites.
; Not on the card: the frisbee and the hot dog, bark freezes flies in mid-air, sit
; by a friend for a scratch, leave her be and she'll roll over.
.p816
.smart -
.include "globals.inc"
.include "screens.inc"

.import sine_table
.import trick_seen

CO_ROW  = 4                     ; callouts: the text row of the board
GY      = 200*64                ; the ground. Positions are 10.6, speeds 1/64 px a frame
XMIN    = 26*64
XMAX    = 486*64
RUN_MAX = 184
RUN_ACC = 13
RUN_FRI = 11
SKID    = 24
AIR_ACC = 11
JUMP_V  = 376
GRAV    = 17
GRAV_UP = 12                    ; B held on the way up
ZOOM_V  = 350
ZOOM_T  = 300
ZOOM_FULL = 192
LUNGE   = 210
MISS_T  = 18
NEAR     = 28                   ; px: a miss this close is no whiff
TIP_T    = 150                  ; frames between two words about it
WH_ZOOM  = 4                    ; what a bite of air costs: off the meter,
WH_DEER  = 128                  ; off a deer fly's stay,
WH_SWARM = 40                   ; off every swarm's
WH_AGAIN = 200                  ; and that much more from the second in a row
GAME_T  = 3600
FINALE  = 600                   ; frames left when the lights come on
NW      = 20                    ; swarms in tonight's plan
IDLE_MAX = 660                  ; 11 s
MAXSTING = 5
MAXMULT = 6                     ; X6 at most
DEER_PTS = 150
CLEAR_PTS = 12                  ; a fly
STING1  = 20                    ; the first one's a lesson
STING   = 50
WASP_IN = 45                    ; frames before a wasp that's come in can sting
WASP_W  = 90                    ; ...and how long before that the sign goes up
BITES   = 5                     ; it takes five to finish the big one

NF      = 24
NS      = 3
NP      = 20

P_NORM  = 0
P_CHOMP = 1
P_HURT  = 2
P_SIT   = 3
P_ANTIC = 4
P_END   = 5

vo .set 0
.macro RAM name, size
name = ev_ram + vo
vo .set vo + size
.endmacro

RAM p_x, 2
RAM p_y, 2
RAM p_vx, 2
RAM p_vy, 2
RAM p_dir, 2                    ; 0 right, 1 left
RAM p_air, 2
RAM p_coy, 2
RAM p_jbuf, 2
RAM p_abuf, 2
RAM p_st, 2
RAM p_ct, 2                     ; chomp clock
RAM p_up, 2                     ; this chomp goes up
RAM p_hit, 2                    ; frames since it landed (0 = hasn't)
RAM p_swell, 2
RAM p_anim, 2
RAM p_wag, 2
RAM p_land, 2
RAM p_idle, 2
RAM p_sit, 2
RAM p_skid, 2
RAM p_barkt, 2
RAM p_bhold, 2                  ; 0 B is up, 1 down, 2 let go by a pause in mid-jump: as good as held
RAM n_chomp, 2                  ; chomps tried, jumps, bites in the air: what's been learnt
RAM n_jump, 2
RAM n_air, 2
RAM p_carry, 2                  ; frames left with something in her mouth
RAM p_item, 2                   ; ...its tile
RAM p_chew, 2
RAM z_t, 2
RAM z_m, 2                      ; the meter
RAM z_n, 2                      ; ...and how many times it's been filled
RAM z_spin, 2
RAM hitstop, 2
RAM shake, 2
RAM cam, 2
RAM t_left, 2
RAM t_run, 2
RAM combo, 2                    ; the multiplier, 0-8
RAM combo_t, 2
RAM combo_w, 2                  ; the window it started from
RAM chain, 2
RAM best, 2
RAM n_fly, 2
RAM n_sting, 2
RAM n_deer, 2
RAM n_clear, 2
RAM base, 2
RAM styl, 10
RAM pen, 2
RAM e_kind, 2
RAM e_t, 2
RAM done, 2
RAM co_ptr, 2
RAM co_pal, 2
RAM co_t, 2
RAM co_new, 2                   ; frames until it's drawn
RAM co_pri, 2
RAM h_time, 2
RAM h_pts, 2
RAM h_mult, 2
RAM h_bar, 2
RAM h_zoom, 2
RAM sw_next, 2                  ; script index
RAM sw_wait, 2
RAM deer_n, 2
RAM bee_t, 2
RAM w_warn, 2                   ; frames until the wasp we've been warned of
RAM w_side, 2                   ; ...and which edge: 0 left, 1 right
RAM w_bits, 2
RAM b_st, 2                     ; the big one: 0 not yet, 1 about, 2 done for
RAM b_x, 2                      ; px * 16
RAM b_y, 2
RAM b_vx, 2
RAM b_vy, 2
RAM b_t, 2
RAM b_n, 2                      ; bites taken
RAM b_inv, 2
RAM b_side, 2
RAM eve, 2                      ; how far the evening's got
RAM eve_c, 2
RAM eve_h, 2
RAM t_deer, 10
RAM t_fris, 4
RAM w_kn, NW                    ; the plan: kind | flies << 4, x, y
RAM w_x, 2*NW
RAM w_y, NW
RAM zp, 4
RAM tp, 4
RAM fris_st, 2                  ; 0 waiting, 1 wind-up, 2 flying
RAM fris_x, 2
RAM fris_y, 2
RAM fris_t, 2
RAM dogs, 2                     ; 1: the hot dog is still on the table
RAM rolled, 2
RAM scratched, 2
RAM barked, 2
RAM d_body, 2
RAM d_head, 2
RAM d_flip, 2
RAM whiffs, 2                   ; bites of air in a row
RAM tip_t, 2                    ; frames until she's told again why she missed
RAM sq, 4                       ; two sounds waiting for a quiet frame (id + 1)
RAM d_pass, 2                   ; which bits draw_bits is drawing
RAM u_body, 2
RAM u_head, 2
RAM q_x, 2
RAM q_y, 2
RAM q_t, 2
RAM bx_x, 2
RAM bx_y, 2
RAM bx_w, 2
RAM bx_h, 2
RAM got, 2
RAM gotd, 2
RAM gotb, 2                     ; a bite out of the big one
RAM bval, 2                     ; ...and what it paid
RAM n_wasp, 2
RAM pval, 2
RAM hj_x, 2
RAM hj_y, 2
RAM g_x, 8                      ; where she was: afterimages
RAM g_y, 8
RAM fr_cheer, 6
RAM fr_pose, 6
RAM fr_t, 6
RAM fr_up, 6                    ; the pose whose tiles are up
RAM s_type, 2*NS
RAM s_x, 2*NS
RAM s_y, 2*NS
RAM s_oy, 2*NS                  ; px * 16: flying in, scared up, leaving
RAM s_t, 2*NS
RAM s_spd, 2*NS
RAM s_n, 2*NS
RAM s_alive, 2*NS
RAM s_life, 2*NS
RAM s_stun, 2*NS
RAM f_type, 2*NF                ; 1 black fly, 2 deer fly, 3 bee, 4 a bee going home
RAM f_sw, 2*NF
RAM f_ph, 2*NF
RAM f_x, 2*NF
RAM f_y, 2*NF
RAM f_vx, 2*NF
RAM f_vy, 2*NF
RAM f_t, 2*NF
RAM a_type, 2*NP
RAM a_x, 2*NP
RAM a_y, 2*NP
RAM a_vx, 2*NP
RAM a_vy, 2*NP
RAM a_t, 2*NP
RAM h_who, 2                    ; whoever's up: where their heads start in fr_heads
RAM hd_n, 2                     ; the head in VRAM: its blocks, twice over, and where each goes
RAM hd_xy, 14
RAM hd_y, 2
RAM hd_rest, 2
RAM fire_k, 2                   ; the fire: which frame's up, since when, and where on screen
RAM fire_at, 2
RAM fire_sx, 2
RAM fr_pal, 64                  ; the friends' colours by day
RAM q_hi, 512
RAM hd_a, 64
RAM hd_b, 64
RAM hd_sel, 2
RAM EV_SEED, 2
.assert vo <= EV_RAM_SIZE, error, "ev_ram"

E_TYPE = f_type
NUM_ENT = NF

; particles
A_DUST  = 1
A_WING  = 2
A_HEART = 3
A_SPARK = 4
A_CONF  = 5
A_ZZ    = 6
A_NOTE  = 7
A_DROP  = 8
A_CLACK = 9
A_NUM   = 10
A_WORD  = 11
A_BANG  = 12
A_RED   = 13                    ; what a sting took

OP0 = $2000                     ; OBJ palette n, priority 2
OP1 = $2200
OPW = $2C00                     ; warm light, see-through; $0200 more is cool
OPS = $2A00                     ; palette 5, shadows: likewise
TOP1 = $3200                    ; over the grass up front

; The backdrop, the friends and every small sprite are packed (tools/art_badm.py lz)
; and unpacked into work RAM nobody uses during an event: the backdrop and the small
; ones to $7F:4000 on their way to VRAM, the friends to $7E:3000, where the DMAs find them.
BG_WRAM = $7F4000
FR_WRAM = $7E3000
.segment "GFX_PENNY"
penny_tiles:   .incbin "penny_tiles.lz"
penny_friends: .incbin "penny_friends.lz"
.segment "GFX2_PENNY"
penny_frames:  .incbin "penny_frames.bin"
penny_tails:   .incbin "penny_tails.bin"
penny_eve:     .incbin "penny_eve.bin"
penny_spr_pal: .incbin "penny_spr_pal.bin"
.segment "HEAD0_PENNY"
penny_heads0:  .incbin "penny_heads0.bin"
.segment "HEAD1_PENNY"
penny_heads1:  .incbin "penny_heads1.bin"
.segment "GFX3_PENNY"
penny_fire:    .incbin "penny_fire.bin"
penny_maps:    .incbin "penny_maps.lz"

.macro UNPACK src, dbank, daddr
    .local next, copy, done
    phb
    A16
    ldx #.loword(src)
    ldy #(daddr)
next:
    lda f:src & $FF0000,x
    and #$00FF
    beq done
    inx
    cmp #$0080
    bcs copy
    dec a
    mvn src, dbank << 16           ; so many bytes as they come
    bra next
copy:
    and #$007F
    adc #1                      ; (carry's set) n + 3 bytes, less one for mvn
    sta tmp0
    lda f:src & $FF0000,x        ; from this far back in what's been written
    inx
    inx
    stx tmp1
    sta tmp2
    tya
    sec
    sbc tmp2
    tax
    lda tmp0
    mvn dbank << 16, dbank << 16
    ldx tmp1
    bra next
done:
    A8
    plb
.endmacro
; VRAM from work RAM
.macro WLOAD vaddr, addr, bytes
    ldx #.loword(addr)
    stx ptr0
    lda #^(addr)
    sta ptr0+2
    ldx #(bytes)
    stx tmp0
    ldx #(vaddr)
    jsl vram_load
.endmacro

.segment "EV_PENNY"
penny_fx:      .incbin "penny_fx.lz"
.include "penny_art.inc"

; ---- 16-bit helpers (A16 in, A16 out) ----
.macro SFXW id
    A8
    lda #(id)
    jsl sfx_play
    A16
.endmacro

; ... or on the next frame that isn't as busy as this one
.macro SFXQ id
    lda #((id) + 1)
    jsr later
.endmacro

; callouts: white tells you something, gold pays, orange hurt.
; text, palette, frames, priority (a lower one never replaces a higher)
.macro SAY label, pal, dur, pri
    ldx #.loword(label)
    ldy #(dur)
    lda #(($20 | ((pal) << 2)) | ((pri) << 8))
    jsr say
.endmacro

; A = the signed byte at addr
.macro SB addr
    lda addr
    and #$00FF
    eor #$0080
    sec
    sbc #$0080
.endmacro

.macro ASR
    cmp #$8000
    ror a
.endmacro

.a8
.i16
; ------------------------------------------------------------------
ev_penny:
    ENTER_BANK
    jsr load_scene
    jsr start_state
    ldx #3                      ; (a friend's face a frame)
@faces:
    phx
    jsr draw_all
    jsl wait_frame
    plx
    dex
    bne @faces
    jsl event_card
    jsr hud_static
    jsr hud
    jsl event_countdown
    lda #SONG_PENNY
    jsl music_play
@loop:
    jsl wait_frame
    lda ev_giveup
    beq @play
    lda p_st
    cmp #P_END
    beq @play                   ; it's already over: that's the result
    ldx #3
    stx e_kind
    bra @end
@play:
    jsr update
    jsr draw_all
    jsr hud
    lda done
    beq @loop
@end:
    jsl music_stop
        A16
    lda cam                     ; (and the far shore stays where it was)
    lsr a
    sta bg2x
    A8
    jsr tally
    jsl score_card              ; (it hides the HUD and the sprites itself)
    jsl hdma_off
    plb
    rtl

.include "evcommon.inc"

; ------------------------------------------------------------------
load_scene:
    jsl ppu_off
    jsl set_mode1_defaults
    jsl load_text_gfx
    ; the far shore counts its tiles from $3000: the last 256 of the yard's, and 64 more that lie where its
    ; map's second half would be (it's 256 wide, and comes round by itself). See build_bg in art_penny.py
    lda #$30
    sta BG12NBA
    lda #(VRAM_BG2MAP >> 8)
    sta BG2SC
    UNPACK penny_tiles, $7F, $4000
    WLOAD VRAM_BGTILES, BG_WRAM, $8000
    WLOAD (VRAM_BG2MAP + $400), (BG_WRAM + $8000), (BGT_SIZE - $8000)
    UNPACK penny_maps, $7F, $4000
    WLOAD VRAM_BG1MAP, BG_WRAM, 1792
    WLOAD (VRAM_BG1MAP + $400), (BG_WRAM + 1792), 1792
    WLOAD VRAM_BG2MAP, (BG_WRAM + 3584), 1088
    WLOAD (VRAM_BG2MAP + 25*32), (BG_WRAM + 4672), 256           ; (and row 28: the screen shows a line of it)
    VLOAD (VRAM_OBJTILES + 40*16), penny_tails, 256
    VLOAD (VRAM_OBJTILES + 56*16), (penny_tails + 256), 256
    UNPACK penny_fx, $7F, $4000
    WLOAD (VRAM_OBJTILES + 64*16), BG_WRAM, 3072
    WLOAD (VRAM_OBJTILES + 320*16), (BG_WRAM + 3072), 6144       ; the bugs
LEG_AT = BG_WRAM + 3072 + 6144
    WLOAD (VRAM_OBJTILES + 256*16), LEG_AT, 1024                 ; the rows the friends' legs live on
    WLOAD (VRAM_OBJTILES + 174*16), (LEG_AT + 1024), 64
    WLOAD (VRAM_OBJTILES + 190*16), (LEG_AT + 1088), 64
    WLOAD (VRAM_OBJTILES + 206*16), (LEG_AT + 1152), 64
    WLOAD (VRAM_OBJTILES + 222*16), (LEG_AT + 1216), 64
    WLOAD (VRAM_OBJTILES + 288*16), (LEG_AT + 1408), 448         ; her shadows, her wake
    WLOAD (VRAM_OBJTILES + 304*16), (LEG_AT + 1856), 448
    UNPACK penny_friends, $7E, $3000
    PLOAD 32, penny_eve, 96
    PLOAD 128, penny_spr_pal, 128
    lda cur_player              ; whoever's up has the good chair, in their colours
    ldy #2
    jsl player_palette          ; (their jersey, 5-7: the rest of that palette is everybody's)
    lda cur_player              ; ...and their own head, in palette 3
    ldy #3
    jsl head_palette
    A16
    ldx #0
@pl:
    cpx #2*5
    bcc @own
    cpx #2*8
    bcc @jer
@own:
    lda f:penny_spr_pal+2*2*16,x
    sta pal_buf+256+2*2*16,x
@jer:
    inx
    inx
    cpx #2*16
    bne @pl
    lda pal_buf+256+2*(3*16+3)  ; the same skin all over
    sta pal_buf+256+2*(2*16+2)
    lda pal_buf+256+2*(3*16+4)
    sta pal_buf+256+2*(2*16+3)
    lda f:penny_spr_pal+2*(2*16+1)
    sta pal_buf+256+2*(3*16+1)  ; and the same plum for ink
    A8
    lda #$17
    sta tm_sh
    stz txt_bg
    lda #$03                    ; ghosts: sprites in palettes 4-7 are averaged
    sta ts_sh                   ; with the yard behind them
    lda #$02
    sta cgwsel_sh
    lda #$50
    sta cgadsub_sh
    ; HDMA 6: BG2 across, in bands (see breeze)
    lda #$02
    sta $4360
    lda #<BG2HOFS
    sta $4361
    ldx #.loword(hd_a)
    stx $4362
    stz $4364
    lda #$40
    sta hdma_sh
    rts

start_state:
    jsr ev_clear
    jsr plan
    A16
    ldx #62
@fp:
    lda pal_buf+256+64,x
    sta fr_pal,x
    dex
    dex
    bpl @fp
    A8
    lda cur_player
    jsl player_who
    A16
    and #$00FF
    sta tmp0
    asl a
    asl a
    asl a
    asl a
    sec
    sbc tmp0
    sta h_who                   ; * 5 poses, 3 bytes each
    lda #110*64
    sta p_x
    lda #GY
    sta p_y
    lda #GAME_T
    sta t_left
    lda #$FFFF
    sta u_body
    sta u_head
    sta h_time
    sta h_pts
    sta h_mult
    sta h_bar
    sta h_zoom
    lda #1
    sta dogs
    lda #20
    sta sw_wait
    lda #40
    sta fr_t
    lda #120
    sta fr_t+2
    lda #200
    sta fr_t+4
    jsr pose                    ; so the card has a dog behind it
    A8
    rts

; ------------------------------------------------------------------
; tonight's order of things, all of it drawn before the first frame from the match's
; own number: the same yard for everybody in the match, another one next time. How many
; flies there are and how fast they go doesn't change, only which, where and when.
.a8
plan:
    A16
    lda f:night
    eor #$2B1D
    bne @s
    inc a
@s: sta EV_SEED
    A8
    ldy #0                      ; Y = the swarm
@four:                          ; four at a time: every kind once, every spot once
    ldx #3
@i: txa
    sta zp,x
    sta tp,x
    dex
    bpl @i
    ldx #3
@sh:
    txa
    inc a
    jsr rnd
    sta tmp0                    ; (rnd keeps X and Y)
    stz tmp0+1
    phy
    ldy tmp0
    lda zp,x
    pha
    lda zp,y
    sta zp,x
    pla
    sta zp,y
    ply
    txa
    inc a
    jsr rnd
    sta tmp0
    phy
    ldy tmp0
    lda tp,x
    pha
    lda tp,y
    sta tp,x
    pla
    sta tp,y
    ply
    dex
    bne @sh
    cpy #0
    beq @first
    lda zp                      ; never the same spot twice running
    cmp tmp7
    bne @put
    pha
    lda zp+1
    sta zp
    pla
    sta zp+1
    bra @put
@first:                         ; the first four are for learning: low, close, then stranger
    lda tp
    and #$01
    sta tp+1                    ; (a cloud or a figure of eight)
    stz tp
    lda tp+2
    and #$01
    inc a
    sta tp+2
    lda #1
    sta zp
    lda zp+1
    and #$01
    inc a
    inc a
    sta zp+1
    lda #0
    sta zp+2
    lda #2
    sta zp+3
@put:
    ldx #0
@p: lda zp,x
    sta tmp7                    ; (remembered: the next four mustn't start there)
    phx
    lda tp,x
    sta tmp1
    stz tmp1+1
    ; kind and how many
    lda flies_n,y
    ora tmp1
    inc a
    sta w_kn,y
    ; how high
    lda #11
    jsr rnd
    sec
    sbc #5
    sta tmp2
    lda tmp1
    TAXB
    lda kind_y,x
    clc
    adc tmp2
    sta w_y,y
    cpy #0
    bne @hi
    lda #162                    ; the first is no higher than a dog's nose
    sta w_y,y
@hi:
    ; where
    lda #41
    jsr rnd
    sta tmp2
    stz tmp2+1
    lda tmp7
    asl a
    TAXB
    A16
    lda spot_x,x
    clc
    adc tmp2
    ldx tmp1                    ; (a string swings wide: nearer the middle)
    cpx #2
    bne @w
    clc
    adc #256
    lsr a
@w: pha
    tya
    asl a
    tax
    pla
    sta w_x,x
    A8
    plx
    iny
    inx
    cpx #4
    bne @p
    cpy #NW
    jcc @four
    ; deer flies a couple of seconds either way, the frisbee too
    ldx #0
@d: lda #241
    jsr rnd
    A16
    and #$00FF
    clc
    adc deer_at,x
    sta t_deer,x
    A8
    inx
    inx
    cpx #14
    bne @d
    jsr ev_rand
    sta w_bits
    rts

; A = n -> A = 0..n-1. Keeps X and Y
rnd:
    phx
    phy
    jsr ev_range
    ply
    plx
    rts

flies_n: .byte 3<<4, 4<<4, 4<<4, 5<<4,  5<<4, 5<<4, 5<<4, 6<<4,  6<<4, 6<<4, 6<<4, 6<<4
         .byte 6<<4, 7<<4, 6<<4, 7<<4,  6<<4, 7<<4, 6<<4, 7<<4
kind_y:  .byte 140, 126, 84, 124         ; cloud, eight, string, wheel
spot_x:  .word 92, 196, 306, 414         ; (and 0-40 more)
; the clock less 2 s (0-4 s is added): four deer flies, then nothing, then two frisbees
deer_at: .word GAME_T-14*60, GAME_T-28*60, GAME_T-39*60, GAME_T-47*60, 0
fris_at: .word GAME_T-23*60, GAME_T-43*60
.assert t_fris = t_deer + 10, error, "plan"

; ------------------------------------------------------------------
; one frame of play
update:
    A16
    inc t_run
    lda hitstop
    beq @go
    dec hitstop
    jsr shake_tick
    jsr sounds
    A8
    rts
    .a16
@go:
    jsr shake_tick
    jsr sounds
    lda p_st
    cmp #P_END
    beq @ended
    dec t_left
    bne @live
    stz e_kind
    jsr begin_end
    bra @ended
@live:
    jsr timers
    jsr penny_update
    jsr director
    jsr big_one
    jsr swarms
    jsr flies
    jsr chomp_test
    jsr frisbee
    jsr evening
    jsr coaching
    bra @common
@ended:
    jsr end_update
    jsr big_one
    jsr swarms
    jsr flies
@common:
    jsr friends
    jsr bits
    jsr pose
    jsr camera
    A8
    rts
.a16

; the light goes: eight seconds of afternoon, then a step every two and a half until
; the sun's on the water; the last step is the string of lights, ten seconds from the end
evening:
    lda eve_h                   ; the friends' half of the last step
    jne dusk2
    lda hitstop                 ; (not on the frame of a bite: both together are too much)
    jne eve_x
    lda eve
    cmp #NSTAGE-1
    jcs eve_x
    lda t_left
    cmp #FINALE-2
    lda #NSTAGE-1
    bcc @set
    lda eve_c
    inc a
    sta eve_c
    cmp #480
    bcc eve_x
    lda #(480 - 150)
    sta eve_c
    lda eve
    cmp #NSTAGE-2
    bcs eve_x
    inc a
@set:
    sta eve
; the yard's colours for `eve`, and the friends' with a little less day in them
dusk:
    lda eve
    asl a
    adc eve
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a                       ; 192 a step
    clc
    adc #190
    tax
    ldy #190
@l: lda f:penny_eve,x
    sta pal_buf+64,y
    dex
    dex
    dey
    dey
    bpl @l
    inc eve_h
    bra lit
dusk2:
    stz eve_h
    ldx #62
@f: lda fr_pal,x
    and #$03E0                  ; green
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    jsr dim
    asl a
    asl a
    asl a
    asl a
    asl a
    sta tmp0
    lda fr_pal,x
    xba                         ; blue
    lsr a
    lsr a
    and #$001F
    jsr dim
    xba
    asl a
    asl a
    ora tmp0
    sta tmp0
    lda fr_pal,x
    and #$001F
    ora tmp0
    sta pal_buf+256+64,x
    dex
    dex
    bpl @f
lit:
    A8
    lda #1
    sta pal_dirty
    A16
eve_x:
    rts
; A = 0-31 -> less eve/64 of it
dim:
    sta tmp1
    A8
    sta WRMPYA
    lda eve
    sta WRMPYB
    A16
    nop
    nop
    nop
    lda RDMPYL
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    eor #$FFFF
    sec
    adc tmp1
    rts

; the score as it stands, nothing owed
total:
    lda base
    clc
    adc styl
    adc styl+2
    adc styl+4
    adc styl+6
    adc styl+8
    sec
    sbc pen
    bcs @x
    lda #0
@x: rts

; X = text, Y = frames, A = attr | priority << 8
say:
    sta tmp0
    lda co_t
    beq @go
    lda tmp0
    xba
    and #$00FF
    cmp co_pri
    bcc @x
@go:
    stx co_ptr
    sty co_t
    lda tmp0
    and #$00FF
    sta co_pal
    lda tmp0
    xba
    and #$00FF
    sta co_pri
    lda #2
    sta co_new
@x: rts

later:
    ldx sq
    beq @0
    sta sq+2
    rts
@0: sta sq
    rts
sounds:
    lda sq
    beq @x
    dec a
    A8
    jsl sfx_play
    A16
    lda sq+2
    sta sq
    stz sq+2
@x: rts

shake_tick:
    lda shake
    beq @x
    dec shake
@x: rts

; the clocks that run whatever she's doing
timers:
    lda tip_t
    beq @tp
    dec tip_t
@tp:
    lda p_swell
    beq @a
    dec p_swell
@a: lda p_barkt
    beq @b
    dec p_barkt
@b: lda p_carry
    beq @c
    dec p_carry
    bne @c
    lda #40
    sta p_chew                  ; gulp
@c: lda p_chew
    beq @d
    dec p_chew
@d: lda p_jbuf
    beq @e
    dec p_jbuf
@e: lda p_abuf
    beq @f
    dec p_abuf
@f: lda p_land
    beq @g
    dec p_land
@g: ; the combo's clock (not during zoomies)
    lda z_t
    bne @x
    lda combo_t
    beq @x
    dec combo_t
    bne @x
    stz combo
    stz chain
@x: rts

; ------------------------------------------------------------------
penny_update:
    lda pad_new
    bit #PAD_B
    beq @nb
    lda #7
    sta p_jbuf
@nb:
    lda pad_new
    bit #PAD_A
    beq @na
    lda #7
    sta p_abuf
@na:
    lda pad
    beq @still
    stz p_idle
    lda p_st
    cmp #P_ANTIC
    bne @moved
    stz p_st
    bra @moved
@still:
    lda z_t
    bne @moved
    inc p_idle
    lda p_idle
    cmp #IDLE_MAX
    bcc @moved
    lda #4
    sta e_kind
    jmp begin_end
@moved:
    lda z_t
    beq @nz
    jmp zoom_update
@nz:
    lda p_st
    asl a
    tax
    jmp (.loword(st_tab),x)
st_tab: .addr st_norm, st_chomp, st_hurt, st_sit, st_antic

st_norm:
    lda pad_new                 ; bark!
    bit #PAD_X
    beq @nx
    lda p_barkt
    cmp #60
    bcs @nx
    jsr bark
@nx:
    lda p_abuf
    beq @nc
    lda p_swell
    beq @chomp
    ; too puffy to chomp
    stz p_abuf
    SFXW SFX_GROAN
    bra @nc
@chomp:
    jsr start_chomp
    jmp st_chomp
@nc:
    lda p_air
    bne @run
    lda pad
    bit #PAD_DOWN
    beq @idle
    lda #P_SIT
    sta p_st
    stz p_sit
    bra @run
@idle:
    lda p_idle
    cmp #150
    bcc @run
    lda #P_ANTIC
    sta p_st
@run:
    jsr steer
    jsr try_jump
    jmp physics

; LEFT/RIGHT: momentum, a skid when she changes her mind
steer:
    stz p_skid
    lda p_air
    jne @air
    lda pad
    bit #PAD_RIGHT
    bne @r
    bit #PAD_LEFT
    bne @l
    ; nothing held: coast to a stop
    lda p_vx
    beq @x
    bmi @cn
    sec
    sbc #RUN_FRI
    bpl @set
    lda #0
    bra @set
@cn:
    clc
    adc #RUN_FRI
    bmi @set
    lda #0
@set:
    sta p_vx
@x: rts
@r:
    stz p_dir
    lda p_vx
    bmi @skr
    clc
    adc #RUN_ACC
    cmp #RUN_MAX
    bcc @set
    lda #RUN_MAX
    bra @set
@skr:
    cmp #.loword(-60)
    bcs @sk1
    inc p_skid
    pha
    jsr skid_dust
    pla
@sk1:
    clc
    adc #SKID
    bra @set
@l:
    lda #1
    sta p_dir
    lda p_vx
    beq @la
    bpl @skl
@la:
    sec
    sbc #RUN_ACC
    cmp #.loword(-RUN_MAX)
    bcs @set
    lda #.loword(-RUN_MAX)
    bra @set
@skl:
    cmp #60
    bcc @sk2
    inc p_skid
    pha
    jsr skid_dust
    pla
@sk2:
    sec
    sbc #SKID
    bra @set
@air:
    lda pad
    bit #PAD_RIGHT
    bne @ar
    bit #PAD_LEFT
    beq @x2
    lda p_st
    bne @al
    lda #1
    sta p_dir
@al:
    lda p_vx
    sec
    sbc #AIR_ACC
    bpl @set2
    cmp #.loword(-RUN_MAX)
    bcs @set2
    lda #.loword(-RUN_MAX)
@set2:
    sta p_vx
@x2: rts
@ar:
    lda p_st
    bne @ar2
    stz p_dir
@ar2:
    lda p_vx
    clc
    adc #AIR_ACC
    bmi @set2
    cmp #RUN_MAX
    bcc @set2
    lda #RUN_MAX
    bra @set2

skid_dust:
    lda t_run
    and #$0003
    bne @x
    jsr dust
    lda t_run
    and #$0007
    bne @x
    SFXW SFX_STEP
@x: rts

try_jump:
    lda p_jbuf
    beq @x
    lda p_air
    beq @go
    lda p_coy
    beq @x
@go:
    stz p_jbuf
    stz p_coy
    lda #1
    sta p_air
    lda #.loword(-JUMP_V)
    sta p_vy
    inc n_jump
    lda #1
    sta p_bhold
    lda p_st
    cmp #P_SIT
    bcc @k
    stz p_st
@k:
    SFXW SFX_JUMP
    jsr dust
    jsr dust
@x: rts

; move, fall, land, walls
physics:
    lda p_coy
    beq @nc
    dec p_coy
@nc:
    lda p_x
    clc
    adc p_vx
    cmp #XMIN
    bcs @lo
    stz p_vx
    lda #XMIN
@lo:
    cmp #XMAX
    bcc @hi
    stz p_vx
    lda #XMAX
@hi:
    sta p_x
    lda p_air
    beq @x
    ; gravity: lighter while B is held on the way up
    lda p_vy
    bpl @full
    tax
    lda p_bhold                 ; (a pause makes her player let go of B: that's no reason
    cmp #1                      ; to cut the jump short)
    bne @b0
    lda f:resumed
    and #$00FF
    beq @b0
    lda #2
    sta p_bhold
@b0:
    lda pad
    bit #PAD_B
    beq @b1
    lda p_bhold
    bne @b2
    inc p_bhold
    bra @b2
@b1:
    lda p_bhold
    cmp #2
    beq @b2
    stz p_bhold
    bra @cut
@b2:
    txa
    clc
    adc #GRAV_UP
    bra @v
@cut:
    txa
    clc
    adc #(GRAV + 12)
    bra @v
@full:
    clc
    adc #GRAV
    cmp #400
    bcc @v
    lda #400
@v:
    sta p_vy
    clc
    adc p_y
    cmp #GY
    bcs @land
    sta p_y
@x: rts
@land:
    lda #GY
    sta p_y
    stz p_vy
    stz p_air
    lda #6
    sta p_land
    SFXW SFX_STEP
    jsr dust
    jmp dust

; ------------------------------------------------------------------
; the chomp: 7 frames of open jaws going forward (or up), then CLACK
start_chomp:
    stz p_abuf
    inc n_chomp
    lda #P_CHOMP
    sta p_st
    lda #1
    sta p_ct
    stz p_hit
    stz p_up
    stz p_carry
    lda pad
    bit #PAD_UP
    beq @fwd
    inc p_up
    lda p_air
    bne @w
    lda #.loword(-150)          ; up on her toes
    sta p_vy
    inc p_air
    bra @w
@fwd:
    lda p_dir
    bne @l
    lda p_vx
    cmp #LUNGE
    bpl @w
    lda #LUNGE
    bra @s
@l:
    lda p_vx
    cmp #.loword(-LUNGE)
    bmi @w
    lda #.loword(-LUNGE)
@s: sta p_vx
@w:
    lda p_air
    beq @x
    lda p_vy                    ; hang there a moment
    bmi @x
    lsr a
    lsr a
    sta p_vy
@x:
    SFXW SFX_WHOOSH
    rts

st_chomp:
    inc p_ct
    lda p_hit
    beq @open
    inc p_hit
    cmp #5
    bcc @move
    ldx p_abuf                  ; it landed: straight into the next one
    beq @nq
    jsr start_chomp
    bra @move
@nq:
    cmp #12
    bcc @move
    bra @over
@open:
    lda p_ct
    cmp #9
    bne @nclack
    ; the jaws meet on nothing
    SFXW SFX_TICK
    jsr near_miss               ; (just wide of a fly is honest work)
    bcs @wide
    jsr tip
    bra @hon
@wide:
    inc whiffs
@hon:
    jsr scare
    ldx whiffs                  ; and it costs a third of a second of combo,
    lda combo_t                 ; or all of it when it's the second in a row
    cpx #2
    bcs @cz
    sec
    sbc #20
    beq @cz
    bcs @cs
@cz:
    lda combo_t
    beq @cs
    lda #1
@cs:
    sta combo_t
    bra @move
@nclack:
    cmp #(9 + MISS_T)
    bcc @move
@over:
    stz p_st
@move:
    ; the lunge runs out of steam; hold a direction and she keeps running
    lda p_air
    bne @air
    lda p_ct
    cmp #8
    bcc @p
    jsr steer_soft
    bra @p
@air:
    jsr steer
@p:
    jsr try_jump
    jmp physics

steer_soft:
    lda p_hit
    beq @brake
    jmp steer
@brake:                         ; a miss: she digs in for a moment
    lda p_vx
    beq @x
    bmi @n
    sec
    sbc #16
    bpl @s
    lda #0
    bra @s
@n: clc
    adc #16
    bmi @s
    lda #0
@s: sta p_vx
@x: rts

; carry clear: a fly (not a bee) was within a whisker of her teeth
near_miss:
    jsr jaws
    ldx #0
@l:
    lda f_type,x
    beq @n
    cmp #3
    bcs @n
    lda f_x,x
    sec
    sbc bx_x
    clc
    adc #NEAR
    cmp #2*NEAR
    bcs @n
    lda f_y,x
    sec
    sbc bx_y
    clc
    adc #NEAR
    cmp #2*NEAR
    bcc @x
@n: inx
    inx
    cpx #2*NF
    bne @l
    sec
@x: rts

; it was just wide: say which way the nearest one was. bx_x / bx_y = the middle of the bite
tip:
    lda tip_t
    jne @x
    lda co_t
    beq @go
    lda co_pri
    jne @x                      ; (something better's up)
@go:
    lda #2*NEAR                 ; (near_miss has just found one within NEAR)
    sta tmp0
    stx tmp1
    ldx #0
@l:
    lda f_type,x
    beq @n
    cmp #3
    bcs @n
    lda f_x,x
    sec
    sbc bx_x
    bpl @px
    eor #$FFFF
    inc a
@px:
    cmp tmp0
    bcs @n
    sta tmp2
    lda f_y,x
    sec
    sbc bx_y
    bpl @py
    eor #$FFFF
    inc a
@py:
    clc
    adc tmp2
    cmp tmp0
    bcs @n
    sta tmp0
    stx tmp1
@n:
    inx
    inx
    cpx #2*NF
    bne @l
    ldx tmp1
    lda f_y,x
    sec
    sbc bx_y
    bmi @above
    cmp bx_h
    bcc @level
    ldy #.loword(str_tlow)
    bra @say
@above:
    eor #$FFFF
    inc a
    cmp bx_h
    bcc @level
    ldy #.loword(str_thigh)
    lda p_up
    beq @say
    ldy #.loword(str_tjump)
    bra @say
@level:
    lda f_x,x
    sec
    sbc bx_x
    ldy p_dir
    beq @r
    eor #$FFFF
    inc a
@r:
    ldy #.loword(str_tearly)    ; still in front of her: she could have waited
    asl a
    bcc @say
    ldy #.loword(str_tlate)
@say:
    lda #TIP_T
    sta tip_t
    tyx
    ldy #56
    lda #($20 | (TP_WHITE << 2) | $0100)
    jmp say
@x: rts

; a clack in the air: swarms close by bob up out of reach
scare:
    lda z_m                     ; nothing charges on thin air
    sec
    sbc #WH_ZOOM
    bcs @z
    lda #0
@z: sta z_m
    ldx #2*(NF-1)               ; a deer fly won't hang about to be snapped at
@d: lda f_type,x
    cmp #2
    bne @dn
    lda f_t,x
    adc #WH_DEER-1
    sta f_t,x
@dn:
    dex
    dex
    bpl @d
    ldx #0
@l:
    lda s_type,x
    beq @n
    lda s_life,x                ; and a swarm has only so much patience
    sec
    sbc #WH_SWARM
    bcc @p0
    ldy whiffs
    cpy #2
    bcc @p
    sbc #WH_AGAIN
    bcs @p
@p0:
    lda #0
@p: sta s_life,x
    lda s_x,x
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a
    sec
    sbc p_x
    bpl @a
    eor #$FFFF
    inc a
@a: cmp #90*64
    bcs @n
    lda s_oy,x
    sec
    sbc #30*16
    cmp #.loword(-90*16)
    bcs @s
    lda #.loword(-90*16)
@s: sta s_oy,x
@n: inx
    inx
    cpx #2*NS
    bne @l
    rts

; ------------------------------------------------------------------
st_hurt:
    dec p_ct
    bne @m
    stz p_st
@m:
    lda p_vx
    ASR
    ASR
    ASR
    eor #$FFFF
    sec
    adc p_vx
    ldx p_air
    bne @k
    sta p_vx
@k: jmp physics

st_sit:
    lda pad
    bit #PAD_DOWN
    beq @up
    lda p_abuf
    ora p_jbuf
    bne @up
    jsr coast
    inc p_sit
    lda p_sit
    cmp #70
    bne @x
    ; sat nicely by a friend: a chin scratch
    lda scratched
    bne @x
    jsr near_friend
    bcs @x
    inc scratched
    lda #180
    sta fr_cheer,x
    lda #25
    ldx #2
    jsr add_sty
    SAY str_scratch, TP_YELLOW, 110, 3
    jsl trick_seen
    SFXW SFX_BARK
    jsr hearts
@x: jmp physics
@up:
    stz p_st
    jmp st_norm

coast:
    stz p_skid
    lda p_vx
    beq @x
    bmi @n
    sec
    sbc #18
    bpl @s
    lda #0
    bra @s
@n: clc
    adc #18
    bmi @s
    lda #0
@s: sta p_vx
@x: rts

; X = the friend she's next to (offset), carry clear; set = nobody
near_friend:
    lda p_x
    jsr to_px
    sta tmp0
    ldx #0
@l:
    lda fr_x,x
    sec
    sbc tmp0
    clc
    adc #44
    cmp #88
    bcc @x
    inx
    inx
    cpx #6
    bne @l
    sec
@x: rts

; left alone: a scratch, a shake, a roll, a lie-down
st_antic:
    lda p_idle
    cmp #250
    bne @a
    SFXW SFX_WHOOSH
@a: lda p_idle
    cmp #250
    bcc @b
    cmp #300
    bcs @b
    and #$0007
    bne @b
    lda #A_DROP
    jsr new_bit
    bcs @b
    lda p_y
    sec
    sbc #26*64
    sta a_y,x
@b: lda p_idle
    cmp #390
    bne @x
    lda rolled
    bne @x
    inc rolled
    lda n_fly                   ; (no pay for a dog who never got up)
    beq @lazy
    lda #25
    ldx #2
    jsr add_sty
@lazy:
    SAY str_roll, TP_YELLOW, 110, 2
    jsl trick_seen
    jsr hearts
    jsr crowd
@x: jsr coast
    jmp physics

; ------------------------------------------------------------------
bark:
    lda #90
    sta p_barkt
    SFXW SFX_BARK
    lda #A_NOTE
    jsr mouth_bit
    ; every swarm in earshot forgets how to fly
    ldy #0
    ldx #0
@l:
    lda s_type,x
    beq @n
    lda p_x
    jsr to_px
    sec
    sbc s_x,x
    bpl @a
    eor #$FFFF
    inc a
@a: cmp #130
    bcs @n
    lda #75
    sta s_stun,x
    iny
@n: inx
    inx
    cpx #2*NS
    bne @l
    cpy #0
    beq @x
    lda barked
    bne @x
    inc barked
    lda #25
    ldx #2
    jsr add_sty
    SAY str_bark, TP_YELLOW, 90, 3
    jsl trick_seen
@x: rts

; ------------------------------------------------------------------
start_zoom:
    inc z_n
    lda #ZOOM_T
    sta z_t
    stz z_m
    stz p_st
    stz p_swell
    stz p_carry
    lda #12
    sta z_spin
    lda #14
    sta hitstop
    SAY str_zoom, TP_YELLOW, 130, 5
    SFXW SFX_CHEER
    SFXW SFX_BARK
    lda #ZOOM_T
    sta fr_cheer
    sta fr_cheer+2
    sta fr_cheer+4
    rts

zoom_update:
    lda z_t                     ; a burst of confetti, a piece a frame
    cmp #(ZOOM_T - 12)
    bcc @nc
    lda #A_CONF
    jsr new_bit
@nc:
    dec z_t
    bne @go
    lda #90                     ; back to earth, combo intact
    sta combo_t
    sta combo_w
    stz p_abuf
    jmp st_norm
@go:
    lda #100
    sta combo_t
    sta combo_w
    lda pad_new
    bit #PAD_RIGHT
    beq @nr
    stz p_dir
@nr:
    bit #PAD_LEFT
    beq @nl
    lda #1
    sta p_dir
@nl:
    ; turn at the ends with a twirl
    lda p_x
    cmp #44*64
    bcs @w1
    lda p_dir
    beq @w1
    stz p_dir
    bra @turn
@w1:
    lda p_x
    cmp #468*64
    bcc @w2
    lda p_dir
    bne @w2
    inc p_dir
@turn:
    lda #14
    sta z_spin
    SFXW SFX_WHOOSH
    jsr dust
    jsr dust
@w2:
    lda z_spin
    beq @ns
    dec z_spin
@ns:
    lda p_dir
    bne @l
    lda p_vx
    clc
    adc #44
    bmi @v
    cmp #ZOOM_V
    bcc @v
    lda #ZOOM_V
    bra @v
@l:
    lda p_vx
    sec
    sbc #44
    bpl @v
    cmp #.loword(-ZOOM_V)
    bcs @v
    lda #.loword(-ZOOM_V)
@v: sta p_vx
    lda t_run
    and #$0003
    bne @nd
    jsr dust
    lda #A_SPARK
    jsr new_bit
    bcs @nd
    lda a_y,x
    sec
    sbc #22*64
    sta a_y,x
@nd:
    lda t_run
    and #$000F
    bne @nst
    SFXW SFX_STEP
@nst:
    ; she leaps at anything that flies over
    lda p_air
    bne @air
    lda p_jbuf
    bne @hop
    jsr prey_ahead
    bcs @air
@hop:
    stz p_jbuf
    inc p_air
    lda #.loword(-(JUMP_V + 24))
    sta p_vy
    SFXW SFX_JUMP
@air:
    jsr physics
    ; whatever she touches
    lda p_x
    jsr to_px
    sta bx_x
    lda p_y
    jsr to_px
    sec
    sbc #28
    sta bx_y
    lda #32
    sta bx_w
    lda #34
    sta bx_h
    jsr eat_box
    lda got
    ora gotb
    beq @x
    lda #MAXMULT
    sta combo
    lda got
    asl a
    asl a
    asl a                       ; 8 a fly
    sta pval
    ldx #6
    jsr add_sty
    lda gotb
    beq @zb
    lda bval
    clc
    adc pval
    sta pval
@zb:
    jsr pop_num
    SFXW SFX_CHOMP
    lda #1
    sta hitstop
@x: rts

; carry clear: a fly up ahead worth a leap
prey_ahead:
    lda p_x
    jsr to_px
    ldy p_dir
    bne @l
    clc
    adc #56
    bra @s
@l: sec
    sbc #56
@s: sta tmp0
    ldx #0
@f:
    lda f_type,x
    beq @n
    cmp #4
    bcs @n
    lda f_y,x
    cmp #150
    bcs @n
    lda f_x,x
    sec
    sbc tmp0
    clc
    adc #26
    cmp #52
    bcc @x
@n: inx
    inx
    cpx #2*NF
    bne @f
    sec
@x: rts

; ------------------------------------------------------------------
; what's between her teeth?
chomp_test:
    lda z_t
    bne @x
    lda p_st
    cmp #P_CHOMP
    bne @x
    lda p_hit
    bne @x
    lda p_ct
    cmp #9
    bcc @go
@x: rts
@go:
    jsr jaws
    jsr secrets
    ; a wasp in the jaws spoils everything
    ldx #0
@b:
    lda f_type,x
    cmp #3
    bne @nb
    lda f_t,x                   ; (one that has only just come in can't)
    cmp #WASP_IN
    bcc @nb
    lda f_x,x
    sec
    sbc bx_x
    clc
    adc #14
    cmp #28
    bcs @nb
    lda f_y,x
    sec
    sbc bx_y
    clc
    adc #12
    cmp #24
    bcs @nb
    jmp stung
@nb:
    inx
    inx
    cpx #2*NF
    bne @b
    jsr eat_box
    lda got
    ora gotd
    ora gotb
    beq @x
    ; CLACK
    lda #1
    sta p_hit
    stz whiffs
    lda combo
    cmp #MAXMULT
    bcs @mx
    inc combo
@mx:
    inc chain
    lda chain
    cmp best
    bcc @nbst
    sta best
@nbst:
    ; the window: 160 frames, less 5 a step
    lda combo
    asl a
    asl a
    adc combo
    eor #$FFFF
    sec
    adc #165
    sta combo_t
    sta combo_w
    ; points: 5 a fly at X1, the multiplier's share is COMBOS
    lda got
    asl a
    asl a
    adc got
    sta tmp0                    ; 5 a fly
    clc
    adc base
    sta base
    lda tmp0
    sta pval
    ldx combo
    dex
    beq @cd
    lda #0
@mul:
    clc
    adc tmp0
    dex
    bne @mul
    sta tmp1
    clc
    adc pval
    sta pval
    lda tmp1
    ldx #0
    jsr add_sty
@cd:
    ; off the ground it pays 2 a fly more, and pops her up again
    lda p_air
    beq @ground
    lda got
    asl a
    pha
    clc
    adc pval
    sta pval
    pla
    ldx #2
    jsr add_sty
    inc n_air
    lda p_up
    bne @ground
    lda #.loword(-150)
    cmp p_vy
    bpl @ground
    sta p_vy
@ground:
    lda gotd
    beq @nod
    lda pval
    clc
    adc #DEER_PTS
    sta pval
    lda #DEER_PTS
    ldx #4
    jsr add_sty
    SAY str_deer, TP_YELLOW, 90, 4
    jsr crowd
@nod:
    lda gotb
    beq @nob
    lda bval
    clc
    adc pval
    sta pval
@nob:
    jsr pop_num
    ; feel: the freeze grows with the mouthful
    lda got
    clc
    adc gotd
    cmp #4
    bcc @hs
    lda #4
@hs:
    clc
    adc #2
    sta hitstop
    lda gotb                    ; (the big one already makes a busy frame)
    beq @now
    SFXQ SFX_CHOMP
    bra @clk
@now:
    SFXW SFX_CHOMP
@clk:
    lda #A_CLACK
    jsr mouth_bit
    lda got
    cmp #3
    bcc @nw
    lda #5                      ; only the big one shakes the yard
    sta shake
    lda #A_WORD
    jsr mouth_bit
    lda got
    asl a
    asl a
    asl a                       ; a mouthful: 8 a fly more
    ldx #0
    jsr add_sty
    SFXQ SFX_POP
    SAY str_mouthful, TP_YELLOW, 70, 2
@nw:
    ; the meter: 3 a fly, the multiplier, 12 for a big one
    lda gotd
    ora gotb
    beq @zd
    lda #12
@zd:
    clc
    adc got
    adc got
    adc got
    adc combo
    clc
    adc z_m
    sta z_m
    cmp #ZOOM_FULL
    jcc @nz
    jmp start_zoom
@nz:
    lda combo                   ; as high as it goes
    cmp #MAXMULT
    bne @n8
    lda chain
    cmp #MAXMULT
    bne @n8
    SAY str_fire, TP_YELLOW, 80, 3
    jsr crowd
@n8:
    rts

; the box in front of (or above) her nose
jaws:
    lda p_x
    jsr to_px
    sta bx_x
    lda p_y
    jsr to_px
    sta bx_y
    lda p_up
    bne @up
    lda p_dir
    bne @l
    lda bx_x
    clc
    adc #25
    bra @s
@l: lda bx_x
    sec
    sbc #25
@s: sta bx_x
    lda bx_y
    sec
    sbc #27
    sta bx_y
    lda #18
    sta bx_w
    lda #17
    sta bx_h
    rts
@up:
    lda p_dir
    bne @ul
    lda bx_x
    clc
    adc #13
    bra @us
@ul: lda bx_x
    sec
    sbc #13
@us: sta bx_x
    lda bx_y
    sec
    sbc #50
    sta bx_y
    lda #17
    sta bx_w
    lda #18
    sta bx_h
    rts

; eat everything in the box: got = black flies, gotd = deer flies (bees too
; during zoomies). Swarms are settled as they empty.
eat_box:
    stz got
    stz gotd
    stz gotb
    ldx #0
@l:
    lda f_type,x
    beq @n
    cmp #4
    bcs @n
    cmp #3
    bne @t
    ldy z_t
    beq @n
@t: lda bx_w
    asl a
    sta tmp0
    lda f_x,x
    sec
    sbc bx_x
    clc
    adc bx_w
    cmp tmp0
    bcs @n
    lda bx_h
    asl a
    sta tmp0
    lda f_y,x
    sec
    sbc bx_y
    clc
    adc bx_h
    cmp tmp0
    bcs @n
    jsr eaten
@n: inx
    inx
    cpx #2*NF
    bne @l
    jmp bite_big

; fly X goes down the hatch
eaten:
    phx
    lda f_type,x
    ldy #6                      ; (caught: see fl_caught)
    pha
    tya
    sta f_type,x
    stz f_t,x
    pla
    cmp #2
    beq @deer
    cmp #3
    beq @bee
    inc got
    inc n_fly
    lda f_sw,x
    tay
    lda s_alive,y
    dec a
    sta s_alive,y
    bne @fx
    lda s_life,y                ; (one that was leaving doesn't count)
    beq @gone
    jsr cleared
@gone:
    lda #0
    sta s_type,y
    bra @fx
@deer:
    inc gotd
    inc n_deer
    lda z_t
    beq @fx
    phx
    lda #DEER_PTS
    ldx #4
    jsr add_sty
    plx
    bra @fx
@bee:
    inc got                     ; a zooming dog fears no bee
    SAY str_bee, TP_YELLOW, 70, 4
@fx:
    plx
    ; a wing and a leg flutter down
    lda f_x,x
    sta tmp4
    lda f_y,x
    sta tmp5
    phx
    lda #A_WING
    jsr new_bit
    bcs @x
    lda tmp4
    jsr from_px
    sta a_x,x
    lda tmp5
    jsr from_px
    sta a_y,x
@x: plx
    rts

; swarm Y emptied: 12 a fly, and a bit on the meter
cleared:
    phy
    inc n_clear
    lda z_t
    bne @zz
    lda z_m
    clc
    adc #8
    sta z_m
@zz:
    lda s_n,y
    asl a
    asl a
    sta tmp0
    asl a
    adc tmp0                    ; CLEAR_PTS
    ldx #8
    jsr add_sty
    lda n_clear
    and #$0003
    asl a
    tax
    lda co_t
    beq @say
    lda co_pri
    cmp #3
    bcs @q
@say:
    lda praise,x
    sta co_ptr
    lda #($20 | (TP_YELLOW << 2))
    sta co_pal
    lda #80
    sta co_t
    lda #2
    sta co_pri
    lda #2
    sta co_new
@q:
    SFXQ SFX_COIN
    jsr crowd
    lda #A_HEART
    jsr new_bit
    ply
    rts
praise: .addr str_good, str_atta, str_gotem, str_clean

; everybody cheers for a while
crowd:
    ldx #0
@l:
    lda fr_cheer,x
    cmp #70
    bcs @n
    lda #70
    sta fr_cheer,x
@n: inx
    inx
    cpx #6
    bne @l
    rts

stung:
    lda #4                      ; the wasp's made its point
    sta f_type,x
    lda f_x,x
    sta q_x
    lda f_y,x
    sta q_y
    lda #P_HURT
    sta p_st
    lda #34
    sta p_ct
    lda n_sting
    bne @again
    lda #60                     ; the first is a lesson: a short sulk, half the combo
    sta p_swell
    lsr combo
    lda combo
    sta chain
    lda #STING1
    sta tmp4
    SAY str_sting1, TP_ORANGE, 110, 5
    bra @cost
@again:
    lda #130
    sta p_swell
    stz combo
    stz combo_t
    stz chain
    lda #STING
    sta tmp4
    SAY str_sting, TP_ORANGE, 90, 5
@cost:
    jsr total                   ; (never more than there is: nothing's owed)
    cmp tmp4
    bcs @can
    sta tmp4
@can:
    lda tmp4
    clc
    adc pen
    sta pen
    lda tmp4
    beq @nr
    lda #A_RED                  ; and there it goes, up over the two of them
    jsr new_bit
    bcs @nr
    lda q_x
    jsr from_px
    sta a_x,x
    lda q_y
    sec
    sbc #34
    jsr from_px
    sta a_y,x
    lda tmp4
    sta a_vx,x                  ; (its value)
    lda #.loword(-56)
    sta a_vy,x
@nr:
    lda #1
    sta p_air
    lda #.loword(-210)
    sta p_vy
    lda p_dir
    bne @l
    lda #.loword(-130)
    bra @s
@l: lda #130
@s: sta p_vx
    lda #10
    sta hitstop
    lda #6
    sta shake
    inc n_sting
    SFXW SFX_YELP
    lda #A_BANG
    jsr mouth_bit
    lda n_sting
    cmp #MAXSTING
    bcc @x
    lda #1
    sta e_kind
    jmp begin_end
@x: rts

; the frisbee and the hot dog, if they're in the box
secrets:
    lda fris_st
    cmp #2
    bne @nf
    lda fris_x
    jsr to_px
    sec
    sbc bx_x
    clc
    adc #24
    cmp #48
    bcs @nf
    lda fris_y
    jsr to_px
    sec
    sbc bx_y
    clc
    adc #24
    cmp #48
    bcs @nf
    stz fris_st
    lda #(FX_FRIS0 | OP1)
    sta p_item
    jsr treat
    SAY str_frisbee, TP_YELLOW, 110, 5
    bra @take
@nf:
    lda dogs
    beq @x
    lda #HOTDOG_X
    sec
    sbc bx_x
    clc
    adc #18
    cmp #36
    bcs @x
    lda #HOTDOG_Y
    sec
    sbc bx_y
    clc
    adc #16
    cmp #32
    bcs @x
    stz dogs
    lda #(FX_DOG | OP1)
    sta p_item
    jsr treat
    SAY str_hotdog, TP_YELLOW, 110, 5
    SFXW SFX_GROAN
@take:
    lda #110
    sta p_carry
    lda #1
    sta p_hit
    lda #6
    sta hitstop
    jsl trick_seen
    SFXW SFX_CHOMP
    lda #A_CLACK
    jsr mouth_bit
    jsr pop_num
    jmp crowd
@x: rts

; 25 a step of the combo: a treat's worth more to a dog on a roll
treat:
    lda z_m
    clc
    adc #30
    sta z_m
    lda combo
    bne @c
    inc a
@c: sta tmp0
    asl a
    adc tmp0
    asl a
    asl a
    asl a
    adc tmp0
    sta pval
    ldx #2
    jmp add_sty

HOTDOG_X = 254
HOTDOG_Y = 149

; A = points, X = style source * 2
add_sty:
    clc
    adc styl,x
    sta styl,x
    rts

; ------------------------------------------------------------------
; who's next: swarms in script order, deer flies and bees by the clock
director:
    lda sw_wait
    beq @try
    dec sw_wait
    bra @deer
@try:
    ; how many at once: 1, then 2 from 14 s, 3 from 32 s
    ldy #1
    lda t_left
    cmp #(GAME_T - 14*60)
    bcs @c
    iny
    cmp #(GAME_T - 32*60)
    bcs @c
    cmp #FINALE                 ; (two again once the big one's about)
    bcc @c
    iny
@c: sty tmp0
    stz tmp1
    ldy #$FFFF
    ldx #2*(NS-1)
@l:
    lda s_type,x
    beq @f
    inc tmp1
    bra @n
@f: txy
@n: dex
    dex
    bpl @l
    lda tmp1
    cmp tmp0
    bcs @deer
    cpy #$FFFF
    beq @deer
    lda tmp0                    ; (new_swarm eats tmp0)
    pha
    jsr new_swarm
    pla                         ; a breather, however quick she is
    asl a                       ; (longer once there are three about)
    asl a
    asl a
    asl a
    asl a
    clc
    adc #76
    sta sw_wait
@deer:
    ; a deer fly at about 12, 26, 37, 45 s
    lda deer_n
    asl a
    tax
    cpx #8
    bcs @bee
    lda t_deer,x
    cmp t_left
    bcc @bee
    inc deer_n
    jsr ev_find
    bcs @bee
    lda #2
    sta f_type,x
    stz f_t,x
    lda deer_n
    and #1
    sta f_ph,x                  ; which way
    beq @fromr
    lda #.loword(-12*16)
    bra @dx
@fromr:
    lda #524*16
@dx:
    sta f_vx,x
    lda #110
    sta f_y,x
    SAY str_deerhere, TP_WHITE, 80, 1
@bee:
    ; the wasps. A sign goes up at the edge of the screen and a horn goes, twice; then
    ; one comes in from there. None for 9 s, one, two from 30 s; none in the last ten
    lda t_left
    cmp #FINALE
    bcs @wasps
    ldx #2*(NF-1)               ; (whoever's still here goes home)
@go:
    lda f_type,x
    cmp #3
    bne @gn
    inc f_type,x
@gn:
    dex
    dex
    bpl @go
    stz w_warn
@bx0:
    rts
@wasps:
    lda w_warn
    beq @quiet
    dec w_warn
    beq @in
    cmp #WASP_W/2+1
    bne @bx
    SFXQ SFX_HORN
    rts
@in:
    jsr ev_find
    bcs @bx
    inc n_wasp
    lda #3
    sta f_type,x
    stz f_t,x
    lda #84*16
    sta f_vy,x
    lda #84
    sta f_y,x
    lda n_wasp
    and #$0001
    asl a
    sta f_sw,x
    stz f_ph,x
    lda cam
    ldy w_side
    bne @right
    sec
    sbc #24
    bra @at
@right:
    clc
    adc #280
@at: sta f_x,x
    asl a
    asl a
    asl a
    asl a
    sta f_vx,x
@bx: rts
@quiet:
    lda bee_t
    beq @bs
    dec bee_t
    rts
@bs:
    ldy #0
    lda t_left
    cmp #(GAME_T - 9*60)
    bcs @bx
    iny
    cmp #(GAME_T - 30*60)
    bcs @bc
    iny
@bc:
    ldx #2*(NF-1)
@bl:
    lda f_type,x
    cmp #3
    beq @one
    cmp #4
    bne @bn
@one:
    dey
@bn:
    dex
    dex
    bpl @bl
    tya
    beq @bx
    bmi @bx
    lda w_bits                  ; which side: tonight's coin
    and #$0001
    sta w_side
    lsr w_bits
    bcc @wb
    lda w_bits
    ora #$0080
    sta w_bits
@wb:
    lda #200
    sta bee_t
    lda #WASP_W
    sta w_warn
    SFXQ SFX_HORN
    lda n_wasp
    bne @bx
    lda #WASP_W+40              ; the first one gives more notice still
    sta w_warn
    SAY str_wasp, TP_ORANGE, 200, 4
    rts

; ------------------------------------------------------------------
; the last ten seconds: the biggest fly in the county. She keeps close to Penny,
; back and forth in long swoops that dip to where a dog can reach from the ground,
; quicker after every bite. BITES of them and she bursts
big_one:
    lda b_st
    bne @on
    lda t_left
    cmp #(FINALE + 130)
    bne @roll
    SFXQ SFX_ROLL
@roll:
    lda t_left
    cmp #(FINALE - 10)
    bne @x
    inc b_st
    lda p_x                     ; from the side with more room
    jsr to_px
    sec
    sbc cam
    ldx #1
    cmp #128
    lda cam
    bcs @left
    adc #290
    bra @bx
@left:
    ldx #0
    sbc #34
@bx: stx b_side
    asl a
    asl a
    asl a
    asl a
    sta b_x
    lda #126
    sta b_y
    SAY str_big, TP_YELLOW, 130, 6
    jmp crowd
@x: rts
@on:
    cmp #2
    beq @x
    cmp #3
    jeq @flee
    inc b_t
    lda b_inv
    beq @ni
    dec b_inv
@ni:
    ; across: towards a spot either side of her nose, then the other
    lda p_x                     ; 10.6 -> * 16
    lsr a
    lsr a
    ldy b_side
    beq @tl2
    clc
    adc #92*16
    bra @t2
@tl2:
    sec
    sbc #92*16
@t2:
    sec
    sbc b_x
    bmi @goleft
    cmp #12*16
    bcs @r
    lda b_side                  ; there: now the other side
    eor #1
    sta b_side
@r: lda b_vx
    clc
    adc #3
    bra @lim
@goleft:
    cmp #.loword(-12*16)
    bcc @l
    lda b_side
    eor #1
    sta b_side
@l: lda b_vx
    sec
    sbc #3
@lim:
    ; as fast as she's angry
    sta tmp0
    lda b_n
    asl a
    asl a
    adc #36
    sta tmp1
    lda tmp0
    bmi @neg
    cmp tmp1
    bcc @v
    lda tmp1
    bra @v
@neg:
    clc
    adc tmp1
    bpl @negok
    lda #0
@negok:
    sec
    sbc tmp1
@v: sta b_vx
    clc
    adc b_x
    sta b_x
    ; up and down; a bite throws her up out of the way, 47 pixels and back
    ; (b_vy: how far, * 16)
    lda b_inv
    beq @nk
    sec
    sbc #22
    sta tmp0
    asl a
    clc
    adc tmp0
    eor #$FFFF
    sec
    adc b_vy
@nk:
    sta b_vy
    lda #33
    sta tmp1
    lda b_t
    asl a
    jsr wave
    clc
    adc #128
    sta b_y
    lda b_vy
    ASR
    ASR
    ASR
    ASR
    clc
    adc b_y
    sta b_y
    rts
@flee:
    lda b_y
    sec
    sbc #2
    sta b_y
    lda b_vx
    clc
    adc b_x
    sta b_x
    lda b_y
    cmp #.loword(-24)
    bne @x2
    lda #2
    sta b_st
@x2: rts

; is the big one in the box (bx_)? then that's a bite
bite_big:
    lda b_st
    cmp #1
    bne @x
    lda b_inv
    bne @x
    lda b_x
    lsr a
    lsr a
    lsr a
    lsr a
    sec
    sbc bx_x
    bpl @ax
    eor #$FFFF
    inc a
@ax:
    sec
    sbc #19
    cmp bx_w
    bmi @y
@x: rts
@y: lda b_y
    sec
    sbc bx_y
    bpl @ay
    eor #$FFFF
    inc a
@ay:
    sec
    sbc #11
    cmp bx_h
    bpl @x
    inc gotb
    lda #44
    sta b_inv
    stz b_vy
    lda b_n
    asl a
    tax
    inc b_n
    lda big_pts,x
    sta bval
    phx
    ldx #4
    jsr add_sty
    plx
    lda #6
    sta shake
    lda b_n
    cmp #BITES
    beq @burst
    lda big_say,x
    sta co_ptr
    lda #($20 | (TP_YELLOW << 2))
    sta co_pal
    lda #70
    sta co_t
    lda #6
    sta co_pri
    lda #2
    sta co_new
    SFXQ SFX_THUNK
    rts
@burst:
    lda #2
    sta b_st
    lda #14
    sta shake
    SAY str_down, TP_YELLOW, 150, 7
    SFXQ SFX_FIREWORK
    SFXQ SFX_CHEER
    lda #240
    sta fr_cheer
    sta fr_cheer+2
    sta fr_cheer+4
    ldy #9                      ; bits of her everywhere
@w: phy
    lda #A_WING
    jsr new_bit
    bcs @nw
    lda b_x
    asl a
    asl a
    sta a_x,x
    lda b_y
    jsr from_px
    sta a_y,x
    lda a_vx,x
    asl a
    sta a_vx,x
    lda #.loword(-130)
    sta a_vy,x
@nw:
    ply
    dey
    bne @w
    rts
big_pts: .word 30, 40, 60, 80, 150
big_say: .addr str_b4, str_b3, str_b2, str_b1

; X = a free fly slot, carry set when there's none
ev_find:
    ldx #0
@l:
    lda f_type,x
    beq @got
    inx
    inx
    cpx #2*NF
    bne @l
    sec
    rts
@got:
    clc
    rts

; tonight's next swarm into slot Y
new_swarm:
    lda sw_next
    cmp #NW
    bcc @ok
    lda #8                      ; round again, from the middle
    sta sw_next
@ok:
    tax
    lda w_kn,x
    and #$000F
    sta s_type,y
    lda w_kn,x
    and #$00F0
    lsr a
    lsr a
    lsr a
    lsr a
    sta s_n,y
    sta s_alive,y
    lda w_y,x
    and #$00FF
    sta s_y,y
    txa
    asl a
    tax
    lda w_x,x
    sta s_x,y
    lda #.loword(-150*16)
    sta s_oy,y
    lda #0
    sta s_t,y
    sta s_stun,y
    lda #15*60
    sta s_life,y
    ; quicker as the day goes on
    lda t_run
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a                       ; 0-112
    clc
    adc #190
    sta s_spd,y
    ; the flies, spaced round the pattern
    lda s_type,y
    asl a
    tax
    lda ph_step,x
    sta tmp1
    bne @fix
    ; evenly: 256 / n
    lda s_n,y
    asl a
    tax
    lda even,x
    sta tmp1
@fix:
    lda s_n,y
    sta tmp2
    stz tmp0
@f:
    jsr ev_find
    bcs @full
    lda #1
    sta f_type,x
    tya
    sta f_sw,x
    lda tmp0
    sta f_ph,x
    clc
    adc tmp1
    sta tmp0
    lda #.loword(-40)
    sta f_y,x
    dec tmp2
    bne @f
    bra @done
@full:
    lda s_n,y
    sec
    sbc tmp2
    sta s_n,y
    sta s_alive,y
@done:
    inc sw_next
    rts
ph_step: .word 0, 0, 14, 9, 0
even:    .word 0, 256, 128, 85, 64, 51, 43, 37, 32, 28, 26

swarms:
    ldx #0
@l:
    lda s_type,x
    beq @n
    lda s_stun,x
    beq @go
    dec s_stun,x
    bra @n
@go:
    lda s_t,x
    clc
    adc s_spd,x
    sta s_t,x
    lda s_life,x
    beq @leave
    dec s_life,x
    ; settle to the pattern's height
    lda s_oy,x
    beq @n
    ASR
    ASR
    ASR
    ASR
    ASR
    eor #$FFFF
    sec
    adc s_oy,x
    sta s_oy,x
    bra @n
@leave:
    lda s_oy,x
    sec
    sbc #40
    sta s_oy,x
    cmp #.loword(-200*16)
    bcs @n
    ; gone over the cedars
    stz s_type,x
    stx tmp0
    ldy #0
@k:
    lda f_type,y
    cmp #1
    bne @kn
    lda f_sw,y
    cmp tmp0
    bne @kn
    lda #0
    sta f_type,y
@kn:
    iny
    iny
    cpy #2*NF
    bne @k
@n: inx
    inx
    cpx #2*NS
    bne @l
    rts

; A16: A = angle (low byte), tmp1 = amplitude 0-127 -> A = sin * amplitude.
; Keeps X and Y.
wave:
    phx
    and #$00FF
    tax
    lda f:sine_table,x
    A8
    sta WRMPYA
    bmi @neg
    lda tmp1
    sta WRMPYB
    A16
    nop
    nop
    nop
    lda RDMPYL
    asl a
    xba
    and #$00FF
    plx
    rts
    .a8
@neg:
    eor #$FF
    inc a
    sta WRMPYA
    lda tmp1
    sta WRMPYB
    A16
    nop
    nop
    nop
    lda RDMPYL
    asl a
    xba
    and #$00FF
    eor #$FFFF
    inc a
    plx
    rts

; ------------------------------------------------------------------
flies:
    ldx #0
@l:
    lda f_type,x
    beq @n
    asl a
    phx
    tay
    lda fl_tab,y
    sta tmp0
    jsr @go
    plx
@n: inx
    inx
    cpx #2*NF
    bne @l
    rts
@go:
    jmp (tmp0)
fl_tab: .addr 0, fl_black, fl_deer, fl_wasp, fl_home, 0, fl_caught

; in her mouth: a few frames of a dizzy fly going down
fl_caught:
    inc f_t,x
    lda f_t,x
    cmp #5
    bcs @gone
    lda f_x,x
    clc
    adc bx_x
    lsr a
    sta f_x,x
    lda f_y,x
    clc
    adc bx_y
    lsr a
    sta f_y,x
    rts
@gone:
    stz f_type,x
    rts

fl_black:
    lda f_x,x
    pha
    jsr dance
    pla                         ; it faces the way it's going (f_vy: the flip)
    cmp f_x,x
    beq @x
    lda #0
    bcc @f
    lda #$4000
@f: sta f_vy,x
@x: rts
dance:
    lda f_sw,x
    tay
    lda s_t,y
    xba
    and #$00FF
    sta tmp3                    ; the swarm's clock
    lda f_ph,x
    clc
    adc tmp3
    sta tmp2                    ; this fly's place in the dance
    lda s_oy,y
    ASR
    ASR
    ASR
    ASR
    clc
    adc s_y,y
    sta f_y,x
    lda s_type,y
    cmp #2
    beq @eight
    cmp #3
    beq @dive
    cmp #4
    jeq @spiral
    ; a cloud, milling round somebody's head
    lda #27
    sta tmp1
    lda tmp2
    jsr wave
    clc
    adc s_x,y
    sta f_x,x
    lda #7
    sta tmp1
    lda tmp2
    asl a
    adc f_ph,x
    adc tmp3
    jsr wave
    clc
    adc f_x,x
    sta f_x,x
    lda #17
    sta tmp1
    lda f_ph,x
    asl a
    adc tmp3
    adc tmp3
    adc #40
    jsr wave
    clc
    adc f_y,x
    sta f_y,x
    rts
@eight:
    lda #48
    sta tmp1
    lda tmp2
    jsr wave
    clc
    adc s_x,y
    sta f_x,x
    lda #21
    sta tmp1
    lda tmp2
    asl a
    jsr wave
    clc
    adc f_y,x
    sta f_y,x
    rts
@dive:
    ; a string of them on a swing: high at the ends, low in the middle
    lda f_ph,x                  ; (they follow the leader)
    eor #$FFFF
    sec
    adc tmp3
    sta tmp2
    lda #104
    sta tmp1
    lda tmp2
    clc
    adc #64
    jsr wave
    clc
    adc s_x,y
    sta f_x,x
    lda #42
    sta tmp1
    lda tmp2
    asl a
    adc #64
    jsr wave
    eor #$FFFF
    inc a
    clc
    adc #42
    clc
    adc f_y,x
    sta f_y,x
    rts
@spiral:
    ; a wheel that breathes in and out
    lda #17
    sta tmp1
    lda tmp3
    jsr wave
    clc
    adc #30
    sta tmp1
    lda tmp2
    adc tmp3
    pha
    jsr wave
    clc
    adc f_y,x
    sta f_y,x
    pla
    adc #64
    jsr wave
    clc
    adc s_x,y
    sta f_x,x
    rts

; the deer fly: across, up and down, a cheeky hover, back again
fl_deer:
    inc f_t,x
    lda f_t,x
    cmp #560
    bcs @go_up
    and #$007F
    cmp #100
    bcs @hover
    lda f_ph,x
    beq @l
    lda f_vx,x
    clc
    adc #37
    sta f_vx,x
    bmi @hover
    cmp #494*16
    bcc @hover
    stz f_ph,x
    bra @hover
@l: lda f_vx,x
    sec
    sbc #37
    sta f_vx,x
    bmi @tr
    cmp #18*16
    bcs @hover
@tr:
    lda #1
    sta f_ph,x
@hover:
    lda f_vx,x
    ASR
    ASR
    ASR
    ASR
    sta f_x,x
    lda #40
    sta tmp1
    lda f_t,x
    asl a
    jsr wave
    clc
    adc #122
    sta f_y,x
    rts
@go_up:
    lda f_y,x
    sec
    sbc #3
    sta f_y,x
    bpl @x
    stz f_type,x
@x: rts

; the wasp: in from the edge at a steady walk, then big lazy loops round a swarm
fl_wasp:
    inc f_t,x
    ldy f_sw,x
    lda s_type,y
    bne @anch
    iny                         ; that one's gone: try the next
    iny
    cpy #2*NS
    bne @w
    ldy #0
@w: tya
    sta f_sw,x
    lda #250
    sta tmp4
    lda #96
    sta tmp5
    bra @to
@anch:
    lda #44
    sta tmp1
    lda f_t,x
    jsr wave
    clc
    adc s_x,y
    sta tmp4
    lda #24
    sta tmp1
    lda f_t,x
    asl a
    clc
    adc #50
    jsr wave
    clc
    adc s_y,y
    clc
    adc #6
    sta tmp5
@to:
    ; ease over there, never faster than a dog can see coming
    lda tmp4
    asl a
    asl a
    asl a
    asl a
    sec
    sbc f_vx,x
    jsr ease
    clc
    adc f_vx,x
    sta f_vx,x
    ASR
    ASR
    ASR
    ASR
    sta f_x,x
    lda tmp4                    ; it faces where it's headed
    sec
    sbc f_x,x
    bmi @l
    cmp #6
    bcc @y
    stz f_ph,x
    bra @y
@l: cmp #.loword(-6)
    bcs @y
    lda #$4000
    sta f_ph,x
@y:
    lda tmp5
    asl a
    asl a
    asl a
    asl a
    sec
    sbc f_vy,x
    jsr ease
    clc
    adc f_vy,x
    sta f_vy,x
    ASR
    ASR
    ASR
    ASR
    sta f_y,x
    rts
ease:                           ; a sixteenth of the way, 2 px a frame at most
    ASR
    ASR
    ASR
    ASR
    bmi @n
    cmp #32
    bcc @x
    lda #32
@x: rts
@n: cmp #.loword(-32)
    bcs @x
    lda #.loword(-32)
    rts

fl_home:
    lda f_y,x
    sec
    sbc #3
    sta f_y,x
    inc f_x,x
    stz f_ph,x
    cmp #.loword(-20)
    bmi @x
    rts
@x: stz f_type,x
    lda #200
    sta bee_t
    rts

; ------------------------------------------------------------------
; somebody throws a frisbee at about 21 s and again at 41 s
frisbee:
    lda fris_st
    beq @wait
    cmp #1
    beq @wind
    ; flying: right to left, floating down
    inc fris_t
    lda fris_x
    sec
    sbc #150
    sta fris_x
    bmi @gone
    lda fris_t
    cmp #40
    bcc @up
    lda #38
    bra @v
@up:
    lda #.loword(-34)
@v: clc
    adc fris_y
    sta fris_y
    cmp #196*64
    bcc @x
@gone:
    stz fris_st
@x: rts
@wait:
    lda t_left
    cmp t_fris
    beq @start
    cmp t_fris+2
    bne @x
@start:
    lda #1
    sta fris_st
    stz fris_t
    lda #A_BANG
    jsr new_bit
    bcs @x
    lda #476*64
    sta a_x,x
    lda #120*64
    sta a_y,x
    rts
@wind:
    inc fris_t
    lda fris_t
    cmp #30
    bcc @x
    inc fris_st
    stz fris_t
    lda #466*64
    sta fris_x
    lda #142*64
    sta fris_y
    SFXW SFX_WHOOSH
    SAY str_fetch, TP_WHITE, 70, 5
    rts

; ------------------------------------------------------------------
; what to press, on the strip until she's done it once: run, chomp, jump, bite in the
; air. Anything else that's worth saying goes first; then the lesson's back
coaching:
    lda co_t
    beq @free
    lda co_pri
    bne @x
@free:
    lda z_t
    bne @none
    lda n_fly                   ; bitten one yet?
    ora n_deer
    beq @bite
    lda n_jump
    beq @jump
    lda n_air
    bne @none
    ldx #.loword(str_c2)
    bra @say
@bite:
    lda n_jump
    bne @b2
    lda n_chomp                 ; snapping away down there and nothing in it?
    cmp #4
    bcs @jump
@b2:
    ldx #2*(NS-1)               ; near enough to bite?
@l: lda s_type,x
    beq @n
    lda p_x
    jsr to_px
    sec
    sbc s_x,x
    clc
    adc #64
    cmp #128
    bcc @near
@n: dex
    dex
    bpl @l
    ldx #.loword(str_c0)
    bra @say
@near:
    ldx #.loword(str_c1)
    bra @say
@jump:
    ldx #.loword(str_cb)
    lda t_run                   ; (somebody who's going to find it has by now)
    cmp #270
    bcs @say
@none:
    lda co_t
    beq @x
    lda #1                      ; learnt: the board comes down
    sta co_t
@x: rts
@say:
    lda co_t
    beq @new
    lda #$2000
    sta co_t
    cpx co_ptr
    beq @x
@new:
    ldy #$2000
    lda #($20 | (TP_WHITE << 2))
    jmp say

; ------------------------------------------------------------------
; it's over. e_kind: 0 time, 1 stings, 4 asleep
begin_end:
    lda #P_END
    sta p_st
    stz e_t
    stz z_t
    stz p_swell
    stz combo_t
    stz co_t
    stz fris_st
    lda b_st                    ; the big one gets away
    cmp #1
    bne @nb
    lda #3
    sta b_st
@nb:
    lda e_kind
    cmp #4
    beq @nap
    cmp #1
    beq @lap
    SAY str_end, TP_YELLOW, 400, 9
    SFXW SFX_WHISTLE
    bra @out
@lap:
    lda #150
    sta p_swell
    SAY str_lap, TP_WHITE, 400, 9
    bra @out
@nap:
    SAY str_nap, TP_WHITE, 400, 9
@out:
    ; the flies have had enough
    ldx #0
@l: stz s_life,x
    inx
    inx
    cpx #2*NS
    bne @l
    ldx #0
@f: lda f_type,x
    cmp #2
    bne @nd
    lda #560                    ; (a deer fly just goes)
    sta f_t,x
@nd:
    cmp #3
    bne @n
    inc f_type,x
@n: inx
    inx
    cpx #2*NF
    bne @f
    rts

end_update:
    inc e_t
    jsr coast
    jsr physics
    lda e_t
    cmp #20
    bne @a
    lda e_kind
    cmp #4
    beq @a
    SFXW SFX_CHEER
    lda #300
    sta fr_cheer
    sta fr_cheer+2
    sta fr_cheer+4
@a:
    lda e_kind
    cmp #4
    bne @fun
    lda e_t
    and #$001F
    bne @z
    lda #A_ZZ
    jsr mouth_bit
@z: lda e_t
    cmp #150
    bcc @x
    bra @fin
@fun:
    lda e_t
    and #$000F
    bne @c
    lda #A_HEART
    jsr new_bit
@c: lda e_t
    and #$0007
    bne @b
    lda e_kind
    bne @b
    lda #A_CONF
    jsr new_bit
@b: lda e_t
    cmp #70
    beq @bark
    cmp #130
    bne @e
@bark:
    SFXW SFX_BARK
@e: lda e_t
    cmp #230
    bcs @fin
    cmp #90                     ; seen enough?
    bcc @x
    lda pad_new
    and #PAD_A
    beq @x
@fin:
    lda #1
    sta done
@x: rts

; ------------------------------------------------------------------
fr_x: .word FR0_X, FR1_X, FR2_X
fr_y: .word FR0_Y, FR1_Y, FR2_Y
fr_l: .word FR0_L, FR1_L, FR2_L

; what the gang is up to: 0 idle, 1 sip, 2/3 swat, 4 cheer
friends:
    ldx #0
@l:
    lda fr_cheer,x
    beq @nc
    dec fr_cheer,x
    lda #4*2
    bra @set
@nc:
    cpx #4                      ; the thrower winds up
    bne @ns
    lda fris_st
    beq @ns
    cmp #1
    beq @w
    lda fris_t
    cmp #20
    bcs @ns
    lda #3*2
    bra @set
@w: lda #2*2
    bra @set
@ns:
    ; flies about? swat
    ldy #2*(NS-1)
@s:
    lda s_type,y
    beq @sn
    lda s_x,y
    sec
    sbc fr_x,x
    clc
    adc #50
    cmp #100
    bcs @sn
    lda t_run
    and #$0018
    beq @up
    lda #3*2
    bra @set
@up:
    lda #2*2
    bra @set
@sn:
    dey
    dey
    bpl @s
    dec fr_t,x
    bne @sip
    A8
    jsl rand
    A16
    and #$007F
    clc
    adc #110
    sta fr_t,x
@sip:
    lda fr_t,x
    cmp #44
    bcs @id
    lda #1*2
    bra @set
@id:
    lda #0
@set:
    sta fr_pose,x
    inx
    inx
    cpx #6
    jne @l
    rts

; ------------------------------------------------------------------
; little bits in the air. new_bit: A = type -> X = slot (carry set: none),
; placed at her feet, drifting; the caller moves it
new_bit:
    sta tmp0
    ldx #0
@l:
    lda a_type,x
    beq @got
    inx
    inx
    cpx #2*NP
    bne @l
    sec
    rts
@got:
    lda tmp0
    sta a_type,x
    stz a_t,x
    lda p_x
    sta a_x,x
    lda p_y
    sta a_y,x
    A8
    jsl rand
    A16
    and #$007F
    sec
    sbc #64
    sta a_vx,x
    lda rng
    and #$001F
    eor #$FFFF
    sta a_vy,x
    lda tmp0
    cmp #A_HEART
    bne @nh
    lda a_vx,x                  ; hearts rise off somebody
    asl a
    asl a
    asl a
    asl a
    clc
    adc p_x
    sta a_x,x
    lda p_y
    sec
    sbc #44*64
    sta a_y,x
    stz a_vx,x
    lda #.loword(-36)
    sta a_vy,x
    bra @ok
@nh:
    cmp #A_CONF
    bne @nc
    lda cam                     ; confetti from above, anywhere on screen
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a
    sta a_x,x
    lda rng
    and #$3FFF
    clc
    adc a_x,x
    sta a_x,x
    lda #52*64
    sta a_y,x
    lda rng+1
    and #$001F
    adc #24
    sta a_vy,x
    bra @ok
@nc:
    cmp #A_WING
    bne @nw
    lda #.loword(-70)
    sta a_vy,x
@nw:
    cmp #A_DROP
    bne @ok
    asl a_vx,x
    lda #.loword(-110)
    sta a_vy,x
@ok:
    clc
    rts

; a scamper of dust behind her
dust:
    lda p_y                     ; there's none in the sky
    cmp #GY-6*64
    bcc @x
    lda #A_DUST
    jsr new_bit
    bcs @x
    lda a_y,x
    sec
    sbc #3*64
    sta a_y,x
    lda p_x                     ; kicked up behind her back feet
    ldy p_dir
    beq @dr
    clc
    adc #18*64
    bra @ds
@dr: sec
    sbc #18*64
    bcs @ds
    lda #0
@ds: sta a_x,x
    lda p_vx
    ASR
    ASR
    clc
    adc a_vx,x
    sta a_vx,x
@x: rts

hearts:
    ldy #4
@l: phy
    lda #A_HEART
    jsr new_bit
    ply
    dey
    bne @l
    rts

; A = type, at the end of her nose, standing still
mouth_bit:
    jsr new_bit
    bcs @x
    lda bx_x
    jsr from_px
    sta a_x,x
    lda bx_y
    jsr from_px
    sta a_y,x
    stz a_vx,x
    stz a_vy,x
    lda a_type,x
    cmp #A_CLACK
    bne @w
    lda a_x,x                   ; just past her teeth: the bite must show
    ldy p_dir
    beq @cr
    sec
    sbc #5*64
    bra @cs
@cr: clc
    adc #5*64
@cs: sta a_x,x
    rts
@w: lda p_x
    clc
    ldy p_dir
    beq @r
    sec
    sbc #22*64
    bra @p
@r: adc #22*64
@p: sta a_x,x
    lda p_y
    sec
    sbc #60*64
    sta a_y,x
    lda #.loword(-30)
    sta a_vy,x
@x: rts

; +pval over her head
pop_num:
    ; one number at a time: a chomp soon after the last adds to it
    ldx #0
@f: lda a_type,x
    cmp #A_NUM
    bne @fn
    stz a_type,x
    lda a_t,x
    cmp #26
    bcs @new
    lda a_vx,x
    adc pval
    cmp #1000
    bcs @new
    sta pval
    bra @new
@fn:
    inx
    inx
    cpx #2*NP
    bne @f
@new:
    lda #A_NUM
    jsr new_bit
    bcs @x
    lda p_y
    sec
    sbc #46*64
    sta a_y,x
    lda p_x                     ; behind her ears, not in her face
    ldy p_dir
    beq @nr
    clc
    adc #18*64
    bra @ns
@nr: sec
    sbc #18*64
    bcs @ns
    lda #0
@ns: sta a_x,x
    lda pval
    sta a_vx,x                  ; (it goes straight up: vx is its value)
    lda #.loword(-44)
    sta a_vy,x
    jmp off_face                ; up over her ears from the first frame
@x: rts

; a number X never crosses her face: her head nudges it up, NUM_UP over the joint
; of her neck, and off to one side if there's no more up to go
NUM_UP = 43
NUM_TOP = 54
off_face:
    lda #NUM_TOP*64             ; and it stops short of the words
    cmp a_y,x
    bcc @low
    sta a_y,x
@low:
    lda a_x,x
    jsr to_px
    sec
    sbc cam
    sbc hj_x
    sta tmp0                    ; (drawn from 10 left of here to 16 right)
    clc
    adc #56                     ; (she's coming: it makes way before she's there)
    bmi @x
    cmp #106
    bcs @x
    lda hj_y
    sec
    sbc #NUM_UP
    cmp #NUM_TOP
    bpl @ok
    lda tmp0
    asl a
    lda #3*64
    bcc @r
    lda #.loword(-3*64)
@r: clc
    adc a_x,x
    sta a_x,x
    lda #NUM_TOP
@ok:
    xba                         ; * 64
    lsr a
    lsr a
    cmp a_y,x
    bcs @x
    ldy a_t,x
    beq @s                      ; just made: right where it should be
    sta tmp0
    lda a_y,x                   ; else a quick slide, no jump
    sec
    sbc #6*64
    cmp tmp0
    bcs @s
    lda tmp0
@s: sta a_y,x
@x: rts

bits:
    ldx #0
@l:
    lda a_type,x
    beq @n
    tay
    inc a_t,x
    lda life-1,y
    and #$00FF
    cmp a_t,x
    bcs @live
    stz a_type,x
    bra @n
@live:
    cpy #A_NUM
    beq @v
    cpy #A_RED
    beq @v
    lda a_x,x
    clc
    adc a_vx,x
    sta a_x,x
@v:
    lda a_y,x
    clc
    adc a_vy,x
    sta a_y,x
    lda grav-1,y
    and #$00FF
    clc
    adc a_vy,x
    sta a_vy,x
    cpy #A_NUM
    bne @n
    jsr off_face
@n: inx
    inx
    cpx #2*NP
    bne @l
    rts
;           dust wing heart spark conf zz note drop clack num word bang red
life: .byte 16,  34,  70,   20,   130, 80, 40,  26,  10,   40, 34,  30,  70
grav: .byte 0,   7,   0,    0,    0,   0,  0,   9,   0,    1,  0,   0,   1

; ------------------------------------------------------------------
camera:
    lda p_x
    jsr to_px
    sec
    sbc #128
    ldy p_dir
    bne @l
    clc
    adc #26
    bra @t
@l: sec
    sbc #26
@t: bpl @p
    lda #0
@p: cmp #256
    bcc @q
    lda #256
@q: sec
    sbc cam
    beq @x
    bmi @m
    clc
    adc #7
@m: ASR
    ASR
    ASR
    clc
    adc cam
    sta cam
@x: rts

to_px:                          ; 10.6 (never negative here) -> px
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    rts
from_px:
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a
    rts

; ------------------------------------------------------------------
; which Penny is it? -> d_body, d_head, d_flip
pose:
    lda p_dir
    sta d_flip
    lda combo                   ; her tail says how it's going
    asl a
    asl a
    asl a
    asl a
    asl a
    clc
    adc #44
    adc p_wag
    sta p_wag
    lda p_st
    cmp #P_END
    jeq @end
    lda z_t
    jne @zoom
    lda p_st
    cmp #P_CHOMP
    jeq @chomp
    cmp #P_HURT
    jeq @hurt
    cmp #P_SIT
    jeq @sit
    cmp #P_ANTIC
    jeq @antic
    lda p_air
    beq @grnd
    lda p_vy
    bmi @rise
    cmp #90
    bcc @apex
    ldx #BF_FALL
    ldy #HF_DOWN
    jmp @face
@rise:
    cmp #.loword(-110)
    bcs @apex
    ldx #BF_JUMP
    ldy #HF_UP
    jmp @face
@apex:
    ldx #BF_APEX
    ldy #HF_RUN0
    jmp @face
@grnd:
    lda p_skid
    beq @nsk
    ldx #BF_SKID
    ldy #HF_DOWN
    lda p_dir                   ; still sliding the old way
    eor #1
    sta d_flip
    jmp @face
@nsk:
    lda p_vx
    bpl @abs
    eor #$FFFF
    inc a
@abs:
    cmp #26
    bcc @stand
    lsr a
    adc #12
    clc
    adc p_anim
    sta p_anim
    xba
    asl a                       ; (a stride is 8 frames of 128)
    and #$000E
    pha
    clc
    adc #BF_RUN0
    tax
    pla
    ldy #HF_RUN0
    cmp #8
    bcc @face
    ldy #HF_RUN1
    bra @face
@stand:
    lda p_land
    beq @idl
    ldx #BF_LAND
    ldy #HF_IDLE
    bra @face
@idl:
    lda t_run                   ; pant, pant
    and #$0008
    beq @i0
    ldx #BF_STAND1
    ldy #HF_PANT1
    bra @face
@i0:
    ldx #BF_STAND0
    ldy #HF_PANT0
@face:
    ; a face that says more than the legs do
    lda p_barkt
    cmp #76
    bcc @nbk
    ldy #HF_BARK
@nbk:
    lda p_chew
    ora p_carry
    beq @nch
    ldy #HF_CHEW
    lda p_carry
    bne @nch
    lda t_run
    and #$0008
    beq @nch
    ldy #HF_SNAP
@nch:
    lda p_swell
    beq @set
    ldy #HF_SWELL
@set:
    stx d_body
    sty d_head
    rts
@chomp:
    lda p_up
    bne @cup
    ldx #BF_LUNGE
    lda p_air
    beq @cg
    ldx #BF_AIRLUNGE
@cg:
    ldy #HF_OPEN
    lda p_hit
    bne @shut
    lda p_ct
    cmp #9
    bcc @set
    cmp #17
    bcc @c2
    ldx #BF_LAND                ; missed: gathers herself
    lda p_air
    beq @c2
    ldx #BF_FALL
@c2:
    ldy #HF_IDLE
    bra @set
@shut:
    ldy #HF_SNAP
    cmp #7
    bcc @set
    ldy #HF_CHEW
    lda p_air
    bne @set
    ldx #BF_STAND1
    bra @set
@cup:
    ldx #BF_REACH
    lda p_vy
    cmp #.loword(-160)
    bcs @cu2
    ldx #BF_AIRREACH
@cu2:
    ldy #HF_UOPEN
    lda p_hit
    bne @cu3
    lda p_ct
    cmp #9
    bcc @set
@cu3:
    ldy #HF_USNAP
    bra @set
@hurt:
    ldx #BF_YELP
    ldy #HF_OUCH
    bra @set
@sit:
    ldx #BF_SIT
    ldy #HF_PANT0
    lda t_run
    and #$0008
    beq @s1
    ldy #HF_PANT1
@s1:
    lda p_sit
    cmp #70
    jcc @set
    ldy #HF_JOY
    jmp @set
@antic:
    lda p_idle
    cmp #240
    bcs @a1
    ldx #BF_SCR0                ; an itch
    ldy #HF_JOY
    and #$0004
    beq @j1
    ldx #BF_SCR1
@j1: jmp @set
@a1:
    cmp #300
    bcs @a2
    ldx #BF_STAND0              ; a shake, nose to tail
    ldy #HF_JOY
    and #$0004
    beq @j2
    ldx #BF_LAND
    ldy #HF_DOWN
@j2: jmp @set
@a2:
    cmp #400
    bcs @a3
    ldx #BF_ROLL0               ; belly!
    ldy #HF_ROLL
    and #$0008
    beq @j3
    ldx #BF_ROLL1
@j3: jmp @set
@a3:
    cmp #480
    bcs @a4
    jmp @sit
@a4:
    ldx #BF_LIE
    ldy #HF_IDLE
    cmp #560
    bcc @j4
    ldy #HF_SLEEP
@j4: jmp @set
@zoom:
    lda z_spin
    bne @twirl
    lda p_air
    beq @zrun
@twirl:
    lda t_run
    lsr a
    lsr a
    and #$0003
    beq @zside
    cmp #2
    beq @zflip
    ldx #BF_FRONT
    cmp #1
    beq @j5
    ldx #BF_BACK
@j5: ldy #$FFFF
    jmp @set
@zflip:
    lda d_flip
    eor #1
    sta d_flip
@zside:
    ldx #BF_AIRLUNGE
    ldy #HF_OPEN
    jmp @set
@zrun:
    lda p_anim
    clc
    adc #$00C0
    sta p_anim
    xba
    asl a
    and #$000E
    clc
    adc #BF_RUN0
    tax
    ldy #HF_ZOOM
    jmp @set
@end:
    lda e_kind
    cmp #4
    bne @e1
    ldx #BF_LIE
    ldy #HF_SLEEP
    jmp @set
@e1:
    lda p_air
    beq @e2
    ldx #BF_FALL
    ldy #HF_DOWN
    jmp @set
@e2:
    lda e_kind
    beq @happy
    ldx #BF_SIT                 ; five stings: a sit, a sulk, a cuddle, all better
    ldy #HF_SWELL
    lda e_t
    cmp #110
    bcc @j6
    ldy #HF_JOY
@j6: jmp @set
@happy:
    lda e_t                     ; round and round, then sit and beg
    cmp #52
    bcs @e3
    lsr a
    lsr a
    and #$0003
    beq @es
    cmp #2
    beq @ef
    ldx #BF_FRONT
    cmp #1
    beq @j5b
    ldx #BF_BACK
@j5b: jmp @j5
@ef:
    lda d_flip
    eor #1
    sta d_flip
@es:
    ldx #BF_STAND0
    ldy #HF_JOY
    jmp @set
@e3:
    cmp #84
    bcs @e4
    ldx #BF_SIT
    ldy #HF_PANT1
    jmp @set
@e4:
    ldx #BF_BEG0
    ldy #HF_JOY
    and #$0008
    beq @j7
    ldx #BF_BEG1
    ldy #HF_PANT1
@j7: jmp @set

; ------------------------------------------------------------------
; drawing. Sprites first come, first in front.
draw_all:
    A16
    stz oam_idx
    lda shake                   ; a bump that dies away: 2, 1, 1, 0
    inc a
    lsr a
    beq @s0
    cmp #2
    bcc @s0
    dec a
@s0:
    sta bg1y
    lda cam
    sta bg1x
    jsr breeze
    ; a crowded line loses its first sprites, so what matters least goes first
    jsr draw_gnats
    lda #1                      ; sparks and hearts,
    sta d_pass
    jsr draw_bits
    stz d_pass                  ; words and points,
    jsr draw_bits
    jsr draw_arrows
    jsr draw_flies
    jsr draw_penny
    jsr draw_big
    lda #2                      ; and her dust behind her
    sta d_pass
    jsr draw_bits
    jsr draw_props
    jsr draw_friends
    jsr draw_bulbs
    jsr draw_wake               ; (last: see-through sprites show the yard, not sprites)
    jsr oam_done
    A8
    rts
.a16

; HDMA table: the sky at quarter speed (its clouds drift), the far shore at
; half, fourteen ripples of water, a gap behind the lawn, the grass up front
.macro BAND at, lines
    sta a:at*3+1,x
    A8
    lda #(lines)
    sta a:at*3,x
    A16
.endmacro
breeze:
    ldx #.loword(hd_a)
    lda hd_sel
    eor #1
    sta hd_sel
    beq @a
    ldx #.loword(hd_b)
@a:
    phx
    lda t_run
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    sta tmp2
    lda cam
    lsr a
    lsr a
    clc
    adc tmp2
    BAND 0, 60
    lda cam
    lsr a
    BAND 1, 42
    lda cam
    lsr a
    sta tmp2
    BAND 16, 70
    lda cam
    lsr a
    lsr a
    clc
    adc cam
    BAND 17, 24
    stz a:18*3,x
    ; the water: each ripple slides a pixel or two on its own time
    ldy #0
@l:
    tya
    asl a
    asl a
    asl a
    sta tmp3
    asl a
    asl a
    adc tmp3
    adc t_run
    jsr wave2
    cpy #7
    bcc @far
    asl a                       ; nearer, wider
@far:
    clc
    adc tmp2
    sta a:7,x
    A8
    lda #2
    sta a:6,x
    A16
    inx
    inx
    inx
    iny
    cpy #14
    bne @l
    pla
    sta $4362
    rts

; A = angle -> -1, 0 or 1
wave2:
    and #$00FF
    phx
    tax
    lda f:sine_table,x
    plx
    and #$00FF
    cmp #$0080
    bcs @n
    cmp #70
    lda #0
    adc #0
    rts
@n: cmp #186
    lda #0
    bcs @x
    dec a
@x: rts

; one sprite: q_x, q_y (screen), q_t (tile + attributes). Keeps X.
put16:
    lda q_x
    clc
    adc #15
    cmp #271
    bcs @r
    lda q_y
    clc
    adc #15
    cmp #239
    bcs @r
    ldy oam_idx
    cpy #512
    bcs @r
    lda q_t
    sta oam_buf+2,y
    A8
    lda q_x+1
    and #$01
    ora #$02
    sta q_hi,y
    lda q_y
    sec
    sbc bg1y                    ; sprites rattle with the yard
    xba
    lda q_x
    A16
    sta oam_buf,y
    iny
    iny
    iny
    iny
    sty oam_idx
@r: rts

put8:
    lda q_x
    clc
    adc #7
    cmp #263
    bcs @r
    lda q_y
    clc
    adc #7
    cmp #231
    bcs @r
    ldy oam_idx
    cpy #512
    bcs @r
    lda q_t
    sta oam_buf+2,y
    A8
    lda q_x+1
    and #$01
    sta q_hi,y
    lda q_y
    xba
    lda q_x
    A16
    sta oam_buf,y
    iny
    iny
    iny
    iny
    sty oam_idx
@r: rts

; park the rest, pack the high table (q_hi keeps one byte per sprite, 4 apart)
oam_done:
    ldx oam_idx
    cpx #512
    bcs @pack
    lda #$F000
@p: sta oam_buf,x
    stz q_hi,x
    inx
    inx
    inx
    inx
    cpx #512
    bcc @p
@pack:
    lda oam_idx
    clc
    adc #15
    lsr a
    lsr a
    lsr a
    lsr a
    sta tmp0                    ; groups of four in use
    ldx #0
    ldy #0
    A8
@b:
    cpy tmp0
    bcs @rest
    lda q_hi+12,x
    asl a
    asl a
    ora q_hi+8,x
    asl a
    asl a
    ora q_hi+4,x
    asl a
    asl a
    ora q_hi,x
    sta oam_hi,y
    A16
    txa
    clc
    adc #16
    tax
    A8
    iny
    bra @b
@rest:
    cpy #32
    bcs @x
    lda #0
    sta oam_hi,y
    iny
    bra @rest
@x: A16
    rts

; ------------------------------------------------------------------
draw_penny:
    ; new pose? its tiles go up with this frame's sprites
    lda d_body
    cmp u_body
    beq @nb
    sta u_body
    tax
    ldy bf_table,x
    ldx #VRAM_OBJTILES
    lda #^penny_frames
    jsr send
@nb:
    lda d_head
    bmi @nh
    cmp u_head
    beq @nh
    sta u_head
    tax
    ldy hf_table,x
    ldx #(VRAM_OBJTILES + 32*16)
    lda #^penny_frames
    jsr send
@nh:
    lda p_x
    jsr to_px
    sec
    sbc cam
    sta tmp4                    ; her feet, on screen
    lda p_y
    jsr to_px
    sta tmp5
    ; the shake (nose to tail) really shakes
    lda p_st
    cmp #P_ANTIC
    bne @nshk
    lda p_idle
    cmp #250
    bcc @nshk
    cmp #300
    bcs @nshk
    and #$0002
    dec a
    clc
    adc tmp4
    sta tmp4
@nshk:
    lda #OP0
    sta tmp6
    jsr dog
    ; her shadow, wherever she is above it
    lda p_x
    jsr to_px
    sec
    sbc cam
    sec
    sbc #16
    sta q_x
    lda #193
    sta q_y
    lda p_y
    cmp #160*64
    lda #(288 | OPS)
    bcs @low
    lda #(292 | OPS)
@low:
    sta q_t
    jsr put16
    lda q_x
    clc
    adc #16
    sta q_x
    inc q_t
    inc q_t
    jsr put16
    lda hitstop
    bne @x
    lda t_run
    lsr a
    bcs @x
    ldx #4
@h: lda g_x,x
    sta g_x+2,x
    lda g_y,x
    sta g_y+2,x
    dex
    dex
    bpl @h
    lda p_x
    jsr to_px
    sta g_x
    lda p_y
    jsr to_px
    sta g_y
@x: rts

draw_wake:
    ; a golden wake in zoomies. Three pieces, no more: a scanline shows 34 sprite
    ; tiles, then Penny loses her face. It lies where she has been, not behind the
    ; way she faces, so on a turn it dies down and grows again the other side
    lda z_t
    jeq @x
    lda p_y
    jsr to_px
    sta tmp3
    lda t_run                   ; it ripples: upside down every other four frames
    and #$0004
    beq @f
    lda #$8000
@f: sta tmp5
    lda p_x
    jsr to_px
    tay
    sec
    sbc cam
    sta tmp4
    tya
    ldy #0                      ; Y: 0 she goes right, 1 left
    sec
    sbc g_x+6
    bpl @a
    eor #$FFFF
    inc a
    iny
@a: sta tmp2                    ; how far she has come in the last few frames
    ldx #0
    lda d_head                  ; twirling, her face to it: her head hides the thick end
    bmi @l
    cpy d_flip
    beq @l
    ldx #2
@l:
    lda wake_n,x
    cmp tmp2
    bcs @x
    lda wake_t,x
    ora tmp5
    cpy #0
    bne @left
    sta q_t
    lda tmp4
    sec
    sbc wake_x,x
    bra @s
@left:
    ora #$4000
    sta q_t
    lda tmp4
    clc
    adc wake_x,x
    sec
    sbc #16
@s: sta q_x
    lda g_y,x                   ; it bends the way she came, by half
    clc
    adc tmp3
    lsr a
    sec
    sbc #26
    sta q_y
    phx
    phy
    jsr put16
    ply
    plx
    inx
    inx
    cpx #6
    bne @l
@x: rts
wake_t: .word 300 | OP1, 298 | OP1, 296 | OP1
wake_x: .word 32, 48, 64
wake_n: .word 10, 18, 26

; frame record Y, data in bank A, to VRAM X: top halves, then bottom halves a row down
send:
    A8
    sta ptr0+2
    A16
    lda a:$0000,y
    sta ptr0
    lda a:$0002,y
    and #$00FF
    xba
    lsr a
    lsr a                       ; blocks * 64 bytes
    sta tmp0
    A8
    lda #$80
    jsl dma_queue
    A16
    lda ptr0
    clc
    adc tmp0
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

; the whole dog at tmp4, tmp5 in palette tmp6: item, head, body, tail
dog:
    ldx d_body
    ldy bf_table,x
    tyx                         ; X = body record
    phx
    lda d_head
    bpl @hd
    jmp @body
@hd:
    ; the neck joint
    SB {a:$0003,x}
    ldy d_flip
    beq @r1
    eor #$FFFF
    inc a
@r1:
    clc
    adc tmp4
    sta hj_x
    SB {a:$0004,x}
    clc
    adc tmp5
    sta hj_y
    ldx d_head
    ldy hf_table,x
    tyx
    lda p_carry
    beq @ni
    lda tmp6
    cmp #OP0
    bne @ni
    jsr item
@ni:
    lda hj_x
    sta tmp2
    lda hj_y
    sta tmp3
    lda a:$0002,x
    and #$00FF
    sta tmp0
    txa
    clc
    adc #5
    tax
    jsr face
    jsr blocks
@body:
    plx
    phx
    lda tmp4
    sta tmp2
    lda tmp5
    sta tmp3
    lda a:$0002,x
    and #$00FF
    sta tmp0
    txa
    clc
    adc #7
    tax
    jsr face
    jsr blocks
    plx
    ; the tail wags on its own clock
    lda a:$0005,x
    and #$00FF
    cmp #$0080
    beq @x
    SB {a:$0005,x}
    ldy d_flip
    bne @tl
    sec
    sbc #11
    bra @tx
@tl:
    eor #$FFFF
    inc a
    sec
    sbc #4
@tx:
    clc
    adc tmp4
    sta q_x
    SB {a:$0006,x}
    sec
    sbc #13
    clc
    adc tmp5
    sta q_y
    lda p_wag
    xba
    and #$0007
    tax
    lda wags,x
    and #$00FF
    ora tmp6
    ldy d_flip
    beq @tr
    ora #$4000
@tr:
    sta q_t
    jmp put16
@x: rts
wags: .byte 40, 42, 44, 46, 46, 44, 42, 40

face:
    lda tmp6
    ldy d_flip
    beq @r
    ora #$4000
@r: sta tmp1
    rts

; tmp0 records from X (x, mirrored x, y, tile) round tmp2, tmp3, mirrored if
; the attributes in tmp1 say she faces left ($4000)
blocks:
    ldy oam_idx
    cpy #(512 - 4*8)
    bcs @x
    lda tmp3
    sec
    sbc bg1y                    ; sprites rattle with the yard
    sta tmp3
    bit tmp1
    bvs @left
@r:
    lda a:$0000,x
    clc
    adc tmp2
    sta q_x
    jsr @put
    dec tmp0
    bne @r
    bra @done
@left:
    lda a:$0002,x
    clc
    adc tmp2
    sta q_x
    jsr @put
    dec tmp0
    bne @left
@done:
    sty oam_idx
@x: rts
@put:
    clc
    adc #15
    cmp #271
    bcs @skip
    lda a:$0006,x
    adc tmp1
    sta oam_buf+2,y
    lda a:$0004,x
    adc tmp3
    A8
    xba
    lda q_x+1
    and #$01
    ora #$02
    sta q_hi,y
    lda q_x
    A16
    sta oam_buf,y
    iny
    iny
    iny
    iny
@skip:
    txa
    clc
    adc #8
    tax
    rts

; what she's carrying, in front of her teeth (X = head record)
item:
    SB {a:$0003,x}
    ldy d_flip
    beq @r
    eor #$FFFF
    inc a
@r: clc
    adc hj_x
    sec
    sbc #8
    sta q_x
    SB {a:$0004,x}
    clc
    adc hj_y
    sec
    sbc #3
    sta q_y
    lda p_item
    sta q_t
    jmp put16

; ------------------------------------------------------------------
draw_flies:
    ldx #0
@l:
    lda f_type,x
    jeq @n
    tay
    lda f_x,x
    sec
    sbc cam
    sec
    sbc #8
    sta q_x
    lda f_y,x
    sec
    sbc #8
    sta q_y
    cpy #3
    jcs @more
    cpy #2
    jeq @deer
    ; black flies, and skeeters on the string: every one beats its own wings, and
    ; none of them can keep still
    ldy f_sw,x
    lda s_stun,y
    jne @dizzy
    lda t_run
    lsr a
    stx tmp0
    adc tmp0
    adc tmp0
    pha
    and #$000F
    tay
    lda jit_x,y
    and #$00FF
    clc
    adc q_x
    dec a
    dec a
    sta q_x
    pla
    pha
    lsr a
    clc
    adc tmp0
    and #$000F
    tay
    lda jit_y,y
    and #$00FF
    clc
    adc q_y
    dec a
    dec a
    sta q_y
    pla
    and #$0001
    asl a
    ldy f_sw,x
    pha
    lda s_type,y
    cmp #3
    beq @sk
    pla
    clc
    adc #(FX_BFLY0 | OP1)
    bra @f
@sk:
    pla
    clc
    adc #(FX_SKEET0 | OP1)
@f: ora f_vy,x
@p: sta q_t
    jsr put16
@n: inx
    inx
    cpx #2*NF
    jne @l
    ; the sign for the wasp that's on its way
    lda w_warn
    beq @x
    and #$000F
    cmp #4
    bcc @x
    lda #3
    ldy w_side
    beq @w
    lda #237
@w: sta q_x
    lda #92
    sta q_y
    lda #(FX_SIGN | TOP1)
    sta q_t
    jmp put16
@x: rts
@dizzy:
    lda #(FX_BFLY2 | OP1)
    bra @f
@deer:
    lda t_run
    and #$0002
    clc
    adc #(FX_DEERF0 | OP1)
    ldy f_ph,x
    bne @p
    ora #$4000
    bra @p
@more:
    cpy #6
    bne @wasp
    lda #(FX_BFLY2 | OP1)       ; going down
    ora f_vy,x
    bra @p
@wasp:
    ; two blocks long. A "!" over it whenever her nose gets near
    lda q_x
    sec
    sbc #8
    sta q_x
    lda t_run
    and #$0002
    asl a
    clc
    adc #(FX_WASP0 | OP1)
    ora f_ph,x
    sta q_t
    ldy f_ph,x
    beq @w1
    inc q_t                     ; mirrored: its front half first
    inc q_t
@w1:
    jsr put16
    lda q_x
    clc
    adc #16
    sta q_x
    lda q_t
    eor #$0002
    sta q_t
    lda f_type,x                ; (4 is on its way home)
    cmp #3
    jne @p2
    phx
    jsr put16
    plx
    lda p_x
    jsr to_px
    sec
    sbc f_x,x
    clc
    adc #56
    cmp #112
    jcs @n
    lda p_y
    jsr to_px
    sec
    sbc #30
    sec
    sbc f_y,x
    clc
    adc #46
    cmp #92
    jcs @n
    lda t_run
    and #$0004
    jeq @n
    lda q_x
    sec
    sbc #4
    sta q_x
    lda q_y
    sec
    sbc #9
    sta q_y
    lda #(FX_BANG | TOP1)
    sta q_t
    jsr put8
    jmp @n
@p2:
    jsr put16
    jmp @n
jit_x: .byte 2,3,3,2,1,1,2,4, 3,2,0,1,2,3,2,1
jit_y: .byte 2,1,2,3,3,4,2,1, 1,2,3,2,0,1,2,3

; the big one, 48 x 32
draw_big:
    lda b_st
    jeq @x
    cmp #2
    jeq @x
    lda b_x
    ASR
    ASR
    ASR
    ASR
    sec
    sbc cam
    sec
    sbc #24
    sta tmp2
    lda b_y
    sec
    sbc #17
    sta q_y
    lda b_inv                   ; bitten: she rattles
    cmp #32
    bcc @c
    lda t_run
    and #$0002
    asl a
    dec a
    dec a
    clc
    adc tmp2
    sta tmp2
@c: ldy #OP1
    sty tmp3
    lda t_run
    and #$0002
    beq @w
    lda #6
@w: clc
    adc #FX_BOSS0
    ora tmp3
    ldy b_vx
    bpl @r
    ora #$4000
@r: sta tmp3
    ldy #0
@row:
    phy
    ldx #0
@b:
    lda tmp3
    bit tmp3
    bvs @m
    clc
    adc big_n,x
    bra @q
@m: clc
    adc big_m,x
@q: sta q_t
    lda tmp2
    clc
    adc big_x,x
    sta q_x
    jsr put16
    inx
    inx
    cpx #6
    bne @b
    lda q_y
    clc
    adc #16
    sta q_y
    lda tmp3
    clc
    adc #32
    sta tmp3
    ply
    iny
    cpy #2
    bne @row
@x: rts
big_n: .word 0, 2, 4
big_m: .word 4, 2, 0
big_x: .word 0, 16, 32

; a haze of little ones round every swarm, too small to bother with
draw_gnats:
    ldx #0
@l:
    lda s_type,x
    beq @n
    cmp #3
    beq @n
    ldy #0
@g:
    phy
    tya
    xba
    lsr a
    lsr a
    sta tmp2                    ; 64 apart
    lda #40
    sta tmp1
    lda t_run
    asl a
    adc tmp2
    jsr wave
    clc
    adc s_x,x
    sec
    sbc cam
    sta q_x
    lda #25
    sta tmp1
    lda t_run
    adc tmp2
    asl a
    adc tmp2
    adc t_run
    jsr wave
    clc
    adc s_y,x
    sta q_y
    lda s_oy,x
    ASR
    ASR
    ASR
    ASR
    clc
    adc q_y
    sta q_y
    lda t_run
    lsr a
    and #$0001
    clc
    adc #(FX_FLY0 | OP1)
    sta q_t
    phx
    jsr put8
    plx
    ply
    iny
    cpy #2
    bne @g
@n: inx
    inx
    cpx #2*NS
    jne @l
    rts

; the lights are on
draw_bulbs:
    lda eve
    cmp #NSTAGE-1
    bne @x
    ldx #0
@l:
    lda bulb_x,x
    sec
    sbc cam
    sec
    sbc #4
    sta q_x
    lda bulb_y,x
    sec
    sbc #4
    sta q_y
    txa                         ; amber, red | blue, green
    and #$0004
    beq @w
    lda #$0200
@w: clc
    adc #(FX_HALO | OPW)
    sta q_t
    jsr put8
    inx
    inx
    cpx #2*N_BULB
    bne @l
@x: rts

; an arrow at the edge of the screen for every swarm (or deer fly) off it
draw_arrows:
    lda p_st
    cmp #P_END
    beq @x
    lda t_run
    and #$0010
    beq @x
    ldx #0
@l:
    lda s_type,x
    beq @n
    lda s_x,x
    ldy s_y,x
    jsr arrow
@n: inx
    inx
    cpx #2*NS
    bne @l
    ldx #0
@f:
    lda f_type,x
    cmp #2
    bne @fn
    lda f_x,x
    ldy f_y,x
    jsr arrow
@fn:
    inx
    inx
    cpx #2*NF
    bne @f
    lda b_st
    cmp #1
    bne @x
    lda b_y
    sta q_y
    tay
    lda b_x
    ASR
    ASR
    ASR
    ASR
    jmp arrow
@x: rts
arrow:
    sty q_y
    sec
    sbc cam
    bmi @left
    cmp #256
    bcs @right
    rts
@left:
    lda #4
    sta q_x
    lda #(FX_POINT | TOP1 | $4000)
    bra @s
@right:
    lda #236
    sta q_x
    lda #(FX_POINT | TOP1)
@s: sta q_t
    lda q_y
    sec
    sbc #4
    sta q_y
    jmp put16

; ------------------------------------------------------------------
draw_bits:
    ldx #0
@l:
    ldy a_type,x
    beq @n
    lda bit_pass-1,y
    and #$00FF
    cmp d_pass
    bne @n
    lda a_x,x
    jsr to_px
    sec
    sbc cam
    sec
    sbc #4
    sta q_x
    lda a_y,x
    jsr to_px
    sec
    sbc #4
    sta q_y
    lda a_type,x
    asl a
    tay
    lda bit_tab-2,y
    sta tmp0
    jsr @go
@n: inx
    inx
    cpx #2*NP
    bne @l
    rts
@go:
    jmp (tmp0)
bit_pass: .byte 2, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0
bit_tab: .addr b_dust, b_wing, b_heart, b_spark, b_conf, b_zz, b_note, b_drop, b_clack, b_num, b_word, b_bang, b_red

b_dust:
    lda a_t,x
    lsr a
    lsr a
    lsr a
    clc
    adc #(FX_DUST0 | OP1)
b8: sta q_t
    jmp put8
b_wing:
    txa
    lsr a
    and #1
    clc
    adc #(FX_WING | OP1)
    bra b8
b_heart:
    lda a_t,x                   ; sways as it goes
    lsr a
    lsr a
    lsr a
    and #$0003
    dec a
    clc
    adc q_x
    sta q_x
    lda #(FX_HEART | TOP1)
    bra b8
b_spark:
    lda a_t,x
    cmp #9
    lda #(FX_SPARK0 | TOP1)
    bcc b8
    inc a                       ; (spark1 is next to it)
    bra b8
b_conf:
    lda a_t,x
    lsr a
    lsr a
    and #$0003
    clc
    adc #(FX_CONF0 | TOP1)
    bra b8
b_zz:
    lda #(FX_ZZ | TOP1)
    bra b8
b_note:
    lda #(FX_NOTE | TOP1)
    bra b8
b_drop:
    lda #(FX_DROP | TOP1)
    bra b8
b_bang:
    lda #(FX_BANG | TOP1)
    bra b8
b_clack:
    ; the bite: one quarter, turned over three times
    lda a_t,x
    cmp #4
    lda #(FX_BITE0 | TOP1)
    bcc @s
    lda a_t,x
    cmp #7
    lda #(FX_BITE1 | TOP1)
    bcc @s
    lda #(FX_BITE2 | TOP1)
@s: sta q_t
    lda q_x
    sec
    sbc #12
    sta q_x
    lda q_y
    sec
    sbc #12
    sta q_y
    jsr put16
    lda q_x
    clc
    adc #16
    sta q_x
    lda q_t
    ora #$4000
    sta q_t
    jsr put16
    lda q_y
    clc
    adc #16
    sta q_y
    lda q_t
    ora #$8000
    sta q_t
    jsr put16
    lda q_x
    sec
    sbc #16
    sta q_x
    lda q_t
    and #$BFFF
    sta q_t
    jmp put16
b_word:
    lda q_x
    sec
    sbc #20
    sta q_x
    lda #(FX_CHOMP0 | TOP1)
    sta q_t
    jsr put16
    jsr @nx
    jsr @nx
    rts
@nx:
    lda q_x
    clc
    adc #16
    sta q_x
    inc q_t
    inc q_t
    jmp put16
; +N, up to three digits
b_num:
    lda q_x
    sec
    sbc #10
    sta q_x
    lda #(FX_PLUS | TOP1)
    sta q_t
    lda #(FX_NUM0 | TOP1)
b_digits:
    sta tmp5
    jsr put8
    lda a_vx,x
    sta WRDIVL
    A8
    lda #100
    sta WRDIVB
    A16
    nop
    nop
    nop
    nop
    nop
    nop
    lda RDDIVL
    sta tmp1
    lda RDMPYL
    sta WRDIVL
    A8
    lda #10
    sta WRDIVB
    A16
    nop
    nop
    nop
    nop
    nop
    nop
    lda RDDIVL
    sta tmp2
    lda RDMPYL
    sta tmp3
    lda tmp1
    beq @t
    jsr @d
    lda tmp2
    bra @t2
@t: lda tmp2
    beq @o
@t2: jsr @d
@o: lda tmp3
@d:
    clc
    adc tmp5
    sta q_t
    lda q_x
    clc
    adc #6
    sta q_x
    jmp put8
; -N, on a red tab
b_red:
    lda q_x
    sec
    sbc #10
    sta q_x
    lda #(FX_RED10 | TOP1)
    sta q_t
    lda #(FX_RED0 | TOP1)
    jsr b_digits
    lda #(FX_RED11 | TOP1)      ; its right-hand end
    sta q_t
    lda q_x
    clc
    adc #6
    sta q_x
    jmp put8

; ------------------------------------------------------------------
; sprite n of the fire at dx, dy from its corner: tmp0 = x and, a byte up, minus the rattle. Y = oam_idx
.macro FIRE_PART n, dx, dy, tile
    lda tmp0
    clc
    adc #.loword((FIRE_Y + (dy)) * 256 + (dx))
    sta oam_buf+n*4,y
    lda #(tile)
    sta oam_buf+n*4+2,y
.endmacro

draw_props:
    lda fris_st
    cmp #2
    bne @nf
    lda fris_x
    jsr to_px
    sec
    sbc cam
    sec
    sbc #8
    sta q_x
    lda fris_y
    jsr to_px
    sec
    sbc #8
    sta q_y
    lda t_run
    and #$0004
    lsr a
    clc
    adc #(FX_FRIS0 | OP1)
    sta q_t
    jsr put16
@nf:
    lda dogs
    beq @nd
    lda #(HOTDOG_X - 8)
    sec
    sbc cam
    sta q_x
    lda #(HOTDOG_Y - 3)
    sta q_y
    lda #(FX_PLATE | OP1)
    sta q_t
    jsr put16
@nd:
    ; the fire: a frame every five, sent up on its own beat (never on top of her tiles) while it's in view
    lda #(FIRE_X)
    sec
    sbc cam
    cmp #256
    bcc @lit
    cmp #($10000 - 24)          ; (16 of fire, 8 of light)
    bcs @lit
    rts
@lit:
    sta fire_sx
    lda t_run
    sec
    sbc fire_at
    cmp #5
    bcc @burn
    lda dmaq_len                ; (not on a frame that's busy already)
    bne @burn
    lda t_run
    sta fire_at
    lda fire_k
    inc a
    cmp #NFLAME
    bcc @k
    lda #0
@k: sta fire_k
    asl a
    tay
    lda fire_up,y
    sta ptr0
    lda #96
    sta tmp0
    ldx #(VRAM_OBJTILES + FX_FIRE*16)
    jsr @half
    lda ptr0
    clc
    adc #96
    sta ptr0
    ldx #(VRAM_OBJTILES + (FX_FIRE + 16)*16)
    jsr @half
@burn:
    lda fire_sx                 ; all of it on screen, as a rule: then it's quick
    sec
    sbc #8
    cmp #(256 - 32)
    jcs @edge
    ldy oam_idx
    cpy #(512 - 7*4 + 1)
    jcs @edge
    lda bg1y                    ; (it rattles with the yard)
    xba
    and #$FF00
    sta tmp0
    lda fire_sx
    sec
    sbc tmp0
    sta tmp0
    ; its tips, the rest of it; its light, beside it and under it
    FIRE_PART 0, 0, 0, FX_FIRE + 2 + OP1
    FIRE_PART 1, 8, 0, FX_FIRE + 18 + OP1
    FIRE_PART 2, 0, 8, FX_FIRE + OP1
    FIRE_PART 3, -8, 16, FX_GLOW + OPW
    FIRE_PART 4, 16, 16, FX_GLOW + OPW + $4000
    FIRE_PART 5, 0, 24, FX_GLOW + 1 + OPW
    FIRE_PART 6, 8, 24, FX_GLOW + 1 + OPW + $4000
    lda #0
    .repeat 7, i
    .if i <> 2
    sta q_hi+i*4,y
    .endif
    .endrepeat
    lda #2                      ; (a big one)
    sta q_hi+2*4,y
    tya
    clc
    adc #(7*4)
    sta oam_idx
    rts
@edge:
    lda #(FX_FIRE + 2 + OP1)
    ldx #0
    ldy #FIRE_Y
    jsr @put8
    lda #(FX_FIRE + 18 + OP1)
    ldx #8
    ldy #FIRE_Y
    jsr @put8
    lda #(FX_FIRE + OP1)
    sta q_t
    lda fire_sx
    sta q_x
    lda #(FIRE_Y + 8)
    sta q_y
    jsr put16
    lda #(FX_GLOW + OPW)
    ldx #.loword(-8)
    ldy #(FIRE_Y + 16)
    jsr @put8
    lda #(FX_GLOW + OPW + $4000)
    ldx #16
    ldy #(FIRE_Y + 16)
    jsr @put8
    lda #(FX_GLOW + 1 + OPW)
    ldx #0
    ldy #(FIRE_Y + 24)
    jsr @put8
    lda #(FX_GLOW + 1 + OPW + $4000)
    ldx #8
    ldy #(FIRE_Y + 24)
@put8:
    sta q_t
    tya
    sec
    sbc bg1y
    sta q_y
    txa
    clc
    adc fire_sx
    sta q_x
    jmp put8
@half:
    A8
    lda #^penny_fire
    sta ptr0+2
    lda #$80
    jsl dma_queue
    A16
    rts
fire_up:
    .repeat NFLAME, i
    .addr .loword(penny_fire + i*192)
    .endrepeat

; heads and arms stream in, one friend a frame; legs stay where they are
draw_friends:
    ldx #0
@u:
    lda fr_pose,x
    ora #$0100
    cmp fr_up,x
    bne @new
    inx
    inx
    cpx #6
    bne @u
    bra @draw
@new:
    sta fr_up,x
    txa
    bne @bod
    jsr head_send               ; the good chair's: their head comes too
    ldx #0
@bod:
    jsr fr_rec                  ; Y = the pose's record
    txa
    xba                         ; a row pair is $200 words
    clc
    adc #(VRAM_OBJTILES + 160*16)
    tax
    lda #^FR_WRAM
    jsr send
@draw:
    ldx #0
@l:
    phx
    lda fr_x,x
    sec
    sbc cam
    sta tmp2
    clc
    adc #40
    cmp #336
    bcs @n
    lda fr_y,x
    sta tmp3
    sta tmp4
    lda #$2400                  ; palette 2, all three
    ldy fr_l,x
    beq @r
    ora #$4000
@r: sta tmp5
    ; breathing, or bouncing in the seat
    txa
    asl a
    asl a
    asl a
    asl a
    adc t_run
    ldy fr_pose,x
    cpy #8
    beq @bounce
    and #$0040
    beq @up
    inc tmp3
    bra @up
@bounce:
    and #$0008
    beq @up
    dec tmp3
    dec tmp3
@up:
    lda fr_up,x                 ; (draw what's in VRAM, not what's wanted)
    beq @legs
    jsr fr_was
    txa
    asl a
    asl a
    asl a
    asl a                       ; 32 tiles a friend
    adc #160
    ora tmp5
    sta tmp1
    phx
    txa
    bne @one
    jsr good_chair
    bra @did
@one:
    tyx
    lda a:$0002,x
    sta tmp0
    inx
    inx
    inx
    inx
    jsr blocks
@did:
    plx
@legs:
    lda tmp4
    sta tmp3
    lda tmp5
    sta tmp1
    ldy fl_table,x
    tyx
    lda a:$0000,x
    sta tmp0
    inx
    inx
    jsr blocks
@n: plx
    inx
    inx
    cpx #6
    jne @l
    rts

; fr_pose's head for whoever's up, straight from ROM: the top halves, then the bottoms
head_send:
    lda fr_pose
    lsr a
    clc
    adc fr_pose                 ; 3 bytes a pose
    adc h_who
    tax
    lda fr_heads,x
    sta ptr0
    lda fr_heads+2,x
    and #$00FF
    sta ptr0+2
    lda [ptr0]
    and #$00FF
    asl a
    sta hd_n
    ldy #1
    ldx #0
@l:
    lda [ptr0],y
    sta hd_xy,x
    iny
    iny
    inx
    inx
    cpx hd_n
    bcc @l
    tya
    clc
    adc ptr0
    sta ptr0
    lda hd_n
    asl a
    asl a
    asl a
    asl a
    asl a
    sta tmp0
    A8
    ldx #(VRAM_OBJTILES + HEAD_AT*16)
    lda #$80
    jsl dma_queue
    A16
    lda ptr0
    clc
    adc tmp0
    sta ptr0
    A8
    ldx #(VRAM_OBJTILES + (HEAD_AT + 16)*16)
    lda #$80
    jsl dma_queue
    A16
    rts

; Y = the record of whoever's up: the arm that's in front of their face, their head, the rest
good_chair:
    lda tmp3
    sta hd_y
    lda a:$0002,y
    sta hd_rest
    tya
    clc
    adc #4
    tax
    lda fr_up
    and #$00FF
    tay
    lda fr_front,y
    beq @h
    sta tmp0
    eor #$FFFF
    sec
    adc hd_rest
    sta hd_rest
    phy
    jsr blocks
    ply
@h:
    phx
    lda fr_pinx,y
    clc
    adc tmp2
    sta tmp0
    lda fr_piny,y
    clc
    adc hd_y
    sec
    sbc bg1y                    ; (rattles with the yard, like the rest)
    sta tmp3
    ldy oam_idx
    cpy #(512 - 4*8)
    bcs @nh
    ldx #0
@l:
    lda hd_xy,x
    and #$00FF
    eor #$0080
    sec
    sbc #$0080
    clc
    adc tmp0
    sta q_x
    clc
    adc #15
    cmp #271
    bcs @n
    txa
    ora #($2000 | 3 << 9 | HEAD_AT)
    sta oam_buf+2,y
    lda hd_xy+1,x
    adc tmp3
    A8
    xba
    lda q_x+1
    and #$01
    ora #$02
    sta q_hi,y
    lda q_x
    A16
    sta oam_buf,y
    iny
    iny
    iny
    iny
@n:
    inx
    inx
    cpx hd_n
    bcc @l
    sty oam_idx
@nh:
    plx
    lda hd_y
    sta tmp3
    lda hd_rest
    sta tmp0
    jmp blocks

; Y = the record of friend X's pose (wanted, or the one that's up). Keeps X
fr_was:
    lda fr_up,x
    and #$00FF
    bra fr_get
fr_rec:
    lda fr_pose,x
fr_get:
    sta tmp0                    ; the table: friend * 5 + pose, words
    phx
    txa
    asl a
    asl a
    sta tmp1
    txa
    clc
    adc tmp1
    adc tmp0
    tax
    ldy fr_table,x
    plx
    rts

; ------------------------------------------------------------------
; the HUD: TIME 42   1240   X6 [combo clock]  / ZOOMIES [meter]
.a8
hud_static:
    PRINT 1, 1, TP_WHITE, str_time
    PRINT 1, 2, TP_WHITE, str_zlab
    PRINT 21, 1, TP_WHITE, str_pts
    rts

wipe_row:
    ldx #(CO_ROW*32)
    jsl txt_strip_off
    rts

hud:
    ; the callout
    A16
    lda co_new                  ; (a frame late: what it's about has made this one busy)
    beq @tick
    dec co_new
    bne @tick
    A8
    ldx co_ptr
    stx ptr0
    phk
    pla
    sta ptr0+2
    ldx #(CO_ROW*32)
    lda co_pal
    jsl txt_strip
    A16
    bra @time
@tick:
    lda co_t
    beq @time
    dec co_t
    bne @time
    A8
    jsr wipe_row
    A16
@time:
    lda t_left
    clc
    adc #59
    ldx #60
    jsr div8
    cmp h_time
    beq @pts
    sta h_time
    sta tmp1
    A8
    ldx #(1*32 + 6)
    ldy #2
    lda h_time
    cmp #11
    lda #($20 | (TP_WHITE << 2))
    bcs @tc
    lda h_time                  ; the last ten: red, and a tick
    beq @tr
    SFX SFX_TICK
@tr:
    lda #($20 | (TP_RED << 2))
@tc:
    jsl txt_num
    A16
@pts:
    jsr total
    cmp h_pts
    beq @mult
    tax                         ; (digits are dear: every other frame)
    lda t_run
    lsr a
    bcs @mult
    txa
    sta h_pts
    sta tmp1
    A8
    ldx #(1*32 + 27)
    ldy #4
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_num
    A16
@mult:
    lda combo
    cmp h_mult
    beq @bar
    sta h_mult
    A8
    asl a
    TAXB
    A16
    lda mult_str,x
    sta ptr0
    lda combo
    lsr a
    tax
    A8
    phk
    pla
    sta ptr0+2
    lda mult_col,x
    ldx #(2*32 + 24)
    jsl txt_print
    A16
@bar:
    ; quarters of a cell left on the clock: 4 cells
    lda combo_t
    beq @bz
    asl a
    asl a
    asl a
    asl a
    ldx combo_w
    jsr div8
    inc a
    cmp #17
    bcc @bz
    lda #16
@bz:
    cmp h_bar
    beq @zoom
    sta h_bar
    A8
    lda h_bar
    bne @bb
    phk                         ; no combo: no bar
    pla
    sta ptr0+2
    ldx #.loword(str_nobar)
    stx ptr0
    ldx #(2*32 + 27)
    lda #$20
    jsl txt_print
    bra @bd
@bb:
    ldy #4
    ldx #(2*32 + 27)
    lda #($20 | (TP_YELLOW << 2))
    jsr meter
@bd:
    A16
@zoom:
    lda z_t
    beq @zm
    ldx #10                     ; it drains while she's at it
    bra @zd
@zm:
    lda z_m
    ldx #(ZOOM_FULL / 32)
@zd:
    jsr div8
    cmp #33
    bcc @zc
    lda #32
@zc:
    cmp h_zoom
    beq @x
    sta h_zoom
    A8
    ldy #8
    ldx #(2*32 + 9)
    lda #($20 | (TP_PINK << 2))
    jsr meter
@x: A8
    rts

.a16
; A16 / X (1-255) -> A
div8:
    sta WRDIVL
    txa
    A8
    sta WRDIVB
    A16
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    lda RDDIVL
    rts
.a8

; a bar of Y cells at X, attr A, showing h_bar (4 cells) or h_zoom (8) quarters
meter:
    sta tmp5
    sty tmp4
    ldy h_bar
    lda tmp4
    cmp #8
    bne @q
    ldy h_zoom
@q: sty tmp3                    ; quarters to show
@l:
    lda tmp3
    cmp #5
    bcc @some
    lda #4
@some:
    clc
    adc #TXT_METER
    sta tmp2
    lda tmp3
    sec
    sbc #4
    bcs @k
    lda #0
@k: sta tmp3
    lda tmp5
    jsl txt_char
    inx
    dec tmp4
    bne @l
    rts

mult_str: .addr str_x0, str_x1, str_x2, str_x3, str_x4, str_x5, str_x6, str_x7, str_x8
mult_col: .byte $20 | (TP_WHITE << 2), $20 | (TP_WHITE << 2), $20 | (TP_YELLOW << 2), $20 | (TP_YELLOW << 2), $20 | (TP_YELLOW << 2)

; ------------------------------------------------------------------
; the card's sums
tally:
    A16
    ldx #8
    lda #0
@s: clc
    adc styl,x
    dex
    dex
    bpl @s
    sta ev_break+2
    clc
    adc base
    sta tmp0
    lda base
    sta ev_break
    lda pen
    sta ev_break+4
    lda tmp0
    sec
    sbc pen
    bcs @ok
    lda #0
@ok:
    cmp #10000
    bcc @cap
    lda #9999
@cap:
    sta ev_score
    ldx #8
@c: lda styl,x
    sta ev_style,x
    dex
    dex
    bpl @c
    lda n_fly
    sta ev_stat
    lda best
    sta ev_stat+2
    lda n_sting
    sta ev_stat+4
    lda n_deer
    sta ev_stat+6
    lda e_kind
    bne @f
    lda n_fly                   ; a whole minute and not one fly
    ora n_deer
    bne @fin
    lda #FAIL_TIME
    bra @f
@fin:
    lda #0
@f: A8
    sta ev_fail
    rts

str_time:     .byte "TIME", 0
str_pts:      .byte "SCORE", 0
str_zlab:     .byte "ZOOMIES", 0
str_x0:       .byte "  ", 0
str_x1:       .byte "X1", 0
str_x2:       .byte "X2", 0
str_x3:       .byte "X3", 0
str_x4:       .byte "X4", 0
str_x5:       .byte "X5", 0
str_x6:       .byte "X6", 0
str_x7:       .byte "X7", 0
str_x8:       .byte "X8", 0
str_c0:       .byte "RUN TO THOSE FLIES, PENNY!", 0
str_c1:       .byte "A: CHOMP!", 0
str_cb:       .byte "B: JUMP!", 0
str_c2:       .byte "B: JUMP, THEN A: CHOMP!", 0
str_nobar:    .byte "    ", 0
str_tearly:   .byte "TOO EARLY! LET IT COME", 0
str_tlate:    .byte "TOO LATE! IT'S PAST HER", 0
str_thigh:    .byte "OVER HER NOSE! UP + A", 0
str_tjump:    .byte "SO CLOSE! JUMP FOR IT", 0
str_tlow:     .byte "IT WENT UNDER HER", 0
str_wasp:     .byte "WASP COMING! DON'T BITE IT!", 0
str_big:      .byte "HERE COMES THE BIG ONE!", 0
str_b4:       .byte "FOUR MORE BITES!", 0
str_b3:       .byte "THREE MORE BITES!", 0
str_b2:       .byte "TWO MORE BITES!", 0
str_b1:       .byte "ONE MORE BITE!", 0
str_down:     .byte "PENNY GOT THE BIG ONE!", 0
str_deerhere: .byte "DEER FLY! GET IT, PENNY!", 0
str_good:     .byte "GOOD GIRL! ALL GONE!", 0
str_atta:     .byte "THAT'S MY DOG!", 0
str_gotem:    .byte "NOT ONE LEFT!", 0
str_clean:    .byte "PENNY FOR MAYOR!", 0
str_mouthful: .byte "WHAT A MOUTHFUL!", 0
str_fire:     .byte "SHE'S ON FIRE!", 0
str_deer:     .byte "DEER FLY DOWN!", 0
str_bee:      .byte "EVEN THE WASP!", 0
str_sting1:   .byte "SPICY FLY! NOT THAT ONE!", 0
str_sting:    .byte "SPICY FLY! POOR SNOOT!", 0
str_zoom:     .byte "Z O O M I E S !", 0
str_fetch:    .byte "PENNY! FETCH!", 0
str_frisbee:  .byte "FRISBEE! WHAT A CATCH!", 0
str_hotdog:   .byte "HOT DOG HEIST!", 0
str_bark:     .byte "WOOF! THEY FROZE!", 0
str_scratch:  .byte "GOOD SIT. CHIN SCRATCH!", 0
str_roll:     .byte "WHO'S A GOOD GIRL?", 0
str_end:      .byte "GOOD GIRL, PENNY!", 0
str_lap:      .byte "AW, PENNY. LAP TIME.", 0
str_nap:      .byte "SHH. SHE'S DREAMING OF FLIES", 0
