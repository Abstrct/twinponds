; Shared symbols. Every source file includes this; ca65 turns each .global
; into an export where it is defined and an import everywhere else.

.include "regs.inc"
.include "macros.inc"

; ---------- zero page ----------
.globalzp tmp0, tmp1, tmp2, tmp3, tmp4, tmp5, tmp6, tmp7
.globalzp ptr0, ptr1, ptr2
.globalzp frame, nmi_ready, lag
.globalzp pad, pad_prev, pad_new, pad1, pad2
.globalzp rng
.globalzp inidisp_sh, tm_sh, ts_sh, hdma_sh, cgwsel_sh, cgadsub_sh, mosaic_sh
.globalzp bg1x, bg1y, bg2x, bg2y, bg3x, bg3y
.globalzp txt_dirty, pal_dirty, dmaq_len
.global nmi_load, txt_late, ini_was
.global cg_roll                 ; 1: HDMA rewrites BG1's palettes down the screen; vblank puts the first ones back
.globalzp oam_idx, music_on
.globalzp spr_x, spr_y, spr_tile, spr_attr, spr_size

; ---------- low RAM ----------
.global oam_buf, oam_hi, txt_map, pal_buf, dmaq
.global players, num_players, cur_player, game_mode
; the turn's result: see vars.s for ev_fail / ev_giveup / ev_break rules
.global turn_i, turn_ord, ev_last, turn_order
.global event_on, event_idx, ev_score, ev_fail, ev_stat, ev_giveup, ev_guest, ev_break, ev_style
.global pad_swap, pad_last, pad1_p, pad2_p, pad_claim, est_line
.global records, ev_ram, pause_ok, go_t, g_skip, my_best, night, resumed, g_short
; attract demo (game.s demo_play, boot.s demo_pads)
.global g_mode, demo_on, demo_off, demo_left, demo_mask, demo_real, demo_sp, demo_ev, demo_force

PL_SIZE    = 32
PL_NAME    = 0      ; 8 chars + 0
PL_SPONSOR = 9
PL_SCORES  = 10     ; 7 words
PL_POINTS  = 24     ; medal points (word)
PL_GOLD    = 26
PL_SILVER  = 27
PL_BRONZE  = 28
PL_WHO     = 29     ; which of the cast they are (tools/cast.py)
PL_TOTAL   = 30     ; total event points (word)
MAX_PLAYERS = 12
NUM_EVENTS  = 7
NUM_SPONSORS = 9
EV_RAM_SIZE = 2048

; event ids
EV_BADM  = 0    ; Backyard Badminton
EV_ARCH  = 1    ; Meadow Archery
EV_FIRE  = 2    ; Smoke Follows You
EV_KITE  = 3    ; Go Fly a Kite
EV_PENNY = 4    ; Penny vs Black Flies
EV_DIVE  = 5    ; Polar Dive
EV_SUN   = 6    ; SPF Colin

; game modes
GM_ALL      = 0
GM_SOME     = 1
GM_PRACTICE = 2

; ev_fail values (vars.s)
FAIL_NONE    = 0    ; finished
FAIL_OWN     = 1    ; the event's own fail line (cards.s ev_fails)
FAIL_TIME    = 2    ; out of time
FAIL_GAVE_UP = 3    ; CALL IT A DAY: scored as a failed run
FAIL_OWN2    = 4    ; the event's second fail line (cards.s ev_fails2)

; the cast (cast.s): player_who A = player -> A = who; player_flags -> bit 0 keeps a shirt on;
; head_palette A = player, Y = sprite palette; who_palette A = who, Y = sprite palette
.global player_who, player_flags, head_palette, who_palette, who_pick_free

; ---------- engine routines (bank $80, all jsl/rtl, A8 XY16 in & out) ----------
.global wait_frame, ppu_off, fade_in, fade_out, wait_frames
.global vram_load, vram_fill, vram_clear_all, pal_load, pal_clear, dma_queue
.global oam_clear, oam_put, oam_meta, oam_finish
.global txt_clear, txt_print, txt_print_centre, txt_num, txt_box, txt_fill, txt_char, txt_big, txt_big_centre, txt_plate, txt_planks, txt_ropes, txt_strip, txt_strip_off
.global rand, rand_range, sin8, cos8, div16, mul8
.global set_mode1_defaults, hdma_off
.global music_soft
.global sfx_play, music_play, music_keep, music_stop, audio_tick, audio_init

; text tile numbers inside the BG3 tileset (add 128 = same tile on window fill)
BOARD_DY    = 4     ; screens whose top board is on row 0 sit this much lower
TXT_SPACE   = 0
TXT_BOX     = 64    ; 64..72: TL T TR / L fill R / BL B BR
TXT_METER   = 73    ; 73..77 meter 0/4 .. 4/4
TXT_ARROW_R = 78
TXT_ARROW_L = 79
TXT_HEART   = 80
TXT_MEDAL   = 81
TXT_PLACE   = 92    ; the medals: 1, 2, 3
TXT_SOLID1  = 82
TXT_SOLID2  = 83
TXT_FILL    = 84
TXT_ARROW_U = 85
TXT_ARROW_D = 86
TXT_LEAF    = 87
TXT_DOT     = 88
TXT_CAP     = 95    ; the sawn ends of a callout's strip (txt_strip)
TXT_LIP     = 225   ; ...and its edges, on the rows either side: top end, top, bottom end, bottom
TXT_WIN     = 128   ; txt_bg value for text inside windows

.globalzp txt_bg

; sound effects (tools/audio.py makes them, audio.s sfx_table lists them)
SFX_BLIP    = 0
SFX_SELECT  = 1
SFX_BACK    = 2
SFX_JUMP    = 3
SFX_CRASH   = 4
SFX_COIN    = 5
SFX_WHISTLE = 6
SFX_HORN    = 7      ; ATV beep
SFX_BARK    = 8
SFX_SPLASH  = 9
SFX_BELL    = 10
SFX_GO      = 11
SFX_READY   = 12
SFX_STEP    = 13
SFX_SIP     = 14
SFX_CHEER   = 15
SFX_TICK    = 16
SFX_GROAN   = 17
SFX_LOON    = 18     ; loon call: long, eerie, perfect
SFX_GOOSE   = 19     ; honk
SFX_FIREWORK = 20
SFX_CHOMP   = 21     ; Penny's teeth
SFX_THWACK  = 22     ; racket on birdie
SFX_TWANG   = 23     ; bowstring
SFX_THUNK   = 24     ; arrow in target
SFX_COUGH   = 25
SFX_SQUIRT  = 26     ; sunscreen, rudely
SFX_SIZZLE  = 27
SFX_CAN     = 28     ; pssht: a can opens
SFX_YELP    = 29     ; cold water / sting / sunscreen in the eye
SFX_WHOOSH  = 30     ; swing, gust, falling
SFX_POP     = 31
SFX_ROLL    = 32     ; the drum roll before the champion
NUM_SFX     = 33

; songs (tools/songs.py): original loops, each after the spirit of a favourite
SONG_TITLE     = 0     ; Wheat Kin
SONG_MENU      = 1     ; Wagon Heel
SONG_BADM      = 2     ; El Birdio
SONG_ARCH      = 3     ; The Arrows Are Dead
SONG_FIRE      = 4     ; Wish You Were Smoke-Free
SONG_KITE      = 5     ; High and Not Dry
SONG_PENNY     = 6     ; Hide Yo Flies
SONG_DIVE      = 7     ; O-Freeze-Lia
SONG_SUN       = 8     ; Too Pale for Everyone
SONG_STANDINGS = 9     ; Decent Times
SONG_PODIUM    = 10    ; The Old A-Frame
SONG_CREDITS   = 11    ; Brief Chapter
NUM_SONGS      = 12
SONG_JINGLE_WIN    = 12   ; result jingles (one-shot, sfx_result)
SONG_JINGLE_FAIL   = 13
SONG_JINGLE_RECORD = 14
.global sfx_result
.global wood_top, wood_n, wood_on, wood_dirty, wood_light, wood_build    ; text.s: the light on the boards
