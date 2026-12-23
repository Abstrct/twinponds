; POLAR DIVE: three dives off the raft into a pond at 4 degrees.
;
; GLORY   ground (run up: hold RIGHT for half power, tap it for the rest) ->
;         crouch (A at the edge: the raft tips like a springboard) -> air.
;         The body has angular momentum: LEFT/RIGHT push it round, the pose
;         sets how fast that turns you (tuck quick, star slow), opening out
;         bleeds it off. Pointing straight up or down at the water is clean.
; REGRET  splash (judges) -> gasp (the close-up) -> swim (alternate LEFT and
;         RIGHT with the lights) -> climb (A with the light; early = slip) ->
;         out (a towel). The cold meter runs from the gasp to the deck; when it
;         runs out the friend and the dog haul a block of ice ashore, that
;         dive's points go, and the next dive comes all the same.
;         A skips whatever has been watched once.
;
; Letting go of a tuck: a needle sweeps a bar under him, green near the end,
; gold in the middle of that. Let go in the green and he comes out straight.
;
; Score   base  = 13 x (the three cards - 7), each dive
;         bonus = tricks, clean entries, big splashes, fast exits, elegance
;         A repeat of an earlier dive (same tricks) pays half its tricks.
;         A dive that ends in ice is taken off again (lost); ev_fail 1
;         (POPSICLE) only when that was the last one.
;
; Big actors stream: an actor's frame lives in RAM (unpacked at load by
; lz_unpack) or as it is in one of the graphics banks, and goes to its own slot
; of VRAM the frame it is first shown. Everything else is in the small-stuff
; sheet.
;
; The diver is a body and a head. The head is whoever's playing (cast.s): a
; sprite of its own in palette 7, unpacked for this one player along with the
; three cards of their face at 4 degrees, and sent the same frame as the body's
; blocks (send_head). hd_x, hd_y, hd_k: where and which, for each of his frames.
;
; The raft's world (hx, splx, particles: all the rules) sits WX px to the left
; of the screen's, so there's open water between its ladder and the judges.
.p816
.smart -
.include "globals.inc"
.import p_try, p_best
.include "screens.inc"
.import trick_seen, sine_table

.define RGB(r,g,b) ((((b)>>3)<<10)|(((g)>>3)<<5)|((r)>>3))

DECK_Y   = 158              ; feet on the raft
WATER_Y  = 178              ; the near water's edge
SHORE_Y  = 136              ; the far one
SKY_UP   = 96               ; picture above the resting screen
WX       = 16               ; screen x = world x - this
RAFT_X   = 62               ; middle of the raft
START_X  = 44
EDGE_X   = 104              ; A here is perfect
FALL_X   = 111              ; no more raft
ENTRY_Y  = 166              ; a body's middle at the splash
SURF_X   = 142              ; where you come up, at the nearest...
SURF_X1  = 150              ; ...and at the furthest: hands clear of the bank
GRAB_X   = 124              ; where the ladder is in reach
TURN_MAX = 6900             ; 115 s: the sun goes down
IDLE_MAX = 660              ; 11 s
WAIT_MAX = 780              ; dithering: the goose steps in
SWIM_GAP = 13               ; frames between good strokes
PILL_ROW = 5                    ; everything that's said goes here, one thing at a time
PK_SAY   = 255                  ; pill_k: a callout (else the number of a beginner's note)
TELL_X   = 71                   ; world x: this far along the raft it's time to say A
GRIP_GAP = 15               ; ...and good rungs
RUNGS    = 4
; letting go of a tuck: frames to the water. In the green he opens out straight,
; dead in the middle of it he opens out perfectly straight (draw_gauge, T_GAUGE)
GREEN_1  = 35
GOLD_1   = 26
GOLD_0   = 21
GREEN_0  = 13
SPL_END  = 64               ; frames under water
GASP_END = 44
SEAL_END = 22               ; on the deck like a seal; in a towel; off again
OUT_END  = 56
PALMS    = 6                ; ...the first of it: both palms on the deck
WARM_X   = START_X + 22     ; walking back, warm again by here
FLING_N  = 9                ; the towel's off and away; he turns round
COVER    = 5                ; ...and before that, for whoever pressed A: frames to get the colours changed under it
ICE_END  = 172
ICE_BANG = 150

; states
ST_GROUND = 0
ST_CROUCH = 1
ST_AIR    = 2
ST_SPLASH = 3
ST_GASP   = 4
ST_SWIM   = 5
ST_CLIMB  = 6
ST_OUT    = 7
ST_ICE    = 8
ST_BOW    = 9
ST_DONE   = 10

; entries
EN_CLEAN  = 0
EN_OK     = 1
EN_MESSY  = 2
EN_FLOP   = 3
EN_CANNON = 4

; poses
PO_LAY   = 0
PO_TUCK  = 1
PO_PIKE  = 2
PO_STAR  = 3
PO_FRONT = 4
PO_BACK  = 5

vp .set 0
.macro VAR nm, sz
nm = ev_ram + vp
vp .set vp + sz
.endmacro

; --- read by tools/pt/policies_dive.py: keep these first and in order ---
VAR st, 2
VAR s_t, 2                  ; frames in the state
VAR dive, 2                 ; 0-2
VAR hx, 2                   ; diver, 10.6 px
VAR hy, 2                   ; ...feet on the raft and ladder, middle in the air
VAR vx, 2
VAR vy, 2
VAR ang, 2                  ; 65536 = a turn, clockwise, 0 = upright
VAR spin, 2                 ; angular momentum
VAR tleft, 2                ; frames to the water
VAR power, 2                ; stride 0-96
VAR swnext, 2               ; 0 LEFT next, 2 RIGHT next, 1 either
VAR gap, 2                  ; frames since the last stroke / rung
VAR rung, 2
VAR cold, 2
VAR base, 2
VAR styl, 10
VAR omega, 2                ; turn this frame
VAR pose, 2
VAR perr, 2                 ; predicted error at the water, -64..64 (256 = a turn)
VAR beer, 2                 ; 1 in hand, 2 saved
; --- the rest ---
VAR coldmax, 2
VAR cam, 2
VAR inert, 2                ; turn rate for this pose x16, on its way to the pose's
VAR netrot, 4               ; signed rotation this dive, 16.16
VAR shake, 2
VAR hitstop, 2
VAR idle, 2
VAR turnt, 2
VAR shove, 2
VAR tapgap, 2
VAR hop, 2                  ; a little hop on the spot: height 10.6
VAR hopv, 2
VAR face, 2                 ; $4000 = facing left
VAR moonw, 2                ; frames of moonwalk this run-up
VAR moon, 2
VAR stepk, 2
VAR edgeq, 2                ; launch 0 early 1 good 2 perfect 3 toppled in
VAR twist, 2                ; 8.8 quarter turns left in a twist
VAR twists, 2
VAR pk_t, 2
VAR st_t, 2
VAR ph_t, 2
VAR tk_t, 2
VAR mods, 2                 ; 1 pike 2 star 4 twist
VAR photo, 2
VAR halves, 2               ; half somersaults
VAR shown, 2                ; whole somersaults already called out
VAR bestd, 2                ; ev_stat 0
VAR spins2, 2               ; half somersaults, whole turn
VAR flops, 2
VAR pondt, 2                ; frames in the pond, whole turn
VAR dpts, 2                 ; this dive's points
VAR tpts, 2                 ; ...its tricks
VAR entry, 2
VAR feet, 2                 ; 1 = went in feet first
VAR eerr, 2                 ; 0 vertical .. 64 flat
VAR qual, 2
VAR wet, 2                  ; splash 0-11
VAR soak, 2
VAR cards, 6                ; the three scores
VAR cardt, 2                ; frames since the first card, 0 = none
VAR seen, 6                 ; key + 1 of each judged dive
VAR repeat, 2
VAR splx, 2                 ; splash: x, frame, step
VAR splseq, 2
VAR splt, 2
VAR wavet, 2
VAR wavx, 2
VAR slipt, 2
VAR slips, 2
VAR strokes, 2
VAR thrash, 2
VAR facex, 2                ; the close-up's x
VAR coach, 2
VAR shscore, 2              ; score on the HUD, counting up
VAR hudk, 2                 ; what the middle of the HUD shows
VAR hudv, 2
VAR hudd, 2
VAR pill_k, 2               ; what's on the board: 0 nothing, PK_SAY a callout, or a note's number
VAR pill_a, 2               ; ...how long it's been up
VAR pill_m, 2               ; ...and the least it stays
VAR pill_n, 2               ; ...1 = it's the dive's name
VAR pq_n, 2                 ; callouts waiting: how many,
VAR pq_p, 6                 ; their words,
VAR pq_c, 6                 ; colours
VAR pq_m, 6                 ; and least times
VAR pkey, 2                 ; the name on the board: its mods and turns
VAR fell, 2                 ; ran off the end last time: say A from the start
VAR lesson, 2               ; flopped last time: show him the green before he goes
VAR warmx, 2                ; what the warmth left multiplies the dive by, in tenths
VAR xbuf, 32                ; "1313 X1.2 WARM!"
VAR xcut, 4                 ; ...it comes up in three goes: where each one ends
VAR verd, 2
VAR flash, 2
VAR cheer, 2                ; judges' and friends' excitement
VAR honk, 2
VAR snub, 2
VAR loonx, 2
VAR hopdog, 2
VAR over, 2                 ; 1 = decided: no give-up
VAR failc, 2
VAR heroq, 2                ; diver drawn? 0 no 1 yes
VAR heroa, 2                ; attribute flips wanted
VAR heros, 2                ; ...and shown
VAR shx, 2
VAR shy, 2
VAR oamprev, 2
VAR budget, 2
VAR wxs, 2                  ; WX and the shake: what to take off a world x
VAR cardd, 2                ; frames since the cards started down, 0 = not yet
VAR cdy, 6                  ; each card: how far below its place (or above)
VAR cdx, 6                  ; ...and its x
VAR cfm, 6                  ; ...0 square on, 2 half turned, 4 edge on, -1 put away
VAR grip, 6                 ; ...and is anybody holding it
VAR jby, 6                  ; the judges themselves: hops
VAR ringt, 2                ; the foam ring: its age
VAR ringx, 2
VAR ringr, 2                ; ...half its width at first
VAR rowbuf, 34              ; callout text
VAR acw, 12                 ; actors: frame wanted / frame in VRAM
VAR acs, 12
VAR tabsel, 2
VAR vbeerx, 2
VAR vbeery, 2
VAR ropex, 2
VAR coldx, 2
VAR lastgap, 2
VAR dive2, 2
NPART = 18
VAR p_t, NPART*2            ; life, 0 = free
VAR p_k, NPART*2            ; tile
VAR p_x, NPART*2
VAR p_y, NPART*2
VAR p_vx, NPART*2
VAR p_vy, NPART*2
VAR glintn, 2               ; steps of the water's palette cycles
VAR glintf, 2
VAR hib, 128                ; high OAM bits, a byte a sprite
VAR tab1, 2*160             ; HDMA: BG1HOFS, two of them
TAB2_LEN = 61 + 10 + 61 + 5 + 37 + 1
VAR hdcur, 2                ; the head that's in VRAM
VAR hdn, 2                  ; ...its blocks
VAR hdpc, 20                ; ...and where they go
VAR shirt, 2                ; keeps a shirt on
VAR recol, 2                ; steps of recolouring to go
VAR chilled, 2                ; how cold they look: 0 not, 1 cold, 2 colder, 3 in the ice
VAR redsave, 4              ; TP_RED as the cards want it
VAR swapt, 2*16             ; HDMA: the blanket's palette, two tables
VAR hintd, 2                ; hints done with, a bit each (coach numbers)
VAR lost, 2                 ; points the cold took back
VAR froze, 2                ; the rescue has been seen
VAR juryq, 2                ; the blanket's tiles to send: 1 without the friend and the dog, 2 with
VAR posep, 2                ; last frame's pose
VAR relq, 2                 ; let go: 0 not in the green, 1 in it, 2 dead centre
VAR reloff, 2               ; ...and how far off straight that leaves him
VAR gauge, 2                ; frames the gauge stays, 0 = none
VAR gaugex, 2               ; its needle
VAR latch, 2                ; the game was paused in a tuck: he stays in it
VAR seen_sp, 2              ; the splash and the towel have been watched once
VAR lostt, 2                ; the red number stays
VAR surfx, 2                ; where he'll come up this time
VAR uang, 2                 ; under water: which of the 24 stretched frames
VAR uvx, 2                  ; ...and how fast along
VAR nudge, 2                ; the opening-out hand: added to the turn
VAR taps, 2                 ; fresh taps of RIGHT, whole turn
VAR enter, 2                ; walking on from the left, after a rescue
VAR kickt, 2
VAR pull, 2                 ; the friend and the dog are off the blanket, on the rope
VAR reacted, 2
VAR poset, 2                ; frames in this pose
VAR unfold, 2               ; went in half open
VAR facev, 2                ; the close-up on its way out: how fast
VAR flingt, 2               ; the towel's off: frames left of that
.assert vp <= EV_RAM_SIZE, error, "ev_ram is full"

; actors
AC_HERO = 0
AC_RAFT = 2
AC_FX   = 4
AC_FRND = 6
AC_DOG  = 8
AC_GOOS = 10

; OAM attributes (high byte of the tile word)
AT_HERO = $2000             ; palette 0, priority 2
AT_RAFT = $2200
AT_FRND = $3400
AT_ZOO  = $3600
AT_FX   = $3800
AT_FXL  = $2800             ; ...behind the near water
AT_FAR  = $2A00
AT_ICE  = $3C00
AT_FACE = $3E00             ; (palette 7: their head's)
AT_HEAD = $2E00             ; ...and the head itself, with the body
HEAD_AT = 38                ; its tiles: the end of the diver's own
HF = $4000
VF = $8000

; what tools/art_dive.py packed, wherever it fitted: dv_... in dive_meta.inc
.segment "GFX_DIVE"
dv_bank0: .incbin "dive_0.bin"
.segment "GFX2_DIVE"
dv_bank1: .incbin "dive_1.bin"
.segment "GFX3_DIVE"
dv_bank2: .incbin "dive_2.bin"
.segment "HEAD0_DIVE"
dv_bank3: .incbin "dive_3.bin"
.segment "HEAD1_DIVE"
dv_bank4: .incbin "dive_4.bin"
.segment "HEAD2_DIVE"
dv_bank5: .incbin "dive_5.bin"
.segment "HEAD3_DIVE"
dv_bank6: .incbin "dive_6.bin"
.segment "HEAD4_DIVE"
dv_bank7: .incbin "dive_7.bin"

.segment "EV_DIVE"
.include "dive_meta.inc"
dv_s:   .incbin "dive_s.bin"
dv_j0:  .incbin "dive_j0.bin"   ; the blanket, everybody home
dv_j1:  .incbin "dive_j1.bin"   ; ...with only the goose in it
dv_jm:  .incbin "dive_jm.bin"   ; both maps
dv_swap: .incbin "dive_swap.bin"    ; the backdrop's palette that's lent to the blanket; the blanket's

; the tables at HX ($7E)
HX_SRC  = HX                    ; each pose of the head, kept and turned: its blocks,
HX_N    = HX_SRC + HD_ALL*2     ; how many,
HX_PC   = HX_N + HD_ALL         ; and where from the neck: x, y, a byte each, five of them
HX_T2   = HX_PC + HD_ALL*10     ; HDMA: the colours of the body, two tables; and of the head, two
.assert HX_T2 + TAB2_LEN*4 <= ICEHD, error, "no room for the tables"
.a8
.i16

ev_dive:
    ENTER_BANK
    jsr load
    jsr new_dive
    jsr frame_draw
    jsl wait_frame
    jsr frame_draw              ; (the actors' frames take a few vblanks)
    jsl wait_frame
    jsr frame_draw
    jsl event_card
    ; the near water stops short of the screen's right edge, where its
    ; sideways sway would wrap (not before the card: B there leaves for good)
    lda #$02
    sta W12SEL
    lda #248
    sta WH0
    lda #255
    sta WH1
    lda #$01
    sta TMW
    sta TSW
    jsr hud_all                 ; the whole of it, before the countdown
    jsr hud
    jsr hud
    jsr hud
    lda #1
    jsr coach_set
    ; HDMA 4: two rows of HUD, with air between them (cards.s hud_gap does this for
    ; the other events; dive has no number in its table)
    lda #$02
    sta $4340
    lda #<BG3VOFS
    sta $4341
    ldx #.loword(row_gap)
    stx $4342
    lda #^row_gap
    sta $4344
    lda #$B0
    sta hdma_sh
    jsl event_countdown
    lda #SONG_DIVE
    jsl music_play
    jsr bad_news
    lda #$F8                    ; (3, 6: the diver's colours change at the water)
    sta hdma_sh
@loop:
    jsl wait_frame
    lda ev_giveup
    beq @play
    lda over
    bne @late
    lda #3
    sta failc
    bra @end
@late:
    stz ev_giveup
@play:
    jsr update
    jsr frame_draw
    jsr hud
    lda st
    cmp #ST_DONE
    bne @loop
@end:
    jsl music_stop
    jsr result
    jsl score_card
    stz TMW
    stz TSW
    stz W12SEL
    jsl hdma_off
    plb
    rtl

; bad news goes on a red board, in white, so it reads over anything: the text
; layer's red (TP_RED) for the length of play. result puts it back for the card
.a8
bad_news:
    A16
    lda pal_buf+(TP_RED*4+1)*2
    sta redsave
    lda pal_buf+(TP_RED*4+3)*2
    sta redsave+2
    lda #RGB($f8,$f8,$f8)
    sta pal_buf+(TP_RED*4+1)*2
    lda #RGB($b8,$18,$28)
    sta pal_buf+(TP_RED*4+3)*2
    A8
    lda #1
    sta pal_dirty
    rts

; the text layer: row 1; 3 lines of nothing; row 2, 3 lines low; and from the
; empty row 3 on everything where it belongs
row_gap: .byte 15, 0, 0, 3, $F0, $FF, 8, $FD, $FF, 1, 0, 0, 0

.include "dive_play.inc"
.include "dive_judge.inc"
.include "dive_draw.inc"

; ------------------------------------------------------------------ loading
; A16: halfway between colours A and X
.a16
mix:
    and #$7BDE
    lsr a
    sta tmp0
    txa
    and #$7BDE
    lsr a
    clc
    adc tmp0
    rts
.a8

load:
    jsl ppu_off
    jsl set_mode1_defaults
    jsl load_text_gfx
    ldx #$0000
@c:
    stz ev_ram,x
    inx
    cpx #EV_RAM_SIZE
    bne @c
    lda p_try                   ; Practice, and past bronze already this sitting: no lesson again
    beq @green
    lda demo_on
    bne @green
    ldx p_best
    cpx #1200
    bcc @green
    lda #$3F
    sta hintd
@green:
    LDPTR0 dv_t
    ldx #$4000
    lda #$7F
    jsr lz_unpack
    VLOAD VRAM_BGTILES, $7F4000, LEN_T
    LDPTR0 dv_m
    ldx #$4000
    lda #$7F
    jsr lz_unpack
    VLOAD VRAM_BG1MAP, $7F4000, 8192
    LDPTR0 dv_s
    ldx #$4000
    lda #$7F
    jsr lz_unpack
    VLOAD (VRAM_OBJTILES + 288*16), $7F4000, LEN_S
    LDPTR0 dv_a
    ldx #$3000
    lda #$7F
    jsr lz_unpack
    LDPTR0 dv_b
    ldx #.loword(RAM_B)
    lda #^RAM_B
    jsr lz_unpack
    lda cur_player              ; and whoever's up: their cards, their head
    jsl player_who
    TAXB
    lda who_bank,x
    sta ptr0+2
    A16
    txa
    asl a
    tax
    lda who_src,x
    sta ptr0
    A8
    ldx #.loword(CARDS)
    lda #^CARDS
    jsr lz_unpack
    jsr heads_sort
    PLOAD 32, dv_pal, 96
    LDPTR0 (dv_pal + 192)
    ldx #144
    ldy #96
    jsl pal_load
    jsr colours
    jsr wet_1
    jsr wet_2
    ; both maps 32 x 64: the sky goes up, not along
    lda #((VRAM_BG1MAP >> 8) | 2)
    sta BG1SC
    lda #((VRAM_BG2MAP >> 8) | 2)
    sta BG2SC
    lda #$17
    sta tm_sh
    lda #$12                    ; the near water is half see-through:
    sta ts_sh                   ; BG1 averaged with what's behind it
    lda #$02
    sta cgwsel_sh
    lda #$41
    sta cgadsub_sh
    ; HDMA 5: BG1HOFS
    lda #$02
    sta $4350
    lda #<BG1HOFS
    sta $4351
    stz $4354
    ; HDMA 6 and 3: the body's palette and the head's, a colour a line
    lda #$03
    sta $4360
    sta $4330
    lda #<CGADD
    sta $4361
    sta $4331
    lda #^HX
    sta $4364
    sta $4334
    ; HDMA 7: the blanket's own fifteen colours, in the place of fifteen that are only
    ; wanted further up: a line each, and back again at the top
    lda #$43
    sta $4370
    lda #<CGADD
    sta $4371
    stz $4374
    lda #^dv_swap
    sta $4377
    A16
    lda #$FFFF
    ldx #$0000
@a:
    sta acs,x
    inx
    inx
    cpx #12
    bne @a
    sta hdcur
    sta shscore
    sta hudk
    sta hudv
    sta hudd
    lda #512
    sta oamprev
    lda #130
    sta loonx
    lda #FR_FRIEND0
    sta acw+AC_FRND
    lda #FR_DOG0
    sta acw+AC_DOG
    lda #FR_GOOSE_IDLE
    sta acw+AC_GOOS
    lda #FR_RAFT0
    sta acw+AC_RAFT
    lda #FR_SPL0
    sta acw+AC_FX
    A8
    jsr tables
    lda #$A0
    sta hdma_sh
    rts

; ------------------------------------------------------------------ whose colours
; the body in palette 0: this player's skin (their face's own, slot for slot), their
; sponsor's trunks, and a tank top in the sponsor's third colour on whoever keeps a
; shirt on. The head's palette is 7. How cold they are goes into the skin of both
BODY = pal_buf + 256
HEADP = pal_buf + 256 + 7*32
colours:
    lda cur_player
    ldy #0
    jsl player_palette
    lda cur_player
    ldy #7
    jsl head_palette
    lda cur_player
    jsl player_flags
    and #1
    sta shirt
    stz shirt+1
    A16
    lda HEADP+18                ; no hat: that blue's not on their head, and the close-up has a use for ice
    cmp #RGB($70,$90,$d0)
    bne @hat
    lda #RGB($b0,$d0,$f0)
    sta HEADP+18
@hat:
    lda chilled
    beq @warm
    cmp #3
    beq @ice
    ldy #6                      ; skin goes pale (a quarter of the way), then blue. Everybody's blue
@c:                             ; is their own colour with its red and blue changed places: as light, or as dark, as they are
    lda HEADP+4,y
    and #$001F
    xba
    asl a
    asl a
    sta tmp1
    lda HEADP+4,y
    and #$03E0
    ora tmp1
    sta tmp1
    lda HEADP+4,y
    asl a
    rol a
    rol a
    rol a
    rol a
    rol a
    rol a
    and #$001F
    ora tmp1
    sta tmp1
    tax
    lda chilled
    lsr a                       ; (1: carry)
    txa
    bcc @h
    lda HEADP+4,y
    jsr mix
    ldx HEADP+4,y
    jsr mix
@h:
    sta HEADP+4,y
    dey
    dey
    bpl @c
    bra @warm
@ice:                           ; everything, and the skin nearly all the way
    ldy #30
@i:
    ldx ice_t,y
    lda HEADP,y
    jsr mix
    cpy #12
    bcs @i1
    jsr mix
@i1:
    sta HEADP,y
    dey
    dey
    bne @i
@warm:
    lda #RGB($28,$14,$30)       ; outlines are plum, not black
    sta BODY+2
    lda HEADP+4
    sta BODY+24
    lda HEADP+6
    sta BODY+4
    lda HEADP+8
    sta BODY+6
    ldx #RGB($50,$18,$38)       ; the outline where the sun gets round it
    jsr mix
    sta BODY+22
    lda HEADP+10
    sta BODY+16
    lda BODY+10                 ; sun on the trunks
    ldx #RGB($f8,$f0,$a0)
    jsr mix
    sta BODY+30
    lda shirt
    bne @shirt
    lda BODY+24                 ; the torso's own five
    sta BODY+28
    lda BODY+4
    sta BODY+26
    lda BODY+6
    sta BODY+8
    ldx BODY+16
    stx BODY+18
    jsr mix
    sta BODY+20
    bra @dyed
@shirt:
    lda BODY+14
    cmp #RGB($f8,$e0,$a8)       ; (cream's too near a skin to be a shirt: MARTIN & CO get a rust one)
    bne @cloth
    lda BODY+10
    ldx #RGB($f0,$78,$18)
    jsr mix
@cloth:
    sta BODY+26
    sta BODY+20
    ldx #RGB($e0,$e0,$e0)
    jsr mix
    sta BODY+28
    lda BODY+26
    ldx #RGB($60,$48,$68)
    jsr mix
    sta BODY+8
    lda BODY+26
    ldx #RGB($28,$18,$38)
    jsr mix
    sta BODY+18
@dyed:
    A8
    lda #1
    sta pal_dirty
    rts

; under water they go teal, then blue. Four tables of HDMA (mode 3: CGADD twice, then
; the colour), two for the body and two for the head: up at the top the dry colours
; again, at the water line the wet ones, a line each, and further down the deep ones.
; tables() moves the line
WET_N = 15
DEEP_N = 9
WET_AT = WET_N*4 + 1            ; bytes: the restore
wet_1:                          ; the body's
    ldx #0
    ldy #.loword(wet_body)
    jsr wet_table
    ldx #.loword(HX_T2)
    bra wet_twin
wet_2:                          ; the head's
    ldx #TAB2_LEN*2
    ldy #.loword(wet_head)
    jsr wet_table
    ldx #.loword(HX_T2) + TAB2_LEN*2
wet_twin:                       ; the other one's the same
    A16
    txa
    clc
    adc #TAB2_LEN
    tay
    lda #TAB2_LEN-1
    phb
    mvn #^HX, #^HX
    plb
    A8
    rts
; X = where in HX_T2, Y = wet_body or wet_head
wet_table:
    A16
    lda a:0,y                   ; its colours
    sta tmp4
    lda a:2,y                   ; the order they go in
    sta tmp5
    lda a:4,y                   ; what they lean to
    sta tmp6
    lda a:6,y                   ; which of them only half as far
    sta tmp7
    lda a:8,y                   ; and the first one's place in CGRAM
    sta tmp3
    cmp #$0080
    bne @ns
    lda shirt                   ; (a shirt's cloth)
    beq @ns
    lda tmp7
    ora #$6610
    sta tmp7
@ns:
    A8
    lda #$80 + WET_N
    sta f:HX_T2,x
    inx
    ldy #0
@dry:
    jsr @slot
    A16
    lda (tmp4),y
    sta f:HX_T2+2,x
    A8
    jsr @on
    cpy #WET_N
    bne @dry
    ; how long till the water (tables), writing the last of those again
    ldy #2
@gap:
    A16
    lda f:HX_T2-4,x
    sta f:HX_T2+1,x
    lda f:HX_T2-2,x
    sta f:HX_T2+3,x
    A8
    inx
    inx
    inx
    inx
    inx
    dey
    bne @gap
    lda #$80 + WET_N
    sta f:HX_T2,x
    inx
    ldy #0
@wet:
    jsr @tint
    jsr @on
    cpy #WET_N
    bne @wet
    lda #13                     ; a while of that
    sta f:HX_T2,x
    A16
    lda f:HX_T2-4,x
    sta f:HX_T2+1,x
    lda f:HX_T2-2,x
    sta f:HX_T2+3,x
    A8
    inx
    inx
    inx
    inx
    inx
    lda #$80 + DEEP_N
    sta f:HX_T2,x
    inx
    ldy #0
@deep:
    jsr @tint
    A16                         ; and blue on top of that
    phx
    ldx #RGB($08,$70,$c8)
    jsr mix
    plx
    sta f:HX_T2+2,x
    A8
    jsr @on
    cpy #DEEP_N
    bne @deep
    lda #0
    sta f:HX_T2,x
    inx
    rts
@on:                            ; the next of them
    inx
    inx
    inx
    inx
    ldy tmp2
    iny
    rts
; Y = which: its number twice -> Y = 2 x its slot
@slot:
    sty tmp2
    lda (tmp5),y
    pha
    ora tmp3
    sta f:HX_T2,x
    sta f:HX_T2+1,x
    pla
    asl a
    TAYB
    rts
; ...and its colour three quarters of the way, or half -> A16 = it, as well
@tint:
    jsr @slot
    phx
    A16
    lda (tmp6),y
    tax
    lda (tmp4),y
    jsr mix
    pha
    lda bit_,y
    and tmp7
    beq @all
    pla
    bra @half
@all:
    pla
    jsr mix
@half:
    plx
    sta f:HX_T2+2,x
    A8
    rts

wet_body: .addr BODY, wet_c, wet_t
          .word $0060, $0080
wet_head: .addr HEADP, wet_ch, wet_th
          .word $FFC0, $00F0
bit_:   .word 1, 2, 4, 8, $10, $20, $40, $80, $100, $200, $400, $800, $1000, $2000, $4000, $8000
wet_c:  .byte 2, 3, 12, 8, 11, 13, 14, 4, 9, 5, 6, 15, 10, 7, 1      ; skin first
wet_ch: .byte 2, 3, 4, 5, 6, 7, 8, 14, 1, 9, 10, 11, 12, 13, 15      ; (the hat goes last, and stays its own colour longest)
; what each colour (0-15) leans to: light from above comes through green
wet_t:  .word 0, RGB($00,$18,$48), RGB($10,$f8,$d8), RGB($00,$98,$b0), RGB($00,$98,$b0), RGB($50,$60,$c0), RGB($20,$30,$80), RGB($a0,$f8,$f0)
        .word RGB($00,$50,$80), RGB($00,$50,$80), RGB($00,$70,$98), RGB($00,$48,$78), RGB($98,$f8,$f0), RGB($10,$f8,$d8), RGB($98,$f8,$f0), RGB($60,$90,$d0)
wet_th: .word 0, RGB($00,$18,$48), RGB($98,$f8,$f0), RGB($10,$f8,$d8), RGB($00,$98,$b0), RGB($00,$50,$80), RGB($28,$a0,$c0), RGB($10,$68,$98)
        .word RGB($08,$38,$68), RGB($48,$d8,$e0), RGB($18,$88,$b8), RGB($08,$48,$80), RGB($40,$b0,$c8), RGB($10,$40,$78), RGB($c0,$f8,$f8), RGB($a0,$f0,$f8)
; a whole head seen through ice
ice_t:  .word 0, RGB($18,$38,$68), RGB($d8,$f8,$f8), RGB($90,$d8,$f0), RGB($50,$98,$d0), RGB($28,$50,$88), RGB($70,$b8,$e0), RGB($40,$80,$b8)
        .word RGB($28,$50,$88), RGB($a8,$e8,$f8), RGB($60,$b0,$e0), RGB($38,$78,$b0), RGB($68,$b0,$e0), RGB($28,$50,$88), RGB($f8,$f8,$f8), RGB($d8,$f8,$f8)

; how cold they look goes by what they're doing. Once a frame: a new colour takes three
; of them, there's no time to do it in one
.a8
chill_step:
    lda recol
    beq @look
    dec recol
    cmp #3
    jeq colours
    cmp #2
    jeq wet_1
    jmp wet_2
@look:
    ldx st
    lda chill_by,x
    bmi @x
    ldy acw+AC_FX               ; (not till the close-up's gone: it has the same colours)
    cpy #FR_FACE0
    bcc @look1
    cpy #FR_ICEHD
    bcc @x
@look1:
    cpx #ST_OUT                 ; the walk back in the towel: pink again before it's off
    bne @s0
    ldy s_t
    cpy #OUT_END
    bcc @s
    ldy hx
    cpy #(WARM_X*64)
    lda #1
    bcs @s
    lda #0
    bra @s
@s0:
    cpx #ST_SWIM                ; half way through the warmth: bluer
    bne @s
    ldy coldmax
    beq @s
    A16
    lda coldmax
    lsr a
    cmp cold
    A8
    lda #1
    bcc @s
    lda #2
@s:
    cmp chilled
    beq @x
    sta chilled
    lda #3
    sta recol
@x:
    rts
chill_by: .byte 0, 0, 0, 0, 0, 1, 2, 2, 3, $FF, $FF        ; (the close-up's their own colour: it has to be them)
.assert * - chill_by = ST_DONE + 1, error, "a state has no chill"

; ------------------------------------------------------------------ their head
; HEAD0: for each pose that's kept, how many blocks and the place of each from the
; neck; HEADB: the blocks (all the top halves, then the bottoms). Fill in HX_SRC,
; HX_N and HX_PC, make the ones a quarter turn on, and put the head for the ice by
; the light that goes over it
heads_sort:
    phb
    lda #^HX
    pha
    plb
    A16
    lda #.loword(HEADB)
    sta tmp0                    ; blocks so far
    lda #.loword(HEAD0)
    sta tmp1
    lda #.loword(HX_PC)
    sta tmp2
    ldx #0
@kept:
    txa
    asl a
    tay
    lda tmp0
    sta a:.loword(HX_SRC),y
    ldy tmp1
    lda a:0,y
    and #$00FF
    sta tmp3
    A8
    sta a:.loword(HX_N),x
    A16
    phx
    ldx tmp2
    .repeat 5, i
    lda a:1+i*2,y
    sta a:i*2,x
    .endrepeat
    plx
    jsr @next
    lda tmp1
    clc
    adc #11
    sta tmp1
    cpx #HD_KEPT
    jne @kept
@turn:                          ; X = the new one
    txa
    asl a
    tay
    lda tmp0
    sta a:.loword(HX_SRC),y
    sta ptr1
    lda a:.loword(HX_SRC)-(HD_KEPT-HD_TURNED)*2,y
    sta ptr0
    A8
    lda a:.loword(HX_N)-(HD_KEPT-HD_TURNED),x
    sta a:.loword(HX_N),x
    A16
    and #$00FF
    sta tmp3
    phx
    lda tmp2                    ; (x, y) goes to (-16 - y, x)
    tay
    sec
    sbc #(HD_KEPT-HD_TURNED)*10
    tax
    A8
    .repeat 5, i
    lda a:i*2+1,x
    clc
    adc #15
    eor #$FF
    sta a:i*2,y
    lda a:i*2,x
    sta a:i*2+1,y
    .endrepeat
    A16
    lda tmp3                    ; the four tiles of each: bottom left goes to top left, top left to top right...
    xba
    lsr a
    lsr a
    sta ptr2                    ; (a row of halves)
    lda tmp3
    sta tmp1
@b:
    lda ptr0
    pha
    clc
    adc ptr2
    ldx ptr1
    jsr tile_cw
    lda 1,s
    pha
    lda ptr1
    clc
    adc #32
    tax
    pla
    jsr tile_cw
    lda 1,s
    clc
    adc #32
    adc ptr2
    pha
    lda ptr1
    clc
    adc ptr2
    tax
    pla
    jsr tile_cw
    lda 1,s
    clc
    adc #32
    pha
    lda ptr1
    clc
    adc #32
    adc ptr2
    tax
    pla
    jsr tile_cw
    pla
    clc
    adc #64
    sta ptr0
    lda ptr1
    clc
    adc #64
    sta ptr1
    dec tmp1
    jne @b
    plx
    jsr @next
    cpx #HD_ALL
    jne @turn
    ; the head in the ice: whichever pose is first
    lda a:.loword(HX_N)
    and #$00FF
    xba
    lsr a
    lsr a
    clc
    adc #.loword(HEADB)
    tay
    ldx #0
@ice:
    lda a:.loword(HEADB),x
    sta a:.loword(ICEHD),x
    lda a:0,y
    sta a:.loword(ICEHD)+512,x
    iny
    iny
    inx
    inx
    cpx #5*64
    bne @ice
    ldx #0
@gl:
    lda f:dv_glare,x
    sta a:.loword(ICEHD)+5*64,x
    lda f:dv_glare+N_GLARE*64,x
    sta a:.loword(ICEHD)+512+5*64,x
    inx
    inx
    cpx #N_GLARE*64
    bne @gl
    A8
    plb
    rts
.a16
@next:
    lda tmp3                    ; x 128
    xba
    lsr a
    clc
    adc tmp0
    sta tmp0
    lda tmp2
    clc
    adc #10
    sta tmp2
    inx
    rts

; the tile at A, a quarter turn clockwise, to X (both in the data bank). Each row
; from the bottom up is a column of the new one, left to right: shift it out into
; the eight new rows. Keeps ptr0-2 and tmp0-3
tile_cw:
    pei (ptr0)
    pei (ptr1)
    sta ptr0
    stx ptr1
    A8
    jsr @plane
    ldx #1
    jsr @by
    ldx #15
    jsr @by
    ldx #1
    jsr @by
    A16
    pla
    sta ptr1
    pla
    sta ptr0
    rts
.a8
@by:
    A16
    txa
    clc
    adc ptr0
    sta ptr0
    txa
    clc
    adc ptr1
    sta ptr1
    A8
@plane:
    .repeat 8, r
    ldy #(7-r)*2
    lda (ptr0),y
    .repeat 8, k
    asl a
    rol tmp4+k
    .endrepeat
    .endrepeat
    .repeat 8, k
    ldy #k*2
    lda tmp4+k
    sta (ptr1),y
    .endrepeat
    rts

.a8
.import __HIRAM_LAST__
.assert __HIRAM_LAST__ <= $7E2800, lderror, "POLAR DIVE keeps its frames from $7E:2800 up"

lz_banks: .byte ^dv_bank0, ^dv_bank1, ^dv_bank2, ^dv_bank3, ^dv_bank4, ^dv_bank5, ^dv_bank6, ^dv_bank7, ^dv_s
.a16
.macro LZ_LIT where
    .byte $54, $7E, ^where      ; (MVN: to, from)
    jmp lz_back
    .byte $54, $7F, ^where
    jmp lz_back
.endmacro
lz_lits:
    LZ_LIT dv_bank0
    LZ_LIT dv_bank1
    LZ_LIT dv_bank2
    LZ_LIT dv_bank3
    LZ_LIT dv_bank4
    LZ_LIT dv_bank5
    LZ_LIT dv_bank6
    LZ_LIT dv_bank7
    LZ_LIT dv_s
lz_sames:
    .byte $54, $7E, $7E
    jmp lz_back2
    .byte $54, $7F, $7F
    jmp lz_back2
.a8

; ptr0 = packed data, X = offset and A = bank ($7E/$7F) to unpack to.
; Tokens as tools/art_dive.py lz(). MVN does the copying.
lz_unpack:
    stx ptr1
    and #1                      ; a block move has its banks built in, so there's one for each pair of them, six
    sta tmp6                    ; bytes apiece: a bank of ROM to $7E, to $7F; $7E and $7F to themselves
    ldy #0
    ldx #.loword(lz_lits)
@bank:
    lda ptr0+2
    cmp lz_banks,y
    beq @lit
    iny
    A16
    txa
    clc
    adc #12
    tax
    A8
    bra @bank
@lit:
    A16
    lda tmp6
    and #$00FF
    beq @sixes
    lda #6
@sixes:
    pha
    clc
    adc #.loword(lz_sames)
    sta tmp7
    txa
    clc
    adc 1,s
    sta tmp6
    pla
    A8
lz_token_:
    A16
    lda [ptr0]
    inc ptr0
    and #$00FF
    sta tmp0
    lsr a
    lsr a
    lsr a
    lsr a
    jsr lz_count_
    beq lz_nolit_
    dec a
    ldx ptr0
    ldy ptr1
    jmp (tmp6)
lz_back:
    stx ptr0
    sty ptr1
lz_nolit_:
    lda [ptr0]
    inc ptr0
    inc ptr0
    tay
    beq lz_done_
    sta tmp1
    lda tmp0
    and #$000F
    jsr lz_count_
    clc
    adc #3                      ; (4 at least, less one for MVN)
    pha
    lda ptr1
    tay
    sec
    sbc tmp1
    tax
    pla
    jmp (tmp7)
lz_back2:
    sty ptr1
    A8
    bra lz_token_
lz_done_:
    A8
    phk
    plb
    rts
.a16
lz_count_:                         ; 15 = add bytes until one isn't 255
    cmp #15
    bne lz_cx_
lz_cl_:
    pha
    lda [ptr0]
    inc ptr0
    and #$00FF
    cmp #$00FF
    beq lz_more_
    clc
    adc 1,s
    plx
    bra lz_cx_
lz_more_:
    clc
    adc 1,s
    plx
    bra lz_cl_
lz_cx_:
    cmp #$0000
    rts
.a8
