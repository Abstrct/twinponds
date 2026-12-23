; EVENT 7: SPF COLIN. Your friend is magnificently, dangerously pale. You have
; the sunscreen. He did not ask for this.
;
; The d-pad moves the crosshair (it has weight), A squirts: a tap is a dab, a
; hold is a stream. The blob takes 12 frames to get there and Colin dodges, so
; lead him. Hold B to rub: your hand sticks to his face and spreads the cream.
; White = still wet. Only rubbed-in skin (pale, with a gloss) is covered. Bare skin burns
; one zone at a time, faster where a sunbeam crosses it; all of it red = LOBSTER.
; Eyes and an open mouth are not skin. He'll wear a hat (squirt it off), hold
; up a hand (block: two hits, or slap it: HIGH FIVE), hide behind a towel (three
; hits, or grab it with B and pull down), sneeze (wet cream flies off).
; Eight zones covered = one coat; then he goes for a swim, comes back, and the
; next coat has a twitchier Colin.
;
; Score, all of it paid the moment it's earned and never taken back:
;   coverage = a zone's worth (z_val, 510 for the whole face) by the percent as it
;              goes on, then 200 / 350 / 450 for finishing the 1st / 2nd / later coat
;   style    = CLEAN HITS, NICE RUBS, NO EYES!, BULLSEYES, PRANKS (ev_style)
;   minus 50 an eye, 25 a mouthful (never more than there is).
; SCORE on the board is exactly what the card will say. Burnt, bored or gave up:
; he keeps the lot; a burnt Colin just ends the turn early.
; ev_fail 1 = burnt, 3 = gave up, 4 = ten idle seconds.
; ev_stat: 0 coats finished, 1 eye hits, 2 zones covered, 3 zones burnt red.
;
; Colin's tricks come in an order and at times drawn from `night`, the same for
; everyone in a match (deal). The first time each one comes, the board says how to
; beat it, and goes on saying so until it has been done once (coach_want).
;
; How it's drawn: his head is BG1 with a private set of tiles that sun_paint.inc
; paints on in WRAM; sun_draw.inc bends the layer line by line with HDMA 7 and
; sends two sunbeams across with HDMA 5/6 and the colour window. The features
; are sprites that ride on the bent face. WRAM $7F:4000-FB7F is scratch here.
.p816
.smart -
.include "globals.inc"
.include "screens.inc"
.include "who.inc"
.global who_body               ; (src/cast.s)
.import trick_seen

.segment "GFX_SUN"
sun_bg:     .incbin "sun_bg.bin"
sun_pal:    .incbin "sun_pal.bin"
sun_sprpal: .incbin "sun_sprpal.bin"
sun_pop:    .incbin "sun_pop.bin"

.segment "HEAD0_SUN"
sun_seat:   .incbin "sun_seat.bin"

.segment "GFX2_SUN"
sun_spr:    .incbin "sun_spr.bin"
sun_bub:    .incbin "sun_bub.bin"
sun_map1:   .incbin "sun_map1.bin"
sun_map2:   .incbin "sun_map2.bin"
sun_burn:   .incbin "sun_burn.bin"
sun_cls:    .incbin "sun_cls.bin"
sun_zmask:  .incbin "sun_zmask.bin"
s_cov:   .byte "COAT     %", 0
s_burn:  .byte "BURN", 0
s_score: .byte "SCORE", 0
s_time:  .byte "TIME", 0
; callouts (28 at most): they go on a strip of board under the HUD
s_pfft:  .byte "PFFFT! NEW BOTTLE!", 0
s_much:  .byte "HOLD B: RUB THAT IN FIRST!", 0
s_cl5:   .byte "5 CLEAN HITS! +10 EACH", 0
s_cl10:  .byte "10 CLEAN HITS!", 0
s_cl15:  .byte "15 CLEAN HITS!", 0
s_bull:  .byte "NOSE BRIDGE BULLSEYE +100", 0
s_eye:   .byte "NOT HIS EYES! -50", 0
s_mouth: .byte "HE ATE IT! -25", 0
s_eye0:  .byte "NOT HIS EYES!", 0
s_mouth0: .byte "HE ATE IT!", 0
s_boop:  .byte "BOOP! +50", 0
s_five:  .byte "HIGH FIVE! +120", 0
s_tug:   .byte "TUG OF TOWEL! +120", 0
s_hat_:  .byte "HATS OFF! +120", 0
s_fly:   .byte "SPF FLY! +150", 0
s_tache: .byte "MOUSTACHE! +150", 0
s_santa: .byte "SANTA COLIN! +150", 0
s_war:   .byte "WAR PAINT! +150", 0
s_cook:  .byte "HE'S COOKING! COVER THE RED", 0
s_nice:  .byte "NICE RUB! +30", 0
s_snz:   .byte "CHOO! THE WET CREAM IS GONE", 0
s_noeyes: .byte "NOT ONE EYE! +150", 0
s_again: .byte "HE WENT SWIMMING!", 0
s_lob:   .byte "LOBSTER! YOU KEEP YOUR SCORE", 0
s_shade: .byte "AH! SWEET SHADE!", 0
s_c1:    .byte "ALL COVERED! +200", 0
s_c2:    .byte "SECOND COAT! +350", 0
s_c3:    .byte "THIRD COAT! +450", 0
s_c4:    .byte "FOURTH COAT! +450", 0
s_c5:    .byte "FIVE COATS! +450", 0
s_c6:    .byte "MOSTLY CREAM! +450", 0
s_z0:    .byte "FOREHEAD COVERED!", 0
s_z1:    .byte "CHEEK COVERED!", 0
s_z3:    .byte "CHIN COVERED!", 0
s_z4:    .byte "EAR COVERED!", 0
s_z6:    .byte "NECK COVERED!", 0
s_z7:    .byte "NOSE COVERED!", 0
; coaching, till it's been done once
s_ch1:   .byte "A: SQUIRT IT ON HIS SKIN", 0
s_ch2:   .byte "HOLD B AND MOVE: RUB IT IN", 0
s_ch3:   .byte "RUB ON: COVERED SKIN PAYS", 0
s_ch4:   .byte "SQUIRT HIS HAT OFF!", 0
s_ch5:   .byte "SQUIRT THAT HAND, OR B: SLAP", 0
s_ch6:   .byte "SOAK IT, OR HOLD B AND PULL", 0
s_dry1:  .byte "DRY HAND! SQUIRT FIRST", 0
s_dry2:  .byte "DRY HAND! RUB THE BLUE BITS", 0
s_m0:    .byte "YOU MISSED HIS FOREHEAD!", 0
s_m1:    .byte "YOU MISSED A CHEEK!", 0
s_m3:    .byte "YOU MISSED HIS CHIN!", 0
s_m4:    .byte "YOU MISSED AN EAR!", 0
s_m6:    .byte "YOU MISSED HIS NECK!", 0
s_m7:    .byte "YOU MISSED HIS NOSE!", 0
s_r0:    .byte "RUB IN HIS FOREHEAD!", 0
s_r1:    .byte "RUB IN THAT CHEEK!", 0
s_r3:    .byte "RUB IN HIS CHIN!", 0
s_r4:    .byte "RUB IN THAT EAR!", 0
s_r6:    .byte "RUB IN HIS NECK!", 0
s_r7:    .byte "RUB IN HIS NOSE!", 0

.segment "GFX3_SUN"
sun_hand:   .incbin "sun_hand.bin"
sun_swap:   .incbin "sun_swap.bin"
sun_blob:   .incbin "sun_blob.bin"
sun_shade:  .incbin "sun_shade.bin"        ; under the brim: a tile, eight rows of bits
sun_tone:   .incbin "sun_tone.bin"         ; per tile: covered skin's tones (16), how soon it burns (16)

; bank $7F
W_BLOB = $4000                  ; unpacked frames, brushes, mask, beam table
W_CAN  = $CA00                  ; the paintable tiles
W_BUB  = $F0A0                  ; a speech bubble, unpacked
W_HD0  = $F4A0                  ; BG1 scroll tables
W_HD1  = $F720
W_BT0  = $F9A0                  ; beam tables
W_BT1  = $F9B0

.segment "EV_SUN"
.include "sun_meta.inc"
.assert W_BLOB + BLOB_LEN <= W_CAN, error, "blob runs into the canvas"
.assert W_CAN + SUN_NCAN*32 <= W_BUB, error, "canvas too big"

; ---- state (bots in tools/pt/policies_sun.py read the first block by offset)
_vp .set 0
.macro VAR name, size
    name = ev_ram + _vp
    _vp .set _vp + size
.endmacro
VAR cx, 2                       ; 0  crosshair, 8.8
VAR cy, 2                       ; 2
VAR cvx, 2                      ; 4
VAR cvy, 2                      ; 6
VAR m_hx, 2                     ; 8  head offset, 8.8 signed
VAR m_hy, 2                     ; 10
VAR st, 2                       ; 12 what Colin is up to (ST_)
VAR coat, 2                     ; 14 coats finished
VAR clk, 2                      ; 16 frames left
VAR ammo, 2                     ; 18
VAR z_done, 16                  ; 20 per zone (word): 1 = covered
VAR z_cov, 16                   ; 36 pixels rubbed in
VAR z_burn, 16                  ; 52 0..255 in the high byte
VAR z_wet, 16                   ; 68 dabs waiting to be rubbed in
VAR z_pct, 16                   ; 84 0..100
VAR s_eyl, 4                    ; 100 screen x, y of the features
VAR s_eyr, 4                    ; 104
VAR s_nose, 4                   ; 108
VAR s_mou, 4                    ; 112
VAR s_hat, 4                    ; 116
VAR s_hand, 4                   ; 120
VAR s_tow, 4                    ; 124
VAR hat, 2                      ; 128 0 no, 1 landing, 2 on, 3 flying off
VAR reload, 2                   ; 130 frames until the new bottle is up
VAR flyon, 2                    ; 132 0 = no fly
VAR fly_x, 2                    ; 134 8.8
VAR fly_y, 2                    ; 136
VAR P_LOAD, 2                   ; 138 cream on the hand, pixels
VAR b1x, 2                      ; 140 beams (where they cross the top)
VAR b2x, 2                      ; 142
VAR nosep, 2                    ; 144 nose: 0 bare, 1 wet, 2 rubbed in
VAR meter, 2                    ; 146 burn meter 0..20
VAR btot, 2                     ; 148 points: base, style, penalty
VAR stot, 2                     ; 150
VAR ptot, 2                     ; 152

VAR over, 2                     ; 1 = the turn is over
VAR EV_SEED, 2
VAR lastpad, 2
VAR idle, 2
VAR elap, 2                     ; frames played
VAR evi, 2                      ; next crisis
VAR frz, 2                      ; hit-stop
VAR stt, 2                      ; frames in this state
VAR st1, 2                      ; its scratch
VAR rubbing, 2
VAR onface, 2                   ; the hand is on him
VAR rubsnd, 2
VAR reprt, 2                    ; frames until the stream's next blob
VAR held, 2
VAR sqz, 2                      ; bottle squeezed
VAR bdrop, 2                    ; bottle lowered, 8.8
VAR bx, 2                       ; nozzle
VAR by, 2
VAR m_vx, 2
VAR m_vy, 2
VAR m_tx, 2
VAR m_ty, 2
VAR m_ln, 2                     ; lean 8.8
VAR m_sq, 2                     ; stretch 8.8 (1/256ths)
VAR m_sqv, 2
VAR m_tu, 2                     ; features turned, 8.8 px
VAR m_ttu, 2
VAR m_bn, 2                     ; how far his face is bent sideways, 8.8 px, and
VAR m_by, 2                     ; round which line: a wobble plus a pushing hand
VAR m_pu, 2                     ; the hand's share
VAR jig, 2                      ; frames of wobble left / where in jig_tab they are
VAR m_shk, 2                    ; screen shake this frame
VAR shake, 2
VAR bob, 2
VAR dgx, 2                      ; dodge offset and time
VAR dgy, 2
VAR dgt, 2
VAR ohx, 2                      ; head last frame
VAR ohy, 2
VAR sq, 2
VAR chin, 2
VAR bodyy, 2
VAR hbody, 2
VAR hdb, 2
VAR hdt, 2
VAR hdlast, 4
VAR xT, 2                       ; expression override: time, eyes, mouth, brow
VAR xL, 2
VAR xR, 2
VAR xM, 2
VAR xB, 2
VAR brw, 2
VAR twe, 4                      ; half-way pictures: frames left
VAR twm, 2
VAR callp, 2                    ; a callout on its way: 2 clear, 1 print
VAR callc, 2
VAR callq, 2
VAR rubsh, 2                    ; hand still shown / patience: a thumb that slips off B for
VAR onfsh, 2                    ; a frame mustn't make everything blink
VAR blink, 2
VAR bubt, 2                     ; speech
VAR w_bub, 2
VAR s_bub, 2
VAR u_bub, 2
VAR bub_st, 2
VAR w_slot, 16
VAR s_slot, 16
VAR posep, 2                    ; your hand: pose, frames it must last
VAR handt, 2                    ; and how far it has come in: 0-3
VAR spread, 2                   ; frames since it last moved cream
VAR sqh, 2                      ; a cheek being shoved: frames left, which way (1 = left),
VAR sqd, 2
VAR towi, 2
VAR splats, 2                   ; how many to draw
VAR q_bank, 2                   ; the bank q_add reads from
VAR boopt, 2
VAR boops, 2
VAR eyecr, 2                    ; cream in the eye: time left, which
VAR eyewh, 2
VAR moucr, 2
VAR laugh, 2                    ; the friend in the background is losing it
VAR streak, 2
VAR z_dabs, 16                  ; dabs this coat, for NICE RUB
VAR z_red, 16                   ; went red this turn
VAR lipl, 2                     ; wet lip, for the moustache
VAR lipr, 2
VAR tricks, 2                   ; bits: moustache, war paint, santa, five, tug, hats...
VAR eyesc, 2                    ; eyes hit this coat
VAR n_eye, 2
VAR n_zone, 2
VAR stl, 10
VAR calt, 2                     ; callout
VAR coach, 2                    ; the tip on the board (coach_want), or 0
VAR didhat, 2                   ; done once: his hat, his hand, his towel
VAR didhand, 2
VAR didtow, 2
VAR didhit, 2
VAR didrub, 2
VAR hatx, 2
VAR haty, 2
VAR hatvx, 2
VAR hatvy, 2
VAR hdx, 2                      ; his hand, 8.8
VAR hdy, 2
VAR hits, 2
VAR twy, 2                      ; towel's rise, 8.8 px below its place
VAR b1p, 2                      ; beam phases
VAR b2p, 2
VAR zi, 2                       ; zone being looked after this frame
VAR burnt, 2                    ; sum of the burns / 8
VAR pcta, 2
VAR sh_pct, 2                   ; HUD as printed
VAR sh_scr, 2
VAR sh_sec, 2
VAR sh_met, 2
VAR scr, 2
VAR f_zone, 2                   ; fill job (sun_paint.inc)
VAR f_ptr, 2
VAR f_mode, 2
VAR z_stage, 16
VAR f_n, 2
VAR f_wait, 8
VAR w_i, 2
VAR r_i, 2
VAR Q_LEFT, 2
VAR P_X, 2
VAR P_Y, 2
VAR P_ST, 2
VAR P_OP, 2
VAR P_CNT, 2
VAR P_COL, 2
VAR P_SRC, 2
VAR P_YO, 2
VAR P_ROW, 2
VAR P_TR, 2
VAR P_TE, 2
VAR rubph, 2
VAR busy, 2                      ; something big happened this frame: put the rest off
VAR rx, 2
VAR ry, 2
VAR P_Y0, 2
VAR P_Y1, 2
VAR P_C, 2
VAR P_TILE, 2
VAR P_LO, 24
VAR P_HI, 24
VAR j_n, 2                      ; a splat's two stamps, next frame and the one after
VAR j_x, 2
VAR j_y, 2
VAR j_st, 2
VAR oamp, 2
VAR oaml, 2
VAR shy, 2                      ; sunglasses, 8.8
VAR wasb, 2
VAR k_bx, 12                    ; blobs in the air: x y vx vy (8.8), time, size
VAR k_by, 12
VAR k_vx, 12
VAR k_vy, 12
VAR k_t, 12
VAR k_sz, 12
NUM_ENT = 18
VAR E_TYPE, NUM_ENT*2           ; bits of mess: drops, sparkles, steam, splats
VAR E_X, NUM_ENT*2
VAR E_Y, NUM_ENT*2
VAR E_VX, NUM_ENT*2
VAR E_VY, NUM_ENT*2
VAR E_T, NUM_ENT*2
VAR z_paid, 16                  ; points a zone has paid this coat
VAR acc, 2                      ; points since the last +n went up
VAR acct, 2                     ; frames until the next may
NUM_POP = 3
VAR po_t, NUM_POP*2             ; +n / -n floating up: time, place, digits (tens of tens,
VAR po_x, NUM_POP*2             ; tens, ones in nibbles, bit 15 = a loss)
VAR po_y, NUM_POP*2
VAR po_d, NUM_POP*2
VAR po_n, 2
POP_T = 44
VAR sh_i, 2                     ; the hat's shade: tiles done, and 1 going on, 2 coming off
VAR sh_m, 2
VAR bcd, 2                      ; laps since his burn colours were mixed
VAR didcook, 2
VAR zdue, 2                     ; a zone is full: say so next frame
VAR crises, 13*4                ; tonight's tricks: frame, what
VAR hintz, 2                    ; the arrow's over this zone: zone * 2 + 1, 0 = no arrow
VAR stuck, 2                    ; frames since anything got covered
VAR hintb, 2                    ; the points when it last did
VAR glow, 2                     ; bare skin's glow: the step that's showing
VAR handc, 2                    ; cream on your hand, as drawn
VAR dryt, 2                     ; frames of rubbing with a dry hand
VAR hintw, 2                    ; it's cream not rubbed in (1), or skin he's missed (0)
VAR hintx, 2                    ; where: the tile's middle, from the head at rest
VAR hinty, 2
VAR hzw, 16                     ; per zone: its creamiest tile + 1, and its barest; 0 = none
VAR hzb, 16
VAR sc_z, 2                     ; the look round his face that finds them: zone * 2, place in
VAR sc_p, 2                     ; its list, how many times round, best so far (pixels, tile)
VAR sc_n, 2
VAR sc_bw, 2
VAR sc_wt, 2
VAR sc_bb, 2
VAR sc_bt, 2
VAR sayrow, 2                   ; the message line that's up: its row * 32, 0 = none
VAR oamh, 528
.assert _vp <= EV_RAM_SIZE, error, "ev_ram is full"

ST_IDLE   = 0
ST_SNEEZE = 1
ST_AWAY   = 2
ST_HAND   = 3
ST_TOWEL  = 4
ST_HAPPY  = 5                   ; coat done
ST_FRESH  = 6                   ; back from his swim
ST_LOBST  = 7
ST_FINISH = 8
ST_LEFT   = 9

FX_DROP = 1
FX_DROP2 = 2
FX_SPARK = 3
FX_STEAM = 4
FX_SPLAT = 5                    ; slides down what it hit
FX_RIDE  = 6                    ; same, stuck to his head

TURN     = 60*60                ; frames of sun
BOTTLE   = 14                   ; squirts in one
FLIGHT   = 12                   ; frames a blob is in the air
CALLROW  = 26                   ; the message line, over his shirt: clear of his hair and his face
HIROW    = 4                    ; ...and while his neck's being done, up out of the hand's way
DEMOROW  = 25                   ; ...and in the attract demo, whose banner is on row 27
JOLT     = $000A                ; into jig: frames, and which column of jig_tab
SHIVER   = $200A
HINT_T   = 150                  ; this long with nothing covered and an arrow shows him the place
DRY_T    = 24                   ; ...and this long rubbing with a dry hand, and he's told so
HAPPY_T  = 112                  ; how long a finished coat is enjoyed
AIM_LOW  = 212                  ; ...and near enough to the bottom that the hand gets all of his neck
AIM_TOP  = 46                   ; the crosshair stays clear of the board
RED      = 170                  ; burn above this is red
PINK     = 85
LOB      = 165                  ; average burn that makes a lobster

.a8
.i16
.include "evcommon.inc"
.include "sun_paint.inc"
.include "sun_draw.inc"

; A = signed 8.8 (A16) shifted right n
.macro ASRN n
.repeat n
    cmp #$8000
    ror a
.endrepeat
.endmacro
; the high byte of a signed 8.8 as a word (A16)
.macro INT
    xba
    and #$00FF
    eor #$0080
    sec
    sbc #$0080
.endmacro
.macro SAY n, t
    lda #(n)
    sta w_bub
    lda #(t)
    sta bubt
.endmacro
; CALL palette, string: a callout on the message line
.macro CALL pal, str
    ldx #.loword(str)
    lda #(pal)
    jsr callout
.endmacro
; FACE eyes left, right, mouth, brow, frames
.macro FACE l, r, m, b, t
    lda #(l)
    sta xL
    lda #(r)
    sta xR
    lda #(m)
    sta xM
    lda #(b)
    sta xB
    lda #(t)
    sta xT
.endmacro
.macro STYLE slot, n
    A16
    lda stl+(slot)*2
    clc
    adc #(n)
    sta stl+(slot)*2
    lda stot
    clc
    adc #(n)
    sta stot
    A8
.endmacro

; ==========================================================================
ev_sun:
    ENTER_BANK
    jsr init
    jsr frame_all
    jsl event_card
    jsr hud_static
    jsl event_countdown
    lda #SONG_SUN
    jsl music_play
    A16                         ; whatever is held now isn't input yet
    lda pad
    sta lastpad
    A8
@loop:
    jsl wait_frame
    lda over
    bne @end
    lda ev_giveup
    beq @go
    lda st                      ; (already burnt or finished: that result stands)
    cmp #ST_LOBST
    bcs @go
    lda #3
    sta ev_fail
    bra @end
@go:
    jsr play
    jsr frame_all
    jsr hud
    bra @loop
@end:
    stz ev_giveup
    jsl music_stop
    jsr results
    stz cgadsub_sh
    lda #$30
    sta cgwsel_sh
    jsl score_card
    stz WOBJSEL
    jsl hdma_off
    plb
    rtl

; colour `to` of the hand's palette = halfway from one to two. A16
.macro MIX to, one, two
    lda pal_buf+256+(one)*2
    and #$7BDE
    lsr a
    sta tmp0
.if two = 15
    lda #$3DEF                  ; white
.else
    lda pal_buf+256+(two)*2
    and #$7BDE
    lsr a
.endif
    clc
    adc tmp0
    sta pal_buf+256+(to)*2
.endmacro

init:
    jsl ppu_off
    jsl set_mode1_defaults
    jsl load_text_gfx
    lda #(VRAM_BG2MAP >> 8)     ; one screen, so a shake wraps onto itself
    sta BG2SC
    lda #(VRAM_BG1MAP >> 8)
    sta BG1SC
    jsr ev_clear
    jsr unpack
    jsr hd_init
    VLOAD VRAM_BGTILES, sun_bg, SUN_BGBYTES
    VLOAD VRAM_BG1MAP, sun_map1, 2048
    VLOAD VRAM_BG2MAP, sun_map2, 2048
    VLOAD VRAM_OBJTILES+$0900, sun_spr, 11776
    PLOAD 32, sun_pal, 96
    PLOAD 144, sun_sprpal, 112
    jsr heckler
    lda cur_player
    ldy #$0000
    jsl player_palette
    A16
    lda f:sun_pal+2             ; your hand in the same ink as everything else, and
    sta pal_buf+256+2           ; with half tones between the colours you came in
    MIX 11, 2, 3
    MIX 13, 5, 6
    MIX 14, 5, 15
    A8                          ; the light on your knuckles and the dark between your fingers:
    lda cur_player              ; your own (docs/CAST.md), as your face has them
    jsl player_who
    A16
    and #$00FF
    asl a
    asl a
    asl a
    asl a
    tax
    lda f:who_body,x
    sta pal_buf+256+10*2
    lda f:who_body+6,x
    sta pal_buf+256+12*2
    lda #$7FFF                  ; and the cream between your fingers
    sta pal_buf+256+8*2
    lda #$773A
    sta pal_buf+256+9*2
    lda #$76B2
    sta pal_buf+256+15*2
    lda #$007F
    sta q_bank
    A8
    ; HDMA 7: BG1 scroll, two registers written twice; 5/6: a window each
    lda #$03
    sta $4370
    lda #$0D
    sta $4371
    lda #$7F
    sta $4374
    lda #$41
    sta $4350
    sta $4360
    lda #<WH0
    sta $4351
    lda #<WH2
    sta $4361
    lda #$7F
    sta $4354
    sta $4357
    sta $4364
    sta $4367
    lda #$A0
    sta WOBJSEL
    stz WOBJLOG
    lda #$10                    ; colour maths inside the beams only
    sta cgwsel_sh
    lda #$33
    sta cgadsub_sh
    lda #$E0
    sta hdma_sh
    ; the canvas
    ldx #SUN_ROWS-1
@row:
    jsr fresh_row
    lda #$FF
    sta P_LO,x                  ; (it's in VRAM already)
    stz P_HI,x
    dex
    bpl @row
    lda #SUN_ROWS
    sta r_i
    ldx #SUN_NCAN
    stx w_i
    ldx #$FFFF
    stx s_bub
    stx w_bub
    stx sh_pct
    stx sh_scr
    stx sh_sec
    stx sh_met
    stx handc
    ldx #$0000
@sl:
    lda #$FF
    sta s_slot,x
    sta s_slot+1,x
    inx
    inx
    cpx #(NSLOT*2)
    bne @sl
    ldx #512
    stx oaml
    A16                         ; everyone gets the same Colin, tonight's
    lda #$2B1D
    eor night
    bne @seed
    lda #$2B1D
@seed:
    sta EV_SEED
    A8
    jsr deal
    ldx #TURN
    stx clk
    ldx #BOTTLE
    stx ammo
    ldx #(HEAD_X+36)*256        ; on a cheek: the first squirt is a good one
    stx cx
    ldx #136*256
    stx cy
    ldx #40
    stx blink
    ldx #$4000
    stx b1p
    ldx #$B000
    stx b2p
    ldx #210
    stx b1x
    ldx #380
    stx b2x
    FACE EY_WIDE, EY_WIDE, MO_OH, 1, 60
    jsr burn_colours
    ; the first pictures go straight in
    lda #$17
    sta tm_sh
    ldx #4                      ; a few dark frames: every slot gets its turn
@w:
    phx
    jsr frame_all
    jsl wait_frame
    plx
    dex
    bne @w
    rts

; everything that makes a frame out of the state
frame_all:
    jsr express
    jsr build_scroll
    jsr build_beams
    A16
    lda #4000                   ; bytes this vblank can take, sprites aside
    ldx pal_dirty
    sta Q_LEFT
    A8
    lda pal_dirty
    beq @p
    A16
    lda Q_LEFT
    sec
    sbc #512
    sta Q_LEFT
    A8
@p:
    lda txt_dirty
    beq @t
    A16
    lda Q_LEFT
    sec
    sbc #2048
    sta Q_LEFT
    A8
@t:
    ; a new picture can wait a frame if this one is already a long one
    lda $213F                   ; (sets the counter's two reads to low, high)
    lda SLHV
    lda $213D
    xba
    lda $213D
    and #1
    xba
    A16
    sec
    sbc #225
    bpl @vb
    clc
    adc #262
@vb:
    cmp #150                    ; lines gone since the last vblank
    A8
    bcs @late
    ldy st                      ; (a hand or a towel up is forty more sprites to place)
    cpy #ST_HAND
    bcc @early
    cpy #ST_HAPPY
    bcs @early
    cmp #108
    bcs @late
@early:
    ldx bcd
    beq @slots
    cpx #6                      ; his burn colours: on a quiet frame, or once in a while
    bcs @mix
    cmp #100
    bcs @slots
@mix:
    lda f_zone                  ; (not while a patch is being painted: that has the vblank)
    bne @slots
    stz bcd
    lda pal_dirty
    pha
    jsr burn_colours
    pla
    bne @late
    A16
    lda Q_LEFT
    sec
    sbc #512
    sta Q_LEFT
    A8
    bra @late
@slots:
    jsr slots
@late:
    jsr flush_canvas
    jmp draw

; ==========================================================================
; one frame of play
play:
    .a8
    lda frz
    beq @run
    dec frz
    jmp call_tick
@run:
    stz busy
    jsr call_tick
    jsr timers
    lda st
    cmp #ST_HAPPY
    bcs @nopad                  ; no aiming while he celebrates, burns or leaves
    jsr aim
    jsr squirt
    bra @padded
@nopad:
    cmp #ST_LOBST
    bcc @padded
    A16                         ; it's over: put the bottle down
    lda bdrop
    clc
    adc #$0300
    cmp #$5800
    bcs @put
    sta bdrop
@put:
    A8
@padded:
    jsr colin
    jsr hold_on
    jsr blobs
    jsr mess
    jsr fly
    jsr second_stamp            ; one of these a frame: they share the time
    jsr shade_tick
    jsr wipe_tick
    jsr fill_tick
    lda zdue
    bne @norub
    jsr rub
@norub:
    jsr hand_look
    jsr hint
    jsr fresh_tick
    jsr pops
    jsr sun
    jsr zones
    jsr schedule
    jmp idle_check

timers:
    .a8
.macro TICK v
.local tk
    lda v
    beq tk
    dec v
tk:
.endmacro
    TICK xT
    TICK bubt
    TICK boopt
    TICK eyecr
    TICK moucr
    TICK laugh
    TICK sqz
    TICK shake
    TICK dgt
    lda calt
    beq @c
    dec calt
    bne @c
    stz coach                   ; the tip it covered comes back (or hud wipes the row)
@c:
    A16
    inc elap
    inc stt
    lda P_LOAD                  ; the hand dries
    beq @l
    bmi @z
    dec P_LOAD
    bra @l
@z:
    stz P_LOAD
@l:
    ; shake: left over right over left
    stz m_shk
    lda shake
    and #$00FF
    beq @s
    lsr a
    and #1
    asl a
    asl a
    dec a
    dec a
    sta m_shk
@s:
    A8
    lda m_shk+1
    bpl @sp
    stz bg2y
    rts
@sp:
    lda m_shk
    sta bg2y
    rts

; ---- the pad --------------------------------------------------------------
AIM_ACC  = $58
AIM_MAX  = $330
aim:
    .a8
    A16
    lda pad
    bit #PAD_LEFT
    beq @nl
    lda cvx
    sec
    sbc #AIM_ACC
    cmp #$8000
    bcc @xs
    cmp #.loword(-AIM_MAX)
    bcs @xs
    lda #.loword(-AIM_MAX)
    bra @xs
@nl:
    bit #PAD_RIGHT
    beq @nr
    lda cvx
    clc
    adc #AIM_ACC
    bmi @xs
    cmp #AIM_MAX
    bcc @xs
    lda #AIM_MAX
    bra @xs
@nr:
    lda cvx                     ; let go: it glides to a stop
    jsr glide
@xs:
    sta cvx
    lda pad
    bit #PAD_UP
    beq @nu
    lda cvy
    sec
    sbc #AIM_ACC
    cmp #$8000
    bcc @ys
    cmp #.loword(-AIM_MAX)
    bcs @ys
    lda #.loword(-AIM_MAX)
    bra @ys
@nu:
    bit #PAD_DOWN
    beq @nd
    lda cvy
    clc
    adc #AIM_ACC
    bmi @ys
    cmp #AIM_MAX
    bcc @ys
    lda #AIM_MAX
    bra @ys
@nd:
    lda cvy
    jsr glide
@ys:
    sta cvy
    ; move, inside the screen
    lda cx
    lsr a
    sta tmp0
    lda cvx
    ASRN 1
    clc
    adc tmp0
    cmp #(10*128)
    bcs @x1
    lda #(10*128)
@x1:
    cmp #(246*128)
    bcc @x2
    lda #(246*128)
@x2:
    asl a
    sta cx
    lda cy
    lsr a
    sta tmp0
    lda cvy
    ASRN 1
    clc
    adc tmp0
    cmp #(AIM_TOP*128)
    bcs @y1
    lda #(AIM_TOP*128)
@y1:
    cmp #(AIM_LOW*128)
    bcc @y2
    lda #(AIM_LOW*128)
@y2:
    asl a
    sta cy
    A8
    rts
glide:                          ; A = speed -> 3/4 of it, 0 when small. A16
    .a16
    sta tmp0
    ASRN 2
    sta tmp1
    lda tmp0
    sec
    sbc tmp1
    cmp #$0030
    bcc @z
    cmp #$FFD0
    bcs @z
    rts
@z:
    lda #0
    rts
.a8

; ---- the bottle -------------------------------------------------------------
squirt:
    .a8
    ; B: hand up, bottle down
    A16
    lda pad
    and #PAD_B
    sta rubbing
    beq @r0
    lda #7
    sta rubsh
@r0:
    lda rubsh
    beq @r1
    dec rubsh
@r1:
    lda onface
    and #$00FF
    beq @r2
    lda #7
    sta onfsh
@r2:
    lda onfsh
    beq @r3
    dec onfsh
@r3:
    lda pad
    and #PAD_A
    beq @r4
    stz rubsh
    stz onfsh
@r4:
    lda pad_new
    and #PAD_B
    beq @nb
    A8
    jsr slap                    ; boop, high five, grab the towel
    A16
@nb:
    lda reload                  ; the next bottle's on its way, hand on his face or not
    beq @full
    dec reload
    bne @full
    lda #BOTTLE
    sta ammo
    A8
    SFX SFX_CAN
    A16
@full:
    lda rubbing
    beq @bottle
    stz held
    lda bdrop
    clc
    adc #$0600
    cmp #$5800
    bcc @bd
    lda #$5800
@bd:
    sta bdrop
    A8
    rts
@bottle:
    .a16
    lda reload
    beq @up
    lda bdrop
    clc
    adc #$0500
    cmp #$5800
    bcc @bd2
    lda #$5800
@bd2:
    sta bdrop
    A8
    rts
@up:
    .a16
    lda bdrop
    sec
    sbc #$0700
    bcs @bu
    lda #0
@bu:
    sta bdrop
    lda pad
    and #PAD_A
    bne @a
    stz held
    A8
    rts
@a:
    .a16
    lda pad_new
    and #PAD_A
    bne @dab
    inc held
    lda held
    cmp #14
    bcc @no
    dec reprt
    bpl @no
    lda #5
    sta reprt
    ldx #1                      ; the stream: small blobs
    bra @fire
@dab:
    stz held
    stz reprt
    ldx #0
@fire:
    A8
    jsr fire
@no:
    A8
    rts

; X = size (0 dab, 1 small)
fire:
    .a8
    stx tmp6
    ldx #$0000
@f:
    lda k_t,x
    beq @got
    inx
    inx
    cpx #12
    bne @f
    rts
@got:
    lda #7
    sta sqz
    sta busy                    ; (7: small enough for a splat beside it)
    SFX SFX_SQUIRT
    A16
    lda tmp6
    sta k_sz,x
    lda bx
    xba
    sta k_bx,x
    lda by
    xba
    sta k_by,x
    ; where to: the crosshair; the last three squirts in a bottle splutter
    lda cx
    sta tmp0
    lda cy
    sta tmp1
    lda ammo
    cmp #4
    bcs @aimed
    phx
    A8
    lda #28
    jsr ev_range
    A16
    and #$00FF
    sec
    sbc #14
    xba
    clc
    adc tmp0
    sta tmp0
    A8
    lda #28
    jsr ev_range
    A16
    and #$00FF
    sec
    sbc #14
    xba
    clc
    adc tmp1
    sta tmp1
    plx
@aimed:
    ; velocity: there in FLIGHT frames, with a lob (gravity in blobs)
    lda tmp0
    lsr a
    sta tmp2
    lda k_bx,x
    lsr a
    sta tmp3
    lda tmp2
    sec
    sbc tmp3
    jsr div6
    sta k_vx,x
    lda tmp1
    lsr a
    sta tmp2
    lda k_by,x
    lsr a
    sta tmp3
    lda tmp2
    sec
    sbc tmp3
    jsr div6
    sec
    sbc #GRAV*(FLIGHT+1)/2
    sta k_vy,x
    lda #FLIGHT
    sta k_t,x
    dec ammo
    bne @more
    ; empty: PFFFT
    lda #54
    sta reload
    A8
    SFX SFX_COUGH
    CALL TP_ORANGE, s_pfft
    A16
@more:
    A8
    jmp dodge
GRAV = $0050
div6:                           ; A = signed -> A / 6. A16
    .a16
    php
    cmp #$8000
    bcc @p
    eor #$FFFF
    inc a
@p:
    sta WRDIVL
    A8
    lda #6
    sta WRDIVB
    A16
    nop
    nop
    nop
    nop
    nop
    nop
    lda RDDIVL
    plp
    bpl @q
    eor #$FFFF
    inc a
@q:
    rts
.a8

; ---- B just went down: on the nose, on his hand, on the towel? -------------
slap:
    .a8
    A16
    lda st
    cmp #ST_HAND
    jne @nohand
    lda hdx
    sta tmp0
    lda hdy
    sta tmp1
    ldx #$1814                  ; 20 x 24
    jsr near_cur
    bcs @nohand
    A8
    lda #40                     ; HIGH FIVE
    jsr hand_away
    lda #1
    sta didhand
    lda #6
    sta frz
    SFX SFX_CHEER
    FACE EY_WIDE, EY_WIDE, MO_LAUGH, 0, 50
    SAY BB_HEY, 50
    ldx #$0900
    stx m_sqv
    lda #3
    jsr trick
    bne @hx
    STYLE 4, 120
    CALL TP_GREEN, s_five
    jsl trick_seen
@hx:
    A8
    rts
@nohand:
    .a16
    lda s_nose
    xba
    sta tmp0
    lda s_nose+2
    clc
    adc #4
    xba
    sta tmp1
    ldx #$0D0B
    jsr near_cur
    bcs @no
    lda st
    cmp #ST_TOWEL
    beq @no
    lda nosep
    cmp #1
    beq @no                     ; (there's cream on it: that's rubbing)
    A8
    lda #40                     ; BOOP
    sta boopt
    SFX SFX_HORN
    lda #3
    sta frz
    FACE EY_OPEN, EY_OPEN, MO_OH, 0, 40
    SAY BB_HONK, 46
    ldx #$F900
    stx m_sqv
    inc boops
    lda boops
    cmp #1
    bne @no8
    STYLE 4, 50
    CALL TP_PINK, s_boop
    jsl trick_seen
@no8:
    A16
@no:
    A8
    rts

; carry clear when the crosshair is within X lo / X hi (px) of tmp0 / tmp1 (8.8)
near_cur:
    .a16
    stx tmp2
    lda cx
    sec
    sbc tmp0
    bcs @a
    eor #$FFFF
    inc a
@a:
    xba
    and #$00FF
    sta tmp3
    lda tmp2
    and #$00FF
    cmp tmp3
    bcc @far
    lda cy
    sec
    sbc tmp1
    bcs @b
    eor #$FFFF
    inc a
@b:
    xba
    and #$00FF
    sta tmp3
    lda tmp2+1
    and #$00FF
    cmp tmp3
    bcc @far
    clc
    rts
@far:
    sec
    rts
.a8

; the hand on his face goes where the face goes
hold_on:
    .a8
    A16
    lda onface
    beq @x
    lda m_hx
    sec
    sbc ohx
    clc
    adc cx
    cmp #(10*256)
    bcc @y
    cmp #(246*256)
    bcs @y
    sta cx
@y:
    lda m_hy
    sec
    sbc ohy
    clc
    adc cy
    cmp #(AIM_TOP*256)
    bcc @x
    cmp #(206*256)
    bcs @x
    sta cy
@x:
    lda m_hx
    sta ohx
    lda m_hy
    sta ohy
    A8
    rts

; screen px tmp0, tmp1 -> picture px P_X, P_Y and X = its cell in sun_cls. A16
to_face:
    .a16
    lda tmp1
    jsr vofs_at
    clc
    adc tmp1
    and #$00FF
    sta P_Y
    lda tmp1
    jsr hofs_at
    clc
    adc tmp0
    sta P_X
    bmi @off
    cmp #256
    bcs @off
    lsr a
    lsr a
    lsr a
    sta tmp2
    lda P_Y
    and #$00F8
    asl a
    asl a
    adc tmp2
    tax
    lda f:sun_cls,x
    and #$00FF
    rts
@off:
    lda #255
    rts
.a8

; ---- rubbing ----------------------------------------------------------------
rub:
    .a8
    stz onface
    lda rubbing+1
    beq @up
    lda st
    cmp #ST_HAPPY
    bcc rub_go
@up:
; a stroke once begun is painted to its end, wherever the hand has gone: a brush
; cut off half way leaves a flat edge on his face
rub_rest:
    lda rubph
    beq @no
    lda st
    cmp #ST_HAPPY
    bcs @drop
    lda j_n
    ora busy
    bne @no
    inc busy
    ldx rx
    stx P_X
    ldx ry
    stx P_Y
    stz P_WET
    ldx #SP_RUB
    stx P_ST
    ldx #2
    stx P_OP
    jsr stamp
    lda rubph
    inc a
    and #3
    sta rubph
@no:
    rts
@drop:
    stz rubph
    rts
rub_go:
    A16
    lda cx
    xba
    and #$00FF
    sta tmp0
    lda cy
    xba
    and #$00FF
    sta tmp1
    jsr to_face
    cmp #9
    bcs @off
    pha
    lda st
    cmp #ST_TOWEL
    bne @bare
    lda tmp1
    cmp s_tow+2
    bcc @bare
    pla                         ; a handful of towel: pull it down
    lda cvy
    bmi @x
    cmp #$0180
    bcc @x
    lda stt
    cmp #20
    bcc @x
    A8
    jmp towel_tug
@bare:
    pla
    A8
    lda #1
    sta onface
    ; it only rubs while it moves
    A16
    lda cvx
    bpl @ax
    eor #$FFFF
    inc a
@ax:
    sta tmp3
    lda cvy
    bpl @ay
    eor #$FFFF
    inc a
@ay:
    clc
    adc tmp3
    cmp #$0060
    bcs @moving
@x:
    A8
    jmp rub_rest
@off:
    .a16
    A8
    jmp rub_rest
@moving:
    .a16
    ; the nose is its own thing
    lda nosep
    cmp #1
    bne @nn
    lda s_nose
    xba
    sta tmp0
    lda s_nose+2
    xba
    sta tmp1
    ldx #$1410
    jsr near_cur
    bcs @nn
    inc nosep+0
    dec nosep+0
    lda z_cov+14
    clc
    adc #9
    sta z_cov+14
    cmp #100
    bcc @nn
    lda #2
    sta nosep
@nn:
    lda rubph
    bne @ph
    lda P_X                     ; (the brush stays put for its four quarters)
    sta rx
    lda P_Y
    sta ry
@ph:
    lda rx
    sta P_X
    lda ry
    sta P_Y
    stz P_WET
    lda #SP_RUB
    sta P_ST
    lda #2
    sta P_OP
    A8
    lda j_n
    ora busy
    bne @busy
    inc busy
    jsr stamp
    lda rubph
    inc a
    and #3
    sta rubph
@busy:
    A16
    lda P_CNT
    beq @dry
    lda #16
    sta spread
    stz dryt
    ; something went on: no more moustache or war paint under this hand
    lda P_WET
    and #$00FF
    beq @s
    jsr smear
@s:
    A8
    lda #1
    sta didrub
    inc rubsnd
    lda rubsnd
    cmp #9
    bcc @x8
    stz rubsnd
    SFX SFX_STEP
@x8:
    rts
@dry:
    .a16
    ; nothing moved. All of it covered here, or is the hand dry? Then it squeaks and sticks
    lda P_LOAD
    bne @wet
    lda spread
    and #$00FF
    bne @wet
    lda dryt
    cmp #240
    bcs @k
    inc dryt
@k:
    and #$001F
    cmp #$0004
    bne @wet
    A8
    SFX SFX_SIP
@wet:
    A8
    rts

; what your hand looks like: cream between the fingers, or only shade
hand_look:
    .a8
    ldx P_LOAD
    bne @some
    lda spread
    beq @dry
@some:
    ldx #$0001
@dry:
    cpx handc
    beq @x
    stx handc
    A16
    txa
    beq @bare
    lda #$7FFF
    sta pal_buf+256+8*2
    lda #$773A
    sta pal_buf+256+9*2
    lda #$76B2
    sta pal_buf+256+15*2
    bra @set
@bare:
    lda pal_buf+256+3*2         ; (skin in shade)
    sta pal_buf+256+8*2
    sta pal_buf+256+9*2
    sta pal_buf+256+15*2
@set:
    A8
    lda #1
    sta pal_dirty
@x:
    rts

; a look round his face, a few tiles a frame, for cream that's still wet and skin that's
; still bare: only while nothing's getting done. Two rows of a tile tell enough
SCAN_N = 8
scan:
    .a8
    ldx dryt
    cpx #$0004
    bcs @go
    ldx stuck
    cpx #(HINT_T - 60)
    bcs @go
    ldx #$0000
    stx sc_z
    stx sc_p
    stx sc_n
    rts
@go:
    lda #SCAN_N
    sta tmp7
    A16
    lda sc_p
    bne @t
    ldx sc_z
    lda sun_zl,x
    sta sc_p
    stz sc_bw
    stz sc_bb
@t:
    ldx sc_p
    lda a:0,x
    cmp #$FFFF
    jeq @end
    sta tmp0
    txa
    clc
    adc #4
    sta sc_p
    lda tmp0
    cmp sun_rb+21*2             ; (the last row's off the bottom of the screen)
    jcs @b
    asl a
    asl a
    asl a
    tay                         ; its mask
    asl a
    asl a
    tax                         ; and its picture
    stz tmp4
    stz tmp5
    A8
    phb
    lda #$7F
    pha
    plb
.repeat 2, I
    lda a:W_CAN+17+4+I*6,x      ; 1xxx: not covered
    and a:W_MASK+2+I*3,y
    beq :+
    phx
    TAXB
    lda f:sun_pop,x
    plx
    clc
    adc tmp5
    sta tmp5
:
    lda a:W_CAN+16+4+I*6,x      ; 001x: wet
    ora a:W_CAN+17+4+I*6,x
    eor #$FF
    and a:W_MASK+2+I*3,y
    beq :+
    phx
    TAXB
    lda f:sun_pop,x
    plx
    clc
    adc tmp4
    sta tmp4
:
.endrepeat
    plb
    A16
    lda tmp4
    cmp sc_bw
    bcc @w
    beq @w
    sta sc_bw
    lda tmp0
    inc a
    sta sc_wt
@w:
    lda tmp5
    cmp sc_bb
    bcc @b
    beq @b
    sta sc_bb
    lda tmp0
    inc a
    sta sc_bt
@b:
    A8
    dec tmp7
    A16
    jne @t
    A8
    rts
@end:
    .a16
    ldx sc_z
    ldy #$0000
    lda sc_bw                   ; (a pixel or two is nothing anyone can see)
    cmp #3
    bcc @nw
    ldy sc_wt
@nw:
    tya
    sta hzw,x
    ldy #$0000
    lda sc_bb
    cmp #3
    bcc @nb
    ldy sc_bt
@nb:
    tya
    sta hzb,x
    stz sc_p
    inx
    inx
    cpx #14
    bcc @z
    inc sc_n
    lda nosep                   ; his nose is a sprite, with a word of its own
    ldy #$0000
    cmp #1
    bne @n1
    iny
@n1:
    tya
    sta hzw+14
    ldx #$0000
@z:
    stx sc_z
    A8
    rts

; nothing covered for a while: an arrow over the biggest bit he's missed, or the cream that's
; waiting there, and all of his bare skin glows, until something is
hint:
    .a8
    jsr scan
    lda didhit
    jeq @off
    lda didrub
    jeq @off
    lda st
    cmp #ST_HAND                ; (a hand, a towel, a finished coat: one thing at a time)
    jcs @off
    ldx btot
    cpx hintb
    jne @moved
    ldx stuck
    cpx #HINT_T
    jeq @on
    cpx #(HINT_T - 1)           ; (once round his face first)
    bne @count
    lda sc_n
    beq @wait
@count:
    inx
    stx stuck
    cpx #HINT_T
@wait:
    jne glow_off
    ; cream that's waiting comes first, then the least covered of them
    stz hintz
    lda #1
    sta hintw
@pass:
    ldx #$0000
    lda #100
    sta tmp0
@z:
    lda z_done,x
    bne @n
    cpx #$0000
    bne @hatless
    lda hat                     ; (not under his hat)
    bne @n
@hatless:
    lda hintw
    beq @any
    lda hzw,x
    ora hzw+1,x
    beq @n
@any:
    lda z_pct,x
    cmp tmp0
    bcs @n
    sta tmp0
    txa
    inc a
    sta hintz
@n:
    inx
    inx
    cpx #16
    bne @z
    lda hintz
    bne @found
    lda hintw
    beq @on
    stz hintw
    bra @pass
@found:
    dec a
    TAXB
    A16
    lda z_x,x                   ; its middle, unless there's a tile to point at
    sta hintx
    lda z_y,x
    sta hinty
    cpx #14
    beq @here
    lda hintw
    beq @bare
    lda hzw,x
    bra @tile
@bare:
    lda hzb,x
@tile:
    beq @here
    dec a
    sta tmp0
    ldx #((SUN_ROWS-1)*2)       ; which row it's in
@r:
    lda sun_rb,x
    cmp tmp0
    bcc @row
    beq @row
    dex
    dex
    bne @r
@row:
    lda tmp0
    sec
    sbc sun_rb,x
    sta tmp1
    txa
    asl a
    asl a
    clc
    adc #(SUN_CR*8)             ; (the picture's 4 px up, and 10 to the left, on screen)
    sta hinty
    txa
    lsr a
    tax
    lda sun_r0,x
    and #$00FF
    clc
    adc tmp1
    asl a
    asl a
    asl a
    sec
    sbc #(128 - 4)
    sta hintx
@here:
    A8
@on:
    lda elap
    and #$07
    cmp #$02
    bne @x
    lda elap                    ; up and down in eight steps of eight frames
    lsr a
    lsr a
    lsr a
    and #$07
    TAXB
    lda glow_seq,x
    cmp glow
    beq @x
    jmp set_glow
@x:
    rts
@moved:
    stx hintb
@off:
    stz stuck
    stz stuck+1
    stz hintz
glow_off:
    lda glow
    beq hx
    lda #0
; A = the step
set_glow:
    sta glow
    asl a
    asl a
    asl a
    asl a
    TAXB
    A16
.repeat 4, I
    lda sun_glow+I*2,x
    sta pal_buf+(32+8+I)*2
    lda sun_glow+8+I*2,x
    sta pal_buf+(64+8+I)*2
.endrepeat
    A8
    lda #1
    sta pal_dirty
hx:
    rts
glow_seq: .byte 0, 1, 2, 3, 3, 2, 1, 0

; the hand went through wet cream at P_X, P_Y: that zone's dabs are gone. A16
smear:
    .a16
    lda P_Y
    and #$00F8
    asl a
    asl a
    sta tmp2
    lda P_X
    lsr a
    lsr a
    lsr a
    clc
    adc tmp2
    tax
    lda f:sun_cls,x
    and #$00FF
    cmp #7
    bcs @lip
    asl a
    tax
    stz z_wet,x
@lip:
    lda P_Y
    cmp #140
    bcc @x
    cmp #172
    bcs @x
    stz lipl
    stz lipr
@x:
    rts
.a8

; ---- blobs in the air ---------------------------------------------------------
blobs:
    .a8
    ldx #$0000
@k:
    lda k_t,x
    beq @next
    A16
    lda k_bx,x
    clc
    adc k_vx,x
    sta k_bx,x
    lda k_vy,x
    clc
    adc #GRAV
    sta k_vy,x
    clc
    adc k_by,x
    sta k_by,x
    A8
    dec k_t,x
    bne @next
    phx
    jsr land
    plx
@next:
    inx
    inx
    cpx #12
    bne @k
    rts

; blob X lands: what did it hit?
land:
    .a8
    lda #1
    sta busy
    A16
    lda k_sz,x
    sta tmp6
    lda k_bx,x
    xba
    and #$00FF
    sta tmp0
    lda k_by,x
    xba
    and #$00FF
    sta tmp1
    ; --- a passing black fly
    lda flyon
    cmp #1
    bne @nofly
    lda fly_x
    xba
    and #$00FF
    ldy fly_y
    sty tmp3
    sta tmp2
    lda tmp3
    xba
    and #$00FF
    sta tmp3
    ldx #$0F0F
    jsr hit_box
    bcs @nofly
    lda #2                      ; down it goes, in white
    sta flyon
    stz st1+0
    A8
    jsr splash
    SFX SFX_POP
    STYLE 4, 150
    CALL TP_GREEN, s_fly
    jsl trick_seen
    lda #30
    sta laugh
    rts
@nofly:
    .a16
    ; --- his hand
    lda st
    cmp #ST_HAND
    bne @nohand
    lda hdx
    xba
    and #$00FF
    sta tmp2
    lda hdy
    xba
    and #$00FF
    sta tmp3
    ldx #$1814
    jsr hit_box
    bcs @nohand
    A8
    jsr splash
    lda #FX_SPLAT
    jsr splat_at
    SFX SFX_POP
    stz streak
    inc hits
    lda hits
    cmp #2
    bcc @hx
    lda #30
    jsr hand_away
    lda #1
    sta didhand
    SAY BB_DUDE, 50
@hx:
    rts
@nohand:
    .a16
    ; --- the towel
    lda st
    cmp #ST_TOWEL
    bne @notowel
    lda tmp1
    cmp s_tow+2
    bcc @notowel
    lda tmp0
    sec
    sbc s_tow
    clc
    adc #56
    cmp #112
    bcs @notowel
    A8
    jsr splash
    lda #FX_RIDE
    jsr splat_at
    SFX SFX_POP
    stz streak
    inc hits
    lda hits
    cmp #3
    bcc @tx
    jmp towel_drop
@tx:
    rts
@notowel:
    .a16
    ; --- the hat
    lda hat
    cmp #2
    bne @nohat
    lda s_hat
    sta tmp2
    lda s_hat+2
    sec
    sbc #14
    sta tmp3
    ldx #$1838
    jsr hit_box
    bcs @nohat
    A8
    jsr splash
    jmp hat_off
@nohat:
    .a16
    ; --- eyes: not skin
    lda s_eyl
    sta tmp2
    lda s_eyl+2
    sta tmp3
    ldx #$0D0C
    jsr hit_box
    ldy #0
    bcc @eye
    lda s_eyr
    sta tmp2
    lda s_eyr+2
    sta tmp3
    ldx #$0D0C
    jsr hit_box
    ldy #1
    bcs @noeye
@eye:
    sty eyewh
    A8
    jmp eye_hit
@noeye:
    .a16
    ; --- an open mouth
    lda s_slot+4
    jsr mouth_open
    beq @nomouth
    lda s_mou
    sta tmp2
    lda s_mou+2
    clc
    adc #3                      ; (his moustache is fair game)
    sta tmp3
    ldx #$090E
    jsr hit_box
    bcs @nomouth
    A8
    jmp mouth_hit
@nomouth:
    .a16
    ; --- the nose
    lda s_nose
    sta tmp2
    lda s_nose+2
    sta tmp3
    ldx #$100B
    jsr hit_box
    bcs @nonose
    A8
    jmp nose_hit
@nonose:
    .a16
    jsr to_face
    cmp #7
    bcc @skin
    cmp #8
    beq @free
    cmp #9
    beq @hair
    ; missed him: over the shoulder, into the trees
    A8
    stz streak
    jsr splash
    lda #FX_SPLAT
    jsr splat_at
    SFX SFX_SPLASH
    rts
@hair:
    .a16
    A8
    stz streak
    jsr splash
    lda #FX_RIDE
    jsr splat_at
    SFX SFX_POP
    lda bubt
    bne @hh
    SAY BB_NOT_MY_HAIR, 60
    FACE EY_HALF, EY_HALF, MO_FLAT, 2, 44
@hh:
    rts
@free:
    .a16
    A8
    jsr cream_on
    jmp prank_check
@skin:
    .a16
    asl a
    tax                         ; zone * 2
    lda P_Y
    cmp #143
    bcc @nolip
    cmp #163
    bcs @nolip
    lda P_X                     ; upper lip, left or right of the middle
    sec
    sbc #128
    bcs @lr
    eor #$FFFF
    inc a
    cmp #28
    bcs @nolip
    lda #1
    sta lipl
    bra @nolip
@lr:
    cmp #28
    bcs @nolip
    lda #1
    sta lipr
@nolip:
    lda z_done,x
    bne @again
    inc z_wet,x
    inc z_dabs,x
    lda z_wet,x
    cmp #4
    bcs @much
    phx
    A8
    jsr cream_on
    jsr clean_hit
    plx
    lda #1
    sta didhit
    jmp prank_check
@much:
    .a16
    A8
    jsr cream_on
    stz streak
    lda calt
    bne @mm
    CALL TP_ORANGE, s_much
@mm:
    jmp prank_check
@again:
    .a16
    A8                          ; covered already: it just slides off
    stz streak
    jsr splash
    lda #FX_RIDE
    jsr splat_at
    SFX SFX_POP
    rts

; carry clear when tmp0/1 is within X lo / X hi of tmp2/3 (px words). A16
hit_box:
    .a16
    stx tmp4
    lda tmp0
    sec
    sbc tmp2
    bpl @a
    eor #$FFFF
    inc a
@a:
    sta tmp5
    lda tmp4
    and #$00FF
    cmp tmp5
    bcc @far
    lda tmp1
    sec
    sbc tmp3
    bpl @b
    eor #$FFFF
    inc a
@b:
    sta tmp5
    lda tmp4+1
    and #$00FF
    cmp tmp5
    bcc @far
    clc
    rts
@far:
    sec
    rts
; A = mouth frame -> A = 0 (Z) when it's shut. A16
mouth_open:
    tax
    lda mo_open,x
    and #$00FF
    rts
.a8
; 1 = open, 2 = shut, 0 = in between or something else
ey_cls: .byte 1, 1, 0, 0, 2, 2, 2, 0, 1
mo_cls: .byte 2, 2, 0, 1, 1, 2, 1, 0, 0, 0, 0, 2
mo_open: .byte 0, 0, 1, 1, 0, 0, 1, 1, 1, 1, 0, 0

; cream onto the canvas at P_X, P_Y: the shaded edge now, the top next frame
cream_on:
    .a8
@fin:                           ; (the last one hasn't finished? now, then)
    lda j_n
    beq @ok
    stz busy                    ; every time round: second_stamp sets it, and won't run with it set
    ldx P_X
    phx
    ldx P_Y
    phx
    jsr second_stamp
    plx
    stx P_Y
    plx
    stx P_X
    bra @fin
@ok:
    lda #1
    sta busy
    jsr splash
    SFX SFX_POP
    ldx P_X
    stx j_x
    ldx P_Y
    stx j_y
    ldx #SP_DAB
    lda tmp6
    beq @big
    ldx #SP_SML
@big:
    stx j_st
    lda #4
    sta j_n
    ; the head takes the hit
    A16
    lda m_vy
    clc
    adc #$0090
    sta m_vy
    lda m_sqv
    sec
    sbc #$0180
    sta m_sqv
    A8
    lda didhit
    bne @x
    SAY BB_IS_THIS_COLD, 80
    FACE EY_WIDE, EY_WIDE, MO_OH, 1, 46
    ldx #SHIVER
    stx jig
@x:
    rts

second_stamp:
    .a8
    lda j_n
    beq @x
    lda busy
    cmp #1
    beq @x
    dec j_n
    ldx j_x
    stx P_X
    ldx j_y
    stx P_Y
    ldx j_st
    stx P_ST
    lda #1
    sta P_OP
    stz P_OP+1
    lda j_n
    lsr a
    beq @top
    A16                         ; its shaded edge first
    lda P_ST
    sec
    sbc #768
    sta P_ST
    stz P_OP
    A8
@top:
    jsr stamp
    lda #1
    sta busy
@x:
    rts

; a clean hit on bare skin
clean_hit:
    .a8
    inc streak
    lda streak
    cmp #3
    bcc @x
    lda streak
    cmp #20
    bcs @x
    STYLE 0, 10
    A16
    lda acc                     ; (it goes up with the next +n)
    clc
    adc #10
    sta acc
    A8
    ldx #.loword(s_cl5)
    lda streak
    cmp #5
    beq @say
    ldx #.loword(s_cl10)
    cmp #10
    beq @say
    ldx #.loword(s_cl15)
    cmp #15
    bne @x
@say:
    lda #TP_CYAN
    jsr callout
@x:
    rts

nose_hit:
    .a8
    lda nosep
    cmp #2
    bcc @go
    stz streak
    jsr splash
    lda #FX_RIDE
    jsr splat_at
    SFX SFX_POP
    rts
@go:
    lda nosep
    pha
    lda #1
    sta nosep
    lda #1
    sta didhit
    inc z_dabs+14
    jsr splash
    SFX SFX_POP
    FACE EY_OPEN, EY_OPEN, MO_OH, 1, 24
    lda #24
    sta boopt                   ; (he looks at it)
    pla
    bne @x
    jsr clean_hit
    ; right on the bridge?
    A16
    lda tmp2
    sec
    sbc #4
    sta tmp2
    lda tmp3
    sec
    sbc #3
    sta tmp3
    lda s_nose
    sta tmp2
    lda s_nose+2
    sbc #3
    sta tmp3
    ldx #$0504
    jsr hit_box
    A8
    bcs @x
    lda #4
    sta frz
    SFX SFX_BELL
    STYLE 3, 100
    CALL TP_YELLOW, s_bull
    jsl trick_seen
@x:
    rts

eye_hit:
    .a8
    lda #70
    sta eyecr
    sta xT
    lda #MO_SCREAM
    sta xM
    lda #EY_WIDE
    sta xL
    sta xR
    lda #1
    sta xB
    lda #7
    sta frz
    lda #12
    sta shake
    lda #70
    sta laugh
    stz streak
    inc n_eye
    lda #1
    sta eyesc
    jsr splash
    SFX SFX_YELP
    SAY BB_MY_EYES, 76
    ldx #$0A00
    stx m_sqv
    ldx #JOLT
    stx jig
    A16
    lda #50
    jsr lose
    A8
    ldx #.loword(s_eye0)
    bcc @said
    ldx #.loword(s_eye)
@said:
    lda #TP_ORANGE
    jsr callout
    lda #60
    sta dgt
    A16
    lda #0
    sta dgx
    lda #$0E00
    sta dgy
    A8
    rts

mouth_hit:
    .a8
    lda #60
    sta moucr
    sta laugh
    lda #5
    sta frz
    lda #8
    sta shake
    stz streak
    jsr splash
    SFX SFX_COUGH
    SAY BB_BLEHH, 66
    ldx #$F800
    stx m_sqv
    ldx #SHIVER
    stx jig
    A16
    lda #25
    jsr lose
    A8
    ldx #.loword(s_mouth0)
    bcc @said
    ldx #.loword(s_mouth)
@said:
    lda #TP_ORANGE
    jmp callout

; A = what it costs. It comes off at once, never more than there is, and floats up in
; red from where the blob landed (tmp0/1). Carry set when it was the full price. A16
lose:
    .a16
    sta tmp3
    lda btot
    clc
    adc stot
    sec
    sbc ptot
    cmp tmp3
    bcs @all
    sta tmp3
    cmp #0
    beq @x                      ; nothing to lose
    jsr @all
@x:
    clc
    rts
@all:
    lda ptot
    clc
    adc tmp3
    sta ptot
    lda tmp3
    ldy #$8000
    jsr pop_add
    sec
    rts

; A = points, Y = 0 won / $8000 lost, tmp0/1 = where: one of three float up. A16
pop_add:
    .a16
    cmp #1000
    bcc @ok
    lda #999
@ok:
    sty tmp2
    jsr @ten
    ora tmp2
    sta tmp2
    lda RDDIVL
    jsr @ten
    asl a
    asl a
    asl a
    asl a
    ora tmp2
    sta tmp2
    lda RDDIVL
    xba
    ora tmp2
    ldx po_n
    sta po_d,x
    lda tmp0
    sec
    sbc #10
    cmp #4
    bcs @x1
    lda #4
@x1:
    cmp #232
    bcc @x2
    lda #232
@x2:
    sta po_x,x
    lda tmp2                    ; (a loss clears the sight, which is right there)
    asl a
    lda tmp1
    bcc @near
    sbc #12
@near:
    sec
    sbc #14
    cmp #(AIM_TOP+4)
    bcs @y1
    lda #(AIM_TOP+4)
@y1:
    sta po_y,x
    lda #POP_T
    sta po_t,x
    inx
    inx
    cpx #(NUM_POP*2)
    bcc @n
    ldx #$0000
@n:
    stx po_n
    rts
@ten:                           ; A / 10 in RDDIVL, the rest in A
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
    lda RDMPYL
    rts
.a8

; the +n at your hand: what the last half second put on, as soon as it's worth saying
pops:
    .a8
    A16
    ldx #$0000
@t:
    lda po_t,x
    beq @n
    dec po_t,x
@n:
    inx
    inx
    cpx #(NUM_POP*2)
    bne @t
    lda acct
    beq @due
    dec acct
@x:
    A8
    rts
@due:
    .a16
    lda acc
    beq @x
    cmp #15
    bcs @go
    lda onface                  ; (a trickle waits until the hand comes off)
    and #$00FF
    bne @x
@go:
    lda cx
    xba
    and #$00FF
    clc
    adc #18
    sta tmp0
    lda cy
    xba
    and #$00FF
    sta tmp1
    lda acc
    stz acc
    ldy #$0000
    jsr pop_add
    lda #30
    sta acct
    A8
    rts

; carry set when A is pressed in a scene that has already had its second on stage
skip:
    .a8
    A16
    lda stt
    cmp #70
    bcc @n
    lda pad_new
    and #PAD_A
    cmp #1
@n:
    A8
    rts

; ---- unrubbed cream in funny places ---------------------------------------------
prank_check:
    .a8
    lda lipl
    and lipr
    beq @nomo
    lda z_wet+6                 ; and a beard with it?
    beq @mo
    lda #2
    jsr trick
    bne @mo
    STYLE 4, 150
    CALL TP_YELLOW, s_santa
    bra @seen
@mo:
    lda #0
    jsr trick
    bne @nomo
    STYLE 4, 150
    CALL TP_YELLOW, s_tache
    bra @seen
@nomo:
    lda z_wet+2                 ; three stripes on each cheek and nothing on the brow
    cmp #3
    bcc @x
    lda z_wet+4
    cmp #3
    bcc @x
    lda z_wet
    bne @x
    lda #1
    jsr trick
    bne @x
    STYLE 4, 150
    CALL TP_YELLOW, s_war
@seen:
    jsl trick_seen
    SFX SFX_CHEER
    lda #60
    sta laugh
    FACE EY_HALF, EY_HALF, MO_SMIRK, 0, 60
@x:
    rts

; A = trick bit 0-7 -> Z clear (nonzero) when it has paid already
trick:
    .a8
    TAXB
    lda bits,x
    and tricks
    bne @had
    lda bits,x
    ora tricks
    sta tricks
    lda #0
    rts
@had:
    lda #1
    rts
bits: .byte 1, 2, 4, 8, 16, 32, 64, 128

; ---- Colin ----------------------------------------------------------------------
; a blob just left the bottle: does he see it coming?
dodge:
    .a8
    lda st
    cmp #ST_AWAY                ; (looking the other way: no idea)
    beq @x
    lda dgt
    bne @x
    lda coat
    cmp #3
    bcc @c
    lda #3
@c:
    TAXB
    jsr ev_rand
    cmp dg_odds,x
    bcs @x
    ; away from the crosshair, or straight down
    jsr ev_rand
    and #$03
    beq @duck
    lda #17
    jsr ev_range
    clc
    adc #14
    A16
    and #$00FF
    xba
    pha
    lda cx
    sec
    sbc m_hx
    cmp #HEAD_X*256
    pla
    bcc @right
    eor #$FFFF
    inc a
@right:
    sta dgx
    stz dgy
    bra @set
@duck:
    A16
    lda #$1C00
    sta dgy
    stz dgx
@set:
    A8
    lda #24
    sta dgt
@x:
    rts
dg_odds: .byte 56, 120, 165, 200
bob_ax:  .byte 7, 12, 17, 21
bob_sp:  .byte 1, 2, 2, 3

colin:
    .a8
    ; where he'd like to be: a figure of eight, more of it every coat
    lda coat
    cmp #3
    bcc @c
    lda #3
@c:
    TAXB
    lda onface                  ; a hand on his face steadies him
    beq @free
    lda frame
    and #$03
    bne @held
@free:
    lda bob
    clc
    adc bob_sp,x
    sta bob
@held:
    lda bob_ax,x
    sta tmp0
    stz tmp0+1
    phx
    lda bob
    jsl sin8
    A16
    and #$00FF
    eor #$0080
    sec
    sbc #$0080
    jsr smul
    asl a
    sta m_tx
    A8
    plx
    lda bob_ax,x
    lsr a
    sta tmp0
    lda bob
    asl a
    clc
    adc #40
    jsl sin8
    A16
    and #$00FF
    eor #$0080
    sec
    sbc #$0080
    jsr smul
    asl a
    sta m_ty
    ; dodging
    lda dgt
    and #$00FF
    beq @nd
    lda onface
    bne @nd
    lda m_tx
    clc
    adc dgx
    sta m_tx
    lda m_ty
    clc
    adc dgy
    sta m_ty
@nd:
    lda onface                  ; and pushed about by a rubbing hand
    and #$00FF
    beq @np
    lda cvx
    clc
    adc m_tx
    sta m_tx
@np:
    stz m_ttu
    A8
    lda st
    asl a
    TAXB
    jsr (.loword(st_tab),x)
    .a8
    ; spring after it
    A16
    lda m_tx
    sec
    sbc m_hx
    ASRN 4
    sta tmp0
    lda m_vx
    ASRN 2
    sta tmp1
    lda m_vx
    clc
    adc tmp0
    sec
    sbc tmp1
    sta m_vx
    clc
    adc m_hx
    sta m_hx
    lda m_ty
    sec
    sbc m_hy
    ASRN 4
    sta tmp0
    lda m_vy
    ASRN 2
    sta tmp1
    lda m_vy
    clc
    adc tmp0
    sec
    sbc tmp1
    sta m_vy
    clc
    adc m_hy
    sta m_hy
    ; the top of his head follows late
    lda m_vx
    asl a
    asl a
    asl a
    eor #$FFFF
    inc a
    sec
    sbc m_ln
    ASRN 2
    clc
    adc m_ln
    sta m_ln
    cmp #$8000
    bcs @lneg
    cmp #$1A00
    bcc @lok
    lda #$1A00
    sta m_ln
    bra @lok
@lneg:
    cmp #$E600
    bcs @lok
    lda #$E600
    sta m_ln
@lok:
    ; stretch and squash
    lda m_sq
    ASRN 3
    sta tmp0
    lda m_sqv
    sec
    sbc tmp0
    sta m_sqv
    ASRN 3
    sta tmp0
    lda m_sqv
    sec
    sbc tmp0
    sta m_sqv
    clc
    adc m_sq
    sta m_sq
    ; the features turn with the look
    lda m_ttu
    sec
    sbc m_tu
    ASRN 3
    clc
    adc m_tu
    sta m_tu
    jsr bend
    A8
    ; the hat
    lda hat
    asl a
    TAXB
    jsr (.loword(hat_tab),x)
    rts

; his face gives: a cheek goes along with the hand that rubs it, and a hit or a
; laugh sets his jowls going. 3 px at the very most, and a wobble is over in nine frames
bend:
    .a16
    lda onface
    and #$00FF
    beq @lift
    lda cvx                     ; the hand's speed, up to 3 px
@lift:
    sec
    sbc m_pu
    ASRN 2
    clc
    adc m_pu
    sta m_pu
    sta tmp0
    lda jig
    and #$00FF
    beq @still
    dec jig
    asl a
    ora jig+1
    and #$003E
    tax
    lda jig_tab-2,x
    clc
    adc tmp0
    sta tmp0
@still:
    lda tmp0
    bmi @neg
    cmp #$0300
    bcc @ok
    lda #$0300
    bra @ok
@neg:
    cmp #$FD00
    bcs @ok
    lda #$FD00
@ok:
    sta m_bn
    ; round the hand, or his cheeks; it slides over, but not while there's nothing to see
    lda onface
    and #$00FF
    beq @jowl
    lda cy
    xba
    and #$00FF
    bra @aim
@jowl:
    lda chin
    sec
    sbc #52
@aim:
    sta tmp1
    lda m_bn
    ASRN 6
    inc a
    cmp #2
    bcc @set
    lda tmp1
    sec
    sbc m_by
    cmp #$8000
    bcs @up
    cmp #6
    bcc @set
    lda m_by
    clc
    adc #6
    bra @put
@up:
    cmp #$FFFA
    bcs @set
    lda m_by
    sec
    sbc #6
    bra @put
@set:
    lda tmp1
@put:
    sta m_by
    rts
; last frame first
jig_tab: .word $0000, $0040, $00A0, $0040, $FF20, $FE40, $FF40, $0140, $0280, $0180, 0, 0, 0, 0, 0, 0
         .word $0000, $0000, $0050, $0050, $FFB0, $FF20, $FFC0, $0090, $0120, $00A0, 0, 0, 0, 0, 0, 0
.a8

st_tab: .addr c_idle, c_sneeze, c_away, c_hand, c_towel, c_happy, c_fresh, c_lobst, c_finish, c_left

go_state:                       ; A = state
    .a8
    sta st
    stz stt
    stz stt+1
    stz st1
    stz st1+1
    phx                         ; props start out of sight, before anything draws them
    ldx #$6400
    stx twy
    ldx #$3000
    stx hdx
    ldx #$E800
    stx hdy
    ldx #$8000
    stx shy
    plx
    rts

c_idle:
    rts

; AHH.. AHH.. CHOO: all the wet cream leaves
c_sneeze:
    .a8
    lda stt
    cmp #64
    bcs @blow
    ; winding up: back and up in steps
    lsr a
    lsr a
    lsr a
    lsr a
    TAXB
    lda sn_y,x
    A16
    and #$00FF
    xba
    eor #$FFFF
    inc a
    clc
    adc m_ty
    sta m_ty
    A8
    lda stt
    and #$0F
    cmp #1
    bne @x
    ldx #$0380
    stx m_sqv
    SFX SFX_READY
@x:
    rts
@blow:
    bne @after
    SFX SFX_COUGH
    SAY BB_CHOO, 50
    FACE EY_SHUT, EY_SHUT, MO_SCREAM, 2, 34
    lda #10
    sta shake
    lda #60
    sta laugh
    ldx #$F400
    stx m_sqv
    ldx #$0A00
    stx m_vy
    ldx #JOLT
    stx jig
    ldx #3
@d:
    phx
    A16
    lda s_nose
    sta tmp0
    lda s_nose+2
    clc
    adc #10
    sta tmp1
    A8
    jsr splash
    plx
    dex
    bne @d
    ldx #14
@wet:
    lda z_wet,x
    bne @lost
    dex
    dex
    bpl @wet
    jmp wipe_all
@lost:
    CALL TP_ORANGE, s_snz
    jmp wipe_all
@after:
    cmp #104
    bcc @y
    lda #ST_IDLE
    jmp go_state
@y:
    rts
sn_y: .byte 4, 9, 15, 20

wipe_all:                       ; every wet pixel goes; nose and pranks too
    .a8
    ldx #$0000
    stx w_i
    A16
@z:
    stz z_wet,x
    stz z_stage,x               ; (burnt patches get painted again)
    inx
    inx
    cpx #16
    bne @z
    stz lipl
    stz lipr
    lda nosep
    cmp #1
    bne @n
    stz nosep
    stz z_cov+14
@n:
    A8
    rts

; LA LA LA: he's looking at the trees. st1 = which way
c_away:
    .a8
    lda stt
    cmp #1
    bne @t
    jsr ev_rand
    and #1
    sta st1
    SAY BB_LA_LA_LA, 130
@t:
    A16
    lda #$0C00
    ldy st1
    beq @r
    lda #$F400
@r:
    sta m_ttu
    A8
    lda stt
    cmp #170
    bcc @x
    lda #ST_IDLE
    jsr go_state
    FACE EY_WIDE, EY_WIDE, MO_WORRY, 1, 30
@x:
    rts

; STOP: a big flat palm between you and him
c_hand:
    .a8
    A16
    lda stt
    cmp #1
    bne @t
    stz hits
    A8
    SAY BB_STOP, 90
    A16
@t:
    lda st1
    bne @leave
    ; it goes where you aim, a bit late, as far as his arm reaches
    lda cx
    cmp #60*256
    bcs @xa
    lda #60*256
@xa:
    cmp #176*256
    bcc @xb
    lda #176*256
@xb:
    lsr a
    sta tmp0
    lda hdx
    lsr a
    sta tmp1
    lda tmp0
    sec
    sbc tmp1
    ASRN 2
    clc
    adc hdx
    sta hdx
    lda cy
    cmp #84*256
    bcs @ya
    lda #84*256
@ya:
    cmp #180*256
    bcc @yb
    lda #180*256
@yb:
    lsr a
    sta tmp0
    lda hdy
    lsr a
    sta tmp1
    lda tmp0
    sec
    sbc tmp1
    clc
    adc #$0400
    ASRN 2
    clc
    adc hdy
    sta hdy
    lda stt
    cmp #280
    bcc @x
    A8
    lda #20
    jsr hand_away
    A16
    bra @x
@leave:
    dec st1
    beq @gone
    lda hdy
    clc
    adc #$0480
    cmp #$F000
    bcc @s
    lda #$F000
@s:
    sta hdy
@x:
    A8
    rts
@gone:
    .a16
    A8
    lda #ST_IDLE
    jmp go_state

hand_away:                      ; A = frames it takes
    .a8
    ldx st1
    bne @x
    sta st1
    stz st1+1
@x:
    rts

; the towel: up to his eyes. st1 = 1 on its way down
c_towel:
    .a8
    A16
    lda stt
    cmp #1
    bne @t
    stz hits
    A8
    SFX SFX_WHOOSH
    A16
@t:
    lda st1
    bne @down
    lda twy
    lsr a
    lsr a
    lsr a
    sta tmp0
    lda twy
    sec
    sbc tmp0
    sta twy
    lda stt
    cmp #320
    bcc @x
    lda #1
    sta st1
    bra @x
@down:
    lda twy
    clc
    adc #$0600
    sta twy
    cmp #$7000
    bcc @x
    A8
    lda #ST_IDLE
    jmp go_state
@x:
    A8
    rts
towel_drop:                     ; three hits: too soggy to hide behind
    .a8
    lda #1
    sta st1
    sta didtow
    SFX SFX_WHOOSH
    FACE EY_WIDE, EY_WIDE, MO_WORRY, 1, 50
    SAY BB_WHY, 60
    rts
towel_tug:
    .a8
    lda st1
    bne @x
    jsr towel_drop
    ldx #$0800
    stx m_sqv
    lda #4
    jsr trick
    bne @x
    STYLE 4, 120
    CALL TP_GREEN, s_tug
    jsl trick_seen
@x:
    rts

; the hat ---------------------------------------------------------------------
hat_tab: .addr h_none, h_land, h_on, h_fly
h_none:
h_on:
    rts
h_land:
    A16
    lda haty
    clc
    adc #$0500
    sta haty
    bmi @x
    stz haty
    A8
    lda #2
    sta hat
    lda #1                      ; it puts his brow in the shade
    sta sh_m
    stz sh_i
    SFX SFX_THUNK
    ldx #$F900
    stx m_sqv
    SAY BB_NOPE, 60
    FACE EY_HALF, EY_HALF, MO_SMIRK, 2, 60
@x:
    A8
    rts
h_fly:
    A16
    lda hatvy
    clc
    adc #$0040
    sta hatvy
    clc
    adc haty
    sta haty
    lda hatx
    clc
    adc hatvx
    sta hatx
    A8
    inc hits+1
    lda haty+1                  ; until it's under the grass
    bmi @x
    cmp #(226/2)
    bcc @x
    stz hat
    stz hits+1
@x:
    rts
hat_off:
    .a8
    jsr hat_toss
    lda #1
    sta didhat
    lda #50
    sta laugh
    FACE EY_WIDE, EY_WIDE, MO_SCREAM, 1, 40
    SAY BB_DUDE, 60
    inc streak
    STYLE 4, 120
    CALL TP_GREEN, s_hat_
    rts
hat_toss:
    .a8
    lda #3
    sta hat
    lda #2                      ; and out of it again
    sta sh_m
    stz sh_i
    stz hits+1
    lda #4
    sta frz
    SFX SFX_WHOOSH
    SFX SFX_POP
    A16
    lda s_hat
    xba
    sta hatx
    lda s_hat+2
    sec
    sbc #40
    xba
    cmp #$8000
    ror a                       ; (from here haty is its top edge, 9.7)
    sta haty
    lda #$FE80
    sta hatvy
    lda #$FE00
    sta hatvx
    lda cx
    cmp #HEAD_X*256
    bcs @l
    lda #$0200
    sta hatvx
@l:
    A8
    ldx #$0A00
    stx m_sqv
    rts

; the hat's shade on his brow, painted like everything else on him: four tiles a frame.
; While it's there those pixels don't take cream (it would wipe the shade away); when the
; hat goes they get back the light their own state has, and the zone's fill is run again
shade_tick:
    .a8
    lda sh_m
    beq @no
    lda busy
    beq @on
@no:
    rts
@on:
    inc busy
    lda #4
    sta f_n
@t:
    A16
    lda sh_i
    asl a
    sta tmp0
    asl a
    asl a
    adc tmp0
    sta tmp6                    ; its entry: a tile, eight rows
    tax
    lda f:sun_shade,x
    pha
    asl a
    asl a
    asl a
    sta tmp1                    ; in the mask
    asl a
    asl a
    sta tmp5                    ; on the canvas
    A8
    lda #8
    sta f_n+1
@r:
    ldx tmp6
    lda f:sun_shade+2,x
    inx
    stx tmp6
    sta tmp4
    ldx tmp1
    lda sh_m
    cmp #1
    bne @off
    lda tmp4
    eor #$FF
    and f:$7F0000+W_MASK,x
    sta f:$7F0000+W_MASK,x
    inx
    stx tmp1
    ldx tmp5                    ; dry skin there goes to its darkest tone
    lda f:$7F0000+W_CAN+16,x
    ora f:$7F0000+W_CAN+17,x
    and tmp4
    sta tmp4
    ora f:$7F0000+W_CAN,x
    sta f:$7F0000+W_CAN,x
    lda tmp4
    ora f:$7F0000+W_CAN+1,x
    sta f:$7F0000+W_CAN+1,x
    bra @n
@off:
    lda tmp4
    ora f:$7F0000+W_MASK,x
    sta f:$7F0000+W_MASK,x
    inx
    stx tmp1
    ldx tmp5
    lda f:$7F0000+W_CAN+17,x    ; bare or burnt: as born
    and tmp4
    sta tmp2
    eor #$FF
    and f:$7F0000+W_CAN+16,x
    and tmp4
    sta tmp3                    ; rubbed in: with its gloss
    ora tmp2
    eor #$FF
    sta tmp4
.repeat 2, I
    lda f:sun_bg+32+I,x
    and tmp2
    sta tmp0
    lda f:sun_tone+I,x
    and tmp3
    ora tmp0
    sta tmp0
    lda f:$7F0000+W_CAN+I,x
    and tmp4
    ora tmp0
    sta f:$7F0000+W_CAN+I,x
.endrepeat
@n:
    inx
    inx
    stx tmp5
    dec f_n+1
    jne @r
    plx
    jsr mark_num
    inc sh_i
    lda sh_i
    cmp #SUN_NSHADE
    bcs @done
    dec f_n
    jne @t
    rts
@done:
    lda sh_m
    stz sh_m
    cmp #2
    bne @x
    stz z_stage                 ; whatever his brow has turned into meanwhile
    lda z_done
    beq @x
    lda #1
    sta f_wait
@x:
    rts

; every zone covered ---------------------------------------------------------------
c_happy:
    .a8
    lda stt
    cmp #1
    bne @t
    inc coat
    ldx #200                    ; the zones have paid already: this is for finishing, and
    lda coat                    ; each coat pays better than the last
    cmp #2
    bcc @cp
    ldx #350
    cmp #3
    bcc @cp
    ldx #450
@cp:
    A16
    txa
    clc
    adc btot
    sta btot
    A8
    lda #1
    sta f_wait+7
    SFX SFX_CHEER
    lda coat
    dec a
    cmp #5
    bcc @n
    lda #5
@n:
    asl a
    TAXB
    A16
    lda s_coats,x
    tax
    A8
    lda #TP_GREEN
    jsr callout
    lda #100
    sta calt
    sta laugh
    SAY BB_OK__THAT_WAS_NICE, 96
    lda eyesc
    bne @t
    STYLE 2, 150
@t:
    lda stt
    and #$07
    bne @s
    jsr sparkle_face
@s:
    lda stt
    cmp #60
    bne @e
    lda eyesc
    bne @e
    CALL TP_CYAN, s_noeyes
@e:
    lda hat                     ; no hat on a finished face
    cmp #2
    bne @bare
    jsr hat_toss
@bare:
    lda stt
    cmp #HAPPY_T
    bcs @off
    lda coat                    ; (seen it before: A gets on with it)
    cmp #2
    bcc @x
    jsr skip
    bcc @x
@off:
    lda #ST_FRESH
    jmp go_state
@x:
    rts

; SECOND COAT?!
c_fresh:
    .a8
    lda stt
    cmp #1
    jne @t
    stz r_i
    SFX SFX_SPLASH
    SAY BB_SECOND_COAT, 80
    lda coat
    cmp #2
    bcc @b
    SAY BB_WH_WHY, 80
@b:
    FACE EY_WIDE, EY_WIDE, MO_SCREAM, 1, 60
    ldx #$0C00
    stx m_sqv
    ldx #JOLT
    stx jig
    CALL TP_YELLOW, s_again
    ldx #$0000
    A16
@z:
    stz z_done,x
    stz z_cov,x
    stz z_wet,x
    stz z_dabs,x
    stz z_pct,x
    stz z_paid,x
    stz z_stage,x
    lda z_burn,x
    lsr a
    sta z_burn,x
    inx
    inx
    cpx #16
    bne @z
    stz nosep
    stz lipl
    stz lipr
    stz eyesc
    stz P_LOAD
    A8
    stz f_zone                  ; no fill may outlive its coat: painted after the wipe, it'd be
    ldx #$0000                  ; white that was never counted, and the zone could never be done
    stx f_wait
    stx f_wait+2
    stx f_wait+4
    stx f_wait+6
    jsr burn_colours
@t:
    lda stt
    cmp #20                     ; shaking it off
    bcs @u
    and #$03
    bne @u
    A16
    lda s_mou
    sta tmp0
    lda s_eyl+2
    sta tmp1
    A8
    jsr splash
@u:
    lda stt
    cmp #44
    bcc @x
    lda #ST_IDLE
    jmp go_state
@x:
    rts

; burnt: steam, regret
c_lobst:
    .a8
    lda stt
    cmp #1
    bne @t
    SFX SFX_SIZZLE
    SFX SFX_GROAN
    SAY BB_OW, 150
    FACE EY_WIDE, EY_WIDE, MO_SCREAM, 1, 160
    lda #20
    sta shake
    lda #150
    sta laugh
    ldx #$1000
    stx m_sqv
    CALL TP_YELLOW, s_lob
    lda #120                    ; (gone before the card drops: it only covers rows 1 to 25)
    sta calt
    ldx #$0000
@z:
    lda #$FF
    sta z_burn+1,x
    inx
    inx
    cpx #16
    bne @z
    jsr burn_colours
@t:
    lda stt
    and #$07
    bne @s
    jsr steam_ears
@s:
    lda stt
    cmp #40
    bne @w
    ldx #JOLT
    stx jig
@w:
    lda stt
    cmp #165
    bcs @out
    jsr skip
    bcc @x
@out:
    jsr call_clear              ; (skipped early: it'd stick out under the card)
    inc over
@x:
    rts

; the clock ran out: shade, shades
c_finish:
    .a8
    lda stt
    cmp #1
    bne @t
    SFX SFX_CHEER
    CALL TP_GREEN, s_shade
    lda #120
    sta calt
    lda #180
    sta laugh
    ldx #$8000
    stx shy
@t:
    A16
    lda shy
    bpl @down
    clc
    adc #$0300
    sta shy
    bmi @t2
    stz shy
    A8
    SFX SFX_THUNK
    ldx #$FA00
    stx m_sqv
    SAY BB_THANKS, 100
    A16
@t2:
@down:
    A8
    lda stt
    and #$0F
    bne @s
    jsr sparkle_face
@s:
    lda stt
    cmp #170
    bcs @out
    jsr skip
    bcc @x
@out:
    jsr call_clear              ; (skipped early: it'd stick out under the card)
    inc over
@x:
    rts

; nobody touched him for ten seconds
c_left:
    .a8
    A16
    lda stt
    cmp #30
    bcc @x
    lda #$6000
    sta m_ty
    lda stt
@x:
    A8
    lda stt
    cmp #1
    bne @s
    SAY BB_THANKS, 60
@s:
    lda stt
    cmp #90
    bcc @y
    jsr call_clear
    inc over
@y:
    rts

; ---- his tricks, on the clock ------------------------------------------------------------
EV_HAT = 100
EV_FLY = 101
; tonight's order and times, the same for everybody: two hands of cards, shuffled one by
; one (the towel is never in the first), no trick twice running, up to a second late
deal:
    .a8
    ldx #16
@c:
    lda dl_cards,x
    sta E_X,x                   ; (nothing's flying about yet)
    lda #0
    sta E_X+1,x
    dex
    dex
    bpl @c
    ldy #6
@s:                             ; the first four: each with one of those up to it
    tya
    lsr a
    inc a
    jsr ev_range
    asl a
    jsr @swap
    cpy #0
    bne @s
    ldy #16
@s2:                            ; the other five
    tya
    lsr a
    sec
    sbc #3
    jsr ev_range
    clc
    adc #4
    asl a
    jsr @swap
    cpy #8
    bne @s2
    bra @join
@swap:                          ; cards A and Y, then the next Y
    TAXB
    lda E_X,x
    pha
    lda E_X,y
    sta E_X,x
    pla
    sta E_X,y
    dey
    dey
    rts
@join:
    lda E_X+6
    cmp E_X+8
    bne @lay
    ldy E_X+10
    sty E_X+8
    sta E_X+10
@lay:
    ldx #$0000                  ; and onto the clock
@l:
    jsr ev_rand
    and #$3F
    A16
    and #$00FF
    clc
    adc f:dl_time,x
    sta crises,x
    lda f:dl_card,x
    tay
    bmi @fly
    lda E_X,y
    and #$00FF
    bra @w
@fly:
    lda #EV_FLY
@w:
    sta crises+2,x
    A8
    inx
    inx
    inx
    inx
    cpx #48
    bne @l
    ldy #$FFFF
    sty crises+48
    ldx #$0000
@clr:
    stz E_X,x
    inx
    cpx #18
    bne @clr
    rts
dl_cards: .word ST_SNEEZE, EV_HAT, ST_AWAY, ST_HAND
          .word ST_TOWEL, ST_SNEEZE, EV_HAT, ST_HAND, ST_AWAY
.macro AT sec, card
    .word (sec)*60, card
.endmacro
dl_time:
dl_card = dl_time+2
    AT 10, 0
    AT 14, $FFFF
    AT 17, 2
    AT 23, 4
    AT 29, 6
    AT 33, $FFFF
    AT 36, 8
    AT 42, 10
    AT 46, 12
    AT 49, $FFFF
    AT 51, 14
    AT 55, 16
schedule:
    .a8
    lda st
    cmp #ST_HAPPY
    jcs @x
    A16
    dec clk
    bne @run
    A8
    lda #ST_FINISH
    jmp go_state
@run:
    .a16
    ldx evi
    lda #TURN
    sec
    sbc clk
    cmp crises,x
    bcc @x16
    ldy crises+2,x
    cpy #EV_FLY
    beq @fly
    cpy #EV_HAT
    beq @hat
    lda st                      ; one thing at a time
    bne @x16
    A8
    tya
    jsr go_state
    lda st
    cmp #ST_SNEEZE
    bne @next
    SAY BB_AHH___AHH, 62
    bra @next
@fly:
    .a16
    A8
    ldx flyon
    bne @x
    lda #1
    sta flyon
    stz flyon+1
    ldx #$0100
    stx fly_x
    jsr ev_rand
    and #$3F
    clc
    adc #70
    sta fly_y+1
    bra @next
@hat:
    .a16
    lda st
    bne @x16
    lda #1
    sta hat
    lda #$A000
    sta haty
@next:
    A16
    lda evi
    clc
    adc #4
    sta evi
@x16:
    A8
@x:
    rts

; ---- a black fly wanders through -------------------------------------------------
fly:
    .a8
    lda flyon
    bne @on
    rts
@on:
    cmp #2
    beq @down
    lda elap
    and #$1F
    bne @q
    SFX SFX_TICK
@q:
    A16
    lda fly_x
    clc
    adc #$00E0
    sta fly_x
    cmp #$FE00
    bcs @gone
    A8
    lda elap
    asl a
    asl a
    asl a
    jsl sin8
    A16
    and #$00FF
    eor #$0080
    sec
    sbc #$0080
    asl a
    asl a
    clc
    adc fly_y
    sta fly_y
    A8
    rts
@down:
    A16
    lda fly_y
    clc
    adc #$0300
    sta fly_y
    cmp #$DC00
    bcs @gone
    A8
    rts
@gone:
    A8
    stz flyon
    rts

; ---- sun, burn, zones ----------------------------------------------------------------
sun:
    .a8
    lda st
    cmp #ST_FINISH
    beq @cloud
    A16
    lda b1p
    clc
    adc #92
    sta b1p
    lda b2p
    clc
    adc #61
    sta b2p
    A8
    lda b1p+1
    jsr @swing
    .a16
    sta b1x
    A8
    lda b2p+1
    jsr @swing
    .a16
    clc
    adc #20
    sta b2x
    A8
    ; the light flickers with the leaves
    lda elap
    jsl sin8
    A16
    and #$00FF
    eor #$0080
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a                       ; 0..3
    A8
    lsr a
    adc #3
    ora #$20                    ; red
    sta COLDATA
    dec a
    and #$1F
    ora #$40                    ; green, a bit less
    sta COLDATA
    lda #$82                    ; and hardly any blue: in the sun bare skin goes yellow, and
    sta COLDATA                 ; what's covered (blue in its shadows) goes white
    rts
@cloud:
    lda #$E0                    ; a cloud, finally
    sta COLDATA
    rts
@swing:                         ; A = angle -> A16 = 180 + 150 * sin
    jsl sin8
    A16
    and #$00FF
    eor #$0080
    sec
    sbc #$0080
    sta tmp0
    ASRN 2
    clc
    adc tmp0
    clc
    adc #180
    rts
.a8

; one zone a frame: coverage, done?, burn
z_x: .word 0, .loword(-34), 34, 0, .loword(-63), 63, 0, 0       ; from the head's centre
z_y: .word 85, 137, 137, 181, 111, 111, 202, 129                ; on screen at rest
z_par: .byte 3, 3, 3, 3, 1, 1, 2, 1                             ; dabs for a NICE RUB
zones:
    .a8
    lda st
    cmp #ST_HAPPY
    bcc @go
    rts
@go:
    lda zi
    inc a
    inc a
    and #$0F
    sta zi
    TAXB
    A16
    lda z_done,x
    jne @cool
    ; percent = cov / need
    lda sun_need,x
    lsr a
    lsr a
    lsr a
    lsr a
    A8
    pha
    A16
    lda z_cov,x
    cmp sun_need,x
    bcc @part
    A8
    pla
    lda onface                  ; a long job after a long job: the hand waits for it a frame
    beq @now
    lda zdue
    bne @now
    inc zdue
    lda zi
    dec a
    dec a
    and #$0F
    sta zi
    rts
@now:
    stz zdue
    jmp zone_done
@part:
    .a16
    lsr a
    lsr a
    lsr a
    lsr a
    A8
    sta WRMPYA
    lda #100
    sta WRMPYB
    nop
    nop
    nop
    ldy RDMPYL
    sty WRDIVL
    pla
    sta WRDIVB
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    lda RDDIVL
    cmp #99
    bcc @p1
    lda #99
@p1:
    sta z_pct,x
    jsr pay
    ; is it in a sunbeam? (a beam slants half a pixel a line)
    A16
    lda m_hy
    INT
    clc
    adc z_y,x
    lsr a
    sta tmp0
    lda m_hx
    INT
    clc
    adc z_x,x
    adc #HEAD_X
    adc tmp0
    sta tmp0                    ; where a beam through it would cross the top
    ldy #$0060                  ; shade: slow
    sec
    sbc b1x
    clc
    adc #21
    cmp #42
    bcc @lit
    lda tmp0
    sec
    sbc b2x
    clc
    adc #21
    cmp #42
    bcs @shade
@lit:
    ldy #$0240
@shade:
    sty tmp1
    lda elap                    ; the morning sun: half strength for fifteen seconds, three
    cmp #1800                   ; quarters for fifteen more; and a quarter over from noon
    bcs @noon
    cmp #900
    php
    lda tmp1
    lsr a
    plp
    bcc @am
    sta tmp1
    lsr a
    clc
    adc tmp1
@am:
    sta tmp1
    bra @sun
@noon:
    lda tmp1
    lsr a
    lsr a
    clc
    adc tmp1
    sta tmp1
@sun:
    ; behind the towel or under the hat: no sun at all
    lda st
    cmp #ST_TOWEL
    bne @nt
    txa
    beq @nt
    cmp #8
    bcc @spare
    cmp #14
    beq @spare
@nt:
    txa
    bne @nh
    lda hat
    cmp #2
    beq @spare
@nh:
    ; the covered part doesn't burn: rate * (100 - pct) / 100, near enough
    lda #112
    sec
    sbc z_pct,x
    and #$00FF
    sta tmp0
    lda tmp1
    lsr a
    lsr a
    lsr a
    jsr smul
    lsr a
    lsr a
    lsr a
    lsr a
    clc
    adc z_burn,x
    bcc @b
    lda #$FFFF
@b:
    sta z_burn,x
    cmp #RED*256
    bcc @spare
    lda #1
    sta z_red,x
@spare:
    A8
    bra @sum
@cool:
    .a16
    lda z_burn,x                ; covered: it calms down
    sec
    sbc #$0050
    bcs @cc
    lda #0
@cc:
    sta z_burn,x
    A8
@sum:
    ; all of them, for the meter (once a lap); the colours when there's a quiet frame
    lda zi
    beq @lap
    rts
@lap:
    A16
    stz tmp0
    stz tmp1
    ldx #$0000
@s:
    lda z_burn,x
    xba
    and #$00FF
    clc
    adc tmp0
    sta tmp0
    lda z_paid,x                ; (by what each is worth: a white face isn't half a job)
    clc
    adc tmp1
    sta tmp1
    inx
    inx
    cpx #16
    bne @s
    lda tmp1                    ; of 510: x 50 / 255
    asl a
    sta tmp1
    asl a
    asl a
    asl a
    sta tmp2
    asl a
    clc
    adc tmp2
    adc tmp1                    ; 32 + 16 + 2
    sta WRDIVL
    A8
    lda #255
    sta WRDIVB
    nop
    nop
    nop
    nop
    nop
    nop
    A16
    nop
    lda RDDIVL
    sta pcta
    lda tmp0
    lsr a
    lsr a
    lsr a
    sta burnt
    cmp #LOB
    bcs @lobster
    ; 0..LOB -> 0..20
    asl a
    asl a
    adc burnt
    asl a
    asl a
    adc burnt
    sta WRDIVL
    A8
    lda #LOB
    sta WRDIVB
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    lda RDDIVL
    sta meter
    inc bcd
    cmp #12                     ; the first time it gets serious, say what the red means
    bcc @x
    lda didcook
    ora calt
    ora demo_on
    bne @x
    lda st
    cmp #ST_HAPPY
    bcs @x
    lda #1
    sta didcook
    CALL TP_ORANGE, s_cook
@x:
    rts
@lobster:
    .a16
    lda #20
    sta meter
    A8
    lda #ST_LOBST
    jmp go_state

; X = zone * 2: what it's worth by its percent now, less what it has paid. Nothing is ever
; taken back
pay:
    .a8
    lda z_pct,x
    sta WRMPYA
    lda z_val,x
    sta WRMPYB
    nop
    nop
    nop
    ldy RDMPYL
    sty WRDIVL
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
    sec
    sbc z_paid,x
    beq @x
    bcc @x
    sta tmp7
    clc
    adc z_paid,x
    sta z_paid,x
    lda btot
    clc
    adc tmp7
    sta btot
    lda acc
    clc
    adc tmp7
    sta acc
@x:
    A8
    rts
z_val: .word 90, 85, 85, 65, 30, 30, 75, 50          ; 510 a face: forehead, cheeks, chin, ears, neck, nose

; X = zone * 2: covered
zone_done:
    .a8
    lda #1
    sta busy
    A16
    lda #1
    sta z_done,x
    lda #100
    sta z_pct,x
    inc n_zone
    A8
    jsr pay
    A16
    txa
    lsr a
    tay
    A8
    lda #1
    cpy #7
    beq @nose                   ; (nothing to blend in on the nose)
    sta f_wait,y
@nose:
    lda #1
    sta didrub+1
    phx
    phy
    SFX SFX_COIN
    ply
    plx
    ; sparkles, and he half likes it
    phx
    lda z_dabs,x
    beq @plain
    cmp z_par,y
    beq @nice
    bcs @plain
@nice:
    STYLE 1, 30
    CALL TP_CYAN, s_nice
    bra @called
@plain:
    A16
    lda 1,s
    tax
    lda zn_tab,x
    tax
    A8
    lda #TP_WHITE
    jsr callout
@called:
    A16
    lda 1,s
    tax
    lda z_x,x
    clc
    adc #HEAD_X
    sta tmp0
    lda m_hx
    INT
    clc
    adc tmp0
    sta tmp0
    lda m_hy
    INT
    clc
    adc z_y,x
    sta tmp1
    A8
    jsr sparkles
    plx
    lda bubt
    bne @all
    FACE EY_HAPPY, EY_HAPPY, MO_SMILE, 0, 34
    cpx #8                      ; ears and neck: ticklish
    bcc @all
    cpx #14
    beq @all
    SAY BB_HEE_HEE, 50
    lda #MO_LAUGH
    sta xM
    ldx #SHIVER
    stx jig
@all:
    ; the whole face?
    ldx #$0000
@d:
    lda z_done,x
    beq @x
    inx
    inx
    cpx #16
    bne @d
    lda #ST_HAPPY
    jsr go_state
    lda #100
    sta pcta
@x:
    rts

; the burn's colours: the nose by its own heat, burnt skin by the average, and
; eyelids like the skin round them
burn_colours:
    .a8
    A16
    lda z_burn+14
    ldx #$0000
    ldy #(128+80+2)*2
    jsr burn4
    lda burnt
    xba
    ldx #4*32
    ldy #(32+12)*2
    jsr burn4
    lda burnt
    xba
    ldx #8*32
    ldy #(64+12)*2
    jsr burn4
    A8
    stz tmp0                    ; lids: how much of the skin round his eyes is covered?
    ldy #(LID_N*4 - 4)
@eye:
    ldx lid_at,y
    lda f:$7F0000+W_CAN+1,x
    eor #$FF
    and f:$7F0000+W_CAN,x
    and lid_at+2,y
    beq @no
    inc tmp0
@no:
    dey
    dey
    dey
    dey
    bpl @eye
    A16
    ldy #(32+9)*2               ; none: base and rose, bare..
    lda z_stage
    and #$00FF
    cmp #3
    bcc @cool
    ldy #(32+13)*2              ; ..or burnt..
@cool:
    ldx #(32+5)*2               ; ..all: covered. Some: half way, which goes with both
    lda tmp0
    and #$00FF
    bne @some
    tyx
@some:
    cmp #LID_N
    bne @mix
    txy
@mix:
.repeat 2, I
    lda pal_buf+I*2,x
    eor pal_buf+I*2,y
    and #$7BDE
    lsr a
    sta tmp0
    lda pal_buf+I*2,x
    and pal_buf+I*2,y
    clc
    adc tmp0
    sta pal_buf+(128+64+9+I)*2
.endrepeat
    A8
    lda #1
    sta pal_dirty
    rts
; A = heat in the high byte, X = ramp, Y = where in pal_buf: four colours
burn4:
    .a16
    stx tmp0
    xba
    lsr a
    lsr a
    lsr a
    and #$001E
    clc
    adc tmp0
    tax
.repeat 4, I
    lda f:sun_burn+I*32,x
    sta pal_buf+I*2,y
.endrepeat
    rts
.a8

idle_check:
    .a8
    lda st
    cmp #ST_HAPPY
    bcs @reset
    A16
    lda pad
    cmp lastpad
    sta lastpad
    bne @r16
    and #(PAD_A|PAD_B|PAD_LEFT|PAD_RIGHT|PAD_UP|PAD_DOWN)
    bne @r16
    inc idle
    lda idle
    cmp #600
    A8
    bcc @x
    lda #4
    sta ev_fail
    lda #ST_LEFT
    jmp go_state
@r16:
    A8
@reset:
    ldx #$0000
    stx idle
@x:
    rts

; ---- mess: drops, splats, sparkles, steam --------------------------------------------
; tmp0/1 = screen px (words, kept): five drops fly off
splash:
    .a8
    lda #4
    sta f_n+1
@d:
    jsr ev_alloc
    bcs @x
    lda f_n+1
    and #1
    inc a
    sta E_TYPE,x
    A16
    lda tmp0
    xba
    sta E_X,x
    lda tmp1
    xba
    sta E_Y,x
    lda #26
    sta E_T,x
    A8
    jsr ev_rand
    A16
    and #$00FF
    sec
    sbc #128
    asl a
    asl a
    sta E_VX,x
    A8
    jsr ev_rand
    A16
    and #$00FF
    asl a
    eor #$FFFF
    sec
    sbc #$0100
    sta E_VY,x
    A8
    dec f_n+1
    bne @d
@x:
    rts

; A = FX_SPLAT or FX_RIDE at tmp0/1
splat_at:
    .a8
    pha
    ldx #$0000                  ; the one before it is on its way out
@o:
    lda E_TYPE,x
    cmp #FX_SPLAT
    bcc @on
    lda E_T,x
    cmp #12
    bcc @on
    lda st                      ; (at once if he has his towel: there's a lot on a line)
    cmp #ST_TOWEL
    beq @gone
    lda #12
    bra @t
@gone:
    lda #1
@t:
    sta E_T,x
@on:
    inx
    inx
    cpx #(NUM_ENT*2)
    bne @o
    jsr ev_alloc
    pla
    bcs @x
    sta E_TYPE,x
    A16
    lda tmp0
    xba
    sta E_X,x
    lda tmp1
    xba
    sta E_Y,x
    lda E_TYPE,x
    and #$00FF
    cmp #FX_RIDE
    bne @s
    lda E_X,x                   ; relative to his head from here
    sec
    sbc m_hx
    sta E_X,x
    lda E_Y,x
    sec
    sbc m_hy
    sta E_Y,x
@s:
    stz E_VX,x
    stz E_VY,x
    lda #46
    sta E_T,x
    A8
@x:
    rts

; five sparkles round tmp0/1
sparkles:
    .a8
    lda #5
    sta f_n+1
@d:
    jsr ev_alloc
    bcs @x
    lda #FX_SPARK
    sta E_TYPE,x
    jsr ev_rand
    A16
    and #$003F
    sec
    sbc #32
    clc
    adc tmp0
    xba
    sta E_X,x
    A8
    jsr ev_rand
    A16
    and #$001F
    sec
    sbc #16
    clc
    adc tmp1
    xba
    sta E_Y,x
    stz E_VX,x
    lda #$FFA0
    sta E_VY,x
    lda f_n+1
    and #$00FF
    asl a
    asl a
    clc
    adc #14
    sta E_T,x
    A8
    dec f_n+1
    bne @d
@x:
    rts
sparkle_face:
    A16
    lda s_nose
    sta tmp0
    lda s_nose+2
    sta tmp1
    A8
    jsr ev_rand
    A16
    and #$007F
    sec
    sbc #64
    clc
    adc tmp0
    sta tmp0
    A8
    jsr ev_rand
    A16
    and #$007F
    sec
    sbc #64
    clc
    adc tmp1
    sta tmp1
    A8
    jsr sparkles
    rts

steam_ears:
    .a8
    ldy #$0000
@s:
    phy
    jsr ev_alloc
    ply
    bcs @x
    lda #FX_STEAM
    sta E_TYPE,x
    A16
    lda st_vx,y
    sta E_VX,x
    lda m_hx
    INT
    clc
    adc st_x,y
    xba
    sta E_X,x
    lda m_hy
    INT
    clc
    adc #92
    xba
    sta E_Y,x
    lda #$FF00
    sta E_VY,x
    lda #34
    sta E_T,x
    A8
    iny
    iny
    cpy #4
    bne @s
@x:
    rts
st_x:  .word HEAD_X-74, HEAD_X+74
st_vx: .word $FF00, $0100

mess:
    .a8
    ldx #$0000
@e:
    lda E_TYPE,x
    beq @next
    A16
    dec E_T,x
    beq @dead
    lda E_X,x
    clc
    adc E_VX,x
    sta E_X,x
    lda E_Y,x
    clc
    adc E_VY,x
    sta E_Y,x
    lda E_TYPE,x
    and #$00FF
    cmp #FX_SPARK
    bcc @drop
    cmp #FX_SPLAT
    bcc @n16
    lda E_VY,x                  ; a splat slides, faster and faster
    clc
    adc #6
    sta E_VY,x
    bra @n16
@drop:
    lda E_VY,x
    clc
    adc #$0038
    sta E_VY,x
    lda E_Y,x
    cmp #$E000
    bcc @n16
@dead:
    stz E_TYPE,x
@n16:
    A8
@next:
    inx
    inx
    cpx #(NUM_ENT*2)
    bne @e
    rts

; ---- the face he makes -------------------------------------------------------------------
express:
    .a8
    ; defaults
    lda #EY_OPEN
    sta w_slot
    sta w_slot+2
    lda #MO_WORRY
    sta w_slot+4
    lda #1
    sta brw
    stz w_slot+1
    stz w_slot+3
    stz w_slot+5
    stz w_slot+7
    stz w_slot+9
    stz w_slot+11
    lda pcta
    cmp #60
    bcc @grumpy
    lda #MO_SMILE
    sta w_slot+4
    stz brw
@grumpy:
    lda onfsh                   ; being rubbed: patience
    beq @nor
    lda #EY_LOW
    sta w_slot
    sta w_slot+2
    lda #MO_FLAT
    sta w_slot+4
@nor:
    ; blink
    dec blink
    lda blink
    cmp #7
    bcs @nob
    lda #EY_CLOSED
    sta w_slot
    sta w_slot+2
    lda blink
    bne @nob
    jsl rand
    and #$7F
    ora #$40
    sta blink
@nob:
    lda st
    cmp #ST_SNEEZE
    bne @s1
    lda #EY_SQUINT
    sta w_slot
    sta w_slot+2
    lda #MO_AHH
    sta w_slot+4
    bra @said
@s1:
    cmp #ST_AWAY
    bne @s2
    lda #EY_CLOSED
    sta w_slot
    sta w_slot+2
    stz brw
    bra @said
@s2:
    cmp #ST_HAND
    bne @s3
    lda #EY_SQUINT
    sta w_slot
    sta w_slot+2
    lda #MO_FLAT
    sta w_slot+4
    lda #2
    sta brw
    bra @said
@s3:
    cmp #ST_TOWEL
    bne @s4
    lda #2
    sta brw
    bra @said
@s4:
    cmp #ST_HAPPY
    bne @s5
    jmp @joy
@s5:
    cmp #ST_LEFT
    bne @s6
    lda #EY_HAPPY
    sta w_slot
    sta w_slot+2
    lda #MO_SMIRK
    sta w_slot+4
    bra @said
@s6:
    cmp #ST_FINISH
    bne @said
    jmp @joy
@said:
    ; something in the air: brace
    ldx #$0000
@k:
    lda k_t,x
    beq @kn
    cmp #9
    bcs @kn
    lda st
    cmp #ST_AWAY
    beq @kn
    lda #EY_SHUT
    sta w_slot
    sta w_slot+2
    lda #MO_GRIT
    sta w_slot+4
    lda #2
    sta brw
    bra @kx
@kn:
    inx
    inx
    cpx #12
    bne @k
    ; talking
    lda bubt
    beq @kx
    lda st
    cmp #ST_SNEEZE
    beq @kx
    lda bubt
    and #$08
    beq @kx
    lda #MO_TALK
    sta w_slot+4
@kx:
    lda xT
    beq @nx
    lda xL
    sta w_slot
    lda xR
    sta w_slot+2
    lda xM
    sta w_slot+4
    lda xB
    sta brw
    bra @nx
@joy:
    lda #EY_HAPPY
    sta w_slot
    sta w_slot+2
    lda #MO_LAUGH
    sta w_slot+4
    stz brw
@nx:
    lda eyecr
    beq @ne
    lda eyewh
    asl a
    TAXB
    lda #EY_CREAM
    sta w_slot,x
@ne:
    lda moucr
    beq @nm
    ldx #MO_CREAM
    cmp #44
    bcs @mc
    ldx #MO_BLEH
@mc:
    txa
    sta w_slot+4
@nm:
    ; his nose
    lda nosep
    sta w_slot+10
    lda st
    cmp #ST_SNEEZE
    bne @nn
    lda nosep
    bne @nn
    lda #3
    sta w_slot+10
@nn:
    ; his hand: a palm or a thumb
    stz w_slot+6
    lda st
    cmp #ST_HAPPY
    bne @nt
    lda #1
    sta w_slot+6
@nt:
    ; your hand: pressed flat it spreads; dragged, the palm leads and the fingers trail;
    ; pushed up, it goes fingertips first. While there's cream under it, it works: two
    ; pictures a direction, the cream coming up between the fingers in the second
    lda spread
    beq @dry
    dec spread
@dry:
    lda posep+1
    beq @pp
    dec posep+1
    bra @pd
@pp:
    ldx #HD_LIFT
    lda rubsh
    beq @ps
    lda onface
    beq @ps
    A16
    lda cvx
    bpl @hx
    eor #$FFFF
    inc a
@hx:
    sta tmp0
    lda cvy
    bpl @hy
    eor #$FFFF
    inc a
@hy:
    ldx #HD_PRESS
    cmp #$0110
    bcs @go
    ldy tmp0
    cpy #$0110
    bcc @dir
@go:
    cmp tmp0
    bcs @vert
    ldx #HD_RIGHT
    lda cvx
    bpl @dir
    ldx #HD_LEFT
    bra @dir
@vert:
    ldx #HD_DOWN
    lda cvy
    bpl @dir
    ldx #HD_UP
@dir:
    A8
    cpx #HD_PRESS               ; (pressing: down first, then it spreads)
    bne @work
    lda posep
    beq @ps
    lda spread
    ora boopt
    bne @wide
    bra @ps
@work:
    lda spread
    beq @ps
    lda elap
    and #$08
    beq @ps
@wide:
    inx
@ps:
    txa
    cmp posep
    beq @pd
    sta posep
    lda #5
    sta posep+1
@pd:
    lda posep
    sta w_slot+12
    ; it reaches in from the lower left, with an arm in place of the bottle being
    ; squeezed, and draws back when you let go
    lda st
    cmp #ST_HAPPY
    bcs @hout
    lda rubsh
    beq @hout
    cmp #4
    bcs @hin
    cmp handt
    bcs @hdone
    sta handt
    bra @hdone
@hin:
    lda handt
    cmp #3
    bcs @hdone
    inc handt
    bra @hdone
@hout:
    lda handt
    beq @hdone
    dec handt
@hdone:
    lda handt
    beq @hslot
    lda #1
@hslot:
    sta w_slot+14
    jsr squash
    ; nothing on a face jumps from open to shut: two frames half way
    ldx #$0002
@tw:
    lda s_slot,x
    bmi @t2                     ; (nothing there yet)
    TAYB
    lda ey_cls,y
    beq @t1
    sta tmp0
    lda w_slot,x
    TAYB
    lda ey_cls,y
    beq @t1
    cmp tmp0
    beq @t1
    lda #EY_HALF
    sta w_slot,x
    lda #2
    sta twe,x
    bra @t2
@t1:
    lda twe,x
    beq @t2
    dec twe,x
    beq @t2
    lda s_slot,x
    sta w_slot,x
@t2:
    dex
    dex
    bpl @tw
    lda s_slot+4
    bmi @m2
    TAYB
    lda mo_cls,y
    beq @m1
    sta tmp0
    lda w_slot+4
    TAYB
    lda mo_cls,y
    beq @m1
    cmp tmp0
    beq @m1
    lda #MO_TALK
    sta w_slot+4
    lda #2
    sta twm
    bra @m2
@m1:
    lda twm
    beq @m2
    dec twm
    beq @m2
    lda s_slot+4
    sta w_slot+4
@m2:
    ; whoever is in the chair: a sip now and then
    ldx #0
    lda elap+1
    and #3
    cmp #1
    bne @fr
    lda elap
    cmp #56
    bcs @fr
    ldx #3
@fr:
    stx w_slot+8
    lda laugh
    beq @x
    lsr a
    lsr a
    lsr a
    and #1
    inc a
    sta w_slot+8
@x:
    rts

; a hand shoving his cheek along: the eye above squeezes up and his lips heap up
; that way (unless he's busy making a better face)
squash:
    .a8
    lda onface
    bne @on
    stz sqh
@x:
    rts
@on:
    A16
    lda m_pu                    ; a shove: it lasts eight frames at least
    bmi @l
    cmp #$0140
    A8
    bcc @old
    stz sqd
    bra @new
@l:
    .a16
    cmp #$FEC0
    A8
    bcs @old
    lda #1
    sta sqd
@new:
    lda #8
    sta sqh
@old:
    lda sqh
    beq @cheek
    dec sqh
@cheek:
    lda xT
    ora moucr
    ora eyecr
    ora hat
    jne @x
    lda st
    cmp #ST_HAPPY
    jcs @x
    cmp #ST_TOWEL
    jeq @x
    lda cy+1                    ; level with his cheeks
    cmp s_nose+2
    jcc @x
    sbc s_mou+2
    bcc @in
    cmp #14
    jcs @x
@in:
    ldx #$0000                  ; which side the hand is on
    lda cx+1
    cmp s_nose
    bcc @eye
    inx
    inx
@eye:
    lda w_slot,x
    cmp #EY_LOW
    bne @mou
    lda #EY_SQUINT
    sta w_slot,x
@mou:
    lda w_slot+4
    cmp #MO_FLAT
    bne @q
    lda sqh
    beq @q
    lda #MO_SQUASH
    sta w_slot+4
@q:
    rts

; ---- sprites, front to back -----------------------------------------------------------------
.macro DM list
    ldy #.loword(list)
    jsr dms
.endmacro
.macro DMB list                 ; a big one
    ldy #.loword(list)
    jsr dm
.endmacro
; DMT table: the list for frame A (word)
.macro DMT table
    ldx #.loword(table)
    jsr dmt
.endmacro
; your hand at spr_x/y, and the arm behind it down to the bottom of the picture
your_hand:
    .a16
    lda s_slot+14               ; no arm yet, no hand
    cmp #1
    bne @x
    lda handt                   ; it comes and goes along the line of the arm
    and #$0003
    asl a
    tax
    lda spr_x
    sec
    sbc hand_in,x
    sta spr_x
    lda hand_in,x
    asl a
    adc spr_y
    sta spr_y
    lda s_slot+12
    DMT mt_hand
    stz towi
@seg:
    ldx towi                    ; two pieces of sleeve, in no order you'd notice
    lda yarm_seq,x
    and #$00FF
    DMT mt_yarm
    inc towi
    lda spr_x
    sec
    sbc #8
    sta spr_x
    lda spr_y
    clc
    adc #16
    sta spr_y
    cmp #(224 - 21)
    bcc @seg
@x:
    rts
yarm_seq: .byte 0, 1, 2, 3, 4, 5, 4, 4, 5, 4, 5, 5, 4, 5, 4, 4
; the rest of his arm, down to the bottom of the screen: it leans out, and gets thicker
forearm:
    .a16
    stz towi
    lda spr_x
    sec
    sbc #10
    sta spr_x
    lda spr_y
    clc
    adc #24
@a:
    sta spr_y
    cmp #224
    jcs @out
    ldx towi
    ldy mt_fore,x
    lda spr_x                   ; clear of both sides, and room for three: straight in
    cmp #24
    bcc @slow
    cmp #232
    bcs @slow
    ldx oamp
    cpx #(512 - 3*4 + 1)
    bcs @slow
    lda spr_y
    cmp #216                    ; (the last one's lower half is off the bottom)
    bcs @slow
    xba
    ora spr_x
    sta tmp1
.repeat 3, I
    lda a:I*10,y
    clc
    adc tmp1
    sta oam_buf+I*4,x
    lda a:I*10+2,y
    sta oam_buf+I*4+2,x
    lda a:I*10+4,y
    sta oamh+I*4,x
.endrepeat
    txa
    clc
    adc #(3*4)
    sta oamp
    bra @next
@slow:
    jsr dms
@next:
    inc towi
    inc towi
    lda spr_y
    clc
    adc #16
    jmp @a
@out:
    rts
dmt:
    .a16
    asl a
    bmi @x                      ; (nothing uploaded yet)
    stx tmp0
    clc
    adc tmp0
    tax
    ldy a:0,x
    jmp dms
@x:
    rts
draw:
    .a8
    ldx #$0000
    stx oamp
    A16
    ; where everything on his face is
    lda m_tu
    INT
    sta tmp5                    ; (feat keeps tmp5)
    sec
    sbc #26
    ldx #(CHIN_SRC - 110)
    jsr feat
    lda spr_x
    sta s_eyl
    lda spr_y
    sta s_eyl+2
    lda tmp5
    clc
    adc #26
    ldx #(CHIN_SRC - 110)
    jsr feat
    lda spr_x
    sta s_eyr
    lda spr_y
    sta s_eyr+2
    lda tmp5
    cmp #$8000
    ror a
    clc
    adc tmp5                    ; the nose sticks out: it turns further
    ldx #(CHIN_SRC - 133)
    jsr feat
    lda spr_x
    sta s_nose
    lda spr_y
    sta s_nose+2
    lda tmp5
    ldx #(CHIN_SRC - 164)
    jsr feat
    lda spr_x
    sta s_mou
    lda spr_y
    sta s_mou+2

    ; --- the hat in flight: over everything, and first in the list, so that on a
    ; line with too many sprites it is the hat that goes short
    lda hat
    cmp #3
    bne @flown
    lda hatx
    xba
    and #$00FF
    sta spr_x
    lda haty
    ASRN 7
    clc
    adc #40
    sta spr_y
    lda hits+1
    and #$0008
    beq @f0
    ldy #.loword(m_hatv)
    jsr dmh
    ldy #.loword(m_hatvr)
    jsr dmh
    bra @flown
@f0:
    ldy #.loword(m_hat)
    jsr dmh
    ldy #.loword(m_hatr)
    jsr dmh
@flown:
    ; --- the arrow over the bit he's missed: it nods
    lda hintz
    beq @noarr
    lda elap
    lsr a
    lsr a
    lsr a
    and #$0007
    tay
    lda glow_seq,y
    and #$00FF
    sta tmp0
    lda m_hx
    INT
    clc
    adc hintx
    adc #HEAD_X
    sta spr_x
    lda m_hy
    INT
    clc
    adc hinty
    sec
    sbc #6
    clc
    adc tmp0
    sta spr_y
    ldy #.loword(m_arrow)
    jsr dms
@noarr:
    ; --- points on their way up: over everything on him
    ldx #$0000
@pop:
    lda po_t,x
    beq @pn
    cmp #10
    bcs @ps
    lsr a
    bcs @pn                     ; (it blinks out)
@ps:
    phx
    jsr draw_pop
    plx
@pn:
    inx
    inx
    cpx #(NUM_POP*2)
    bne @pop
    ; --- drops, sparkles, steam: small, quick, and the first to go when a line is full
    ldx #$0000
    stx splats
@e1:
    lda E_TYPE,x
    and #$00FF
    beq @en1
    cmp #FX_SPARK
    bcc @drop
    cmp #FX_SPLAT
    bcs @e2
    phx
    jsr draw_fx
    plx
@en1:
    inx
    inx
    cpx #(NUM_ENT*2)
    bne @e1
    bra @e3
@drop:                          ; a drop is one small sprite: no list to walk
    sta tmp1
    lda st                      ; hat on and a hand or his towel up: half the drops, or
    and #$00FF                  ; the list runs out before it gets to the last in it
    cmp #ST_HAND
    bcc @every
    lda hat
    and #$00FF
    beq @every
    txa
    and #$0002
    bne @en1
@every:
    lda tmp1
    dec a
    beq @dr1
    lda a:m_drop2+2
    bra @dr
@dr1:
    lda a:m_drop+2
@dr:
    sta tmp1
    lda E_X,x
    xba
    and #$00FF
    sec
    sbc #4
    bcc @en1
    sta tmp0
    lda E_Y,x
    and #$FF00
    sec
    sbc #$0400
    bcc @en1
    ora tmp0
    ldy oamp
    sta oam_buf,y
    lda tmp1
    sta oam_buf+2,y
    lda #0
    sta oamh,y
    tya
    clc
    adc #4
    sta oamp
    bra @en1
@e2:
    inc splats                  ; (a splat: further down)
    bra @en1
@e3:
    ; --- the bubble, up on the left where there's sky
    lda bubt
    and #$00FF
    beq @nobub
    lda s_bub
    and #$00FF
    cmp #$00FF
    beq @nobub
    tay
    lda w_bub
    and #$00FF
    sty tmp0
    cmp tmp0
    bne @nobub
    lda m_hx
    INT
    ASRN 1
    clc
    adc #(HEAD_X - 57)
    sta spr_x
    lda m_hy
    INT
    ASRN 1
    clc
    adc #75                     ; (clear of the message line when that's up here)
    sta spr_y
    lda s_bub
    and #$00FF
    asl a
    tax
    ldy mt_bub,x
    jsr dm
@nobub:
    ; --- sunglasses
    lda st
    cmp #ST_FINISH
    bne @nosh
    lda s_eyl
    clc
    adc s_eyr
    lsr a
    sta spr_x
    lda shy
    INT
    clc
    adc s_eyl+2
    sta spr_y
    DMB m_shades
    DMB m_shadesr
@nosh:
    ; --- your hand, or the crosshair (and the hand on its way out behind it)
    lda cx
    xba
    and #$00FF
    sta spr_x
    lda cy
    xba
    and #$00FF
    sta spr_y
    lda st
    cmp #ST_HAPPY
    bcs @bye
    lda rubsh
    beq @cross
    lda onface                  ; a little circular motion
    and #$00FF
    beq @h
    lda elap
    lsr a
    and #$0003
    asl a
    tax
    lda spr_x
    clc
    adc wig,x
    sta spr_x
@h:
    jsr your_hand
    bra @noaim
@cross:
    lda sqz
    and #$00FF
    beq @c0
    DM m_cross2
    bra @bye
@c0:
    DM m_cross
@bye:
    lda handt
    beq @noaim
    jsr your_hand
@noaim:
    ; --- a black fly, in front of his face
    lda flyon
    and #$00FF
    beq @nofly
    lda fly_x
    xba
    and #$00FF
    sta spr_x
    lda fly_y
    xba
    and #$00FF
    sta spr_y
    lda flyon
    cmp #2
    bne @alive
    DM m_blob1
    bra @nofly
@alive:
    lda elap
    and #2
    beq @w2
    DM m_fly1
    bra @nofly
@w2:
    DM m_fly2
@nofly:
    ; --- blobs in the air
    ldx #$0000
@k:
    phx
    lda k_t,x
    and #$00FF
    beq @kn
    pha
    lda k_bx,x
    xba
    and #$00FF
    sta spr_x
    lda k_by,x
    xba
    and #$00FF
    sta spr_y
    lda k_sz,x
    tay
    pla
    cpy #0
    bne @ks
    cmp #5
    bcc @ks
    DM m_blob1
    bra @kn
@ks:
    DM m_blob2
@kn:
    plx
    inx
    inx
    cpx #12
    bne @k
    ; --- the bottle: it follows your aim a little
    lda cx
    xba
    and #$00FF
    sec
    sbc #128
    ASRN 3
    clc
    adc #208
    sta spr_x
    sta bx
    lda cy
    xba
    and #$00FF
    sec
    sbc #110
    ASRN 3
    clc
    adc #142
    sta by
    lda bdrop
    xba
    and #$00FF
    clc
    adc by
    cmp #230                    ; all the way down
    bcs @nobot
    sta spr_y
    lda sqz
    and #$00FF
    beq @b0
    lda ammo                    ; empties: it jerks about
    cmp #4
    bcs @b1
    lda elap
    and #3
    clc
    adc spr_x
    sta spr_x
@b1:
    lda s_slot+14               ; (while its picture is on the way: the other one)
    bne @b0
    ldy #.loword(m_swap0)
    bra @bot
@b0:
    ldy #.loword(m_bottle0)
@bot:
    lda spr_x
    cmp #220
    bcs @boe
    lda bdrop
    bne @boe
    jsr dmq
    bra @nobot
@boe:
    jsr dm
@nobot:
    ; --- splats
    lda splats
    beq @nosp
    ldx #$0000
@e:
    lda E_TYPE,x
    and #$00FF
    cmp #FX_SPLAT
    bcc @en
    phx
    jsr draw_fx
    plx
@en:
    inx
    inx
    cpx #(NUM_ENT*2)
    bne @e
@nosp:
    ; --- his hand
    lda st
    cmp #ST_HAND
    bne @nohand
    lda hdx
    xba
    and #$00FF
    sta spr_x
    sta s_hand
    lda hdy
    xba
    and #$00FF
    sta spr_y
    sta s_hand+2
    lda s_slot+6
    bne @nohand
    DM m_chand0
    jsr forearm
@nohand:
    lda st
    cmp #ST_HAPPY
    bne @nothumb
    lda s_slot+6
    beq @nothumb
    lda #HAPPY_T                ; up, and down again before he goes
    sec
    sbc stt
    cmp #14
    bcc @th
    lda stt
    cmp #14
    bcc @th
    lda #14
@th:
    asl a
    asl a
    asl a
    eor #$FFFF
    sec
    adc #282
    sta spr_y
    lda #84
    sta spr_x
    DM m_chandup
@nothumb:
    ; --- the hat
    lda hat
    jeq @nohat
    cmp #3
    jeq @nohat
    lda #0
    ldx #(CHIN_SRC - HAT_Y)
    jsr feat
    lda spr_x
    sta s_hat
    lda spr_y
    sta s_hat+2
    lda haty
    INT
    clc
    adc spr_y
    sta spr_y
    ldy #.loword(m_hat)
    jsr dmh
    ldy #.loword(m_hatr)
    jsr dmh
@nohat:
    ; --- the towel, and his fingers over it
    lda st
    cmp #ST_TOWEL
    jne @notow
    lda #0
    ldx #(CHIN_SRC - 129)
    jsr feat
    lda twy
    xba
    and #$00FF
    clc
    adc spr_y
    sta spr_y
    sta s_tow+2
    lda spr_x
    sta s_tow
    sec
    sbc #40
    sta spr_x
    DM m_grip
    lda s_tow
    clc
    adc #16
    sta spr_x
    DM m_grip
    ; seven strips of it: a hem that swags from fist to fist (it's all in the drawing), two
    ; lengths of folds, and the fringe, which breathes (more on its way up or down)
    ldy #0
    lda elap
    and #$0010
    beq @calm
    iny
    lda twy
    cmp #$0300
    bcc @calm
    iny
@calm:
    sty tmp5
    lda s_tow+2
    clc
    adc #48
    sec
    sbc tmp5
    sta tmp1                    ; the fringe
    ldx oamp
    cpx #(512 - 28*4)
    jcs @notow
    ldy #12
@strip:
    lda to_x,y
    clc
    adc s_tow
    cmp #241
    jcs @off
    sta tmp0
    lda s_tow+2                 ; the hem
    cmp #224
    jcs @off                    ; (all of it's below the picture)
    xba
    ora tmp0
    sta oam_buf,x
    lda to_hem,y
    sta oam_buf+2,x
    lda #2
    sta oamh,x
    inx
    inx
    inx
    inx
    lda tmp1
    cmp #224
    bcs @b2
    xba
    ora tmp0
    sta oam_buf,x
    lda to_fri,y
    sta oam_buf+2,x
    lda #2
    sta oamh,x
    inx
    inx
    inx
    inx
@b2:
    lda tmp1                    ; and what's between them
    sec
    sbc #16
    cmp #224
    bcs @body1
    xba
    ora tmp0
    sta oam_buf,x
    lda to_body,y
    sta oam_buf+2,x
    lda #2
    sta oamh,x
    inx
    inx
    inx
    inx
@body1:
    lda tmp1
    sec
    sbc #32
    cmp #224
    bcs @off
    xba
    ora tmp0
    sta oam_buf,x
    lda to_body,y
    sta oam_buf+2,x
    lda #2
    sta oamh,x
    inx
    inx
    inx
    inx
@off:
    dey
    dey
    jpl @strip
    stx oamp
@notow:
    ; --- brows
    lda s_eyl
    sta spr_x
    lda s_eyl+2
    sec
    sbc #22
    sta spr_y
    lda brw
    and #$00FF
    DMT mt_brow
    lda s_eyr
    sta spr_x
    lda s_eyr+2
    sec
    sbc #22
    sta spr_y
    lda brw
    and #$00FF
    DMT mt_browr
    ; --- pupils, then the eyes behind them
    ldx #0
    ldy #0
    jsr pupil
    ldx #4
    ldy #2
    jsr pupil
    lda s_eyl
    sta spr_x
    lda s_eyl+2
    sta spr_y
    lda s_slot
    DMT mt_eye
    lda s_eyr
    sta spr_x
    lda s_eyr+2
    sta spr_y
    lda s_slot+2
    DMT mt_eyr
    ; --- nose, mouth
    lda oamp
    sta tmp5
    lda s_nose
    sta spr_x
    lda s_nose+2
    sta spr_y
    lda st                      ; behind the towel: leave the line's sprites for the bottle
    cmp #ST_TOWEL
    bne @snout
    lda twy
    cmp #$0600
    bcs @snout
    DM m_bridge
    bra @nolips
@snout:
    lda s_slot+10
    DMT mt_nose
    lda st
    cmp #ST_TOWEL
    bne @lips
    lda twy
    cmp #$2000
    bcc @nolips
@lips:
    lda s_mou
    sta spr_x
    lda s_mou+2
    sta spr_y
    lda s_slot+4
    cmp #MO_SQUASH
    bne @lip
    ldy sqd
    beq @lip
    DM m_squashl
    bra @nolips
@lip:
    DMT mt_mouth
@nolips:
    lda st                      ; and whatever is right behind the towel can go
    cmp #ST_TOWEL
    bne @allin
    ldx tmp5
    lda s_tow+2
    adc #7                      ; (carry's set)
    A8
@low:
    cpx oamp
    bcs @lown
    cmp oam_buf+1,x
    bcs @seen
    pha
    lda #$F0
    sta oam_buf+1,x
    pla
@seen:
    inx
    inx
    inx
    inx
    bra @low
@lown:
    A16
@allin:
    ; --- behind him: a friend
    lda #26
    sta spr_x
    lda #207
    sta spr_y
    lda s_slot+8
    bmi @nofr
    asl a
    tax
    ldy mt_friend,x
    jsr dmq
@nofr:
    A8
    jmp oam_end
wig: .word 0, 1, 0, .loword(-1)
hand_in: .word 0, 13, 4, 0
to_x:   .word .loword(-56), .loword(-40), .loword(-24), .loword(-8), 8, 24, 40

; the X-th +n or -n: a sign and up to three digits, 5 px apart
draw_pop:
    .a16
    lda po_t,x                  ; quick at first, then it hangs
    cmp #28
    bcs @up
    lda #28
@up:
    sec
    sbc #(POP_T - 4)
    clc
    adc po_y,x
    xba
    and #$FF00
    ora po_x,x
    sta tmp1
    lda po_d,x
    sta tmp6
    ldy #.loword(mt_gain)
    lda #10
    bit tmp6
    bpl @sign
    ldy #.loword(mt_loss)
    inc a
@sign:
    sty tmp5
    jsr @one
    lda tmp6
    xba
    and #$000F
    beq @tens
    jsr @one
    bra @t2
@tens:
    lda tmp6
    and #$00F0
    beq @ones
@t2:
    lda tmp6
    lsr a
    lsr a
    lsr a
    lsr a
    and #$000F
    jsr @one
@ones:
    lda tmp6
    and #$000F
@one:                           ; (one small sprite, always on screen: no list to walk)
    ldx oamp
    cpx #512
    bcs @x
    asl a
    adc tmp5
    tay
    lda a:0,y
    tay
    lda a:0,y
    clc
    adc tmp1
    sta oam_buf,x
    lda a:2,y
    sta oam_buf+2,x
    lda #0
    sta oamh,x
    inx
    inx
    inx
    inx
    stx oamp
    lda tmp1
    clc
    adc #5
    sta tmp1
@x:
    rts
.a8

; X = 0 / 4 (which eye's place), Y = 0 / 2 (its slot): the pupil, if it shows
pupil:
    .a16
    lda s_slot,y
    cmp #9
    bcs @none
    tay
    lda pu_kind,y
    and #$00FF
    bne @on
@none:
    rts
@on:
    dec a
    sta tmp5
    lda s_eyl,x
    sta spr_x
    lda pu_y,y
    and #$00FF
    clc
    adc s_eyl+2,x
    sta spr_y
    ; look at the crosshair (or at his own nose)
    lda cx
    xba
    and #$00FF
    sta tmp0
    lda cy
    xba
    and #$00FF
    sta tmp1
    lda boopt
    and #$00FF
    beq @far
    lda s_nose
    sta tmp0
    lda #230
    sta tmp1
    lda tmp0                    ; really look at it
    sec
    sbc spr_x
    ASRN 2
    bra @xl
@far:
    lda tmp0
    sec
    sbc spr_x
    ASRN 4
@xl:
    cmp #$8000
    bcs @xn
    cmp #6
    bcc @xo
    lda #6
    bra @xo
@xn:
    cmp #$FFFA
    bcs @xo
    lda #$FFFA
@xo:
    clc
    adc spr_x
    sta spr_x
    lda pu_y,y
    and #$00FF
    bne @still                  ; (under a lid: no room to look up or down)
    lda tmp1
    sec
    sbc spr_y
    ASRN 4
    cmp #$8000
    bcs @yn
    cmp #6
    bcc @yo
    lda #6
    bra @yo
@yn:
    cmp #$FFFB
    bcs @yo
    lda #$FFFB
@yo:
    clc
    adc spr_y
    sta spr_y
@still:
    lda tmp5
    beq @big
    ldy #.loword(m_pupil2)
    jmp dms
@big:
    ldy #.loword(m_pupil)
    jmp dms
; per eye frame: 0 no pupil, 1 big, 2 pinprick; how low it sits
pu_kind: .byte 1, 2, 1, 2, 0, 0, 0, 0, 1
pu_y:    .byte 0, 0, 7, 3, 0, 0, 0, 0, 3

draw_fx:
    .a16
    sta tmp5
    lda E_X,x
    INT                         ; (off the left edge is negative enough)
    lda E_X,x
    xba
    and #$00FF
    sta spr_x
    lda E_Y,x
    xba
    and #$00FF
    sta spr_y
    lda tmp5
    cmp #FX_RIDE
    bne @free
    lda m_hx
    clc
    adc E_X,x
    xba
    and #$00FF
    sta spr_x
    lda m_hy
    clc
    adc E_Y,x
    xba
    and #$00FF
    sta spr_y
    bra @splat
@free:
    cmp #FX_SPLAT
    beq @splat
    cmp #FX_STEAM
    beq @steam
    lda E_T,x
    cmp #14
    bcs @wait
    and #4
    beq @s2
    ldy #.loword(m_spark)
    jmp dms
@s2:
    ldy #.loword(m_spark2)
    jmp dms
@wait:
    rts
@steam:
    ldy #.loword(m_steam)
    jmp dms
@splat:
    lda E_T,x
    cmp #10
    bcs @full
    lsr a
    bcc @wait                   ; blinks out
@full:
    ldy #.loword(m_splat)
    jmp dms
.a8

; ---- words --------------------------------------------------------------------------------
; X = string (this bank), A = palette: the callout row for a second or so
callout:                        ; A = colour, X = words. Printed on the next quiet frame (hud)
    .a8
    sta callc
    stx callq
    lda #1
    sta callp
    lda #64
    sta calt
    rts
call_tick:                      ; eight frames without a quiet one: now, then
    .a8
    lda callp
    beq call_x
    inc a
    sta callp
    cmp #9
    bcc call_x
call_now:
    stz callp
    ldx callq
    lda callc
    jmp say_line
call_x:
    rts
; carry clear: this frame has time left for a line of words (some 60 scan lines of work)
quiet:
    .a8
    lda $213F                   ; (sets the counter's two reads to low, high)
    lda SLHV
    lda $213D
    xba
    lda $213D
    and #1
    xba
    A16
    sec
    sbc #225
    bpl @vb
    clc
    adc #262
@vb:
    cmp #185
    A8
    rts
; the message line, under the board: X = words (their bank), A = palette
say_line:
    .a8
    pha
    stx ptr0
    lda #^s_pfft
    sta ptr0+2
    pla
    asl a
    asl a
    ora #$20
    pha
    jsr call_row
    cpx sayrow
    beq @same
    phx
    jsr call_clear              ; (it moves)
    plx
    stx sayrow
@same:
    pla
    jsl txt_strip
    rts
call_clear:
    .a8
    ldx sayrow
    beq @x
    jsl txt_strip_off
    ldx #$0000
    stx sayrow
@x:
    rts
; where the message line goes just now -> X
call_row:
    .a8
    ldx #(DEMOROW*32)
    lda demo_on
    bne @x
    ldx #(CALLROW*32)
    lda z_done+12               ; is he at the neck, or about to be?
    bne @x
    lda hintz
    cmp #13
    beq @hi
    lda cy+1
    cmp #176
    bcs @hi
    cmp #156                    ; (once it's up there it stays until he's well clear)
    bcc @x
    cpx sayrow
    beq @x
    ldy sayrow
    beq @x
@hi:
    ldx #(HIROW*32)
@x:
    rts

hud_static:
    .a8
    stz txt_bg
    PRINT 1, 1, TP_WHITE, s_time
    PRINT 21, 1, TP_WHITE, s_score
    PRINT 1, 2, TP_ORANGE, s_burn
    PRINT 21, 2, TP_CYAN, s_cov
    jsr hud_sum
    jmp hud_nums                ; all of it, before the countdown

; one thing a frame at most, and never on a busy one
hud:
    .a8
    jsr hud_sum
    A16
    lda dmaq_len
    cmp #(8*10)
    A8
    bcc @ok
    rts
@ok:
    lda elap
    and #$07
    cmp #$04
    bne @coach
    jmp hud_nums
@coach:
    jsr quiet
    bcs @x
    lda callp
    beq @tips
    jmp call_now
@tips:
    lda calt
    bne @x
    lda demo_on
    bne @wipe
    jsr coach_want
    cmp coach
    bne @new
    cmp #0
    beq @wipe
    jsr call_row                ; the same words, but in the way?
    cpx sayrow
    beq @x
    lda coach
@new:
    sta coach
    cmp #0
    beq @bare
    dec a
    asl a
    TAXB
    A16
    lda s_coach,x
    tax
    A8
    lda coach
    cmp #7
    lda #TP_YELLOW
    bcc @say
    lda #TP_ORANGE
@say:
    jmp say_line
@wipe:
    ldx sayrow                  ; a callout that has had its time
    beq @x
@bare:
    jmp call_clear
@x:
    rts

hud_sum:
    .a8
    A16
    lda btot
    clc
    adc stot
    sec
    sbc ptot
    bcs @p
    lda #0
@p:
    cmp #9999
    bcc @p2
    lda #9999
@p2:
    sta scr
    A8
    rts

hud_nums:
    .a8
    A16
    lda pcta
    cmp sh_pct
    beq @n1
    sta sh_pct
    sta tmp1
    A8
    ldx #(2*32 + 27)
    ldy #3
    lda #($20 | (TP_CYAN << 2))
    jsl txt_num
    A16
@n1:
    lda scr
    cmp sh_scr
    beq @n2
    sta sh_scr
    sta tmp1
    A8
    ldx #(1*32 + 27)
    ldy #4
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_num
    A16
@n2:
    lda clk
    clc
    adc #59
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
    A16
    lda RDDIVL
    cmp sh_sec
    beq @n3
    sta sh_sec
    sta tmp1
    A8
    ldx #(1*32 + 6)
    ldy #2
    cmp #11
    lda #($20 | (TP_WHITE << 2))
    bcs @calm
    lda #($20 | (TP_RED << 2))
@calm:
    jsl txt_num
    A16
@n3:
    lda meter
    cmp sh_met
    beq @n4
    sta sh_met
    A8
    jsr draw_meter
    A16
@n4:
    A8
    rts
s_coach: .addr s_ch1, s_ch2, s_ch3, s_ch4, s_ch5, s_ch6, s_dry1, s_dry2
         .addr s_m0, s_m1, s_m1, s_m3, s_m4, s_m4, s_m6, s_m7
         .addr s_r0, s_r1, s_r1, s_r3, s_r4, s_r4, s_r6, s_r7

; what a newcomer needs to hear now, until they've done it once -> A = 1.., 0 = nothing
coach_want:
    .a8
    lda st
    cmp #ST_HAPPY
    jcs @none
    cmp #ST_HAND
    bne @nh
    lda didhand
    bne @nt
    lda #5
    rts
@nh:
    cmp #ST_TOWEL
    bne @nt
    lda didtow
    bne @nt
    lda #6
    rts
@nt:
    lda onface                  ; rubbing with nothing on the hand
    beq @wetter
    lda dryt
    cmp #DRY_T
    bcc @wetter
    lda sc_n                    ; (when he's been looked at all over)
    beq @wetter
    ldx #14                     ; is there any on his face?
@any:
    lda z_done,x                ; (what's on a finished bit is no use to him)
    bne @nah
    lda hzw,x
    ora hzw+1,x
    bne @there
@nah:
    dex
    dex
    bpl @any
    lda #7
    rts
@there:
    lda #8
    rts
@wetter:
    lda hintz
    beq @nohint
    dec a
    lsr a
    clc
    adc #9
    pha
    lda hintw                   ; missed, or only not rubbed in?
    beq @missed
    pla
    clc
    adc #8
    rts
@missed:
    pla
    rts
@nohint:
    lda hat
    cmp #2
    bne @basic
    lda didhat
    bne @basic
    lda #4
    rts
@basic:
    lda didhit
    bne @b2
    lda #1
    rts
@b2:
    lda didrub
    bne @b3
    lda #2
    rts
@b3:
    lda didrub+1
    bne @none
    lda #3
    rts
@none:
    lda #0
    rts

; eight cells, four steps each; green, then orange, then red
draw_meter:
    .a8
    ldx meter
    lda met_w,x
    sta tmp3
    ldy #($20 | (TP_GREEN << 2))
    cpx #8
    bcc @c
    ldy #($20 | (TP_ORANGE << 2))
    cpx #14
    bcc @c
    ldy #($20 | (TP_RED << 2))
@c:
    ldx #(2*32 + 6)
@m:
    lda tmp3
    cmp #4
    bcc @part
    lda #4
@part:
    sta tmp2
    lda tmp3
    sec
    sbc tmp2
    sta tmp3
    lda tmp2
    clc
    adc #TXT_METER
    sta tmp2
    tya
    jsl txt_char
    inx
    cpx #(2*32 + 14)
    bne @m
    rts
met_w: .byte 0, 2, 4, 5, 7, 8, 10, 11, 13, 15, 16, 18, 19, 21, 22, 24, 26, 27, 29, 31, 32

; ---- the sums -----------------------------------------------------------------------------
results:
    .a8
    A16
    ldx #$0000
@z:
    lda z_red,x
    beq @nr
    inc ev_stat+6
@nr:
    inx
    inx
    cpx #16
    bne @z
    A8
    lda st
    cmp #ST_LOBST
    bne @nl
    lda #1
    sta ev_fail
@nl:
    A16
    lda btot
    sta ev_break
    lda stot
    sta ev_break+2
    lda ptot
    sta ev_break+4
    ldx #$0008
@s:
    lda stl,x
    sta ev_style,x
    dex
    dex
    bpl @s
    lda coat
    sta ev_stat
    lda n_eye
    sta ev_stat+2
    lda n_zone
    sta ev_stat+4
    lda ev_break                ; the board said it all along
    clc
    adc ev_break+2
    sec
    sbc ev_break+4
    bcs @ok
    lda #0
@ok:
    cmp #9999
    bcc @w
    lda #9999
@w:
    sta ev_score
    A8
    rts                         ; (the card drops in over it all and hides what it must)

s_coats: .addr s_c1, s_c2, s_c3, s_c4, s_c5, s_c6
zn_tab:  .addr s_z0, s_z1, s_z1, s_z3, s_z4, s_z4, s_z6, s_z7
