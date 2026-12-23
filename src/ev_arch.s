; MEADOW ARCHERY: the dandelion field, seen over the archer's shoulder.
;
; 3 rounds (ends, to an archer) of 3 arrows. The D-pad floats the pin (inertia plus a slow sway), A held
; draws the bow (the ring closes, the breath steadies, and after about two seconds
; the arms start to shake), A released looses. The arrow lands exactly where the
; pin was at that frame, plus: an underdrawn bow drops it short, the wind carries
; it (one chevron = one ring), and the target may have moved on by then.
;   END 1 near target, still air.  END 2 far target, wind (the third arrow gusts).
;   END 3 the target rides across the field behind an ATV: lead it.
; Score: rings 300 / 200 / 120 / 60 / foam 10 = base. Style: bullseyes in a row
; +50 more each (to +200), three in one end +200, a gold in the wind +100, any hit
; on the moving target +50 (gold +150), your own arrow split +500 (ROBIN HOOD), and
; the things nobody told you to shoot (once each; they keep the streak going). Lost arrows cost 25, the goose and the driver 100.
; Positions are signed 1/16 px words on the screen, unless they say 8.8.
.p816
.smart -
.include "globals.inc"
.import p_try, p_best
.include "screens.inc"

.import trick_seen
.import player_who, head_palette

.segment "GFX_ARCH"
arch_tiles:  .incbin "arch_tiles.bin"
arch_tiles_end:
.segment "GFX2_ARCH"
arch_men:    .incbin "arch_men.bin"
arch_spr_pal: .incbin "arch_spr_pal.bin"
arch_tgt:    .incbin "arch_tgt.bin"
arch_cloud:  .incbin "arch_cloud.bin", 0, 192
arch_cloud2: .incbin "arch_cloud.bin", 192

.segment "GFX3_ARCH"
arch_men2:   .incbin "arch_men2.bin"
arch_spr:    .incbin "arch_spr.bin", 0, 512
arch_spr2:   .incbin "arch_spr.bin", 512
arch_spr_end:
arch_sprN:   .incbin "arch_sprN.bin"
arch_sprB:   .incbin "arch_sprB.bin"
arch_flag:   .incbin "arch_flag.bin"
arch_bg2:    .incbin "arch_bg2.bin"
; everybody's heads (pack_heads in tools/art_arch.py): in the three banks kept for them and wherever else there was room
arch_heads3: .incbin "arch_heads3.bin"
.segment "GFX2_ARCH"
arch_heads4: .incbin "arch_heads4.bin"
.segment "HEAD0_ARCH"
arch_heads0: .incbin "arch_heads0.bin"
.segment "HEAD1_ARCH"
arch_heads1: .incbin "arch_heads1.bin"
.segment "HEAD2_ARCH"
arch_heads2: .incbin "arch_heads2.bin"

.segment "EV_ARCH"
arch_pal:    .incbin "arch_pal.bin"
arch_crew:   .incbin "arch_crew.bin"
arch_heads5: .incbin "arch_heads5.bin"
.include "arch_art.inc"

; ---- states ----
S_AIM   = 0
S_DRAW  = 1
S_FLY   = 2
S_HIT   = 3
S_TOW   = 4             ; the little ATV tows the target away
S_BRING = 5             ; ...and brings the next one
S_OVER  = 6
S_DONE  = 7

TOW_LOOK = 70           ; frames of the first tow before it can be hurried
FULL    = 40            ; frames to full draw
SHAKE   = 130           ; ...the arms start to go
GIVEUP  = 262           ; ...and give out
TAP     = 13            ; shorter than this is a tap: he starts to draw and eases off
TAPS    = 4             ; ...and the fourth in a row slips off the fingers: a weak arrow teaches it
READ    = 80            ; ...once HOLD A has been up long enough to read
WEAK    = 14            ; ...drawn this far
EASE    = 24            ; frames of that half-draw
FIRM    = 30            ; let go sooner than this and it drops: say why
PLATE_T = 80            ; HOLD A stays up this long
SKIP    = 6             ; hurrying a tow: turns of it a frame
CLOCK   = 60*60         ; aiming time for the whole quiver
IDLE    = 12*60
SURPRISE = 600          ; the pie, the can... about what the gold it could have been is worth, late in a streak
NPART   = 14            ; particles
POP_TOP = 77            ; as high as points float (their middle): the callouts' board ends at 72
INSET_Y = 98            ; the close-up's middle, under it too
AX0     = 146           ; the archer's cell on the screen
AY0     = 114
BOWX    = (164*16)      ; the point of the arrow at full draw
BOWY    = (147*16)
SHROWS  = 24            ; the shadow: rows of two lines, from line 128
LOOK_T  = 10            ; frames of turning to look round
KNEEL   = 32            ; end 3: down on one knee, out of the ATV's way

; ---- variables ----
_vo .set 0
.macro VAR name, size
    name = ev_ram + _vo
    _vo .set _vo + size
.endmacro
    VAR st, 2
    VAR st_t, 2             ; frames in this state
    VAR st_len, 2           ; S_HIT: how long this result stays
    VAR end_n, 2            ; end 0-2
    VAR shot, 2             ; arrows loosed 0-9
    VAR aimx, 2             ; 8.8
    VAR aimy, 2
    VAR avx, 2              ; 8.8 signed
    VAR avy, 2
    VAR ph1, 2              ; sway phases
    VAR ph2, 2
    VAR ph3, 2
    VAR ph4, 2
    VAR amp, 2              ; sway amplitude, 1/8 px, 8.8
    VAR draw_t, 2           ; frames of draw
    VAR px, 2               ; the pin, 1/16 px
    VAR py, 2
    VAR ex, 2               ; where the arrow comes down
    VAR ey, 2
    VAR f_ax, 2             ; flight: where it was aimed
    VAR f_ay, 2
    VAR f_w, 2              ; ...wind drift, drop
    VAR f_d, 2
    VAR f_u, 2              ; ...how far along, 8.8, 0-64
    VAR f_x, 2              ; ...drawn at
    VAR f_y, 2
    VAR f_slow, 2           ; 1 = the close-up is on this shot
    VAR tx, 2               ; bullseye
    VAR ty, 2
    VAR tdir, 2             ; 1 / -1
    VAR tv, 2               ; speed
    VAR tkind, 2            ; T_NEAR / T_FAR / T_TOW, times 2
    VAR twait, 2
    VAR tshk, 2
    VAR wind, 2             ; signed, 16 = one chevron
    VAR fwind, 2            ; the flag's idea of it: a cloth takes its time
    VAR wgust, 2            ; gust phase
    VAR wshown, 2
    VAR a_dx, 6             ; stuck arrows, off the bullseye
    VAR a_dy, 6
    VAR a_t, 6              ; quiver
    VAR a_n, 2
    VAR g_x, 6              ; arrows in the grass
    VAR g_y, 6
    VAR g_n, 2
    VAR res, 9              ; each arrow's result: 0 to come, 1-5 zone, 6 lost, 7 surprise
    VAR streak, 1
    VAR egold, 2            ; golds this end
    VAR ehit, 2             ; hits this end
    VAR n_bull, 2
    VAR n_lost, 2
    VAR n_on, 2
    VAR n_wow, 2            ; surprises found
    VAR s_base, 2
    VAR s_bonus, 2
    VAR s_pen, 2
    VAR s_sty, 10
    VAR s_now, 2            ; the score as the HUD should show it
    VAR s_disp, 2           ; ...and as it does (rolls up)
    VAR clk, 2
    VAR idle, 2
    VAR n_tap, 2            ; taps in a row
    VAR tap_t, 2            ; ...and frames since the first of them
    VAR half_t, 2           ; frames left of easing off a half-draw
    VAR held_t, 2           ; A has been down since before he was ready
    VAR weak, 2             ; this arrow was let go too soon
    VAR plate_t, 2          ; HOLD A is up
    VAR plate_d, 2          ; ...1 = still to be drawn
    VAR quick, 2            ; the tow is being hurried along
    VAR quick_n, 2
    VAR seen_tow, 2         ; 1 = this player's room has seen one
    VAR nite, 2             ; the night's draw: see winds_n
    VAR over, 2             ; 1 = the end condition is met
    VAR hud_d, 2            ; HUD redraw flags: 1 score 2 pips 4 wind 8 end/time
    VAR say_p, 2            ; callouts waiting to be printed: line 1, line 2
    VAR say_a, 2
    VAR sub_p, 2
    VAR sub_n, 2            ; points after line 2 (0 = none)
    VAR m_t, 2              ; callout frames left
    VAR c_now, 2            ; coach line up
    VAR taught, 2           ; bit 0 drew, 1 loosed, 2 hit in the wind, 3 hit the mover, 4 shook
    VAR a_cur, 2            ; archer frame in VRAM
    VAR a_want, 2
    VAR h_who, 2            ; whoever is up: where their heads start in ar_heads
    VAR h_cur, 2            ; the look in VRAM (LK_...)
    VAR h_want, 2
    VAR h_turn, 2           ; how far they've turned to look at us, 0-LOOK_T
    VAR hd_n, 2             ; its blocks, twice over; where each goes, off the neck
    VAR hd_xy, 16
    VAR p_cur, 2            ; lawn chair friend
    VAR p_t, 2
    VAR p_cheer, 2
    VAR q_cur, 2            ; the finder
    VAR q_on, 2
    VAR q_x, 2
    VAR q_to, 2
    VAR q_t, 2
    VAR goo_on, 2           ; goose: 0 none 1 strolling 2 furious 3 leaving
    VAR goo_x, 2
    VAR goo_t, 2
    VAR bal_on, 2
    VAR bal_x, 2
    VAR bal_y, 2
    VAR bal_t, 2            ; burst
    VAR cl_on, 2
    VAR cl_x, 2
    VAR cl_t, 2             ; since it was hit
    VAR can_on, 2           ; 1 on the post, 2 gone
    VAR pie_on, 2           ; 1 on the stump, 2 splat
    VAR k_on, 2             ; little ATV: 0 none 1 working 2 driving off
    VAR k_x, 2
    VAR k_y, 2
    VAR k_v, 2
    VAR k_ph, 2
    VAR drv_t, 2            ; the big ATV's driver: duck frames
    VAR drv_w, 2
    VAR hey_t, 2            ; HEY! bubble
    VAR hey_x, 2
    VAR hey_y, 2
    VAR pop_v, 2            ; floating score
    VAR pop_x, 2
    VAR pop_y, 2
    VAR pop_t, 2
    VAR in_t, 2             ; close-up: frames up (0 = off)
    VAR in_x, 2
    VAR in_y, 2
    VAR p_dx, 2             ; predicted landing off the bullseye
    VAR p_dy, 2
    VAR rob, 2              ; this shot split an arrow
    VAR shake, 2
    VAR ret_c, 2            ; reticle colour as last set
    VAR fluff_t, 2
    VAR swap_n, 2           ; sprite tiles on their way in: kilobytes left, from, to
    VAR swap_s, 2
    VAR swap_d, 2
    VAR low, 2              ; how far down the archer is, pixels
    VAR swapped, 2          ; 1 = the ATV's tiles are in
    VAR tick, 2             ; frames of play (animation clock)
    VAR z_i, 2              ; scratch
    VAR z_a, 2
    VAR z_b, 2
    VAR z_c, 2
    VAR z_d, 2
    VAR z_e, 2
    VAR z_m, 2
    VAR sub_v, 2
    VAR sub_s, 2
    VAR m_ex, 2
    VAR m_fl, 2             ; mspr: $40 = mirrored
    VAR oam_was, 2          ; sprites used last frame
    VAR pt_ms, NPART*2      ; particles: metasprite (0 = free), 1/16 px, speeds, gravity, life
    VAR pt_x, NPART*2
    VAR pt_y, NPART*2
    VAR pt_vx, NPART*2
    VAR pt_vy, NPART*2
    VAR pt_g, NPART*2
    VAR pt_t, NPART*2
    VAR h_tab, 32           ; HDMA: BG2 scroll by band (the pond)
    VAR b1_tab, 32          ; ...BG1 scroll: clouds, nothing, the target. Two of them, turn about
    VAR b1_n, 2             ; ...the one being written, 0 / 16
    VAR drift, 2            ; ...how far the clouds have come, 8.8
    VAR sh_x, 2             ; the shadow of a cloud on the field: its middle, 8.8 in 0-SHW
    VAR sh_tab, 82          ; HDMA: window 1 by lines, dimmer inside it
    VAR f_cur, 2            ; flag frame in VRAM
    VAR f_ph, 2
    VAR f_side, 2           ; 1 = that frame flies to the left
    VAR sbuf, 32            ; a line with its points on the end
    VAR sub_l, 2            ; the longer line's length
    VAR say_w, 2            ; the callout goes up in steps: 0 wait, 1 measure, 2 its board, 3 line 1, 4 line 2
    VAR say_b, 2            ; 1 = it's on the big board
    VAR wash_on, 2          ; 1 = somebody's laundry has been shot already
    VAR in_h, 2             ; where the close-up sits
    VAR a_low, 2            ; frames left of lowering the bow
    VAR in_out, 2           ; the close-up is leaving
    VAR win_x, 2            ; the broken window, 0 = none yet
    VAR blk, 312            ; target block being laid out
    VAR hi_v, 512           ; mspr: OAM high bits by slot, 4 apart

.assert _vo <= 2048, error, "ev_ram"

.a8
.i16
; ==================================================================
ev_arch:
    ENTER_BANK
    jsr load
    jsr end_begin
    jsr new_aim
    jsl oam_clear
    jsl wait_frame          ; (the text map goes first)
    jsr archer_pose         ; everybody in their places before the lights go up, so
    jsl wait_frame          ; nothing arrives when the count is over
    jsr friends
    jsr camera
    jsr draw
    jsl wait_frame
    jsr flag_run
    jsr draw
    jsr scroll_go
    jsl wait_frame
    jsl event_card
    jsr hud_full
    inc tick                ; (the score only goes up on the odd ones)
    jsr hud
    dec tick
    jsl event_countdown
    lda #SONG_ARCH
    jsl music_play
@loop:
    jsl wait_frame
    lda st
    cmp #S_DONE
    beq @end
    lda ev_giveup
    beq @go
    lda st
    cmp #S_OVER             ; the quiver was empty already: the real result
    bcs @end
    jsl music_stop
    jsr tally
    lda #$03
    bra @fail
@go:
    jsr update
    jsr hud                 ; the text map and a stance never share a blank, so the
    jsr friends             ; text goes first and whoever moves can see it coming
    jsr archer_pose
    jsr flag_run
    jsr draw
    jsr scroll_go
    jmp @loop
@end:
    jsl music_stop
    jsr tally
    lda over                ; 0 finished, or the ev_fail it ended with
@fail:
    sta ev_fail
    jsl score_card          ; (it hides the HUD and the sprites itself)
    jsl hdma_off
    lda #$E0
    sta COLDATA
    plb
    rtl

; ev_* results from the running sums
tally:
    A16
    lda s_base
    sta ev_break
    lda s_bonus
    sta ev_break+2
    clc
    adc s_base
    sta z_a
    lda s_pen
    cmp z_a
    bcc @p
    lda z_a                 ; never below 0
@p:
    sta ev_break+4
    lda z_a
    sec
    sbc ev_break+4
    sta ev_score
    ldx #$0000
@s:
    lda s_sty,x
    sta ev_style,x
    inx
    inx
    cpx #10
    bne @s
    lda n_bull
    sta ev_stat
    lda n_lost
    sta ev_stat+2
    lda n_on
    sta ev_stat+4
    lda shot
    sta ev_stat+6
    A8
    rts

; ------------------------------------------------------------------
load:
    jsl ppu_off
    jsl set_mode1_defaults
    jsl load_text_gfx
    VLOAD VRAM_BGTILES, arch_tiles, (arch_tiles_end - arch_tiles)
    VLOAD VRAM_BG2MAP, arch_bg2, 2048
    VLOAD VRAM_BG2MAP + $400, arch_bg2, 2048
    VLOAD VRAM_BG1MAP + 3*32, arch_cloud, 192
    VLOAD VRAM_BG1MAP + $400 + 3*32, arch_cloud2, 192
    PLOAD 32, arch_pal, 96
    PLOAD 128, arch_spr_pal, 112
    VLOAD VRAM_OBJTILES + 96*16, arch_spr, 512
    VLOAD VRAM_OBJTILES + 168*16, arch_spr2, (arch_spr_end - arch_spr2)
    lda cur_player
    ldy #$0000
    jsl player_palette
    A16
    ldx #$0000
@hp:
    lda hero_x,x
    tay
    lda hero_c,x
    sta pal_buf+256,y
    inx
    inx
    cpx #12
    bne @hp
    lda pal_buf+256+10      ; a light and a deep shade of whatever jersey this is
    ldy #$0000
    jsr mix
    sta pal_buf+256+28
    lda pal_buf+256+12
    ldy #$0002
    jsr mix
    sta pal_buf+256+30
    A8
    lda cur_player          ; whoever's up: their head's colours, and the same skin on the arms and the neck
    ldy #7
    jsl head_palette
    A16
    ldx #$0004
@sk:
    lda pal_buf+256+7*32+2,x
    sta pal_buf+256,x
    inx
    inx
    cpx #10
    bne @sk
    A8
    lda #$17
    sta tm_sh
    stz txt_bg
    ldx #$0000
@c:
    stz ev_ram,x
    inx
    cpx #2048
    bne @c
    lda p_try                   ; Practice, and past bronze already this sitting: no lesson again
    beq @green
    lda demo_on
    bne @green
    ldx p_best
    cpx #1200
    bcc @green
    lda #$0F
    sta taught
@green:
    A16
    lda #$FFFF
    sta h_cur
    sta a_cur
    sta p_cur
    sta q_cur
    sta f_cur
    sta wshown
    lda #LOOK_T             ; (they've been looking at us)
    sta h_turn
    A8
    lda cur_player
    jsl player_who
    A16
    and #$00FF
    sta z_a
    asl a
    clc
    adc z_a                 ; * 3 bytes
    sta z_a
    .repeat LOOKS-1
    clc
    adc z_a
    .endrepeat
    sta h_who
    ; the night deals the winds, who wanders by and which way round 3 sets off: the same for everybody
    lda night
    eor #$5A3C
    sta z_a
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    eor z_a
    sta nite
    and #$0030
    asl a
    asl a
    xba
    sta wgust
    lda turn_i              ; a tow nobody in the room has seen yet plays right through
    and #$00FF
    sta seen_tow
    lda event_idx
    and #$00FF
    asl a
    tax
    lda my_best,x
    beq @new
    inc seen_tow
@new:
    lda #CLOCK
    sta clk
    lda #1
    sta can_on
    sta pie_on
    lda #$1200
    sta ph1
    lda #$7000
    sta ph3
    A8
    ; the water ripples on its own lines (HDMA 5); BG1 is clouds down to line 48 and the target below (HDMA 6)
    lda #$02
    sta $4350
    lda #<BG2HOFS
    sta $4351
    ldx #.loword(h_tab)
    stx $4352
    stz $4354
    jsr hdma_tab
    lda #$03
    sta $4360
    lda #<BG1HOFS
    sta $4361
    stz $4364
    jsr camera
    jsr scroll_go
    ; a cloud's shadow crosses the field: BG2 a tone darker inside window 1 (HDMA 7)
    lda #$01
    sta $4370
    lda #<WH0
    sta $4371
    ldx #.loword(sh_tab)
    stx $4372
    stz $4374
    lda #$20
    sta WOBJSEL
    lda #$10
    sta cgwsel_sh
    lda #$82
    sta cgadsub_sh
    lda #($20 | 4)
    sta COLDATA
    lda #($40 | 4)
    sta COLDATA
    lda #($80 | 2)
    sta COLDATA
    ldx #(150*256/2)
    stx sh_x
    jsr shadow
    lda #$E0
    sta hdma_sh
    rts

hero_x: .word 16, 18, 20, 22, 24, 26
hero_c: .word $59EA, $3D26, $7BFF, $1C88, $1B3F, $1575  ; jeans, shade, white, plum, gold, leather
; A = colour, 3/8 of the way to mix_to,y
.a16
mix:
    sta z_a
    lda mix_to,y
    sta z_b
    stz z_c
    ldx #$0003              ; blue, green, red, five bits each from the top
@l:
    lda z_c
    asl a
    asl a
    asl a
    asl a
    asl a
    sta z_c
    lda z_b
    xba
    lsr a
    lsr a
    and #$001F
    sta z_d
    asl a
    adc z_d
    sta z_d                 ; 3 * to
    lda z_a
    xba
    lsr a
    lsr a
    and #$001F
    sta z_e
    asl a
    asl a
    adc z_e                 ; + 5 * from
    adc z_d
    lsr a
    lsr a
    lsr a
    ora z_c
    sta z_c
    lda z_a
    asl a
    asl a
    asl a
    asl a
    asl a
    sta z_a
    lda z_b
    asl a
    asl a
    asl a
    asl a
    asl a
    sta z_b
    dex
    bne @l
    lda z_c
    rts
mix_to: .word $4FDF, $2804      ; warm sun, violet dusk
.a8

; ------------------------------------------------------------------
; set up end end_n: target, wind, lists
end_begin:
    A16
    lda end_n
    asl a
    sta tkind
    tax
    lda e_tx,x
    sta tx
    lda e_ty,x
    sta ty
    stz a_n
    stz g_n
    stz egold
    stz ehit
    stz twait
    lda #1
    sta tdir
    lda end_n
    cmp #2
    bne @dir
    lda nite                ; round 3 may set off from the other side
    and #$0040
    beq @dir
    lda #$FFFF
    sta tdir
    lda #(326*16)
    sta tx
@dir:
    lda hud_d
    ora #$000F
    sta hud_d
    A8
    jsr put_target
    rts

e_tx:   .word 108*16, 112*16, .loword(-70*16)
e_ty:   .word 118*16, 112*16, 116*16

; lay the target's tiles (padded to 12 x 13) into the BG1 map at column 10, row 8
put_target:
    A16
    ldx #$0000
@c:
    stz blk,x
    inx
    inx
    cpx #312
    bne @c
    ldx tkind
    lda tg_o,x
    sta z_a                 ; source row
    lda tg_h,x
    sta z_c
    lda tg_w,x
    asl a
    sta z_d                 ; bytes a row
    lda #.loword(blk)
    sta z_b
@r:
    ldy #$0000
@w:
    ldx z_a
    lda f:arch_tgt,x
    ldx z_b
    sta a:0,x
    inc z_a
    inc z_a
    inc z_b
    inc z_b
    iny
    iny
    cpy z_d
    bne @w
    lda z_b
    sec
    sbc z_d
    clc
    adc #24
    sta z_b
    dec z_c
    bne @r
    ; 13 rows of 24 bytes
    ldy #$0000
    lda #VRAM_BG1MAP + 8*32 + 10
    sta z_a
    lda #.loword(blk)
    sta ptr0
    lda #24
    sta tmp0
@q:
    A8
    stz ptr0+2
    ldx z_a
    lda #$80
    jsl dma_queue
    A16
    lda z_a
    clc
    adc #32
    sta z_a
    lda ptr0
    clc
    adc #24
    sta ptr0
    iny
    cpy #13
    bne @q
    A8
    rts

; ------------------------------------------------------------------
; the next arrow: a fresh rest position for the pin, the arrow's wind
new_aim:
    A16
    stz st
    stz st_t
    stz draw_t
    stz avx
    stz avy
    lda #1
    sta in_out
    stz f_slow
    stz rob
    stz idle
    stz n_tap
    stz tap_t
    stz half_t
    stz held_t
    stz weak
    stz quick
    lda #$1400
    sta amp
    lda shot
    asl a
    tax
    lda rest_x,x
    sta aimx
    lda rest_y,x
    sta aimy
    jsr wind_of
    sta wind
    lda shot
    cmp #3
    bne @nt
    sta seen_tow            ; (that was one: the next can be hurried)
@nt:
    ; who wanders by: the balloon and the goose take turns, the night says who goes first
    lda shot
    cmp #3
    beq @cloud
    cmp #6
    bcs @x
    cmp #0
    beq @x
    cmp #4
    bcc @who
    inc a                   ; 1 2 4 5 -> odd, even, odd, even
@who:
    lsr a
    lda nite
    bcc @who2
    eor #$0080
@who2:
    and #$0080
    beq @goo
@bal:
    lda bal_on
    bne @x
    lda bal_t
    bne @x
    inc bal_on
    lda #.loword(-12*16)
    sta bal_x
    bra @x
@goo:
    lda goo_on
    bne @x
    inc goo_on
    lda #.loword(-24*16)
    sta goo_x
    bra @x
@cloud:
    lda #1
    sta cl_on
    stz cl_t
    lda #.loword(-20*16)
    sta cl_x
@x:
    lda hud_d
    ora #$0006
    sta hud_d
    A8
    jmp steer               ; (the pin goes to its new place before it's drawn)

rest_x: .word 62*256, 168*256, 160*256,  150*256, 74*256, 158*256,  128*256, 96*256, 150*256
rest_y: .word 134*256, 140*256, 84*256,  148*256, 142*256, 96*256,  172*256, 62*256, 170*256
; A = the wind for this arrow (A16). One chevron = 16. Round 2 has one of one chevron, one of two and one that
; gusts between one and three; the night decides which way each blows and which comes first
.a16
wind_of:
    lda shot
    sec
    sbc #3
    cmp #3
    bcc @r2
    lda #0
    rts
@r2:
    tax
    lda nite
    and #$0008
    beq @o
    txa
    eor #$0001              ; the first two change places
    cmp #3
    bcc @o1
    lda #2
@o1:
    tax
@o:
    lda nite
    and #$0007
    asl a
    asl a
    sta z_b                 ; which way: a row of signs
    txa
    ora z_b
    tax
    lda winds_n,x
    and #$00FF
    eor #$0080
    sec
    sbc #$0080
    rts
.a8
winds_n:
    .lobytes  16, -32,  32, 0,  -16,  32, -32, 0,   16, -32, -32, 0,  -16,  32,  32, 0
    .lobytes  16,  32, -32, 0,  -16, -32,  32, 0,  -16, -32, -32, 0,   16,  32,  32, 0

; ==================================================================
update:
    A16
    inc tick
    inc st_t
    jsr swap_run
    A8
    jsr world
    lda st
    asl a
    TAXB
    jsr (.loword(st_tab),x)
    jsr hurry_tow
    A16
    lda half_t
    beq @h
    dec half_t
@h:
    lda n_tap
    beq @nt
    inc tap_t
@nt:
    lda in_t                ; the card on its way out
    beq @c
    lda in_out
    beq @c
    jsr inset_in
@c:
    A8
    jsr particles
    rts
st_tab:
    .addr up_aim, up_draw, up_fly, up_hit, up_tow, up_bring, up_over, up_none
up_none:
    rts

; A during a tow that has been seen before: the rest of it goes by at a gallop
hurry_tow:
    A16
    lda st
    cmp #S_TOW
    beq @t
    cmp #S_BRING
    bne @x
@t:
    lda quick
    bne @go
    lda seen_tow
    bne @may
    lda st                  ; the first one: a good look at it, then the same offer
    cmp #S_TOW
    bne @x
    lda st_t
    cmp #TOW_LOOK
    bcc @x
    bne @may
    A8
    ldx #.loword(str_hurry)
    jsr say_plain
    A16
@may:
    lda pad_new
    and #PAD_A
    beq @x
    inc quick
@go:
    lda #(SKIP - 1)
    sta quick_n
@l:
    lda swap_n              ; (never past tiles that are still on their way)
    bne @x
    lda st
    cmp #S_TOW
    beq @on
    cmp #S_BRING
    bne @x
@on:
    asl a
    tax
    inc st_t
    A8
    jsr (.loword(st_tab),x)
    A16
    dec quick_n
    bne @l
@x:
    stz quick_n
    A8
    rts

; ---- the pin ------------------------------------------------------
steer:
    A16
    ; drawn, everything is finer
    lda draw_t
    beq @free
    lda #14
    sta z_a
    lda #232
    bra @s
@free:
    lda #26
    sta z_a
    lda #400
@s:
    sta z_b
    lda pad
    and #(PAD_LEFT | PAD_RIGHT)
    beq @nox
    and #PAD_LEFT
    bne @l
    lda avx
    bpl @r1
    cmp #$8000
    ror a                   ; turning round: shed the old way first
@r1:
    clc
    adc z_a
    bra @xl
@l:
    lda avx
    bmi @l1
    lsr a
@l1:
    sec
    sbc z_a
    bra @xl
@nox:
    lda avx
    jsr damp
@xl:
    jsr clampv
    sta avx
    clc
    adc aimx
    cmp #(8*256)
    bcs @x1
    lda #(8*256)
    stz avx
@x1:
    cmp #(246*256)
    bcc @x2
    lda #(246*256)
    stz avx
@x2:
    sta aimx
    lda pad
    and #(PAD_UP | PAD_DOWN)
    beq @noy
    and #PAD_UP
    bne @u
    lda avy
    bpl @d1
    cmp #$8000
    ror a
@d1:
    clc
    adc z_a
    bra @yl
@u:
    lda avy
    bmi @u1
    lsr a
@u1:
    sec
    sbc z_a
    bra @yl
@noy:
    lda avy
    jsr damp
@yl:
    jsr clampv
    sta avy
    clc
    adc aimy
    cmp #(14*256)
    bcs @y1
    lda #(14*256)
    stz avy
@y1:
    cmp #(204*256)
    bcc @y2
    lda #(204*256)
    stz avy
@y2:
    sta aimy
    ; sway: two slow waves each way
    lda ph1
    clc
    adc #437
    sta ph1
    lda ph2
    clc
    adc #683
    sta ph2
    lda ph3
    clc
    adc #521
    sta ph3
    lda ph4
    clc
    adc #907
    sta ph4
    lda ph1
    jsr wave
    sta z_c
    lda ph2
    jsr wave
    cmp #$8000
    ror a
    clc
    adc z_c
    sta z_c
    jsr jitter
    clc
    adc z_c
    cmp #$8000              ; 8.8 -> 1/16 px
    ror a
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    sta z_c
    lda aimx
    lsr a
    lsr a
    lsr a
    lsr a
    clc
    adc z_c
    sta px
    lda ph3
    jsr wave
    sta z_c
    lda ph4
    jsr wave
    cmp #$8000
    ror a
    clc
    adc z_c
    sta z_c
    jsr jitter
    clc
    adc z_c
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    sta z_c
    lda aimy
    lsr a
    lsr a
    lsr a
    lsr a
    clc
    adc z_c
    sta py
    A8
    rts

.a16
; A = speed: friction, 1/8 a frame, to a true stop
damp:
    sta z_c
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    sta z_d
    lda z_c
    sec
    sbc z_d
    cmp #8
    bcc @z
    cmp #.loword(-8)
    bcs @z
    rts
@z:
    lda #0
    rts

; A = speed limited to +-z_b
clampv:
    bmi @n
    cmp z_b
    bcc @x
    lda z_b
@x:
    rts
@n:
    eor #$FFFF
    inc a
    cmp z_b
    bcc @m
    lda z_b
@m:
    eor #$FFFF
    inc a
    rts

; A = 16-bit phase -> sin * amp, 8.8 px (amp's high byte is in 1/8 px)
wave:
    xba
    and #$00FF
    tax
    lda f:sine_table,x
    and #$00FF
    eor #$0080
    sec
    sbc #$0080
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a
    ldx amp
    stx z_m
    ldx z_m+1               ; (byte is all that's used)
    stx z_m
    jmp fmul

; the shakes: +-n random once the arms are going
jitter:
    lda draw_t
    cmp #SHAKE
    bcc @no
    sec
    sbc #(SHAKE - 12)
    cmp #150
    bcc @j
    lda #150
@j:
    sta z_m
    A8
    jsl rand
    A16
    and #$00FF
    eor #$0080
    sec
    sbc #$0080
    asl a
    asl a
    asl a
    jmp fmul
@no:
    lda #0
    rts

; A (signed) * low byte of z_m / 256, signed. Keeps Y.
fmul:
    cmp #$8000              ; (not the flags: callers load X last)
    bcs @neg
    jsr @u
    rts
@neg:
    eor #$FFFF
    inc a
    jsr @u
    eor #$FFFF
    inc a
    rts
@u:
    sta z_e
    A8
    lda z_m
    sta WRMPYA
    lda z_e
    sta WRMPYB
    nop
    nop
    nop
    ldx RDMPYL
    lda z_e+1
    sta WRMPYB
    stx z_e
    nop
    nop
    A16
    lda z_e
    xba
    and #$00FF
    clc
    adc RDMPYL
    rts
.a8

; ---- aiming --------------------------------------------------------
up_aim:
    jsr clock
    jsr steer
    A16
    lda amp                 ; settle to 2.5 px
    cmp #$1400
    beq @a
    bcs @dn
    clc
    adc #$0080
    bra @as
@dn:
    sec
    sbc #$0080
@as:
    sta amp
@a:
    lda pad_new             ; a fresh press always draws, from the first frame
    and #PAD_A
    bne @go
    lda st_t
    cmp #8
    bcc @x
    lda pad                 ; still leaning on it from the last arrow: that's a draw too, in a moment
    and #PAD_A
    beq @up
    inc held_t
    lda held_t
    cmp #24
    bcc @x
    bra @go
@up:
    stz held_t
    bra @x
@go:
    stz held_t
    stz half_t
    stz draw_t
    lda #S_DRAW
    sta st
    stz st_t
    lda #$3800              ; the first pull is a wobble
    sta amp
    A8
    SFX SFX_STEP
    rts
@x:
    A8
    rts

up_draw:
    lda resumed             ; back from the pause menu: whatever was held was let go, so he lets it down
    beq @on
    A16
    jmp @down
@on:
    jsr clock
    A16
    inc draw_t
    A8
    jsr steer
    ; the sway: 7 px settling to under 3 as the ring closes, 1.5 at its best, then up
    A16
    lda draw_t
    cmp #FULL
    bcs @full
    lda amp
    sec
    sbc #$00E0
    sta amp
    lda draw_t
    and #$0007
    bne @k
    A8
    SFX SFX_TICK            ; the bow creaks
    A16
    bra @k
@full:
    bne @held
    A8
    SFX SFX_READY
    A16
@held:
    cmp #SHAKE
    bcs @shaky
    lda amp
    cmp #$0C00
    bcc @k
    sec
    sbc #$0020
    sta amp
    bra @k
@shaky:
    lda amp
    cmp #$3000
    bcs @c
    clc
    adc #$0050
    sta amp
@c:
    lda taught
    ora #$0010
    sta taught
    lda draw_t
    and #$000F
    bne @k
    A8
    SFX SFX_STEP
    A16
@k:
    lda pad_new
    and #(PAD_B | PAD_Y)
    beq @nob
@down:
    .a16
    stz st                  ; let it down: no arrow spent
    lda #26                 ; (the bow stays up)
    sta st_t
    stz draw_t
    A8
    SFX SFX_BACK
    rts
.a16
@nob:
    lda draw_t
    cmp #GIVEUP
    bcs @out
    lda pad
    and #PAD_A
    bne @x
    lda draw_t
    cmp #TAP
    bcs @go
    inc n_tap
    lda n_tap
    cmp #TAPS
    bcc @no
    lda tap_t
    cmp #READ
    bcs @slip
@no:
    stz st                  ; a tap: he starts to draw, and nothing leaves the bow
    lda #26
    sta st_t
    stz draw_t
    lda #EASE
    sta half_t
    lda taught
    and #$0002
    bne @x
    lda #PLATE_T            ; HOLD A
    sta plate_t
    lda #1
    sta plate_d
    A8
    SFX SFX_BACK
    rts
@x:
    A8
    rts
@slip:
    .a16
    lda #WEAK               ; that's enough of that: it slips, and falls short
    sta draw_t
    A8
    jmp loose
@out:
    A8
    jsr loose
    A16                     ; the arms gave out: it flops
    lda f_d
    clc
    adc #(46*16)
    sta f_d
    lda ey
    clc
    adc #(46*16)
    sta ey
    stz f_slow
    A8
    ldx #.loword(str_arms)
    lda #TP_ORANGE
    jsr say
    rts
@go:
    A8
    jmp loose

; aiming time and the idle watch
clock:
    A16
    lda clk
    beq @out
    dec clk
    lda clk
    cmp #(15*60)
    bcs @i
    lda hud_d
    ora #$0008
    sta hud_d
@i:
    lda pad                 ; any button at all is somebody awake
    ora draw_t
    bne @wake
    inc idle
    lda idle
    cmp #IDLE
    bcc @x
    lda #4
    bra @end
@wake:
    stz idle
@x:
    A8
    rts
@out:
    .a16
    lda #2
@end:
    .a16
    sta over
    lda #S_OVER             ; a beat to see it, then the card
    sta st
    stz st_t
    stz draw_t
    pla                     ; the caller's state is over
    A8
    ldx #.loword(str_dark)
    lda over
    cmp #2
    beq @say
    ldx #.loword(str_zzz)
@say:
    lda #TP_RED
    jsr say
    SFX SFX_GROAN
    rts

; ---- loosed ----------------------------------------------------------
loose:
    A16
    inc shot
    lda #S_FLY
    sta st
    stz st_t
    stz f_u
    stz f_slow
    stz rob
    stz idle
    jsr bow_at              ; on the string, before it is ever drawn
    lda z_a
    sta f_x
    lda z_b
    sta f_y
    stz n_tap
    stz half_t
    stz weak
    lda draw_t
    cmp #FIRM
    bcs @firm
    inc weak
    bra @aimed
@firm:
    lda taught              ; (a proper one: the coach needn't say it again)
    ora #$0003
    sta taught
@aimed:
    lda px
    sta f_ax
    lda py
    sta f_ay
    ; an underdrawn bow: (40 - n)^2 * 19 / 256 px low
    stz f_d
    lda #FULL
    sec
    sbc draw_t
    bcc @fd
    beq @fd
    sta z_m
    xba                     ; n * n
    jsr fmul
    sta z_a
    lda #19
    sta z_m
    lda z_a
    asl a
    asl a
    asl a
    asl a
    jsr fmul
    sta f_d
@fd:
    ; the wind: one chevron (16) = one ring of the far target (4 px)
    lda wind
    asl a
    asl a
    sta f_w
    clc
    adc f_ax
    sta ex
    lda f_ay
    clc
    adc f_d
    sta ey
    ; where that is on the target when it gets there
    ldx tkind
    lda end_n
    cmp #2
    bne @still
    lda e_n,x
    sta z_m
    lda tv
    xba                     ; speed * frames
    jsr fmul
    ldx tdir
    bpl @r
    eor #$FFFF
    inc a
@r:
    clc
    adc tx
    bra @tx
@still:
    lda tx
@tx:
    sta z_a
    lda ex
    sec
    sbc z_a
    sta p_dx
    lda ey
    sec
    sbc ty
    sta p_dy
    jsr dist2
    bcs @far
    ; the close-up: a gold or nearly, or one to show the first time
    ldx tkind
    lda shot
    cmp #1
    beq @first
    lda z_d
    cmp e_cu,x
    bcs @far
    bra @slow
@first:
    lda z_d
    cmp e_z3,x
    bcs @far
@slow:
    inc f_slow
    stz in_t
    stz in_out
    lda #INSET_Y
    sta in_y
    ldx #34                 ; left of the target, over the trees,
    ldy #.loword(-28)
    lda ex                  ; (where it'll be when the arrow is)
    sec
    sbc p_dx
    cmp #(94*16)
    bcc @right              ; unless that's where the target is
    cmp #(168*16)
    bcs @in
    pha
    lda end_n
    cmp #2
    bne @stay
    lda tdir                ; ...or where it's going: it stays behind the trailer
    bpl @stay
    pla
@right:
    ldx #222
    ldy #284
    bra @in
@stay:
    pla
@in:
    stx in_h
    sty in_x
@far:
    stz avx
    stz avy
    A8
    SFX SFX_TWANG
    SFX SFX_WHOOSH
    rts

; per target (x2): flight frames, step a frame (8.8 of 64), squared ring edges in
; quarter pixels (half a pixel to the good), the close-up's reach, ROBIN HOOD's
e_n:    .word 24, 34, 28
e_step: .word 683, 482, 586
e_z1:   .word 900, 324, 576
e_z2:   .word 3364, 1156, 2116
e_z3:   .word 7396, 2500, 4624
e_z4:   .word 12996, 4356, 8100
e_cu:   .word 1444, 576, 900
e_rob:  .word 36, 17, 26
; foam, in pixels from the bullseye
e_fl:   .word 37, 21, 29
e_fr:   .word 43, 25, 35
e_fu:   .word 43, 27, 35
e_fd:   .word 37, 22, 29
; close-up scale: 9 px a ring, * 16
e_k:    .word 21, 36, 26

.a16
; p_dx p_dy -> z_d = distance squared in quarter pixels; carry set = out of reach
dist2:
    lda p_dx
dist2a:
    bpl @a
    eor #$FFFF
    inc a
@a:
    lsr a
    lsr a
    cmp #160
    bcs @x
    A8
    sta WRMPYA
    sta WRMPYB
    A16
    nop
    nop
    nop
    lda RDMPYL
    sta z_d
    lda p_dy
    bpl @b
    eor #$FFFF
    inc a
@b:
    lsr a
    lsr a
    cmp #160
    bcs @x
    A8
    sta WRMPYA
    sta WRMPYB
    A16
    nop
    nop
    nop
    lda RDMPYL
    clc
    adc z_d
    sta z_d
@x:
    rts
.a8

.a16
; the point of the arrow on the string -> z_a z_b (1/16)
bow_at:
    lda low
    lsr a                   ; (lower is also a little to the right)
    lsr a
    clc
    adc #(BOWX / 16)
    asl a
    asl a
    asl a
    asl a
    sta z_a
    lda low
    asl a
    asl a
    asl a
    asl a
    clc
    adc #BOWY
    sta z_b
    rts
.a8

; ---- in the air ------------------------------------------------------
up_fly:
    A16
    ldx tkind
    lda e_step,x
    ldx f_slow
    beq @v
    ldx f_u
    cpx #(34*256)
    bcc @v
    lsr a                   ; slow motion for the last stretch
    lsr a
@v:
    clc
    adc f_u
    sta f_u
    cmp #(64*256)
    bcc @on
    lda ex
    sta f_x
    lda ey
    sta f_y
    A8
    jmp resolve
@on:
    .a16
    xba
    and #$00FF
    tay                     ; 0-63
    jsr bow_at
    A8
    lda fl_p,y
    sta z_m
    A16
    lda f_ax
    sec
    sbc z_a
    jsr fmul
    clc
    adc z_a
    sta f_x
    lda f_ay
    sec
    sbc z_b
    jsr fmul
    clc
    adc z_b
    sta f_y
    A8
    lda fl_w,y
    sta z_m
    A16
    lda f_w
    jsr fmul
    clc
    adc f_x
    sta f_x
    lda f_d
    jsr fmul
    clc
    adc f_y
    sta f_y
    tya
    asl a
    tax
    lda f_y
    sec
    sbc fl_a,x
    sta f_y
    ; the close-up drops in, with the arrow in it
    lda f_slow
    beq @x
    cpy #18
    bcc @x
    jsr inset_in
@x:
    A8
    rts
.a16
inset_in:
    inc in_t
    lda in_out
    bne @out
    lda in_h
    sec
    sbc in_x
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    bne @go
    lda in_h
    sta in_x
    rts
@go:
    clc
    adc in_x
    sta in_x
    rts
@out:
    ldx #.loword(-9)
    lda in_h
    cmp #128
    bcc @l
    ldx #9
@l:
    txa
    clc
    adc in_x
    sta in_x
    clc
    adc #28
    cmp #312
    bcc @r
    stz in_t
    stz in_out
@r:
    rts
.a8

; ==================================================================
; the arrow has come down at ex, ey
resolve:
    A16
    lda #S_HIT
    sta st
    stz st_t
    lda #64
    sta st_len
    A8
    jsr hit_goose
    jcs @gone
    jsr hit_driver
    jcs @gone
    jsr hit_target
    jcs @done
    jsr hit_finder
    jcs @gone
    jsr hit_things
    jcs @gone
    jsr hit_nothing
    lda weak                ; let go too soon: say so, that's worth more than where it went
    beq @gone
    ldx #.loword(str_weak)
    lda #TP_ORANGE
    jsr say
    ldx #.loword(str_weak2)
    jsr say_plain
@gone:
    lda #1
    sta in_out
@done:
    rts

; carry set if ex/ey is in the box z_a..z_b (x), z_c..z_d (y), pixels
in_box:
    .a16
    lda ex
    jsr px16
    cmp z_a
    bmi @no
    cmp z_b
    bpl @no
    lda ey
    jsr px16
    cmp z_c
    bmi @no
    cmp z_d
    bpl @no
    sec
    rts
@no:
    clc
    rts

; A = signed 1/16 px -> px
px16:
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    rts
.a8

; box round a moving thing: A16 centre x (1/16) in A; X = half width, z_c / z_d set
.a16
box_x:
    jsr px16
    sta z_b
    stx z_e
    sec
    sbc z_e
    sta z_a
    lda z_b
    clc
    adc z_e
    sta z_b
    rts
.a8

hit_target:
    A16
    lda tx                  ; mid-tow: the target isn't here
    sta z_a
    lda ex
    sec
    sbc tx
    sta p_dx
    lda ey
    sec
    sbc ty
    sta p_dy
    ldx tkind
    lda p_dx
    jsr px16
    bmi @l
    cmp e_fr,x
    bcs @no
    bra @v
@l:
    eor #$FFFF
    inc a
    cmp e_fl,x
    bcs @no
@v:
    lda p_dy
    jsr px16
    bmi @u
    cmp e_fd,x
    bcs @no
    bra @hit
@u:
    eor #$FFFF
    inc a
    cmp e_fu,x
    bcs @no
    bra @hit
@no:
    A8
    clc
    rts
@hit:
    .a16
    inc n_on
    inc ehit
    ; an arrow already there?
    ldy #$0000
@rb:
    cpy a_n
    beq @nr
    phy
    tya
    asl a
    tay
    lda p_dx
    pha
    lda p_dy
    pha
    sec
    sbc a_dy,y
    sta p_dy
    lda p_dx
    sec
    sbc a_dx,y
    sta p_dx
    jsr dist2
    pla
    sta p_dy
    pla
    sta p_dx
    ply
    bcs @rn
    ldx tkind
    lda z_d
    cmp e_rob,x
    bcs @rn
    lda #1
    sta rob
@rn:
    iny
    bra @rb
@nr:
    ; zone 1-5
    ldy #$0005
    jsr dist2
    bcs @z
    ldx tkind
    lda z_d
    ldy #$0001
    cmp e_z1,x
    bcc @z
    iny
    cmp e_z2,x
    bcc @z
    iny
    cmp e_z3,x
    bcc @z
    iny
    cmp e_z4,x
    bcc @z
    iny
@z:
    sty z_i
    ; it stays there, quivering
    lda a_n
    asl a
    tax
    lda p_dx
    sta a_dx,x
    lda p_dy
    sta a_dy,x
    lda #44
    sta a_t,x
    inc a_n
    lda #12
    sta tshk
    lda z_i
    jsr set_res
    lda z_i
    asl a
    tax
    lda zone_v,x
    jsr add_base
    jsr pop_top
    stz sub_v
    ldx z_i
    cpx #1
    beq @gold
    A8
    stz streak
    A16
    jmp @said
@gold:
    inc n_bull
    inc egold
    A8
    inc streak
    lda #70
    sta p_cheer
    lda streak
    cmp #5
    bcc @st
    lda #5
@st:
    dec a
    beq @s1
    TAXB
    A16
    lda #0
@m:
    clc
    adc #50
    dex
    bne @m
    ldx #$0000
    ldy #.loword(str_streak)
    jsr add_sty
@s1:
    A16
    lda egold
    cmp #3
    bne @h
    lda #200
    ldx #$0000
    ldy #.loword(str_hat)
    jsr add_sty
@h:
@said:
    .a16
    ; the wind, the mover
    lda end_n
    beq @w0
    cmp #1
    bne @mov
    lda taught
    ora #$0004
    sta taught
    lda z_i
    cmp #1
    bne @w0
    lda #100
    ldx #4
    ldy #.loword(str_wind)
    jsr add_sty
    bra @w0
@mov:
    lda taught
    ora #$0008
    sta taught
    lda z_i
    cmp #1
    beq @mg
    lda #50
    bra @ms
@mg:
    lda #150
@ms:
    ldx #6
    ldy #.loword(str_mover)
    jsr add_sty
@w0:
    lda rob
    beq @nor
    lda #500
    ldx #2
    ldy #.loword(str_split)
    jsr add_sty
    lda #120
    sta st_len
    A8
    jsl trick_seen
    lda #TP_YELLOW
    ldx #.loword(str_robin)
    jsr say
    jsr splinters
    SFX SFX_CRASH
    SFX SFX_CHEER
    lda #8
    sta shake
    bra @subs
@nor:
    .a16
    lda weak                ; it only caught the bottom of the foam because he let go too soon: that's what he needs to hear
    beq @nwk
    lda z_i
    cmp #3
    bcc @nwk
    A8
    ldx #.loword(str_weak)
    lda #TP_ORANGE
    jsr say
    ldx #.loword(str_weak2)
    jsr say_plain
    SFX SFX_THUNK
    sec
    rts
@nwk:
    .a16
    lda z_i
    asl a
    tax
    lda zone_s,x
    pha
    A8
    lda zone_c,x
    plx
    jsr say
    SFX SFX_THUNK
    lda z_i
    cmp #1
    bne @subs
    SFX SFX_BELL
    lda streak
    cmp #2
    bcc @g1
    SFX SFX_CHEER
@g1:
    lda #4
    sta shake
    lda #84
    sta st_len
    jsr sparkle
@subs:
    A8
    jsr say_sub
    sec
    rts

zone_v: .word 0, 300, 200, 120, 60, 10
zone_s: .addr 0, str_z1, str_z2, str_z3, str_z4, str_z5
zone_c: .word 0, TP_YELLOW, TP_RED, TP_CYAN, TP_WHITE, TP_GREEN

.a16
; A = result code for the arrow just shot
set_res:
    ldx shot
    A8
    sta res-1,x
    A16
    lda hud_d
    ora #$0002
    sta hud_d
    rts

; A = points on the target
add_base:
    pha
    clc
    adc s_base
    sta s_base
    pla
    pha
    jsr resum
    pla
    rts

; A = style points, X = source * 2, Y = its line under the callout
add_sty:
    sty sub_s
    pha
    clc
    adc s_sty,x
    sta s_sty,x
    pla
    pha
    clc
    adc s_bonus
    sta s_bonus
    pla
    clc
    adc sub_v
    sta sub_v
    ; falls into resum
resum:
    lda s_base
    clc
    adc s_bonus
    sec
    sbc s_pen
    bcs @p
    lda #0
@p:
    sta s_now
    rts

; A = points: float them up beside the target's right-hand top corner (the maker's name stays readable)
pop_top:
    sta pop_v
    ldx tkind
    lda ty
    jsr px16
    sec
    sbc e_fu,x
    clc
    adc #14
    sta pop_y
    lda tx
    jsr px16
    clc
    adc e_fr,x
    clc
    adc #20
    bra pop_go
pop_at:
    sta pop_v
    lda ey
    jsr px16
    sec
    sbc #14
    cmp #POP_TOP+4
    bpl @c
    lda #POP_TOP+4
@c:
    sta pop_y
    lda ex
    jsr px16
pop_go:
    cmp #28
    bpl @a
    lda #28
@a:
    cmp #220
    bmi @b
    lda #220
@b:
    sta pop_x
    lda #56
    sta pop_t
    rts
.a8

; ---- the friends you must not shoot -----------------------------------
hit_goose:
    A16
    lda goo_on
    beq @no
    lda #150
    sta z_c
    lda #179
    sta z_d
    lda goo_x
    ldx #12
    jsr box_x
    jsr in_box
    bcs @yes
@no:
    A8
    clc
    rts
@yes:
    .a16
    lda #2
    sta goo_on
    stz goo_t
    lda #100
    clc
    adc s_pen
    sta s_pen
    lda #110
    sta st_len
    jsr lost_it
    lda #($8000 + 125)      ; (both: it's all one mistake)
    sta pop_v
    A8
    jsr bounce
    ldx #.loword(str_goose)
    lda #TP_RED
    jsr say
    ldx #.loword(str_goose2)
    jsr say_plain
    SFX SFX_GOOSE
    sec
    rts

hit_driver:
    A16
    lda end_n
    cmp #2
    bne @no
    lda swapped
    beq @no
    lda #104
    sta z_c
    lda #150
    sta z_d
    jsr atv_x
    ldx #14
    jsr box_x
    jsr in_box
    bcs @yes
@no:
    A8
    clc
    rts
@yes:
    .a16
    lda #80
    sta drv_t
    lda #100
    clc
    adc s_pen
    sta s_pen
    lda #90
    sta st_len
    jsr lost_it
    lda #($8000 + 125)      ; (both: it's all one mistake)
    sta pop_v
    A8
    jsr bounce
    ldx #.loword(str_driver)
    lda #TP_RED
    jsr say
    ldx #.loword(str_driver2)
    jsr say_plain
    SFX SFX_HORN
    sec
    rts

.a16
; A = the big ATV's x (1/16)
atv_x:
    lda tdir
    bmi @l
    lda tx
    clc
    adc #(66*16)
    rts
@l:
    lda tx
    sec
    sbc #(66*16)
    rts
.a8

hit_finder:
    A16
    lda q_on
    beq @no
    lda #127
    sta z_c
    lda #166
    sta z_d
    lda q_x
    ldx #10
    jsr box_x
    jsr in_box
    bcs @yes
@no:
    A8
    clc
    rts
@yes:
    .a16
    lda #70
    sta hey_t
    lda q_x
    jsr px16
    sta hey_x
    lda #127
    sta hey_y
    jsr lost_it
    A8
    jsr bounce
    ldx #.loword(str_finder)
    lda #TP_ORANGE
    jsr say
    SFX SFX_YELP
    sec
    rts

.a16
; this one won't be coming back: 25 points
lost_it:
    inc n_lost
    lda #25
    clc
    adc s_pen
    sta s_pen
    lda #($8000 + 25)
    jsr pop_at
    lda #6
    jsr set_res
    A8
    stz streak
    A16
    jmp resum
.a8

; ---- the things nobody told you to shoot ------------------------------
hit_things:
    A16
    lda bal_on
    beq @nb
    lda bal_y
    sec
    sbc #11
    sta z_c
    clc
    adc #22
    sta z_d
    lda bal_x
    ldx #10
    jsr box_x
    jsr in_box
    bcc @nb
    stz bal_on
    lda #20
    sta bal_t
    lda #SURPRISE
    ldy #.loword(str_bal)
    jsr wow
    A8                          ; (wow comes back so)
    SFX SFX_POP
    sec
    rts
@nb:
    .a16
    lda can_on
    cmp #1
    bne @nc
    lda #234
    sta z_a
    lda #251
    sta z_b
    lda #106
    sta z_c
    lda #127
    sta z_d
    jsr in_box
    bcc @nc
    inc can_on
    lda #SURPRISE
    ldy #.loword(str_can)
    jsr wow
    A16
    ldy #$0000
    jsr part_new
    lda #.loword(ms_canf)
    sta pt_ms,x
    lda #(242*16)
    sta pt_x,x
    lda #(116*16)
    sta pt_y,x
    lda #.loword(-14)
    sta pt_vx,x
    lda #.loword(-62)
    sta pt_vy,x
    lda #3
    sta pt_g,x
    lda #70
    sta pt_t,x
    A8
    SFX SFX_CAN
    sec
    rts
@nc:
    .a16
    lda pie_on
    cmp #1
    bne @np
    lda #34
    sta z_a
    lda #60
    sta z_b
    lda #113
    sta z_c
    lda #132
    sta z_d
    jsr in_box
    bcc @np
    inc pie_on
    lda #SURPRISE
    ldy #.loword(str_pie)
    jsr wow
    A8                          ; (wow comes back so)
    SFX SFX_SQUIRT
    sec
    rts
@np:
    .a16
    lda cl_on
    beq @ncl
    lda cl_t
    bne @ncl
    lda #46
    sta z_c
    lda #72
    sta z_d
    lda cl_x
    ldx #26
    jsr box_x
    jsr in_box
    bcc @ncl
    inc cl_t
    lda #170
    sta st_len
    A8
    ldx #.loword(str_cloud)
    lda #TP_CYAN
    jsr say
    SFX SFX_YELP
    sec
    rts
@ncl:
    .a16
    lda wash_on
    bne @nl
    lda #171
    sta z_a
    lda #197
    sta z_b
    lda #80
    sta z_c
    lda #95
    sta z_d
    jsr in_box
    bcc @nl
    inc wash_on
    lda #SURPRISE
    ldy #.loword(str_wash)
    jsr wow
    A8                          ; (wow comes back so)
    SFX SFX_WHOOSH
    sec
    rts
@nl:
    A8
    clc
    rts

; A16: a surprise worth A points, its callout Y. Returns A8.
wow:
    .a16
    sty z_b
    jsr pop_at
    inc n_wow
    lda #7
    jsr set_res
    stz sub_v
    lda pop_v
    ldx #8
    ldy #.loword(str_wow)
    jsr add_sty
    lda #60
    sta p_cheer
    lda #90
    sta st_len
    A8
    jsl trick_seen
    ldx z_b
    lda #TP_PINK
    jsr say
    jsr say_sub
    jsr sparkle
    SFX SFX_COIN
    rts

; ---- a miss: the house, the woods, the pond, the sky or the grass ------
hit_nothing:
    A16
    jsr lost_it
    lda ey
    jsr px16
    sta z_d
    lda ex
    jsr px16
    sta z_b
    lda z_d
    cmp #46
    bcs @nsky
    ldx #.loword(str_sky)
    ldy #0
    jmp @say
@nsky:
    lda z_b
    cmp #197
    bcc @nh
    cmp #248
    bcs @nh
    lda z_d
    cmp #87
    bcs @nh
    ldx #201                ; whichever window was nearer
    lda z_b
    cmp #214
    bcc @win
    ldx #227
@win:
    stx win_x
    lda #90
    sta hey_t
    lda #214
    sta hey_x
    lda #56
    sta hey_y
    A8
    jsr sparkle             ; (glass, in this light)
    SFX SFX_CRASH
    A16
    ldx #.loword(str_house)
    ldy #1
    jmp @say
@nh:
    lda z_d
    cmp #105
    bcs @nw
    A8
    jsr leaves
    SFX SFX_STEP
    A16
    ldx #.loword(str_woods)
    ldy #1
    jmp @say
@nw:
    cmp #122
    bcs @grass
    jsr part_new
    lda #.loword(ms_splash0)
    jsr part_here
    lda #22
    sta pt_t,x
    A8
    SFX SFX_SPLASH
    A16
    ldx #.loword(str_pond)
    ldy #0
    jmp @say
@grass:
    lda g_n
    cmp #3
    bcs @gx
    asl a
    tax
    lda ex
    sta g_x,x
    lda ey
    sta g_y,x
    inc g_n
@gx:
    jsr part_new
    lda #.loword(ms_dust0)
    jsr part_here
    lda #18
    sta pt_t,x
    A8
    SFX SFX_THUNK
    A16
    ldx #.loword(str_grass)
    ldy #1
@say:
    ; somebody with a beer goes to look for it
    cpy #0
    beq @ns
    lda q_on
    bne @ns
    lda end_n
    cmp #2                  ; (not in front of the ATV)
    beq @ns
    lda #1
    sta q_on
    stz q_t
    lda #.loword(-14*16)
    sta q_x
    lda z_b
    cmp #18
    bcs @q1
    lda #18
@q1:
    cmp #28
    bcc @q2
    lda #28                 ; (this side of the pie)
@q2:
    asl a
    asl a
    asl a
    asl a
    sta q_to
@ns:
    A8
    lda #TP_ORANGE
    jsr say
    SFX SFX_GROAN
    rts

; ==================================================================
; the result stands a moment, then the next arrow
up_hit:
    A16
    lda in_t
    beq @ni
    lda in_out
    bne @ni
    lda end_n
    cmp #2
    bne @in
    lda in_h                ; the trailer has come round to it: out of the way
    asl a
    asl a
    asl a
    asl a
    sec
    sbc tx
    clc
    adc #(60*16)
    cmp #(120*16)
    bcs @in
    inc in_out
    bra @ni
@in:
    jsr inset_in
@ni:
    ; the cloud sends its arrow back
    lda cl_t
    beq @nc
    cmp #92
    bne @nc
    A8
    jsr delivery
    A16
@nc:
    lda st_t
    cmp st_len
    bcs @next
    cmp #26                 ; A gets on with it
    bcc @x
    lda cl_t
    beq @sk
    cmp #110
    bcc @x
@sk:
    lda pad_new
    and #PAD_A
    beq @x
@next:
    A8
    jmp next_arrow
@x:
    A8
    rts

; the arrow the cloud gave back lands in the top of the target
delivery:
    A16
    lda a_n
    asl a
    tax
    stz a_dx,x
    ldy tkind
    lda e_fu,y
    asl a
    asl a
    asl a
    asl a
    eor #$FFFF
    inc a
    sta a_dy,x
    lda #44
    sta a_t,x
    inc a_n
    lda tx
    sta ex
    lda ty
    clc
    adc a_dy,x
    sta ey
    lda #SURPRISE
    ldy #.loword(str_deliv)
    jsr wow
    A8                          ; (wow comes back so)
    lda #6
    sta tshk
    SFX SFX_THUNK
    A16
    lda #190
    sta st_len
    A8
    rts

next_arrow:
    A16
    lda shot
    cmp #9
    bcs @over
    cmp #3
    beq @tow
    cmp #6
    beq @tow
    A8
    jmp new_aim
@over:
    .a16
    lda #S_OVER
    sta st
    stz st_t
    lda #1
    sta in_out
    ; nothing on the target, nothing else either: that's a fail
    lda n_on
    ora n_wow
    bne @fin
    lda #1
    sta over
    A8
    ldx #.loword(str_none)
    lda #TP_RED
    jsr say
    SFX SFX_GROAN
    rts
@fin:
    .a16
    A8
    ldx #.loword(str_empty)
    lda #TP_GREEN
    jsr say
    lda #90
    sta p_cheer
    SFX SFX_CHEER
    rts
@tow:
    .a16
    lda #S_TOW
    sta st
    stz st_t
    lda #1
    sta in_out
    lda #1
    sta k_on
    stz k_ph
    stz k_v
    ldx tkind
    lda k_x0,x
    sta k_x
    lda e_gy,x
    sta k_y
    stz swap_d
    lda goo_on
    beq @ng
    lda #3
    sta goo_on
@ng:
    A8
    ldx #.loword(str_end1)
    lda shot
    cmp #3
    beq @e
    ldx #.loword(str_end2)
@e:
    lda #TP_YELLOW
    jsr say
    lda seen_tow
    beq @first
    ldx #.loword(str_hurry)
    jsr say_plain
@first:
    SFX SFX_HORN
    rts

e_gy:   .word 176, 149, 160     ; ground under each target
e_hk:   .word 88*16, 54*16      ; the hitch, left of the bullseye
k_x0:   .word .loword(-46*16), .loword(-30*16)

up_over:
    A16
    lda st_t
    cmp #120
    bcs @go
    cmp #40                 ; A gets on with it
    bcc @x
    lda pad_new
    and #PAD_A
    beq @x
@go:
    lda #S_DONE
    sta st
@x:
    A8
    rts

; the smallest ATV in the county, and the target it can only just pull
up_tow:
    A16
    lda q_on                ; whoever's still looking gets out of the way
    beq @nq
    lda #4
    sta q_on
@nq:
    lda k_ph
    bne @p1
    lda tkind               ; end 1: the near ATV borrows the reticle's and the close-up's
    bne @in                 ; tiles, once the close-up has gone
    lda swap_d
    bne @wait
    lda in_t
    bne @no
    lda #.loword(arch_sprN)
    ldx #(VRAM_OBJTILES + OBJ_NEAR*16)
    ldy #NEAR_KB
    jsr swap_go
@no:
    A8
    rts
@wait:
    .a16
    lda swap_n
    bne @no
@in:
    ; it backs up: brisk, then careful
    ldx tkind
    lda tx
    sec
    sbc e_hk,x
    sec
    sbc k_x
    cmp #18
    bcc @hook
    lsr a
    lsr a
    lsr a
    cmp #14
    bcs @v1
    lda #14
@v1:
    cmp #56
    bcc @v2
    lda #56
@v2:
    clc
    adc k_x
    sta k_x
    bra @no
@hook:
    .a16
    clc
    adc k_x
    sta k_x
    inc k_ph
    stz st_t
    A8
    jsr k_dust
    SFX SFX_STEP
    rts
@p1:
    .a16
    lda st_t
    cmp #16
    jcc @x
    lda tick
    and #$0001
    clc
    adc k_v
    cmp #72
    bcc @v
    lda #72
@v:
    sta k_v
    lda tick
    and #$0007
    bne @nd
    A8
    jsr k_dust
    A16
@nd:
    lda k_v
    lsr a
    clc
    adc #2
    eor #$FFFF
    inc a
    pha
    clc
    adc tx
    sta tx
    pla
    clc
    adc k_x
    sta k_x
    lda tx
    cmp #.loword(-60*16)
    bpl @x
    ; next end
    stz k_on
    inc end_n
    A8
    jsr end_begin
    A16
    stz st_t
    lda #S_BRING
    sta st
    lda end_n
    cmp #1
    beq @far
    ; end 3: the ATV with the trailer, in the tiles of everything that has gone
    lda #.loword(arch_sprB)
    ldx #(VRAM_OBJTILES + OBJ_SWAP*16)
    ldy #SWAP_KB
    jsr swap_go
    stz bal_on
    stz bal_t
    stz goo_on
    stz cl_on
    A8
    ldx #.loword(str_begin3)
    lda #TP_YELLOW
    jsr say
    SFX SFX_WHISTLE
    rts
@far:
    .a16
    lda #.loword(arch_spr2 + (OBJ_NEAR - 168)*32)     ; the aiming kit and the cloud go back
    ldx #(VRAM_OBJTILES + OBJ_NEAR*16)
    ldy #NEAR_KB
    jsr swap_go
    lda #.loword(-90*16)
    sta tx
    lda #.loword(-34*16)
    sta k_x
    lda #149
    sta k_y
    lda #1
    sta k_on
    jsr wind_of
    sta wind
    A8
    ldx #.loword(str_begin2)
    lda #TP_YELLOW
    jsr say
    rts
@x:
    A8
    rts

k_dust:
    A16
    jsr part_new
    lda #.loword(ms_dust0)
    sta pt_ms,x
    ldy tkind
    lda k_x
    clc
    adc k_bk,y
    sta pt_x,x
    lda k_y
    asl a
    asl a
    asl a
    asl a
    sta pt_y,x
    lda #.loword(-10)
    sta pt_vx,x
    lda #.loword(-8)
    sta pt_vy,x
    stz pt_g,x
    lda #8
    sta pt_t,x
    A8
    rts
k_bk:   .word 32*16, 20*16

.a16
; A = the tiles (GFX3_ARCH), X = where they go, Y = kilobytes: one a frame, from update
swap_go:
    sta swap_s
    stx swap_d
    sty swap_n
    rts
swap_run:
    lda swap_n
    beq @x
    lda txt_dirty
    and #$00FF
    bne @x
    lda swap_s
    sta ptr0
    clc
    adc #1024
    sta swap_s
    lda #1024
    sta tmp0
    ldx swap_d
    txa
    clc
    adc #512
    sta swap_d
    dec swap_n
    A8
    lda #^arch_sprN
    sta ptr0+2
    lda #$80
    jsl dma_queue
    A16
@x:
    rts
.a8

up_bring:
    A16
    lda end_n
    cmp #2
    beq @three
    lda #52                 ; end 2: in from the left, stop on the mark
    clc
    adc tx
    sta tx
    lda #52
    clc
    adc k_x
    sta k_x
    lda tx
    cmp #(112*16)
    bmi @x
    lda #(112*16)
    sta tx
    lda #2
    sta k_on
    lda #10
    sta tshk
    A8
    SFX SFX_HORN
    jmp new_aim
@three:
    .a16
    lda low                 ; meanwhile the archer gets down on one knee
    cmp #KNEEL
    bcs @in
    lda st_t
    cmp #8
    bcc @x
    and #$0001
    beq @x
    inc low
    bra @x
@in:
    lda st_t
    cmp #66
    bcc @x
    lda #1
    sta swapped
    lda #16
    sta tv
    A8
    SFX SFX_HORN
    jmp new_aim
@x:
    A8
    rts

; ==================================================================
; everything that goes on whether you shoot or not
world:
    A16
    lda wind
    cmp fwind
    beq @fw
    bmi @fd
    inc fwind
    bra @fw
@fd:
    dec fwind
@fw:
    ; gusts: arrow 6 swings between one chevron and three
    lda end_n
    cmp #1
    bne @ng
    lda shot
    cmp #5
    bne @ng
    lda st
    cmp #S_FLY
    bcs @ng
    lda wgust
    clc
    adc #300
    sta wgust
    lda wgust
    xba
    and #$00FF
    tax
    lda f:sine_table,x
    and #$00FF
    eor #$0080
    sec
    sbc #$0080
    jsr px16
    asl a
    clc
    adc #32
    pha
    jsr wind_of             ; (whichever way tonight has it)
    bpl @gr
    pla
    eor #$FFFF
    inc a
    bra @gs
@gr:
    pla
@gs:
    sta wind
@ng:
    ; the target on the move
    lda swapped
    jeq @nt
    lda tx
    clc
    adc #(72*16)
    cmp #(400*16)
    bcc @roll
    ; off the field: turn round, a bit quicker each time you've shot
    lda st
    cmp #S_FLY
    jeq @nt
    inc twait
    lda twait
    cmp #26
    jcc @nt
    stz twait
    lda tdir
    eor #$FFFF
    inc a
    sta tdir
    bmi @fr
    lda #.loword(-70*16)
    bra @fs
@fr:
    lda #(326*16)
@fs:
    sta tx
    lda shot
    sec
    sbc #6
    asl a
    tax
    lda e3_v,x
    sta tv
    A8
    SFX SFX_HORN
    A16
@roll:
    lda tv
    ldx st
    cpx #S_FLY
    bne @f
    ldx f_slow
    beq @f
    ldx f_u
    cpx #(34*256)
    bcc @f
    lsr a
    lsr a
@f:
    ldx tdir
    bpl @r
    eor #$FFFF
    inc a
@r:
    clc
    adc tx
    sta tx
    ; the field isn't flat
    jsr px16
    lsr a
    lsr a
    and #$003F
    tax
    lda bumps,x
    and #$00FF
    sta z_a
    lda #(116*16)
    sec
    sbc z_a
    sta ty
    lda tick
    and #$0007
    bne @nt
    jsr part_new
    lda #.loword(ms_dust0)
    sta pt_ms,x
    lda tdir
    bmi @dl
    lda tx
    sec
    sbc #(34*16)
    bra @dx
@dl:
    lda tx
    clc
    adc #(34*16)
@dx:
    sta pt_x,x
    lda #(159*16)
    sta pt_y,x
    stz pt_vx,x
    lda #.loword(-6)
    sta pt_vy,x
    stz pt_g,x
    lda #6
    sta pt_t,x
@nt:
    ; timers
    lda tshk
    beq @a
    dec tshk
@a:
    lda shake
    beq @b
    dec shake
@b:
    lda hey_t
    beq @c
    dec hey_t
@c:
    lda drv_t
    beq @d
    dec drv_t
@d:
    lda pop_t
    beq @e
    dec pop_t
    lda pop_t
    and #$0001
    bne @e
    lda pop_y
    cmp #POP_TOP+1
    bcc @e
    dec pop_y
@e:
    ldx #$0000
@q:
    lda a_t,x
    beq @q1
    dec a_t,x
@q1:
    inx
    inx
    cpx #6
    bne @q
    ; the little ATV drives off
    lda k_on
    cmp #2
    bne @k
    lda k_x
    clc
    adc #44
    sta k_x
    cmp #(300*16)
    bmi @k
    stz k_on
@k:
    ; fluff on the wind
    lda wind
    bpl @wp
    eor #$FFFF
    inc a
@wp:
    clc
    adc #6
    clc
    adc fluff_t
    sta fluff_t
    cmp #400
    bcc @nf
    stz fluff_t
    jsr new_fluff
@nf:
    A8
    jsr movers
    jsr hdma_tab
    jsr shadow
    jsr camera
    rts

e3_v:   .word 16, 20, 24, 24
; how high the trailer rides, by 4 px of field, 1/16 px: two ruts and one good jump
bumps:  .byte 0,8,16,8,0,0,12,20,12,0,0,0,6,12,6,0
        .byte 0,0,16,24,8,0,0,0,10,16,8,0,0,0,16,32
        .byte 44,48,48,48,44,36,24,8,0,12,18,8,0,0,0,8
        .byte 16,8,0,0,0,10,20,12,0,0,8,16,8,0,0,0

.a16
; a seed head sails across, faster than you'd like
new_fluff:
    jsr part_new
    lda tick
    and #$0040
    beq @f0
    lda #.loword(ms_fluff1)
    bra @fs
@f0:
    lda #.loword(ms_fluff0)
@fs:
    sta pt_ms,x
    lda wind
    sta pt_vx,x
    bmi @r
    beq @calm
    lda #.loword(-6*16)
    bra @xs
@calm:
    lda #11
    sta pt_vx,x
    lda #.loword(-6*16)
    bra @xs
@r:
    lda #(262*16)
@xs:
    sta pt_x,x
    phx
    A8
    jsl rand
    A16
    plx
    and #$007F
    clc
    adc #72
    asl a
    asl a
    asl a
    asl a
    sta pt_y,x
    lda #.loword(-2)
    sta pt_vy,x
    stz pt_g,x
    lda #400
    sta pt_t,x
    rts
.a8

; A = a drifting thing's speed: once end 2 is being towed off, the wind takes it away
.a16
hurry:
    ldx st
    cpx #S_TOW
    bne @x
    ldx tkind
    beq @x
    clc
    adc #46
    ldx quick
    beq @x
    clc
    adc #300
@x:
    rts
.a8

; balloon, goose, cloud
movers:
    A16
    lda bal_on
    beq @nb
    lda #5
    jsr hurry
    clc
    adc bal_x
    sta bal_x
    lda tick
    lsr a
    and #$007F
    asl a
    tax
    lda f:sine_table,x
    and #$00FF
    eor #$0080
    sec
    sbc #$0080
    jsr px16
    clc
    adc #68                 ; (under the words, over the target)
    sta bal_y
    lda bal_x
    cmp #(268*16)
    bmi @nb
    stz bal_on
@nb:
    lda bal_t
    beq @nbt
    dec bal_t
@nbt:
    lda goo_on
    jeq @ng
    cmp #2
    beq @fury
    cmp #3
    beq @flee
    lda goo_x
    clc
    adc #6
    sta goo_x
    bra @gx
@flee:
    lda #52
    jsr hurry
    clc
    adc goo_x
    sta goo_x
@gx:
    cmp #(284*16)
    bmi @ng
    stz goo_on
    bra @ng
@fury:
    inc goo_t
    ; three honks, then one whenever you'd least like it
    lda goo_t
    cmp #30
    beq @honk
    cmp #60
    beq @honk
    cmp #150
    bcc @ng
    lda #60
    sta goo_t
@honk:
    lda st
    cmp #S_FLY
    bcs @h2
    lda draw_t              ; it puts you right off
    beq @h2
    lda avx
    clc
    adc #180
    sta avx
    lda avy
    sec
    sbc #220
    sta avy
@h2:
    lda #4
    sta shake
    A8
    SFX SFX_GOOSE
    A16
@ng:
    lda cl_on
    beq @nc
    lda cl_t
    bne @wet
    lda #3
    jsr hurry
    clc
    adc cl_x
    sta cl_x
    cmp #(290*16)
    bmi @nc
    stz cl_on
    bra @nc
@wet:
    inc cl_t
    lda cl_t
    cmp #240
    bcc @w1
    stz cl_t                ; it feels better, and drifts off to a safe distance
    stz cl_on
    bra @nc
@w1:
    cmp #150
    bcs @nc
    and #$0003
    bne @nc
    jsr part_new
    lda #.loword(ms_drop)
    sta pt_ms,x
    lda cl_t
    asl a
    asl a
    asl a
    asl a
    asl a
    and #$01FF
    sec
    sbc #(16*16)
    clc
    adc cl_x
    sta pt_x,x
    lda #(70*16)
    sta pt_y,x
    stz pt_vx,x
    lda #24
    sta pt_vy,x
    lda #2
    sta pt_g,x
    lda #34
    sta pt_t,x
@nc:
    A8
    rts

; BG2: the pond ripples, the rest stands still
hdma_tab:
    A16
    stz h_tab+1
    A8
    lda #106
    sta h_tab
    ldy #$0003
    A16
    lda tick
    asl a
    sta z_a
@l:
    A8
    lda #2
    sta h_tab,y
    A16
    lda z_a
    clc
    adc #45
    sta z_a
    and #$00FF
    tax
    lda f:sine_table,x
    and #$00FF
    eor #$0080
    sec
    sbc #$0080
    jsr px16
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    sta h_tab+1,y
    iny
    iny
    iny
    cpy #(3+3*7)
    bne @l
    lda #$0001
    sta h_tab,y
    lda #0
    sta h_tab+2,y
    A8
    rts

; the shadow goes where the clouds go, quicker: it's nearer. sh_x counts half pixels, 0 = 96 to the left of the screen
shadow:
    A16
    lda tick                ; (every other frame is plenty)
    lsr a
    jcs @x
    lda fwind
    asl a
    asl a
    clc
    adc #28
    clc
    adc sh_x
    sta sh_x
    xba
    and #$00FF
    asl a                   ; 0-510
    sec
    sbc #96
    sta z_a
    ldx #$0000
    ldy #$0006
@l:
    lda sh_l,x
    clc
    adc z_a
    bpl @a
    lda #0
@a:
    cmp #256
    bcs @none
    sta z_b
    lda sh_r,x
    clc
    adc z_a
    bmi @none
    cmp #256
    bcc @b
    lda #255
@b:
    xba
    ora z_b
    bra @put
@none:
    lda #$0001              ; nothing on this row
@put:
    sta sh_tab+1,y
    iny
    iny
    iny
    inx
    inx
    cpx #(SHROWS*2)
    bne @l
    lda #$0001
    sta sh_tab+1
    sta sh_tab+4
    sta sh_tab+1,y
    A8
    lda #64
    sta sh_tab
    sta sh_tab+3
    ldx #(SHROWS*3)
    lda #2
@c:
    sta sh_tab+3,x
    dex
    dex
    dex
    bne @c
    lda #1
    sta sh_tab+6+SHROWS*3
    stz sh_tab+6+SHROWS*3+3
@x:
    A8
    rts

; the BG1 table camera has just filled in shows from the next frame, together with the sprites
scroll_go:
    A16
    lda b1_n
    clc
    adc #.loword(b1_tab)
    sta $4362
    lda b1_n
    eor #16
    sta b1_n
    A8
    rts

; BG1 carries the target; a shake moves the field and the target together
camera:
    A16
    ldx tkind
    lda tg_w,x
    asl a
    asl a
    clc
    adc #80
    sta z_a                 ; the bullseye's x in the map
    lda tx
    jsr px16
    sta z_b
    lda z_a
    sec
    sbc z_b
    sta bg1x
    lda ty
    jsr px16
    sta z_b
    lda tg_cy,x
    clc
    adc #64
    sec
    sbc z_b
    sta bg1y
    lda #$FFFF              ; (the picture's first line on the screen's first line, where a sprite at 0 is)
    sta bg2y
    lda tshk
    beq @s
    and #$0002
    dec a
    clc
    adc bg1x
    sta bg1x
@s:
    lda shake
    beq @x
    and #$0002              ; only the target: sprites stand on the field
    clc
    adc bg1y
    sta bg1y
@x:
    ; the clouds go with the wind, and hardly at all without it
    lda fwind
    asl a
    clc
    adc #10
    clc
    adc drift
    sta drift
    jsr px16
    jsr px16
    eor #$FFFF
    inc a
    ldx b1_n
    sta b1_tab+1,x          ; lines 0-47: the clouds
    stz b1_tab+3,x
    stz b1_tab+6,x          ; 48-67: an empty part of the map
    lda #160
    sta b1_tab+8,x
    lda bg1x                ; and from there the target
    sta b1_tab+11,x
    lda bg1y
    sta b1_tab+13,x
    A8
    lda #48
    sta b1_tab,x
    lda #20
    sta b1_tab+5,x
    lda #1
    sta b1_tab+10,x
    stz b1_tab+15,x
    rts

; ==================================================================
; the friend in the lawn chair, and the one who looks for arrows
friends:
    A16
    ldy #PAL_SIT
    lda p_cheer
    beq @s
    dec p_cheer
    ldy #PAL_CHEER
    and #$0010
    bne @set
    ldy #PAL_SIT
    bra @set
@s:
    inc p_t
    lda p_t
    cmp #260
    bcc @set
    ldy #PAL_SIP
    cmp #310
    bcc @set
    stz p_t
@set:
    cpy p_cur
    beq @pn
    lda txt_dirty           ; (one big upload a frame)
    and #$00FF
    ora dmaq_len
    bne @pn
    sty p_cur
    tya
    asl a
    tax
    lda pal_ofs,x
    pha
    ldx #(VRAM_OBJTILES + 120*16)
    clc
    adc #256
    jsr crew_one            ; (tiles 120-127, then four half rows)
    pla
    ldx #(VRAM_OBJTILES + 112*16)
    jsr crew_one
    lda ptr0
    clc
    adc #256                ; (past the ones that went first)
    sta ptr0
    jsr crew_row
    jsr crew_row
    jsr crew_row
@pn:
    lda q_on
    jeq @x
    inc q_t
    ldy #FIND_LOOK
    cmp #1
    beq @go
    cmp #2
    beq @look
    cmp #3
    beq @huh
    ; back to the cooler
    lda q_x
    sec
    sbc #14
    sta q_x
    cmp #.loword(-16*16)
    bpl @walk
    stz q_on
    bra @x
@go:
    lda q_x
    clc
    adc #12
    sta q_x
    cmp q_to
    bmi @walk
    lda #2
    sta q_on
    stz q_t
    bra @frame
@walk:
    lda q_t
    and #$0008
    beq @w2
    ldy #FIND_WALK1
    bra @frame
@w2:
    ldy #FIND_WALK2
    bra @frame
@look:
    lda q_t
    cmp #70
    bcc @frame
    lda #3
    sta q_on
    stz q_t
    bra @frame
@huh:
    ldy #FIND_SHRUG
    lda q_t
    cmp #60
    bcc @frame
    lda #4
    sta q_on
    stz q_t
@frame:
    cpy q_cur
    beq @x
    lda txt_dirty
    and #$00FF
    ora dmaq_len
    bne @x
    sty q_cur
    tya
    asl a
    tax
    lda find_ofs,x
    ldx #(VRAM_OBJTILES + 136*16)
    jsr crew_up
@x:
    A8
    rts

.a16
; A = offset in arch_crew, X = VRAM: two rows of 8 tiles
crew_up:
    jsr crew_one
    bra crew_row
; A = offset in arch_crew, X = VRAM: eight tiles
crew_one:
    clc
    adc #.loword(arch_crew)
    sta ptr0
    lda #256
    sta tmp0
    A8
    lda #^arch_crew
    sta ptr0+2
    lda #$80
    jsl dma_queue
    A16
    rts
crew_row:
    txa
    clc
    adc #256
    tax
    lda ptr0
    clc
    adc #256
    sta ptr0
    A8
    lda #$80
    jsl dma_queue
    A16
    rts
.a8

; the flag: hangs, stirs or stands straight out, a frame at a time into its nine tiles, whenever nothing bigger is going up
flag_run:
    A16
    lda fwind
    bpl @p
    eor #$FFFF
    inc a
@p:
    ldx #$0006              ; straight out: a wave every 20 frames
    ldy #$0033
    cmp #26
    bcs @f
    ldx #$0002              ; stirring: every 36
    ldy #$001C
    cmp #4
    bcs @f
    lda f_ph                ; hanging: it shifts now and then
    clc
    adc #$0006
    sta f_ph
    and #$0200
    xba
    lsr a
    bra @w
@f:
    stx z_a
    tya
    clc
    adc f_ph
    sta f_ph
    xba
    and #$0003
    clc
    adc z_a
@w:
    cmp f_cur
    beq @x
    tay
    lda txt_dirty
    and #$00FF
    ora dmaq_len
    bne @x
    sty f_cur
    stz f_side
    lda fwind
    bpl @r
    inc f_side
@r:
    tya
    asl a
    asl a
    asl a
    asl a
    asl a
    sta z_a                 ; * 32
    asl a
    asl a
    asl a                   ; * 256
    clc
    adc z_a                 ; * 288
    clc
    adc #.loword(arch_flag)
    sta ptr0
    lda #288
    sta tmp0
    A8
    lda #^arch_flag
    sta ptr0+2
    ldx #(VRAM_OBJTILES + 96*16)
    lda #$80
    jsl dma_queue
    rts
@x:
    A8
    rts

; ==================================================================
; which way the archer stands, and that frame's tiles
archer_pose:
    A16
    lda st
    asl a
    tax
    jmp (.loword(@tab),x)
@tab: .addr @aim, @drw, @fly, @hit, @idle, @idle, @over, @idle
@idle:
    ldy #AR_IDLE
    jmp @set
@aim:
    lda shot
    beq @a2
    lda st_t
    ldy #AR_NOCK            ; another arrow from the quiver
    cmp #14
    jcc @set
@a2:
    lda half_t              ; a tap: some way back, and forward again
    beq @a3
    ldy #AR_DRAW1
    cmp #7
    jcc @set
    cmp #(EASE - 4)
    jcs @set
    ldy #AR_DRAW2
    jmp @set
@a3:
    lda st_t
    ldy #AR_IDLE
    cmp #26
    jcc @set
    ldy #AR_RAISE
    jmp @set
@drw:
    ldy #AR_RAISE
    lda draw_t
    cmp #5
    jcc @set
    ldy #AR_DRAW1
    cmp #14
    bcc @set
    ldy #AR_DRAW2
    cmp #26
    bcc @set
    ldy #AR_DRAW3
    bra @set
@fly:
    ldy #AR_LOOSE           ; the hand comes off the string, and he holds it there
    lda st_t
    cmp #4
    bcc @set
    ldy #AR_LOOSE2
    cmp #30
    bcc @set
    ldy #AR_LOWER
    cmp #38
    bcc @set
    ldy #AR_WATCH
    bra @set
@hit:
    ldx shot
    lda res-1,x
    and #$00FF
    ldy #AR_WATCH
    cmp #1
    beq @yes
    cmp #7
    beq @yes
    cmp #6
    bne @set
    lda st_t
    cmp #10
    bcc @set
    ldy #AR_SAD
    bra @set
@over:
    ldy #AR_SAD
    lda over
    bne @set
    lda n_on
    cmp #4
    bcs @yes
    ldy #AR_SAD
    bra @set
@yes:
    ldy #AR_CHEER
    lda st_t
    and #$0008
    beq @set
    ldy #AR_CHEER2
@set:
    cpy #AR_CHEER
    beq @w
    cpy #AR_CHEER2
    beq @w
    lda a_cur
    cmp #AR_CHEER
    beq @dn
    cmp #AR_CHEER2
    beq @dn
    cpy #AR_WATCH           ; from the follow-through: by way of half down
    bne @dn2
    cmp #AR_LOOSE2
    bne @dn2
    lda #4
    sta a_low
    bra @dn2
@dn:
    lda a_low
    bne @dn2
    lda #9                  ; the arms come down first
    sta a_low
@dn2:
    lda a_low
    beq @w
    dec a_low
    ldy #AR_LOOSE2
    cmp #6
    bcs @w
    ldy #AR_LOWER
@w:
    sty a_want
    jsr look_which
    sta h_want
    cmp h_cur
    bne @up
    cpy a_cur
    beq @x
@up:
    lda txt_dirty           ; not in the same blank as the text map
    and #$00FF
    bne @x
    lda dmaq_len
    bne @x
    lda h_want
    cmp h_cur
    beq @b0
    sta h_cur
    phy
    jsr head_send
    ply
@b0:
    cpy a_cur
    beq @x
    sty a_cur
    tya
    asl a
    tax
    lda ar_ofs,x
    ldy ar_bank,x
    bne @b2
    clc
    adc #.loword(arch_men)
    bra @b
@b2:
    clc
    adc #.loword(arch_men2)
@b:
    sta ptr0
    lda ar_lens,x
    sta tmp0
    A8
    lda #^arch_men
    cpy #0
    beq @b3
    lda #^arch_men2
@b3:
    sta ptr0+2
    ldx #VRAM_OBJTILES
    lda #$80
    jsl dma_queue
    A16
@x:
    A8
    rts

; ------------------------------------------------------------------
; Y = the body's frame -> A = which way the head's turned. While the ATV swaps the targets they look round at us
.a16
look_which:
    lda h_turn
    ldx st
    cpx #S_TOW
    bne @back
    cpy #AR_IDLE
    bne @back
    cmp #LOOK_T
    bcs @t
    inc a
    bra @t
@back:
    cmp #0
    beq @t
    dec a
@t:
    sta h_turn
    cpy #AR_IDLE
    bne @own
    ldx #LK_BACK
    cmp #(LOOK_T/2 - 2)
    bcc @x
    ldx #LK_TURN
    cmp #(LOOK_T/2 + 3)
    bcc @x
    ldx #LK_LOOK
@x:
    txa
    rts
@own:
    lda ar_look,y
    and #$00FF
    rts

; h_cur's blocks, off to VRAM: the top halves, then the bottoms
head_send:
    lda h_cur
    asl a
    clc
    adc h_cur
    clc
    adc h_who
    tax
    lda ar_heads,x
    sta ptr0
    lda ar_heads+2,x
    and #$00FF
    sta ptr0+2
    ldy #$0001
    lda [ptr0]
    and #$00FF
    asl a
    sta hd_n
    ldx #$0000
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

; the head, on the neck of the frame that's up
draw_head:
    ldy a_cur
    lda ar_px,y
    and #$00FF
    clc
    adc spr_x
    sta z_a
    lda ar_py,y
    and #$00FF
    clc
    adc spr_y
    sta z_b
    ldy oam_idx
    ldx #$0000
@l:
    cpy #512
    bcs @x
    lda hd_xy,x
    and #$00FF
    eor #$0080
    sec
    sbc #$0080
    clc
    adc z_a
    sta tmp0
    clc
    adc #16
    cmp #272
    bcs @n
    lda hd_xy+1,x
    and #$00FF
    eor #$0080
    sec
    sbc #$0080
    clc
    adc z_b
    cmp #224
    bcc @on
    cmp #.loword(-15)
    bcc @n
@on:
    sta oam_buf+1,y
    txa
    ora #($3E00 | HEAD_AT | 7 << 9)
    sta oam_buf+2,y
    A8
    lda tmp0
    sta oam_buf,y
    lda tmp0+1
    and #$01
    ora #$02
    sta hi_v,y
    A16
    iny
    iny
    iny
    iny
@n:
    inx
    inx
    cpx hd_n
    bcc @l
@x:
    sty oam_idx
    rts

; ==================================================================
; particles
.a16
; -> X = a free slot (or the oldest-looking one). Keeps Y.
part_new:
    ldx #$0000
@l:
    lda pt_ms,x
    beq @x
    inx
    inx
    cpx #(NPART*2)
    bne @l
    ldx #$0000
@x:
    rts

; A = metasprite: slot X at the arrow, standing still
part_here:
    sta pt_ms,x
    lda ex
    sta pt_x,x
    lda ey
    sta pt_y,x
    stz pt_vx,x
    stz pt_vy,x
    stz pt_g,x
    rts
.a8

particles:
    A16
    ldx #$0000
@l:
    lda pt_ms,x
    beq @n
    dec pt_t,x
    beq @die
    lda pt_vy,x
    clc
    adc pt_g,x
    sta pt_vy,x
    clc
    adc pt_y,x
    sta pt_y,x
    lda pt_x,x
    clc
    adc pt_vx,x
    sta pt_x,x
    clc
    adc #(16*16)
    cmp #(290*16)
    bcc @n
@die:
    ; a splash or a puff has a second frame
    lda pt_ms,x
    cmp #.loword(ms_splash0)
    beq @s2
    cmp #.loword(ms_dust0)
    beq @d2
    cmp #.loword(ms_dust1)
    beq @d3
    stz pt_ms,x
    bra @n
@s2:
    lda #.loword(ms_splash1)
    bra @2
@d3:
    lda #.loword(ms_dust2)
    bra @2
@d2:
    lda #.loword(ms_dust1)
@2:
    sta pt_ms,x
    lda #8
    sta pt_t,x
@n:
    inx
    inx
    cpx #(NPART*2)
    bne @l
    A8
    rts

; six of something from the arrow: X = metasprite
spray:
    A16
    stx z_a
    ldy #$0000
@l:
    jsr part_new
    lda z_a
    jsr part_here
    lda sp_vx,y
    sta pt_vx,x
    lda sp_vy,y
    sta pt_vy,x
    lda #2
    sta pt_g,x
    tya
    clc
    adc #26
    sta pt_t,x
    iny
    iny
    cpy #12
    bne @l
    A8
    rts
sp_vx:  .word 22, .loword(-24), 10, .loword(-9), 30, .loword(-31)
sp_vy:  .word .loword(-34), .loword(-30), .loword(-44), .loword(-40), .loword(-16), .loword(-14)

splinters:
    ldx #.loword(ms_splint)
    bra spray
sparkle:
    ldx #.loword(ms_spark)
    bra spray
leaves:
    ldx #.loword(ms_leaf)
    bra spray

; the arrow bounces off somebody
bounce:
    A16
    jsr part_new
    lda #.loword(ms_gst)
    jsr part_here
    lda #26
    sta pt_vx,x
    lda #.loword(-50)
    sta pt_vy,x
    lda #3
    sta pt_g,x
    lda #60
    sta pt_t,x
    A8
    rts

; ==================================================================
; sprites, front to back
draw:
    A16
    stz m_fl
    stz oam_idx
    ; ---- the close-up ----
    lda in_t
    jeq @noin
    lda in_x
    sta spr_x
    lda in_y
    sta spr_y
    ldy #$0000              ; arrows in the gold and the red
@ia:
    cpy a_n
    beq @iap
    phy
    tya
    asl a
    tay
    lda a_dx,y
    sta z_a
    lda a_dy,y
    sta z_b
    lda a_t,y
    sta z_c
    jsr in_pos
    bcs @ian
    lda z_c
    and #$0002
    lsr a
    clc
    adc spr_x
    sta spr_x
    ldx #.loword(ms_zoom0)
    jsr mspr
@ian:
    ply
    iny
    bra @ia
@iap:
    lda st                  ; the one on its way
    cmp #S_FLY
    bne @ipn
    lda p_dx
    sta z_a
    lda p_dy
    sta z_b
    jsr in_pos
    lda f_u
    xba
    and #$00FF
    eor #$FFFF
    clc
    adc #65                 ; 64 - u
    cmp #20
    bcs @ipn
    pha
    clc
    adc spr_x
    sta spr_x
    pla
    pha
    lsr a
    clc
    adc spr_y
    sta spr_y
    pla
    clc
    adc spr_y
    sta spr_y
    ldx #.loword(ms_zoom0)
    jsr mspr
@ipn:
    lda in_x
    sta spr_x
    lda in_y
    sta spr_y
    ldx #.loword(ms_inset)
    jsr mspr
@noin:
    ; ---- points ----
    lda pop_t
    beq @nopop
    jsr draw_pop
@nopop:
    ; ---- the pin ----
    lda st
    cmp #S_FLY
    bcs @noret
    jsr draw_ret
@noret:
    ; dandelion clocks nod
    lda #96
    sta spr_x
    lda #221
    sta spr_y
    ldx #.loword(ms_clock0)
    jsr mspr
    lda #132
    sta spr_x
    lda #228
    sta spr_y
    ldx #.loword(ms_clock1)
    jsr mspr
    stz z_e
    jsr draw_parts
    ; ---- the arrow ----
    lda st
    cmp #S_FLY
    bne @nofly
    lda a_cur               ; (while it's still in the hand, it isn't in the air)
    cmp #AR_LOOSE
    bcc @nofly
    lda f_x
    jsr px16
    sta spr_x
    lda f_y
    jsr px16
    sta spr_y
    lda f_u
    xba
    and #$00FF
    tax
    lda fl_z,x
    and #$00FF
    asl a
    tax
    lda flies,x
    tax
    jsr mspr
@nofly:
    jsr draw_archer
    ; ---- lawn chair ----
    lda #4
    sta spr_x
    lda #224
    sta spr_y
    lda p_cur
    bmi @nopal
    asl a
    tax
    lda pal_metas,x
    tax
    jsr mspr
@nopal:
    jsr draw_goose
    lda tkind               ; (the near ATV is this side of whoever's looking)
    bne @far
    jsr draw_k
@far:
    jsr draw_folk
    lda tkind
    beq @near
    jsr draw_k
@near:
    jsr draw_atv
    ; ---- arrows in the target ----
    ldy #$0000
@st:
    cpy a_n
    beq @stx
    phy
    tya
    asl a
    tay
    lda a_dx,y
    clc
    adc tx
    jsr px16
    sta spr_x
    lda a_dy,y
    clc
    adc ty
    jsr px16
    sta spr_y
    lda a_t,y
    beq @s0
    and #$0002
    clc
    adc #2
@s0:
    ldx end_n
    beq @sn
    clc
    adc #6
@sn:
    tax
    lda stucks,x
    tax
    jsr mspr
    ply
    iny
    bra @st
@stx:
    ; ---- arrows in the grass ----
    ldy #$0000
@gr:
    cpy g_n
    beq @grx
    phy
    tya
    asl a
    tay
    lda g_x,y
    jsr px16
    sta spr_x
    lda g_y,y
    jsr px16
    sta spr_y
    ldx #.loword(ms_gst)
    jsr mspr
    ply
    iny
    bra @gr
@grx:
    jsr draw_things
    lda #1
    sta z_e
    jsr draw_parts          ; dust, fluff, sparkles last: if sprites run out, only specks go
    ; put away what last frame used and this one didn't
    ldx oam_idx
    txa
    cmp oam_was
    bcs @put
    A8
    lda #$F0
@pa:
    sta oam_buf+1,x
    inx
    inx
    inx
    inx
    cpx oam_was
    bcc @pa
    A16
@put:
    lda oam_idx
    sta oam_was
    ; pack the high table
    A16
    lda oam_idx
    beq @x
    dec a
    lsr a
    lsr a
    lsr a
    lsr a
    tax                     ; last byte
    asl a
    asl a
    asl a
    asl a
    tay
    A8
@hp:
    lda hi_v+12,y
    asl a
    asl a
    ora hi_v+8,y
    asl a
    asl a
    ora hi_v+4,y
    asl a
    asl a
    ora hi_v,y
    sta oam_hi,x
    A16
    tya
    sec
    sbc #16
    tay
    A8
    dex
    bpl @hp
@x:
    A8
    ; (slots past the end keep last frame's bits: they're parked off-screen)
    rts

flies:  .addr ms_fly0, ms_fly1, ms_fly2, ms_fly3, ms_fly4, ms_fly5
stucks: .addr ms_stn0, ms_stn1, ms_stn2, ms_stf0, ms_stf1, ms_stf2

.a16
; z_a z_b off the bullseye -> spr_x spr_y in the close-up; carry set = outside
in_pos:
    ldx tkind
    lda e_k,x
    sta z_m
    lda z_a
    jsr fmul
    pha
    clc
    adc #19
    cmp #39
    pla
    bcs @x
    adc in_x
    sta spr_x
    lda z_b
    jsr fmul
    pha
    clc
    adc #19
    cmp #39
    pla
    bcs @x
    adc in_y
    sta spr_y
    clc
@x:
    rts

draw_ret:
    lda px
    jsr px16
    sta spr_x
    lda py
    jsr px16
    sta spr_y
    ldx #.loword(ms_cross)
    lda end_n
    cmp #1
    bne @pin
    ldx #.loword(ms_ticks)  ; (a small face: leave it in view)
@pin:
    jsr mspr
    lda draw_t
    beq @x
    cmp #SHAKE
    bcs @hot
    cmp #FULL
    bcs @lock
    lsr a
    lsr a
    lsr a
    asl a
    tax
    lda #$7FFF              ; white
    bra @c
@lock:
    ldx #8
    lda tick
    and #$0008
    beq @g
    lda #$7FFF
    bra @c
@g:
    lda #$131F              ; gold: now
    bra @c
@hot:
    ldx #6
    lda tick
    and #$0002
    beq @h
    ldx #8
@h:
    lda #$211F              ; red: too long
@c:
    cmp ret_c
    beq @same
    sta ret_c
    sta pal_buf + 2*(128 + 3*16 + 13)
    A8
    inc pal_dirty
    A16
@same:
    lda end_n
    cmp #1
    bne @rg
    cpx #5
    bcs @y                  ; far: the ring closes to the ticks and goes
@rg:
    lda rings,x
    tax
    jsr mspr
    rts
@x:
    lda #$7FFF
    cmp ret_c
    beq @y
    sta ret_c
    sta pal_buf + 2*(128 + 3*16 + 13)
    A8
    inc pal_dirty
    A16
@y:
    rts
rings:  .addr ms_ring0, ms_ring1, ms_ring2, ms_ring3, ms_ring4

; pop_v with a sign in front ($8000 = minus: -25 and -125 are all there is)
draw_pop:
    lda pop_y
    sta spr_y
    lda pop_v
    bpl @p
    lda pop_x               ; what it cost, in red
    sta spr_x
    ldx #.loword(ms_oops25)
    lda pop_v
    cmp #($8000 + 25)
    beq @m
    ldx #.loword(ms_oops125)
@m:
    jmp mspr
@p:
    lda pop_x
    sec
    sbc #14
    sta spr_x
    ldx #.loword(ms_dig10)
    jsr mspr
    lda pop_v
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
    ldy RDMPYL
    sty z_a
    cmp #0
    beq @t
    jsr @dig
@t:
    lda z_a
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
    ldy RDMPYL
    sty z_a
    jsr @dig
    lda z_a
@dig:
    asl a
    tax
    lda digs,x
    tax
    lda spr_x
    clc
    adc #7
    sta spr_x
    jmp mspr
digs:   .addr ms_dig0, ms_dig1, ms_dig2, ms_dig3, ms_dig4, ms_dig5, ms_dig6, ms_dig7, ms_dig8, ms_dig9

draw_parts:
    ldy #$0000
@l:
    ldx pt_ms,y
    beq @n
    lda #0
    cpx #.loword(ms_dust0)
    beq @du
    cpx #.loword(ms_dust1)
    beq @du
    cpx #.loword(ms_dust2)
    beq @du
    cpx #.loword(ms_fluff0)
    beq @du
    cpx #.loword(ms_fluff1)
    beq @du
    cpx #.loword(ms_spark)
    beq @du
    cpx #.loword(ms_splint)
    bne @nd
@du:
    inc a
@nd:
    cmp z_e
    bne @n
    lda pt_x,y
    jsr px16
    sta spr_x
    lda pt_y,y
    jsr px16
    sta spr_y
    lda goo_on              ; (goose, archer, chair and crew fill these lines: the fluff gives way)
    beq @ok
    cpx #.loword(ms_fluff0)
    beq @flu
    cpx #.loword(ms_fluff1)
    bne @ok
@flu:
    lda spr_y
    sec
    sbc #162
    cmp #26
    bcc @n
@ok:
    cpx #.loword(ms_canf)   ; the can tumbles
    bne @d
    lda tick
    and #$0004
    beq @d
    lda #$0040
    sta m_fl
@d:
    phy
    jsr mspr
    ply
    stz m_fl
@n:
    iny
    iny
    cpy #(NPART*2)
    bne @l
    rts

draw_archer:
    ; leans a little towards the pin, breathes, shakes
    lda px
    sec
    sbc #(120*16)
    jsr px16
    jsr px16
    asl a
    clc
    adc #AX0
    sta spr_x
    lda low
    lsr a
    lsr a
    clc
    adc spr_x
    sta spr_x
    lda tick
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    and #$0001
    clc
    adc #AY0
    clc
    adc low
    sta spr_y
    lda st
    cmp #S_DRAW
    bne @k
    lda draw_t
    cmp #SHAKE
    bcc @k
    lda tick
    and #$0001
    clc
    adc spr_x
    sta spr_x
@k:
    lda st
    cmp #S_FLY
    bne @r
    lda st_t
    cmp #5
    bcs @r
    lda spr_x               ; the kick
    clc
    adc #2
    sta spr_x
@r:
    lda a_cur
    bmi @x
    asl a
    tax
    lda af_metas,x          ; what's in front of the face
    beq @bare
    tax
    jsr mspr
@bare:
    jsr draw_head
    lda a_cur
    asl a
    tax
    lda ar_metas,x
    tax
    jsr mspr
    ldx #.loword(ms_legs)
    jsr mspr
    ldy a_cur               ; the string he has just let go of: it hums, either side of straight, less and less
    cpy #AR_LOOSE
    beq @hum
    cpy #AR_LOOSE2
    bne @nhum
@hum:
    jsr draw_hum
@nhum:
    lda a_cur               ; the feathers show through a hole in the archer
    asl a
    tax
    lda ar_fx,x
    clc
    adc spr_x
    sta spr_x
    lda ar_fy,x
    clc
    adc spr_y
    sta spr_y
    ldx #.loword(ms_feather)
    jsr mspr
@x:
    rts

; Y = the frame it is for
draw_hum:
    lda spr_x
    pha
    lda spr_y
    pha
    cpy #AR_LOOSE
    beq @a
    lda #HUM_X2
    ldx #HUM_Y2
    bra @b
@a:
    lda #HUM_X1
    ldx #HUM_Y1
@b:
    clc
    adc spr_x
    sta spr_x
    txa
    clc
    adc spr_y
    sta spr_y
    ldx #.loword(ms_hum0)
    lda st                  ; (on the way down from a cheer it's quiet)
    cmp #S_FLY
    bne @d
    lda st_t
    cmp #26
    bcs @d
    ldy #$0000
    cmp #13
    bcc @w
    ldy #$0004
    lsr a                   ; slower as it dies
@w:
    lsr a
    bcc @l
    iny
    iny
@l:
    ldx hums,y
@d:
    jsr mspr
    pla
    sta spr_y
    pla
    sta spr_x
    rts
hums:   .addr ms_hum3, ms_hum4, ms_hum1, ms_hum2

; the one who looks for arrows, HEY!
draw_folk:
    lda hey_t
    beq @nh
    lda hey_x
    clc
    adc #6
    sta spr_x
    lda hey_y
    sta spr_y
    ldx #.loword(ms_hey)
    jsr mspr
@nh:
    lda q_on
    beq @nq
    lda q_cur
    bmi @nq
    lda q_x
    jsr px16
    sta spr_x
    lda #166
    sta spr_y
    lda q_on
    cmp #4
    beq @fl
    cmp #2
    bne @nf
    lda q_t                 ; left a bit, right a bit
    and #$0020
    beq @nf
@fl:
    lda #$0040
    sta m_fl
@nf:
    lda q_cur
    asl a
    tax
    lda find_metas,x
    tax
    jsr mspr
    stz m_fl
    lda q_on
    cmp #3
    bne @nq
    lda spr_x
    clc
    adc #6
    sta spr_x
    lda #127
    sta spr_y
    ldx #.loword(ms_huh)
    jsr mspr
@nq:
    rts

; the goose
draw_goose:
    lda goo_on
    beq @ng
    lda goo_x
    jsr px16
    sta spr_x
    lda #178
    sta spr_y
    lda goo_on
    cmp #2
    beq @mad
    lda tick
    ldx goo_on
    cpx #3
    beq @run
    lsr a
@run:
    and #$0004
    beq @g2
    ldx #.loword(ms_goose_walk1)
    bra @gd
@g2:
    ldx #.loword(ms_goose_walk2)
    bra @gd
@mad:
    lda goo_t
    cmp #90
    bcs @g2
    and #$0002              ; it is vibrating
    lsr a
    clc
    adc spr_x
    sta spr_x
    ldx #.loword(ms_goose_honk)
    jsr mspr
    lda spr_x
    clc
    adc #11
    sta spr_x
    lda goo_t
    and #$0008
    beq @gs
    lda #147
    sta spr_y
    ldx #.loword(ms_honk)
@gd:
    jsr mspr
@gs:
    lda goo_x
    jsr px16
    sta spr_x
    lda #179
    sta spr_y
    ldx #.loword(ms_shadg)
    jsr mspr
@ng:
    rts

; the ATV at work, near (end 1) or far (end 2)
draw_k:
    lda k_on
    bne @on
@no:
    rts
@on:
    lda tkind
    bne @r
    lda swap_n              ; (its tiles are still coming)
    bne @no
@r:
    lda k_x
    jsr px16
    sta spr_x
    lda tick
    and #$0002
    lsr a
    clc
    adc k_y
    sta spr_y
    ldy tkind
    lda st                  ; hauling: it backs up to the target, and faces left all along
    cmp #S_TOW
    bne @f
    lda #$0040
    sta m_fl
@f:
    ldx k_ms,y
    lda tick
    and #$0008
    beq @k
    ldx k_ms+4,y
@k:
    phy
    jsr mspr
    ply
    lda m_fl                ; the rope
    beq @kb
    stz m_fl
    lda st                  ; (once it's hitched up)
    cmp #S_TOW
    bne @ks
    lda k_ph
    beq @ks
    lda spr_x
    clc
    adc k_rp,y
    bra @kr
@kb:
    lda k_on
    cmp #2
    beq @ks
    lda st
    cmp #S_BRING
    bne @ks
    lda spr_x
    sec
    sbc #36
@kr:
    sta spr_x
    lda spr_y
    sec
    sbc #9
    sta spr_y
    phy
    ldx #.loword(ms_rope)
    jsr mspr
    ply
@ks:
    lda k_y
    clc
    adc #1
    sta spr_y
    lda k_x
    jsr px16
    sta spr_x
    ldx k_sh,y
    jmp mspr
k_sh:   .addr ms_shadn, ms_shadm
k_ms:   .addr ms_near0, ms_mini0, ms_near1, ms_mini1
k_rp:   .word 33, 19

; end 3's: the trailer's own
draw_atv:
    lda swapped
    jeq @x
    lda tdir
    bpl @f
    lda #$0040
    sta m_fl
@f:
    jsr atv_x
    jsr px16
    sta z_a
    lsr a
    lsr a
    lsr a
    and #$0003
    tax
    lda atv_bob,x
    and #$00FF
    clc
    adc #160
    sta z_b
    ; WOO!
    lda drv_t
    bne @ducks
    inc drv_w
    lda drv_w
    and #$007F
    cmp #72
    bcs @sit
    lda z_a
    clc
    adc #8
    sta spr_x
    lda #108
    sta spr_y
    lda m_fl
    pha
    stz m_fl
    ldx #.loword(ms_woo)
    jsr mspr
    pla
    sta m_fl
    ldx #.loword(ms_drv_woo)
    lda drv_w
    and #$0008
    lsr a
    lsr a
    lsr a
    clc
    adc z_b
    sbc #12
    bra @drv
@ducks:
    lda z_a
    clc
    adc #8
    sta spr_x
    lda #124
    sta spr_y
    lda m_fl
    pha
    stz m_fl
    ldx #.loword(ms_hey)
    jsr mspr
    pla
    sta m_fl
    ldx #.loword(ms_drv_duck)
    lda z_b
    sec
    sbc #16
    bra @drv
@sit:
    ldx #.loword(ms_drv_sit)
    lda z_b
    sec
    sbc #14
@drv:
    sta spr_y
    lda z_a
    sta spr_x
    jsr mspr
    ; the hubs: one tile, a quarter turn at a time
    lda z_b
    sec
    sbc #9
    sta spr_y
    lda m_fl
    pha
    lda z_a
    lsr a
    lsr a
    and #$0003
    asl a
    tax
    lda lug_f,x
    sta m_fl
    lda 1,s
    beq @hr
    lda z_a
    clc
    adc #16
    sta spr_x
    ldx #.loword(ms_lug)
    jsr mspr
    lda z_a
    sec
    sbc #15
    bra @h2
@hr:
    lda z_a
    sec
    sbc #16
    sta spr_x
    ldx #.loword(ms_lug)
    jsr mspr
    lda z_a
    clc
    adc #15
@h2:
    sta spr_x
    ldx #.loword(ms_lug)
    jsr mspr
    pla
    sta m_fl
    lda z_a
    sta spr_x
    lda z_b
    sta spr_y
    ldx #.loword(ms_atv)
    jsr mspr
    stz m_fl
    lda #160
    sta spr_y
    ldx #.loword(ms_shad)
    jsr mspr
@x:
    rts
atv_bob: .byte 0, 1, 0, 1
lug_f:  .word $0000, $0040, $00C0, $0080

; can, pie, balloon, cloud, flag, clock
draw_things:
    lda can_on
    cmp #1
    bne @nc
    lda #242
    sta spr_x
    lda #124
    sta spr_y
    ldx #.loword(ms_can)
    jsr mspr
@nc:
    lda #47
    sta spr_x
    lda #130
    sta spr_y
    ldx #.loword(ms_pie)
    lda pie_on
    cmp #1
    beq @pd
    ldx #.loword(ms_splat)
    lda #126
    sta spr_y
@pd:
    jsr mspr
    lda win_x               ; that window
    beq @nw
    sta spr_x
    lda #70
    sta spr_y
    ldx #.loword(ms_crack)
    jsr mspr
@nw:
    lda bal_on
    beq @nb
    lda bal_x
    jsr px16
    sta spr_x
    lda bal_y
    sta spr_y
    ldx #.loword(ms_balloon)
    jsr mspr
@nb:
    lda bal_t
    beq @nbt
    lda bal_x
    jsr px16
    sta spr_x
    lda bal_y
    sta spr_y
    ldx #.loword(ms_bpop)
    jsr mspr
@nbt:
    lda cl_on
    beq @ncl
    jsr draw_cloud
@ncl:
    ldx f_cur               ; the flag
    bmi @nf
    lda #191
    sta spr_x
    lda #104
    sta spr_y
    lda f_side
    beq @wp
    lda #$0040
    sta m_fl
@wp:
    txa
    asl a
    tax
    lda flag_metas,x
    tax
    jsr mspr
    stz m_fl
@nf:
    rts

draw_cloud:
    lda cl_x
    jsr px16
    sta spr_x
    lda #62
    sta spr_y
    lda cl_t
    beq @nap
    cmp #18
    bcs @oh
    and #$0002
    clc
    adc spr_x
    sta spr_x
@oh:
    ldx #.loword(ms_ouch)
    bra @f
@nap:
    ldx #.loword(ms_nap)
@f:
    phx
    lda cl_t                ; its arrow on the way back down
    cmp #64
    bcc @na
    cmp #92
    bcs @na
    sbc #63                 ; (carry clear: - 64)
    sta z_a
    asl a
    asl a
    asl a
    clc
    adc z_a                 ; 0..252
    sta z_m
    lda tx
    sec
    sbc cl_x
    jsr fmul
    clc
    adc cl_x
    jsr px16
    pha
    ldx tkind
    lda ty
    jsr px16
    sec
    sbc e_fu,x
    sec
    sbc #62
    jsr fmul
    clc
    adc #62
    ply
    ldx spr_x
    phx
    sty spr_x
    ldy spr_y
    phy
    sta spr_y
    ldx #.loword(ms_fly2)
    jsr mspr
    pla
    sta spr_y
    pla
    sta spr_x
@na:
    plx
    lda spr_y
    clc
    adc #2
    sta spr_y
    jsr mspr
    lda spr_y
    sec
    sbc #2
    sta spr_y
    ldx #.loword(ms_cloud)
    jmp mspr

; ------------------------------------------------------------------
; mspr: X = pieces (count word, then dx dy tile+attr words, size byte), at spr_x spr_y;
; m_fl not 0 = mirrored. A16 in and out, keeps spr_x spr_y; uses A X Y tmp0 tmp1.
; Every sprite in the event goes through here, so it is written for speed.
mspr:
    lda m_fl
    bne mspr_f
    lda a:0,x
    sta tmp1
    inx
    inx
    ldy oam_idx
@l:
    lda a:0,x
    clc
    adc spr_x
    sta tmp0
    clc
    adc #16
    cmp #272
    bcs @n
    lda a:2,x
    clc
    adc spr_y
    cmp #224
    bcc @on
    cmp #.loword(-15)
    bcc @n
@on:
    cpy #512
    bcs @n
    sta oam_buf+1,y
    lda a:4,x
    sta oam_buf+2,y
    A8
    lda tmp0
    sta oam_buf,y
    lda tmp0+1
    and #$01
    ora a:6,x
    sta hi_v,y
    A16
    iny
    iny
    iny
    iny
@n:
    txa
    clc
    adc #7
    tax
    dec tmp1
    bne @l
    sty oam_idx
    rts
mspr_f:
    xba                     ; $40 mirrored, $80 upside down (single tiles only)
    sta m_ex
    lda a:0,x
    sta tmp1
    inx
    inx
    ldy oam_idx
@l:
    lda a:6,x               ; 0 or 2: 8 or 16 wide
    and #$0002
    asl a
    asl a
    clc
    adc #8
    clc
    adc a:0,x
    eor #$FFFF
    sec
    adc spr_x
    sta tmp0
    clc
    adc #16
    cmp #272
    bcs @n
    lda a:2,x
    clc
    adc spr_y
    cmp #224
    bcc @on
    cmp #.loword(-15)
    bcc @n
@on:
    cpy #512
    bcs @n
    sta oam_buf+1,y
    lda a:4,x
    eor m_ex
    sta oam_buf+2,y
    A8
    lda tmp0
    sta oam_buf,y
    lda tmp0+1
    and #$01
    ora a:6,x
    sta hi_v,y
    A16
    iny
    iny
    iny
    iny
@n:
    txa
    clc
    adc #7
    tax
    dec tmp1
    bne @l
    sty oam_idx
    rts
.a8

; ==================================================================
; text: row 1 ROUND / TIME / SCORE, row 2 the nine arrows / WIND, rows 4-8 callouts and the coach, on boards
hud_full:
    jsl txt_clear
    A16
    lda #$000F
    sta hud_d
    lda #$FFFF
    sta wshown
    stz c_now
    A8
    PRINT 21, 1, TP_WHITE, str_score
    rts

hud:
    jsr say_out
    bcc :+
    rts
:   ; the score rolls up
    A16
    lda s_disp
    cmp s_now
    beq @ns
    bcs @dn
    clc
    adc #20
    cmp s_now
    bcc @st
    lda s_now
    bra @st
@dn:
    lda s_now
@st:
    sta s_disp
    lda hud_d
    ora #$0001
    sta hud_d
@ns:
    ; the wind as chevrons, when that changes
    lda wind
    bpl @wp
    eor #$FFFF
    inc a
@wp:
    clc
    adc #8
    lsr a
    lsr a
    lsr a
    lsr a
    ldx wind
    bpl @wq
    ora #$0080
@wq:
    cmp wshown
    beq @nw
    sta wshown
    lda hud_d
    ora #$0004
    sta hud_d
@nw:
    A8
    lda hud_d
    bit #$01
    beq @1
    lda tick                ; (every other frame: the stances want a turn too)
    lsr a
    bcc @1
    ldx s_disp
    stx tmp1
    ldx #(1*32+27)
    ldy #4
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_num
@1:
    lda hud_d
    bit #$02
    beq @2
    jsr hud_pips
@2:
    lda hud_d
    bit #$04
    beq @3
    jsr hud_wind
@3:
    lda hud_d
    bit #$08
    beq @4
    jsr hud_end
@4:
    lda tick                ; (still owed)
    and #$01
    eor #$01
    and hud_d
    sta hud_d
    stz hud_d+1
    ; callouts time out
    A16
    lda m_t
    beq @c
    dec m_t
    bne @c
    A8
    jsr say_clear
@c:
    A8
    jsr plate
    jmp coach

hud_end:
    PRINT 1, 1, TP_WHITE, str_end
    ldx #(1*32+7)
    lda end_n
    clc
    adc #('1' - 32)
    sta tmp2
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_char
    ; the light is going: seconds left
    A16
    lda clk
    cmp #(15*60)
    bcs @x
    sta WRDIVL
    A8
    lda #60
    sta WRDIVB
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    ldx RDDIVL
    inx
    stx tmp1
    ldx #(1*32+17)
    ldy #2
    lda #($20 | (TP_RED << 2))
    jsl txt_num
    PRINT 12, 1, TP_RED, str_time
@x:
    A8
    rts

; nine arrows, three by three: to come, or what they did: a bull, the ring from 4 (red) down to 1 (foam), - lost, a heart for
; what nobody told you to shoot
hud_pips:
    ldy #$0000
    ldx #(2*32+1)
@l:
    phy
    lda res,y
    phx
    TAXB
    lda pip_t,x
    sta tmp2
    lda pip_c,x
    plx
    cpy shot
    bne @o
    ldy st                  ; the one in your hand
    cpy #S_FLY
    bcs @o
    lda #($20 | (TP_YELLOW << 2))
@o:
    jsl txt_char
    ply
    iny
    inx
    inx
    cpy #3
    beq @g
    cpy #6
    bne @n
@g:
    inx
@n:
    cpy #9
    bne @l
    rts
pip_t:  .byte TXT_ARROW_U, TXT_MEDAL, '4' - 32, '3' - 32, '2' - 32, '1' - 32, '-' - 32, TXT_HEART
pip_c:  .byte $20|(TP_WHITE<<2), $20|(TP_YELLOW<<2), $20|(TP_RED<<2), $20|(TP_CYAN<<2), $20|(TP_GREY<<2), $20|(TP_GREEN<<2), $20|(TP_GREY<<2), $20|(TP_PINK<<2)

hud_wind:
    PRINT 22, 2, TP_WHITE, str_wind_
    lda wshown
    and #$7F
    beq @calm
    sta z_i
    lda #TXT_ARROW_R
    bit wshown
    bpl @r
    lda #TXT_ARROW_L
@r:
    sta tmp2
    A16                     ; (the last one under the score's last digit)
    lda z_i
    and #$00FF
    eor #$FFFF
    clc
    adc #(2*32+32)
    tax
    A8
    lda z_i                 ; (a breeze is white, then yellow, then red)
    dec a
    cmp #3
    bcc @k
    lda #2
@k:
    phx
    TAXB
    lda wind_c,x
    plx
    sta z_a
@l:
    lda z_a
    jsl txt_char
    inx
    dec z_i
    bne @l
    rts
@calm:
    PRINT 27, 2, TP_GREEN, str_calm
    rts
wind_c: .byte $20 | (TP_WHITE << 2), $20 | (TP_YELLOW << 2), $20 | (TP_RED << 2)

; X = callout, A = palette. Good news (yellow, pink), red and anything with a second line gets the big board, rows 4-8: carved letters
; with air round them, the second line under them in white. The rest is a small board, rows 4-6. It goes up from hud, a piece a
; frame and not on the frame of the hit itself, which has enough to do
say:
    stx say_p
    ldx #$0000
    stx sub_p
    stx say_w
    stx say_b
    cmp #TP_YELLOW
    beq @big
    cmp #TP_RED             ; (thin red letters on dark cedar are hard to read)
    beq @big
    cmp #TP_PINK
    bne @a
@big:
    inc say_b
@a:
    asl a
    asl a
    ora #$20
    sta say_a
    rts

; X = a second line in white
say_plain:
    stx sub_p
    ldx #$0000
    stx sub_n
    rts

; the second line: sub_s and the style points sub_v, if any
say_sub:
    ldx sub_v
    beq @x
    stx sub_n
    ldx sub_s
    stx sub_p
@x:
    rts

; carry set = busy this frame
say_out:
    ldx say_p
    bne @go
    clc
    rts
@go:
    lda say_w
    inc say_w
    cmp #1
    bcs @up
    sec                     ; (the hit has this frame to itself)
    rts
@up:
    beq @measure
    cmp #2
    jeq @board
    jmp @words
@measure:
    ; first: whatever was up comes down, and how long are they?
    jsr say_clear
    ldx say_p
    jsr line_len
    sty sub_l
    ldx sub_p
    beq @one
    lda #1
    sta say_b
    jsr sub_line
    ldx #.loword(sbuf)
    jsr line_len
    cpy sub_l
    bcc @one
    sty sub_l
@one:
    sec
    rts
@board:
    lda sub_l               ; two cells more than the words either side, one of them frame
    clc
    adc #4
    cmp #31
    bcc @w
    sbc #2
@w:
    sta tmp1
    lda #3
    ldx say_b
    beq @h
    inc a
    ldx sub_p
    beq @h
    inc a
@h:
    sta tmp1+1
    lda #32
    sec
    sbc tmp1
    lsr a
    A16
    and #$00FF
    clc
    adc #(4*32)
    tax
    A8
    lda #($20 | (TP_ORANGE << 2))
    jsl txt_box
    sec
    rts
@words:
    cmp #3
    bne @sub
    ldx say_p
    stx ptr0
    lda #^str_z1
    sta ptr0+2
    ldx #(5*32)
    lda say_b
    bne @carve
    lda say_a
    bra @plain
@carve:
    lda say_a
    jsl txt_big_centre
    lda say_a               ; carved red: hot at the top, as the gold ones are
    cmp #($20 | (TP_RED << 2))
    bne @warm
    ldx #62
@hot:
    lda txt_map+(5*64)+1,x
    and #$FC
    cmp #($20 | (TP_RED << 2))
    bne @cold
    lda txt_map+(5*64)+1,x
    and #$03
    ora #($20 | (TP_ORANGE << 2))
    sta txt_map+(5*64)+1,x
@cold:
    dex
    dex
    bpl @hot
@warm:
    ldx sub_p
    beq @done
    sec
    rts
@sub:
    ldx #.loword(sbuf)
    stx ptr0
    lda #$7E
    sta ptr0+2
    ldx #(7*32)
    lda #($20 | (TP_WHITE << 2))
@plain:
    pha
    lda #TXT_WIN
    sta txt_bg
    pla
    jsl txt_print_centre
    stz txt_bg
@done:
    ldx #$0000
    stx say_p
    stx sub_p
    stx say_w
    stx c_now
    ldx #110
    stx m_t
    sec
    rts

; X = a string -> Y = its length
line_len:
    ldy #$0000
@l:
    lda a:0,x
    beq @x
    inx
    iny
    bra @l
@x:
    rts

; sub_p, and sub_n points if any -> sbuf
sub_line:
    ldx sub_p
    ldy #$0000
    sty z_c
    sty z_d
@n:
    lda a:0,x
    sta sbuf,y
    beq @l
    inx
    iny
    bra @n
@l:
    ldx sub_n
    beq @x
    sty z_a
    ldx #$0000
    A16
    lda sub_n
@d:
    sec
    sbc pow,x
    bcc @lt
    inc z_c
    bra @d
@lt:
    adc pow,x
    pha
    A8
    lda z_c
    ora z_d                 ; (no zeros in front)
    beq @z
    sta z_d
    ldy z_a
    lda z_c
    clc
    adc #'0'
    sta sbuf,y
    iny
    sty z_a
@z:
    stz z_c
    A16
    pla
    inx
    inx
    cpx #8
    bne @d
    A8
    ldy z_a
    lda #$00
    sta sbuf,y
@x:
    rts
pow:    .word 1000, 100, 10, 1

; rows 4-8 bare again
say_clear:
    ldx #(4*32)
    A16
    lda #$0520
    sta tmp1
    stz c_now
    stz plate_t
    A8
    stz tmp2
    lda #$20
    jsl txt_fill
    rts

; he tapped: HOLD A, big, until it has been up a while or he does
plate:
    A16
    lda plate_d
    beq @up
    stz plate_d
    A8
    jsr say_clear
    ldx #PLATE_T
    stx plate_t
    ldx #$0000
    stx m_t
    PLATE 4, str_hold
    rts
@up:
    .a16
    lda plate_t
    beq @x
    dec plate_t
    beq @off
    lda draw_t              ; (he is: it has done its job)
    cmp #TAP
    bcc @x
@off:
    A8
    jmp say_clear
@x:
    A8
    rts

; the coach: one line, only until you've done it
coach:
    A16
    lda m_t
    ora say_p
    ora plate_t
    ora plate_d
    beq @free
    A8
    rts
@free:
    .a16
    ldx #$0000
    lda st
    beq @aim
    cmp #S_DRAW
    beq @drw
    jmp @show
@aim:
    lda st_t
    cmp #20
    jcc @show
    lda taught
    and #$0002
    bne @a2
    ldx #.loword(co_aim)
    bra @show
@a2:
    lda end_n
    beq @show
    cmp #1
    bne @a3
    lda taught
    and #$0004
    bne @show
    ldx #.loword(co_wr)
    lda wind
    bpl @show
    ldx #.loword(co_wl)
    bra @show
@a3:
    lda taught
    and #$0008
    bne @show
    ldx #.loword(co_lead)
    bra @show
@drw:
    lda draw_t
    cmp #SHAKE
    bcc @d2
    ldx #.loword(co_shake)
    bra @show
@d2:
    lda taught
    and #$0002
    bne @a2
    ldx #.loword(co_keep)
    lda draw_t
    cmp #FULL
    bcc @show
    ldx #.loword(co_go)
@show:
    cpx c_now
    beq @x
    stx c_now
    A8
    cpx #$0000
    bne @y
    ldx #(4*32)
    jsl txt_strip_off
    rts
@y:
    stx ptr0
    lda #^co_aim
    sta ptr0+2
    ldx #(4*32)
    lda #$20
    jsl txt_strip
    rts
@x:
    A8
    rts

co_aim:   .byte "D-PAD AIMS. HOLD A TO DRAW", 0
co_keep:  .byte "HOLD IT... WAIT FOR THE RING", 0
co_go:    .byte "RING'S SHUT! LET GO", 0
co_shake: .byte "ARMS SHAKING! LET GO!", 0
co_wr:    .byte "BLOWING RIGHT. AIM LEFT", 0
co_wl:    .byte "BLOWING LEFT. AIM RIGHT", 0
co_lead:  .byte "AIM AHEAD OF THE TARGET", 0

str_score: .byte "SCORE", 0
str_end:   .byte "ROUND  /3", 0
str_time:  .byte "TIME", 0
str_wind_: .byte "WIND     ", 0
str_calm:  .byte "CALM", 0

str_z1:    .byte "BULLSEYE!", 0
str_z2:    .byte "IN THE RED!", 0
str_z3:    .byte "SOMEWHERE IN THE BLUE", 0
str_z4:    .byte "THE BLACK RING", 0
str_z5:    .byte "FOAM IS FOAM", 0
str_robin: .byte "ROBIN HOOD!", 0
str_split: .byte "SPLIT YOUR OWN ARROW +", 0
str_streak: .byte "GOLD AFTER GOLD +", 0
str_hat:   .byte "HAT TRICK +", 0
str_wind:  .byte "WIND READER +", 0
str_mover: .byte "HIT IT ON THE MOVE +", 0
str_wow:   .byte "NOBODY SAID NOT TO +", 0
str_goose: .byte "NOT THE GOOSE!", 0
str_goose2: .byte "IT'S FINE. IT'S FURIOUS.", 0
str_driver: .byte "NOT THE DRIVER!", 0
str_driver2: .byte "THE BIG LIME ONE. BEHIND.", 0
str_finder: .byte "HEY! THAT ONE'S HELPING YOU", 0
str_bal:   .byte "PARTY'S OVER, BALLOON!", 0
str_can:   .byte "TALLBOY DOWN!", 0
str_pie:   .byte "HUMBLE PIE!", 0
str_cloud: .byte "YOU SHOT A CLOUD?", 0
str_deliv: .byte "SPECIAL DELIVERY!", 0
str_wash:  .byte "CLOTHES CALL!", 0
str_sky:   .byte "STILL GOING UP...", 0
str_house: .byte "SORRY ABOUT THE WINDOW!", 0
str_woods: .byte "LOST IN THE WOODS", 0
str_pond:  .byte "LOST IN THE POND", 0
str_grass: .byte "LOST IN THE GRASS", 0
str_arms:  .byte "YOUR ARMS GAVE OUT!", 0
str_end1:  .byte "ROUND 1 DONE. NICE TOW!", 0
str_end2:  .byte "ROUND 2 DONE. HANG ON...", 0
str_begin2: .byte "ROUND 2: FAR, AND WINDY", 0
str_begin3: .byte "ROUND 3: IT MOVES NOW", 0
str_hurry: .byte "A: STEP ON IT", 0
str_hold:  .byte "HOLD A", 0
str_weak:  .byte "TOO SOON! IT DROPPED", 0
str_weak2: .byte "HOLD A TILL THE RING SHUTS", 0
str_empty: .byte "QUIVER EMPTY!", 0
str_dark:  .byte "OUT OF DAYLIGHT!", 0
str_zzz:   .byte "ZZZ... WAS IT YOUR SHOT?", 0
str_none:  .byte "NOT ONE. NOT EVEN FOAM.", 0
.import sine_table
