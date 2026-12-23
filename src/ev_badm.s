; BACKYARD BADMINTON: fifty seconds of rallies on the gravel drive against
; somebody who could not find the other racket and brought a frying pan: the next player, or
; one of the cast nobody picked (who_plays). In here they're all called Gord. The clock
; only runs while the birdie's in play, and the sun goes down with it.
;
; The feel: an arrow (and a shadow) says where the birdie will land, a hoop
; floats where your racket will be. Run to the arrow, swing (A) when the hoop
; lights up. The d-pad at the hit picks the
; shot: nothing = clear (deep), back = drop, forward = smash if the birdie's
; high enough, drive if not. UP or B jumps, which takes the ring with you.
; Double-tap (or swing at something you can't reach) dives. X or Y sips: the
; BUZZ multiplies what a rally pays, and makes you and the ring sway.
;
; Both players are one routine (index X = 0 you, 2 Gord). Everything is kept
; as distance from the net, so "forward" is the same number for both, and
; Gord's brain only ever presses buttons: pad 2 can take his place (A).
;
; The birdie: v -= v|v|k + g each frame (bstep). tools/art_badm.py runs the
; same integers to build badm_shots.bin: how hard to hit from any height to
; land any distance away, for each kind of shot. pred_run flies the birdie
; ahead, a few steps a frame, to learn when it comes through hitting height
; and where it lands (Gord reads that; so do the hoop and the arrow).
;
; Gord waits for what he's just had two of (I_STAND): smashes send him to the back, drops bring
; him up to the net, and he says so. What he waits for he gets back and pays little; the other
; one leaves him standing. When he's well ahead he eases off (I_SOFT).
;
; The buzz is a gamble: any spill or lost rally ends it, and at X2 you sway, turn slowly and
; hiccup. Pad 2 may be Gord (A) until the last few seconds, as long as he plays.
.p816
.smart -
.include "globals.inc"
.include "screens.inc"
.include "who.inc"
.import trick_seen
.global who_body               ; (src/cast.s)

NET_X    = 128
GROUND_Y = 206              ; feet, and where the birdie lands
NET_H    = 46
GRAV     = 26               ; the birdie's (tools/art_badm.py GRAV)
ANN_X    = 33               ; up on the bough
HAT_X    = 151              ; Len, in his chair on the picnic table
DOG_X    = 102              ; the other chair's taken
NEAR_P   = 38               ; as close to the net as you can stand without a racket through it
LEAN_MAX = 21               ; ...and how much further you can reach from there
NEAR_D   = 50               ; ...or slide
NEAR_O   = 44               ; Gord likewise

; shots
K_CLEAR = 0
K_DROP  = 1
K_DRIVE = 2
K_SMASH = 3
SHOT_H  = 14                ; table: heights 8 px apart, throws 8 px apart from 24
SHOT_D  = 28

; the ring: where a racket meets a birdie, from the feet
OV_X = 12                   ; overhead
OV_H = 64
UN_X = 24                   ; underhand
UN_H = 21
SMASH_H = 52                ; forward above this is a smash

; actor states
S_FREE = 0
S_DIVE = 1
S_SIP  = 2
S_ACT  = 3                  ; a canned bit of acting

SRV_T    = 9                ; a serve: frames from the button to the racket

; canned acting
ACT_CHEER = 0
ACT_SAD   = 1
ACT_WHIFF = 2               ; spins himself off his feet
ACT_SHRUG = 3
ACT_TOAST = 4               ; a sip for the winner

; rally states
R_SERVE = 0
R_PLAY  = 1
R_POINT = 2
R_END   = 3

MATCH_S  = 50               ; seconds on the clock, which stops between points
CAN_FULL = 240
SIP_COST = 30
SIP_T    = 26
SIP_BUZZ = 84
BZ_1     = 40               ; BUZZ for x1.5
BZ_2     = 132              ; ...and x2
ASK_T    = 540              ; 9 s without a button: Gord asks
IDLE_T   = 900              ; ...and 6 more: he's asleep
WAIT_T   = 300              ; a server gets five seconds before the clock runs anyway
OOF      = 720
WILD     = 7                ; beer lost on a swing at nothing (15 = an ounce)
JOIN_S   = 6                ; ...and nobody picks one up with less than this on the clock
IDLE2_T  = 240              ; pad 2 put down for 4 s: the computer's Gord picks up his pan

SAY_ROW  = 4                ; the strip callouts go on, and Gord's under it
GORD_ROW = 7                ; (rows 5 and 6 are the two strips' edges)
SUN_X    = 55               ; over the lane
SUN_Y    = 119

SL_P = 0                    ; OBJ tile slots the athletes' frames stream into
SL_O = 64
SL_H = 448                  ; ...and their heads: 32 tiles each, his 32 further on
PAL_H = 6                   ; the heads' palettes: 6 ours, 7 the one over the net
MISC = 128                  ; the static sheet

M7A = $211B                 ; the PPU's signed multiplier
M7B = $211C

; poses, common to both (pose_p / pose_o say which picture)
.enum
P_IDLE0
P_IDLE1
P_IDLE2
P_IDLEB
P_RUN1
P_RUN2
P_RUN3
P_RUN4
P_RUN5
P_RUN6
P_OWIND
P_OHIT
P_OFOLL
P_OREC
P_UWIND
P_UHIT
P_UFOLL
P_JWIND
P_JHIT
P_JFOLL
P_JFALL
P_LAND
P_DIVE1
P_DIVE2
P_DIVE2B
P_DIVE3
P_DIVE3B
P_DIVE4
P_DIVE4B
P_GETUP
P_SIP0
P_SIP1
P_SIP2
P_SIP3
P_CHEER0
P_CHEER1
P_SAD
P_SAD1
P_LEGS
P_WHIFF0
P_WHIFF1
P_WHIFF2
P_BUM0
P_BUM1
P_SRV0
P_SRV1
P_SRV2
P_SRV3
.endenum

; particles
Q_DROP0 = 0
Q_DROP1 = 1
Q_FOAM  = 2
Q_FEATH = 3
Q_STAR  = 4
Q_LEAF  = 5
Q_HEART = 6
Q_SPECK = 7
Q_M10   = 8                 ; -10, in red, for an ounce on the ground
Q_PUFF  = 9
Q_BANG  = 10
NUM_Q   = 14

; ---------------------------------------------------------------- variables
vofs .set 0
.macro VAR name, size
name = ev_ram + vofs
vofs .set vofs + size
.endmacro

    ; the two of you: words, X = 0 / 2
    VAR A_D, 4              ; distance from the net, 8.8
    VAR A_V, 4              ; ...and its speed (+ = backing off)
    VAR A_H, 4              ; height off the gravel, 8.8
    VAR A_VH, 4
    VAR A_ST, 4
    VAR A_T, 4              ; frames in this state
    VAR A_SW, 4             ; swing: 0, or frames since the button
    VAR A_SK, 4             ; its kind: 0 over, 1 under, 2 in the air, 3 between the legs
    VAR A_HIT, 4            ; this swing / dive has met the birdie
    VAR A_PAD, 4            ; buttons, forward = RIGHT for both
    VAR A_NEW, 4
    VAR A_AN, 4             ; run cycle
    VAR A_POSE, 4
    VAR A_FRV, 4            ; frame in VRAM ($FF none)
    VAR A_ACT, 4            ; which act
    VAR A_DIR, 4            ; a dive's way: 0 forward, 1 back
    VAR A_TAP, 4            ; frames a second tap still counts
    VAR A_TAPD, 4           ; ...and which way the first one was
    VAR A_SPD, 4
    VAR A_RUNT, 4           ; frames at full tilt (beer notices)
    VAR A_CR, 4             ; frames till the feet leave the ground
    VAR A_LAND, 4           ; frames of knees after a jump
    ; the birdie
    VAR B_X, 2              ; 8.8 px
    VAR B_H, 2
    VAR B_VX, 2
    VAR B_VY, 2
    VAR B_ON, 2             ; 0 in the server's hand, 1 flying, 2 on the ground, 3 in the tree
    VAR B_BY, 2             ; who hit it last (0 / 2)
    VAR B_KIND, 2
    VAR B_LAND, 2           ; px where it comes down
    VAR B_AGE, 2            ; frames since the hit
    VAR B_NET, 2            ; it met the net
    VAR B_JUMP, 2           ; that smash was a jump smash
    VAR B_PERF, 2           ; that hit was perfect
    VAR B_MOON, 2
    VAR B_TT, 2             ; tree timer
    ; flying it ahead
    VAR P_X, 2
    VAR P_H, 2
    VAR P_VX, 2
    VAR P_VY, 2
    VAR P_N, 2              ; steps flown
    VAR P_ON, 2             ; 1 = still flying it
    VAR P_TOV, 2            ; frame it falls through overhead height (0 = never)
    VAR P_XOV, 2            ; ...and where
    VAR P_TUN, 2            ; the same for underhand height
    VAR P_XUN, 2
    VAR P_TG, 2             ; frame it lands
    VAR S_X, 2              ; bstep's birdie
    VAR S_H, 2
    VAR S_VX, 2
    VAR S_VY, 2
    ; the match
    VAR R_ST, 2
    VAR R_T, 2
    VAR R_SRV, 2            ; whose serve
    VAR R_HITS, 2
    VAR R_MINE, 2           ; your hits this rally
    VAR R_WON, 2
    VAR R_LOST, 2
    VAR R_BEST, 2           ; longest rally
    VAR T_LEFT, 2           ; seconds
    VAR T_FR, 2
    VAR FAILV, 2
    VAR IDLE, 2
    VAR IDLE2, 2            ; the same for pad 2
    VAR HSTOP, 2
    VAR NET_T, 2            ; the net's still moving: where in net_seq (0 = it isn't)
    VAR LEAN, 2             ; how far over you're reaching, stood at the net, 8.8 px
    VAR NET_W, 2            ; which way it was pushed: 0 right, 2 left
    VAR SHAKE, 2
    ; the beer
    VAR BEER, 2
    VAR BUZZ, 2
    VAR SPILL, 2
    VAR SPILLC, 2           ; ...and how much of it has been charged for
    VAR PEN, 2              ; points it has cost
    VAR CANS, 2             ; finished by drinking
    VAR SIPPED, 2           ; a sip went down since Gord's last hit
    VAR SWPH, 2             ; sway phase
    VAR SWX, 2              ; what it does to the ring, px
    VAR SWH, 2
    VAR N_ST, 2             ; the new can: 0 none, 1 on order, 2 in the air, 3 on the gravel
    VAR N_T, 2
    VAR N_X, 2
    VAR N_H, 2
    VAR N_VX, 2
    VAR N_VH, 2
    VAR N_DRUNK, 2          ; the last can went down the hatch, not on the gravel
    ; the sums
    VAR W_BASE, 2
    VAR W_STY, 10
    VAR W_PTS, 2
    ; Gord
    VAR I_PAD, 2
    VAR I_LV, 2
    VAR I_REACT, 2
    VAR I_WH, 2
    VAR I_ERR, 2
    VAR I_KIND, 2
    VAR I_T, 2
    VAR I_SERVE, 2
    VAR I_LOW, 2
    VAR I_HAB, 8            ; what he expects of you: 0-12 for each kind of shot
    VAR I_EFF, 2            ; how good he is being just now
    VAR I_SOFT, 2           ; ...and how kind
    VAR I_SAW, 2            ; he's seen this one coming: 1 = say so
    VAR R_WAIT, 2           ; frames the server's been standing there
    VAR R_KINDS, 2          ; bit per kind of shot you've played this rally
    VAR I_LINE, 2
    VAR GLINE, 2            ; what he's about to say
    VAR HUMAN2, 2
    VAR PAD2P, 2
    VAR PAD1P, 2
    VAR HATOFF, 2           ; Len's hat: 0 on, 1 flying, 2 down
    VAR HAT_PX, 2
    VAR HAT_PY, 2
    VAR SNAP_X, 2           ; where racket and birdie meet, on screen
    VAR SNAP_H, 2
    VAR HAT_VX, 2
    VAR HAT_VY, 2
    VAR TREED, 2
    ; scratch for hits
    VAR C_DX, 2
    VAR C_DH, 2
    VAR C_Q, 2              ; 0 perfect, 1 good, 2 early, 3 late, 4 at a stretch
    VAR L_KIND, 2
    VAR L_T, 2
    VAR L_IX, 2
    VAR L_J, 2
    VAR L_D, 2
    VAR RINGLIT, 2
    ; text
    VAR POP_T, 2
    VAR POP2_T, 2
    VAR N_VAL, 2
    VAR SAYC, 2
    VAR SPILLN, 2           ; times you've been told what spills
    VAR CO_SIPN, 2          ; ...and offered a sip
    VAR CO_ID, 2            ; the coaching line that's up (0 = it's somebody else's)
    VAR TBUF, 40
    VAR HSEL, 2
    VAR H_BEER, 2
    VAR H_MULT, 2
    VAR H_WON, 2
    VAR H_LOST, 2
    VAR H_TIME, 2
    VAR H_PTS, 2
    VAR TUT, 2
    VAR AX, 2               ; actor's screen x, px
    VAR AY, 2
    VAR DTMP, 2
    VAR EV_SEED, 2
    ; the evening
    VAR E_DAY, 2            ; which moment of the evening it is
    VAR E_AT, 2             ; the day's colours in ROM: where this moment's start
    VAR E_I, 2              ; which colour is next
    VAR E_N, 2
    VAR E_K, 2              ; how dark on people, 32 = not
    VAR E_KG, 2
    VAR E_KB, 2
    VAR FLY_X, 4
    VAR FLY_Y, 4
    VAR E_TODO, 2           ; colours still to look at
    VAR SKYB, 120           ; four bytes a band of sky, for the HDMA
    VAR PAL0, 128           ; the athletes' colours in daylight: bodies, then heads
    ; particles
    VAR Q_L, NUM_Q*2        ; frames left
    VAR Q_K, NUM_Q*2
    VAR Q_X, NUM_Q*2
    VAR Q_Y, NUM_Q*2
    VAR Q_VX, NUM_Q*2
    VAR Q_VY, NUM_Q*2
    ; what Gord has worked out
    VAR I_GRP, 2            ; the way you've been hitting them (shot_grp)...
    VAR I_RUN, 2            ; ...and how many running
    VAR I_STAND, 2          ; so he's 0 in the middle, 1 hanging back, 2 up at the net
    VAR I_TELL, 2           ; ...and he'll say so when he gets there
    VAR FOX, 2              ; your last shot caught him on the wrong foot
    VAR KNEW, 2             ; ...or was just what he was waiting for
    VAR FOXED, 2            ; times it's worked: no more hints after the first
    VAR HIC_T, 2            ; frames to the next hiccup
    VAR OOF_T, 2            ; lost a big one: this long with the wobble and none of the points
    VAR SNS, 2              ; SIP 'N' SMASHes: it's only a trick once
    ; a friend with the pan
    VAR P2_HIT, 2           ; he's touched the birdie this rally (2 = he joined half way: it doesn't count)
    VAR P2_MISS, 2          ; rallies running he hasn't
    VAR P2_OUT, 2           ; Gord took it back: 1 till the next point, 2 one more chance, 3 for good
    VAR F_WHO, 2            ; who's over the net: docs/CAST.md's number
    VAR F_NAME, 10          ; ...and what they're called, 0 at the end
    VAR H_NAME, 2           ; the cell their name starts at
    VAR H_PTR, 4            ; where each one's heads are (a table in $7E: head_set in tools/art_badm.py)
    VAR A_HDV, 4            ; the head in VRAM: where it is in its owner's table ($FFFF none)
    VAR SENT, 2             ; picture bytes on their way to VRAM this frame
    VAR ARMS, 2             ; whose arm is up in the crowd (1 Ann, 2 Len)...
    VAR ARMSV, 2            ; ...and what the map's got in their laps
.assert vofs < 2048, error, "ev_ram"

E_TYPE  = Q_L
NUM_ENT = NUM_Q

SHORTS_C = $0C | ($0B << 5) | ($10 << 10)
SHOES_C  = $08 | ($06 << 5) | ($09 << 10)

.macro SND id
    phx
    lda #(id)
    jsl sfx_play
    plx
.endmacro
; SAY colour, frames, text   (+N_VAL printed after it when it isn't 0)
.macro SAY pal, time, label
    phx
    LDPTR0 label
    lda #(pal)
    ldy #(time)
    jsr say
    plx
.endmacro
; +n points for a feat, into the SAVES + TRICKS row; the next SAY prints them
.macro FEAT n
    ldy #(n)
    sty tmp0
    ldy #6
    jsr feat
.endmacro

.segment "GFX_BADM"
badm_bg:     .incbin "badm_bg.lz"
.segment "GFX3_BADM"
badm_days:   .incbin "badm_days.bin"
.include "badm_frames.inc"      ; badm_fr_*: the two of them from the neck down, shirts and no shirts
.segment "HEAD0_BADM"
badm_head0:  .incbin "badm_head0.bin"
.segment "HEAD1_BADM"
badm_head1:  .incbin "badm_head1.bin"
.segment "HEAD2_BADM"
badm_head2:  .incbin "badm_head2.bin"
.segment "HEAD3_BADM"
badm_head3:  .incbin "badm_head3.bin"
.segment "HEAD4_BADM"
badm_head4:  .incbin "badm_head4.bin"

; Pictures are packed (tools/art_badm.py lz) and unpacked into work RAM nobody
; uses during an event: the backdrop to $7F:4000 on its way to VRAM, then two
; people's heads and our end's frames to $7E:3000 up, the far end's to $7F:3000 up,
; where the DMAs find them.
BG_WRAM = $7F4000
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
; the same from [ptr0], with the bank it's going to already in DB
.macro UNPACK_FROM bank
    .local next, copy, done, lit
    sty tmp1
next:
    A8
    lda [ptr0]
    beq done
    bmi copy
    A16
    and #$00FF                  ; so many bytes as they come
    clc
    adc tmp1
    sta tmp0
    ldx tmp1
    ldy #$0001
    A8
lit:
    lda [ptr0],y
    sta a:$0000,x
    inx
    iny
    cpx tmp0
    bne lit
    stx tmp1
    A16
    tya
    clc
    adc ptr0
    sta ptr0
    bra next
copy:
    A16
    ldy #$0001
    lda [ptr0],y                ; from this far back in what's been written
    sta tmp2
    lda [ptr0]
    and #$007F
    clc
    adc #2                      ; n + 3, less one for mvn
    sta tmp0
    lda ptr0
    clc
    adc #3
    sta ptr0
    ldy tmp1
    tya
    sec
    sbc tmp2
    tax
    lda tmp0
    mvn bank << 16, bank << 16
    sty tmp1
    bra next
done:
    .a8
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

.segment "EV_BADM"
.a8
.i16
badm_shots:   .incbin "badm_shots.bin"
badm_reach:   .incbin "badm_reach.bin"
.include "badm_gfx.inc"

pose_p:
    .byte PF_IDLE0, PF_IDLE1, PF_IDLE2, PF_IDLEB, PF_RUN1, PF_RUN2, PF_RUN3
    .byte PF_RUN4, PF_RUN5, PF_RUN6, PF_OWIND, PF_OHIT, PF_OFOLL, PF_OREC
    .byte PF_UWIND, PF_UHIT, PF_UFOLL, PF_JWIND, PF_JHIT, PF_JFOLL, PF_JFALL
    .byte PF_LAND, PF_DIVE1, PF_DIVE2, PF_DIVE2B, PF_DIVE3, PF_DIVE3B, PF_DIVE4
    .byte PF_DIVE4B, PF_GETUP, PF_SIP0, PF_SIP1, PF_SIP2, PF_SIP3, PF_CHEER0
    .byte PF_CHEER1, PF_SAD, PF_SAD1, PF_LEGS, PF_LEGS, PF_LEGS, PF_LEGS
    .byte PF_GETUP, PF_GETUP, PF_SRV0, PF_SRV1, PF_SRV2, PF_SRV3
pose_o:
    .byte OF_IDLE0, OF_IDLE1, OF_IDLE2, OF_IDLEB, OF_RUN1, OF_RUN2, OF_RUN3
    .byte OF_RUN4, OF_RUN5, OF_RUN6, OF_OWIND, OF_OHIT, OF_OFOLL, OF_IDLE2
    .byte OF_UWIND, OF_UHIT, OF_UFOLL, OF_OWIND, OF_JHIT, OF_OFOLL, OF_OFOLL
    .byte OF_IDLE2, OF_WHIFF0, OF_WHIFF2, OF_WHIFF2, OF_BUM0, OF_BUM0, OF_BUM1
    .byte OF_BUM1, OF_IDLE2, OF_SIP3, OF_SIP1, OF_SIP1, OF_SIP3, OF_CHEER0
    .byte OF_CHEER1, OF_SHRUG, OF_SHRUG1, OF_UHIT, OF_WHIFF0, OF_WHIFF1, OF_WHIFF2
    .byte OF_BUM0, OF_BUM1, OF_SRV0, OF_SRV1, OF_SRV2, OF_SRV3

.include "evcommon.inc"

; ------------------------------------------------------------------
net_ms: .addr ms_net0, ms_net1, ms_net2, ms_net3
; how it goes: out, further, back, past where it was, and still. Then the tape's
; own little shiver
net_seq:
    .byte 0, 1, 1, 1, 0, 0, 2, 2, 2, 0, 0, 2, $FF
    NET_TAPE = * - net_seq + 1
    .byte 0, 0, 2, 2, 0, 0, $FF
net_push: .byte 3, 6, 7, 6, 3, 1, 1, 0, 0
badm_netmap: .incbin "badm_netmap.bin"
net_blank:  .res 32, 0

ev_badm:
    ENTER_BANK
    jsr setup
    jsr draw
    jsl event_card
    jsr hud_labels
    jsl event_countdown
    lda #SONG_BADM
    jsl music_play
@loop:
    jsl wait_frame
    lda ev_giveup
    beq @play
    lda R_ST
    cmp #R_END
    beq @play                   ; the whistle's gone: the real result stands
    lda #FAIL_GAVE_UP
    sta FAILV
    bra @over
@play:
    lda HSTOP
    beq @go
    dec HSTOP
    bra @draw
@go:
    jsr pads
    jsr clock
    jsr rally
    ldx #$0000
    jsr actor
    ldx #$0002
    jsr actor
    jsr birdie
    jsr pred_run
    jsr can_run
    jsr buzz_run
    jsr hat_run
    jsr parts_run
    jsr coach
@draw:
    jsr draw
    jsr pops
    jsr hud
    jsr evening
    lda R_ST
    cmp #R_END
    bne @loop
    lda R_T
    ora R_T+1
    bne @loop
@over:
    lda NET_T                   ; (walked out while the net was still going)
    beq @still
    jsr net_still
@still:
    jsl music_stop
    ldx #$0000
    stx bg1y
    stx bg2y
    jsr result
    jsl score_card              ; (it drops in over all this; the sky stays up behind it)
    jsl hdma_off
    plb
    rtl

; ------------------------------------------------------------------ setup
setup:
    jsl ppu_off
    jsl set_mode1_defaults
    jsl load_text_gfx
    UNPACK badm_bg, $7F, $4000
    WLOAD VRAM_BGTILES, BG_WRAM, BG_TILES_SIZE
    WLOAD VRAM_BG1MAP, BG_WRAM + BG_TILES_SIZE, MAP_SIZE
    WLOAD VRAM_BG2MAP, BG_WRAM + BG_TILES_SIZE + MAP_SIZE, MAP_SIZE
    WLOAD (VRAM_OBJTILES + MISC*16), BG_WRAM + BG_TILES_SIZE + MAP_SIZE*2, MISC_SIZE
    lda #$17
    sta tm_sh
    stz txt_bg
    jsr ev_clear
    jsr who_plays
    A16
    lda night                   ; Gord's luck: the same for everybody tonight
    eor #$4B1D
    bne @luck
    inc a
@luck:
    sta EV_SEED
    A8
    jsr evening_0
    ldx #(64*256)
    stx A_D
    stx A_D+2
    lda #$FF
    sta A_FRV
    sta A_FRV+2
    ldx #$01C8
    stx A_SPD
    stx A_SPD+2
    ldx #MATCH_S
    stx T_LEFT
    lda #60
    sta T_FR
    ldx #CAN_FULL
    stx BEER
    lda #50
    sta I_SERVE
    jsr rally                   ; the birdie to the server's hand
    ldx #$0000
    jsr first_pose
    ldx #$0002
first_pose:
    ; their first pictures, while the screen is still off
    lda #P_IDLE0
    cpx R_SRV
    bne @p
    lda #P_SRV0
@p:
    sta A_POSE,x
    jsr frame_of
    sta A_FRV,x
    phx
    jsr frame_src
    jsl vram_load
    plx
    A16
    lda tmp3
    sta A_HDV,x
    A8
    jsr head_src
    jsl vram_load
    rts

; ------------------------------------------------------------------ who's who
; You're whoever signed up (docs/CAST.md). Over the net: the next one on the list, in their own
; colours and by their own name, or with only one signed up somebody nobody is tonight, called by
; their look. Everybody's from the neck down is one of two bodies (a tank top, or not)
foe_jersey: .byte 8, 5, 8, 2, 8, 1, 0, 8, 0    ; the sponsor that looks best against each of the nine

who_plays:
    ; --- you
    lda cur_player
    ldy #$0000
    jsl player_palette
    lda cur_player
    ldy #PAL_H
    jsl head_palette
    lda cur_player
    jsl player_who
    pha
    ldx #(128*2)
    jsr skin
    pla
    ldx #$0000
    jsr heads
    ; --- and over the net
    lda num_players
    cmp #2
    bcc @solo
    lda cur_player
    inc a
    cmp num_players
    bcc @next
    lda #$00
@next:
    pha
    jsl player_who
    sta F_WHO
    lda $01,s
    ldy #$0001
    jsl player_palette
    pla
    jsl player_offset           ; (their name's at the front of their record)
    ldy #$0000
@name:
    lda players+PL_NAME,x
    beq @named
    sta F_NAME,y
    inx
    iny
    cpy #8
    bne @name
@named:
    lda #$00
    sta F_NAME,y
    A16
    lda pal_buf + (128 + 5)*2   ; the same colours as you? They'll have to change
    cmp pal_buf + (144 + 5)*2
    A8
    bne @dressed
    bra @change
@solo:
    lda num_players
    sta tmp1
    stz tmp1+1
    A16
    lda night                   ; the same one for everybody tonight, whoever that is
    and #$7FFF
@mod:
    cmp #NUM_WHO
    bcc @modded
    sbc #NUM_WHO
    bra @mod
@modded:
    A8
    jsl who_pick_free
    sta F_WHO
    sta tmp0
    stz tmp0+1
    A16
    lda tmp0
    asl a
    asl a
    asl a
    adc tmp0
    tax
    A8
    ldy #$0000
@tag:
    lda foe_tags,x
    sta F_NAME,y
    inx
    iny
    cpy #9
    bne @tag
@change:
    lda cur_player
    jsl player_offset
    lda players+PL_SPONSOR,x
    cmp #NUM_SPONSORS
    bcc @sp
    lda #$00
@sp:
    TAXB
    lda foe_jersey,x
    ora #$80
    ldy #$0001
    jsl player_palette
@dressed:
    lda F_WHO
    ldy #(PAL_H + 1)
    jsl who_palette
    lda F_WHO
    ldx #(144*2)
    jsr skin
    lda F_WHO
    ldx #$0002
    ; falls through: their heads and their body

; A = who, X = which end -> their heads and their body unpacked
heads:
    A16
    and #$00FF
    sta tmp0
    asl a
    adc tmp0                    ; x 3
    cpx #$0000
    beq @p
    clc
    adc #(heads_o - heads_p)
@p:
    tay
    lda heads_p,y
    sta ptr0
    lda heads_p+1,y
    sta ptr0+1
    lda #HEADS_P_AT
    cpx #$0000
    beq @pp
    lda #HEADS_O_AT
@pp:
    sta H_PTR,x
    tay
    lda tmp0
    asl a
    asl a
    asl a
    asl a
    phx
    tax
    A8
    lda f:who_body+14,x         ; bit 0: in a tank top
    and #$01
    sta tmp3
    lda #$7E
    jsr unpack
    plx
    ; the body comes in a few lots; then the tank top over it, if they're wearing one
    ldy #.loword(fz_p_bare)
    cpx #$0000
    beq @bare
    ldy #.loword(fz_o_bare)
@bare:
    jsr @list
    lda tmp3
    beq @done
    ldy #.loword(fz_p_tank)
    cpx #$0000
    beq @list
    ldy #.loword(fz_o_tank)
@list:
    lda a:2,y
    beq @done
    sta ptr0+2
    phx
    ldx a:0,y
    stx ptr0
    lda a:5,y
    phy
    ldx a:3,y
    txy
    jsr unpack
    ply
    plx
    iny
    iny
    iny
    iny
    iny
    iny
    bra @list
@done:
    rts

; ptr0 = something packed (tools/art_badm.py lz), A:Y = where in work RAM it goes. Keeps tmp3
unpack:
    phb
    cmp #$7F
    beq unpack_7f
    lda #$7E
    pha
    plb
    UNPACK_FROM $7E
    plb
    rts
unpack_7f:
    pha
    plb
    UNPACK_FROM $7F
    plb
    rts

; A = who, X = a sprite palette in pal_buf: a body's own skin, four tones of it (as the face
; has), and the shorts that go under a tank top
skin:
    A16
    and #$00FF
    asl a
    asl a
    asl a
    asl a
    txy
    tax
    lda f:who_body,x
    sta pal_buf+8*2,y
    lda f:who_body+2,x
    sta pal_buf+2*2,y
    lda f:who_body+4,x
    sta pal_buf+3*2,y
    lda f:who_body+6,x
    sta pal_buf+9*2,y
    lda #SHORTS_C
    sta pal_buf+4*2,y
    lda #SHOES_C                ; ...and their shady side
    sta pal_buf+11*2,y
    A8
    lda #$01
    sta pal_dirty
    rts

; ------------------------------------------------------------------ the evening
; badm_days holds the colours of DAYS moments: six palettes of picture (32-127),
; four of sprites (160-223), then BANDS bands of sky. The seconds left pick the
; moment; every frame a few colours take a step toward it, so nothing ever jumps.
; The athletes' own colours only get a little darker, from what they were (PAL0).
E_BG  = 96
E_SPR = 64
E_SKY = E_BG + E_SPR
E_ATH = E_SKY + BANDS
E_ALL = E_ATH + 64

evening_0:
    A16                         ; noon, more or less: straight in
    ldx #$0000
@bg:
    lda f:badm_days,x
    sta pal_buf + 32*2,x
    inx
    inx
    cpx #(E_BG*2)
    bne @bg
    ldy #$0000
@sp:
    lda f:badm_days,x
    phx
    tyx
    sta pal_buf + 160*2,x
    plx
    inx
    inx
    iny
    iny
    cpy #(E_SPR*2)
    bne @sp
    ldy #$0000
@sk:
    lda #$0000
    sta SKYB,y
    lda f:badm_days,x
    sta SKYB+2,y
    inx
    inx
    iny
    iny
    iny
    iny
    cpy #(BANDS*4)
    bne @sk
    ldx #$003E
@at:
    lda pal_buf + 128*2,x
    sta PAL0,x
    lda pal_buf + (128 + PAL_H*16)*2,x
    sta PAL0+64,x
    dex
    dex
    bpl @at
    lda #$0020
    sta E_K
    sta E_KG
    sta E_KB
    A8
    lda #$01
    sta pal_dirty
    ; the sky: channel 7 writes colour 0 as the picture's drawn, four bytes a band,
    ; from the list of bands in ROM to the colours in RAM
    lda #$43
    sta $4370
    lda #<CGADD
    sta $4371
    ldx #.loword(sky_runs)
    stx $4372
    lda #^sky_runs
    sta $4374
    lda #$7E
    sta $4377
    lda #$80
    sta hdma_sh
    rts

evening:
    lda P_ON                    ; the sun waits while a shot's being worked out: no time for both
    beq @day
    rts
@day:
    ; which moment is it?
    lda T_LEFT
    TAXB
    lda day_of,x
    cmp E_DAY
    beq @same
    sta E_DAY
    A16
    and #$00FF
    tax
    ldy #$0000
@m:                             ; x DAY_SIZE
    dex
    bmi @m1
    tya
    clc
    adc #DAY_SIZE
    tay
    bra @m
@m1:
    sty E_AT
    A8
    lda E_DAY
    TAXB
    lda dim_r,x
    sta E_K
    lda dim_g,x
    sta E_KG
    lda dim_b,x
    sta E_KB
    ldx #E_ALL
    stx E_TODO
@same:
    ldx E_TODO                  ; everything's as it should be
    bne @busy
    rts
@busy:
    ldy SENT                    ; (words and people first)
    beq @ok
    lda txt_dirty
    bne @wait
    cpy #(PICS - 512 - 80)
    bcc @ok
@wait:
    rts
@ok:
    lda #8                      ; look at so many, or change two
    sta E_N
    stz E_N+1
    A16
@next:
    lda E_I
    inc a
    cmp #E_ALL
    bcc @i
    lda #$0000
@i:
    sta E_I
    cmp #E_ATH
    bcs @ath
    asl a
    clc
    adc E_AT
    tax
    lda f:badm_days,x
    sta tmp1
    lda E_I
    cmp #E_SKY
    bcs @sky
    asl a
    cmp #(E_BG*2)
    bcs @spr
    adc #(pal_buf + 32*2)
    bra @go
@spr:
    clc
    adc #(pal_buf + 160*2 - E_BG*2)
    bra @go
@sky:
    sbc #E_SKY
    asl a
    asl a
    adc #(SKYB + 2)
    bra @go
@ath:
    sbc #E_ATH
    asl a
    tay
    lda PAL0,y
    jsr dim
    sta tmp1
    tya
    clc
    adc #(pal_buf + 128*2)
    cpy #64
    bcc @go
    adc #((PAL_H - 2)*32 - 1)   ; (carry's set) their heads
@go:
    tay
    lda a:$0000,y
    cmp tmp1
    beq @no
    jsr nudge
    sta a:$0000,y
    cpy #(pal_buf)
    bcc @no
    cpy #(pal_buf + 512)
    bcs @no
    A8
    lda #$01
    sta pal_dirty
    A16
    lda #E_ALL                  ; (once more round, to be sure)
    sta E_TODO
    lda E_N
    sec
    sbc #$0003
    sta E_N
    bmi @done
@no:
    dec E_TODO
    beq @done
    dec E_N
    jpl @next
@done:
    A8
    rts

; A16: a step from A toward tmp1, each of red, green and blue on its own; three
; at a time when it's a long way (somebody's put the lights on)
nudge:
    .a16
    sta tmp0
    and #$001F
    sta tmp2
    lda tmp1
    and #$001F
    sec
    sbc tmp2
    jsr @step
    clc
    adc tmp2
    sta tmp3
    lda tmp0
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    pha
    and #$001F
    sta tmp2
    lda tmp1
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    and #$001F
    sec
    sbc tmp2
    jsr @step
    clc
    adc tmp2
    asl a
    asl a
    asl a
    asl a
    asl a
    ora tmp3
    sta tmp3
    pla
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    and #$001F
    sta tmp2
    lda tmp1
    xba
    lsr a
    lsr a
    and #$001F
    sec
    sbc tmp2
    jsr @step
    clc
    adc tmp2
    xba
    asl a
    asl a
    ora tmp3
    rts
@step:
    beq @z
    bmi @neg
    cmp #$0009
    bcs @three
    lda #$0001
@z:
    rts
@three:
    lda #$0003
    rts
@neg:
    cmp #$FFF8
    lda #$FFFF
    bcs @z
    lda #$FFFD
    rts

; A16: colour A by E_K / E_KG / E_KB thirty-seconds (keeps Y)
dim:
    pha
    and #$001F
    ldx E_K
    jsr @mul
    sta tmp2
    lda 1,s
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    and #$001F
    ldx E_KG
    jsr @mul
    asl a
    asl a
    asl a
    asl a
    asl a
    ora tmp2
    sta tmp2
    pla
    xba
    lsr a
    lsr a
    and #$001F
    ldx E_KB
    jsr @mul
    xba
    asl a
    asl a
    ora tmp2
    rts
@mul:
    A8
    sta WRMPYA
    txa
    sta WRMPYB
    A16
    nop
    nop
    lda RDMPYL
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    rts
    .a8
day_of:
    .repeat MATCH_S+1, i
    .if (MATCH_S - i) * 14 / MATCH_S > 12
    .byte 12
    .else
    .byte (MATCH_S - i) * 14 / MATCH_S
    .endif
    .endrepeat
dim_r:  .byte 32, 32, 32, 32, 31, 31, 31, 30, 29, 28, 27, 26, 26
dim_g:  .byte 32, 32, 31, 31, 30, 29, 28, 27, 26, 25, 24, 23, 23
dim_b:  .byte 32, 32, 32, 31, 31, 31, 30, 30, 30, 30, 29, 29, 29

; ------------------------------------------------------------------ pads
; A_PAD / A_NEW for both, forward = RIGHT. Gord's come from ai until somebody
; presses A on pad 2.
pads:
    lda resumed                 ; back from the pause menu: what's held there wasn't meant for us
    beq @on
    ldx pad1
    stx PAD1P
    ldx pad2
    stx PAD2P
@on:
    A16
    lda demo_on
    and #$00FF
    beq @real
    lda pad                     ; (the attract demo's stream)
    bra @p1
@real:
    lda pad1
@p1:
    tax
    eor PAD1P
    stx tmp0
    and tmp0
    sta A_NEW
    stx A_PAD
    stx PAD1P
    lda A_PAD                   ; any button at all, on either pad, is awake
    ora pad2
    beq @idle
    lda IDLE
    stz IDLE
    cmp #ASK_T
    bcc @p2
    A8
    ldy #.loword(str_okay)
    jsr gord_now
    A16
    bra @p2
@idle:
    inc IDLE
@p2:
    lda demo_on
    and #$00FF
    jne @cpu
    lda pad2
    tax
    eor PAD2P
    stx tmp0
    and tmp0
    stx PAD2P
    sta DTMP                    ; new
    lda HUMAN2
    bne @hum
    lda DTMP
    and #PAD_A
    jeq @cpu
    A8
    lda R_ST                    ; (not once the clock's as good as out, and not if Gord wants his pan)
    cmp #R_END
    beq @cpu8
    lda T_LEFT
    cmp #JOIN_S
    bcc @cpu8
    lda P2_OUT
    lsr a
    bcs @cpu8
    lda #2
    sta P2_HIT
    A16
    inc HUMAN2
    lda #$01C8
    sta A_SPD+2
    A8
    lda #$01
    sta ev_guest
    SND SFX_SELECT
    SAY TP_CYAN, 80, str_human
    bra @cpu8
@hum:
    .a16
    lda pad2
    beq @quiet
    stz IDLE2
    bra @still
@quiet:
    inc IDLE2                   ; put down? The other Gord has it from here
    lda IDLE2
    cmp #IDLE2_T
    bcc @still
    A8
    jsr gord_back
    ldy #.loword(str_mine)
    jsr gord_now
    jsr ai_think
    bra @cpu8
@still:
    .a16
    lda pad2                    ; his forward is LEFT
    jsr swap_lr
    sta A_PAD+2
    lda DTMP
    jsr swap_lr
    sta A_NEW+2
    A8
    rts
@cpu:
    A8
@cpu8:
    jsr ai
    A16
    lda I_PAD
    tax
    eor A_PAD+2
    stx tmp0
    and tmp0
    sta A_NEW+2
    stx A_PAD+2
    A8
    rts

; the computer's Gord has his pan again
gord_back:
    stz HUMAN2
    stz HUMAN2+1
    stz IDLE2
    stz IDLE2+1
    lda #20
    sta I_SERVE
    rts

; a rally's over: a friend who never touched the birdie two times running is
; only hiding at the back, and Gord won't have it (he says so in GLINE)
no_hiding:
    lda HUMAN2
    bne @his
    lda P2_OUT                  ; that's one he played himself: go on, then
    cmp #1
    bne @no
    inc P2_OUT
    bra @no
@his:
    lda P2_HIT
    stz P2_HIT
    cmp #2
    beq @no
    cmp #1
    beq @fair
    inc P2_MISS
    lda P2_MISS
    cmp #2
    bcc @no
    dec P2_MISS                 ; (back again? One strike and he's out)
    inc P2_OUT
    ldy #.loword(str_hide)
    sty GLINE
    bra gord_back
@fair:
    stz P2_MISS
@no:
    rts

swap_lr:
    .a16
    sta tmp2
    and #($FFFF - PAD_LEFT - PAD_RIGHT)
    sta tmp3
    lda tmp2
    and #PAD_LEFT
    lsr a
    ora tmp3
    sta tmp3
    lda tmp2
    and #PAD_RIGHT
    asl a
    ora tmp3
    rts
    .a8

; ------------------------------------------------------------------ clock
clock:
    lda I_SAW
    beq @ns
    dec I_SAW
@ns:
    lda R_ST
    cmp #R_END
    beq @x
    ; nobody home? He asks first
    ldx IDLE
    cpx #ASK_T
    beq @ask
    cpx #(ASK_T + 200)
    beq @ask
    cpx #IDLE_T
    bcc @t
    lda #FAIL_OWN2
    sta FAILV
    jmp match_over
@ask:
    SND SFX_BLIP
    ldy #.loword(str_idle)
    jsr gord_now
@t:
    lda R_ST                    ; it's only running while the birdie is...
    beq @wait
    cmp #R_PLAY
    bne @x
    bra @run
@wait:
    ldx R_WAIT                  ; ...or when somebody won't serve
    cpx #WAIT_T
    bcs @run
    inx
    stx R_WAIT
    rts
@run:
    lda T_LEFT
    beq @zero
    dec T_FR
    bne @x
    lda #60
    sta T_FR
    dec T_LEFT
    lda T_LEFT
    beq @last
    cmp #6
    bcs @x
    SND SFX_TICK
@x:
    rts
@last:
    lda R_ST
    beq match_over
    lda #120                    ; the last rally may finish, but not go on for ever
    sta T_FR
    SND SFX_BELL
    SAY TP_ORANGE, 90, str_last
    rts
@zero:
    lda frame
    and #$03
    bne @x
    dec T_FR
    bne @x
    ; falls through

match_over:
    lda #R_END
    sta R_ST
    ldx #150
    stx R_T
    SND SFX_WHISTLE
    lda B_ON
    cmp #1
    bne @b
    lda #2
    sta B_ON
@b:
    lda FAILV
    cmp #FAIL_OWN2
    bne @f
    ldx #$0000
    lda #ACT_SAD
    jsr act
    ldx #$0002
    lda #ACT_SHRUG
    jsr act
    ldy #.loword(str_night)
    sty GLINE
    SAY TP_YELLOW, 150, str_nod
    rts
@f:
    ; who won, and who gets to jump about
    lda R_WON
    bne @some
    lda #FAIL_OWN
    sta FAILV
@some:
    lda R_WON
    cmp R_LOST
    beq @tie
    bcs @won
    ldx #$0000
    lda #ACT_SAD
    jsr act
    ldx #$0002
    lda #ACT_CHEER
    jsr act
    SND SFX_GROAN
    ldx #.loword(str_gwins)
    ldy #.loword(str_gg)
    lda R_LOST
    sta tmp5
    lda R_WON
    sta tmp5+1
    lda #TP_CYAN
    bra @words
@won:
    ldx #$0000
    lda #ACT_CHEER
    jsr act
    ldx #$0002
    lda #ACT_TOAST
    jsr act
    SND SFX_CHEER
    ldx #.loword(str_ywin)
    ldy #.loword(str_again)
    lda R_WON
    sta tmp5
    lda R_LOST
    sta tmp5+1
    lda #TP_YELLOW
    bra @words
@tie:
    ldx #$0000
    lda #ACT_TOAST
    jsr act
    ldx #$0002
    lda #ACT_TOAST
    jsr act
    SND SFX_CHEER
    ldx #.loword(str_tie)
    ldy #.loword(str_let)
    lda R_WON
    sta tmp5
    sta tmp5+1
    lda #TP_YELLOW
; X = who, Y = what Gord has to say about it, tmp5 = the two scores, A = colour
@words:
    pha
    sty GLINE
    stx ptr0
    phk
    pla
    sta ptr0+2
    ldy #$0000
    jsr copy_text
    lda tmp5
    jsr digits
    lda #' '
    sta TBUF,y
    lda #'T'
    sta TBUF+1,y
    lda #'O'
    sta TBUF+2,y
    lda #' '
    sta TBUF+3,y
    iny
    iny
    iny
    iny
    lda tmp5+1
    jsr digits
    lda #'!'
    sta TBUF,y
    lda #$00
    sta TBUF+1,y
    LDPTR0 TBUF
    stz N_VAL
    stz N_VAL+1
    pla
    ldy #170
    jmp say_t

; A (0-99) onto the end of TBUF at Y
digits:
    stz tmp6
@t:
    cmp #10
    bcc @u
    sbc #10
    inc tmp6
    bra @t
@u:
    pha
    lda tmp6
    beq @one
    clc
    adc #'0'
    sta TBUF,y
    iny
@one:
    pla
    clc
    adc #'0'
    sta TBUF,y
    iny
    rts

; ------------------------------------------------------------------ rally
rally:
    lda R_ST
    jeq @serve
    cmp #R_PLAY
    beq @x
    ; a point (or the match) being enjoyed; A gets on with it
    lda R_T
    beq @done
    dec R_T
    sta tmp0
    lda R_ST
    cmp #R_POINT
    beq @pt
    lda tmp0                    ; Gord has the last word
    cmp #122
    bne @skip
    jsr gord_talks
    lda #140
    sta POP2_T
    bra @skip
@pt:
    lda tmp0
    cmp #54
    bne @skip
    jsr gord_talks
@skip:
    ldy #48
    lda R_ST
    cmp #R_POINT
    beq @when
    ldy #(150 - 50)
@when:
    sty tmp0
    lda R_T
    cmp tmp0
    bcs @x
    lda A_NEW
    bpl @x                      ; (bit 7 of the low byte: A)
    stz R_T
@x:
    rts
@done:
    lda R_ST
    cmp #R_END
    beq @x
    lda T_LEFT
    jeq match_over
    lda #R_SERVE
    sta R_ST
    stz B_ON
    stz LEAN
    stz LEAN+1
    lda #28
    sta I_SERVE
    ldx #$0000
    stx R_HITS
    stx R_MINE
    stx R_KINDS
    stx R_WAIT
    stz A_ST
    stz A_ST+2
    stz A_SW
    stz A_SW+2
    rts
@serve:
    ; nobody serves from under the net
    ldx #$0002
@back:
    A16
    lda A_D,x
    cmp #(46*256)
    bcs @far
    adc #$0140
    sta A_D,x
@far:
    A8
    dex
    dex
    bpl @back
    ; the birdie rides on the server's can; a swing sends it up, and it comes
    ; down past the hand and onto the racket
hand_birdie:
    ldx R_SRV
    jsr can_px                  ; (keeps X)
    lda A_SW,x
    A16
    and #$00FF
    beq @sit
    cmp #3
    bcc @sit
    cmp #SRV_T
    bcc @up
    lda #(SRV_T - 1)
@up:
    tay
    lda srv_h-3,y
    and #$00FF
    clc
    adc A_H+1,x
    and #$00FF
    xba
    sta B_H
    lda srv_x-3,y
    and #$00FF
    cpx #$0000
    beq @r
    eor #$FFFF
    inc a
@r:
    clc
    adc AX
    bra @set
@sit:
    lda #(GROUND_Y + 1)
    sec
    sbc tmp1
    xba
    and #$FF00
    sta B_H
    lda tmp0
@set:
    xba
    and #$FF00
    sta B_X
    A8
    rts
;            button + 3  4   5   6   7   8
srv_h:  .byte       47, 50, 51, 49, 43, 34
srv_x:  .byte       16, 16, 16, 16, 15, 15

; the birdie's down. X = who won it (0 / 2)
point:
    jsr point_paid
    jmp no_hiding
point_paid:
    lda #R_POINT
    sta R_ST
    stx R_SRV
    ldy #80
    sty R_T
    lda R_HITS                  ; that was a long one. Somebody's beside himself
    cmp #9
    bcc @quiet
    SND SFX_BARK
@quiet:
    A16
    lda R_HITS
    cmp R_BEST
    bcc @nb
    sta R_BEST
@nb:
    A8
    cpx #$0000
    beq @mine
    ; his
    inc R_LOST
    lda #66
    sta R_T
    jsr ease
    ldx #$0002
    lda #ACT_CHEER
    jsr act
    ldx #$0000
    lda A_ST
    cmp #S_DIVE
    beq @d
    lda #ACT_SAD
    jsr act
@d:
    SND SFX_GROAN
    lda B_NET
    beq @g
    lda B_BY
    bne @g
    SAY TP_RED, 80, str_net
@g:
    ldy #.loword(str_blost)
    jsr buzz_off
    lda #brag_n
    jsr ev_range
    asl a
    TAXB
    ldy brags,x
    jmp gord_says
@mine:
    inc R_WON
    jsr ease
    lda A_ST
    cmp #S_DIVE
    beq @md                     ; (cheers once he's out of the gravel)
    lda #ACT_CHEER
    jsr act
@md:
    SND SFX_CHEER
    ; 150 for the rally
    A16
    lda #150
    sta tmp0
    clc
    adc W_BASE
    sta W_BASE
    ; 20 for each time you kept it alive
    lda R_MINE
    beq @len0
    dec a
    cmp #20
    bcc @len
    lda #20
@len:
    asl a
    asl a
    sta tmp1
    asl a
    asl a
    clc
    adc tmp1
@len0:
    sta tmp1
    clc
    adc W_STY
    sta W_STY
    lda tmp0
    clc
    adc tmp1
    sta tmp0
    ; how it ended
    A8
    ldy #.loword(str_pt)
    ldx #$0000
    lda B_BY
    bne @pay                    ; his mistake
    lda B_KIND
    cmp #K_SMASH
    bne @nsm
    ldy #.loword(str_wsm)
    ldx #70
    lda B_JUMP
    beq @pay
    ldy #.loword(str_wjs)
    ldx #120
    bra @pay
@nsm:
    cmp #K_DROP
    bne @ndr
    ldy #.loword(str_wdr)
    ldx #70
    bra @pay
@ndr:
    cmp #K_DRIVE
    bne @pay
    ldy #.loword(str_wdv)
    ldx #50
@pay:
    lda FOX                     ; (yours, and he'd gone the other way for it)
    beq @plain
    lda B_BY
    bne @plain
    ldy #.loword(str_fox)
    inc FOXED
@plain:
    stx tmp1
    lda R_KINDS                 ; and 40 for every other kind of shot that went into it
    ldx #$0000
@kind:
    lsr a
    bcc @k0
    inx
@k0:
    cmp #$00
    bne @kind
    A16
    txa
    beq @k1
    dec a
@k1:
    asl a
    asl a
    asl a
    sta tmp2
    asl a
    asl a
    clc
    adc tmp2
    adc tmp1
    sta tmp1
    clc
    adc W_STY+2
    sta W_STY+2
    lda tmp0
    clc
    adc tmp1
    sta tmp0
    ; the BUZZ on top of all of it
    jsr mult                    ; halves extra: 0, 1, 2
    beq @nob
    cmp #$0002
    beq @full
    lda tmp0
    lsr a
    bra @b
@full:
    lda tmp0
@b:
    sta tmp1
    clc
    adc W_STY+4
    sta W_STY+4
    lda tmp0
    clc
    adc tmp1
    sta tmp0
@nob:
    lda tmp0
    sta N_VAL
    clc
    adc W_PTS
    sta W_PTS
    sty ptr0
    A8
    phk
    pla
    sta ptr0+2
    lda #TP_YELLOW
    ldy #78
    jsr say
    ; Gord: gets better, and has reasons
    lda I_LV
    cmp #7
    bcs @lv
    inc I_LV
@lv:
    ldx #$0002
    lda A_ST+2
    beq @shr
    cmp #S_ACT
    beq @ex                     ; already on the floor
@shr:
    lda #ACT_SHRUG
    jsr act
@ex:
    lda I_LINE
    inc a
    cmp #excuse_n
    bcc @li
    lda #$00
@li:
    sta I_LINE
    asl a
    TAXB
    ldy excuses,x
    ; falls through

; his line, under the callout, in his own colour (a beat after it: rally)
gord_says:
    sty GLINE
    rts
; ...or right now
gord_now:
    sty GLINE
gord_talks:
    ldy GLINE
    sty ptr0
    phk
    pla
    sta ptr0+2
    ldy #$0000
    jsr copy_text
    lda #$00
    sta TBUF,y
    phx
    LDPTR0 TBUF
    ldx #(GORD_ROW*32)
    lda #($20 | (TP_CYAN << 2))
    jsl txt_strip
    plx
    lda #84
    sta POP2_T
    rts

; the BUZZ is over, now. Y = why. Keeps X
buzz_off:
    A16
    jsr mult
    stz BUZZ
    beq @no
    cmp #$0002
    bcc @small
    lda #OOF
    sta OOF_T
@small:
    A8
    sty ptr0
    phk
    pla
    sta ptr0+2
    phx
    stz N_VAL
    stz N_VAL+1
    SND SFX_POP
    lda #TP_ORANGE              ; (the BUZZ's own colour)
    ldy #80
    jsr say
    plx
    rts
@no:
    A8
    rts

; A16 -> A = 0, 1, 2: the BUZZ level (Z set for none)
mult:
    .a16
    lda BUZZ
    cmp #BZ_2
    bcs @two
    cmp #BZ_1
    bcs @one
    lda #$0000
    rts
@one:
    lda #$0001
    rts
@two:
    lda #$0002
    rts
    .a8

; pay for a feat: tmp0 points into style source Y (x2); the next SAY shows them
feat:
    A16
    lda tmp0
    sta N_VAL
    clc
    adc W_STY,y
    sta W_STY,y
    lda tmp0
    clc
    adc W_PTS
    sta W_PTS
    A8
    rts

; ------------------------------------------------------------------ actors
; AX, AY = where actor X's feet are on screen (keeps X)
actor_xy:
    A16
    lda A_D,x
    xba
    and #$00FF
    cpx #$0000
    bne @o
    eor #$FFFF
    sec
    adc #NET_X
    bra @s
@o:
    clc
    adc #NET_X
@s:
    sta AX
    lda A_H,x
    xba
    and #$00FF
    eor #$FFFF
    sec
    adc #GROUND_Y
    sta AY
    A8
    rts

; start a canned act: X actor, A which
act:
    sta A_ACT,x
    lda #S_ACT
    sta A_ST,x
    stz A_T,x
    stz A_SW,x
    A16
    stz A_V,x
    A8
    rts

actor:
    lda A_ST,x
    cmp #S_ACT
    bne @n3
    jmp do_act
@n3:
    cmp #S_DIVE
    bne @n1
    jmp do_dive
@n1:
    cmp #S_SIP
    bne @free
    jsr do_sip
    jmp @move
@free:
    ; a dive: the same way twice, quickly, with something coming at you
    lda A_TAP,x
    beq @tp
    dec A_TAP,x
@tp:
    A16
    lda A_NEW,x
    and #(PAD_LEFT | PAD_RIGHT)
    beq @notap
    ldy A_TAP,x
    beq @first
    cmp A_TAPD,x
    bne @first
    ldy R_ST
    cpy #R_PLAY
    bne @first
    cpx B_BY
    beq @first
    A8
    ldy #46
    jsr lunge_check
    bcc @nodive
    jmp dive
@nodive:
    A16
    lda A_NEW,x
    and #(PAD_LEFT | PAD_RIGHT)
@first:
    .a16
    sta A_TAPD,x
    lda #13
    sta A_TAP,x
@notap:
    ; jump: UP or B
    lda A_NEW,x
    and #(PAD_UP | PAD_B)
    beq @nj
    lda A_H,x
    ora A_VH,x
    ora A_SW,x
    bne @nj
    ldy A_CR-1,x
    cpy #$0100
    bcs @nj
    A8
    lda #4                      ; knees first
    sta A_CR,x
    lda #5
    sta A_LAND,x
    A16
@nj:
    A8
    lda A_CR,x
    beq @nc
    dec a
    sta A_CR,x
    bne @nc
    SND SFX_JUMP
    lda #Q_PUFF
    jsr feet_dust
    A16
    lda #$0318
    sta A_VH,x
    A8
@nc:
    A16
    ; swing
    lda A_NEW,x
    and #PAD_A
    beq @ns
    lda A_SW,x
    bne @ns
    A8
    jsr swing
    A16
    lda A_ST,x
    cmp #S_DIVE
    bne @ns
    A8
    rts
@ns:
    .a16
    ; sip: feet on the ground, hands free, something in the can
    lda A_NEW,x
    and #(PAD_X | PAD_Y)
    beq @nx
    lda A_H,x
    ora A_SW,x
    bne @nx
    cpx #$0000
    bne @go
    lda BEER
    beq @nx
@go:
    lda #S_SIP
    sta A_ST,x
    stz A_T,x
@nx:
    A8
    jsr swing_run
@move:
    jsr walk
    jsr jump
    jmp pose

; A new swing: which one depends on where the birdie will be in three frames
swing:
    lda #$01
    sta A_SW,x
    stz A_HIT,x
    SND SFX_WHOOSH
    lda R_ST
    cmp #R_SERVE
    bne @play
    lda #$01
    sta A_SK,x
    rts
@play:
    jsr rel3
    ; can't reach it standing up? throw yourself at it
    lda R_ST
    cmp #R_PLAY
    bne @kind
    lda B_ON
    cmp #$01
    bne @kind
    cpx B_BY
    beq @kind
    ldy #28
    jsr lunge_check
    bcc @kind
    jmp dive
@kind:
    A16
    lda A_H,x
    beq @gnd
    lda #$0002
    bra @k
@gnd:
    lda A_PAD,x                 ; back held, and it's behind you, and low
    and #PAD_LEFT
    beq @fr
    lda C_DX
    bpl @fr
    cmp #($10000 - 12)
    bcs @fr
    lda C_DH
    bmi @legs
    cmp #38
    bcs @over
@legs:
    lda #$0003
    bra @k
@fr:
    lda C_DH
    bmi @un
    cmp #38
    bcs @over
@un:
    lda #$0001
    bra @k
@over:
    lda #$0000
@k:
    sta A_SK,x
    A8
    rts

; carry set (A = way) if the birdie lands within Y frames, just out of reach of
; X, on the side X is leaning
lunge_check:
    A16
    sty tmp2
    lda P_ON
    bne @no
    lda P_TG
    sec
    sbc B_AGE
    bmi @no
    cmp tmp2
    bcs @no
    lda A_H,x
    bne @no
    ; how far ahead of the feet it lands
    lda B_LAND
    jsr ahead
    bmi @back
    cmp #44
    bcc @no
    cmp #92
    bcs @no
    lda A_PAD,x
    and #PAD_RIGHT
    beq @no
    A8
    lda #$00
    sec
    rts
@back:
    .a16
    cmp #($10000 - 38)
    bcs @no
    cmp #($10000 - 84)
    bcc @no
    lda A_PAD,x
    and #PAD_LEFT
    beq @no
    A8
    lda #$01
    sec
    rts
@no:
    .a16
    A8
    clc
    rts

; A16: A = screen px -> A = px ahead of actor X's feet (toward the net +)
ahead:
    .a16
    sec
    sbc #NET_X
    sta tmp0
    lda A_D,x
    xba
    and #$00FF
    cpx #$0000
    bne @o
    clc
    adc tmp0
    rts
@o:
    sec
    sbc tmp0
    rts
    .a8

; C_DX, C_DH: the birdie from actor X's feet (+ ahead, + up), now or in 3 frames
rel:
    A16
    lda B_X
    xba
    and #$00FF
    jsr ahead
    sta C_DX
    lda B_H
    bra rel_h
rel3:
    A16
    lda B_VX
    asl a
    clc
    adc B_VX
    clc
    adc B_X
    xba
    and #$00FF
    jsr ahead
    sta C_DX
    lda B_VY
    asl a
    clc
    adc B_VY
    clc
    adc B_H
rel_h:
    .a16
    sec
    sbc A_H,x
    jsr hi_signed
    sta C_DH
    A8
    rts

; A16 8.8 signed -> px, signed
hi_signed:
    .a16
    xba
    and #$00FF
    cmp #$00E0                  ; (nothing flies higher than this: below ground)
    bcc @p
    ora #$FF00
@p:
    rts
    .a8

; C_DX / C_DH become the miss from the middle of the ring. Carry set if
; actor X can touch it at all, and C_Q = how well
reach:
    A16
    lda C_DH
    cmp #38
    bmi @under
    ldy #OV_X
    sec
    sbc #OV_H
    bra @h
@under:
    ldy #UN_X
    sec
    sbc #UN_H
@h:
    sta C_DH
    sty tmp0
    lda C_DX
    sec
    sbc tmp0
    sta C_DX
    cpx #$0000
    bne @c
    sec                         ; the ring sways, and goes in with your arm: only yours
    sbc SWX
    sta C_DX
    lda LEAN
    xba
    and #$00FF
    eor #$FFFF
    sec
    adc C_DX
    sta C_DX
    lda C_DH
    sec
    sbc SWH
    sta C_DH
    lda C_DX
@c:
    jsr abs16
    cmp #28
    bcs @no
    sta tmp0
    lda C_DH
    jsr abs16
    cmp #27
    bcs @no
    sta tmp1
    cmp #12
    bcs @notp
    lda tmp0
    cmp #14
    bcs @notp
    lda #$0000
    bra @yes
@notp:
    lda tmp1
    cmp #18
    bcs @off
    lda tmp0
    cmp #20
    lda #$0001
    bcc @yes
    lda #$0004
    bra @yes
@off:
    lda C_DH
    bmi @late
    lda #$0002
    bra @yes
@late:
    lda #$0003
@yes:
    sta C_Q
    A8
    sec
    rts
@no:
    A8
    clc
    rts

abs16:
    .a16
    cmp #$8000
    bcc @p
    eor #$FFFF
    inc a
@p:
    rts
    .a8

; a swing in progress: serve, or meet the birdie
swing_run:
    lda A_SW,x
    bne @on
    rts
@on:
    inc a
    sta A_SW,x
    cmp #19
    bcc @live
    ldy A_HIT-1,x               ; (high byte: it met something)
    cpy #$0100
    bcs @done
    cmp #38                     ; nothing but air: that takes some getting back from
    bcs @done
    cmp #19
    bne @x0
    cpx #$0000
    bne @x0
    lda R_ST
    cmp #R_PLAY
    bne @x0
    lda #WILD                   ; ...and some of the beer goes with it
    jmp slop
@done:
    stz A_SW,x
@x0:
    rts
@live:
    lda A_HIT,x
    bne @x
    lda R_ST
    cmp #R_SERVE
    bne @play
    cpx R_SRV
    bne @x
    lda A_SW,x
    cmp #SRV_T
    bne @x
    jmp serve
@play:
    cmp #R_PLAY
    bne @x
    lda B_ON
    cmp #$01
    bne @x
    cpx B_BY
    beq @x
    lda A_SW,x
    cmp #4
    bcc @x
    cmp #11
    bcs @x
    ; it has to be on your side
    A16
    lda B_X
    xba
    and #$00FF
    sec
    sbc #NET_X
    cpx #$0000
    beq @mine
    eor #$FFFF
    inc a
@mine:
    cmp #$8000
    A8
    bcc @x
    jsr rel
    lda A_SK,x
    cmp #3
    bne @norm
    ; between the legs: behind you, low
    A16
    lda C_DX
    cmp #($10000 - 38)
    bcc @no
    lda C_DH
    cmp #40
    bcs @no
    lda #$0001
    sta C_Q
    A8
    jmp stroke
@no:
    A8
@x:
    rts
@norm:
    jsr reach
    bcc @x
    jmp stroke

serve:
    lda #4                      ; (from here it's an underhand swing like any other)
    sta A_SW,x
    cpx #$0000
    bne @his
    lda TUT
    ora #$01
    sta TUT
@his:
    A16                         ; off the racket at knee height
    lda A_H,x
    clc
    adc #(28*256)
    sta B_H
    A8
    lda #R_PLAY
    sta R_ST
    lda #$01
    sta C_Q
    sta B_ON
    stz B_MOON
    lda #K_CLEAR
    sta L_KIND
    lda #84
    sta L_T
    cpx #$0000
    beq @pad
    lda HUMAN2
    bne @pad
    jsr ev_rand                 ; Gord serves long or short, never at you
    and #$1F
    clc
    adc #82
    sta L_T
    jsr ev_rand
    cmp #90
    bcs @go
    lda #40
    sta L_T
    bra @go
@pad:
    A16
    lda A_PAD,x
    bit #PAD_LEFT
    beq @f
    A8
    lda #34
    sta L_T
    bra @go
@f:
    .a16
    bit #PAD_RIGHT
    A8
    beq @go
    lda #K_DRIVE
    sta L_KIND
@go:
    jmp struck

; the racket meets the birdie: pick the shot
stroke:
    stz B_MOON
    cpx #$0000
    beq @pad
    lda HUMAN2
    bne @pad
    ; Gord made his mind up as he swung
    lda I_KIND
    sta L_KIND
    lda I_T
    sta L_T
    lda #$01
    sta C_Q
    lda L_KIND
    cmp #K_SMASH
    bne @go
    lda B_H+1
    cmp #SMASH_H
    bcs @go
    lda #K_DRIVE
    sta L_KIND
@go:
    jmp struck
@pad:
    lda A_SK,x
    cmp #3
    bne @nl
    lda #K_CLEAR
    sta L_KIND
    lda #96
    sta L_T
    cpx #$0000
    bne @go
    FEAT 80
    jsl trick_seen
    SND SFX_CHEER
    SAY TP_PINK, 70, str_legs
    jmp struck
@nl:
    A16
    lda A_PAD,x
    bit #PAD_RIGHT
    bne @fwd
    bit #PAD_LEFT
    bne @back
    A8
    lda #K_CLEAR
    bra @k
@back:
    A8
    lda #K_DROP
    bra @k
@fwd:
    A8
    lda B_H+1
    cmp #SMASH_H
    lda #K_DRIVE
    bcc @k
    lda C_Q
    cmp #2
    lda #K_DRIVE
    bcs @k                      ; mistimed: no smash, just a push
    lda #K_SMASH
@k:
    sta L_KIND
    asl a
    asl a
    clc
    adc L_KIND
    clc
    adc C_Q                     ; kind x 5 + quality
    TAYB
    lda targets,y
    sta L_T
    cpx #$0000
    bne @struck
    ; words for it
    lda C_Q
    beq @perf
    cmp #1
    beq @struck
    cmp #2
    beq @early
    cmp #3
    beq @late
    SAY TP_WHITE, 30, str_str
    bra @jog
@struck:
    jmp struck
@early:
    SAY TP_WHITE, 30, str_early
    bra @jog
@late:
    SAY TP_WHITE, 30, str_late
@jog:
    lda #4                      ; caught it badly: the can feels it too
    jsr slop
    jmp struck
@perf:
    lda A_H+1
    beq @grnd
    lda L_KIND
    cmp #K_CLEAR
    bne @grnd
    inc B_MOON
@grnd:
    A16                         ; 25, 35 or 45 with the BUZZ
    jsr mult
    asl a
    sta tmp0
    asl a
    asl a
    clc
    adc tmp0
    adc #25
    sta tmp0
    A8
    jsr expected                ; the one he's waiting for isn't worth much
    bcc @new
    lda #10
    sta tmp0
@new:
    ldy #2
    jsr feat
    lda L_KIND
    asl a
    TAYB
    lda perf_s,y
    sta ptr0
    lda perf_s+1,y
    sta ptr0+1
    phk
    pla
    sta ptr0+2
    phx
    lda #TP_YELLOW
    ldy #44
    jsr say
    plx
    jmp struck

; the birdie meets the middle of the racket, wherever this picture has it
on_strings:
    phx
    jsr actor_xy
    plx
    ; which way he's facing
    txa
    lsr a
    sta tmp0
    ldy #$0004
    lda A_ST,x
    cmp #S_DIVE
    bne @nd
    lda A_DIR,x
    eor tmp0
    sta tmp0
    lda A_T,x                   ; (reaching, then arched)
    cmp #9
    bcc @y
    iny
    bra @y
@nd:
    dey
    lda A_SK,x
    cmp #3
    beq @y
    dey
    cmp #1
    beq @y
    dey
    lda A_H+1,x
    bne @y
    dey
@y:
    lda str_x,y
    sta tmp1
    lda tmp0
    beq @r
    lda tmp1
    eor #$FF
    inc a
    sta tmp1
@r:
    lda AX
    clc
    adc tmp1
    ; (never through the net)
    cpx #$0000
    bne @o
    cmp #(NET_X - 4)
    bcc @x
    lda #(NET_X - 4)
    bra @x
@o:
    cmp #(NET_X + 5)
    bcs @x
    lda #(NET_X + 5)
@x:
    sta SNAP_X
    lda str_h,y
    clc
    adc A_H+1,x
    sta SNAP_H
    ; overhead it really leaves from there. From down low it'd leave through the
    ; net, so that's only for the picture, while everything stands still
    cpy #$0002
    bcs @low
    sta B_H+1
    lda SNAP_X
    cpx #$0000
    bne @bx
    clc                         ; (from as far over as you were reaching)
    adc LEAN+1
    cmp #(NET_X - 4)
    bcc @bx
    lda #(NET_X - 4)
@bx:
    sta B_X+1
@low:
    rts
;            over  jump under legs dive
str_x: .byte 21,   25,  31,   $F2, 42, 43
str_h: .byte 63,   59,  20,   6,   30, 13

; L_KIND, L_T, C_Q decided: off it goes
struck:
    lda #$01
    sta A_HIT,x
    jsr on_strings
    stz B_JUMP
    stz B_PERF
    stz B_NET
    lda C_Q
    bne @np
    inc B_PERF
@np:
    jsr launch
    lda L_KIND
    cmp #K_SMASH
    bne @fl
    lda A_H+1,x
    beq @fl
    inc B_JUMP
@fl:
    stx B_BY
    A16
    stz B_AGE
    inc R_HITS
    A8
    ; bits and pieces fly off it
    jsr birdie_px
    lda SNAP_X                  ; (off the strings, that is)
    sta tmp0
    lda L_KIND
    cmp #K_SMASH
    beq @hard
    lda C_Q
    beq @hard
    lda #Q_FEATH
    jsr emit
    bra @who
@hard:
    lda #4
    sta HSTOP
    lda #Q_BANG
    jsr emit
    lda L_KIND
    cmp #K_SMASH
    bne @who
    lda #5
    sta HSTOP
    lda #10
    sta SHAKE
@who:
    SND SFX_THWACK
    cpx #$0000
    beq @mine
    lda #1
    sta P2_HIT
    stz SIPPED
    SND SFX_BELL                ; a frying pan does not only go thwack
    lda L_KIND
    cmp #K_SMASH
    bne @x
    SAY TP_ORANGE, 30, str_gsm
@x:
    rts
@mine:
    inc R_MINE
    lda R_HITS                  ; (a serve doesn't count)
    cmp #2
    bcs @rally
    jsr ai_think
    bra @said
@rally:
    lda TUT
    ora #$02
    sta TUT
    phx
    lda L_KIND
    TAXB
    lda R_KINDS
    ora kind_bit,x
    sta R_KINDS
    plx
    jsr ai_think
    jsr learn
    lda R_MINE                  ; from the third time over the net it pays by the hit, win or lose
    cmp #3
    bcc @said
    lda KNEW                    ; (not for feeding him what he wants)
    bne @said
    A16
    lda W_STY
    clc
    adc #25
    sta W_STY
    lda W_PTS
    clc
    adc #25
    sta W_PTS
    A8
@said:
    lda L_KIND
    cmp #K_SMASH
    bne @x
    SND SFX_WHOOSH
    lda SIPPED
    beq @plain
    stz SIPPED
    ldy #100
    lda SNS
    beq @fresh
    ldy #10
@fresh:
    inc SNS
    sty tmp0
    ldy #6
    jsr feat
    jsl trick_seen
    SAY TP_PINK, 70, str_sipsm
    rts
@plain:
    lda C_Q
    jeq @x                      ; (it's had its PERFECT)
    lda B_JUMP
    bne @j
    SAY TP_YELLOW, 40, str_smash
    rts
@j:
    SAY TP_YELLOW, 40, str_jsm
    rts

kind_bit: .byte 1, 2, 4, 8

; landing spots beyond the net: clear, drop, drive, smash x perfect, good, early, late, stretch
targets:
    .byte 104, 92, 62, 58, 70
    .byte 20, 27, 46, 42, 36
    .byte 92, 82, 62, 66, 66
    .byte 34, 50, 60, 60, 60

; B_VX, B_VY, B_LAND from L_KIND, L_T and where the birdie is (X = who)
launch:
    A16
    lda B_X
    xba
    and #$00FF
    sec
    sbc #NET_X
    jsr abs16
    sta L_D                     ; its distance from the net
    lda B_H
    bpl @hp
    lda #$0000
@hp:
    xba
    and #$00FF
    lsr a
    lsr a
    lsr a
    cmp #SHOT_H
    bcc @h
    lda #(SHOT_H - 1)
@h:
    asl a
    asl a
    sta tmp0
    asl a
    asl a
    asl a
    sec
    sbc tmp0                    ; x 28
    sta L_IX
@again:
    lda L_D
    clc
    adc L_T
    sec
    sbc #20
    bpl @jp
    lda #$0000
@jp:
    lsr a
    lsr a
    lsr a
    cmp #SHOT_D
    bcc @j
    lda #(SHOT_D - 1)
@j:
    sta L_J
    clc
    adc L_IX
    tay
    lda L_KIND
    cmp #K_SMASH
    bne @ok
    ; a smash has to clear the tape: aim longer until it does
    lda badm_reach,y
    and #$00FF
    cmp L_D
    bcs @ok
    lda L_T
    clc
    adc #8
    sta L_T
    cmp #106
    bcc @again
    lda #K_DRIVE
    sta L_KIND
    lda #84
    sta L_T
    bra @again
@ok:
    ; kind x 392 entries, 4 bytes each
    sty tmp0
    ldy L_KIND
    beq @k0
    lda tmp0
@km:
    clc
    adc #(SHOT_H*SHOT_D)
    dey
    bne @km
    sta tmp0
@k0:
    lda tmp0
    asl a
    asl a
    tay
    lda badm_shots+2,y
    sta B_VY
    lda L_J
    asl a
    asl a
    asl a
    clc
    adc #24
    sta tmp1
    lda badm_shots,y
    cpx #$0000
    beq @right
    eor #$FFFF
    inc a
    sta B_VX
    lda tmp1
    eor #$FFFF
    inc a
    sta tmp1
    bra @land
@right:
    sta B_VX
@land:
    lda B_X
    xba
    and #$00FF
    clc
    adc tmp1
    sta B_LAND
    lda L_KIND
    sta B_KIND
    ; mistimed low: it may not get over
    lda C_Q
    cmp #3
    bne @moon
    lda L_KIND
    beq @moon
    lda B_VY
    bmi @moon
    lsr a
    sta tmp0
    lsr a
    clc
    adc tmp0
    sta B_VY
@moon:
    lda B_MOON
    beq @fly
    lda B_VY                    ; a jumping, perfect clear goes to the moon
    lsr a
    lsr a
    clc
    adc B_VY
    sta B_VY
@fly:
    stz P_N
    A8
    jmp predict

; ------------------------------------------------------------------ on foot
walk:
    A16
    lda A_SPD,x
    sta tmp0
    ldy A_ST,x
    cpy #S_SIP
    bne @nsip
    lsr a
    sta tmp0
    lsr a
    lsr a
    clc
    adc tmp0
    sta tmp0                    ; sipping: a bit over half speed
@nsip:
    lda A_SW,x
    beq @nsw
    lsr tmp0
@nsw:
    lda A_PAD,x
    bit #PAD_RIGHT
    bne @fwd
    bit #PAD_LEFT
    bne @go
    stz tmp0
    bra @go
@fwd:
    lda tmp0
    eor #$FFFF
    inc a
    sta tmp0
@go:
    ; the beer walks too
    cpx #$0000
    bne @ns
    lda SWX
    asl a
    asl a
    asl a
    asl a
    clc
    adc tmp0
    sta tmp0
@ns:
    ; accelerate toward it (with a BUZZ: when you're good and ready)
    lda #$0040
    ldy A_H,x
    beq @acc
    lda #$0010
    bra @acc2
@acc:
    cpx #$0000
    bne @acc2
    jsr mult
    asl a
    tay
    lda turns,y
@acc2:
    sta tmp1
    lda tmp0
    sec
    sbc A_V,x
    beq @at
    bmi @less
    cmp tmp1
    bcc @snap
    lda A_V,x
    clc
    adc tmp1
    bra @set
@less:
    eor #$FFFF
    inc a
    cmp tmp1
    bcc @snap
    lda A_V,x
    sec
    sbc tmp1
    bra @set
@snap:
    lda tmp0
@set:
    sta A_V,x
@at:
    jsr move_d
    ; the run cycle, backwards when backpedalling
    lda A_V,x
    beq @x
    eor #$FFFF
    inc a
    clc
    adc A_AN,x
    bpl @ap                     ; (0 to 42 px, round and round)
    clc
    adc #(42*256)
@ap:
    cmp #(42*256)
    bcc @an
    sbc #(42*256)
@an:
    sta A_AN,x
    ; full tilt slops the can
    cpx #$0000
    bne @x
    lda A_V,x
    jsr abs16
    cmp #$0170
    bcc @calm
    lda A_RUNT
    inc a
    sta A_RUNT
    cmp #16
    bcc @x
    stz A_RUNT
    A8
    lda #2
    jmp slop
@calm:
    .a16
    stz A_RUNT
@x:
    A8
    rts

turns: .word $0040, $0028, $0014
; A16: A_D += A_V, kept on this side of the net and out of the bush. You stop
; where the racket would go through the net; push on, and you reach instead
move_d:
    .a16
    ldy #(NEAR_O*256)
    cpx #$0000
    bne @lim
    ldy A_ST
    cpy #S_DIVE
    beq @dive
    lda A_V
    beq @walk
    bmi @walk
    asl a                       ; backing off: the arm comes in first
    adc A_V
    sta tmp1
    lda LEAN
    sec
    sbc tmp1
    bcs @in
    lda #$0000
@in:
    sta LEAN
@walk:
    lda A_D
    clc
    adc A_V
    cmp #(NEAR_P*256)
    bcs @n
    sta tmp1
    lda #(NEAR_P*256)
    sta A_D
    sec
    sbc tmp1
    clc
    adc LEAN
    cmp #(LEAN_MAX*256)
    bcc @over
    lda #(LEAN_MAX*256)
    stz A_V
@over:
    sta LEAN
    rts
@dive:
    stz LEAN
    ldy #(NEAR_D*256)
@lim:
    sty tmp1
    lda A_D,x
    clc
    adc A_V,x
    cmp tmp1
    bcs @n
    lda A_D,x                   ; already nearer (he threw himself at it from there):
    adc #$0200                  ; it gives, and hands him back
    cmp tmp1
    bcc @hit
    lda tmp1
    bra @hit
@n:
    cmp #(116*256)
    bcc @s
    lda #(116*256)
@hit:
    stz A_V,x
@s:
    sta A_D,x
    rts
    .a8

jump:
    A16
    lda A_H,x
    ora A_VH,x
    beq @x
    lda A_VH,x
    sec
    sbc #$0026
    sta A_VH,x
    clc
    adc A_H,x
    sta A_H,x
    bpl @x
    stz A_H,x
    stz A_VH,x
    A8
    lda #6
    sta A_LAND,x
    SND SFX_STEP
    lda #Q_PUFF
    jsr feet_dust
    lda #6
    jmp slop
@x:
    A8
    rts

; dust at actor X's feet, A = kind
feet_dust:
    pha
    jsr actor_xy
    A16
    lda AX
    sta tmp0
    lda #(GROUND_Y - 3)
    sta tmp1
    stz tmp2
    lda #$FFC0
    sta tmp3
    A8
    pla
    jmp emit

; the first few times it costs you: what does it
why_spill:
    lda SPILLN
    cmp #3
    bcs @x
    lda POP_T
    beq @go
    lda CO_ID                   ; (something better's up)
    beq @x
@go:
    inc SPILLN
    SAY TP_ORANGE, 90, str_c_spill
@x:
    rts

; beer leaves the can: A = how much (yours is measured; Gord's is his business)
slop:
    cpx #$0000
    bne @show
    A16
    and #$00FF
    sta tmp0
    jsr mult                    ; one steadies the hand. With a big BUZZ it goes everywhere
    beq @sober
    lsr a
    bne @big
    lsr tmp0
    bra @sober
@big:
    lda tmp0
    asl a
    adc tmp0
    sta tmp0
@sober:
    lda BEER
    jeq @dry
    sec
    sbc tmp0
    bcs @some
    lda BEER
    sta tmp0
    lda #$0000
@some:
    sta BEER
    lda SPILL
    clc
    adc tmp0
    sta SPILL
    lda BEER
    A8
    bne @show
    stz N_DRUNK
    jsr empty
@show:
    cpx #$0000
    bne @beer
    A16                         ; ten points an ounce, while you've any to lose
@oz:
    lda SPILL
    sec
    sbc SPILLC
    cmp #15
    bcc @paid
    lda SPILLC
    adc #14                     ; (carry's set)
    sta SPILLC
    A8
    ldy #.loword(str_bspill)
    jsr buzz_off
    A16
    lda W_PTS
    sec
    sbc PEN
    cmp #10
    bcc @oz
    lda PEN
    adc #9
    sta PEN
    A8
    jsr can_px
    A16
    lda SPILLC                  ; (several at once: one above the other)
    and #$0003
    asl a
    asl a
    asl a
    eor #$FFFF
    sec
    adc tmp1
    sec
    sbc #10
    sta tmp1
    stz tmp2
    lda #$FF90
    sta tmp3
    A8
    lda #Q_M10
    jsr emit
    jsr why_spill
    A16
    jmp @oz
@paid:
    A8
@beer:
    jsr can_px
    A16
    lda A_V,x
    cpx #$0000
    bne @r
    eor #$FFFF
    inc a
@r:
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    cpx #$0000                  ; out over the back of the hand, never across his face
    bne @og
    sec
    sbc #$0060
    bra @ov
@og:
    clc
    adc #$0060
@ov:
    sta tmp2
    lda #$FE40
    sta tmp3
    A8
    lda #Q_DROP0
    jsr emit
    A16
    lda #$FF60
    sta tmp3
    A8
    lda #Q_DROP1
    jmp emit
@dry:
    A8
    rts

; tmp0, tmp1 = the top of the can in actor X's hand, whatever he's doing with it
can_px:
    jsr actor_xy
    jsr frame_of
    A16
    and #$00FF
    asl a
    cpx #$0000
    beq @t
    clc
    adc #(can_o - can_p)
@t:
    tay
    lda can_p,y
    and #$00FF
    cmp #$0080
    bcc @p
    ora #$FF00
@p:
    sta tmp0
    lda can_p+1,y
    and #$00FF
    sta tmp1
    A8
    lda A_ST,x                  ; (which way he's facing)
    cmp #S_DIVE
    bne @f
    lda A_DIR,x
    beq @f
    cpx #$0000
    beq @l
    bra @r
@f:
    cpx #$0000
    beq @r
@l:
    A16
    lda AX
    sec
    sbc tmp0
    bra @s
@r:
    A16
    lda AX
    clc
    adc tmp0
@s:
    .a16
    sta tmp0
    lda AY
    sec
    sbc tmp1
    sta tmp1
    A8
    rts

; ...as it's drawn: on the strings, for as long as the hit is held
birdie_at:
    jsr birdie_px
    lda HSTOP
    beq @x
    lda R_ST
    cmp #R_PLAY
    bne @x
    lda B_ON
    cmp #$01
    bne @x
    A16
    lda SNAP_X
    and #$00FF
    sta tmp0
    lda SNAP_H
    and #$00FF
    eor #$FFFF
    sec
    adc #GROUND_Y
    sta tmp1
    A8
@x:
    rts

birdie_px:
    A16
    lda B_X
    xba
    and #$00FF
    sta tmp0
    lda B_H
    jsr hi_signed
    eor #$FFFF
    sec
    adc #GROUND_Y
    sta tmp1
    stz tmp2
    stz tmp3
    A8
    rts

; ------------------------------------------------------------------ the dive
; A = way (0 forward, 1 back)
dive:
    sta A_DIR,x
    lda #S_DIVE
    sta A_ST,x
    stz A_T,x
    stz A_SW,x
    stz A_HIT,x
    stz A_TAP,x
    SND SFX_WHOOSH
    rts

do_dive:
    lda A_T,x
    inc a
    sta A_T,x
    cmp #4
    bcc @hold
    cmp #15
    bcc @air
    cmp #28
    bcc @slide
    cmp #38
    jcc @lie
    cmp #50
    jcc @up
    lda R_ST
    cmp #R_POINT
    bne @free
    lda #ACT_SAD
    cpx R_SRV
    bne @sad
    lda #ACT_CHEER
@sad:
    jmp act
@free:
    stz A_ST,x
    A16
    stz A_V,x
    A8
    jmp pose
@hold:
    lda #P_DIVE1
    ldy #$0200
    jmp @go
@air:
    ldy #P_DIVE2
    cmp #9
    bcc @a1
    iny
@a1:
    tya
    ldy #$0390
    jmp @go
@slide:
    cmp #15
    bne @s1
    SND SFX_CRASH
    lda #6
    sta SHAKE
@s1:
    ; gravel everywhere: a cloud along the whole length of him, and stones out of it
    lda A_T,x
    and #$03                    ; (more than this and there's too much on one line)
    cmp #$02
    bne @s2
    jsr actor_xy
    jsl rand
    A16
    and #$003F
    sec
    sbc #32
    clc
    adc AX
    sta tmp0
    lda #(GROUND_Y + 3)
    sta tmp1
    stz tmp2
    lda #$FF80
    sta tmp3
    A8
    lda #Q_PUFF
    jsr emit
    lda A_T,x
    and #$02
    beq @s2
    A16
    lda #$FE00
    sta tmp3
    A8
    lda #Q_SPECK
    jsr emit
@s2:
    ; how fast the slide still is
    lda #28
    sec
    sbc A_T,x
    A16
    and #$00FF
    asl a
    asl a
    asl a
    asl a
    asl a
    tay
    A8
    lda A_T,x
    lsr a
    lsr a
    and #$01
    clc
    adc #P_DIVE3
    bra @go
@lie:
    ; missed it: a good part of the can went with you
    cmp #28
    bne @l1
    lda A_HIT,x
    bne @l1
    lda #40
    jsr slop
@l1:
    lda A_T,x                   ; ...and up comes the head: did it go over?
    cmp #33
    lda #P_DIVE4
    adc #0
    ldy #$0000
    bra @go
@up:
    lda #P_GETUP
    ldy #$0000
@go:
    sta A_POSE,x
    A16
    tya
    ldy A_DIR,x
    bne @b
    eor #$FFFF
    inc a
@b:
    sta A_V,x
    ldy A_D,x
    jsr move_d
    A8
    ; all the way into the net: it catches him
    lda A_DIR,x
    bne @nonet
    cpy #(NEAR_D*256)
    beq @nonet
    ldy A_D,x
    cpy #(NEAR_D*256)
    bne @nonet
    lda #1
    sta NET_T
    stz NET_W
    SND SFX_THUNK
@nonet:
    ; the racket is out in front the whole way
    lda A_HIT,x
    jne @x
    lda A_T,x
    cmp #3
    jcc @x
    cmp #27
    bcs @x
    lda B_ON
    cmp #$01
    bne @x
    cpx B_BY
    beq @x
    jsr rel
    A16
    lda C_DX
    ldy A_DIR,x
    beq @f
    eor #$FFFF
    inc a
@f:
    clc
    adc #10
    cmp #64
    bcs @x
    lda C_DH
    clc
    adc #6
    cmp #46
    bcs @x
    ; got it. NOT A DROP
    A8
    lda #K_CLEAR
    sta L_KIND
    lda #78
    sta L_T
    lda #$01
    sta C_Q
    stz B_MOON
    cpx #$0000
    bne @hit
    FEAT 30
    SND SFX_CHEER
    SAY TP_YELLOW, 70, str_dive
@hit:
    jsr struck
    lda #6
    sta HSTOP
@x:
    A8
    rts

; ------------------------------------------------------------------ the sip
do_sip:
    lda A_T,x
    inc a
    sta A_T,x
    cmp #6
    bne @n
    SND SFX_SIP
@n:
    ; a swing beats a sip
    A16
    lda A_NEW,x
    and #PAD_A
    A8
    beq @go
    stz A_ST,x
    jsr swing
    lda #3
    jmp slop
@go:
    lda A_T,x
    cmp #SIP_T
    jcc @x
    stz A_ST,x
    cpx #$0000
    jne @x
    ; down it goes
    lda TUT
    ora #$08
    sta TUT
    lda R_ST
    cmp #R_PLAY
    jne @x                      ; (between points it's just manners)
    lda B_BY
    beq @away
    inc SIPPED
@away:
    A16
    lda OOF_T                   ; it's no help now: it only makes it last
    beq @well
    lda #OOF
    sta OOF_T
    lda BUZZ
    bra @bz
@well:
    lda BUZZ
    clc
    adc #SIP_BUZZ
    cmp #230
    bcc @bz
    lda #230
@bz:
    sta BUZZ
    lda BEER
    sec
    sbc #SIP_COST
    beq @emp
    bcs @left
@emp:
    stz BEER
    inc CANS
    A8
    ldy #30                     ; a can finished pays. A can on the gravel doesn't
    sty tmp0
    ldy #8
    jsr feat
    SAY TP_YELLOW, 50, str_dead
    lda #$01
    sta N_DRUNK
    jmp empty
@left:
    .a16
    sta BEER
    lda OOF_T
    beq @buzzed
    A8
    SAY TP_ORANGE, 50, str_nohelp
    rts
@buzzed:
    jsr mult
    A8
    beq @x
    cmp #2
    beq @two
    SAY TP_ORANGE, 36, str_b1
@x:
    rts
@two:
    SAY TP_ORANGE, 36, str_b2
    rts

; the can's dry: somebody will notice
empty:
    lda N_ST
    bne @x
    inc N_ST
    lda #54
    sta N_T
@x:
    rts

; ------------------------------------------------------------------ acting
do_act:
    lda A_T,x
    inc a
    beq @t
    sta A_T,x
@t:
    lda A_ACT,x
    asl a
    TAYB
    A16
    lda acts,y
    sta tmp0
    A8
    jmp (tmp0)
acts:
    .addr a_cheer, a_sad, a_whiff, a_shrug, a_toast

a_cheer:
    lda A_T,x
    and #$08
    beq @up
    lda #P_CHEER1
    bra @s
@up:
    lda #P_CHEER0
@s:
    sta A_POSE,x
    lda A_T,x
    and #$0F
    cmp #$08
    bne @h
    A16
    lda #$0140
    sta A_VH,x
    A8
@h:
    A16
    lda A_H,x
    ora A_VH,x
    beq @x
    lda A_VH,x
    sec
    sbc #$0030
    sta A_VH,x
    clc
    adc A_H,x
    sta A_H,x
    bpl @x
    stz A_H,x
    stz A_VH,x
@x:
    A8
    rts

a_sad:
a_shrug:
    lda A_T,x                   ; (the same slow two pictures: hanging head, or palms up)
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    and #$01
    clc
    adc #P_SAD
a_stand:
    sta A_POSE,x
    jmp jump

a_toast:
    lda A_T,x                   ; can up, a long one, aah
    lsr a
    lsr a
    lsr a
    lsr a
    and #$03
    TAYB
    lda toast,y
    bra a_stand
toast: .byte P_CHEER0, P_SIP1, P_SIP1, P_SIP3

; swings at nothing, goes all the way round, sits down in the gravel
a_whiff:
    lda A_T,x
    cmp #24
    beq @thud
    bcs @sit
    lsr a
    lsr a
    lsr a
    clc
    adc #P_WHIFF0
    sta A_POSE,x
    rts
@thud:
    SND SFX_CRASH
    lda #5
    sta SHAKE
    lda #Q_PUFF
    jsr feet_dust
    lda #0
    jsr slop
@sit:
    lda A_T,x
    lsr a
    lsr a
    lsr a
    lsr a
    and #$01
    clc
    adc #P_BUM0
    sta A_POSE,x
    lda A_T,x
    and #$0F
    bne @x
    jsr actor_xy                ; seeing stars
    A16
    lda AX
    sta tmp0
    lda #(GROUND_Y - 38)
    sta tmp1
    lda #$FF80
    sta tmp2
    lda #$FF40
    sta tmp3
    A8
    lda #Q_STAR
    jsr emit
@x:
    lda R_ST
    cmp #R_POINT
    bcs @r
    lda A_T,x
    cmp #64
    bcc @r
    stz A_ST,x
@r:
    rts

; ------------------------------------------------------------------ poses
pose:
    lda A_ST,x
    cmp #S_SIP
    bne @ns
    lda A_T,x
    ldy #P_SIP0
    cmp #5
    bcc @sp
    iny
    cmp #12
    bcc @sp
    iny
    cmp #20
    bcc @sp
    iny
@sp:
    tya
@set:
    sta A_POSE,x
@r:
    rts
@ns:
    cmp #S_FREE
    bne @r
    lda R_ST                    ; serving: the can out in front, the birdie on it
    bne @live
    cpx R_SRV
    bne @live
    lda A_H+1,x
    bne @live
    lda A_SW,x
    beq @wait
    TAYB
    lda srv_pose-1,y
    bra @set
@wait:
    A16
    lda A_V,x
    jsr abs16
    cmp #$0060
    A8
    bcs @live
    lda frame
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    and #$01
    clc
    adc #P_SRV0
    bra @set
@live:
    lda A_SW,x
    beq @nsw
    ; four stages of each swing
    ldy #$0000
    cmp #4
    bcc @st
    iny
    cmp #8
    bcc @st
    iny
    cmp #14
    bcc @st
    iny
@st:
    lda A_SK,x
    cmp #3
    beq @legs
    asl a
    asl a
    sty tmp0
    clc
    adc tmp0
    TAYB
    lda sw_pose,y
    bra @set
@legs:
    lda #P_LEGS
    bra @set
@nsw:
    A16
    lda A_H,x
    beq @gnd
    lda A_VH,x                  ; going up, coming down
    A8
    bmi @fall
    lda #P_JWIND
    jmp @set
@fall:
    lda #P_JFALL
    jmp @set
@gnd:
    A8
    lda A_LAND,x
    beq @up
    dec A_LAND,x
    lda #P_LAND
    jmp @set
@up:
    A16
    lda A_V,x
    jsr abs16
    cmp #$0060
    A8
    bcc @idle
    lda A_AN+1,x                ; six pictures to 42 px of ground: feet don't slide
    TAYB
    lda run_pose,y
    jmp @set
@idle:
    ; breathing, each at their own pace, and a blink now and then
    lda frame
    cpx #$0000
    beq @me
    clc
    adc #90
@me:
    cmp #7
    bcc @blink
    lsr a
    lsr a
    lsr a
    lsr a
    and #$03
    TAYB
    lda idles,y
    jmp @set
@blink:
    lda #P_IDLEB
    jmp @set
idles:
    .byte P_IDLE0, P_IDLE1, P_IDLE2, P_IDLE1
srv_pose:
    .byte P_SRV1, P_SRV1, P_SRV2, P_SRV2, P_SRV2, P_SRV2, P_SRV3, P_SRV3, P_SRV3
sw_pose:
    .byte P_OWIND, P_OHIT, P_OFOLL, P_OREC
    .byte P_UWIND, P_UHIT, P_UFOLL, P_OREC
    .byte P_JWIND, P_JHIT, P_JFOLL, P_JFALL
run_pose:
    .repeat 42, i
    .byte P_RUN1 + i/7
    .endrepeat

; ------------------------------------------------------------------ the birdie
; one frame of flight for S_X, S_H, S_VX, S_VY
bstep:
    A16
    lda S_VX
    jsr abs16
    sta tmp0
    lda S_VY
    jsr abs16
    sta tmp1
    cmp tmp0
    bcc @xm
    ldy tmp0                    ; |vy| is the bigger
    sty tmp1
    sta tmp0
@xm:
    lda tmp1
    lsr a
    lsr a
    sta tmp2
    lsr a
    clc
    adc tmp2
    clc
    adc tmp0                    ; ~ speed
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    cmp #127
    bcc @c
    lda #127
@c:
    sta tmp3
    lda S_VX
    jsr drag
    eor #$FFFF
    sec
    adc S_VX
    sta S_VX
    clc
    adc S_X
    sta S_X
    lda S_VY
    jsr drag
    eor #$FFFF
    sec
    adc S_VY
    sec
    sbc #GRAV
    sta S_VY
    clc
    adc S_H
    sta S_H
    A8
    rts
; A16 v -> (v x tmp3 >> 8) x 5/16
drag:
    .a16
    tay
    A8
    tya
    sta M7A
    A16
    tya
    xba
    A8
    sta M7A
    lda tmp3
    sta M7B
    A16
    lda MPYM
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    sta tmp4
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    clc
    adc tmp4
    rts
    .a8

; down, and one last hop out from under whoever's sitting there
hop:
    lda B_TT
    beq @x
    dec B_TT
    A16
    lda B_X
    clc
    adc B_VX
    sta B_X
    lda B_VY
    sec
    sbc #$001A
    sta B_VY
    clc
    adc B_H
    sta B_H
    lda B_TT
    and #$00FF
    bne @a
    stz B_H
@a:
    A8
@x:
    rts

; which way it hops: on the way it was going, or 34 px toward the net if
; there's somebody in the way
hop_off:
    lda #24
    sta B_TT
    A16
    lda #$0138
    sta B_VY
    lda B_VX
    asl a
    lda #$0050
    bcc @d
    lda #$FFB0
@d:
    sta B_VX
    A8
    ldx #$0002
@who:
    phx
    jsr actor_xy
    plx
    lda AX
    sec
    sbc B_X+1
    bcs @p
    eor #$FF
    inc a
@p:
    cmp #28
    bcs @no
    A16
    lda #$0170
    ldy B_X
    cpy #(NET_X*256)
    bcc @t
    lda #$FE90
@t:
    sta B_VX
    A8
@no:
    dex
    dex
    bpl @who
    rts

birdie:
    lda B_ON
    cmp #$03
    jeq in_tree
    cmp #$01
    beq @fly
    cmp #$02
    jeq hop
    rts
@fly:
    A16
    inc B_AGE
    ldx B_X
    stx S_X
    stx DTMP
    ldx B_H
    stx S_H
    ldx B_VX
    stx S_VX
    ldx B_VY
    stx S_VY
    A8
    jsr bstep
    A16
    ldx S_X
    stx B_X
    ldx S_H
    stx B_H
    ldx S_VX
    stx B_VX
    ldx S_VY
    stx B_VY
    ; a fast one leaves a trail
    lda B_VX
    jsr abs16
    cmp #$0400
    A8
    bcc @slow
    jsr birdie_px
    lda #Q_SPECK
    jsr emit
@slow:
    ; over the net, or into it
    lda DTMP+1
    eor B_X+1
    jpl @nonet
    A16
    lda B_H
    cmp #$E000                  ; (heights run past 128: only the very top is negative)
    bcs @net
    cmp #((NET_H - 4)*256)
    bcc @net
    cmp #((NET_H + 2)*256)
    bcs @clear
    ; the tape: up, over, and down like a dead moth
    lda B_VX
    jsr eighth
    sta B_VX
    lda #$0100
    sta B_VY
    A8
    lda #NET_TAPE
    jsr net_hit
    lda B_BY
    bne @tp
    FEAT 30
    SAY TP_PINK, 60, str_cord
@tp:
    SND SFX_TICK
    jsr repredict
    bra @nonet
@net:
    .a16
    A8
    lda #1
    jsr net_hit
    A16
    lda DTMP                    ; back where it was
    sta B_X
    lda B_VX
    jsr eighth
    eor #$FFFF
    inc a
    sta B_VX
    stz B_VY
    A8
    lda #$01
    sta B_NET
    SND SFX_THUNK
    jsr repredict
    bra @nonet
@clear:
    A8
@nonet:
    jsr hat_check
    jsr tree_check
    ; down?
    lda B_ON
    cmp #1
    bne @x
    A16
    lda B_H
    beq @down
    cmp #$E000                  ; (a little below the ground, not very high up)
    bcs @down
    A8
@x:
    rts
@down:
    .a16
    stz B_H
    A8
    lda #2
    sta B_ON
    SND SFX_THUNK
    jsr birdie_px
    lda #Q_PUFF
    jsr emit
    A16
    lda #$FF00
    sta tmp3
    A8
    lda #Q_FEATH
    jsr emit
    lda R_ST
    cmp #R_PLAY
    beq @side
    jmp hop_off
@side:
    ; whose side
    ldx #$0000
    lda B_X+1
    cmp #NET_X
    bcs @pt
    ldx #$0002
@pt:
    jsr point
    jmp hop_off

; A = where in net_seq to start: the net's been hit, the way the birdie's going
net_hit:
    sta NET_T
    stz NET_W
    lda B_VX+1
    bpl @x
    lda #2
    sta NET_W
@x:
    rts

; A16 / 8, signed
eighth:
    .a16
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    rts
    .a8

; fly the birdie ahead from where it is: its path has changed
repredict:
    ldx B_AGE
    stx P_N
predict:
    phx
    A16
    ldx B_X
    stx P_X
    ldx B_H
    stx P_H
    ldx B_VX
    stx P_VX
    ldx B_VY
    stx P_VY
    stz P_TOV
    stz P_TUN
    stz P_TG
    lda #$0001
    sta P_ON
    A8
    plx
    rts

; 11 frames of flight a frame, until it lands
pred_run:
    lda P_ON
    beq @idle
    lda B_AGE                   ; (the frame of the hit has enough to do)
    cmp #2
    bcs @on
@idle:
    rts
@on:
    A16
    ldx P_X
    stx S_X
    ldx P_H
    stx S_H
    ldx P_VX
    stx S_VX
    ldx P_VY
    stx S_VY
    lda #11
    sta DTMP
    A8
@l:
    jsr bstep
    A16
    inc P_N
    lda S_VY
    bpl @n
    ; coming down: through the overhead ring?
    lda P_TOV
    bne @un
    lda S_H
    cmp #((OV_H + 1)*256)
    bcs @n
    sec
    sbc S_VY
    cmp #((OV_H + 1)*256)
    bcc @un                     ; it was never that high
    lda P_N
    sta P_TOV
    lda S_X
    xba
    and #$00FF
    sta P_XOV
@un:
    lda P_TUN
    bne @gr
    lda S_H
    cmp #$E000
    bcs @u2
    cmp #((UN_H + 1)*256)
    bcs @n
@u2:
    lda P_N
    sta P_TUN
    lda S_X
    xba
    and #$00FF
    sta P_XUN
@gr:
    lda S_H
    beq @land
    cmp #$E000
    bcc @n
@land:
    lda P_N
    sta P_TG
    lda S_X
    xba
    and #$00FF
    sta B_LAND
    stz P_ON
    A8
    rts
@n:
    dec DTMP
    A8
    bne @l
    A16
    ldx S_X
    stx P_X
    ldx S_H
    stx P_H
    ldx S_VX
    stx P_VX
    ldx S_VY
    stx P_VY
    A8
    rts

; ------------------------------------------------------------------ tree, hat
; a moon ball that finds the tops of the maples stays there a while
tree_check:
    lda B_MOON
    beq @x
    lda TREED
    bne @x
    lda B_X+1
    cmp #202
    bcc @x
    lda B_H+1
    cmp #112
    bcc @x
    cmp #170
    bcs @x
    inc TREED
    lda #3
    sta B_ON
    lda #100
    sta B_TT
    lda #6
    sta SHAKE
    SND SFX_CRASH
    jsl trick_seen
    jsr leaves
    SAY TP_PINK, 90, str_tree
    ldx #$0002
    lda #ACT_SHRUG
    jsr act
@x:
    rts

in_tree:
    lda B_TT
    beq @fall
    dec B_TT
    cmp #60
    beq @kick
    cmp #30
    beq @kick
    rts
@kick:
    jsr leaves
    SND SFX_THUNK
    lda #5
    sta SHAKE
    rts
@fall:
    ; straight down onto Gord, who has gone to look up at it
    jsr leaves
    lda #$01
    sta B_ON
    stz B_MOON
    A16
    stz B_VX
    stz B_VY
    lda B_X
    xba
    and #$00FF
    sec
    sbc #NET_X
    xba
    sta A_D+2
    A8
    jsr repredict
    FEAT 100
    SAY TP_PINK, 80, str_tree2
    ldx #$0002
    lda #ACT_WHIFF
    jmp act

leaves:
    lda #5
    sta DTMP
@l:
    jsr birdie_px
    lda #40
    jsl rand_range
    A16
    and #$00FF
    sec
    sbc #20
    clc
    adc tmp0
    sta tmp0
    lda #$0010
    sta tmp3
    A8
    lda #Q_LEAF
    jsr emit
    dec DTMP
    bne @l
    rts

; a hard, flat one, hit just right, takes Len's hat with it
hat_check:
    lda HATOFF
    ora B_BY
    bne @x
    lda B_KIND
    cmp #K_DRIVE
    bcc @x
    lda B_PERF
    beq @x
    lda B_X+1
    cmp #(LEN_HX - 8)
    bcc @x
    cmp #(LEN_HX + 10)
    bcs @x
    lda B_H+1
    cmp #(GROUND_Y - LEN_HY + 1)
    bcc @x
    cmp #(GROUND_Y - LEN_HY + 13)
    bcs @x
    inc HATOFF
    ldx #(LEN_HX*256)
    stx HAT_PX
    ldx #((LEN_HY - 6)*256)
    stx HAT_PY
    ldx #$0100
    stx HAT_VX
    ldx #$FC80
    stx HAT_VY
    FEAT 80
    SND SFX_POP
    jsl trick_seen
    SAY TP_PINK, 70, str_hat
@x:
    rts

; up, off the big spruce, and down on the only one here who can carry it off
hat_run:
    lda HATOFF
    cmp #$01
    jne @x
    A16
    lda HAT_PX
    clc
    adc HAT_VX
    cmp #(238*256)
    bcc @in
    lda #$FE28
    sta HAT_VX
    lda #(238*256)
@in:
    cmp #(FLAM_HX*256)
    bcs @far
    stz HAT_VX
    lda #(FLAM_HX*256)
@far:
    sta HAT_PX
    lda HAT_VY
    clc
    adc #$0018
    bmi @v
    cmp #$0100
    bcc @v
    lda #$0100                  ; it floats down
@v:
    sta HAT_VY
    clc
    adc HAT_PY
    ldx HAT_VY                  ; coming down, it skims in at the height of the bird's head
    bmi @hy
    cmp #((FLAM_HY - 4)*256)
    bcc @hy
    lda #((FLAM_HY - 4)*256)
@hy:
    sta HAT_PY
    ldx HAT_VX
    bne @fly
    cmp #((FLAM_HY - 4)*256)
    A8
    bcc @x
    inc HATOFF
    SND SFX_GOOSE
    FEAT 40
    SAY TP_PINK, 70, str_flam
@x:
    rts
@fly:
    A8
    rts

; ------------------------------------------------------------------ the new can
can_run:
    lda N_ST
    bne @on
    rts
@on:
    cmp #2
    beq @air
    cmp #3
    jeq @lying
    ; on order
    dec N_T
    beq @throw
    lda N_T
    cmp #40
    bne @x
    SND SFX_CAN
    SAY TP_CYAN, 60, str_heads
@x:
    rts
@throw:
    inc N_ST
    ; down out of the tree to about where your racket is, 64 frames away
    ldx #$0000
    jsr actor_xy
    A16
    lda #((ANN_X + 8)*256)
    sta N_X
    lda #(ANN_H*256)
    sta N_H
    lda AX
    clc
    adc #OV_X
    sec
    sbc #(ANN_X + 8)
    asl a
    asl a                       ; px x 256 / 64
    sta N_VX
    lda #$0110
    sta N_VH
    A8
    SND SFX_WHOOSH
    rts
@air:
    A16
    lda N_X
    clc
    adc N_VX
    cmp #((NET_X - NEAR_P + 10)*256)
    bcc @inside
    lda #((NET_X - NEAR_P + 10)*256)        ; (never where you can't get at it)
@inside:
    sta N_X
    lda N_VH
    sec
    sbc #$000F
    sta N_VH
    clc
    adc N_H
    sta N_H
    jmi @bounce
    ; A anywhere near it: got it
    lda A_SW
    beq @far
    cmp #12
    bcs @far
    ldx #$0000
    lda N_X
    xba
    and #$00FF
    jsr ahead
    clc
    adc #26
    cmp #68
    bcs @far
    lda N_H
    sec
    sbc A_H
    xba
    and #$00FF
    cmp #92
    bcs @far
    A8
    SND SFX_CAN
    lda N_DRUNK                 ; (spill one and the next is only a beer)
    beq @spilt
    FEAT 50
    SAY TP_YELLOW, 70, str_caught
    bra @have
@spilt:
    SAY TP_YELLOW, 70, str_drink
@have:
    ldx #CAN_FULL
    bra @got
@far:
    A8
    rts
@bounce:
    .a16
    stz N_H
    A8
    inc N_ST
    SND SFX_CRASH
    jmp can_foam
@lying:
    lda frame
    and #$07
    bne @near
    jsr can_foam
@near:
    ldx #$0000
    A16
    lda A_H
    bne @far
    lda N_X
    xba
    and #$00FF
    jsr ahead
    clc
    adc #14
    cmp #28
    bcs @far
    A8
    SND SFX_CAN
    SAY TP_WHITE, 60, str_shook
    ldx #150
@got:
    stx BEER
    stz N_ST
    ldx #$0000
    jsr can_px
    bra foam_up

can_foam:
    A16
    lda N_X
    xba
    and #$00FF
    sta tmp0
    lda #(GROUND_Y - 10)
    sta tmp1
    A8
foam_up:
    A16
    stz tmp2
    lda #$FE80
    sta tmp3
    A8
    lda #Q_FOAM
    jmp emit

; ------------------------------------------------------------------ the buzz
; wears off a point every eight frames; until then the ring won't hold still
buzz_run:
    A16
    lda OOF_T
    beq @fine
    dec OOF_T
    inc SWPH
    A8
    bra @k
@fine:
    lda BUZZ
    jeq @none
    inc SWPH
    A8
    lda frame
    and #$07
    bne @k
    dec BUZZ
@k:
    lda SWPH
    asl a
    jsl sin8
    jsr sway
    .a16
    sta SWX
    A8
    lda SWPH
    asl a
    clc
    adc SWPH
    jsl sin8
    jsr sway
    .a16
    cmp #$8000
    ror a
    sta SWH
    ; a big one comes with hiccups. Each stops you dead and costs a drop or two
    jsr mult
    cmp #$0002
    A8
    bcc @sober
    lda R_ST
    cmp #R_PLAY
    bne @x
    lda A_ST
    ora A_SW
    ora A_H+1
    bne @x
    dec HIC_T
    bne @x
    jsr ev_rand
    and #$1F
    clc
    adc #56
    sta HIC_T
    A16
    stz A_V
    A8
    lda #7
    sta A_LAND
    SND SFX_JUMP
    lda POP_T
    bne @drip
    SAY TP_PINK, 26, str_hic
@drip:
    ldx #$0000
    lda #4
    jmp slop
@sober:
    lda #50
    sta HIC_T
@x:
    rts
@none:
    .a16
    stz SWX
    stz SWH
    A8
    rts
; A8 = sine, -127..127 -> A16 = 0, +-4 or +-16 px by level
sway:
    A16
    and #$00FF
    cmp #$0080
    bcc @p
    ora #$FF00
@p:
    sta tmp0
    jsr mult
    ldy OOF_T
    beq @buzz
    lda #$0002
@buzz:
    sta tmp1
    cmp #$0000
    beq @z
    lda tmp0
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    ldy tmp1                    ; / 16
    cpy #$0002
    bne @some
    asl a                       ; / 8
    rts
@some:
    cmp #$8000
    ror a                       ; / 32
@z:
    rts
    .a8

; ------------------------------------------------------------------ Gord
; you hit it: how fast does he notice, and is this one of those shots
ai_think:
    lda HUMAN2
    beq @cpu
    rts
@cpu:
    phx
    jsr ease
    lda I_EFF
    TAXB
    lda ai_react,x
    sta I_REACT
    lda ai_speed,x
    A16
    and #$00FF
    asl a
    sta A_SPD+2
    A8
    lda B_PERF
    beq @np
    lda I_REACT
    clc
    adc #7
    sta I_REACT
@np:
    lda ai_whiff,x
    sta I_WH
    lda I_SOFT                  ; well ahead: he's enjoying himself, not trying
    beq @firm
    asl a
    adc I_REACT
    sta I_REACT
    lda I_SOFT
    asl a
    asl a
    asl a
    adc I_WH
    sta I_WH
@firm:
    jsr ev_rand
    cmp I_WH
    stz I_WH
    bcs @w
    lda R_WON                   ; (never early in a rally, unless he's in front)
    cmp R_LOST
    lda R_HITS
    bcc @kind
    cmp #4
    bcc @w
@kind:
    ldx I_SOFT                  ; (well in front: he'll even fluff your serve)
    bne @w0
    cmp #2
    bcc @w
@w0:
    inc I_WH
@w:
    lda #15
    jsr ev_range
    A16
    and #$00FF
    sec
    sbc #7
    sta I_ERR
    A8
    ; has he seen this one before?
    stz FOX
    stz KNEW
    lda R_HITS                  ; (a serve's a serve)
    cmp #2
    bcc @done
    jsr expected
    bcc @fresh
    lda L_KIND
    beq @done                   ; (a lob's a lob: nobody was ever fooled or bored by one)
    lda I_SOFT
    bne @done
    inc KNEW
    lsr I_REACT                 ; he's half way there already, and not easily fooled
    lsr I_REACT
    lda I_WH
    beq @sure
    jsr ev_rand
    and #$01
    sta I_WH
@sure:
    A16
    lda A_SPD+2
    clc
    adc #$0030
    sta A_SPD+2
    A8
    lda I_SAW                   ; he'll mention it, now and then
    bne @done
    lda #240
    sta I_SAW
    phy
    lda L_KIND
    asl a
    TAYB
    ldx saw_s,y
    txy
    jsr gord_now
    ply
    bra @done
@fresh:
    ; something else, when he'd his weight on the other foot: off he goes the wrong way
    lda I_STAND
    beq @done
    cmp #2
    beq @up
    lda L_KIND                  ; hanging back: only a drop will do it
    cmp #K_DROP
    bne @done
    bra @fooled
@up:
    lda L_KIND                  ; up at the net: something hard, past his ear
    cmp #K_DRIVE
    bcc @done
@fooled:
    lda I_STAND
    sta FOX
    lda I_REACT
    clc
    adc #FOX_T
    sta I_REACT
@done:
    plx
    rts

FOX_T  = 4
D_MID  = 60                 ; where he waits, px from the net
D_BACK = 84
D_UP   = 45

shot_grp: .byte 0, 1, 2, 2  ; clear, drop, and anything hard
; A8: is L_KIND what he's come to expect? -> carry. Keeps X, Y
expected:
    lda I_RUN
    cmp #2
    bcc @x
    phx
    lda L_KIND
    TAXB
    lda shot_grp,x
    plx
    cmp I_GRP
    beq @x                      ; (carry's set)
    clc
@x:
    rts
; two the same running and he moves: back for the hard ones, up for the drops
learn:
    phx
    lda L_KIND
    TAXB
    lda shot_grp,x
    cmp I_GRP
    beq @more
    sta I_GRP
    stz I_RUN
@more:
    lda I_RUN
    cmp #3
    bcs @k
    inc I_RUN
@k:
    ldx #$0000
    lda I_RUN
    cmp #2
    bcc @set
    lda I_GRP
    beq @lob
    ldx #$0002
    cmp #1
    beq @set
@back:
    ldx #$0001
    bra @set
@lob:
    lda I_RUN
    cmp #3
    bcs @back
@set:
    txa
    cmp I_STAND
    beq @x
    sta I_STAND
    sta I_TELL
@x:
    plx
    rts

; how good he's being: a step more for every rally you've won, a step less for
; every one he's ahead by, and from two up he's just kind (I_SOFT)
ease:
    lda I_LV
    sta I_EFF
    stz I_SOFT
    lda R_LOST
    sec
    sbc R_WON
    bcc @x
    beq @x
    sta tmp0
    lda I_LV
    sec
    sbc tmp0
    bcs @e
    lda #0
@e:
    sta I_EFF
    lda tmp0                    ; two up (one, if you've yet to win any) and he plays like
    cmp #2                      ; somebody's uncle
    bcs @k0
    ldx R_WON
    bne @x
@k0:
    inc a
    cmp #8
    bcc @k
    lda #8
@k:
    sta I_SOFT
@x:
    rts

ai_react: .byte 27, 24, 20, 17, 15, 13, 12, 11
ai_speed: .byte 140, 152, 168, 184, 198, 210, 220, 228     ; x 2 / 256 px a frame
ai_whiff: .byte 128, 112, 88, 64, 46, 34, 24, 16             ; in 256
ai_smash: .byte 0, 0, 70, 100, 130, 160, 180, 200

ai:
    ldx #$0000
    stx I_PAD
    lda A_ST+2
    beq @up
@r:
    rts
@up:
    ldx #$0002
    lda R_ST
    beq @serve
    cmp #R_PLAY
    beq @play
    rts
@serve:
    lda R_SRV
    beq @base
    dec I_SERVE
    bne @base
    lda #PAD_A
    sta I_PAD
    rts
@base:
    lda I_TELL                  ; he's worked something out, and says so
    beq @told
    lda POP2_T
    bne @told
    lda I_TELL
    asl a
    TAXB
    stz I_TELL
    ldy stand_s-2,x
    jsr gord_now
    ldx #$0002
@told:
    ldy #D_MID                  ; ...or where the last few have been coming down
    lda I_SOFT
    bne @mid
    lda I_STAND
    beq @mid
    ldy #D_BACK
    cmp #1
    beq @mid
    ldy #D_UP
@mid:
    sty tmp1
    lda #7
    jmp ai_go
@play:
    lda B_BY
    bne @base                   ; his shot's away: back to the middle
    lda B_ON
    cmp #1
    bne @r
    lda I_REACT
    beq @see
    dec I_REACT
    lda FOX                     ; the wrong way, and in a hurry
    beq @r
    lda I_REACT
    cmp #4
    bcc @r
    ldx #PAD_LEFT
    lda FOX
    cmp #1
    beq @lean
    ldx #PAD_RIGHT
@lean:
    stx I_PAD
    rts
@see:
    lda P_ON
    jne @r
    ; take it overhead if he can get there in time, else off his shoelaces
    A16
    stz I_LOW
    lda P_TOV
    beq @low
    sec
    sbc B_AGE
    bmi @low
    sta tmp2                    ; frames he has
    lsr a
    clc
    adc tmp2
    adc #6
    sta tmp2                    ; ...px he can cover
    lda P_XOV
    sec
    sbc #(NET_X - OV_X)
    sta tmp1
    lda A_D+2
    xba
    and #$00FF
    sec
    sbc tmp1
    jsr abs16
    cmp tmp2
    bcc @have
@low:
    lda #$0001
    sta I_LOW
    lda P_XUN
    sec
    sbc #(NET_X - UN_X)
    sta tmp1
@have:
    lda tmp1
    cmp #NEAR_O
    bpl @pos
    lda #NEAR_O
    sta tmp1
@pos:
    A8
    lda #3
    jsr ai_go
    ; swing?
    lda A_SW+2
    bne @r2
    ldx #$0002
    jsr rel3
    A16
    lda C_DX
    clc
    adc #18
    cmp #58
    bcs @no
    lda #OV_H
    ldy I_LOW
    beq @t
    lda #UN_H
@t:
    clc
    adc I_ERR
    ldy I_WH
    beq @w
    clc
    adc #44                     ; much too soon
@w:
    sta tmp0
    lda C_DH
    bmi @now
    cmp tmp0
    bcs @no
@now:
    lda I_PAD
    ora #PAD_A
    sta I_PAD
    A8
    jsr ai_plan
    ; one of those shots: round he goes
    lda I_WH
    beq @r2
    ldx #$0002
    lda #ACT_WHIFF
    jsr act
    ldx #$0000
    stx I_PAD
    SND SFX_WHOOSH
@r2:
    rts
@no:
    A8
    rts

; walk to tmp1 px from the net, near enough = A px
ai_go:
    sta tmp0
    stz tmp0+1
    A16
    lda A_D+2
    xba
    and #$00FF
    sec
    sbc tmp1
    bmi @out
    cmp tmp0
    bcc @x
    lda #PAD_RIGHT              ; too far back: come in
    bra @s
@out:
    eor #$FFFF
    inc a
    cmp tmp0
    bcc @x
    lda #PAD_LEFT
@s:
    sta I_PAD
@x:
    A8
    rts

; which shot: away from where you're standing. Early on he's being nice
ai_plan:
    stz I_KIND
    lda A_D+1
    sec
    sbc LEAN+1
    sta tmp5                    ; you, px from the net
    lda I_EFF
    cmp #2
    bcs @mean
    jsr ev_rand
    and #$0F
    ldx I_SOFT                  ; (well ahead: he pops it up on the end of your racket)
    beq @firm
    lsr a
    adc #16
    sta tmp6
    lda tmp5
    bra @in
@firm:
    clc
    adc #26
    sta tmp6
    lda tmp5
    cmp #60
    bcs @in
    clc
    adc tmp6
    bra @t
@in:
    sec
    sbc tmp6
    bcs @t
    lda #26
@t:
    cmp #26
    bcs @t2
    lda #26
@t2:
    sta I_T
    rts
@mean:
    ; a smash, if it's sitting up for him
    lda I_LOW
    bne @ns
    lda A_D+3
    cmp #84
    bcs @ns
    lda I_EFF
    TAXB
    jsr ev_rand
    cmp ai_smash,x
    bcs @ns
    lda #K_SMASH
    sta I_KIND
    lda #56
    sta I_T
    rts
@ns:
    lda tmp5
    cmp #66
    bcs @deep
    cmp #48
    bcc @near
    jsr ev_rand
    bmi @deep2
@near:
    jsr ev_rand
    and #$0F
    clc
    adc #88
    sta I_T
    rts
@deep:
    jsr ev_rand
    cmp #56
    bcc @drive
@deep2:
    lda #K_DROP
    sta I_KIND
    jsr ev_rand
    and #$0F
    clc
    adc #24
    sta I_T
    rts
@drive:
    lda #K_DRIVE
    sta I_KIND
    lda #84
    sta I_T
    rts

; ------------------------------------------------------------------ particles
; tmp0, tmp1 = px; tmp2, tmp3 = 8.8 speeds (a little chance is added); A = kind.
; keeps X, tmp0-tmp3
emit:
    phx
    pha
    jsr ev_alloc
    bcs @full
    lda #$00
    xba
    pla
    A16
    sta Q_K,x
    tay
    lda q_life,y
    and #$00FF
    sta Q_L,x
    lda tmp0
    xba
    and #$FF00
    sta Q_X,x
    lda tmp1
    xba
    and #$FF00
    sta Q_Y,x
    lda tmp2
    sta Q_VX,x
    lda tmp3
    sta Q_VY,x
    A8
    cpy #Q_SPECK
    bcs @x
    jsl rand
    A16
    and #$00FF
    sec
    sbc #$0080
    clc
    adc Q_VX,x
    sta Q_VX,x
    A8
    jsl rand
    A16
    and #$00FF
    sec
    sbc #$0080
    clc
    adc Q_VY,x
    sta Q_VY,x
    A8
@x:
    plx
    rts
@full:
    pla
    plx
    rts

q_life: .byte 34, 30, 34, 44, 34, 70, 40, 7, 44, 18, 8
q_grav: .byte 40, 40, 26, 6, 4, 3, 0, 0, 0, 0, 0
q_tile: .word MISC+MS_DROP0_BASE, MISC+MS_DROP1_BASE, MISC+MS_FOAM_BASE, MISC+MS_FEATHER_BASE
        .word MISC+MS_STAR_BASE, MISC+MS_LEAF_BASE, MISC+MS_HEART_BASE, MISC+MS_SPECK_BASE
        .word MISC+MS_MINUS10_BASE
        .word MISC+MS_PUFF2_BASE, MISC+MS_PUFF1_BASE, MISC+MS_PUFF0_BASE
        .word MISC+MS_BANG1_BASE, MISC+MS_BANG0_BASE

parts_run:
    ldx #$0000
@l:
    A16
    lda Q_L,x
    beq @n
    dec Q_L,x
    lda Q_X,x
    clc
    adc Q_VX,x
    sta Q_X,x
    ldy Q_K,x
    lda q_grav,y
    and #$00FF
    clc
    adc Q_VY,x
    sta Q_VY,x
    clc
    adc Q_Y,x
    sta Q_Y,x
    cmp #((GROUND_Y + 4)*256)
    bcc @n
    stz Q_L,x
@n:
    A8
    inx
    inx
    cpx #(NUM_Q*2)
    bne @l
    rts

parts_draw:
    ldx #$0000
@l:
    lda Q_L,x
    jeq @n
    phx
    A16
    lda Q_X,x
    xba
    and #$00FF
    sec
    sbc #4
    sta spr_x
    lda Q_Y,x
    xba
    and #$00FF
    sec
    sbc #4
    sta spr_y
    lda Q_K,x
    cmp #Q_PUFF
    bcc @small
    ; the big ones go through their pictures
    beq @puff
    lda Q_L,x
    lsr a
    lsr a
    and #$0001
    clc
    adc #12
    bra @big
@puff:
    lda Q_L,x
    lsr a
    lsr a
    lsr a
    clc
    adc #9
@big:
    asl a
    tay
    lda q_tile,y
    sta spr_tile
    lda spr_x
    sec
    sbc #4
    sta spr_x
    lda spr_y
    sec
    sbc #4
    sta spr_y
    A8
    lda #$01
    bra @put
@small:
    .a16
    asl a
    tay
    lda q_tile,y
    sta spr_tile
    A8
    cpy #(Q_M10*2)
    bne @one
    stz spr_size                ; (two tiles of it)
    lda #$24
    sta spr_attr
    jsl oam_put
    A16
    lda spr_x
    clc
    adc #8
    sta spr_x
    inc spr_tile
    A8
@one:
    lda #$00
@put:
    sta spr_size
    lda #$24
    sta spr_attr
    jsl oam_put
    plx
@n:
    inx
    inx
    cpx #(NUM_Q*2)
    jne @l
    rts

; ------------------------------------------------------------------ drawing
; one static metasprite at spr_x / spr_y; flip: $40 = left-right
.macro DRAWMS label, base, attr, flip
    ldy #.loword(label)
    sty ptr1
    ldy #(MISC + base)
    sty tmp6
    ldy #((attr) | ((flip) << 8))
    jsr draw_ms
.endmacro
; ptr1 = the pieces (in this bank), tmp6 = first tile, Y = attr | flip << 8. The same sprites as
; oam_meta makes, in half the time: with whole rackets in every pose there are forty a frame.
; X = piece, Y = its place in the list
draw_ms:
    sty tmp5
    ldx ptr1
    ldy oam_idx
    A16
@p:
    lda a:0,x
    and #$00FF
    cmp #$0080
    jeq @done
    bcc @dx
    ora #$FF00
@dx:
    bit tmp5                    ; (V = mirrored, N = upside down)
    bvc @x
    jsr @mirror
@x:
    clc
    adc spr_x
    sta tmp3
    clc
    adc #16
    cmp #(256+16)
    jcs @next
    lda a:1,x
    and #$00FF
    cmp #$0080
    bcc @dy
    ora #$FF00
@dy:
    bit tmp5
    bpl @y
    jsr @mirror
@y:
    clc
    adc spr_y
    sta tmp4
    clc
    adc #32
    cmp #(224+32)
    bcs @next
    cpy #512
    bcs @done
    lda a:2,x
    and #$00FF
    clc
    adc tmp6
    and #$01FF
    sta tmp2
    A8
    lda tmp3
    sta oam_buf,y
    lda tmp4
    sta oam_buf+1,y
    lda tmp2
    sta oam_buf+2,y
    lda tmp5+1                  ; (its two top bits are the two flips)
    and #$C0
    sta tmp7
    lda a:3,x
    ora tmp5
    eor tmp7
    ora tmp2+1
    sta oam_buf+3,y
    lda a:4,x                   ; two bits up top: 16x16, and off the left edge
    lsr a
    lda tmp3+1
    and #$01
    bcc @small
    ora #$02
@small:
    sta tmp7
    beq @in
    stz tmp7+1
    phx
    phy
    A16
    tya
    and #$000C
    ora tmp7
    tax
    tya
    lsr a
    lsr a
    lsr a
    lsr a
    tay
    A8
    lda ms_hi,x
    ora oam_hi,y
    sta oam_hi,y
    ply
    plx
@in:
    iny
    iny
    iny
    iny
    A16
@next:
    txa
    clc
    adc #5
    tax
    jmp @p
@done:
    sty oam_idx
    A8
    rts
; A = -(A + the piece's size)
@mirror:
    .a16
    sta tmp2
    lda a:4,x
    and #$0001
    asl a
    asl a
    asl a
    clc
    adc #8
    adc tmp2
    eor #$FFFF
    inc a
    rts
    .a8
ms_hi:
    .byte $00, $01, $02, $03, $00, $04, $08, $0C, $00, $10, $20, $30, $00, $40, $80, $C0

draw:
    jsl oam_clear
    ldx #$0000
    stx SENT
    ; the ground jumps when something lands on it
    ldx #$0000
    lda SHAKE
    beq @still
    dec SHAKE
    and #$02
    beq @still
    ldx #$0002
@still:
    stx bg1y
    stx bg2y
    lda R_ST
    bne @fly
    jsr hand_birdie
@fly:
    jsr draw_birdie
    jsr draw_burst
    jsr draw_arrow
    jsr parts_draw
    jsr draw_can
    ldx #$0000
    jsr draw_actor
    ldx #$0002
    jsr draw_actor
    jsr draw_ring
    ldx #$0000
    jsr draw_smear
    ldx #$0002
    jsr draw_smear
    jsr draw_ground
    jsr draw_crowd
    jsr draw_sky
; the net, while it's moving: sprites, and nothing on the map behind them
draw_net:
    lda NET_T
    bne @moving
    rts
@moving:
    TAYB
    lda net_seq-1,y
    bmi @rest
    eor NET_W                   ; (0 1 pushed right a bit, a lot; 2 3 the same to the left)
    pha
    ldx #.loword(net_blank)
    lda NET_T
    cmp #1
    beq @map
    cmp #NET_TAPE
    bne @on
@map:
    jsr net_map
@on:
    inc NET_T
    ldx #NET_SX
    stx spr_x
    ldx #NET_SY
    stx spr_y
    pla
    A16
    and #$0003
    asl a
    tay
    lda net_ms,y
    sta ptr1
    tya
    clc
    adc #(MISC + MS_NET0_BASE)
    sta tmp6
    A8
    ldy #$002A
    jmp draw_ms
@rest:
net_still:
    stz NET_T
    ldx #.loword(badm_netmap)
; X = what goes on the map there: two columns of eight
net_map:
    stx ptr0
    lda #^badm_netmap
    sta ptr0+2
    ldx #16
    stx tmp0
    ldx #(VRAM_BG1MAP + NET_MAP)
    lda #$81
    jsl dma_queue
    A16
    lda ptr0
    clc
    adc #16
    sta ptr0
    lda #16
    sta tmp0
    A8
    ldx #(VRAM_BG1MAP + NET_MAP + 1)
    lda #$81
    jsl dma_queue
    rts

draw_birdie:
    lda R_ST
    cmp #R_END
    beq @x
    lda B_ON
    cmp #3
    bne @see
    lda B_TT                    ; up in the needles: just the odd glimpse
    and #$08
    bne @see
@x:
    rts
@see:
    jsr birdie_at
    A16
    ldx tmp0
    stx spr_x
    ldx tmp1
    stx spr_y
    ; in the net: it goes with it, cork first, before it drops
    ldy NET_T
    beq @free
    cpy #10
    bcs @free
    lda B_NET
    beq @free
    lda net_push-1,y
    and #$00FF
    ldy NET_W
    beq @pr
    eor #$FFFF
    inc a
@pr:
    clc
    adc spr_x
    sta spr_x
    ldy #8
    lda #$8024                  ; (and turns over)
    ldx NET_T
    cpx #7
    bcs @go1
    ldy #$0000
    lda #$0024
    ldx NET_W
    beq @go1
    ora #$4000
@go1:
    jmp @go
@free:
    ; which of five tilts: |vy| against |vx|
    lda B_ON
    cmp #$0001
    jne @rest
    lda B_VX
    jsr abs16
    sta tmp0
    lda B_VY
    jsr abs16
    sta tmp1
    ldy #$0000
    asl a
    asl a
    clc
    adc tmp1
    cmp tmp0                    ; 5 vy < vx
    bcc @got
    iny
    iny
    lda tmp1
    lsr a
    clc
    adc tmp1
    cmp tmp0
    bcc @got
    iny
    iny
    lda tmp0
    lsr a
    clc
    adc tmp0
    cmp tmp1
    bcs @got
    iny
    iny
    lda tmp0
    asl a
    asl a
    clc
    adc tmp0
    cmp tmp1
    bcs @got
    iny
    iny
@got:
    lda #$0024
    ldx B_VX
    bpl @fx
    ora #$4000
@fx:
    ldx B_VY
    bpl @go
    ora #$8000
    bra @go
@rest:
    cmp #$0002
    bne @hand
    ; one tumble, and flat on its side
    lda B_TT
    and #$00FF
    lsr a
    lsr a
    tay
    lda hop_tilt,y
    and #$00FF
    tay
    lda spr_y
    sec
    sbc #$0003
    sta spr_y
    lda #$0024
    ldx B_VX
    bpl @go
    ora #$4000
    bra @go
@hand:
    ; on the can: cork down
    lda spr_y
    sec
    sbc #$0005
    sta spr_y
    ldy #8
    lda #$8024
@go:
    sta tmp5
    lda bird_ms,y
    sta ptr1
    tya
    clc
    adc #(MISC + MS_BIRD0_BASE)
    sta tmp6
    A8
    ldy tmp5
    jmp draw_ms
hop_tilt: .byte 0, 2, 4, 6, 8, 6, 4
bird_ms: .addr ms_bird0, ms_bird1, ms_bird2, ms_bird3, ms_bird4

; contact, while everything holds still for it
draw_burst:
    lda HSTOP
    beq @x
    lda R_ST
    cmp #R_PLAY
    bne @x
    lda B_ON
    cmp #1
    bne @x
    jsr birdie_at
    ldx tmp0
    stx spr_x
    ldx tmp1
    stx spr_y
    DRAWMS ms_burst, MS_BURST_BASE, $24, 0
@x:
    rts

; the hoop, where your racket will be: only while one's coming at you
draw_ring:
    lda R_ST
    cmp #R_PLAY
    bne @x
    lda A_SW                    ; (you've swung: that's that)
    bne @x
    lda B_BY
    beq @x
    lda B_ON
    cmp #1
    bne @x
    lda A_ST
    beq @on
    cmp #S_SIP
    beq @on
@x:
    stz RINGLIT
    rts
@on:
    ldx #$0000
    jsr actor_xy
    jsr rel3
    ; low if it won't come down through the high one
    A16
    lda P_ON
    bne @hi
    lda P_TOV
    beq @lo
    lda C_DH
    cmp #38
    bpl @hi
    lda B_VY
    bpl @hi
@lo:
    lda #UN_X
    ldy #UN_H
    bra @p
@hi:
    lda #OV_X
    ldy #OV_H
@p:
    clc
    adc SWX
    clc
    adc AX
    sta tmp0
    lda LEAN
    xba
    and #$00FF
    clc
    adc tmp0
    sta spr_x
    tya
    clc
    adc SWH
    eor #$FFFF
    sec
    adc AY
    sta spr_y
    A8
    ; lit = swing now
    jsr reach
    bcc @dark
    lda C_Q
    bne @dark
    lda RINGLIT
    bne @lit
    inc RINGLIT
    SND SFX_TICK
@lit:
    DRAWMS ms_ring1, MS_RING1_BASE, $24, 0
    rts
@dark:
    stz RINGLIT
    DRAWMS ms_ring0, MS_RING0_BASE, $24, 0
    rts

draw_can:
    lda N_ST
    cmp #2
    bcc @x
    A16
    lda N_X
    xba
    and #$00FF
    sta spr_x
    lda N_H
    xba
    and #$00FF
    eor #$FFFF
    sec
    adc #(GROUND_Y - 6)
    sta spr_y
    A8
    lda N_ST
    cmp #3
    beq @tilt
    lda frame
    and #$08
    bne @tilt
    DRAWMS ms_can0, MS_CAN0_BASE, $24, 0
@x:
    rts
@tilt:
    DRAWMS ms_can1, MS_CAN1_BASE, $24, 0
    rts

; A = the picture for actor X's pose
frame_of:
    lda A_POSE,x
    TAYB
    cpx #$0000
    bne @o
    lda pose_p,y
    rts
@o:
    lda pose_o,y
    rts

; A = picture, X = actor -> ptr0, tmp0 (bytes), X = where in VRAM
frame_src:
    A16
    jsr frame_at
    lda fr_p+2,y
    sta ptr0
    lda fr_p+3,y
    sta ptr0+1
    lda fr_p+5,y
    sta tmp0
    lda #(VRAM_OBJTILES + SL_P*16)
    cpx #$0000
    beq @dma
    lda #(VRAM_OBJTILES + SL_O*16)
@dma:
    tax
    A8
    rts

; the same for its head: tmp3 = where in the owner's table
head_src:
    A16
    lda H_PTR,x
    clc
    adc tmp3
    tay
    lda #(VRAM_OBJTILES + SL_H*16)
    cpx #$0000
    beq @p
    lda #(VRAM_OBJTILES + (SL_H + 32)*16)
@p:
    pha
    tyx
    lda f:$7E0002,x
    sta ptr0
    lda f:$7E0004,x
    sta tmp0
    plx
    A8
    lda #$7E
    sta ptr0+2
    rts

; A16: A = picture, X = actor -> Y = where it is in fr_p, tmp3 = which head goes with it (x 8)
frame_at:
    .a16
    and #$00FF
    asl a
    asl a
    tay
    asl a
    sta tmp3
    cpx #$0000
    beq @p
    clc
    adc #(fr_o - fr_p)
    sta tmp3
    tya
    clc
    adc #(fh_o - fh_p)
    tay
@p:
    lda fh_p,y
    and #$00FF
    ldy tmp3
    sta tmp3
    rts
    .a8

; an athlete: the picture of him is streamed into his own few tiles when it changes, and his
; head into its own when that does
PICS = 4750                     ; what'll go to VRAM in one vblank besides the sprites, 80 more a DMA
draw_actor:
    jsr frame_of
    cmp A_FRV,x
    beq @have
    pha
    A16
    jsr frame_at
    lda fr_p+5,y
    clc
    adc #80
    adc SENT
    sta DTMP
    lda tmp3
    cmp A_HDV,x
    beq @sum
    adc H_PTR,x
    phx
    tax
    lda DTMP
    clc
    adc f:$7E0004,x
    adc #80
    sta DTMP
    plx
@sum:
    A8
    ldy SENT                    ; the text map and both of them won't fit: he waits a frame
    beq @send
    ldy DTMP
    lda txt_dirty
    beq @pics
    cpy #(PICS - 2048 - 80)
    bra @fits
@pics:
    cpy #PICS
@fits:
    pla
    bcs @have
    pha
@send:
    ldy DTMP
    sty SENT
    pla
    sta A_FRV,x
    phx
    jsr frame_src
    lda #$80
    jsl dma_queue
    plx
    A16
    lda tmp3
    cmp A_HDV,x
    beq @same
    sta A_HDV,x
    A8
    phx
    jsr head_src
    lda #$80
    jsl dma_queue
    plx
@same:
    A8
@have:
    lda A_FRV,x
    cmp #$FF
    bne @pic
    rts
@pic:
    jsr actor_xy
    lda A_FRV,x
    A16
    jsr frame_at
    lda fr_p,y
    sta ptr1
    lda AX
    sta spr_x
    lda AY
    sta spr_y
    ldy #SL_P
    cpx #$0000
    beq @mp
    ldy #SL_O
@mp:
    sty tmp6
    A8
    ; he faces the net; a dive away from it is a dive away from it
    txa
    lsr a
    sta tmp0
    lda A_ST,x
    cmp #S_DIVE
    bne @face
    lda A_DIR,x
    eor tmp0
    sta tmp0
@face:
    ldy #$0020                  ; palette 0
    cpx #$0000
    beq @pl
    ldy #$0022                  ; palette 1
@pl:
    sty tmp5
    lda tmp0
    beq @r
    lda #$40
    sta tmp5+1
@r:
    ; what's in front of his face, his face, the rest of him
    ldy ptr1
    lda a:$0000,y
    cmp #$80
    bne @arm
    iny
    sty ptr1
    bra @head
@arm:
    phx
    jsr draw_in
    plx
@head:
    jsr draw_head
    ; falls through

; draw_ms for people, at spr_x, spr_y in tmp5's colours: twice as quick, since nobody's ever off the
; top or the bottom. Off the side it's the ninth bit of x that hides them
draw_in:
    A16
    lda oam_idx
    lsr a
    lsr a
    lsr a
    lsr a
    clc
    adc #.loword(oam_hi)
    sta tmp2                    ; the two bits up top: which byte...
    A8
    lda oam_idx
    lsr a
    lsr a
    and #$03
    TAXB
    lda f:in_bits,x
    sta tmp3                    ; ...and which of them says 16x16
    lda tmp5+1
    and #$C0
    ora tmp5
    ora tmp6+1
    sta tmp4
    ldy oam_idx
    ldx ptr1
@p:
    cpy #512
    bcs @done
    lda a:0,x
    cmp #$80
    beq @done
    bit tmp5+1
    bvs @mirror
    cmp #$00
@x:
    bmi @left
    clc
    adc spr_x
    bcc @on
@off:
    pha
    lda tmp3
    lsr a
    ora (tmp2)
    sta (tmp2)
    pla
    bra @on
@left:
    clc
    adc spr_x
    bcc @off
@on:
    sta oam_buf,y
    lda a:1,x
    clc
    adc spr_y
    sta oam_buf+1,y
    lda a:2,x
    clc
    adc tmp6
    sta oam_buf+2,y
    lda tmp4
    sta oam_buf+3,y
    lda a:4,x
    lsr a
    bcc @small
    lda (tmp2)
    ora tmp3
    sta (tmp2)
@small:
    asl tmp3
    asl tmp3
    bne @next
    lda #$02
    sta tmp3
    inc tmp2
    bne @next
    inc tmp2+1
@next:
    iny
    iny
    iny
    iny
    inx
    inx
    inx
    inx
    inx
    bra @p
@mirror:                        ; -(it and its size)
    lda a:4,x
    lsr a
    lda #8
    bcc @s
    lda #16
@s:
    clc
    adc a:0,x
    eor #$FF
    inc a
    bra @x
@done:
    sty oam_idx
    inx
    stx ptr1
    rts
in_bits: .byte $02, $08, $20, $80

; actor X's head, where the picture of him has a neck. Keeps ptr1, tmp5, tmp6; spr_x, spr_y back at his feet
draw_head:
    ldy ptr1
    phy
    ldy tmp5
    phy
    ldy tmp6
    phy
    A16
    lda A_FRV,x
    and #$00FF
    asl a
    asl a
    cpx #$0000
    beq @p
    clc
    adc #(fh_o - fh_p)
@p:
    tay
    lda fh_p+1,y                ; the pin: px ahead of him...
    and #$00FF
    cmp #$0080
    bcc @x
    ora #$FF00
@x:
    bit tmp5
    bvc @r
    eor #$FFFF                  ; (looking the other way)
    inc a
@r:
    clc
    adc spr_x
    sta spr_x
    lda fh_p+2,y                ; ...and up from his feet
    and #$00FF
    ora #$FF00
    clc
    adc spr_y
    sta spr_y
    lda A_HDV,x                 ; (the one that's in VRAM)
    clc
    adc H_PTR,x
    phx
    tax
    lda f:$7E0000,x
    sta ptr1
    plx
    lda tmp5
    clc
    adc #(PAL_H << 1)
    sta tmp5
    lda #SL_H
    cpx #$0000
    beq @s
    lda #(SL_H + 32)
@s:
    sta tmp6
    A8
    phb
    lda #$7E
    pha
    plb
    jsr draw_in
    plb
    ldy AX
    sty spr_x
    ldy AY
    sty spr_y
    ply
    sty tmp6
    ply
    sty tmp5
    ply
    sty ptr1
    rts

; the white air behind a racket (or a frying pan): from the back swing to the birdie, and once it's
; through, two frames from there to where it's got to now
draw_smear:
    lda R_ST
    beq @x                      ; (a serve's still in the air)
    lda A_SW,x
    cmp #4
    bcc @x
    cmp #10
    bcs @x
    sec
    sbc #4
    TAYB
    lda air_n,y
    bmi @x
    sta DTMP
    lda A_SK,x                  ; over, under, in the air: three pictures each
    cmp #3
    bcs @x
    asl a
    adc A_SK,x
    adc DTMP
    asl a
    TAYB
    phy
    jsr actor_xy
    ply
    A16
    lda AX
    sta spr_x
    lda AY
    sta spr_y
    lda air_ms,y
    sta ptr1
    lda #(MISC + AIR_BASE)
    sta tmp6
    ldy #$0024
    cpx #$0000
    beq @me
    ldy #$4024
@me:
    A8
    jmp draw_ms
@x:
    rts
air_n:  .byte 0, 0, 0, $FF, 1, 2
air_ms: .addr air_o0, air_o1, air_o2, air_u0, air_u1, air_u2, air_j0, air_j1, air_j2

; the arrow over the spot where it'll come down, if that's your side of the net: in
; front of everybody, or it's hidden just when you're standing on it
draw_arrow:
    lda B_ON
    cmp #1
    bne @x
    lda R_ST
    cmp #R_PLAY
    bne @x
    lda B_BY
    beq @x
    A16
    lda B_LAND
    sta spr_x
    A8
    lda frame                   ; two up, two down
    lsr a
    lsr a
    lsr a
    and #$01
    asl a
    eor #$FF
    sec
    adc #(GROUND_Y - 4)
    sta spr_y
    stz spr_y+1
    DRAWMS ms_arrow, MS_ARROW_BASE, $24, 0
@x:
    rts

; shadows; and where the birdie will come down, its own shadow, pulling itself
; together as it falls
draw_ground:
    lda B_ON
    cmp #1
    jne @sh
    lda R_ST
    cmp #R_PLAY
    jne @sh
    A16
    lda B_LAND
    sta spr_x
    lda #GROUND_Y
    sta spr_y
    A8
    lda P_ON                    ; how long has it got?
    bne @far
    lda P_TG
    sec
    sbc B_AGE
    cmp #14
    bcc @near
    cmp #34
    bcc @mid
@far:
    DRAWMS ms_mark0, MS_MARK0_BASE, $24, 0
    bra @dot
@mid:
    DRAWMS ms_mark1, MS_MARK1_BASE, $24, 0
    bra @dot
@near:
    DRAWMS ms_mark2, MS_MARK2_BASE, $24, 0
@dot:
    lda B_X+1                   ; (the net post isn't the ground)
    sec
    sbc #(NET_X + 3)
    cmp #13
    bcc @sh
    A16
    lda B_X
    xba
    and #$00FF
    sta spr_x
    lda #GROUND_Y
    sta spr_y
    A8
    DRAWMS ms_dot, MS_DOT_BASE, $24, 0
@sh:
    ldx #$0000
    jsr actor_xy
    jsr @shade
    ldx #$0002
    jsr actor_xy
@shade:
    A16
    lda AX
    sta spr_x
    lda #(GROUND_Y + 1)
    sta spr_y
    A8
    DRAWMS ms_shade, MS_SHADE_BASE, $24, 0
    rts

; the far end of the evening: the sun on its way down behind the trees, then the
; first stars, and fireflies over the long grass
; These never move much, so they go straight into the last fourteen places on the
; list, after (behind) everything else.
SK_SUN  = 124
SK_STAR = 118
SK_FLY  = 114
draw_sky:
    lda T_LEFT
    TAYB
    lda sun_y,y
    cmp #(SUN_Y + 34)
    bcs @gone
    sec
    sbc #16
    sta oam_buf + SK_SUN*4 + 1
    sta oam_buf + SK_SUN*4 + 5
    clc
    adc #16
    sta oam_buf + SK_SUN*4 + 9
    sta oam_buf + SK_SUN*4 + 13
    lda #(SUN_X - 16)
    sta oam_buf + SK_SUN*4
    sta oam_buf + SK_SUN*4 + 8
    lda #SUN_X
    sta oam_buf + SK_SUN*4 + 4
    sta oam_buf + SK_SUN*4 + 12
    ldx #(SUN_T | $1400)
    stx oam_buf + SK_SUN*4 + 2
    inx
    inx
    stx oam_buf + SK_SUN*4 + 6
    ldx #((SUN_T + 32) | $1400)
    stx oam_buf + SK_SUN*4 + 10
    inx
    inx
    stx oam_buf + SK_SUN*4 + 14
    lda #$AA                    ; (big ones)
    sta oam_hi + SK_SUN/4
@gone:
    lda E_DAY
    cmp #9
    bcs @dark
    rts
@dark:
    ; stars, each on its own flicker
    ldy #(star_n - 1)
    ldx #((star_n - 1)*4)
@s:
    tya
    asl a
    asl a
    asl a
    asl a
    adc frame
    and #$3F
    cmp #5
    bcc @s0
    lda E_DAY
    cmp star_d,y
    bcc @s0
    lda star_x,y
    sta oam_buf + SK_STAR*4,x
    lda star_y,y
    sta oam_buf + SK_STAR*4 + 1,x
    lda #<STAR_T
    sta oam_buf + SK_STAR*4 + 2,x
    lda #($14 | >STAR_T)
    sta oam_buf + SK_STAR*4 + 3,x
@s0:
    dex
    dex
    dex
    dex
    dey
    bpl @s
    ; fireflies: one of them thinks again each frame
    lda frame
    and #$03
    TAYB
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a
    sta DTMP                    ; (a quarter turn apart)
    lda #$F0
    sta FLY_Y,y
    lda frame
    clc
    adc DTMP
    and #$7F
    cmp #70
    bcs @f1
    lda frame
    lsr a
    clc
    adc DTMP
    adc DTMP
    adc fly_x,y
    phy
    jsl sin8
    ply
    cmp #$80                    ; -127..127 to +-15
    ror a
    cmp #$80
    ror a
    cmp #$80
    ror a
    pha
    clc
    adc fly_x,y
    sta FLY_X,y
    pla
    lsr a
    lsr a
    and #$03
    clc
    adc fly_y,y
    sta FLY_Y,y
@f1:
    ldy #3
    ldx #12
@f:
    lda FLY_X,y
    sta oam_buf + SK_FLY*4,x
    lda FLY_Y,y
    sta oam_buf + SK_FLY*4 + 1,x
    lda #<FLY_T
    sta oam_buf + SK_FLY*4 + 2,x
    lda #($24 | >FLY_T)
    sta oam_buf + SK_FLY*4 + 3,x
    dex
    dex
    dex
    dex
    dey
    bpl @f
    rts
SUN_T  = MISC + MS_SUN_BASE
STAR_T = MISC + MS_STAR8_BASE
FLY_T  = MISC + MS_FLY8_BASE
star_x: .byte 196, 101, 163, 92, 178, 140
star_y: .byte  62,  70,  76, 88,  57,  61
star_d: .byte   9,  10,  10, 11,  11,  12
star_n = star_d - star_y
fly_x:  .byte  28, 196, 226, 84
fly_y:  .byte 176, 182, 172, 180
sun_y:
    .repeat MATCH_S+1, i
    .byte SUN_Y + (MATCH_S - i) * 40 / MATCH_S
    .endrepeat

; Ann, Len and the dog watch the birdie, and have opinions
draw_crowd:
    stz ARMS
    jsr crowd
    ; an arm's gone up, or come down: the drink that was in their lap goes with it (the map's got both)
    lda ARMS
    eor ARMSV
    lsr a
    bcc @len
    ldx #.loword(lap_ann)
    lda ARMS
    and #$01
    beq @a
    ldx #.loword(lap_ann + ANN_LAPW*ANN_LAPH*2)
@a:
    stx ptr0
    ldx #(VRAM_BG1MAP + ANN_LAP)
    .repeat ANN_LAPH, j
    ldy #(ANN_LAPW*2)
    jsr lap_row
    .endrepeat
@len:
    lda ARMS
    eor ARMSV
    and #$02
    beq @x
    ldx #.loword(lap_len)
    lda ARMS
    and #$02
    beq @l
    ldx #.loword(lap_len + LEN_LAPW*LEN_LAPH*2)
@l:
    stx ptr0
    ldx #(VRAM_BG1MAP + LEN_LAP)
    .repeat LEN_LAPH, j
    ldy #(LEN_LAPW*2)
    jsr lap_row
    .endrepeat
@x:
    lda ARMS
    sta ARMSV
    rts
; Y bytes of map from ptr0 (this bank) to X; then both a row on
lap_row:
    sty tmp0
    lda #^lap_ann
    sta ptr0+2
    phx
    phy
    lda #$80
    jsl dma_queue
    A16
    pla
    clc
    adc ptr0
    sta ptr0
    pla
    clc
    adc #32
    tax
    A8
    rts

crowd:
    ; a bounce in the seat while a point's being enjoyed
    stz DTMP
    stz DTMP+1
    lda R_ST
    cmp #R_POINT
    bcc @calm
    lda frame
    lsr a
    lsr a
    lsr a
    and #$01
    sta DTMP
@calm:
    ; the dog has never looked away from anything that flies
    A16
    lda #DOG_HX
    sta spr_x
    lda #DOG_HY
    sec
    sbc DTMP
    sta spr_y
    A8
    ldy #$0026
    lda B_X+1
    cmp #(DOG_X - 6)
    bcs @dr
    ldy #$4026
    lda spr_x                   ; (the back of the head stays on the neck)
    clc
    adc #7
    sta spr_x
@dr:
    ldx #.loword(ms_h_dog)
    stx ptr1
    ldx #(MISC + MS_H_DOG_BASE)
    lda B_H+1
    cmp #84
    bcc @dl
    ldx #.loword(ms_h_dogu)
    stx ptr1
    ldx #(MISC + MS_H_DOGU_BASE)
@dl:
    stx tmp6
    jsr draw_ms
    A16
    lda #ANN_HX
    sta spr_x
    lda #ANN_HY
    sec
    sbc DTMP
    sta spr_y
    A8
    ldy #$0026
    lda B_X+1
    cmp #ANN_X
    bcs @ar
    ldy #$4026
@ar:
    ldx #.loword(ms_h_ann)
    stx ptr1
    ldx #(MISC + MS_H_ANN_BASE)
    lda B_H+1
    cmp #96
    bcc @al
    ldx #.loword(ms_h_annu)     ; up there somewhere
    stx ptr1
    ldx #(MISC + MS_H_ANNU_BASE)
@al:
    stx tmp6
    jsr draw_ms
    lda N_ST                    ; one coming down: up goes the arm first
    cmp #1
    bne @nothrow
    lda N_T
    cmp #40
    bcs @nothrow
    jsr ann_arm
@nothrow:
    ; the hat, wherever it has got to
    ldx #.loword(ms_hat)
    stx ptr1
    ldx #(MISC + MS_HAT_BASE)
    ldy #$4028
    A16
    lda HATOFF
    beq @on
    lda HAT_PX
    xba
    and #$00FF
    sta spr_x
    lda HAT_PY
    xba
    and #$00FF
    bra @hat
@on:
    A8
    jsr len_up                  ; (tips back when he looks up)
    A16
    lda #LEN_HX
    sta spr_x
    lda #(LEN_HY - 6)
    bcc @hl
    ldx #.loword(ms_hatu)
    stx ptr1
    inc spr_x
    inc spr_x
    lda B_X
    cmp #(HAT_X*256)
    bcc @hu
    ldy #$0028                  ; (that way: the other side of his head)
    lda #(LEN_HX - 2)
    sta spr_x
@hu:
    ldx #(MISC + MS_HATU_BASE)
    lda #(LEN_HY - 5)
@hl:
    sec
    sbc DTMP
@hat:
    sta spr_y
    stx tmp6
    A8
    jsr draw_ms
    A16
    lda #LEN_HX
    sta spr_x
    lda #LEN_HY
    sec
    sbc DTMP
    sta spr_y
    A8
    ldy #$4028
    lda B_X+1
    cmp #HAT_X
    bcc @ll
    ldy #$0028
@ll:
    jsr len_up
    ldx #.loword(ms_h_lenu)
    stx ptr1
    ldx #(MISC + MS_H_LENU_BASE)
    bcs @lv
    ldx #.loword(ms_h_len)
    stx ptr1
    ldx #(MISC + MS_H_LEN_BASE)
    lda R_ST                    ; (his man's won one!)
    cmp #R_POINT
    bcc @lv
    lda R_SRV
    beq @lv
    ldx #.loword(ms_h_leny)
    stx ptr1
    ldx #(MISC + MS_H_LENY_BASE)
@lv:
    stx tmp6
    jsr draw_ms
    lda R_ST
    cmp #R_POINT
    bcc draw_crowd_x
    ; whoever's man won it raises one
    lda R_SRV
    bne draw_lens
ann_arm:
    lda ARMS
    ora #$01
    sta ARMS
    ldx #ANN_HX
    stx spr_x
    ldx #ANN_HY
    ldy #$0026
arm_up:
    stx spr_y
    lda DTMP                    ; up, and up a bit more with every bounce. The shoulder stays where it is
    bne @hi
    ldx #.loword(ms_arm0)
    stx ptr1
    ldx #(MISC + MS_ARM0_BASE)
    bra @go
@hi:
    ldx #.loword(ms_arm1)
    stx ptr1
    ldx #(MISC + MS_ARM1_BASE)
@go:
    stx tmp6
    jmp draw_ms
draw_crowd_x:
    rts
; C set: Len's looking up at it (not once it's his point: then he's laughing)
len_up:
    lda R_ST
    cmp #R_POINT
    bcc @h
    lda R_SRV
    bne @no
@h:
    lda B_H+1
    cmp #96
    rts
@no:
    clc
    rts
draw_lens:
    lda ARMS
    ora #$02
    sta ARMS
    ldx #LEN_HX
    stx spr_x
    ldx #LEN_HY
    ldy #$4028
    bra arm_up

; ------------------------------------------------------------------ words
; the text at ptr0 onto TBUF at Y, with THEM for whoever's over the net -> Y = after it
THEM = 1
copy_text:
    phx
@c:
    lda [ptr0]
    beq @x
    ldx ptr0
    inx
    stx ptr0
    cmp #THEM
    beq @them
    sta TBUF,y
    iny
    bra @c
@them:
    ldx #$0000
@l:
    lda F_NAME,x
    beq @c
    sta TBUF,y
    iny
    inx
    bra @l
@x:
    plx
    rts

; ptr0 = text, A = colour, Y = frames; N_VAL (if not 0) goes on the end as +n
say:
    asl a
    asl a
    ora #$20
    sta SAYC
    tya
    sta POP_T
    ldy #$0000
    jsr copy_text
    ldx N_VAL
    beq @end
    lda #' '
    sta TBUF,y
    iny
    lda #'+'
    sta TBUF,y
    iny
    phy
    stx tmp0
    ldx #$0000                  ; the digits, last first
@d:
    phx
    lda #10
    jsl div16
    plx
    sta tmp2,x
    inx
    ldy tmp0
    bne @d
    ply
@p:
    dex
    lda tmp2,x
    clc
    adc #'0'
    sta TBUF,y
    iny
    cpx #$0000
    bne @p
    stx N_VAL
@end:
    lda #$00
    sta TBUF,y
say_up:
    stz CO_ID
    ldx #.loword(TBUF)
    stx ptr0
    stz ptr0+2
    ldx #(SAY_ROW*32)
    lda SAYC
    jsl txt_strip
    rts
; the same, with TBUF ready
say_t:
    sty POP_T
    asl a
    asl a
    ora #$20
    sta SAYC
    bra say_up

pops:
    lda POP_T
    beq @2
    dec POP_T
    bne @2
    ldx #(SAY_ROW*32)
    jsl txt_strip_off
@2:
    lda POP2_T
    beq @x
    dec POP2_T
    bne @x
    ldx #(GORD_ROW*32)
    jsl txt_strip_off
@x:
    rts

; one hint at a time, and each until it's been done once
CO_SERVE = 1
CO_RUN   = 2
CO_HOOP  = 3
CO_SIP   = 4
CO_BACK  = 5
CO_UP    = 6
CO_PAD2  = 7
coach:
    lda POP_T
    beq @go
    lda CO_ID                   ; (there's something else to read)
    bne @go
@x:
    rts
@go:
    lda R_ST
    bne @play
    lda R_SRV
    ora A_SW
    bne @x
    lda TUT
    and #$01
    bne @x
    lda R_WAIT                  ; the clock waits for the serve: time to say who else can play
    bpl @srv
    lda ev_guest
    bne @srv
    lda #CO_PAD2
    bra @say
@srv:
    lda #CO_SERVE
    bra @say
@play:
    cmp #R_PLAY
    bne @x
    lda B_ON
    cmp #1
    bne @x
    lda B_BY
    beq @sip
    lda TUT                     ; one's coming at you
    and #$02
    beq @new2
    lda FOXED                   ; Gord's moved: where the gap is, till you've found it once
    bne @x
    lda I_STAND
    beq @x
    clc
    adc #(CO_BACK - 1)
    bra @say
@new2:
    lda RINGLIT
    beq @run
    lda #CO_HOOP
    bra @say
@run:
    lda #CO_RUN
    bra @say
@sip:
    lda TUT
    and #$0A                    ; first things first
    cmp #$02
    bne @x
    lda R_WON
    ora R_LOST
    beq @x
    lda CO_ID                   ; (three times is an offer, more is nagging)
    cmp #CO_SIP
    beq @say
    lda CO_SIPN
    cmp #3
    bcs @x2
    inc CO_SIPN
    lda #CO_SIP
@say:
    cmp CO_ID
    bne @new
    ldy POP_T-1                 ; (high byte: still up?)
    cpy #$0100
    bcc @new
    ldy #6
    sty POP_T
@x2:
    rts
@new:
    pha
    asl a
    TAXB
    ldy coach_s-2,x
    sty ptr0
    phk
    pla
    sta ptr0+2
    stz N_VAL
    stz N_VAL+1
    lda #TP_YELLOW
    ldy #6
    jsr say
    pla
    sta CO_ID
    rts
coach_s: .addr str_c_serve, str_c_run, str_c_hit, str_c_sip, str_c_back, str_c_up, str_c_pad2

; ------------------------------------------------------------------ the HUD
; rows 1 and 2; one thing a frame, and only when it has changed
hud_labels:
    PRINT 1, 1, TP_WHITE, str_time
    PRINT 21, 1, TP_WHITE, str_score
    PRINT 1, 2, TP_YELLOW, str_beer
    ; YOU and them, up against the right: their name ends where their score starts
    ldx #$FFFF
@len:
    inx
    lda F_NAME,x
    bne @len
    stx tmp0
    A16
    lda #(2*32 + 28)
    sec
    sbc tmp0
    sta H_NAME
    tax
    A8
    LDPTR0 F_NAME
    lda #(TP_CYAN << 2 | $20)
    jsl txt_print
    A16
    lda H_NAME
    sec
    sbc #7
    tax
    A8
    LDPTR0 str_you
    lda #(TP_WHITE << 2 | $20)
    jsl txt_print
    ldx #$FFFF
    stx H_BEER
    stx H_MULT
    stx H_WON
    stx H_LOST
    stx H_TIME
    stx H_PTS
    lda #$0A                    ; (twice round: the tally only does one of its numbers at a time)
@l:
    pha
    jsr hud
    pla
    dec a
    bne @l
    rts

hud:
    lda HSEL
    inc a
    cmp #5
    bcc @s
    lda #$00
@s:
    sta HSEL
    asl a
    TAXB
    jmp (.loword(hud_t),x)
hud_t: .addr h_beer, h_time, h_tally, h_mult, h_pts

h_beer:
    A16
    lda BEER                    ; 240 -> 24 quarters
    jsr tenth
    cmp H_BEER
    beq hud_x
    sta H_BEER
    ldx #(2*32 + 6)
    A8
    lda #(TP_YELLOW << 2 | $20)
    jmp bar
hud_x:
    A8
    rts

; A16 / 10 (rounded up, so the last drop shows)
tenth:
    .a16
    clc
    adc #9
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
    A16
    lda RDDIVL
    rts
    .a8

; a six-cell bar at X, A = attr, quarters still in the divider
bar:
    pha
    ldy RDDIVL
    sty tmp0
    lda #6
    sta tmp1
@c:
    lda tmp0
    cmp #4
    bcc @part
    lda #4
@part:
    sta tmp2+1
    lda tmp0
    sec
    sbc tmp2+1
    sta tmp0
    lda tmp2+1
    clc
    adc #TXT_METER
    sta tmp2
    lda 1,s
    jsl txt_char
    inx
    dec tmp1
    bne @c
    pla
    rts

h_time:
    lda T_LEFT
    cmp H_TIME
    beq hud_x
    sta H_TIME
    stz tmp1+1
    sta tmp1
    ldx #(1*32 + 6)
    ldy #2
    cmp #10
    lda #(TP_WHITE << 2 | $20)
    bcs @w
    lda #(TP_RED << 2 | $20)
@w:
    jsl txt_num
    rts

h_tally:
    lda R_WON
    cmp H_WON
    beq @his
    sta H_WON
    sta tmp1
    stz tmp1+1
    A16
    lda H_NAME
    sec
    sbc #3
    tax
    A8
    ldy #2
    lda #(TP_WHITE << 2 | $20)
    jsl txt_num
    rts
@his:
    lda R_LOST
    cmp H_LOST
    jeq hud_x
    sta H_LOST
    sta tmp1
    stz tmp1+1
    ldx #(2*32 + 29)
    ldy #2
    lda #(TP_CYAN << 2 | $20)
    jsl txt_num
    rts

h_mult:
    A16
    jsr mult
    ldy OOF_T
    beq @fine
    lda #$0003
@fine:
    A8
    cmp H_MULT
    beq @x
    sta H_MULT
    sta tmp0
    asl a
    asl a
    clc
    adc tmp0                    ; x 5
    A16
    and #$00FF
    clc
    adc #.loword(str_mult)
    sta ptr0
    A8
    phk
    pla
    sta ptr0+2
    ldx #(1*32 + 16)            ; (it's what a rally's worth: by the score)
    lda H_MULT
    cmp #3
    lda #(TP_ORANGE << 2 | $20)
    bcc @ink
    lda #(TP_RED << 2 | $20)
@ink:
    jsl txt_print
@x:
    rts

h_pts:
    A16
    lda W_PTS                   ; the real thing: what's been spilled is already off it
    sec
    sbc PEN
    cmp H_PTS
    beq @x
    sta H_PTS
    sta tmp1
    A8
    ldx #(1*32 + 27)
    ldy #4
    lda #(TP_YELLOW << 2 | $20)
    jsl txt_num
    rts
@x:
    A8
    rts

; ------------------------------------------------------------------ the sums
result:
    lda FAILV
    sta ev_fail
    A16
    lda W_BASE
    sta ev_break
    ldx #$0000
    stz tmp0
@s:
    lda W_STY,x
    sta ev_style,x
    clc
    adc tmp0
    sta tmp0
    inx
    inx
    cpx #10
    bne @s
    sta ev_break+2
    ; ten points for every ounce on the ground, as charged at the time
    clc
    adc ev_break
    sta tmp1
    lda PEN
    sta ev_break+4
    lda tmp1
    sec
    sbc ev_break+4
    sta ev_score
    lda R_WON
    sta ev_stat
    lda R_BEST
    sta ev_stat+2
    lda CANS
    sta ev_stat+4
    lda SPILL                   ; a can is 16 oz
    ldy #15
    jsr divy
    ldx ev_fail-1               ; (high byte) a finish prints FRIENDLY GAME when this is 0: PARTSTAT
    cpx #$0100
    bcs @oz
    inc a
    sta ev_stat+6
    lda ev_guest
    and #$00FF
    beq @wall
    lda #$0000
@oz:
    sta ev_stat+6
@wall:
    A8
    rts

; A16 / Y
divy:
    .a16
    sta WRDIVL
    tya
    A8
    sta WRDIVB
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    A16
    lda RDDIVL
    rts
    .a8

; ------------------------------------------------------------------ strings
str_beer:   .byte "BEER", 0
str_time:   .byte "TIME", 0
str_score:  .byte "SCORE", 0
str_you:    .byte "YOU", 0
str_nohelp: .byte "THAT'S NOT HELPING!", 0
str_mult:   .byte "    ", 0, "X1.5", 0, "X2  ", 0, "OOF!", 0

str_c_serve: .byte "A: SERVE", 0
str_c_pad2: .byte "PAD 2: A TO BE ", THEM, 0
str_c_run:  .byte "RUN TO THE ARROW", 0
str_c_hit:  .byte "HOOP'S LIT! SWING: A", 0
str_c_sip:  .byte "X: SIP. POINTS PAY MORE", 0
str_c_spill: .byte "SWINGING AND RUNNING SPILLS!", 0

str_c_back: .byte "HANGING BACK! DROP: LEFT", 0
str_c_up:   .byte "AT THE NET! SMASH: RIGHT", 0
str_fox:    .byte "OUTFOXED ", THEM, "!", 0
str_early:  .byte "EARLY", 0
str_late:   .byte "LATE", 0
str_str:    .byte "JUST GOT IT", 0
perf_s:     .addr str_p0, str_p1, str_p2, str_p3
str_p0:     .byte "PERFECT CLEAR!", 0
str_p1:     .byte "PERFECT DROP!", 0
str_p2:     .byte "PERFECT DRIVE!", 0
str_p3:     .byte "PERFECT SMASH!", 0
str_smash:  .byte "SMASH!", 0
str_jsm:    .byte "JUMP SMASH!", 0
str_gsm:    .byte THEM, " SMASH!", 0

str_pt:     .byte "YOUR POINT!", 0
str_wsm:    .byte "SMASHED IT!", 0
str_wjs:    .byte "FROM THE CLOUDS!", 0
str_wdr:    .byte "DROPPED IT IN!", 0
str_wdv:    .byte "RIGHT PAST ", THEM, "!", 0
str_net:    .byte "INTO THE NET", 0
str_cord:   .byte "NET CORD! SORRY!", 0
str_dive:   .byte "DIVING SAVE! NOT A DROP!", 0
str_legs:   .byte "THROUGH THE LEGS!", 0
str_sipsm:  .byte "SIP 'N' SMASH!", 0
str_hat:    .byte "HAT TRICK!", 0
str_flam:   .byte "SUITS THE BIRD", 0
str_tree:   .byte "BIRDIE IN THE TREE!", 0
str_tree2:  .byte "TREE ASSIST!", 0

str_b1:     .byte "NICE BUZZ: X1.5", 0
str_b2:     .byte "BIG BUZZ: X2", 0
str_hic:    .byte "HIC!", 0
str_bspill: .byte "SPILLED! THE BUZZ IS GONE", 0
str_blost:  .byte "LOST IT! THE BUZZ IS GONE", 0
str_dead:   .byte "BOTTOMS UP!", 0
str_heads:  .byte "ANN: HEADS UP! A TO CATCH", 0
str_caught: .byte "CAUGHT IT!", 0
str_drink:  .byte "GOT IT! DRINK THIS ONE", 0
str_shook:  .byte "SHAKEN. STILL COUNTS.", 0

str_last:   .byte "LAST CALL! LAST RALLY!", 0
str_ywin:   .byte "YOU WIN ", 0
str_gwins:  .byte THEM, " WINS ", 0
str_tie:    .byte "A TIE AT ", 0
str_night:  .byte THEM, ": I'LL GET A BLANKET", 0
str_again:  .byte THEM, ": BEST OF THREE?", 0
str_gg:     .byte THEM, ": GOOD GAME, BUD", 0
str_let:    .byte THEM, ": LET'S CALL IT EVEN", 0
str_idle:   .byte THEM, ": ...YOU OKAY, BUD?", 0
str_okay:   .byte THEM, ": OKAY. GOOD.", 0
str_nod:    .byte "NODDED OFF!", 0
str_human:  .byte THEM, " IS A PERSON NOW!", 0
str_hide:   .byte THEM, ": THAT'S MY PAN, BUD", 0
str_mine:   .byte THEM, ": I'LL TAKE THIS ONE", 0
stand_s:    .addr t1, t2
t1:         .byte THEM, ": HA! I'LL HANG BACK", 0
t2:         .byte THEM, ": I'M ON THE NET NOW", 0
saw_s:      .addr s1, s1, s2, s3
s1:         .byte THEM, ": I KNOW THAT DROP", 0
s2:         .byte THEM, ": FLAT AGAIN, EH?", 0
s3:         .byte THEM, ": SAW THAT COMING", 0

excuses:    .addr x0, x1, x2, x3, x4, x5, x6, x7, x8, x9
excuse_n = (* - excuses) / 2
x0:         .byte THEM, ": SUN WAS IN MY EYES", 0
x1:         .byte THEM, ": IT'S A FRYING PAN", 0
x2:         .byte THEM, ": WIND.", 0
x3:         .byte THEM, ": I WAS MID-SIP", 0
x4:         .byte THEM, ": THE FLAMINGO MOVED", 0
x5:         .byte THEM, ": LET YOU HAVE THAT", 0
x6:         .byte THEM, ": IS THAT EVEN LEGAL", 0
x7:         .byte THEM, ": MY OTHER KNEE", 0
x8:         .byte THEM, ": SMELLED A HOT DOG", 0
x9:         .byte THEM, ": BEST OF FIFTY?", 0
brags:      .addr g0, g1, g2, g3, g4
brag_n = (* - brags) / 2
g0:         .byte THEM, ": HOME COOKING!", 0
g1:         .byte THEM, ": SIZZLE!", 0
g2:         .byte THEM, ": NON-STICK, BABY!", 0
g3:         .byte THEM, ": ORDER UP!", 0
g4:         .byte THEM, ": SORRY! NOT SORRY!", 0
