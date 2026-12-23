; EVENT: SMOKE FOLLOWS YOU - the fire pit, after dark.
;
; Walk round the ring (d-pad). Stand still and hold A: the marshmallow goes white, tan,
; GOLDEN, brown, ON FIRE; let go to eat it. The smoke comes for you wherever you sit: in it,
; COUGH fills; full is a coughing fit: a heart and the marshmallow, then style points too, more
; each time (FITS), and the third ends the turn. What you ate stays paid. Style wants
; you moving: goldens from the same spot, one after the other, are worth less and less of it.
; B is the old campfire
; charm: I HATE WHITE RABBITS! and the smoke goes to somebody else, three times a night.
; Not on the card: X blows (out a burning marshmallow; on the guitar's beat, a clap), a golden
; one brought to whoever has the crackers is a S'MORE, smoke led onto a friend is worth a laugh.
;
; The smoke is real: puffs drift on the wind (fire_smoke.inc) and are painted, the far ones
; first, on a canvas in WRAM that goes up to BG1's strips fifteen times a second; the PPU
; mixes it half and half with the picture (BG1 on the subscreen). What's grey is what
; chokes: you and the friends are tested against the pixels of that canvas.
.p816
.smart -
.include "globals.inc"
.include "screens.inc"
.include "fire_geo.inc"
.include "fire_meta.inc"
.include "fire_painter.inc"

.import song_table, music_data, trick_seen

.segment "GFX_FIRE"
fz_tiles:  .incbin "fire_tiles.lz"
fz_props:  .incbin "fire_props.lz"
.segment "GFX2_FIRE"
fz_frames: .incbin "fire_frames.lz"
fz_puff0:  .incbin "fire_puff0.lz"
.segment "GFX3_FIRE"
fz_puff1:  .incbin "fire_puff1.lz"
fire_pal:  .incbin "fire_pal.bin"  ; the scene by the fire's height, 16 x 160; then the smoke
fire_tone: .incbin "fire_tone.bin" ; the smoke's three colours, line by line: 5 HDMA tables
TONE_LEN = (* - fire_tone)/5
fire_veil: .incbin "fire_veil.bin" ; the fire's palette behind so much smoke, x 5
crew_pal:  .incbin "fire_crew_pal.bin" ; the friends' own colours: 24 people x 32

; everybody: a head for you to wear, and themselves in their place by the fire (tools/art_fire.py: people)
.segment "HEAD0_FIRE"
fz_who0:   .incbin "fire_heads0.bin"
.segment "HEAD1_FIRE"
fz_who1:   .incbin "fire_heads1.bin"
.segment "HEAD2_FIRE"
fz_who2:   .incbin "fire_heads2.bin"
.segment "HEAD3_FIRE"
fz_who3:   .incbin "fire_heads3.bin"
.assert .loword(fz_who0) = $8000 && .loword(fz_who1) = $8000 && .loword(fz_who2) = $8000 && .loword(fz_who3) = $8000, error, "ev_fire: heads"

; WRAM above the engine's own: only while this event runs
CANV    = $2800                 ; $7E: the smoke's canvas: 32 columns of the screen, 128 rows, two planes
PUFFS   = $4800                 ; $7E: its drawings, unpacked, at four shifts
SMV     = $FA00                 ; $7E: the painter's lists (below)
UNPACK  = $2800                 ; $7F: the loader's workbench (below: the demo recorder's log)
FRAMES  = $2800                 ; $7F: the friends' 20 frames, 768 bytes each
ME_BODY = FRAMES + 20*768       ; ... your body, 16x16s
ME_HEAD = ME_BODY + ME_BYTES    ; ... your head: where it goes (3 words each: right, left, wide?), then its tiles
ME_HAIR = ME_HEAD + NHEADS*6    ; ... 384 bytes each: rows 0 and 2, then row 1
.assert ME_HAIR + NHEADS*384 <= $10000, error, "ev_fire: people"

TIME_LIMIT = 65*60
HEARTS     = 3
SHOUTS     = 3

; how done a marshmallow is, in units of about two frames over an ordinary bit of fire
T_TAN    = 60
T_GOLD   = 126                  ; blip ...
T_TICK   = 12                   ; ... tick, tick (this far apart), and four sparkles close in
T_PERF   = 162                  ; ding, and they touch it: PERFECT from here ...
T_PERFE  = 170                  ; ... to here: 14 frames of it, 8 over the hot coals
.assert T_PERF = T_GOLD + 3*T_TICK, error, "ev_fire: the count-in"
T_BROWN  = 205
T_FLAME  = 240                  ; it's on fire
T_ASH    = 360                  ; it fell off the stick
P_TAN    = 40
P_GOLD   = 150
P_PERF   = 250                  ; style, on top of P_GOLD: the good ones are the ones you time
P_BROWN  = 100
P_FLAME  = 25
P_SAVED  = 150
P_SMORE  = 350                  ; style, on top of what the marshmallow was worth
P_SMOKED = 75
P_RABBIT = 75                   ; style: the charm said with the smoke right on you
P_SING   = 250
P_BLOWN  = 75
P_CHAIN  = 40                   ; style: x goldens in a row before this one, at most x4
.assert P_CHAIN = 40, error, "gold_worth: x 40"
; what a coughing fit takes out of the style points, the first, second, third time (never more
; than there are: what you ate, you ate)
.define FITS 0, 100, 400
SPOT     = 24                   ; closer than this (256 to a lap) to where the last golden came off is the same spot

ROAST    = $0092                ; how fast it cooks: 8.8 of the units above, a frame
ROAST_HOT = $00F8               ; ... over the hot coals
RUN_MAX  = $0110                ; 65536 to a lap: 4 seconds
RUN_ACC  = $0018
RUN_DEC  = $0022
SMK_IN   = 7                    ; of the 12 spots on your face, how many the smoke must cover to choke
SMK_BAD  = 11
OKAY_AT  = 420                  ; frames of nothing before somebody asks, and before you're asleep
NAP_AT   = 660
FIT_LEN  = 110

NP       = 14                   ; puffs
PUFF_LIFE = 88                  ; frames

; ---- state (ev_ram) ----
EV_SEED  = ev_ram + 0
g_state  = ev_ram + 2           ; ST_*
g_timer  = ev_ram + 4
g_time   = ev_ram + 6           ; frames left
g_base   = ev_ram + 8
g_pen    = ev_ram + 10
g_quit   = ev_ram + 12          ; the ev_fail it ends with
g_done   = ev_ram + 14
p_ang    = ev_ram + 16          ; round the ring, 65536 to a lap: 0 right, $4000 front
p_vel    = ev_ram + 18
p_dir    = ev_ram + 20          ; the way round this press means: 0, 1, -1
p_dpad   = ev_ram + 22          ; the d-pad p_dir was worked out from
p_x      = ev_ram + 24          ; feet, on screen
p_y      = ev_ram + 26
p_face   = ev_ram + 28          ; 0 right, $40 left
p_size   = ev_ram + 30          ; 0 near, 1 beside, 2 behind the fire
p_pose   = ev_ram + 32
p_anim   = ev_ram + 34
p_still  = ev_ram + 36          ; frames stood still
p_idle   = ev_ram + 38          ; frames without a button
p_cough  = ev_ram + 40          ; 8.8, $FF00 is a fit
p_hearts = ev_ram + 42
p_shouts = ev_ram + 44
p_smoke  = ev_ram + 46          ; how much of your face the smoke covers, 0-12 (smoke_who)
p_drift  = ev_ram + 48          ; a fit's stumble
m_t      = ev_ram + 50          ; done-ness 8.8 of T_* units (word) low part in m_tf
m_tf     = ev_ram + 52
m_stage  = ev_ram + 54          ; 0 white 1 tan 2 golden 3 brown 4 on fire 5 blown out
m_x      = ev_ram + 56          ; where it is, 10.6
m_y      = ev_ram + 58
m_none   = ev_ram + 60          ; frames till the next one's on the stick
m_hold   = ev_ram + 62          ; frames A has been down
m_burn   = ev_ram + 64
m_hot    = ev_ram + 66          ; 1 = over the hot coals
h_x      = ev_ram + 68          ; the hand, on screen
h_y      = ev_ram + 70
chain    = ev_ram + 72
n_eaten  = ev_ram + 74
n_perf   = ev_ram + 76
n_fits   = ev_ram + 78
n_fire   = ev_ram + 80
st_sty   = ev_ram + 82          ; 5 words
; smoke
s_ang    = ev_ram + 92          ; where the wind blows, 65536 to a lap
s_vel    = ev_ram + 94
s_mode   = ev_ram + 96          ; SM_*
s_timer  = ev_ram + 98
s_goal   = ev_ram + 100
s_max    = ev_ram + 102
s_shove  = ev_ram + 104         ; frames the wind blows hard
s_emit   = ev_ram + 106
s_next   = ev_ram + 108
s_phase  = ev_ram + 110
s_side   = ev_ram + 112
s_dn     = ev_ram + 114         ; puffs on the painter's list, x2
s_di     = ev_ram + 116         ; the next to paint, x2
s_late   = ev_ram + 118         ; the line to be done painting by
s_sent   = ev_ram + 120         ; the next column to send up, x2
wv_x     = ev_ram + 122
wv_y     = ev_ram + 124
s_ripple = ev_ram + 126
hd_tab   = ev_ram + 128         ; 8 bytes: HDMA table
; the fire and the light
f_anim   = ev_ram + 136
f_lvl    = ev_ram + 138
f_goal   = ev_ram + 140
f_low    = ev_ram + 142         ; 1 = burning down
hot_ang  = ev_ram + 144         ; hi byte: where the hot coals are
hot_t    = ev_ram + 146
; callouts
say_t    = ev_ram + 148
say_kind = ev_ram + 150         ; 1 = a callout's up (a coach line waits)
tips     = ev_ram + 152         ; TIP_*: what you've shown you know
pop_t    = ev_ram + 154         ; 2 words: score pops
pop_x    = ev_ram + 158
pop_y    = ev_ram + 162
pop_d    = ev_ram + 166         ; 2 x 5 digits
hud_d    = ev_ram + 176         ; 1 = redraw
hud_c    = ev_ram + 178         ; cough cells as drawn
hud_s    = ev_ram + 180         ; seconds as drawn
; the beat (a copy of the song's clock)
bt_wait  = ev_ram + 182
bt_step  = ev_ram + 184
bt_age   = ev_ram + 186
bt_len   = ev_ram + 188
bt_t0    = ev_ram + 190
bt_t1    = ev_ram + 191
clap_n   = ev_ram + 192
clap_t   = ev_ram + 194
sing_n   = ev_ram + 196         ; sing-alongs had
sing_t   = ev_ram + 198
rab_t    = ev_ram + 200         ; the white rabbit
rab_x    = ev_ram + 202
spl_t    = ev_ram + 204         ; the one in the dirt
spl_x    = ev_ram + 206
spl_y    = ev_ram + 208
shake    = ev_ram + 210
pf_t     = ev_ram + 212         ; a puff of breath or a cough
pf_x     = ev_ram + 214
pf_y     = ev_ram + 216
pf_v     = ev_ram + 218
smr_t    = ev_ram + 220         ; the s'more held up
; friends: G guitar, C crackers, L lounger, K on foot with the cans. Words.
FR_G = 0
FR_C = 2
FR_L = 4
FR_K = 6
fr_x     = ev_ram + 224
fr_y     = ev_ram + 232
fr_ang   = ev_ram + 240         ; hi byte: round the ring
fr_st    = ev_ram + 248         ; FS_*
fr_t     = ev_ram + 256
fr_smk   = ev_ram + 264         ; looks at them in smoke, in a row
fr_cd    = ev_ram + 272         ; frames before they can be smoked for points again
fr_lure  = ev_ram + 280         ; frames since you stood by them (counts down)
fr_an    = ev_ram + 288
fr_bub   = ev_ram + 296         ; bubble tile, 0 none
fr_bt    = ev_ram + 304
k_goal   = ev_ram + 312         ; K's next spot
k_wait   = ev_ram + 314
k_cd     = ev_ram + 316
k_face   = ev_ram + 318
c_cd     = ev_ram + 320         ; crackers ready at 0
sl_want  = ev_ram + 322         ; 5 words: frame each VRAM slot should show
sl_have  = ev_ram + 332
ord_y    = ev_ram + 342         ; 6 words
ord_i    = ev_ram + 354         ; 6 words
; puffs (words, 10.6)
q_x      = ev_ram + 368
q_y      = q_x + NP*2
q_vx     = q_y + NP*2
q_vy     = q_vx + NP*2
q_age    = q_vy + NP*2          ; 0 = none
; sparks and tears: 12 (words, 10.6)
NS = 12
z_x      = q_age + NP*2
z_y      = z_x + NS*2
z_vx     = z_y + NS*2
z_vy     = z_vx + NS*2
z_t      = z_vy + NS*2
z_k      = z_t + NS*2           ; 0 spark, 1 tear
pal_me   = z_k + NS*2           ; 32 bytes
g_warm   = pal_me + 32
g_seen   = g_warm + 2           ; the first press has happened
hud_r    = g_seen + 2
m_rel    = hud_r + 2            ; frames A has been up with it on fire
bt_fr    = m_rel + 2            ; the frame the song's clock was last wound
s_lump   = bt_fr + 2            ; puffs come in fours
wd_x     = s_lump + 2           ; the wind past you
wd_y     = wd_x + 2
s_tick   = wd_y + 2             ; frames since the plume's last picture was worked out
s_clip   = s_tick + 2           ; a column holds more than its strip can
me_key   = s_clip + 2           ; the light on you
s_near   = me_key + 2           ; how much the smoke's coming at us, 0-4
s_lean   = s_near + 2           ; how far to one side of you the wind aims, till it picks again
n_seed   = s_lean + 2           ; the night's own dice: nothing you do shakes them
k_spot   = n_seed + 2           ; K's next stop on the round
co_now   = k_spot + 2           ; the coach line that's up, 0 none
co_t     = co_now + 2           ; ... and for how long
co_rab   = co_t + 2             ; 1 = you've coughed enough to hear about rabbits
m_keep   = co_rab + 2           ; 1 = a pause let go of A, not you
p_wake   = m_keep + 2           ; 1 = somebody's asked if you're okay
pop_c    = p_wake + 2           ; 2 words: 1 = points lost
pop_neg  = pop_c + 4
txt_was  = pop_neg + 2          ; the text map was waiting to go up before we touched it
m_face   = txt_was + 2          ; the way you faced when the stick last knew
m_turn   = m_face + 2           ; frames left of bringing it round
m_off    = m_turn + 2           ; an eighth of how far that is, 10.6
l_ang    = m_off + 2            ; $100 + where the last golden came off (0: none yet), and how many
l_n      = l_ang + 2            ; before it came off there too
co_n     = l_n + 2              ; 6 bytes: how long each coach line has been up, in fours
hud_rk   = co_n + 6             ; 1 = RABBITS is up on the HUD
rab_hi   = hud_rk + 2           ; frames it still flashes
me_who   = rab_hi + 2           ; which of the cast you are
me_look  = me_who + 2           ; the head that's in VRAM
load_now = me_look + 2          ; 1 = the screen's off: straight to VRAM
EV_END   = load_now + 2
.assert EV_END - ev_ram < 1024, error, "ev_fire: state"

OPVCT    = $213D                ; the line the picture's on (SLHV holds it still)
STAT78   = $213F
; the painter's lists, in $7E (words). By screen column:
colp     = SMV                  ; where in the canvas its row 0 would be
c_topy   = SMV + 64             ; the row its strip starts at
c_min    = SMV + 128            ; rows painted this round, and the last
c_max    = SMV + 192
c_omin   = SMV + 256
c_omax   = SMV + 320
c_full   = SMV + 384            ; its strip has moved: send it all, and the map
; by puff:
d_x      = SMV + 448            ; left edge
d_y      = d_x + NP*2           ; top
d_p      = d_y + NP*2           ; its runs
d_cost   = d_p + NP*2
d_cx     = d_cost + NP*2        ; its middle
d_cy     = d_cx + NP*2
s_ord    = d_cy + NP*2          ; far to near
ME_PALS  = SMV + $400           ; your colours, eight ways: body and head, 64 bytes each
.assert ME_PALS + 8*64 <= $10000, error, "ev_fire: your colours"
.assert PUFFS + PF_SIZE <= SMV, error, "ev_fire: smoke drawings"
.import __HIRAM_LAST__
.assert __HIRAM_LAST__ <= $7E0000 + CANV, lderror, "SMOKE FOLLOWS YOU paints from $7E:2800 up"
STRIP_A  = $3000                ; VRAM: 16 strips of 16 rows, for columns 8-23
STRIP_B  = $5000                ; ... 16 of 12, for the rest
FIRE_BG1MAP = $4C00             ; (the control sign borrows this: cards.s puts it back)
FIRE_BG2MAP = $5C00

ST_PLAY  = 0
ST_EAT   = 1
ST_FIT   = 2
ST_SHOUT = 3
ST_BLOW  = 4
ST_END   = 5
ST_SMORE = 6

SM_SEEK  = 0
SM_FEINT = 1
SM_LUNGE = 2
SM_AWAY  = 3

FS_OK    = 0
FS_COUGH = 1
FS_HAPPY = 2

STY_PERF = 0
STY_CHAIN = 2
STY_SMOKED = 4
STY_CAMP = 6
STY_RABBIT = 8

SLOT_TILES = 32                 ; each streamed person: 12 x 2 tiles in a 16 x 2 strip

.segment "EV_FIRE"
.a8
.i16

TIP_HOLD = $01
TIP_GOLD = $02
TIP_WALK = $04
TIP_RAB  = $08
TIP_BACK = $40
TIP_HOT  = $10
TIP_PERF = $20

; SAY string, palette, frames: a callout on row 5
.macro SAY label, pal, time
    ldx #.loword(label)
    stx ptr0
    ldx #(time)
    ldy #(pal)
    jsr say
.endmacro
; you've done it: no need to be told again
.macro KNOWS bit
    lda #(bit)
    tsb tips
.endmacro

ev_fire:
    ENTER_BANK
    jsr f_init
    jsr f_draw
    jsl event_card
    lda #$60                    ; the smoke's ripple and its colours
    sta hdma_sh
    jsr f_hud_all
    jsr canvas_show             ; the smoke, on the subscreen (its map was under the sign)
    lda #SONG_FIRE
    jsl music_play
    jsr beat_start
    jsl event_countdown
    jsr f_hud_all
@loop:
    jsl wait_frame
    lda ev_giveup
    beq @play
    lda g_state
    cmp #ST_END                 ; already over: that result stands
    beq @play
    lda #FAIL_GAVE_UP
    sta g_quit
    bra @end
@play:
    jsr f_update
    jsr f_draw
    jsr f_hud
    jsr smoke_step              ; (last: it makes do with the time that's left)
    lda g_done
    beq @loop
@end:
    lda hdma_sh                 ; the gang stays up (channel 7) till the card's drawn over it, and the
    and #$90                    ; HUD keeps its row gap (4): only the smoke's own two stop
    sta hdma_sh
    stz ts_sh                   ; (the card's big letters go where the smoke's map is)
    jsl wait_frame
    stz TSW
    stz W12SEL
    jsl music_stop
    jsr f_score
    jsl score_card
    stz hdma_sh
    plb
    rtl

.include "fire_smoke.inc"
.include "fire_play.inc"
.include "fire_gang.inc"
.include "fire_draw.inc"
