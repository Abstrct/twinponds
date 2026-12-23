; Event intro card, score card, event standings + medal table, final table,
; the shared "lock input, then PRESS A / choose" wait, and the countdown
.p816
.smart -
.include "globals.inc"
.include "screens.inc"

.import rank_place, g_choice, par_calc, par_g, par_s, par_b, practice_back
.export c_order, c_place, c_champs, c_buf, card_wait, champ_names, why_line
.export records_board, pick_one, card_sting, podium_line, split_line

CARD_LOCK = 40                  ; frames every card ignores input for
INTRO_LOCK = 105                ; UP NOW card in a multiplayer game (after the fade-in):
                                ; ~2 s from the card showing to PRESS A, time to hand the pad over
STAND_LOCK = 90                 ; a field's standings and the medal table: everyone gets a look

REC_ROW = 16 * NUM_EVENTS        ; records: rank-major, 5 rows of (5 events x 16 bytes)

.segment "BSS"
c_rank:       .res 1            ; score_card: place on the cabin wall, $FF = none
c_brk:        .res 1            ; score_card: 1 = ev_break adds up, show the sum
c_floor:      .res 1            ; break_ok: 1 = the sum is below 0 and the score is 0 (NEVER BELOW 0)
c_forf:       .res 1            ; break_ok: 1 = a failed run forfeits the bonus (grey FORFEIT row)
c_si:         .res 1            ; score_card: ev_stat index of the line being drawn
c_margin:     .res 2            ; score_card: lead over the old record
c_y:          .res 1            ; score_card: row being drawn
c_nst:        .res 1            ; score_card: stat lines shown (card_plan)
c_note:       .res 1            ; score_card: reason lines shown (0-2, c_noteptr)
c_noteptr:    .res 2
c_keep:       .res 1            ; card_plan: the stat pick (0 / 1) kept when only one fits
c_sub:        .res 1            ; card_plan: style sub-rows shown under + STYLE (style_rows)
c_nobump:     .res 1            ; score_card: SO LONG, NAME! 0 own row, 1 none, 2 on the board line
c_noover:     .res 1            ; score_card: 1 = no room for +214 OVER NAME
c_fsplit:     .res 1            ; break_ok: forfeit rows (0, 1, or 2 = itemised)
c_fa:         .res 2            ; break_ok: an itemised forfeit's counted part (TOKENS X50)
c_fb:         .res 2            ; ...and the rest (STYLE)
c_fitem:      .res 1            ; break_ok: 1 = the forfeit is itemised (c_fa, c_fb)
c_fall:       .res 1            ; card_plan: 1 = an itemised forfeit squeezed into one row (card_fsall)
c_rr1:        .res 1            ; score_card: rows that flash for a new record (0 = none)
c_rr2:        .res 1
c_n:          .res 1            ; card_plan rows / card_nav option count
c_bsp:        .res 1            ; card_plan: base sub-rows shown under the base (0 or 2: card_bsplit)
c_bcnt:       .res 2            ; card_plan: the base split's count (seconds left)
c_nsrc:       .res 1            ; style_rows: style sources that add up to the bonus (0 = none)
c_smask:      .res 1            ; style_pick: ev_style slots printed by name (the rest: OTHER STYLE)
c_sfor:       .res 1            ; 1 = the style sub-rows hang under the FORFEIT row
c_pdet:       .res 1            ; break_ok: 1 = the penalty row says its count (TACKLES 3 AT 150)
c_gap:        .res 1            ; card_plan: 1 = a 4 px gap between the stats and the sum
c_nsr:        .res 1            ; sub-rows drawn (c_srow)
c_srow:       .res 8            ; their text rows, top down: card_hdma opens a 4 px gap above each
c_tmsv:       .res 2            ; tm_sh / ts_sh while a card hides the sprites
c_hdma:       .res 88           ; card_hdma: BG3VOFS table (3 bytes an entry)
c_drop:       .res 88 * 2       ; card_drop: the same, on its way down; one shown while the other's written
c_cell:       .res 2
c_rows:       .res 2            ; row_stretch: rows to spread
c_val:        .res 2
c_li:         .res 2
c_fl = c_cell                   ; final_lines: rows free, why / split wanted, lines wanted
                                ; (4 bytes: c_cell and c_val, free by then)
c_fdef:       .res 1            ; final_table: where the cursor starts
c_order:      .res MAX_PLAYERS  ; final_sort: players by medal points, golds, total
c_place:      .res MAX_PLAYERS  ; final_sort: 0-based place, shared by equal keys
c_champs:     .res 1            ; players sharing first place (0 = nobody medalled)
c_tie:        .res 1            ; final_sort: what put first place first (tie_reason)
c_bot:        .res 1            ; draw_table: the box's bottom row
c_next:       .res 1            ; next event in this competition ($FF = none)
c_done:       .res 1            ; events finished / in this competition
c_total:      .res 1
c_mk:         .res 2            ; (its high byte stays 0: it's an index too)
c_page:       .res 1            ; records_board page (event)            ; draw_table: jersey marker / palette counter
; card_wait inputs
c_row:        .res 1            ; prompt row
c_opts:       .res 1            ; 0 = single prompt, 1 = RETRY/OTHER/MENU, 2 = REMATCH/1 EVENT/NEW GAME
c_casty:      .res 1            ; table_cast: where they stand
c_castm:      .res 1            ; ...and 0 = in their final medals
c_cast:       .res 1            ; event_standings: medallists under the table (0-3)
c_face:       .res 1            ; whose picture is on the board (rank)
c_hook:       .res 1            ; per-frame extras: 1 backdrop, 2 the field under a table, 4 ticker, 16 the medallists
c_bg:         .res 1            ; txt_bg for the prompt
c_blink:      .res 1            ; single prompt blinks
c_lock:       .res 1            ; frames of lockout left
c_relc:       .res 1            ; quiet frames still needed before arming
c_relq:       .res 1            ; quiet frames a card needs (card_setup: REL_FRAMES)
p_try:        .res 1            ; Practice, one player: goes at this event this sitting
p_best:       .res 2            ; and the best of them
.export p_try, p_best
c_hint:       .res 1            ; LET GO OF THE BUTTONS is showing (frames, to 255)
c_esc:        .res 1            ; 1 = a tapper may get through once LET GO has been up a while
c_chain:      .res 1            ; the last card was tapped through: the next one needs a real let-go
c_viaesc:     .res 1            ; this card_wait armed through the tapper's way out
c_seen:       .res 1            ; a button went down during this card_wait
c_bok:        .res 1            ; 1 = B leaves (card_wait -> $FF): Practice, the intro card
c_pre:        .res 3            ; grey line on the prompt row while locked (address 0 = none)
c_rattr:      .res 1            ; row_line: attr
c_def:        .res 1            ; c_opts: the choice the cursor starts on
c_prompt:     .res 2            ; single prompt string (this bank)
c_sel:        .res 1
c_len:        .res 2
c_tpos:       .res 2            ; ticker scroll position in c_buf
c_tick:       .res 1            ; frames to the next ticker step
c_ti:         .res 2
c_tn:         .res 1
; countdown
c_tune:       .res 1            ; frames of hush before a card's tune starts (0 = it has, or none)
c_k:          .res 1            ; tonight: the player looked at
c_pl:         .res 1            ; tonight: earlier players who beat this score
c_eq:         .res 1            ; ...or match it
c_who:        .res 1            ; ...the best of them
c_best:       .res 2            ; ...and their score
c_fast:       .res 1            ; a retry in Practice: A cuts the count to GO!
c_cf:         .res 1            ; event_countdown: size of the number (0 big, 1 small, 2 settled)
c_h:          .res 1            ; the big winner (hero_*): 0 none, 1 on the standings, 2 on the final table
c_hi:         .res 2            ; ...their index in rank_order / c_order (high byte 0)
c_hk:         .res 2            ; ...the pose in VRAM ($FF none; high byte 0)
c_hm:         .res 2            ; hero_dress
c_hx:         .res 2
c_hy:         .res 2
c_hr:         .res 1            ; ...the row their nameplate hangs on
c_ho:         .res 1            ; the others: how many are placed so far
c_cd:         .res 2
c_cw:         .res 1
c_ccol:       .res 1
c_cattr:      .res 1
c_ct:         .res 1
c_cr:         .res 1
c_ch:         .res 1
c_ck:         .res 1
.segment "HIBSS"                ; bank $7E: long addressing only
; text buffer: doubled line breaks, champions' names, the medal ticker
C_BUF_LEN = 320
c_buf:        .res C_BUF_LEN
c_pal:        .res 64           ; the text palettes while a sign is up (sign_draw)
c_bumped:     .res 9            ; score_card: the name that fell off the board
c_split:      .res 1            ; final_sort: a points tie split by medals (split_reason)

.segment "SCREENS"
.a8
.i16

; helper: ptr0 = entry A of the .addr table at ptr1 (same bank as table)
table_ptr:
    A16
    and #$00FF
    asl a
    tay
    lda [ptr1],y
    sta ptr0
    A8
    lda ptr1+2
    sta ptr0+2
    rts

; X = cell -> print event string table entry (ptr1 table, event_idx), A = attr
print_ev_entry:
    pha
    phx
    lda event_idx
    jsr table_ptr
    plx
    pla
    jsl txt_print
    rts

print_ev_entry_c:
    pha
    phx
    lda event_idx
    jsr table_ptr
    plx
    pla
    jsl txt_print_centre
    rts

; the same in the big letters
big_ev_entry_c:
    pha
    phx
    lda event_idx
    jsr table_ptr
    plx
    pla
    jsl txt_big_centre
    rts

; ------------------------------------------------------------------
; sign_draw: the event's cedar sign (tools/art_cards.py): 26 rows of text map
; and up to 128 tiles for the spare room behind the map (VRAM $4C00, tiles
; 384-511), in its own version of the text palettes. sign_done puts those back.
VRAM_SIGN  = VRAM_BG3MAP + $400
SIGN_MAP   = 26*64
SIGN_TILES = 128*16
sign_draw:
    .a8
    lda event_idx
    A16
    and #$00FF
    asl a
    asl a
    tax
    lda f:sign_table,x
    sta ptr0
    lda f:sign_table+2,x
    sta ptr0+2
    ldy #SIGN_MAP-2
@m:
    lda [ptr0],y
    tyx
    sta txt_map,x
    dey
    dey
    bpl @m
    lda ptr0
    clc
    adc #SIGN_MAP
    sta ptr0
    lda #SIGN_TILES
    sta tmp0
    ldx #$0000                  ; the text colours, for sign_done
@p:
    lda pal_buf,x
    sta f:c_pal,x
    inx
    inx
    cpx #64
    bne @p
    A8
    ldx #VRAM_SIGN
    lda #$80
    jsl dma_queue
    PLOAD 0, sign_pal, 32
    lda #$01
    sta txt_dirty
    jsl wait_frame              ; (dark) tiles and map are in before the fade
    rts

sign_done:
    .a8
    lda event_idx
    cmp #EV_FIRE
    beq @wait
    jsr card_restore            ; the sprites are back in the frame the sign goes
@wait:
    jsl txt_clear               ; the sign is gone before its colours are
    jsl wait_frame
    lda event_idx               ; and what was under its tiles goes back: the
    cmp #EV_FIRE                ; big letters, or some of the campfire's smoke
    beq @smoke
    jsr big_back
    bra @tiles
@smoke:
    LDPTR0 fire_gap
    jsr sign_room
@tiles:
    ldx #$0000
    A16
@p:
    lda f:c_pal,x
    sta pal_buf,x
    inx
    inx
    cpx #64
    bne @p
    A8
    lda #$01
    sta pal_dirty
    rts

big_back:
    LDPTR0 big_tiles
sign_room:                      ; ptr0 = 2 KB for the signs' room, next vblank
    ldx #SIGN_TILES
    stx tmp0
    ldx #VRAM_SIGN
    lda #$80
    jsl dma_queue
    rts

; ------------------------------------------------------------------
; event_card: the event has loaded its scene (screen may be dark).
; Draws the briefing, fades in, waits for A, clears the text layer.
event_card:
    .a8
    stz pause_ok
    lda g_skip                  ; one more go in Practice: no card, just the count
    sta c_fast
    beq @card
    stz g_skip
    jsl txt_clear
    jsr tune_now
    jsl fade_in
    rtl
@card:
    jsr card_hide_obj           ; no sprite over the box (back once it's read)
    jsl txt_clear
    jsr sign_draw               ; its name, goal and controls are drawn on it
    lda #TXT_WIN
    sta txt_bg
    ; who is up, and the record to beat
    lda #($20 | (TP_YELLOW << 2))
    sta tmp6
    lda cur_player
    ldx #(20*32 + 3)
    jsl print_player_name
    jsr solo_best               ; solo, and not the first go: the score to beat is
    beq @rec                    ; their own (the record is the gold line under it)
    PRINT 17, 20, TP_GREY, str_best
    bra @num
@rec:
    PRINT 18, 20, TP_GREY, str_rec
    jsr record_ptr
    A16
    lda records,x
    sta tmp1
    A8
@num:
    ldx #(20*32 + 22)
    ldy #5
    lda #($20 | (TP_WHITE << 2))
    jsl txt_num
    ; going solo: the medal lines
    lda num_players
    cmp #$01
    bne @beat
    jsl par_calc
    ldx #(22*32)
    stx tmp5
    jsr par_line
    bra @nopar
@beat:
    jsr beat_line               ; or who leads tonight, and with what
@nopar:
    stz txt_bg
    jsl face_open               ; and whose go it is, in person
    jsl fade_in
    ; Practice, the first player's card: B goes back to the event list
    LDPTR0 str_ready
    stz c_bok
    lda game_mode
    cmp #GM_PRACTICE
    bne @prompt
    lda turn_i
    ora demo_on                 ; (a demo has no event list to go back to)
    bne @prompt
    inc c_bok
    LDPTR0 str_ready_b
@prompt:
    ldx #((CARD_LOCK - 16) << 8)   ; the fade-in counts towards the lockout
    lda num_players
    cmp #$02
    bcc @solo
    ldx #(INTRO_LOCK << 8)      ; a new player is up: the last one's mashing must not start it
@solo:
    lda #24
    jsr card_setup
    lda #$01
    sta c_blink
    lda #TXT_WIN
    sta c_bg
    lda #8                      ; the last result's tune plays on, or this starts it
    sta c_tune
    lda num_players
    cmp #$02
    bcc @w
    lda #REL_NEXT               ; and the last one's rhythm of taps must stop
    sta c_relq
    stz c_esc                   ; however long they keep tapping
    ; what the wait is for: "HAND THE PAD TO KEV"
    jsr buf_reset
    LDPTR0 str_pass
    jsr buf_str
    lda cur_player
    jsr buf_name
    jsr buf_term
    A16
    lda #.loword(c_buf)
    sta c_pre
    A8
    lda #^c_buf
    sta c_pre+2
@w:
    jsl card_wait
    stz c_bok
    pha
    jsr sign_done
    jsl face_close
    jsr card_restore
    pla
    cmp #$FF
    bne @go
    jml practice_back           ; game.s: unwinds the event, back to the list
@go:
    jsl pad_claim               ; whoever answered the card plays the turn
    rtl

; card_setup: ptr0 = single prompt (this bank), A = row, X lo = hook, X hi = lockout
card_setup:
    sta c_row
    A16
    lda ptr0
    sta c_prompt
    txa
    A8
    sta c_hook
    xba
    sta c_lock
    stz c_opts
    stz c_tune
    stz c_def
    stz c_blink
    stz c_bg
    lda #REL_FRAMES
    jsr alone
    bcc @r
    lda #REL_ALONE              ; nobody to hand over to: any clean let-go will do
@r:
    sta c_relq
    lda #$01
    sta c_esc
    A16
    stz c_pre
    A8
    rts

; Practice with one player? carry set = yes (A kept)
alone:
    pha
    lda game_mode
    cmp #GM_PRACTICE
    bne @no
    lda num_players
    cmp #$01
    bne @no
    pla
    sec
    rts
@no:
    pla
    clc
    rts

; X = byte offset of records[event_idx]
record_ptr:
    lda event_idx
    A16
    and #$00FF
    asl a
    asl a
    asl a
    asl a
    tax
    A8
    rts

; par_line: tmp5 = cell at the start of a row inside a window ->
; "SOLO  [gold] 2500  [silver] 1667  [bronze] 833" (par_calc first)
par_line:
    A16
    lda tmp5
    clc
    adc #3
    tax
    A8
    LDPTR0 str_solo
    lda #($20 | (TP_GREY << 2))
    jsl txt_print
    stz tmp6
@k:
    lda tmp6
    TAXB
    lda f:medal_tp,x
    sta tmp7
    lda tmp6
    clc
    adc #(TXT_PLACE + TXT_WIN)
    sta tmp2
    lda tmp6                    ; column 9 + k*7
    asl a
    asl a
    asl a
    sec
    sbc tmp6
    clc
    adc #9
    A16
    and #$00FF
    clc
    adc tmp5
    tax
    A8
    lda tmp7
    jsl txt_char
    inx
    phx
    lda tmp6
    asl a
    TAYB
    A16
    lda par_g,y
    sta tmp1
    A8
    plx
    ldy #5
    lda #($20 | (TP_WHITE << 2))
    jsl txt_num
    inc tmp6
    lda tmp6
    cmp #3
    bne @k
    rts

; tonight: how ev_score sits among the players who have already been up:
; c_pl beat it, c_eq match it; c_who / c_best = the best of them so far
tonight:
    .a8
    stz c_pl
    stz c_eq
    stz c_who
    stz c_best
    stz c_best+1
    stz c_k
@l:
    lda c_k
    cmp turn_i
    bcs @x
    TAXB
    lda turn_ord,x
    jsl player_offset
    stx c_cell
    A16
    lda event_idx
    and #$00FF
    asl a
    clc
    adc c_cell
    tax
    lda players+PL_SCORES,x
    cmp ev_score
    A8
    bcc @worse
    beq @even
    inc c_pl
    bra @worse
@even:
    inc c_eq
@worse:
    A16
    lda players+PL_SCORES,x
    cmp c_best
    beq @n
    bcc @n
    sta c_best
    A8
    lda c_k
    TAXB
    lda turn_ord,x
    sta c_who
@n:
    A8
    inc c_k
    bra @l
@x:
    rts

; "TO BEAT: KEV 2340" on row 22 of the sign (first up: YOU'RE UP FIRST)
beat_line:
    lda turn_i
    beq @first
    jsr tonight
    ldx c_best
    beq @none
    jsr buf_reset
    LDPTR0 str_tobeat
    jsr buf_str
    lda c_who
    jsr buf_name
    lda #' '
    jsr buf_ch
    A16
    lda c_best
    sta tmp1
    A8
    jsr buf_num
    jsr buf_term
    LDPTR0 c_buf
    bra @p
@none:
    LDPTR0 str_beatnone
    bra @p
@first:
    LDPTR0 str_first
    lda ev_last
    beq @p
    LDPTR0 str_lastcall
@p:
    ldx #(22*32)                ; (the sign has colours of its own: white is one that's left)
    lda #($20 | (TP_WHITE << 2))
    jsl txt_print_centre
    rts

; solo_best: A = 1 and tmp1 = tonight's best on this event, or A = 0
solo_best:
    lda num_players
    cmp #$01
    bne @no
    lda demo_on
    bne @no
    lda event_idx
    asl a
    TAXB
    A16
    lda my_best,x
    sta tmp1
    A8
    beq @no
    lda #$01
    rts
@no:
    lda #$00
    rts

; place_line: right of the name on the result card: tonight's place so far,
; or, solo, how it did against their own best
place_line:
    lda c_rank                  ; (a new record says LEGENDARY! there)
    jeq @x
    lda num_players
    cmp #$01
    jeq @solo
    lda turn_i
    jeq @x
    ldx ev_score                ; (nothing is no place)
    jeq @x
    jsr tonight
    lda c_pl
    bne @ord
    lda c_eq
    bne @tied
    LDPTR0 str_lead
    lda #($20 | (TP_GREEN << 2))
    jmp @p
@tied:
    LDPTR0 str_tiedfirst
    lda #($20 | (TP_CYAN << 2))
    jmp @p
@ord:
    jsr buf_reset
    lda c_pl
    inc a
    jsr buf_byte
    lda c_pl
    cmp #$03
    bcc @sfx
    lda #$03
@sfx:
    sta c_k
    asl a
    clc
    adc c_k
    TAXB
    A16
    txa
    clc
    adc #.loword(str_ords)
    sta ptr0
    A8
    lda #^str_ords
    sta ptr0+2
    jsr buf_str
    LDPTR0 str_of3
    jsr buf_str
    lda #' '
    jsr buf_ch
    lda turn_i
    inc a
    jsr buf_byte
    jsr buf_term
    LDPTR0 c_buf
    lda #($20 | (TP_WHITE << 2))
    jmp @p
@solo:
    jsr solo_best
    jeq @x
    A16
    lda ev_score
    cmp tmp1
    A8
    beq @old
    bcc @old
    LDPTR0 str_bestyet
    lda #($20 | (TP_GREEN << 2))
@p:
    ldx #(5*32 + NORTH_COL)
    jsl txt_print
@x:
    rts
@old:
    ldx #(5*32 + NORTH_COL)
    LDPTR0 str_best
    lda #($20 | (TP_GREY << 2))
    jsl txt_print
    ldx #(5*32 + COL_V)
    ldy #5
    lda #($20 | (TP_WHITE << 2))
    jsl txt_num
    rts

; the event's own tune, quietly, now
tune_now:
    stz c_tune
    lda event_idx
    clc
    adc #SONG_BADM
    jsl music_play
    jsl music_soft
    rts

str_best:        .byte "BEST", 0
str_tobeat:      .byte "TO BEAT: ", 0
str_beatnone:    .byte "TO BEAT: ANYTHING AT ALL", 0
str_first:       .byte "YOU'RE UP FIRST. SET THE BAR", 0
str_lead:        .byte "IN FRONT!", 0
str_lastcall:    .byte "LAST CALL! DOUBLE POINTS!", 0
str_tiedfirst:   .byte "TIED 1ST", 0
str_bestyet:     .byte "BEST YET!", 0
str_ords:        .byte "ST", 0, "ND", 0, "RD", 0, "TH", 0
str_rec:         .byte "REC", 0
str_ready:       .byte "PRESS A", 0
str_ready_b:     .byte "A READY    B OTHER EVENT", 0
str_pass:        .byte "HAND THE PAD TO ", 0
str_solo:        .byte "SOLO", 0

; ------------------------------------------------------------------
; score_card: overlay with the result of the turn (ev_score, ev_fail, ev_stat,
; ev_break). ev_fail: 0 finished, 1 the event's own wipe-out line, 2 out of
; time, 3 gave up (pause menu), 4 the event's second fail line (ev_fails2).
; The event decides ev_fail itself, give-ups included (one header for all
; seven, GAVE UP!, the reason line under the sum says what it cost): a CALL IT A DAY that
; lands after the run was already over (won or lost) changes nothing.
; A score that makes the event's top 5 goes on the cabin wall; a new #1
; gets the full moment.
; Every text line sits 16 px apart (rows 3, 5, then CARD_TOP.. in steps of 2,
; PRESS A on 23 with at least one blank row above it), whatever the result,
; a 0 included; a grey sub-row sits 12 px under the line above it (card_hdma):
;     WIPED OUT!                  (red: why the run ended; a finish is
;                                  green, card_finish: DELIVERED!)
;     PLAYER 1   LEGENDARY!    (the cheer only for a new record)
;     METRES             812      (the event's picked stats, card_stat_pick,
;     WIPEOUTS             3       card_stat_pick_fail for a failed run)
;     RIDE               220      (ev_break: base, always shown)
;       DELIVERY       1500       (grey base sub-rows on a finish: card_bsplit)
;       29 SEC AT 20    580
;   + STYLE              970      (bonus / penalty rows only when not 0)
;       TIGHT ROUNDING  470       (grey style sub-rows: ev_style,
;       OTHER STYLE     500        card_style_labels; ITEMISED STYLE below)
;   - TACKLES 3 AT 150   450      (the true cost, never clamped; the count
;                                  when card_pcount says it)
;   = SCORE                0
;     FORFEIT TOKENS X50 100      (grey: card_forfeit, a failed run; itemised
;     FORFEIT STYLE      160       by card_fsplit, else one row)
;   SCORES NEVER GO BELOW 0       (grey: the sum is under 0)
;   NOT DELIVERED. NO TOKENS!     (a failed run: card_fail_note)
;     #3 ON THE CABIN WALL!    (and who fell off it, or a new record)
; When ev_break doesn't add up to ev_score (break_ok) the sum rows are left
; out and SCORE stands alone under the stats. A full card gives way in
; card_plan's order (the second stat first; the sum rows never).
CARD_TOP  = 7                   ; first content row
CARD_ROWS = 7                   ; content rows 7, 9 .. 19: row 21 stays blank above PRESS A
CARD_Q    = CARD_ROWS * 4       ; the budget in 4 px steps (card_plan): sub-rows are 12 px
CARD_GAPROW = 22                ; always blank inside the box: card_hdma's 4 px gaps show its top
COL_L = 4                       ; stat labels and the + - = signs
COL_S = 6                       ; sum labels
COL_V = 23                      ; numbers, 5 wide (ends in column 27)
STY_L = 7                       ; style sub-rows: labels (14 wide, to column 20)
STY_V = 21                      ; ...and points, 5 wide (ends in column 25)
STYLE_N = 5                     ; ev_style words (vars.s)
NORTH_COL = 18                  ; LEGENDARY! on the name row (names end by column 16)
NAME_COL = 9                    ; (their snapshot is left of it)
HEAD_COL = 3                    ; the header's centred on what's left of its row
REL_NEXT = 30                   ; quiet frames before a card hands over to the next player

score_card:
    .a8
    stz pause_ok
    stz go_t
    stz ev_giveup
    jsr hud_keep                ; the HUD stays put until the card covers it
    stz txt_dirty               ; (the event has wiped its text by now: that can wait too)
    lda event_idx               ; (the campfire keeps smoke under the letters: that goes first)
    cmp #EV_FIRE
    bne @late
    lda tm_sh
    sta c_tmsv
    and #$FE
    sta tm_sh
    lda ts_sh
    sta c_tmsv+1
    and #$FE
    sta ts_sh
@late:
    jsr big_back
    jsl wait_frame
    jsr rec_insert
    jsr break_ok
    lda #$00
    rol a
    sta c_brk                   ; 1 = show the arithmetic
    ; the card hides the event's text edge to edge on its rows, so no HUD
    ; letters peek out beside the box
    ldx #(1*32)
    A16
    lda #$1920                  ; 32 x 25
    sta tmp1
    A8
    stz tmp2
    lda #$00
    jsl txt_fill
    ldx #(1*32 + 1)
    A16
    lda #$191E                  ; 30 x 25
    sta tmp1
    A8
    lda #($20 | (TP_ORANGE << 2))
    jsl txt_box
    ROPES 0, 5, 26, 1
    lda #TXT_WIN
    sta txt_bg
    lda ev_fail
    beq @finished
    cmp #$02
    beq @timeout
    cmp #$03
    beq @gaveup
    LDPTR1 ev_fails             ; 1: the event's own line
    lda ev_fail
    cmp #$04
    bcc @own
    LDPTR1 ev_fails2            ; 4: its second one
@own:
    ldx #(2*32 + HEAD_COL)
    lda #($20 | (TP_RED << 2))
    jsr big_ev_entry_c
    bra @name
@gaveup:
    LDPTR0 str_gave_up
    bra @over
@timeout:
    LDPTR0 str_out_of_time
@over:
    ldx #(2*32 + HEAD_COL)
    lda #($20 | (TP_ORANGE << 2))
    jsl txt_big_centre
    bra @name
@finished:
    jsr part_header             ; a finish short of the full set?
    bcs @name
    LDPTR1 card_finish          ; the event's own finish line
    ldx #(2*32 + HEAD_COL)
    lda #($20 | (TP_GREEN << 2))
    jsr big_ev_entry_c
@name:
    lda #($20 | (TP_YELLOW << 2))
    sta tmp6
    lda cur_player
    ldx #(5*32 + NAME_COL)
    jsl print_player_name
    jsr place_line
    jsr card_plan               ; -> c_y: the block sits in the middle
    ; the event's picked stats, c_nst of them (a label of 0 = unused): both,
    ; or the one card_stat_keep names, or none
    stz tmp7
@stat:
    lda tmp7
    cmp #$02
    jcs @stats_done
    lda c_nst
    cmp #$02
    beq @shown
    cmp #$01
    jne @nostat
    lda c_keep
    cmp tmp7
    jne @nostat
@shown:
    lda event_idx
    asl a
    clc
    adc tmp7
    TAXB
    lda ev_fail
    bne @spf
    lda f:card_stat_pick,x
    bra @sp
@spf:
    lda f:card_stat_pick_fail,x ; a failed run shows what still counted
@sp:
    sta c_si
    lda event_idx
    asl a
    asl a
    clc
    adc c_si
    A16
    and #$00FF
    asl a
    tax
    lda f:card_stat_labels,x
    jeq @nostat
    sta ptr0
    A8
    lda #^card_stat_labels
    sta ptr0+2
    lda #COL_L
    jsr cy_cell
    lda #($20 | (TP_WHITE << 2))
    jsl txt_print
    lda c_si
    asl a
    TAYB
    A16
    lda ev_stat,y
    sta tmp1
    A8
    lda event_idx               ; "2 OF 6": a count out of ev_stat 3 (card_stat_of)
    asl a
    asl a
    clc
    adc c_si
    TAXB
    A8
    lda f:card_stat_of,x
    bne @of
    lda #COL_V
    jsr cy_cell
    ldy #5
    lda #($20 | (TP_CYAN << 2))
    jsl txt_num
    jsr next_row
    jmp @nostat
@of:
    lda #(COL_V - 4)
    jsr cy_cell
    ldy #3
    lda #($20 | (TP_CYAN << 2))
    jsl txt_num
    LDPTR0 str_of3
    lda #(COL_V - 1)
    jsr cy_cell
    lda #($20 | (TP_WHITE << 2))
    jsl txt_print
    A16
    lda ev_stat+6
    sta tmp1
    A8
    lda #(COL_V + 3)
    jsr cy_cell
    ldy #2
    lda #($20 | (TP_CYAN << 2))
    jsl txt_num
    jsr next_row
@nostat:
    A8
    inc tmp7
    jmp @stat
@stats_done:
    lda c_brk
    beq @plain
    lda c_gap                   ; stats above the sum: 4 px more between them
    beq @sum                    ; (card_plan)
    lda c_y
    sta c_srow                  ; (always the first: c_nsr is 0 here)
    inc c_nsr
@sum:
    jsr break_lines             ; base, then bonus / penalty unless 0
    lda #('=' - 32 + TXT_WIN)
    sta tmp2
    lda #COL_L
    jsr cy_cell
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_char
    lda #COL_S
    bra @score
@plain:
    lda #COL_L
@score:
    jsr cy_cell
    LDPTR0 str_score
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_print
    A16
    lda ev_score
    sta tmp1
    A8
    lda #COL_V
    jsr cy_cell
    ldy #5
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_num
    jsr next_row
    lda c_brk
    beq @why
    jsr forfeit_line            ; FORFEIT TOKENS X50 100 (grey, not in the sum)
    lda c_floor
    beq @why
    lda c_y                     ; base + bonus - penalty < 0: the score stops at 0
    jsr row_cell
    LDPTR0 str_floor
    lda #($20 | (TP_GREY << 2))
    jsl txt_print_centre
    jsr next_row
@why:
    ; a failed run: why it scored what it did (one or two lines)
    lda c_note
    beq @rec
    A16
    lda c_noteptr
    sta ptr0
    A8
    lda #^card_fail_note
    sta ptr0+2
    ldy #$0000
    jsr note_line
    lda c_note
    cmp #$02
    bcc @rec
    jsr note_line
@rec:
    ; the cabin wall
    stz c_rr1
    stz c_rr2
    lda c_rank
    jmi @sfx
    jne @board
    lda c_y
    sta c_rr1
    jsr row_cell
    LDPTR0 str_new_record
    lda #($20 | (TP_PINK << 2))
    jsl txt_print_centre
    jsr next_row
    ; LEGENDARY! on the name row, right of the name: never squeezed out
    lda #5
    sta c_rr2
    ldx #(5*32 + NORTH_COL)
    LDPTR0 str_we_north
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_print
    ; "+214 OVER SUITGUY": the old #1 is now #2
    lda c_noover
    jne @sfx
    jsr buf_reset
    lda #'+'
    jsr buf_ch
    A16
    lda c_margin
    sta tmp1
    A8
    jsr buf_num
    LDPTR0 str_over
    jsr buf_str
    jsr record_ptr
    A16
    txa
    clc
    adc #.loword(records + REC_ROW + 2)
    sta ptr0
    A8
    stz ptr0+2
    jsr buf_str
    jsr buf_term
    lda c_y
    jsr row_cell
    LDPTR0 c_buf
    lda #($20 | (TP_CYAN << 2))
    jsl txt_print_centre
    jmp @sfx
@board:
    ; "#3 ON THE CABIN WALL!" and whoever fell off it
    ; (a card with no row to spare says both on one: #3! SO LONG, NAME!)
    jsr buf_reset
    lda #'#'
    jsr buf_ch
    lda c_rank
    inc a
    jsr buf_byte
    lda c_nobump
    cmp #$02
    beq @merged
    LDPTR0 str_on_board
    jsr buf_str
    jsr buf_term
    lda c_y
    jsr row_cell
    LDPTR0 c_buf
    lda #($20 | (TP_GREEN << 2))
    jsl txt_print_centre
    jsr next_row
    lda c_nobump
    bne @sfx
    jsr buf_reset
    jsr so_long
    lda #($20 | (TP_GREY << 2))
    bra @bump
@merged:
    lda #'!'
    jsr buf_ch
    lda #' '
    jsr buf_ch
    jsr so_long
    lda #($20 | (TP_GREEN << 2))
@bump:
    pha
    lda c_y
    jsr row_cell
    LDPTR0 c_buf
    pla
    jsl txt_print_centre
@sfx:
    stz txt_bg
    PLANKS 2, 4, 28, 18         ; (not row 22: card_hdma's gaps show it)
    jsr photo_frame
    LDPTR0 str_press_a
    ldx #(CARD_LOCK << 8)
    lda c_rank
    bne @nf
    ldx #((CARD_LOCK << 8) | 8)  ; the record banner flashes
@nf:
    lda #23
    jsr card_setup
    lda #TXT_WIN
    sta c_bg
    ; someone else is up next: a rhythm of taps from this run must stop
    ; before the card goes (the next one asks the same)
    lda turn_i
    inc a
    cmp num_players
    bcs @last
    lda #REL_NEXT
    sta c_relq
@last:
    jsr card_drop               ; down it comes
    lda event_idx
    cmp #EV_FIRE
    beq @fire
    jsr card_hide_obj           ; no sprite over the box: they go in the frame it lands
    bra @hid
@fire:
    lda tm_sh
    and #$EF
    sta tm_sh
    lda ts_sh
    and #$EF
    sta ts_sh
@hid:
    lda ev_fail                 ; how they took it
    bne @ow
    ldx ev_score
    beq @ow
    lda c_rank                  ; (on the cabin wall?)
    bmi @soso
    lda #$01
    bra @took
@soso:
    lda #$00
    bra @took
@ow:
    lda #$02
@took:
    jsl face_result
    jsr photo_open
    lda #40                     ; a breath after the jingle, then the event's own tune
    sta c_tune
    jsl card_wait
    jsl fade_out
    jsl face_close
    jsr card_restore
    rtl

; photo_frame: a snapshot's white edge on the card's top left corner, 6 x 6 cells at (2, 0), dark inside
; till the card has landed. Then (photo_open) whoever it is shows through it (face_result), the event behind them
photo_open:
    .a8
    ldx #(64 + 3*2)
    A16
@r:
    stz txt_map,x
    stz txt_map+2,x
    stz txt_map+4,x
    stz txt_map+6,x
    txa
    clc
    adc #64
    tax
    cpx #(64*5)
    bcc @r
    A8
    lda #$01
    sta txt_dirty
    rts
photo_frame:
    .a8
    ldx #$0000
    ldy #(2*2)
@r:
    lda #6
    sta tmp0
@c:
    A16
    lda f:photo_map,x
    sta txt_map,y
    A8
    inx
    inx
    iny
    iny
    dec tmp0
    bne @c
    A16
    tya
    clc
    adc #(64 - 12)
    tay
    A8
    cpx #72
    bne @r
    lda #$01
    sta txt_dirty
    rts
.include "photo.inc"
PH = TXT_PHOTO | $2000 | (TP_WHITE << 10)
PH_DARK = TXT_WIN | $2000 | (TP_GREY << 10)       ; not developed yet
photo_map:
    .word PH, PH+1, PH+1, PH+1, PH+1, PH | $4000
    .repeat 4
    .word PH+2, PH_DARK, PH_DARK, PH_DARK, PH_DARK, (PH+2) | $4000
    .endrepeat
    .word PH | $8000, (PH+1) | $8000, (PH+1) | $8000, (PH+1) | $8000, (PH+1) | $8000, PH | $C000

; hud_keep: the row gap in the HUD (hud_gap) is a table in c_hdma, which the card is about to
; write its own into: it reads from a copy till then
hud_keep:
    .a8
    ldx #$0000
@c:
    lda c_hdma,x
    sta c_drop,x
    inx
    cpx #88
    bne @c
    ldx $4342
    cpx #.loword(c_hdma)
    bne @x                      ; (an event's own table: leave it be)
    ldx #.loword(c_drop)
    stx $4342
@x:
    rts

; card_drop: the result card falls in from above and fetches up on its ropes: hard, a hop, a
; smaller one. Everything on it is in the text layer, so it is all one table on BG3VOFS: the
; card's own (card_hdma) read from further down, and blank rows below its bottom edge.
card_drop:
    .a8
    SFX SFX_WHOOSH
    stz c_hdma                  ; its own table first, or the plain one
    ldx #$0000
    lda c_nsr
    beq @plain
    lda hdma_sh                 ; (not on show yet: that's for the drop to do)
    pha
    ldx $4342
    phx
    jsr card_hdma
    plx
    stx $4342
    pla
    sta hdma_sh
    bra @go
@plain:
    lda #$01
    sta c_hdma
    stz c_hdma+1
    stz c_hdma+2
    stz c_hdma+3
@go:
    ldx #$0000
@f:
    phx
    lda f:drop_path,x
    A16
    and #$00FF
    sta c_val
    txa
    and #$0001
    beq @t
    lda #88
@t:
    eor #88                     ; (the first goes in the half hud_keep isn't using)
    pha
    clc
    adc #.loword(c_drop)
    sta c_li
    plx
    jsr drop_table
    A8
    ldx c_li
    stx $4342
    lda #$02
    sta $4340
    lda #<BG3VOFS
    sta $4341
    lda #^c_drop
    sta $4344
    lda hdma_sh
    ora #$10
    sta hdma_sh
    jsl wait_frame
    plx
    inx
    cpx #DROP_LAND
    bne @n
    phx
    SFX SFX_THUNK
    jsl card_sting              ; the one sound of the card
    plx
@n:
    cpx #(drop_end - drop_path)
    bne @f
    lda c_nsr                   ; home: its own table, or none
    beq @off
    ldx #.loword(c_hdma)
    stx $4342
    rts
@off:
    lda hdma_sh
    and #$EF
    sta hdma_sh
    rts

drop_path:                      ; how far above its place, a frame each
    .byte 184, 171, 153, 131, 105, 75, 40, 0
DROP_LAND = 8
    .byte 6, 10, 12, 12, 10, 6, 0, 3, 5, 5, 3, 0
drop_end:

; c_val = how far up, X = offset in c_drop: the table for it. A line of the screen
; shows what the finished card has c_val lines further down.
drop_table:
    .a16
    stx c_cell                  ; where the next entry goes
    lda c_val
    sta tmp3                    ; lines of the finished card still to skip
    lda #224
    sec
    sbc c_val
    sta tmp4                    ; lines of screen it covers
    ldy #$0000
@e:
    lda c_hdma,y
    and #$00FF
    sta tmp5
    lda c_hdma+3,y
    and #$00FF
    bne @nl
    lda #255                    ; the last one holds to the bottom
    sta tmp5
@nl:
    lda tmp5
    sec
    sbc tmp3
    beq @skip
    bcs @use
@skip:                          ; (all of it is off the top)
    lda tmp3
    sec
    sbc tmp5
    sta tmp3
    iny
    iny
    iny
    bra @e
@use:
    stz tmp3
    cmp tmp4
    bcc @fits
    lda tmp4
@fits:
    sta tmp1
    lda tmp4
    sec
    sbc tmp1
    sta tmp4
    lda c_hdma+1,y
    clc
    adc c_val
    jsr drop_span
    iny
    iny
    iny
    lda tmp4
    bne @e
    ; under it: the empty rows below the screen, 32 lines at a time
    lda #225
    sec
    sbc c_val
    sta tmp5                    ; the scanline
@b:
    lda #225
    sec
    sbc tmp5
    beq @end
    cmp #32
    bcc @bn
    lda #32
@bn:
    sta tmp1
    pha
    lda #224
    sec
    sbc tmp5
    jsr drop_span
    pla
    clc
    adc tmp5
    sta tmp5
    bra @b
@end:
    ldx c_cell
    A8
    stz c_drop,x
    A16
    rts

; A = scroll, tmp1 = scanlines (1-255) -> entries at c_drop + c_cell. Keeps Y.
drop_span:
    .a16
    ldx c_cell
    sta c_cd
@l:
    lda tmp1
    cmp #128
    bcc @n
    lda #127
@n:
    sta tmp2
    A8
    sta c_drop,x
    A16
    lda c_cd
    sta c_drop+1,x
    inx
    inx
    inx
    lda tmp1
    sec
    sbc tmp2
    sta tmp1
    bne @l
    stx c_cell
    rts
    .a8

; "SO LONG, NAME!" onto c_buf (terminated): the name that fell off the board
so_long:
    LDPTR0 str_so_long
    jsr buf_str
    LDPTR0 c_bumped
    jsr buf_str
    lda #'!'
    jsr buf_ch
    jmp buf_term

; part_header: a finish (ev_fail 0) whose card_part_stat is below
; card_part_need (Parking: 1 spot of 3) gets card_part as its header, any
; '#' in it the stat's value -> carry set once printed (row 3, green)
part_header:
    lda event_idx
    TAXB
    lda f:card_part_stat,x
    bmi @no
    asl a
    TAYB
    A16
    lda ev_stat,y
    sta c_val
    A8
    lda c_val+1
    bne @no
    lda c_val
    cmp f:card_part_need,x
    bcs @no
    LDPTR1 card_part
    lda event_idx
    jsr table_ptr
    jsr buf_reset
    ldy #$0000
@c:
    lda [ptr0],y
    beq @end
    cmp #'#'
    bne @ch
    phy
    A16
    lda c_val
    sta tmp1
    A8
    jsr buf_num
    ply
    bra @nx
@ch:
    jsr buf_ch
@nx:
    iny
    bra @c
@end:
    jsr buf_term
    ldx #(2*32 + HEAD_COL)
    LDPTR0 c_buf
    lda #($20 | (TP_GREEN << 2))
    jsl txt_big_centre
    sec
    rts
@no:
    clc
    rts

; card_sting (jsl): the result card's sound, played once, as the card
; appears (score_card is its only caller): the result jingle (audio.s
; sfx_result: 0 the ta-da, 1 the sad trombone, 2 the record fanfare), with
; the crowd under a new pond record and a bell for a place on the board.
card_sting:
    lda c_rank
    bne @nrec
    lda #SFX_CHEER              ; a new record: the crowd under the fanfare
    jsl sfx_play
    lda #$02
    bra @jin
@nrec:
    bmi @nb
    lda #SFX_BELL               ; on the board: a bell over the jingle
    jsl sfx_play
@nb:
    lda ev_fail
    beq @fin
    lda #$01                    ; any fail line: the sad trombone
    bra @jin
@fin:
    lda #$00                    ; finished: the ta-da
@jin:
    jsl sfx_result              ; the result jingle (audio.s): it takes over the music voices
    rtl

; card_plan: how many rows the sum, the note and the board lines take, so
; c_nst (stats shown: 2, 1 or 0, c_keep says which one stays), c_sub (style
; sub-rows), c_bsp (base sub-rows), c_note / c_noteptr, and what gives way
; when the card is full: c_nobump (SO LONG, NAME!), c_noover (+214 OVER
; NAME). The budget is in 4 px steps: a line takes 4 (16 px), a sub-row 3
; (12 px: card_hdma opens a 4 px gap above each, so no two lines ever
; touch), CARD_Q in all, which keeps a blank row above PRESS A, so the
; prompt never reads as one more line of the card.
; Giving way, in order:
;   the second stat (card_stat_keep: the one the sum rows can't say stays),
;   SO LONG (it joins the board line instead: c_nobump 2, #5! SO LONG, NAME!,
;     so a bumped name is always said),
;   the last stat, when the sum shows (the sum rows say what counted), unless
;     the reason line talks about it (card_stat_must),
;   the base's sub-rows (DELIVERY 1500 / 29 SEC AT 20: the base row says
;     "1500 + TIME" instead),
;   an itemised forfeit becomes one row (FORFEIT BONUS),
;   the +214 OVER line, then the style sub-rows one at a time: the smallest
;     sources join one OTHER STYLE row (so the rows always add up to the
;     + STYLE row), down to none,
;   a reason's second line, the reason.
; The sum rows never give way. LEGENDARY! has its own place on the name
; row, so a new record always cheers.
card_plan:
    .a8
    lda #$01                    ; the SCORE row
    sta c_n
    stz c_sub
    stz c_bsp
    lda c_brk
    jeq @note
    inc c_n                     ; the base
    jsr base_split              ; -> c_bsp
    A16
    lda ev_break+2
    A8
    beq @nb
    inc c_n                     ; the bonus (or a forfeit row under the sum)
    lda c_fsplit
    cmp #$02
    bcc @nb
    inc c_n                     ; an itemised forfeit: two rows
@nb:
    A16
    lda ev_break+4
    A8
    beq @fl
    inc c_n
@fl:
    lda c_floor
    beq @sr
    inc c_n                     ; NEVER BELOW 0
@sr:
    lda c_fitem                 ; a forfeit split by card_fsplit names its own parts
    bne @note
    lda c_nsrc
    sta c_sub                   ; every style source, to start with
@note:
    stz c_note
    lda ev_fail
    jeq @board
    ; nothing earned by an event that pays for moving: say so, in the
    ; event's own words, for the fail codes it names (card_still); only
    ; when nothing at all was earned (a bonus with no base is still play)
    lda c_brk
    beq @own
    A16
    lda ev_break
    ora ev_break+2
    A8
    bne @own
    lda event_idx
    TAXB
    lda ev_fail
    and #$07
    TAYB
    lda f:card_still,x
@bit:
    lsr a
    dey
    bpl @bit
    bcc @own
    lda event_idx
    A16
    and #$00FF
    asl a
    tax
    lda f:card_still_ln,x
    sta c_noteptr
    A8
    bra @lines
@own:
    lda ev_fail
    dec a
    and #$03
    sta c_si
    lda event_idx
    asl a
    asl a
    clc
    adc c_si
    A16
    and #$00FF
    asl a
    tax
    lda f:card_fail_note,x
    sta c_noteptr
    A8
    beq @board
@lines:
    ; one line, or two when it has a line break
    inc c_note
    inc c_n
    A16
    lda c_noteptr
    sta ptr0
    A8
    lda #^card_fail_note
    sta ptr0+2
    ldy #$0000
@nl:
    lda [ptr0],y
    beq @board
    iny
    cmp #$0A
    bne @nl
    inc c_note
    inc c_n
@board:
    ; the board lines: the optional ones start out absent
    lda #$01
    sta c_nobump
    sta c_noover
    lda c_rank
    bmi @fit
    inc c_n                     ; #N ON THE BOARD / NEW POND RECORD!
    lda c_rank
    bne @bump
    inc c_n                     ; +214 OVER NAME
    stz c_noover
    bra @fit
@bump:
    lda f:c_bumped
    beq @fit                    ; nobody fell off the board
    inc c_n                     ; SO LONG, NAME!
    stz c_nobump
@fit:
    ; the stat kept when only one fits
    lda event_idx
    asl a
    TAXB
    lda ev_fail
    beq @kf
    inx
@kf:
    lda f:card_stat_keep,x
    sta c_keep
    lda #$02
    sta c_nst
@try:
    jsr plan_q
    cmp #(CARD_Q + 1)
    jcc @centre
    ; too many: the next thing in line gives way
    lda c_nst
    cmp #$02
    bcc @g2
    dec c_nst                   ; the second stat
    bra @try
@g2:
    lda c_nobump
    bne @g3
    lda #$02                    ; SO LONG, NAME! joins the board line
    sta c_nobump
    jmp @less
@g3:
    lda c_nst
    beq @g3b
    lda c_brk
    beq @g3b
    jsr stat_must               ; the reason line talks about it: it stays
    bcs @g3b
    dec c_nst                   ; the last stat: the sum rows say it
    bra @try
@g3b:
    lda c_bsp
    beq @g1
    stz c_bsp                   ; the base's sub-rows
    bra @try
@g1:
    lda c_fsplit
    cmp #$02
    bcc @g4
    lda c_forf
    beq @g4
    dec c_fsplit                ; the forfeit in one row (FORFEIT BONUS)
    stz c_fitem
    lda #$01
    sta c_fall
    bra @less
@g4:
    lda c_sub
    beq @g5
    lda c_noover                ; the +214 OVER line before any style row
    bne @g4s
    inc c_noover
    bra @less
@g4s:
    lda c_sub
    cmp #$03
    bcc @g4z
    dec c_sub                   ; one more source joins OTHER STYLE
    jmp @try
@g4z:
    stz c_sub                   ; (one name and OTHER says nothing: none)
    jmp @try
@g5:
    lda c_note
    cmp #$02
    bcc @g6
    dec c_note                  ; the reason's second line
    bra @less
@g6:
    lda c_noover
    bne @g7
    inc c_noover                ; +214 OVER NAME
    bra @less
@g7:
    lda c_note
    beq @centre                 ; (nothing left to give)
    dec c_note                  ; the reason
@less:
    dec c_n
    jmp @try
@centre:
    ; first row: CARD_TOP + about half the spare, in whole 16 px steps, an
    ; odd one above the block: a gap under the name reads better than one
    ; more over PRESS A, which always has its own
    stz c_gap
    jsr plan_q
    sta c_ct
    lda #CARD_Q
    sec
    sbc c_ct
    bpl @sp
    lda #$00
@sp:
    sta c_ct                    ; the spare
    beq @nogap                  ; stats over the sum, and a step to spare:
    lda c_nst                   ; 4 px more between them, so the base never
    beq @nogap                  ; reads as a stat's part
    lda c_brk
    beq @nogap
    inc c_gap
    dec c_ct
@nogap:
    lda c_ct
    clc
    adc #$04
    lsr a
    lsr a
    lsr a
    asl a
    clc
    adc #CARD_TOP
    sta c_y
    jmp style_pick

; A = the card's height in 4 px steps: 4 a line, 3 a sub-row
plan_q:
    .a8
    lda c_sub
    clc
    adc c_bsp
    sta c_ck
    asl a
    clc
    adc c_ck
    sta c_ck
    lda c_n
    clc
    adc c_nst
    asl a
    asl a
    clc
    adc c_ck
    rts

; carry set = the stat card_stat_keep names never gives way on this
; ev_fail (card_stat_must: the reason line talks about it)
stat_must:
    .a8
    lda event_idx
    TAXB
    lda ev_fail
    and #$07
    TAYB
    lda f:card_stat_must,x
@b:
    lsr a
    dey
    bpl @b
    rts

; base_split: a finish whose base is a fixed part plus seconds left at a
; rate (card_bsfix, card_bsrate) itemises it in two sub-rows,
;   RIDE                 2080
;      DELIVERY        1500
;      29 SEC AT 20     580
; when it divides exactly -> c_bsp = 2, c_bcnt = the seconds
base_split:
    .a8
    stz c_bsp
    lda ev_fail
    bne @x
    lda event_idx
    asl a
    TAXB
    A16
    lda f:card_bsfix,x
    beq @x16
    sta c_val
    lda ev_break
    sec
    sbc c_val
    bcc @x16
    sta WRDIVL
    A8
    lda event_idx
    TAXB
    lda f:card_bsrate,x
    beq @x
    sta WRDIVB
    nop                         ; 16 cycles for the divider
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    A16
    lda RDMPYL                  ; remainder
    bne @x16
    lda RDDIVL
    sta c_bcnt
    A8
    lda #$02
    sta c_bsp
    rts
@x16:
    A8
@x:
    rts

; style_rows: c_nsrc = the style sources (ev_style, card_style_labels) the
; card can itemise under the bonus (or its FORFEIT row), or 0: only when
; every non-zero source has a label and they add up to the bonus exactly,
; so the rows always sum.
style_rows:
    .a8
    stz c_nsrc
    A16
    lda ev_break+2
    beq @x16
    sta c_val
    A8
    lda event_idx
    asl a
    asl a
    clc
    adc event_idx               ; 5 labels per event
    asl a
    A16
    and #$00FF
    tax
    ldy #$0000
@l:
    lda ev_style,y
    beq @n
    sta tmp1
    lda f:card_style_labels,x
    beq @no                     ; a source with no name: no rows at all
    lda c_val
    sec
    sbc tmp1
    bcc @no                     ; more than the bonus
    sta c_val
    A8
    inc c_nsrc
    A16
@n:
    inx
    inx
    iny
    iny
    cpy #(STYLE_N * 2)
    bne @l
    lda c_val
    beq @x16                    ; they add up
@no:
    A8
    stz c_nsrc
    rts
@x16:
    A8
    rts

; style_pick: c_smask = the ev_style slots printed by name. All of them
; when c_sub has room; else the c_sub - 1 biggest, and the rest share the
; OTHER STYLE row (style_print)
style_pick:
    .a8
    lda #$1F
    sta c_smask
    lda c_sub
    cmp c_nsrc
    bcs @x
    stz c_smask
    dec a
    sta c_cr                    ; names still to pick
@p:
    lda c_cr
    beq @x
    A16
    stz c_val                   ; the biggest so far
    A8
    stz c_ck                    ; ...its slot bit
    lda #$01
    sta c_ct
    ldx #$0000
@s:
    lda c_smask
    and c_ct
    bne @ns
    A16
    lda ev_style,x
    cmp c_val
    A8
    beq @ns
    bcc @ns
    A16
    sta c_val
    A8
    lda c_ct
    sta c_ck
@ns:
    asl c_ct
    inx
    inx
    cpx #(STYLE_N * 2)
    bne @s
    lda c_ck
    ora c_smask
    sta c_smask
    dec c_cr
    bra @p
@x:
    rts

; the reason line at ptr0 + Y up to a line break or the end, centred on
; row c_y (orange); -> Y past the break, c_y on the next row
note_line:
    ldx #$0000
@c:
    lda [ptr0],y
    beq @end
    iny
    cmp #$0A
    beq @end
    sta f:c_buf,x
    inx
    bra @c
@end:
    lda #$00
    sta f:c_buf,x
    phy
    lda ptr0+2
    pha
    A16
    lda ptr0
    pha
    A8
    lda c_y
    jsr row_cell
    LDPTR0 c_buf
    lda #($20 | (TP_ORANGE << 2))
    jsl txt_print_centre
    A16
    pla
    sta ptr0
    A8
    pla
    sta ptr0+2
    ply
    jmp next_row

; X = c_y * 32 + A (column); keeps ptr0 and the tmps
cy_cell:
    sta c_cell
    stz c_cell+1
    lda c_y
    A16
    and #$00FF
    asl a
    asl a
    asl a
    asl a
    asl a
    clc
    adc c_cell
    tax
    A8
    rts

next_row:
    inc c_y
    inc c_y
    rts

; Y = length of the string at ptr0
strlen:
    ldy #$0000
@l:
    lda [ptr0],y
    beq @x
    iny
    bra @l
@x:
    rts

; ---- per-event tables. Every value lives in the event's own src/card_*.inc
; (docs/EVENTS.md explains the fields); nothing below needs editing.
; ghost records: REC score, name (five per event, best first; game.s records_load)
.macro REC score, name
    .word score
    .byte name
    .res 14 - .strlen(name), 0
.endmacro
.include "card_badm.inc"
.include "card_arch.inc"
.include "card_fire.inc"
.include "card_kite.inc"
.include "card_penny.inc"
.include "card_dive.inc"
.include "card_sun.inc"

.export default_records, demo_rows, trick_rows
default_records:
    badm_records
    arch_records
    fire_records
    kite_records
    penny_records
    dive_records
    sun_records
.assert * - default_records = 16 * NUM_EVENTS * 5, error, "each card_*.inc: five REC lines"
demo_rows:  .byte badm_DEMOROW, arch_DEMOROW, fire_DEMOROW, kite_DEMOROW, penny_DEMOROW, dive_DEMOROW, sun_DEMOROW
trick_rows: .byte badm_TRICKROW, arch_TRICKROW, fire_TRICKROW, kite_TRICKROW, penny_TRICKROW, dive_TRICKROW, sun_TRICKROW

ev_names:   .addr badm_name, arch_name, fire_name, kite_name, penny_name, dive_name, sun_name
ev_places:  .addr badm_place, arch_place, fire_place, kite_place, penny_place, dive_place, sun_place

; the two stats shown (finish, failed run), and the one kept when only one fits
card_stat_pick:
    .byte badm_PICK
    .byte arch_PICK
    .byte fire_PICK
    .byte kite_PICK
    .byte penny_PICK
    .byte dive_PICK
    .byte sun_PICK
card_stat_pick_fail:
    .byte badm_PICKF
    .byte arch_PICKF
    .byte fire_PICKF
    .byte kite_PICKF
    .byte penny_PICKF
    .byte dive_PICKF
    .byte sun_PICKF
card_stat_keep:
    .byte badm_KEEP, badm_KEEPF
    .byte arch_KEEP, arch_KEEPF
    .byte fire_KEEP, fire_KEEPF
    .byte kite_KEEP, kite_KEEPF
    .byte penny_KEEP, penny_KEEPF
    .byte dive_KEEP, dive_KEEPF
    .byte sun_KEEP, sun_KEEPF
; bit n = on ev_fail n the kept stat never gives way (the reason line needs it)
card_stat_must: .byte badm_MUST, arch_MUST, fire_MUST, kite_MUST, penny_MUST, dive_MUST, sun_MUST
; the penalty row says its count, "STINGS 3 AT 150"
card_pcount: .byte badm_PCOUNT, arch_PCOUNT, fire_PCOUNT, kite_PCOUNT, penny_PCOUNT, dive_PCOUNT, sun_PCOUNT
card_prate:  .byte badm_PRATE, arch_PRATE, fire_PRATE, kite_PRATE, penny_PRATE, dive_PRATE, sun_PRATE
; a finish's base as a fixed part plus seconds left at a rate, itemised
card_bsfix:   .word badm_BSFIX, arch_BSFIX, fire_BSFIX, kite_BSFIX, penny_BSFIX, dive_BSFIX, sun_BSFIX
card_bsrate:  .byte badm_BSRATE, arch_BSRATE, fire_BSRATE, kite_BSRATE, penny_BSRATE, dive_BSRATE, sun_BSRATE
card_bslabel: .addr badm_bslab, arch_bslab, fire_bslab, kite_bslab, penny_bslab, dive_bslab, sun_bslab
; the controls, for the pause menu (boot.s)
.export card_keys
card_keys:
    .addr badm_key1, badm_key2, arch_key1, arch_key2, fire_key1, fire_key2, kite_key1, kite_key2
    .addr penny_key1, penny_key2, dive_key1, dive_key2, sun_key1, sun_key2
; "N OF ev_stat3" stats
card_stat_of:
    .byte badm_OF
    .byte arch_OF
    .byte fire_OF
    .byte kite_OF
    .byte penny_OF
    .byte dive_OF
    .byte sun_OF
str_of3: .byte " OF", 0
; ITEMISED STYLE: ev_style word n is named by the n-th label; shown as grey
; sub-rows under the bonus when they add up to ev_break+2 exactly
card_style_labels:
    .addr badm_sty0, badm_sty1, badm_sty2, badm_sty3, badm_sty4
    .addr arch_sty0, arch_sty1, arch_sty2, arch_sty3, arch_sty4
    .addr fire_sty0, fire_sty1, fire_sty2, fire_sty3, fire_sty4
    .addr kite_sty0, kite_sty1, kite_sty2, kite_sty3, kite_sty4
    .addr penny_sty0, penny_sty1, penny_sty2, penny_sty3, penny_sty4
    .addr dive_sty0, dive_sty1, dive_sty2, dive_sty3, dive_sty4
    .addr sun_sty0, sun_sty1, sun_sty2, sun_sty3, sun_sty4
card_style_other: .addr badm_styo, arch_styo, fire_styo, kite_styo, penny_styo, dive_styo, sun_styo
; (forfeits: unused here - in these games what you did always counts)
card_forfeit: .res NUM_EVENTS, 0
card_fsplit:  .res NUM_EVENTS, 0
card_fsrate:  .res NUM_EVENTS, 0
card_fslabel: .res NUM_EVENTS * 4, 0
fl_bonus:  .byte "BONUS", 0

; carry set = the card can show ev_break's sum. One rule for every event:
; - base + bonus - penalty = ev_score (0 + 0 - 0 = 0 counts: a score of
;   nothing still shows its sum);
; - or the sum is below 0 and ev_score is 0: c_floor = 1, the card shows the
;   true penalty and adds NEVER BELOW 0;
; - a failed run whose bonus isn't in the score (card_forfeit says so for
;   the ev_fail, or base - penalty is the score and base + bonus isn't) has
;   it as a grey FORFEIT row under the score: c_forf = 1. Its parts are the
;   style rows when ev_style adds up to it (c_sfor), else card_fsplit's.
break_ok:
    .a8
    stz c_floor
    stz c_forf
    stz c_fitem
    stz c_fall
    stz c_sfor
    stz c_nsr
    lda #$01
    sta c_fsplit
    jsr style_rows              ; -> c_nsrc
    jsr pen_detail              ; -> c_pdet
    A16
    lda ev_break+2
    sta c_val
    A8
    beq @sum
    lda ev_fail
    beq @sum
    lda event_idx
    TAXB
    lda ev_fail
    and #$07
    TAYB
    lda f:card_forfeit,x
@bit:
    lsr a
    dey
    bpl @bit
    bcs @forfeit
    jsr sum_ok                  ; the bonus counted?
    bcs @x
@forfeit:
    inc c_forf
    lda c_nsrc
    beq @split
    inc c_sfor                  ; FORFEIT STYLE, its parts under it
    bra @f0
@split:
    jsr forfeit_split
@f0:
    A16
    stz c_val
    A8
@sum:
    jsr sum_ok
@x:
    rts

; c_val = the bonus as counted -> carry set when base + c_val - penalty is
; ev_score, or below 0 with ev_score 0 (c_floor)
sum_ok:
    .a8
    stz c_floor
    A16
    lda ev_break
    clc
    adc c_val
    bcs @no
    sec
    sbc ev_break+4
    bcc @under
    cmp ev_score
    bne @no
    A8
    sec
    rts
@under:
    lda ev_score
    bne @no
    A8
    inc c_floor
    sec
    rts
@no:
    A8
    clc
    rts

; c_pdet = 1 when the penalty is card_pcount's stat x card_prate exactly,
; so its row can say "TACKLES 3 AT 150"
pen_detail:
    .a8
    stz c_pdet
    lda event_idx
    TAXB
    lda f:card_pcount,x
    beq @x
    dec a
    asl a
    TAYB
    lda ev_stat+1,y
    bne @x
    lda ev_stat,y
    sta WRMPYA
    lda f:card_prate,x
    sta WRMPYB
    nop                         ; 8 cycles for the multiplier
    nop
    nop
    nop
    A16
    lda RDMPYL
    beq @x16
    cmp ev_break+4
    bne @x16
    A8
    inc c_pdet
    rts
@x16:
    A8
@x:
    rts

; a forfeit the event itemises (card_fsplit): c_fa = the counted stat x
; its rate (TOKENS X50), c_fb = the rest of the bonus (STYLE); c_fsplit =
; the rows that aren't 0. Anything that doesn't add up stays one row.
forfeit_split:
    lda event_idx
    TAXB
    lda f:card_fsplit,x
    beq @x
    dec a
    asl a
    TAYB
    lda f:card_fsrate,x
    sta tmp2
    A16
    stz c_fa
    lda ev_stat,y
    sta tmp1
@m:
    lda tmp2
    and #$00FF
    beq @got
    lda c_fa
    clc
    adc tmp1
    bcs @x16                    ; (never: no event pays that much)
    sta c_fa
    dec tmp2
    bra @m
@got:
    lda ev_break+2
    sec
    sbc c_fa
    bcc @x16                    ; more than the bonus: don't itemise
    sta c_fb
    A8
    inc c_fitem
    stz c_fsplit
    A16
    lda c_fa
    A8
    beq @nb
    inc c_fsplit
@nb:
    A16
    lda c_fb
    A8
    beq @x
    inc c_fsplit
@x:
    rts
@x16:
    A8
    rts

; under the score: a failed run's forfeit bonus, grey and unsigned, so it
; can't be read as part of the sum: "FORFEIT STYLE  700" with its style
; rows under it (c_sfor), "FORFEIT TOKENS X50  100" and "FORFEIT STYLE  300"
; when card_fsplit itemises it (forfeit_split), else one row under the
; bonus label (BONUS when that is over 10 characters)
forfeit_line:
    .a8
    lda c_forf
    jeq @x
    lda c_fitem
    bne @item
    LDPTR0 fl_bonus
    lda c_fall
    bne @amt                    ; squeezed: FORFEIT BONUS
    lda event_idx
    asl a
    clc
    adc event_idx
    inc a                       ; the bonus label
    A16
    and #$00FF
    asl a
    tax
    lda f:card_break_labels,x
    sta ptr0
    A8
    lda #^card_break_labels
    sta ptr0+2
    jsr strlen
    cpy #11
    bcc @amt
    LDPTR0 fl_bonus             ; too long beside FORFEIT and the number
@amt:
    A16
    lda ev_break+2
    sta tmp1
    A8
    jsr forfeit_row
    lda c_sfor
    beq @x
    lda c_sub
    beq @x
    jmp style_print             ; what was forfeit, source by source
@item:
    lda event_idx
    asl a
    asl a
    A16
    and #$00FF
    tax
    lda c_fa
    beq @b
    sta tmp1
    lda f:card_fslabel,x
    sta ptr0
    A8
    phx
    jsr forfeit_row
    plx
    A16
@b:
    lda c_fb
    beq @x16
    sta tmp1
    lda f:card_fslabel+2,x
    sta ptr0
    A8
    jmp forfeit_row
@x16:
    A8
@x:
    rts

; ptr0 = label (cards bank), tmp1 = amount: one grey FORFEIT row at c_y
forfeit_row:
    lda #^card_break_labels
    sta ptr0+2
    A16
    lda ptr0
    pha
    lda tmp1
    pha
    A8
    LDPTR0 str_forfeit
    lda #COL_L
    jsr cy_cell
    lda #($20 | (TP_GREY << 2))
    jsl txt_print
    A16
    pla
    sta tmp1
    pla
    sta ptr0
    A8
    lda #^card_break_labels
    sta ptr0+2
    A16
    lda tmp1
    pha
    A8
    lda #(COL_L + 8)
    jsr cy_cell
    lda #($20 | (TP_GREY << 2))
    jsl txt_print
    A16
    pla
    sta tmp1
    A8
    lda #COL_V
    jsr cy_cell
    ldy #5
    lda #($20 | (TP_GREY << 2))
    jsl txt_num
    jmp next_row

; the sum rows from c_y: base (always), + bonus and - penalty (only when not
; 0), each under the event's label (card_break_labels) with a grey detail
; after it (row_detail), and their sub-rows: the base's parts on a finish
; (c_bsp), the bonus's style sources (c_sub)
break_lines:
    .a8
    stz tmp7
@l:
    lda tmp7
    asl a
    TAYB
    A16
    lda ev_break,y
    sta c_val
    A8
    lda tmp7
    beq @show
    A16
    lda c_val
    A8
    jeq @next                   ; nothing added or taken: no row
    lda tmp7
    cmp #$01
    bne @sign
    lda c_forf
    jne @next                   ; a forfeit bonus goes under the score instead
@sign:
    lda tmp7
    dec a
    TAXB
    lda f:brk_op,x
    sta tmp2
    lda f:brk_opcol,x
    pha
    lda #COL_L
    jsr cy_cell
    pla
    jsl txt_char
@show:
    lda event_idx
    asl a
    clc
    adc event_idx
    clc
    adc tmp7
    A16
    and #$00FF
    asl a
    sta c_li
    tax
    lda f:card_break_labels,x
    sta ptr0
    A8
    lda #^card_break_labels
    sta ptr0+2
    lda #COL_S
    jsr cy_cell
    lda #($20 | (TP_WHITE << 2))
    jsl txt_print
    jsr strlen
    tya
    sta c_ct                    ; the label's length
    A16
    lda c_val
    pha
    A8
    jsr row_detail
    bcc @norate
    lda c_ct
    clc
    adc #(COL_S + 1)
    jsr cy_cell
    lda #($20 | (TP_GREY << 2))
    jsl txt_print
@norate:
    A16
    pla
    sta tmp1
    A8
    lda tmp7
    TAXB
    lda f:brk_col,x
    pha
    lda #COL_V
    jsr cy_cell
    pla
    ldy #5
    jsl txt_num
    jsr next_row
    lda tmp7
    bne @nbase
    lda c_bsp
    beq @next
    jsr base_print              ; DELIVERY 1500 / 29 SEC AT 20 580
    bra @next
@nbase:
    cmp #$01
    bne @next
    lda c_sub
    beq @next
    jsr style_print             ; the bonus's sources, under it
@next:
    inc tmp7
    lda tmp7
    cmp #3
    jne @l
    rts

; row_detail: the grey words after sum row tmp7's label (c_li = its table
; offset) -> carry set, ptr0. The base on a finish with its sub-rows shown
; has none; a penalty card_pcount can count says "3 AT 150"; else the
; event's card_rate (finish) / card_rate_fail string, if any.
row_detail:
    .a8
    lda tmp7
    bne @nb
    lda c_bsp
    jne @none
    bra @tab
@nb:
    cmp #$02
    bne @tab
    lda c_pdet
    beq @tab
    jsr buf_reset
    lda event_idx
    TAXB
    lda f:card_pcount,x
    dec a
    asl a
    TAYB
    A16
    lda ev_stat,y
    sta tmp1
    A8
    jsr buf_num
    LDPTR0 str_at
    jsr buf_str
    lda event_idx
    TAXB
    lda f:card_prate,x
    jsr buf_byte
    jsr buf_term
    LDPTR0 c_buf
    sec
    rts
@tab:
    ldx c_li
    lda ev_fail
    bne @rf
    A16
    lda f:card_rate,x
    bra @rr
@rf:
    A16
    lda f:card_rate_fail,x
@rr:
    beq @none16
    sta ptr0
    A8
    lda #^card_rate
    sta ptr0+2
    sec
    rts
@none16:
    A8
@none:
    clc
    rts

; base_print: the base's two sub-rows under its row (c_y is the row after
; it): the fixed part (card_bslabel, card_bsfix) and the seconds at the rate
base_print:
    .a8
    dec c_y                     ; straight under the base
    lda event_idx
    asl a
    TAXB
    A16
    lda f:card_bslabel,x
    sta ptr0
    lda f:card_bsfix,x
    sta tmp1
    A8
    lda #^card_bslabel
    sta ptr0+2
    jsr sub_row
    jsr buf_reset
    A16
    lda c_bcnt
    sta tmp1
    A8
    jsr buf_num
    LDPTR0 str_sec_at
    jsr buf_str
    lda event_idx
    TAXB
    lda f:card_bsrate,x
    jsr buf_byte
    jsr buf_term
    lda event_idx
    asl a
    TAXB
    A16
    lda ev_break
    sec
    sbc f:card_bsfix,x
    sta tmp1
    A8
    LDPTR0 c_buf
    jsr sub_row
    inc c_y                     ; the 8 px gap before the next line
    rts

; sub_row: one grey sub-row on row c_y, label ptr0 indented, tmp1 two
; columns in from the sum's numbers, so it reads as a part of the row
; above, not one more addend; its row goes on c_srow for card_hdma
sub_row:
    .a8
    A16
    lda tmp1
    pha
    A8
    lda #STY_L
    jsr cy_cell
    lda #($20 | (TP_GREY << 2))
    jsl txt_print
    A16
    pla
    sta tmp1
    A8
    lda #STY_V
    jsr cy_cell
    ldy #5
    lda #($20 | (TP_GREY << 2))
    jsl txt_num
    lda c_nsr
    cmp #8
    bcs @full
    TAXB
    lda c_y
    sta c_srow,x
    inc c_nsr
@full:
    inc c_y
    rts

; style_print: the style sub-rows under the + STYLE (or FORFEIT) row just
; drawn (c_y is the row after it): each ev_style slot in c_smask by name, in
; slot order, then OTHER STYLE with whatever the bonus has left, if any
style_print:
    .a8
    dec c_y                     ; straight under it
    A16
    lda ev_break+2
    sta c_val                   ; what OTHER STYLE gets
    A8
    lda event_idx
    asl a
    asl a
    clc
    adc event_idx
    asl a
    A16
    and #$00FF
    sta c_li
    A8
    lda #$01
    sta c_ct                    ; slot bit
    stz c_ck                    ; slot
@l:
    lda c_ck
    asl a
    TAYB
    A16
    lda ev_style,y
    A8
    beq @n
    lda c_smask
    and c_ct
    beq @n
    A16
    lda ev_style,y
    sta tmp1
    lda c_val
    sec
    sbc tmp1
    sta c_val
    ldx c_li
    lda f:card_style_labels,x
    sta ptr0
    A8
    lda #^card_style_labels
    sta ptr0+2
    jsr sub_row
@n:
    A16
    inc c_li
    inc c_li
    A8
    asl c_ct
    inc c_ck
    lda c_ck
    cmp #STYLE_N
    bne @l
    A16
    lda c_val
    sta tmp1
    A8
    beq @e
    lda event_idx
    asl a
    TAXB
    A16
    lda f:card_style_other,x
    sta ptr0
    A8
    lda #^card_style_other
    sta ptr0+2
    jsr sub_row
@e:
    inc c_y                     ; the 8 px gap before the next line
    rts

; card_hdma: open a 4 px gap above every sub-row (c_srow, c_nsr), so the
; text layer's 8 px rows read 12 px apart. An HDMA table on BG3VOFS (channel
; 4): each gap shows the top of CARD_GAPROW (blank inside the box, borders
; and all), then the next rows come 4 px lower; on CARD_GAPROW itself the
; scroll goes back to 0, so PRESS A and the box's bottom stay put.
; card_plan's budget keeps the lowered card above CARD_GAPROW.
card_hdma:
    .a8
    lda c_nsr
    jeq @x
    ldx #$0000                  ; table offset
    A16
    lda #$0001                  ; the scanline reached: an entry's value lands
    sta c_cell                  ; in the hblank after its first line, so each
    stz c_val                   ; one starts a line early; the drop so far
    A8
    stz c_ck
@j:
    lda c_ck
    TAYB
    lda c_srow,y
    A16
    and #$00FF
    asl a
    asl a
    asl a
    clc
    adc c_val
    sta c_li                    ; where this gap starts on screen
    sec
    sbc c_cell
    sta tmp1
    lda #$0000
    sec
    sbc c_val
    jsr hd_span                 ; the rows down to it, at the drop so far
    lda #$0004
    sta tmp1
    lda #(CARD_GAPROW * 8)
    sec
    sbc c_li
    jsr hd_span                 ; the gap
    lda c_li
    clc
    adc #$0004
    sta c_cell
    lda c_val
    clc
    adc #$0004
    sta c_val
    A8
    inc c_ck
    lda c_ck
    cmp c_nsr
    bne @j
    A16
    lda #(CARD_GAPROW * 8)
    sec
    sbc c_cell
    sta tmp1
    lda #$0000
    sec
    sbc c_val
    jsr hd_span                 ; down to the blank row
    lda #$0001
    sta tmp1
    lda #$0000
    jsr hd_span                 ; and the rest as it is
    A8
    stz c_hdma,x
    jmp hd_go
@x:
    rts

; A = BG3VOFS, tmp1 = scanlines (0 = none) -> entries at c_hdma + X
hd_span:
    .a16
    sta c_cd
@l:
    lda tmp1
    beq @x
    cmp #128
    bcc @n
    lda #127
@n:
    sta tmp2
    A8
    sta c_hdma,x
    A16
    lda c_cd
    sta c_hdma+1,x
    inx
    inx
    inx
    lda tmp1
    sec
    sbc tmp2
    sta tmp1
    bra @l
@x:
    rts

; A = first text row of a table of players, one a row (more than eight of
; them): spread twelve rows 10 px apart. Row A + 14 must be blank inside the
; box: the 2 px gaps show it. Eight or fewer: back to normal.
; (roster_stretch: the sign-up list does it from five players, eight rows' worth.)
.global row_stretch, roster_stretch_far
roster_stretch_far:             ; for register.s
    jsr roster_stretch
    rtl
roster_stretch:
    .a8
    pha
    lda #8
    sta c_rows
    lda num_players
    cmp #9
    bcs rs_twelve
    cmp #5
    bcs rs_on
    bra rs_off
row_stretch:
    .a8
    pha
    lda num_players
    cmp #9
    bcs rs_twelve
rs_off:
    pla
    stz wood_n
    lda hdma_sh
    and #$EF
    sta hdma_sh
    rts
rs_twelve:
    lda #12
    sta c_rows
rs_on:
    stz c_rows+1
    pla
    A16
    and #$00FF
    asl a
    asl a
    asl a
    sta c_li                    ; top of the list on screen
    pha
    A8
    sta wood_top
    lda c_rows
    asl a
    asl a
    adc c_rows
    asl a
    sta wood_n
    lda #$01
    sta wood_dirty
    A16
    pla
    dec a
    sta tmp1
    ldx #$0000
    txa
    jsr hd_span
    stz c_val                   ; how far this row has dropped
    lda c_rows
    asl a
    asl a
    asl a
    adc c_li
    adc #8
    sta c_cell                  ; the gap's scroll: the blank row less its line
@r:
    lda #$0008
    sta tmp1
    lda #$0000
    sec
    sbc c_val
    jsr hd_span
    lda #$0002
    sta tmp1
    lda c_cell
    sec
    sbc c_li
    sbc c_val
    sbc c_val
    sbc c_val
    sbc c_val
    sbc c_val
    jsr hd_span
    lda c_val
    clc
    adc #$0002
    sta c_val
    lsr a
    cmp c_rows
    bne @r
    lda #$0001
    sta tmp1
    lda #$0000
    jsr hd_span
    A8
    stz c_hdma,x
hd_go:
    lda #$02                    ; one register, written twice
    sta $4340
    lda #<BG3VOFS
    sta $4341
    ldx #.loword(c_hdma)
    stx $4342
    lda #^c_hdma
    sta $4344
    lda hdma_sh
    ora #$10
    sta hdma_sh
    rts

; hud_gap: two HUD rows in a row touch (8 px of type on 8 px rows): open 3 px
; between text rows 1 and 2 for the length of play, and close them again at the
; blank row under the HUD, so callouts and everything else stay where they are.
; Events with one HUD row, or their own spacing, have 0 in hud_blank.
hud_gap:
    .a8
    lda event_idx
    TAXB
    lda f:hud_blank,x
    beq @x
    A16
    and #$00FF
    asl a
    asl a
    asl a
    sta c_li                    ; the blank row's first line
    ldx #$0000
    lda #15
    sta tmp1
    lda #$0000
    jsr hd_span
    lda #3
    sta tmp1
    lda #$FFF0                  ; lines 16-18 show the empty top row
    jsr hd_span
    lda c_li
    sec
    sbc #16
    sta tmp1
    lda #$FFFD                  ; the second row (and a third), 3 px down
    jsr hd_span
    lda #$0001
    sta tmp1
    lda #$0000
    jsr hd_span
    A8
    stz c_hdma,x
    jmp hd_go
@x:
    rts

hud_blank: .byte 3, 3, 3, 4, 3, 0, 3       ; (events in order; 0 = leave the text layer alone)

; the card is gone: its HDMA and the sprites it hid
card_restore:
    .a8
    lda hdma_sh
    and #$EF
    sta hdma_sh
    lda c_tmsv
    sta tm_sh
    lda c_tmsv+1
    sta ts_sh
    rts

; a card hides every sprite (tm_sh / ts_sh, back with card_restore): no
; event's sprite pokes through the box or its border
card_hide_obj:
    .a8
    ldx #$00EF
    lda event_idx
    cmp #EV_FIRE
    bne @h
    ldx #$00EE                  ; (nor the campfire's smoke: the letters borrow its tiles)
@h:
    stx c_cell
    lda tm_sh
    sta c_tmsv
    and c_cell
    sta tm_sh
    lda ts_sh
    sta c_tmsv+1
    and c_cell
    sta ts_sh
    rts

brk_col:   .byte ($20 | (TP_WHITE << 2)), ($20 | (TP_GREEN << 2)), ($20 | (TP_RED << 2))
brk_op:    .byte '+' - 32 + TXT_WIN, '-' - 32 + TXT_WIN
brk_opcol: .byte ($20 | (TP_GREEN << 2)), ($20 | (TP_RED << 2))

str_floor:       .byte "SCORES NEVER GO BELOW 0", 0
str_forfeit:     .byte "FORFEIT", 0
str_at:          .byte " AT ", 0
str_sec_at:      .byte " SEC AT ", 0
str_out_of_time: .byte "OUT OF TIME!", 0
str_gave_up:     .byte "GAVE UP!", 0
str_score:       .byte "SCORE", 0
str_new_record:  .byte "NEW POND RECORD!", 0
str_over:        .byte " OVER ", 0
str_we_north:    .byte "LEGENDARY!", 0
str_on_board:    .byte " ON THE CABIN WALL!", 0
str_so_long:     .byte "SO LONG, ", 0
str_press_a:     .byte "PRESS A", 0

; rec_insert: ev_score onto event_idx's top-5 board (never from a demo or
; for 0; a tie stays under the score it ties). -> c_rank 0-4 or $FF,
; c_margin = lead over the old #1, c_bumped = the name that fell off
rec_insert:
    lda #$FF
    sta c_rank
    lda #$00
    sta f:c_bumped
    lda demo_on
    ora ev_guest
    bne @x
    A16
    lda ev_score
    A8
    beq @x
    jsr record_ptr
    stz tmp7
@find:
    A16
    lda ev_score
    cmp records,x
    A8
    beq @next
    bcs @found
@next:
    A16
    txa
    clc
    adc #REC_ROW
    tax
    A8
    inc tmp7
    lda tmp7
    cmp #5
    bne @find
@x:
    rts
@found:
    stx tmp4                    ; the new entry's slot
    A16
    lda ev_score
    sec
    sbc records,x
    sta c_margin
    A8
    ; the old #5 falls off the board
    jsr record_ptr
    A16
    txa
    clc
    adc #(REC_ROW * 4)
    sta tmp3
    tax
    A8
    ldy #$0000
@bn:
    lda records+2,x
    tyx
    sta f:c_bumped,x
    ldx tmp3
    inx
    stx tmp3
    iny
    cpy #9
    bne @bn
    lda #$00
    sta f:c_bumped+8
    ; shift ranks down from #5 to the new slot
    jsr record_ptr
    A16
    txa
    clc
    adc #(REC_ROW * 4)
    tax
    A8
@sh:
    cpx tmp4
    beq @put
    ldy #16
@c:
    lda records-REC_ROW,x
    sta records,x
    inx
    dey
    bne @c
    A16
    txa
    sec
    sbc #(16 + REC_ROW)
    tax
    A8
    bra @sh
@put:
    A16
    lda ev_score
    sta records,x
    A8
    lda cur_player
    jsl player_offset
    txy
    ldx tmp4
    lda #9
    sta tmp0
@cp:
    lda players+PL_NAME,y
    sta records+2,x
    inx
    iny
    dec tmp0
    bne @cp
    lda #5
    sta tmp0
@z:
    stz records+2,x
    inx
    dec tmp0
    bne @z
    lda tmp7
    sta c_rank
    jsl records_save
    rts

; ------------------------------------------------------------------
; event_standings: everyone's score on this event, medals (shared on equal
; scores, none for 0), then RETRY / MENU in Practice, or the running medal
; table when more events follow in a multiplayer competition.
event_standings:
    jsr menu_setup
    jsl cast_load
    jsl cast_shrug
    lda #$01
    jsr hero_setup
    ; the box: a field's fits its players, a solo one has the medal lines
    lda num_players
    cmp #$02
    bcc @alone
    jsr box_rows
    inc a                       ; the frame comes straight under the last name
    cmp #17
    bne @bh
    inc a                       ; (the squeezed field of nine and up has a row more)
    bra @bh
@alone:
    lda #13                     ; rows 5-17: the lines end on 16
@bh:
    sta tmp1+1
    sta c_bot
    lda #30
    sta tmp1
    ldx #(5*32 + 1)
    lda #($20 | (TP_ORANGE << 2))
    jsl txt_box
    LDPTR1 ev_names             ; the event on a nameplate over the top edge
    lda event_idx
    jsr table_ptr
    ldx #(1*32)
    jsl txt_plate
    ROPES 0, 3, 28, 5
    lda #TXT_WIN
    sta txt_bg
    stz tmp7                    ; rank
@row:
    lda tmp7
    cmp num_players
    bcc @more
    jmp @shown
@more:
    ; row cell = (6 + rank*2) * 32, single-spaced above eight players
    lda tmp7
    jsr row_pitch
    clc
    adc #6
    A16
    and #$00FF
    asl a
    asl a
    asl a
    asl a
    asl a
    sta tmp5
    A8
    ; the player and their score on this event
    lda tmp7
    TAXB
    lda rank_order,x
    jsl player_offset
    stx tmp4
    A16
    lda event_idx
    and #$00FF
    asl a
    clc
    adc tmp4
    tax
    lda players+PL_SCORES,x
    sta tmp3
    A8
    ; medal, place (equal scores share it), or a dash for nothing scored
    lda tmp7
    TAXB
    lda rank_medal,x
    cmp #3
    bcc @medal
    A16
    lda tmp3
    A8
    beq @dash
    lda num_players
    cmp #$01
    beq @dash                   ; solo and under par: no place to speak of
    lda rank_place,x
    inc a
    A16
    and #$00FF
    sta tmp1
    lda tmp5
    clc
    adc #3
    tax
    A8
    ldy #2
    lda #($20 | (TP_GREY << 2))
    jsl txt_num
    bra @name
@dash:
    LDPTR0 str_dash
    A16
    lda tmp5
    clc
    adc #4
    tax
    A8
    lda #($20 | (TP_GREY << 2))
    jsl txt_print
    bra @name
@medal:
    jsr standings_medal
@name:
    lda tmp7
    TAXB
    lda rank_order,x
    pha
    A16
    lda tmp5
    clc
    adc #7
    tax
    A8
    lda #($20 | (TP_WHITE << 2))
    sta tmp6
    pla
    jsl print_player_name
    A16
    lda tmp3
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
    jmp @row
@shown:
    lda #6
    jsr row_stretch
    lda num_players
    cmp #$01
    beq @solo
    ; a field: the event's pond record under the box, if there's room
    stz txt_bg
    cmp #5
    bcs @notsolo
    lda c_bot
    clc
    adc #6                      ; box rows 5..4+c_bot, a row clear of it
    jsr rec_line
    lda c_h
    beq @notsolo
    jsr hero_name
    LDPTR0 str_h_wins
    lda rank_medal+1
    bne @ones
    LDPTR0 str_h_ties
@ones:
    ldx #(22*32 + HERO_COL + 1)
    lda #($20 | (TP_CYAN << 2))
    jsl txt_print
    bra @notsolo
@solo:
    jsr solo_lines
@notsolo:
    stz txt_bg
    PLANKS 2, 6, 28, 16
    jsr cast_setup
    jsl fade_in
    lda #SONG_STANDINGS
    jsl music_keep
    LDPTR0 str_press_a
    ldx #((CARD_LOCK << 8) | 1)
    lda c_cast
    beq @still
    ldx #((CARD_LOCK << 8) | $11) ; the medallists cheer above it
@still:
    lda #25
    jsr card_setup
    lda #TXT_WIN
    sta c_bg
    jsr field_wait              ; a field: everyone gets a look
    lda game_mode
    cmp #GM_PRACTICE
    bne @plain
    lda #$01
    sta c_opts                  ; RETRY / OTHER EVENT / MENU
    jsl card_wait
    sta g_choice
    bra @out
@plain:
    jsl card_wait
@out:
    jsl fade_out
    jsr medal_table
    jsl music_stop
    rtl

; ------------------------------------------------------------------
; The winner, half as big again as anybody else (tools/champs.py hero), beside
; their name on a board of its own, on the standings and the final table of up
; to four. Equal winners take turns. The poses are streamed: 2 KB when the pose
; changes, into the room of sprites these screens don't use.
.import badges_bg1
.global hero_body0, hero_body1, hero_head0, hero_head1, hero_palette, hero_at, stand_kind, head_palette, player_who, st_sent, st_frame, face_open, face_result, face_close, face_tick
HERO_X = 44
HERO_Y = 113                    ; top of the 48 x 80 picture: feet on the bench
HERO_COL = 9                    ; the nameplate's left edge

; A = 1 standings / 2 final: is there a winner to show? -> c_h
hero_setup:
    sta c_h
    stz c_hi
    stz c_hi+1
    lda #$FF
    sta c_hk
    stz c_hk+1
    stz c_hm+1
    lda num_players
    cmp #5
    bcs @no
    lda c_h
    cmp #$02
    beq @fin
    lda #18
    sta c_hr
    lda num_players
    cmp #$02
    bcc @no
    lda rank_medal              ; (nobody scored: nobody won)
    beq @yes
    bra @no
@fin:
    lda #17
    sta c_hr
    lda c_champs
    bne @yes
@no:
    stz c_h
@yes:
    rts

; is index A another winner? carry set = yes
hero_level:
    cmp num_players
    bcs @no
    TAXB
    lda c_h
    cmp #$02
    beq @fin
    lda rank_medal,x
    bra @t
@fin:
    lda c_place,x
@t:
    bne @no
    sec
    rts
@no:
    clc
    rts

; A = the player shown
hero_who:
    ldx c_hi
hero_nth:                       ; (X = which of them)
    lda c_h
    cmp #$02
    beq @fin
    lda rank_order,x
    rts
@fin:
    lda c_order,x
    rts

; every frame, before anybody else is drawn (the sprite list is empty)
hero_step:
    lda frame
    and #$7F
    bne @same
    lda c_hi
    inc a
    pha
    jsr hero_level
    pla
    bcs @turn
    lda #$00
@turn:
    cmp c_hi
    beq @same
    sta c_hi
    lda #$FF
    sta c_hk
    jsr hero_name
@same:
    lda frame                   ; the pose
    lsr a
    lsr a
    lsr a
    and #$03
    cmp c_hk
    beq @draw
    ldx c_hk
    sta c_hk
    cpx #$00FF                  ; somebody new
    bne @load
    jsr hero_dress
@load:
    jsr hero_load
@draw:
    lda #$01
    sta spr_size
    jsr hero_who                ; their head, in front, in fifteen colours of its own
    jsl player_who
    TAXB
    lda f:stand_kind,x
    and #$FE
    asl a
    ora c_hk
    asl a
    TAXB                        ; (cheer * 4 + pose) * 2
    A16
    lda f:hero_at,x
    pha
    and #$00FF
    clc
    adc #(HERO_X - 24)
    sta c_hx
    pla
    xba
    and #$00FF
    cmp #$0080
    bcc @down
    ora #$FF00
@down:
    clc
    adc #(HERO_Y + 8)
    sec
    sbc bg3y
    sta c_hy
    A8
    lda #($30 | (HERO_PAL << 1))
    sta spr_attr
    ldx #$0000
@hd:
    A16
    lda f:hero_hx,x
    and #$00FF
    clc
    adc c_hx
    sta spr_x
    lda f:hero_hy,x
    and #$00FF
    clc
    adc c_hy
    sta spr_y
    lda f:hero_ht,x
    and #$00FF
    clc
    adc #HERO_HEAD
    sta spr_tile
    A8
    phx
    jsl oam_put
    plx
    inx
    cpx #4
    bne @hd
    lda c_hi
    asl a
    ora #$30
    sta spr_attr
    ldx #$0000
@s:
    A16
    lda f:hero_dx,x
    and #$00FF
    clc
    adc #(HERO_X - 24)
    sta spr_x
    lda f:hero_dy,x
    and #$00FF
    clc
    adc #HERO_Y
    sec
    sbc bg3y                    ; (the final table sits lower: BOARD_DY)
    sta spr_y
    lda f:hero_t,x
    and #$00FF
    clc
    adc #CAST_TILE
    sta spr_tile
    A8
    phx
    jsl oam_put
    plx
    inx
    cpx #15
    bne @s
    rts
hero_dx: .repeat 5
         .byte 0, 16, 32
         .endrepeat
hero_dy: .byte 0, 0, 0, 16, 16, 16, 32, 32, 32, 48, 48, 48, 64, 64, 64
hero_t:  .byte 8, 10, 12, 14, 40, 42, 44, 46, 72, 74, 76, 78, 0, 2, 32
CAST_TILE = 128                 ; (ceremony.s cast_load)

HERO_HEAD = 416                 ; past the figures' rooms (stands.s)
HERO_PAL = 7
hero_hx: .byte 0, 16, 0, 16
hero_hy: .byte 0, 0, 16, 16
hero_ht: .byte 0, 2, 32, 34

; pose c_hk of whoever is up: their body in ten strips, their head in four
hero_load:
    lda #$FF                    ; (nobody else's picture this frame)
    sta st_sent
    lda frame
    sta st_frame
    jsr hero_who
    jsl player_who
    pha
    TAXB
    lda f:stand_kind,x
    pha
    and #$04                    ; cheers 2 and 3 are in the second bank
    beq @b0
    lda #^hero_body1
    bra @b
@b0:
    lda #^hero_body0
@b:
    sta ptr0+2
    pla
    and #$03
    asl a
    asl a
    ora c_hk                    ; 2 KB each
    asl a
    asl a
    asl a
    ora #$80
    sta ptr0+1
    stz ptr0
    ldx #256
    stx tmp0
    ldx #(VRAM_OBJTILES + (CAST_TILE + 8)*16)
    ldy #6
@a:
    jsr @strip
    bne @a
    ldx #128
    stx tmp0
    ldx #(VRAM_OBJTILES + CAST_TILE*16)
    ldy #4
@c:
    jsr @strip
    bne @c
    pla                         ; who: 2 KB of head each, sixteen to a bank
    cmp #16
    bcs @h1
    ldx #^hero_head0
    bra @h
@h1:
    ldx #^hero_head1
@h:
    pha
    txa
    sta ptr0+2
    pla
    and #$0F
    asl a
    asl a
    ora c_hk
    asl a
    ora #$80
    sta ptr0+1
    stz ptr0
    ldx #(VRAM_OBJTILES + HERO_HEAD*16)
    ldy #4
@d:
    jsr @strip
    bne @d
    rts
@strip:
    lda #$80
    jsl dma_queue
    A16
    lda ptr0
    clc
    adc tmp0
    sta ptr0
    txa
    clc
    adc #256                    ; the next row of tiles
    tax
    A8
    dey
    rts

; everybody's colours: the winner's are the big picture's, and a palette for their head
hero_dress:
    stz c_hm
@p:
    lda c_hm
    cmp num_players
    bcs @hero
    TAXB
    jsr hero_nth
    ldy c_hm
    jsl stand_palette
    lda c_hm
    TAXB
    lda c_h
    cmp #$02
    beq @fin
    lda rank_medal,x
    bra @m
@fin:
    lda c_place,x
@m:
    ldy c_hm
    jsl metal
    inc c_hm
    bra @p
@hero:
    jsr hero_who
    ldy c_hi
    jsl hero_palette
    jsr hero_who
    ldy #HERO_PAL
    jsl head_palette
    rts

; their name on its board (the last one's comes down first)
hero_name:
    lda c_hr
    jsr row_cell
    A16
    txa
    clc
    adc #HERO_COL
    tax
    lda #$040C                  ; 12 x 4
    sta tmp1
    A8
    phx
    stz tmp2
    lda #$20
    jsl txt_fill
    jsr buf_reset
    jsr hero_who
    jsr buf_name
    jsr buf_term
    lda c_len
    clc
    adc #4
    sta tmp1
    lda #$04
    sta tmp1+1
    plx
    phx
    lda #($20 | (TP_ORANGE << 2))
    jsl txt_box
    LDPTR0 c_buf
    A16
    pla
    clc
    adc #(32 + 2)
    tax
    A8
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_big
    rts

; what goes round the nameplate on the final table: the title over it, and,
; clear of the hero, why first is first
hero_lines:
    LDPTR0 str_h_champ
    lda num_players
    cmp #$01
    beq @solo
    lda c_champs
    cmp #$02
    bcc @t
    LDPTR0 str_h_co
    bra @t
@solo:
    LDPTR0 str_h_solo
@t:
    ldx #(15*32 + HERO_COL)
    lda #($20 | (TP_PINK << 2))
    jsl txt_print
    jsr hero_name
    lda c_bot
    cmp #12
    bcs @x
    lda #$00
    jsl why_line
    bcs @w
    jsr split_own
    beq @x
    jsr split_ptr
@w:
    lda c_bot
    clc
    adc #2
    jsr row_cell
    lda #($20 | (TP_CYAN << 2))
    jsl txt_print_centre
@x:
    rts

; the others stand to the right of the board: spr_x for the next of them, of
; Y in all (1-3)
hero_other:
    tya
    dec a
    asl a
    asl a
    clc
    adc c_ho
    TAXB
    lda f:others_x,x
    sta spr_x
    stz spr_x+1
    inc c_ho
    rts
others_x: .byte 210, 0, 0, 0,  190, 230, 0, 0,  183, 211, 239, 0

str_h_champ: .byte "TWIN PONDS CHAMPION", 0
str_h_co:    .byte "SHARING THE CROWN", 0
str_h_solo:  .byte "THE PONDS SALUTE YOU", 0
str_h_wins:  .byte "WINS IT!", 0
str_h_ties:  .byte "TIES FOR IT!", 0

; up to six players: there's room under the table for the first three, in
; their colours, wearing what they've just won, on the bench (rows 24-26).
; Seven or eight: the winner's picture is up on the board itself.
cast_setup:
    stz c_cast
    ldx #(24*32 + 1)
    A16
    lda #$031E                  ; 30 x 3
    sta tmp1
    A8
    lda #($20 | (TP_ORANGE << 2))
    jsl txt_box
    lda num_players
    cmp #9
    jcs @x
    cmp #7
    bcs @framed
    cmp #4
    bcc @n
    lda #3
@n:
    sta c_cast
    stz c_mk
@pal:
    lda c_mk
    TAXB
    lda rank_order,x
    ldy c_mk
    jsl stand_palette
    lda c_mk
    TAXB
    lda rank_medal,x
    ldy c_mk
    jsl metal
    inc c_mk
    lda c_mk
    cmp c_cast
    bne @pal
    jsr cast_draw
@x:
    rts
@framed:
    lda rank_medal
    cmp #3
    bcs @x                      ; nobody scored: nobody's picture
    ldx #(6*32 + 16)            ; between the names and the scores
    A16
    lda #$0807                  ; 7 x 8
    sta tmp1
    A8
    lda #($20 | (TP_ORANGE << 2))
    jsl txt_box
    ldx #(7*32 + 17)            ; and see-through inside
    A16
    lda #$0605                  ; 5 x 6
    sta tmp1
    A8
    stz tmp2
    lda #$20
    jsl txt_fill
    lda #$80                    ; the winner's; equal winners take turns
    sta c_cast
    stz c_face
    lda rank_order
    ldy #$0000
    jsl stand_palette
    jmp cast_draw

cast_draw:
    jsl oam_clear
    stz c_ho
    lda c_h
    beq @small
    jsr hero_step
@small:
    lda c_cast
    bmi @portrait
    stz c_mk
    bra @m
@portrait:
    lda frame
    and #$7F
    bne @same
    inc c_face                  ; the next of those level on gold, or round again
    lda c_face
    cmp num_players
    bcs @first
    TAXB
    lda rank_medal,x
    beq @face
@first:
    stz c_face
@face:
    lda c_face
    TAXB
    lda rank_order,x
    ldy #$0000
    jsl stand_palette
@same:
    ldx #156
    stx spr_x
    ldx #103
    stx spr_y
    ldx #$0030
    stx tmp5
    lda c_face
    TAXB
    lda rank_order,x
    ldx #$0000
    jsl cast_put
    rts
@m:
    lda c_h
    beq @nh
    lda c_mk
    cmp c_hi
    beq @skip
@nh:
    lda c_mk
    asl a
    ora #$30
    sta tmp5
    stz tmp5+1
    lda c_mk
    TAXB
    lda c_h
    beq @row
    phx
    lda c_cast
    dec a
    TAYB
    jsr hero_other
    plx
    bra @placed
@row:
    lda c_cast                  ; two of them stand either side of the middle
    cmp #2
    beq @two
    lda f:cast_x,x
    bra @at
@two:
    lda f:cast_x2,x
@at:
    sta spr_x
    stz spr_x+1
@placed:
    lda #189
    sta spr_y
    stz spr_y+1
    lda rank_medal,x
    cmp #3
    bcc @w
    lda #$FF
@w:
    pha
    lda rank_order,x
    pha
    A16
    lda 2,s
    and #$00FF
    tax
    A8
    pla
    jsl cast_put
    pla
@skip:
    inc c_mk
    lda c_mk
    cmp c_cast
    jne @m
    rts
cast_x: .byte 128, 76, 180
cast_x2: .byte 100, 156

; after card_setup: in a field of two or more, the standings and the medal
; table stay up STAND_LOCK frames and want the long let-go of a hand-over
field_wait:
    lda num_players
    cmp #$02
    bcc @x
    lda #STAND_LOCK
    sta c_lock
    lda #REL_NEXT
    sta c_relq
@x:
    rts

; medal icon at row cell tmp5 + 4, colour by rank_medal (A = 0..2)
standings_medal:
    TAXB
    lda f:medal_tp,x
    pha
    txa
    clc
    adc #(TXT_PLACE + TXT_WIN)
    sta tmp2
    A16
    lda tmp5
    clc
    adc #4
    tax
    A8
    pla
    jsl txt_char
    rts

medal_tp:
    .byte ($20 | (TP_YELLOW << 2)), ($20 | (TP_GREY << 2)), ($20 | (TP_ORANGE << 2))

str_dash:       .byte "-", 0
str_solo_rule:  .byte "MEDALS VS THE RECORD", 0

; going solo, inside the box under the score (row 7): how far to the next
; medal, the medal lines against the pond record, the record itself, the
; board, and the medals won so far in a competition
solo_lines:
    jsr gap_line
    lda game_mode
    cmp #GM_PRACTICE
    bne @comp
    jsr try_line
    ldx #(12*32)
    stx tmp5
    jsr par_line
    lda #14
    jsr rec_line
    jmp board_line
@comp:
    ldx #(10*32)
    stx tmp5
    jsr par_line
    lda #12
    jsr rec_line
    jsr board_line
    jmp haul_line

; row 10 in Practice: the rule the first time, then how this go compares with the best
; of the sitting: "TRY 3   BEST TODAY 3187", or "TRY 3: UP 240, A NEW BEST" (c_val = score)
try_line:
    lda p_try
    cmp #99
    bcs @n
    inc p_try
@n:
    lda p_try
    cmp #$02
    bcs @more
    ldx c_val
    stx p_best
    PRINTC 10, TP_CYAN, str_solo_rule
    rts
@more:
    jsr buf_reset
    LDPTR0 str_try
    jsr buf_str
    A16
    lda p_try
    and #$00FF
    sta tmp1
    A8
    jsr buf_num
    A16
    lda c_val
    sec
    sbc p_best
    beq @same
    bcc @same
    pha
    A8
    LDPTR0 str_try_up
    jsr buf_str
    A16
    pla
    sta tmp1
    lda c_val
    sta p_best
    A8
    jsr buf_num
    LDPTR0 str_try_new
    jsr buf_str
    bra @say
@same:
    A8
    LDPTR0 str_try_best
    jsr buf_str
    ldx p_best
    stx tmp1
    jsr buf_num
@say:
    jsr buf_term
    LDPTR0 c_buf
    ldx #(10*32)
    lda #($20 | (TP_CYAN << 2))
    jsl txt_print_centre
    rts
str_try:      .byte "TRY ", 0
str_try_up:   .byte ": UP ", 0
str_try_new:  .byte ", A NEW BEST", 0
str_try_best: .byte "   BEST TODAY ", 0

; row 8: "214 MORE FOR SILVER", or gold
gap_line:
    lda event_idx
    A16
    and #$00FF
    asl a
    tax
    lda players+PL_SCORES,x     ; player 0
    sta c_val
    A8
    lda rank_medal
    bne @short
    LDPTR0 str_gap_gold
    bra @say
@short:
    ; the next medal up: none -> bronze, bronze -> silver, silver -> gold
    cmp #3
    bcc @m
    lda #3
@m:
    dec a
    asl a
    TAXB
    A16
    lda f:gap_par,x
    tay
    lda a:$0000,y               ; par_g / par_s / par_b
    sec
    sbc c_val
    sta tmp1
    A8
    jsr buf_reset
    jsr buf_num
    LDPTR0 str_gap_more
    jsr buf_str
    lda rank_medal
    cmp #3
    bcc @n
    lda #3
@n:
    dec a
    asl a
    TAXB
    A16
    lda f:gap_name,x
    sta ptr0
    A8
    lda #^gap_name
    sta ptr0+2
    jsr buf_str
    jsr buf_term
    LDPTR0 c_buf
@say:
    ldx #(8*32)
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_print_centre
    rts

gap_par:  .addr par_g, par_s, par_b
gap_name: .addr str_m_gold, str_m_silver, str_m_bronze
str_gap_gold: .byte "GOLD! THAT'S RECORD PACE", 0
str_gap_more: .byte " MORE FOR ", 0
str_m_gold:   .byte "GOLD", 0
str_m_silver: .byte "SILVER", 0
str_m_bronze: .byte "BRONZE", 0

; A = row: "RECORD: SUITGUY 3000" centred (event_idx's #1)
rec_line:
    pha
    jsr buf_reset
    LDPTR0 str_rec_colon
    jsr buf_str
    jsr record_ptr
    A16
    txa
    clc
    adc #.loword(records + 2)
    sta ptr0
    A8
    stz ptr0+2
    jsr buf_str
    lda #' '
    jsr buf_ch
    jsr record_ptr
    A16
    lda records,x
    sta tmp1
    A8
    jsr buf_num
    jsr buf_term
    pla
    pha
    jsr row_cell
    LDPTR0 c_buf
    pla
    cmp #16                     ; beside the big winner, not over their hands
    bcc @mid
    lda c_h
    beq @mid
    A16
    txa
    clc
    adc #HERO_COL
    tax
    A8
    lda #($20 | (TP_WHITE << 2))
    jsl txt_print
    rts
@mid:
    lda #($20 | (TP_WHITE << 2))
    jsl txt_print_centre
    rts

; row 16 (14 with the medals so far under it): where this score sits on the cabin wall (c_rank from the
; score card), or what it takes to get on it
board_line:
    lda c_rank
    bmi @off
    bne @on
    LDPTR0 str_new_record
    jsr board_cell
    lda #($20 | (TP_PINK << 2))
    jsl txt_print_centre
    rts
@on:
    jsr buf_reset
    lda #'#'
    jsr buf_ch
    lda c_rank
    inc a
    jsr buf_byte
    LDPTR0 str_on_board
    jsr buf_str
    jsr buf_term
    LDPTR0 c_buf
    jsr board_cell
    lda #($20 | (TP_GREEN << 2))
    jsl txt_print_centre
    rts
@off:
    jsr buf_reset
    LDPTR0 str_top5
    jsr buf_str
    jsr record_ptr
    A16
    lda records + REC_ROW*4,x   ; #5
    sta tmp1
    A8
    jsr buf_num
    jsr buf_term
    LDPTR0 c_buf
    jsr board_cell
    lda #($20 | (TP_GREY << 2))
    jsl txt_print_centre
    rts

board_cell:
    lda game_mode
    cmp #GM_PRACTICE
    beq @p
    lda #14
    jmp row_cell
@p:
    lda #16
    jmp row_cell

; row 16: "MEDALS SO FAR  [g] 1  [s] 0  [b] 2"
haul_line:
    PRINT 4, 16, TP_GREY, str_so_far
    stz tmp6
@k:
    lda tmp6
    TAXB
    lda f:medal_tp,x
    sta tmp7
    lda tmp6
    clc
    adc #(TXT_PLACE + TXT_WIN)
    sta tmp2
    lda tmp6                    ; column 18 + k*4
    asl a
    asl a
    clc
    adc #(16*32 + 18) & $FF
    A16
    and #$00FF
    clc
    adc #(16*32) & $FF00
    tax
    A8
    lda tmp7
    jsl txt_char
    inx
    phx
    lda tmp6
    TAXB
    lda players+PL_GOLD,x       ; player 0
    A16
    and #$00FF
    sta tmp1
    A8
    plx
    ldy #1
    lda #($20 | (TP_WHITE << 2))
    jsl txt_num
    inc tmp6
    lda tmp6
    cmp #3
    bne @k
    rts

str_rec_colon: .byte "RECORD: ", 0
str_top5:      .byte "THE BOARD STARTS AT ", 0
str_so_far:    .byte "MEDALS SO FAR", 0

; ------------------------------------------------------------------
; medal_table: between events of a multiplayer competition, the running
; medal table under a ticker. Skipped after the last event
; (the ceremony follows), in Practice and for a single player.
medal_table:
    lda game_mode
    cmp #GM_PRACTICE
    bne @mode_ok
    rts
@mode_ok:
    lda num_players
    cmp #$02
    bcs @players_ok
    rts
@players_ok:
    ; next event and how many are done
    lda #$FF
    sta c_next
    stz c_done
    stz c_total
    ldx #$0000
@count:
    lda event_on,x
    beq @cn
    inc c_total
    txa
    cmp event_idx
    beq @done
    bcs @later
@done:
    inc c_done
    bra @cn
@later:
    lda c_next
    bpl @cn
    txa
    sta c_next
@cn:
    inx
    cpx #NUM_EVENTS
    bne @count
    lda c_next
    bpl @show
    rts
@show:
    jsl final_sort
    jsr menu_setup
    ldx #.loword(-BOARD_DY)      ; the whole screen a little lower: its top board starts on row 0
    stx bg3y
    jsr draw_table
    PLATE 0, str_medal_table
    ROPES 0, 3, 28, 3
    ROPES 31, 3, 28, 1             ; (and in the 4 lines above row 0)
    ; the ticker: "EVENT 2 OF 4 DONE +++ KEV LEADS ON 8 PTS +++ NEXT UP: ..."
    jsr buf_reset
    LDPTR0 str_tk_after
    jsr buf_str
    lda c_done
    jsr buf_byte
    LDPTR0 str_tk_of
    jsr buf_str
    lda c_total
    jsr buf_byte
    LDPTR0 str_tk_events
    jsr buf_str
    lda c_champs
    bne @lead
    LDPTR0 str_tk_none
    jsr buf_str
    bra @nextup
@lead:
    cmp #$01
    beq @one
    LDPTR0 str_tk_tied
    jsr buf_str
    bra @pts
@one:
    lda c_order
    jsr buf_name
    lda c_tie
    beq @clear
    LDPTR0 str_tk_leads_on      ; level on points: say what splits them
    jsr buf_str
    jsr why_append
    LDPTR0 str_tk_sep
    jsr buf_str
    bra @nextup
@clear:
    LDPTR0 str_tk_leads
    jsr buf_str
@pts:
    lda c_order
    jsl player_offset
    A16
    lda players+PL_POINTS,x
    sta tmp1
    A8
    jsr buf_pts
    LDPTR0 str_tk_pts
    jsr buf_str
@nextup:
    ; level on points but placed apart lower down: say what split them
    jsr split_own
    beq @nosplit
    jsr split_ptr
    jsr buf_str
    LDPTR0 str_tk_sep
    jsr buf_str
@nosplit:
    LDPTR1 tk_after             ; the local radio: a word on what just happened...
    lda event_idx
    jsr table_ptr
    jsr buf_str
    LDPTR0 str_tk_sep
    jsr buf_str
    LDPTR0 str_tk_next
    jsr buf_str
    LDPTR1 ev_names
    lda c_next
    jsr table_ptr
    jsr buf_str
    LDPTR0 str_tk_sep
    jsr buf_str
    lda c_done                  ; the last one, of three or more, pays double (game.s last_call)
    inc a
    cmp c_total
    bne @nlast
    cmp #$03
    bcc @nlast
    LDPTR0 str_lastcall
    jsr buf_str
    LDPTR0 str_tk_sep
    jsr buf_str
@nlast:
    jsl turn_order              ; last place opens
    lda turn_ord
    jsr buf_name
    LDPTR0 str_tk_opens
    jsr buf_str
    ; anyone who scored nothing on this one gets a line (the first of them)
    stz c_mk
@zero:
    lda c_mk
    cmp num_players
    bcs @tkdone
    jsl player_offset
    stx tmp4
    A16
    lda event_idx
    and #$00FF
    asl a
    clc
    adc tmp4
    tax
    lda players+PL_SCORES,x
    A8
    beq @zfound
    inc c_mk
    bra @zero
@zfound:
    lda c_mk
    jsr buf_name
    lda event_idx
    cmp #EV_DIVE
    bne @leafs
    LDPTR0 str_tk_onplace
    bra @zline
@leafs:
    LDPTR0 str_tk_leafs
@zline:
    jsr buf_str
@tkdone:
    lda night                   ; ...and the news, a different item after every event
    and #$0F
    clc
    adc c_done
@mod:
    cmp #TK_NEWS
    bcc @news
    sbc #TK_NEWS
    bra @mod
@news:
    pha
    LDPTR1 tk_news
    pla
    jsr table_ptr
    jsr buf_str
    LDPTR0 str_tk_sep
    jsr buf_str
    ; under the table, when the box leaves a row clear of the ticker
    lda f:c_split
    beq @nosl
    lda c_bot
    inc a
    inc a
    cmp #21
    bcc @slrow
    lda #20
@slrow:
    cmp c_bot
    beq @nosl
    bcc @nosl
    jsr row_cell
    jsr split_ptr
    lda #($20 | (TP_CYAN << 2))
    jsl txt_print_centre
@nosl:
    ldx #(22*32 + 1)
    A16
    lda #$031E                  ; 30 x 3
    sta tmp1
    stz c_tpos
    A8
    lda #($20 | (TP_ORANGE << 2))
    jsl txt_box
    jsr ticker_draw
    lda #(173 + BOARD_DY)       ; and the field on top of it
    sta c_casty
    lda #$FF
    sta c_castm
    jsr table_cast
    jsl fade_in
    LDPTR0 str_press_a
    lda #26
    ldx #((CARD_LOCK << 8) | 7)
    jsr card_setup
    lda #$04
    sta c_opts                  ; NEXT EVENT / TO THE BONFIRE
    jsr field_wait
@ask:
    jsl card_wait
    cmp #$01
    bne @go
    lda #$03                    ; SKIP THE REST? NO / YES
    sta c_opts
    stz c_def
    lda #16
    sta c_lock
    lda #REL_FRAMES
    sta c_relq
    lda #26
    jsr blank_row
    lda #$01                    ; the ticker stops, and asks
    sta c_hook
    lda #TXT_WIN
    sta txt_bg
    ldx #(TICK_ROW*32 + 2)
    LDPTR0 str_skip_q
    lda #($20 | (TP_ORANGE << 2))
    jsl txt_print
    stz txt_bg
    jsl card_wait
    pha
    lda #$07
    sta c_hook
    pla
    cmp #$01
    beq @fire
    lda #$04                    ; NO: on with it
    sta c_opts
    stz c_def
    lda #16
    sta c_lock
    bra @ask
@fire:
    sta g_short                 ; game.s goes to the ceremony after this one
@go:
    jsl fade_out
    rts

str_skip_q:      .byte "  SKIP TO THE BONFIRE NOW?  ", 0

str_medal_table: .byte "MEDAL TABLE", 0
tk_after: .addr tka_badm, tka_arch, tka_fire, tka_kite, tka_penny, tka_dive, tka_sun
tka_badm:  .byte "ONE BIRDIE STILL ON THE ROOF", 0
tka_arch:  .byte "PLEASE RETURN ALL ARROWS", 0
tka_fire:  .byte "EVERYTHING SMELLS OF SMOKE NOW", 0
tka_kite:  .byte "TALL TREES: PLEASE GIVE IT BACK", 0
tka_penny: .byte "HOT DOGS: ONE FEWER THAN BEFORE", 0
tka_dive:  .byte "DRY TOWELS: NONE", 0
tka_sun:   .byte "COLIN VISIBLE FROM ORBIT", 0
TK_NEWS = 12
tk_news: .addr tkn0, tkn1, tkn2, tkn3, tkn4, tkn5, tkn6, tkn7, tkn8, tkn9, tkn10, tkn11
tkn0:  .byte "TONIGHT: LOW OF 3. BRING A SWEATER", 0
tkn1:  .byte "LOST: ONE FLIP-FLOP, NORTH POND", 0
tkn2:  .byte "HIGHWAY 400 SOUTHBOUND: DON'T", 0
tkn3:  .byte "FOUND: ONE FLIP-FLOP, SOUTH POND", 0
tkn4:  .byte "BLACK FLY COUNT: YES", 0
tkn5:  .byte "BEER STORE CLOSES AT 6. IT'S 6:15", 0
tkn6:  .byte "WHO HAS THE BOTTLE OPENER?", 0
tkn7:  .byte "TRAFFIC ON THE DOCK: ONE GOOSE", 0
tkn8:  .byte "ONE BAR OF SIGNAL, IF YOU STAND ON THE CAR", 0
tkn9:  .byte "THE GOOD CHIPS ARE GONE. NOBODY KNOWS", 0
tkn10: .byte "SOMEBODY LEFT THE COOLER OPEN", 0
tkn11: .byte "WATER TEMPERATURE: DON'T ASK", 0
str_tk_after:    .byte "EVENT ", 0
str_tk_of:       .byte " OF ", 0
str_tk_events:   .byte " DONE +++ ", 0
str_tk_none:     .byte "NO MEDALS YET. ANYONE? +++ ", 0
str_tk_tied:     .byte "TIED AT THE TOP ON ", 0
str_tk_leads:    .byte " LEADS ON ", 0
str_tk_leads_on: .byte " LEADS, ", 0
str_tk_pts:      .byte " +++ ", 0
str_tk_next:     .byte "NEXT UP: ", 0
str_tk_sep:      .byte " +++ ", 0
str_tk_opens:    .byte " GOES FIRST +++ ", 0
str_tk_leafs:    .byte ": 1 PT FOR SHOWING UP +++ ", 0
str_tk_onplace:  .byte " IS STILL IN THE POND +++ ", 0

; ------------------------------------------------------------------
; draw_table: rows 3..21, the medal table in final_sort order
;   place[jersey] name   G S B  PTS SCORE
; The jersey is a sprite in the player's sponsor colours (sprite palette =
; row), so two PLAYER 1s can still be told apart.
MARK_TILE = 64                  ; spare OBJ tiles on the menu screens (the cast has 128 up)
draw_table:
    jsl cast_load
    jsl cast_shrug
    VLOAD (VRAM_OBJTILES + MARK_TILE*16), mark_tile, 64
    stz c_mk
@pal:
    lda c_mk
    cmp num_players
    bcs @paldone
    TAXB
    lda c_order,x
    ldy c_mk
    cpy #8                      ; rows 9-12 borrow colours 13-15 of the
    bcs @borrow                 ; first four rows' palettes (marker tile 2)
    jsl stand_palette
    lda c_mk
    TAXB
    lda c_place,x
    ldy c_mk
    jsl metal
    inc c_mk
    bra @pal
@borrow:
    jsl player_offset
    lda players+PL_SPONSOR,x
    A16
    and #$00FF
    sta tmp0
    asl a
    adc tmp0
    asl a
    tax
    lda c_mk
    and #$0003
    asl a
    asl a
    asl a
    asl a
    asl a
    tay
    lda f:jerseys,x
    sta pal_buf+256+26,y
    lda f:jerseys+2,x
    sta pal_buf+256+28,y
    lda f:jerseys+4,x
    sta pal_buf+256+30,y
    A8
    inc c_mk
    jmp @pal
@paldone:
    lda #$01
    sta pal_dirty
    jsl oam_clear
    jsr draw_markers
    ; the box fits the field: 30 wide, 3 + 2 per player high (rows 3..c_bot)
    lda num_players
    jsr box_rows
    clc
    adc #3
    sta tmp1+1
    clc
    adc #2
    sta c_bot
    pha
    ; behind the cells the jerseys stand in: the board's own brown, on the layer
    ; the sponsors' signs are on (one of its fill tiles down column 4,
    ; as far as the board goes)
    lda #$80
    sta VMAIN
    ldx #VRAM_BG1MAP
    stx VMADDL
    ldx #$0000
    ldy #1024
@clr:
    stx VMDATAL
    dey
    bne @clr
    lda c_bot
    dec a
    dec a
    dec a
    TAXB                        ; rows
    A16
    lda #(VRAM_BG1MAP + 4*32 + 4)
@col:
    sta VMADDL
    pha
    lda f:badges_bg1 + (22*32 + 27)*2
    sta VMDATAL
    pla
    clc
    adc #32
    dex
    bne @col
    A8
    lda tm_sh
    ora #$01
    sta tm_sh
    pla
    lda #30
    sta tmp1
    ldx #(3*32 + 1)
    lda #($20 | (TP_ORANGE << 2))
    jsl txt_box
    lda #TXT_WIN
    sta txt_bg
    ; header: medal icons, PTS, SCORE
    lda #(TXT_PLACE + TXT_WIN)
    sta tmp2
    ldx #(4*32 + 15)
    lda f:medal_tp
    jsl txt_char
    ldx #(4*32 + 17)
    inc tmp2
    lda f:medal_tp+1
    jsl txt_char
    ldx #(4*32 + 19)
    inc tmp2
    lda f:medal_tp+2
    jsl txt_char
    PRINT 21, 4, TP_GREY, str_cols
    stz tmp7
@row:
    lda tmp7
    cmp num_players
    bcc @r
    jmp @listed
@r:
    lda tmp7
    jsr row_pitch
    clc
    adc #6
    A16
    and #$00FF
    asl a
    asl a
    asl a
    asl a
    asl a
    sta tmp5
    A8
    ; place (equal keys share it)
    lda tmp7
    TAXB
    lda c_place,x
    inc a
    A16
    and #$00FF
    sta tmp1
    lda tmp5
    clc
    adc #2
    tax
    A8
    ldy #2
    lda #($20 | (TP_GREY << 2))
    jsl txt_num
    ; a see-through cell in the window for the jersey sprite (BG3 sits on top)
    stz tmp2
    A16
    lda tmp5
    clc
    adc #4
    tax
    A8
    lda #$20
    jsl txt_char
    ; name: champions in yellow
    lda tmp7
    TAXB
    lda c_order,x
    sta tmp4
    lda #($20 | (TP_WHITE << 2))
    sta tmp6
    lda c_champs
    beq @nc
    lda c_place,x
    bne @nc
    lda #($20 | (TP_YELLOW << 2))
    sta tmp6
@nc:
    A16
    lda tmp5
    clc
    adc #6                      ; a cell clear of the jersey
    tax
    A8
    lda tmp4
    jsl print_player_name
    ; gold silver bronze (columns 15, 17, 19), each in its medal's colour,
    ; two cells clear of the longest name, so "PLAYER 2  0 0 0" never reads
    ; as "PLAYER 20"
    lda tmp4
    jsl player_offset
    stx tmp4
    ldy #$0000
@g:
    phy
    tyx
    lda f:medal_tp,x
    sta tmp6
    A16
    tya
    clc
    adc tmp4
    tax
    lda players+PL_GOLD,x
    and #$00FF
    sta tmp1
    tya
    asl a
    clc
    adc tmp5
    adc #15
    tax
    A8
    lda tmp6
    ldy #1
    jsl txt_num
    ply
    iny
    cpy #3
    bne @g
    ldx tmp4
    A16
    lda players+PL_POINTS,x
    sta tmp1
    lda tmp5
    clc
    adc #21
    tax
    A8
    ldy #3
    lda #($20 | (TP_CYAN << 2))
    jsl txt_num
    ldx tmp4
    A16
    lda players+PL_TOTAL,x
    sta tmp1
    lda tmp5
    clc
    adc #25
    tax
    A8
    ldy #5
    lda #($20 | (TP_WHITE << 2))
    jsl txt_num
    inc tmp7
    jmp @row
@listed:
    stz txt_bg
    lda #28
    sta tmp1
    lda c_bot
    sec
    sbc #4
    sta tmp1+1
    ldx #(4*32 + 2)
    jsl txt_planks
    lda #6
    jmp row_stretch

; the jersey markers (sprites), one per table row
draw_markers:
    stz c_mk
@m:
    lda c_mk
    cmp num_players
    bcs @x
    jsr row_pitch
    clc
    adc #6
    asl a
    asl a
    asl a
    dec a
    sta spr_y
    lda num_players
    cmp #9
    bcc @plain
    lda c_mk                    ; (2 px more a row: row_stretch)
    asl a
    clc
    adc spr_y
    sta spr_y
@plain:
    A16
    lda spr_y
    and #$00FF
    ldx wood_top                ; (row_stretch scrolls the table itself, from 0)
    cpx #$0100
    bcs @high
    sbc bg3y                    ; (carry clear: a line up, as the text shows)
    inc a
@high:
    sta spr_y
    lda #32                     ; column 4, beside the place
    sta spr_x
    lda c_mk
    and #$0008                  ; rows 9-12: the second marker tile
    beq @t1
    lda #$0001
@t1:
    clc
    adc #MARK_TILE
    sta spr_tile
    A8
    lda c_mk
    and #$07
    asl a
    ora #$30
    sta spr_attr
    stz spr_size
    jsl oam_put
    inc c_mk
    bra @m
@x:
    rts

str_cols: .byte "PTS SCORE", 0

; 8x8 jersey, 4bpp: 1 outline, 5 jersey, 6 shade, 7 trim
mark_tile:
    .byte $66, $00, $FF, $00, $FF, $18, $7E, $00, $7E, $18, $7E, $00, $42, $3C, $3C, $00
    .byte $00, $00, $66, $00, $7E, $00, $3C, $00, $3C, $00, $3C, $00, $3C, $00, $00, $00
    .byte $66, $00, $FF, $00, $FF, $18, $7E, $00, $7E, $18, $7E, $00, $42, $3C, $3C, $00
    .byte $00, $00, $66, $66, $7E, $7E, $3C, $3C, $3C, $3C, $3C, $3C, $3C, $3C, $00, $00   ; (the same in colours 13-15)

; ------------------------------------------------------------------
; final_sort: c_order = players by medal points, then golds, silvers,
; bronzes (cmp_keys); c_place = their places (equal on all four = shared
; place); c_champs = how many share first (0 if nobody won a medal);
; c_tie = what split the top two (tie_reason)
final_sort:
    ldx #$0000
@init:
    txa
    sta c_order,x
    inx
    cpx #MAX_PLAYERS
    bne @init
    stz tmp7                    ; i
@outer:
    lda tmp7
    sta tmp6                    ; best
    inc a
    sta tmp6+1                  ; j
@inner:
    lda tmp6+1
    cmp num_players
    bcs @take
    TAXB
    lda c_order,x
    jsl player_offset
    stx tmp4
    lda tmp6
    TAXB
    lda c_order,x
    jsl player_offset
    txy
    ldx tmp4
    jsr cmp_keys                ; j beats best?
    bcc @nj
    beq @nj
    lda tmp6+1
    sta tmp6
@nj:
    inc tmp6+1
    bra @inner
@take:
    ; move best to slot i, shifting the others down (equal keys keep player order)
    lda tmp6
    TAXB
    lda c_order,x
    sta tmp5
@sh:
    txa
    cmp tmp7
    beq @put
    lda c_order-1,x
    sta c_order,x
    dex
    bra @sh
@put:
    lda tmp5
    sta c_order,x
    inc tmp7
    lda tmp7
    cmp num_players
    bcc @outer
    ; places
    stz c_place
    ldx #$0001
@pl:
    txa
    cmp num_players
    bcs @champs
    stx tmp4
    lda c_order,x
    jsl player_offset
    stx tmp3
    ldx tmp4
    lda c_order-1,x
    jsl player_offset
    txy
    ldx tmp3
    jsr cmp_keys
    php
    ldx tmp4
    plp
    bne @new
    lda c_place-1,x
    bra @st
@new:
    txa
@st:
    sta c_place,x
    inx
    bra @pl
@champs:
    stz c_champs
    lda c_order
    jsl player_offset
    A16
    lda players+PL_POINTS,x
    A8
    beq @x
    ldx #$0000
@ch:
    txa
    cmp num_players
    bcs @x
    lda c_place,x
    bne @x
    inc c_champs
    inx
    bra @ch
@x:
    jsr tie_reason
    jsr split_reason
    rtl

; X, Y = player offsets -> flags of "X's key vs Y's key" (C = X >= Y, Z = equal)
; Key: medal points, then golds, silvers, bronzes. Never raw scores: every
; event scores on its own scale, so a sum of them would let the widest one
; decide a tied competition.
cmp_keys:
    A16
    lda players+PL_POINTS,x
    cmp players+PL_POINTS,y
    A8
    bne @d
    lda players+PL_GOLD,x
    cmp players+PL_GOLD,y
    bne @d
    lda players+PL_SILVER,x
    cmp players+PL_SILVER,y
    bne @d
    lda players+PL_BRONZE,x
    cmp players+PL_BRONZE,y
    bne @d
    A16                         ; neither has a point: then it's who scored more
    lda players+PL_POINTS,x
    bne @even
    lda players+PL_TOTAL,x
    cmp players+PL_TOTAL,y
    A8
    rts
@even:
    cmp players+PL_POINTS,y
    A8
@d:
    rts

; c_tie: why first place is first, once someone has a medal and there are
; two or more players: 0 clear on points, 1 more golds, 2 more silvers,
; 3 more bronzes, 4 level on everything (a shared title)
tie_reason:
    stz c_tie
    lda c_champs
    beq @x
    lda num_players
    cmp #$02
    bcc @x
    lda c_order+1
    jsl player_offset
    txy
    lda c_order
    jsl player_offset
    A16
    lda players+PL_POINTS,x
    cmp players+PL_POINTS,y
    A8
    bne @x
    lda players+PL_GOLD,x
    cmp players+PL_GOLD,y
    bne @g
    lda players+PL_SILVER,x
    cmp players+PL_SILVER,y
    bne @s
    lda players+PL_BRONZE,x
    cmp players+PL_BRONZE,y
    bne @b
    lda #$04
    bra @set
@g:
    lda #$01
    bra @set
@s:
    lda #$02
    bra @set
@b:
    lda #$03
@set:
    sta c_tie
@x:
    rts

; c_split: what split the first two players level on points but not on
; place, from the top of the table down: 0 none, 1 golds, 2 silvers, 3 bronzes
split_reason:
    lda #$00
    sta f:c_split
    ldx #$0001
@p:
    txa
    cmp num_players
    bcs @x
    lda c_place,x
    cmp c_place-1,x
    beq @n                      ; a shared place: nothing split them
    stx tmp4
    lda c_order,x
    jsl player_offset
    stx tmp3
    ldx tmp4
    lda c_order-1,x
    jsl player_offset
    txy
    ldx tmp3
    A16
    lda players+PL_POINTS,x
    beq @n1                     ; (nor two without a point: their totals did)
    cmp players+PL_POINTS,y
    bne @n1
    A8
    lda players+PL_GOLD,x
    cmp players+PL_GOLD,y
    bne @g
    lda players+PL_SILVER,x
    cmp players+PL_SILVER,y
    bne @s
    lda #$03
    bra @set
@s:
    lda #$02
    bra @set
@g:
    lda #$01
@set:
    sta f:c_split
@x:
    rts
@n1:
    A8
    ldx tmp4
@n:
    inx
    bra @p

; ptr0 = the line for c_split: "LEVEL PTS: GOLDS DECIDE" (28 at most): what
; split them, and that the SCORE column never does
split_ptr:
    LDPTR0 str_split_g
    lda f:c_split
    cmp #$02
    bcc @x
    beq @s
    LDPTR0 str_split_b
    rts
@s:
    LDPTR0 str_split_s
@x:
    rts

; 1 = a lower points tie split by medals needs its own line: c_split, and
; first place isn't already explained by one (c_tie 1 / 2 / 3 say MORE GOLD)
split_own:
    lda f:c_split
    beq @x
    lda c_tie
    beq @y
    cmp #$04
    beq @y
    lda #$00
    rts
@y:
    lda #$01
@x:
    rts

; split_line (jsl, the ceremony): carry set and ptr0 = the split_ptr line
; when split_own wants one, else carry clear
split_line:
    jsr split_own
    beq @no
    jsr split_ptr
    sec
    rtl
@no:
    clc
    rtl

str_split_g: .byte "LEVEL PTS: GOLDS DECIDE", 0
str_split_s: .byte "LEVEL PTS: SILVERS DECIDE", 0
str_split_b: .byte "LEVEL PTS: BRONZES DECIDE", 0

; why_line (jsl): A = 1 to explain a clear win too ("13 PTS TO 8"), 0 for
; ties only ("TIED ON 13 PTS: MORE GOLD", "TIED ON 13 PTS AND MEDALS")
; -> carry set and ptr0 = the line (c_buf), or carry clear for none
why_line:
    sta tmp6
    lda c_champs
    beq @none
    lda num_players
    cmp #$02
    bcc @none
    lda c_tie
    bne @say
    lda tmp6
    beq @none
@say:
    jsr buf_reset
    jsr why_append
    jsr buf_term
    LDPTR0 c_buf
    sec
    rtl
@none:
    clc
    rtl

; append the reason for first place (c_tie) to c_buf
why_append:
    lda c_tie
    beq @clear
    LDPTR0 str_why_tied
    jsr buf_str
    jsr lead_pts
    jsr buf_pts
    lda c_tie
    dec a
    asl a
    TAXB
    A16
    lda f:why_end,x
    sta ptr0
    A8
    lda #^why_end
    sta ptr0+2
    jmp buf_str
@clear:
    jsr lead_pts
    jsr buf_pts
    LDPTR0 str_why_to
    jsr buf_str
    lda c_order+1
    jsl player_offset
    A16
    lda players+PL_POINTS,x
    sta tmp1
    A8
    jmp buf_num

; tmp1 = first place's medal points
lead_pts:
    lda c_order
    jsl player_offset
    A16
    lda players+PL_POINTS,x
    sta tmp1
    A8
    rts

str_why_tied: .byte "TIED ON ", 0
str_why_to:   .byte " TO ", 0
why_end:      .addr str_why_g, str_why_s, str_why_b, str_why_all
str_why_g:    .byte ": MORE GOLD", 0
str_why_s:    .byte ": MORE SILVER", 0
str_why_b:    .byte ": MORE BRONZE", 0
str_why_all:  .byte " AND MEDALS", 0

; A = row -> X = row * 32 (keeps ptr0)
; A = players -> A = text rows their list takes (above eight: as eight)
box_rows:
    .a8
    cmp #9
    bcc @two
    lda #8
@two:
    asl a
    rts

; A = rank -> A = its row under the first: double-spaced up to eight
; players, a row each above (row_stretch gives them 10 px)
row_pitch:
    .a8
    pha
    lda num_players
    cmp #9
    pla
    bcs @one
    asl a
@one:
    rts

row_cell:
    A16
    and #$00FF
    asl a
    asl a
    asl a
    asl a
    asl a
    tax
    A8
    rts

; final_table: the overall standings, then REMATCH / 1 EVENT / TITLE.
; A = where the cursor starts (0 REMATCH after the podium, 1 back from
; 1 EVENT) -> A = 0 / 1 / 2. TITLE throws the roster away, so it asks first
; (cursor on NO); A wants a real let-go first, so a player still tapping A
; through the podium neither starts a whole new set nor loses the crew.
; A = $80: just the table, A goes on (before the credits)
final_table:
    sta c_fdef
    jsr menu_setup
    ldx #.loword(-BOARD_DY)      ; the whole screen a little lower: its top board starts on row 0
    stx bg3y
    lda #$02
    jsr hero_setup
    jsr draw_table
    PLATE 0, str_final
    ROPES 0, 3, 28, 3
    ROPES 31, 3, 28, 1             ; (and in the 4 lines above row 0)
    jsr final_lines
    ldx #(24*32 + 1)
    A16
    lda #$031E                  ; 30 x 3: the choices
    sta tmp1
    A8
    lda #($20 | (TP_ORANGE << 2))
    jsl txt_box
    lda #(189 + BOARD_DY)       ; the field on top of it, medals and all
    sta c_casty
    stz c_castm
    jsr table_cast
    LDPTR0 str_press_a
    lda #25
    ldx #((CARD_LOCK << 8) | 3)
    jsr card_setup
    lda #TXT_WIN
    sta c_bg
    lda c_fdef
    bpl @choose
    lda #REL_NEXT               ; the podium's cheering must not tap it away
    sta c_relq
    stz c_esc
    jsl fade_in
    lda #SONG_STANDINGS
    jsl music_keep
    jsl card_wait
    jsl fade_out
    rtl
@choose:
    lda #$02
    sta c_opts                  ; REMATCH / 1 EVENT / TITLE
    lda c_fdef
    sta c_def
    ; the cursor starts on REMATCH: a tap carried through the podium must
    ; stop (the long let-go, no tapping through) before A starts a new set
    lda #REL_NEXT
    sta c_relq
    lda #150                    ; (and a slow one, tapping through the credits, gets
    sta c_lock                  ; two and a half seconds to see what's being asked)
    stz c_esc
    jsr card_fade_in            ; the cursor moves during the fade
    lda #SONG_STANDINGS
    jsl music_keep
@ask:
    jsl card_wait
    cmp #$02
    bne @go
    jsr title_confirm
    bcs @title
    ; NO: back to the choices, the cursor still on TITLE
    lda #$02
    sta c_opts
    sta c_def
    lda #16
    sta c_lock
    bra @ask
@title:
    lda #$02
@go:
    pha
    jsl fade_out
    jsl music_stop
    pla
    rtl

; under the final table's box: the champion, then how first place was
; decided when points alone didn't
final_lines:
    lda c_h
    beq @plain
    jmp hero_lines
@plain:
    ; rows under the box, 16 px apart, down to row 23 (clear of the
    ; choices): (23 - c_bot) / 2 of them, 1 for a full field of eight
    lda #23
    sec
    sbc c_bot
    lsr a
    cmp #3
    bcc @fl
    lda #2                      ; (the field stands under them)
@fl:
    sta c_fl
    ; the lines that want one: the champion, why first place is first
    ; (why_line), a points tie lower down split by medals (split_own)
    lda #$00
    jsl why_line
    lda #$00
    rol a
    sta c_fl+1
    jsr split_own
    sta c_fl+2
    clc
    adc c_fl+1
    inc a
    sta c_fl+3                  ; lines wanted
    lda c_bot
    clc
    adc #2
    sta c_mk                    ; the next free row
    ; short of rows, the champion gives way first (their names are yellow
    ; in the table, and the ceremony has just said it), then the why
    lda c_fl+3
    cmp c_fl
    beq @champ
    bcc @champ
    dec c_fl+3
    bra @why
@champ:
    jsr buf_reset
    lda c_champs
    bne @won
    LDPTR0 str_nobody
    jsr buf_str
    bra @line
@won:
    cmp #$01
    beq @one
    LDPTR0 str_cochamps
    jsr buf_str
    bra @line
@one:
    LDPTR0 str_champ
    jsr buf_str
    lda c_order
    jsr buf_name
@line:
    jsr buf_term
    lda c_mk
    jsr row_cell
    LDPTR0 c_buf
    lda #($20 | (TP_PINK << 2))
    jsl txt_print_centre
    inc c_mk
    inc c_mk
@why:
    lda c_fl+1
    beq @split
    lda c_fl+3
    cmp c_fl
    beq @w
    bcc @w
    dec c_fl+3
    bra @split
@w:
    lda #$00
    jsl why_line                ; ptr0 = the line again
    lda c_mk
    jsr row_cell
    lda #($20 | (TP_CYAN << 2))
    jsl txt_print_centre
    inc c_mk
    inc c_mk
@split:
    lda c_fl+2
    beq @x
    lda c_mk
    jsr row_cell
    jsr split_ptr
    lda #($20 | (TP_CYAN << 2))
    jsl txt_print_centre
@x:
    rts

; "LEAVE AND LOSE 4 PLAYERS?" on row 23 (over the lines under the table for
; now), NO / YES on the choices' row 25, on NO after a short lockout and a
; let-go -> carry set = YES
title_confirm:
    jsr buf_reset
    LDPTR0 str_leave
    jsr buf_str
    lda num_players
    jsr buf_byte
    LDPTR0 str_lose_n
    lda num_players
    cmp #$02
    bcs @pl
    LDPTR0 str_lose_1
@pl:
    jsr buf_str
    jsr buf_term
    lda #$01                    ; the field steps off while it's asked
    sta c_hook
    jsl oam_clear
    jsr draw_markers
    lda #23
    jsr blank_row
    lda #23
    jsr row_cell
    LDPTR0 c_buf
    lda #($20 | (TP_ORANGE << 2))
    jsl txt_print_centre
    lda #$03
    sta c_opts
    stz c_def                   ; NO
    lda #16
    sta c_lock
    lda #REL_FRAMES             ; a deliberate choice: the short let-go
    sta c_relq
    jsl card_wait
    pha
    lda #23
    jsr blank_row
    jsr final_lines
    lda #$03
    sta c_hook
    pla
    cmp #$01
    rts

; A = row: blank columns 2-29
blank_row:
    jsr row_cell
    inx
    inx
    A16
    lda #$011C
    sta tmp1
    A8
    stz tmp2
    lda #$20
    jsl txt_fill
    rts

str_leave:  .byte "LEAVE AND LOSE ", 0
str_lose_n: .byte " PLAYERS?", 0
str_lose_1: .byte " PLAYER?", 0

str_final:    .byte "FINAL STANDINGS", 0
str_champ:    .byte "CHAMPION: ", 0
str_cochamps: .byte "CO-LEGENDS OF TWIN PONDS", 0
str_nobody:   .byte "THERE'S ALWAYS NEXT MAY", 0

; ------------------------------------------------------------------
; records_board: the cabin wall, the top five of one event per page;
; LEFT / RIGHT turn the page, A / B / START go back.
records_board:
    stz c_page
    jsr menu_setup
    jsr rb_draw
    jsl fade_in
    lda #SONG_MENU
    jsl music_keep
@w:
    jsl wait_frame
    jsl menu_backdrop_tick
    A16
    lda pad_new
    bit #(PAD_A | PAD_B | PAD_START)
    bne @out
    bit #(PAD_LEFT | PAD_UP)
    bne @prev
    bit #(PAD_RIGHT | PAD_DOWN | PAD_SELECT)
    bne @next
    A8
    bra @w
@prev:
    A8
    lda c_page
    bne @p1
    lda #NUM_EVENTS
@p1:
    dec a
    bra @flip
@next:
    A8
    lda c_page
    inc a
    cmp #NUM_EVENTS
    bcc @flip
    lda #$00
@flip:
    sta c_page
    SFX SFX_BLIP
    jsr rb_draw
    bra @w
@out:
    A8
    SFX SFX_BACK
    jsl fade_out
    rtl

rb_draw:
    lda c_page
    sta event_idx
    ldx #(5*32 + 1)
    A16
    lda #$111E                  ; 30 x 17
    sta tmp1
    A8
    lda #($20 | (TP_ORANGE << 2))
    jsl txt_box
    lda #TXT_WIN
    sta txt_bg
    PLATE 1, str_records
    ROPES 0, 3, 28, 5
    LDPTR1 ev_names
    ldx #(6*32)
    lda #($20 | (TP_WHITE << 2))
    jsr big_ev_entry_c
    LDPTR1 ev_places
    ldx #(8*32)
    lda #($20 | (TP_CYAN << 2))
    jsr print_ev_entry_c
    stz tmp7                    ; rank
@rank:
    ; tmp5 = row cell (10 + rank*2) * 32
    lda tmp7
    asl a
    clc
    adc #10
    A16
    and #$00FF
    asl a
    asl a
    asl a
    asl a
    asl a
    sta tmp5
    A8
    ; the place as a number: the medal icons on this page mean the SOLO
    ; thresholds below, so a rank never wears one (#1 in yellow)
    lda tmp7
    inc a
    A16
    and #$00FF
    sta tmp1
    lda tmp5
    clc
    adc #5
    tax
    A8
    ldy #1
    lda tmp7
    bne @grey
    lda #($20 | (TP_YELLOW << 2))
    bra @num
@grey:
    lda #($20 | (TP_GREY << 2))
@num:
    jsl txt_num
@who:
    ; entry = records + rank*REC_ROW + event*16
    lda tmp7
    sta WRMPYA
    lda #REC_ROW
    sta WRMPYB
    jsr record_ptr
    A16
    txa
    clc
    adc RDMPYL
    sta tmp4
    clc
    adc #.loword(records + 2)
    sta ptr0
    A8
    stz ptr0+2
    A16
    lda tmp5
    clc
    adc #8
    tax
    A8
    lda tmp7
    beq @first
    lda #($20 | (TP_WHITE << 2))
    bra @nm
@first:
    lda #($20 | (TP_YELLOW << 2))
@nm:
    jsl txt_print
    ldx tmp4
    A16
    lda records,x
    sta tmp1
    lda tmp5
    clc
    adc #20
    tax
    A8
    ldy #5
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_num
    inc tmp7
    lda tmp7
    cmp #5
    jne @rank
    ; a solo player's medal lines come from #1
    jsl par_calc
    ldx #(20*32)
    stx tmp5
    jsr par_line
    stz txt_bg
    PLANKS 2, 9, 28, 12
    ; page: < 2 OF 5 >
    jsr buf_reset
    lda #(TXT_ARROW_L + 32)
    jsr buf_ch
    lda #' '
    jsr buf_ch
    lda c_page
    inc a
    jsr buf_byte
    LDPTR0 str_rb_of
    jsr buf_str
    lda #NUM_EVENTS
    jsr buf_byte
    lda #' '
    jsr buf_ch
    lda #(TXT_ARROW_R + 32)
    jsr buf_ch
    jsr buf_term
    ldx #(24*32 + 1)            ; on a strip of its own, with the way out
    A16
    lda #$031E
    sta tmp1
    A8
    lda #($20 | (TP_ORANGE << 2))
    jsl txt_box
    lda #TXT_WIN
    sta txt_bg
    LDPTR0 c_buf
    ldx #(25*32 + 4)
    lda #($20 | (TP_CYAN << 2))
    jsl txt_print
    LDPTR0 str_rb_hint
    ldx #(25*32 + 22)
    lda #($20 | (TP_GREY << 2))
    jsl txt_print
    stz txt_bg
    rts

str_records:  .byte "THE CABIN WALL", 0
str_rb_hint:  .byte "A BACK", 0
str_rb_of:    .byte " OF ", 0

; ------------------------------------------------------------------
; pick_one: one event from the list. A = event under the cursor at first,
; X = title string (this bank) -> carry clear, A = event; carry set = B
pick_one:
    sta m_sel
    stx c_prompt
    jsr menu_setup
    A16
    lda c_prompt
    sta ptr0
    A8
    lda #^pick_one
    sta ptr0+2
    ldx #(1*32)
    jsl txt_plate
    ROPES 0, 4, 27, 6
    ldx #(6*32 + 3)
    A16
    lda #(((NUM_EVENTS*2 + 3) << 8) | 26)
    sta tmp1
    A8
    lda #($20 | (TP_ORANGE << 2))
    jsl txt_box
    lda #NUM_EVENTS
    sta m_count
    jsr pk_draw
    ldx #(24*32 + 3)
    A16
    lda #$031A
    sta tmp1
    A8
    lda #($20 | (TP_ORANGE << 2))
    jsl txt_box
    lda #TXT_WIN
    sta txt_bg
    PRINTC 25, TP_GREY, str_pk_hint
    stz txt_bg
    jsl fade_in
@loop:
    jsl wait_frame
    jsl menu_backdrop_tick
    jsr list_nav
    bcc @nm
    jsr pk_draw
@nm:
    A16
    lda pad_new
    bit #PAD_B
    bne @back
    bit #(PAD_A | PAD_START)
    bne @go
    A8
    bra @loop
@go:
    A8
    SFX SFX_SELECT
    jsl fade_out
    lda m_sel
    clc
    rtl
@back:
    A8
    SFX SFX_BACK
    jsl fade_out
    sec
    rtl

pk_draw:
    lda #TXT_WIN
    sta txt_bg
    LDPTR1 ev_names
    lda #8
    sta tmp7
    jsr draw_list
    stz txt_bg
    rts

str_pk_hint:  .byte "A PLAY    B BACK", 0

; ------------------------------------------------------------------
; text buffer (c_buf / c_len)
buf_reset:
    A16
    stz c_len
    A8
    rts

; A = character (keeps X Y)
buf_ch:
    phx
    ldx c_len
    cpx #(C_BUF_LEN - 1)
    bcs @full
    sta f:c_buf,x
    inx
    stx c_len
@full:
    plx
    rts

; append the string at ptr0
buf_str:
    ldy #$0000
@l:
    lda [ptr0],y
    beq @x
    jsr buf_ch
    iny
    bra @l
@x:
    rts

; A = player -> append their name
buf_name:
    jsl player_offset
    ldy #8
@l:
    lda players+PL_NAME,x
    beq @x
    jsr buf_ch
    inx
    dey
    bne @l
@x:
    rts

; tmp1 = points -> "9 PTS", "1 PT"
buf_pts:
    ldx tmp1
    phx
    jsr buf_num
    plx
    dex
    beq @one
    LDPTR0 str_pts
    jmp buf_str
@one:
    LDPTR0 str_pt
    jmp buf_str

; est_line (jsl): A = events ticked -> ptr0 = "ABOUT 45 MIN", "ABOUT 1 H 45": a turn is
; a minute and a quarter with its cards, to the nearest five (a big crowd ought to know)
.export est_line
est_line:
    sta WRMPYA
    lda num_players
    sta WRMPYB
    jsr buf_reset
    LDPTR0 str_about
    A16
    lda RDMPYL
    sta tmp1
    lsr a
    lsr a
    clc
    adc tmp1                    ; turns * 5 / 4
    cmp #10
    bcc @short
    adc #1                      ; (carry is set: + 2)
    ldx #$0000
@five:
    sec
    sbc #5
    bcc @got
    inx
    bra @five
@got:
    txa
    sta tmp2
    asl a
    asl a
    clc
    adc tmp2                    ; * 5
@short:
    cmp #$0000
    bne @some
    inc a
@some:
    ldx #$0000
@hour:
    cmp #60
    bcc @min
    sbc #60
    inx
    bra @hour
@min:
    sta tmp2                    ; minutes over
    stx tmp3                    ; hours
    A8
    jsr buf_str
    lda tmp3
    beq @m
    jsr buf_byte
    LDPTR0 str_hour
    jsr buf_str
    lda tmp2
    beq @done
    cmp #10
    bcs @mm
    lda #'0'
    jsr buf_ch
@mm:
    lda tmp2
    jsr buf_byte
    bra @done
@m:
    lda tmp2
    jsr buf_byte
    LDPTR0 str_min
    jsr buf_str
@done:
    jsr buf_term
    LDPTR0 c_buf
    rtl
str_about: .byte "ABOUT ", 0
str_hour:  .byte " H ", 0
str_min:   .byte " MIN", 0

; A = 0..255 -> append in decimal
buf_byte:
    A16
    and #$00FF
    sta tmp1
    A8
    ; fall through
; tmp1 = value -> append in decimal
buf_num:
    ldy #$0000
@d:
    A16
    lda tmp1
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
    lda RDMPYL                  ; remainder
    pha
    A16
    lda RDDIVL
    sta tmp1
    A8
    iny
    A16
    lda tmp1
    A8
    bne @d
@o:
    pla
    clc
    adc #'0'
    jsr buf_ch
    dey
    bne @o
    rts

; zero-terminate (not counted)
buf_term:
    ldx c_len
    lda #$00
    sta f:c_buf,x
    rts

; champ_names (jsl): ptr0 = the players sharing first place (c_champs of
; them, from final_sort): "KEV & DANA", "KEV, DANA & MO", or a dead heat
champ_names:
    jsr buf_reset
    lda c_champs
    cmp #$04
    bcc @list
    LDPTR0 str_dead_heat
    rtl
@list:
    stz tmp7
@n:
    lda tmp7
    TAXB
    lda c_order,x
    jsr buf_name
    inc tmp7
    lda tmp7
    cmp c_champs
    beq @end
    inc a
    cmp c_champs
    beq @amp
    LDPTR0 str_comma
    bra @sep
@amp:
    LDPTR0 str_amp
@sep:
    jsr buf_str
    bra @n
@end:
    jsr buf_term
    LDPTR0 c_buf
    rtl

; place_names (jsl): A = place (0 gold, 1 silver, 2 bronze, after final_sort)
; -> carry set and ptr0 = everybody on that step, "KEV & DANA" ("3 TIED FOR
; BRONZE" when the names won't fit a 26-letter sign); carry clear = nobody
place_names:
    sta c_mk
    stz c_n
    jsr buf_reset
    ldx #$0000
@l:
    txa
    cmp num_players
    bcs @done
    lda c_place,x
    cmp c_mk
    bne @n
    phx
    lda c_order,x
    jsl player_offset
    A16
    lda players+PL_POINTS,x
    A8
    beq @no
    lda c_n
    beq @first
    LDPTR0 str_amp
    jsr buf_str
@first:
    inc c_n
    plx
    phx
    stx c_ti
    lda c_order,x
    jsr buf_name
@no:
    plx
@n:
    inx
    bra @l
@done:
    lda c_n
    bne @some
    clc
    rtl
@some:
    jsr buf_term
    ldx c_len
    cpx #27
    bcc @ok
    jsr buf_reset
    lda c_n
    jsr buf_byte
    LDPTR0 str_tied_for
    jsr buf_str
    lda c_mk
    asl a
    TAXB
    A16
    lda f:gap_name,x
    sta ptr0
    A8
    lda #^gap_name
    sta ptr0+2
    jsr buf_str
    jsr buf_term
@ok:
    LDPTR0 c_buf
    sec
    rtl

; place_pts (jsl), right after place_names: ptr0 = "9 PTS", what they stand on
place_pts:
    jsr buf_reset
    ldx c_ti
    lda c_order,x
    jsl player_offset
    A16
    lda players+PL_POINTS,x
    sta tmp1
    A8
    jsr buf_pts
    jsr buf_term
    LDPTR0 c_buf
    rtl

; solo_haul (jsl): ptr0 = "GOLD 2  SILVER 1  BRONZE 0"
solo_haul:
    jsr buf_reset
    stz c_mk
@m:
    lda c_mk
    asl a
    TAXB
    A16
    lda f:gap_name,x
    sta ptr0
    A8
    lda #^gap_name
    sta ptr0+2
    jsr buf_str
    lda #' '
    jsr buf_ch
    ldx c_mk
    lda players+PL_GOLD,x
    jsr buf_byte
    inc c_mk
    lda c_mk
    cmp #$03
    beq @x
    lda #' '
    jsr buf_ch
    lda #' '
    jsr buf_ch
    bra @m
@x:
    jsr buf_term
    LDPTR0 c_buf
    rtl

; solo_star (jsl): carry set and ptr0 = "BEST: POLAR DIVE", the event of this
; competition with the most points; carry clear if none scored
solo_star:
    stz c_best
    stz c_best+1
    stz c_k
@e:
    lda c_k
    TAXB
    lda event_on,x
    beq @n
    txa
    asl a
    TAXB
    A16
    lda players+PL_SCORES,x
    cmp c_best
    beq @w
    bcc @w
    sta c_best
    A8
    lda c_k
    sta c_who
@w:
    A8
@n:
    inc c_k
    lda c_k
    cmp #NUM_EVENTS
    bne @e
    ldx c_best
    bne @some
    clc
    rtl
@some:
    jsr buf_reset
    LDPTR0 str_star
    jsr buf_str
    lda c_who
    asl a
    TAXB
    A16
    lda f:ev_names,x
    sta ptr0
    A8
    lda #^ev_names
    sta ptr0+2
    jsr buf_str
    jsr buf_term
    LDPTR0 c_buf
    sec
    rtl

str_pts:  .byte " PTS", 0
str_pt:   .byte " PT", 0
str_star: .byte "BEST: ", 0
.export place_names, place_pts, solo_haul, solo_star

; podium_line (jsl): A = place (1 silver, 2 bronze, after final_sort) ->
; carry set and ptr0 = the podium's line for it: "2 KEV  EATON'S" (one
; athlete: name and sponsor), "3 KEV & JEN" (two), "3 TIED FOR BRONZE"
; (more); carry clear = nobody stands on that step (a tie above took it,
; or no medal). Only medal winners stand on the podium (pod_layout).
podium_line:
    sta c_mk                    ; the place
    stz c_n                     ; athletes on it
    ldx #$0000
@cnt:
    txa
    cmp num_players
    bcs @counted
    lda c_place,x
    cmp c_mk
    bne @cn
    phx
    lda c_order,x
    jsl player_offset
    A16
    lda players+PL_POINTS,x
    sta tmp0
    A8
    plx
    A16
    lda tmp0
    A8
    beq @cn
    lda c_n
    bne @two
    stx c_ti                    ; the first one
@two:
    inc c_n
@cn:
    inx
    bra @cnt
@counted:
    lda c_n
    bne @some
    clc
    rtl
@some:
    jsr buf_reset
    cmp #$03
    bcs @tied
    lda c_mk
    inc a
    clc
    adc #'0'
    jsr buf_ch
    lda #' '
    jsr buf_ch
    ldx c_ti
    lda c_order,x
    jsr buf_name
    lda c_n
    cmp #$02
    beq @pair
    ; one athlete: "2 KEV  EATON'S"
    lda #' '
    jsr buf_ch
    jsr buf_ch
    ldx c_ti
    lda c_order,x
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
    jsr buf_str
    bra @end
@pair:
    LDPTR0 str_amp
    jsr buf_str
    ldx c_ti
@nx:
    inx
    lda c_place,x
    cmp c_mk
    bne @nx
    lda c_order,x
    jsr buf_name
    bra @end
@tied:
    ; "3 TIED FOR BRONZE"
    lda c_n
    jsr buf_byte
    LDPTR0 str_tied_for
    jsr buf_str
    LDPTR0 str_m_silver
    lda c_mk
    cmp #$01
    beq @m
    LDPTR0 str_m_bronze
@m:
    jsr buf_str
@end:
    jsr buf_term
    LDPTR0 c_buf
    sec
    rtl

str_tied_for:  .byte " TIED FOR ", 0
str_dead_heat: .byte "A DEAD HEAT AT THE TOP!", 0
str_comma:     .byte ", ", 0
str_amp:       .byte " & ", 0

; ------------------------------------------------------------------
; card_wait (jsl from the screen, so pt still sees which screen it is):
; ignore A for c_lock frames, and until every button has been let go
; for c_relq frames in a row (a mash from the last turn can't carry
; over; REL_NEXT when the card hands over to another player, so even a
; steady rhythm of taps has to stop), then show the prompt and wait for a
; fresh press of A or START.
; The d-pad doesn't count: a thumb resting on it is not a mash. If buttons
; are still down when the timed lockout ends, the prompt row says so
; (LET GO OF THE BUTTONS) instead of the card looking hung; mashing never
; extends the timed part, only the short quiet spell, and once LET GO has
; been up for four quiet spells' worth of frames the next fresh A counts
; (ESC_SLOW frames on a hand-over, the final table, and the card after one
; that was tapped through (c_chain), so one long mash can't run through a
; card, the standings and the medal table in a blink). Nobody is ever locked
; out for good: somebody who taps three times a second gets there too. c_pre (if not 0) shows in grey on the prompt row while locked.
; c_opts 1/2 offer three choices instead, 3 a NO / YES; the d-pad or SELECT
; moves the cursor (from c_def) at once, only A waits for the lockout.
; c_bok: B, once armed, leaves with A = $FF.
; Runs the c_hook extras every frame. -> A = choice
REL_FRAMES = 20
REL_ALONE  = 3                  ; Practice, one player
ESC_SLOW   = 130                ; frames of LET GO before a tapper gets through a hand-over
QUIET_MASK = PAD_A | PAD_B | PAD_X | PAD_Y | PAD_START | PAD_SELECT | PAD_L | PAD_R
card_wait:
    lda c_def
    sta c_sel
    stz c_tick
    stz c_hint
    stz c_viaesc
    stz c_seen
    lda c_relq
    sta c_relc
    jsr alone
    bcs @esc                    ; (a player hammering RETRY is in nobody's way)
    lda c_chain
    beq @esc
    stz c_esc                   ; the last card was tapped through
@esc:
    lda c_opts
    bne @menu
    A16
    lda c_pre
    A8
    beq @lock
    jsr card_pre
    bra @lock
@menu:
    jsr card_prompt             ; a menu shows at once
@lock:
    jsl wait_frame
    jsl face_tick
    jsr card_hook
    jsr card_nav
    A16
    lda pad
    and #QUIET_MASK
    A8
    beq @quiet
    lda c_relq                  ; something held: the quiet spell starts again
    sta c_relc
    sta c_seen
    bra @locked
@quiet:
    lda c_relc
    beq @locked
    dec c_relc
@locked:
    lda c_lock
    beq @free
    dec c_lock
    bra @lock
@free:
    lda c_relc
    beq @armed
    lda c_seen                  ; nothing pressed on this card: the rest of the
    beq @lock                   ; quiet spell is just more lockout
    lda c_hint                  ; still mashing: tell them what we're waiting for
    bne @mash
    A16
    lda pad                     ; (let go again already: say nothing)
    and #QUIET_MASK
    A8
    beq @lock
    inc c_hint
    lda demo_on                 ; (not in the attract demo: nobody's there;
    bne @lock                   ; the timing stays the same, so it replays true)
    jsr card_hint
    bra @lock
@mash:
    lda c_hint                  ; (stops counting at 255)
    inc a
    beq @lock
    sta c_hint
    lda c_esc                   ; LET GO has been up for a good while and
    beq @slow                   ; they're still tapping: that's a player trying
    lda c_relq                  ; to move on, not a carried-over mash, so the
    asl a                       ; next fresh A goes through
    asl a
    bra @long
@slow:
    lda #ESC_SLOW               ; a hand-over: a good long while, but never for ever
@long:
    cmp c_hint
    bcs @lock
    inc c_viaesc
@armed:
    lda c_viaesc
    sta c_chain                 ; the next card wants a real let-go
    stz c_hint
    jsr card_prompt
@w:
    jsl wait_frame
    jsr card_hook
    lda c_blink
    beq @nb
    jsr card_prompt
@nb:
    jsr card_nav
    A16
    lda pad_new
    bit #PAD_B
    beq @nob
    A8
    lda c_bok
    beq @w
    SFX SFX_BACK
    lda #$FF
    rtl
@nob:
    .a16
    and #(PAD_A | PAD_START)
    A8
    beq @w
    SFX SFX_SELECT
    lda c_sel
    rtl

; a menu's cursor: LEFT / UP back, RIGHT / DOWN / SELECT on, wrapping
; (the row is redrawn unless LET GO OF THE BUTTONS is up)
card_nav:
    lda c_opts
    beq @x
    TAXB
    lda f:opt_cnt-1,x
    sta c_n
    A16
    lda pad_new
    and #(PAD_LEFT | PAD_UP)
    A8
    beq @fwd
    lda c_sel
    bne @p1
    lda c_n
@p1:
    dec a
    sta c_sel
    bra @moved
@fwd:
    A16
    lda pad_new
    and #(PAD_RIGHT | PAD_DOWN | PAD_SELECT)
    A8
    beq @x
    lda c_sel
    inc a
    cmp c_n
    bcc @f1
    lda #$00
@f1:
    sta c_sel
@moved:
    SFX SFX_BLIP
    lda c_hint
    bne @x
    jsr card_prompt
@x:
    rts

; fade a menu card in with its cursor already live (card_setup and c_opts
; first): a d-pad press during the fade isn't lost
card_fade_in:
    lda c_def
    sta c_sel
    stz c_hint
    jsr card_prompt
    lda #$00
@l:
    sta inidisp_sh
    pha
    jsl wait_frame
    jsr card_nav
    pla
    inc a
    cmp #$10
    bne @l
    lda c_sel
    sta c_def
    rts

card_hook:
    lda c_tune                  ; the jingle is over: the event's tune, quietly
    beq @h0
    lda music_on
    bne @h0
    dec c_tune
    bne @h0
    jsr tune_now
@h0:
    lda c_hook
    and #$08
    beq @h1
    jsr rec_flash
@h1:
    lda c_hook
    and #$01
    beq @h2
    jsl menu_backdrop_tick
@h2:
    lda c_hook
    and #$02
    beq @h4
    jsr table_cast
@h4:
    lda c_hook
    and #$10
    beq @h5
    jsr cast_draw
@h5:
    lda c_hook
    and #$04
    beq @x
    lda c_tick
    beq @step
    dec c_tick
@x:
    rts
@step:
    lda #8
    sta c_tick
    A16
    inc c_tpos
    lda c_tpos
    cmp c_len
    bcc @ok
    stz c_tpos
@ok:
    A8
    jmp ticker_draw

; new record: the banner (row c_rr1) flashes pink / yellow, WE THE NORTH
; (row c_rr2, the name row: only its own cells) red / white
rec_flash:
    lda frame
    and #$07
    bne @x
    lda frame
    and #$08
    beq @y
    lda #($20 | (TP_WHITE << 2))
    sta tmp6
    lda #($20 | (TP_PINK << 2))
    sta tmp6+1
    bra @s
@y:
    lda #($20 | (TP_RED << 2))
    sta tmp6
    lda #($20 | (TP_YELLOW << 2))
    sta tmp6+1
@s:
    lda c_rr2
    beq @b
    ldx #NORTH_COL
    ldy #10                     ; LEGENDARY!
    jsr @row
@b:
    lda tmp6+1
    sta tmp6
    lda c_rr1
    beq @x
    ldx #3
    ldy #26
    jsr @row
    lda #$01
    sta txt_dirty
@x:
    rts
; row A, X cells from column X, in attr tmp6
@row:
    stx tmp5
    A16
    and #$00FF
    asl a
    asl a
    asl a
    asl a
    asl a
    clc
    adc tmp5
    asl a
    tax
    A8
    lda tmp6
@l:
    sta txt_map+1,x
    inx
    inx
    dey
    bne @l
    rts

; the prompt row while buttons are still held after the lockout
card_hint:
    LDPTR0 str_let_go
    lda #($20 | (TP_ORANGE << 2))
    bra row_line

; the prompt row during the lockout: c_pre in grey
card_pre:
    A16
    lda c_pre
    sta ptr0
    A8
    lda c_pre+2
    sta ptr0+2
    lda #($20 | (TP_GREY << 2))
    ; fall through
; the prompt row blanked, then the string at ptr0 centred on it in attr A
row_line:
    sta c_rattr
    lda txt_bg
    pha
    lda c_bg
    sta txt_bg
    sta tmp2
    lda c_row
    A16
    and #$00FF
    asl a
    asl a
    asl a
    asl a
    asl a
    sta tmp5
    clc
    adc #2
    tax
    lda #$011C                  ; 28 x 1
    sta tmp1
    A8
    lda #$20
    jsl txt_fill
    ldx tmp5
    lda c_rattr
    jsl txt_print_centre
    pla
    sta txt_bg
    rts

str_let_go: .byte "LET GO OF THE BUTTONS", 0

; the prompt row: blank it, then the prompt or the choices
card_prompt:
    lda txt_bg
    pha
    lda c_bg
    sta txt_bg
    lda c_row
    A16
    and #$00FF
    asl a
    asl a
    asl a
    asl a
    asl a
    sta tmp5
    clc
    adc #2
    tax
    lda #$011C                  ; 28 x 1
    sta tmp1
    A8
    lda c_bg
    sta tmp2
    lda #$20
    jsl txt_fill
    lda c_opts
    bne @choice
    A16
    lda c_prompt
    sta ptr0
    A8
    lda #^card_prompt
    sta ptr0+2
    ldx tmp5
    lda c_blink
    beq @grey
    ; it pulses green / white rather than blinking off: the line is always
    ; there to read
    lda frame
    and #$10
    beq @pw
    lda #($20 | (TP_GREEN << 2))
    bra @pr
@pw:
    lda #($20 | (TP_WHITE << 2))
    bra @pr
@grey:
    lda #($20 | (TP_GREY << 2))
@pr:
    jsl txt_print_centre
    jmp @x
@choice:
    stz tmp6                    ; option 0, 1, 2
@opt:
    ; table entry: (c_opts-1)*3 + k
    lda c_opts
    dec a
    sta tmp7
    asl a
    clc
    adc tmp7
    clc
    adc tmp6
    TAXB
    lda f:opt_col,x
    sta tmp7
    txa
    asl a
    TAXB
    A16
    lda f:opt_str,x
    sta ptr0
    A8
    lda #^opt_str
    sta ptr0+2
    lda tmp7
    A16
    and #$00FF
    clc
    adc tmp5
    tax
    A8
    lda tmp6
    cmp c_sel
    bne @off
    ; selected: arrow, yellow
    phx
    dex
    dex
    lda #TXT_ARROW_R
    clc
    adc c_bg
    sta tmp2
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_char
    plx
    lda #($20 | (TP_YELLOW << 2))
    bra @print
@off:
    lda #($20 | (TP_GREY << 2))
@print:
    jsl txt_print
    inc tmp6
    lda c_opts
    TAXB
    lda tmp6
    cmp f:opt_cnt-1,x
    bne @opt
@x:
    pla
    sta txt_bg
    rts

; c_opts 1: practice results, 2: final standings, 3: NO / YES (arrow sits 2
; cells left; TITLE ends by column 27, clear of the champion hopping at the
; right)
; 4: between events
opt_cnt: .byte 3, 3, 2, 2
opt_col: .byte 4, 12, 26, 4, 13, 23, 11, 18, 0, 5, 19, 0
opt_str: .addr str_retry, str_other, str_menu, str_rematch, str_onemore, str_newgame, str_no, str_yes, str_no
         .addr str_nextev, str_bonfire, str_no
str_nextev:  .byte "NEXT EVENT", 0
str_bonfire: .byte "BONFIRE", 0
str_retry:   .byte "RETRY", 0
str_other:   .byte "OTHER EVENT", 0
str_menu:    .byte "MENU", 0
str_rematch: .byte "REMATCH", 0
str_onemore: .byte "1 EVENT", 0
str_newgame: .byte "TITLE", 0
str_no:      .byte "NO", 0
str_yes:     .byte "YES", 0

; a table of up to four players: they stand under it in its order, in their own
; colours, on whatever's at c_casty; c_castm = 0 for the medals of their final
; places. Whoever is first hops.
table_cast:
    jsl oam_clear
    jsr draw_markers
    lda num_players
    cmp #5
    bcc @some
    rts
@some:
    stz c_ho
    lda c_castm                 ; (not on the medal table)
    bne @nohero
    lda c_h
    beq @nohero
    jsr hero_step
@nohero:
    stz c_mk
@m:
    lda c_castm
    bne @nh
    lda c_h
    beq @nh
    lda c_mk
    cmp c_hi
    jeq @skip
@nh:
    lda c_mk
    asl a
    ora #$30
    sta tmp5
    stz tmp5+1
    lda c_castm
    bne @line
    lda c_h
    beq @line
    lda num_players
    dec a
    TAYB
    jsr hero_other
    bra @placed
@line:
    lda num_players             ; 48 px apart, about the middle
    sec
    sbc c_mk
    sbc c_mk
    dec a
    sta tmp1                    ; (n - 1) - 2i, times 24
    asl a
    clc
    adc tmp1
    asl a
    asl a
    asl a
    eor #$FF
    sec
    adc #128
    sta spr_x
    stz spr_x+1
@placed:
    lda c_casty
    sta spr_y
    stz spr_y+1
    ldx #$00FF
    ldy c_mk
    lda c_champs
    beq @plain
    lda c_place,y
    bne @still
    lda frame                   ; up on the first half of a slow wave
    asl a
    asl a
    phx
    jsl sin8
    plx
    cmp #$80
    bcs @still
    lsr a
    lsr a
    lsr a
    lsr a
    eor #$FF
    sec
    adc spr_y
    sta spr_y
@still:
    lda c_castm
    bne @plain
    ldy c_mk
    lda c_order,y
    jsr has_medal
    ldx #$00FF
    bcc @plain
    lda c_place,y
    cmp #3
    bcs @plain
    A16
    and #$00FF
    tax
    A8
@plain:
    ldy c_mk
    lda c_order,y
    jsl cast_put
@skip:
    inc c_mk
    lda c_mk
    cmp num_players
    jne @m
    rts

; A = player: carry set if they have a point to their name (keeps Y)
has_medal:
    phy
    jsl player_offset
    ply
    A16
    lda players+PL_POINTS,x
    cmp #$0001
    A8
    rts

; ticker: 28 characters of c_buf from c_tpos, LED orange, row 23
TICK_ROW = 23
ticker_draw:
    A16
    lda c_tpos
    sta c_ti
    A8
    ldy #((TICK_ROW*32 + 2)*2)
    lda #28
    sta c_tn
@l:
    ldx c_ti
    lda f:c_buf,x
    sec
    sbc #$20
    clc
    adc #TXT_WIN
    sta txt_map,y
    lda #($20 | (TP_ORANGE << 2))
    sta txt_map+1,y
    iny
    iny
    A16
    inx
    txa
    cmp c_len
    bcc @k
    lda #$0000
@k:
    sta c_ti
    A8
    dec c_tn
    bne @l
    lda #$01
    sta txt_dirty
    rts

; ------------------------------------------------------------------
; per-event text (src/card_*.inc)
ev_fails:       .addr badm_fail1, arch_fail1, fire_fail1, kite_fail1, penny_fail1, dive_fail1, sun_fail1
ev_fails2:      .addr badm_fail4, arch_fail4, fire_fail4, kite_fail4, penny_fail4, dive_fail4, sun_fail4
card_finish:    .addr badm_finish, arch_finish, fire_finish, kite_finish, penny_finish, dive_finish, sun_finish
card_part_stat: .byte badm_PARTSTAT, arch_PARTSTAT, fire_PARTSTAT, kite_PARTSTAT, penny_PARTSTAT, dive_PARTSTAT, sun_PARTSTAT
card_part_need: .byte badm_PARTNEED, arch_PARTNEED, fire_PARTNEED, kite_PARTNEED, penny_PARTNEED, dive_PARTNEED, sun_PARTNEED
card_part:      .addr badm_part, arch_part, fire_part, kite_part, penny_part, dive_part, sun_part
card_break_labels:
    .addr badm_base, badm_bonus, badm_pen
    .addr arch_base, arch_bonus, arch_pen
    .addr fire_base, fire_bonus, fire_pen
    .addr kite_base, kite_bonus, kite_pen
    .addr penny_base, penny_bonus, penny_pen
    .addr dive_base, dive_bonus, dive_pen
    .addr sun_base, sun_bonus, sun_pen
card_fail_note:
    .addr badm_note1, badm_note2, badm_note3, badm_note4
    .addr arch_note1, arch_note2, arch_note3, arch_note4
    .addr fire_note1, fire_note2, fire_note3, fire_note4
    .addr kite_note1, kite_note2, kite_note3, kite_note4
    .addr penny_note1, penny_note2, penny_note3, penny_note4
    .addr dive_note1, dive_note2, dive_note3, dive_note4
    .addr sun_note1, sun_note2, sun_note3, sun_note4
card_still:     .byte badm_STILL, arch_STILL, fire_STILL, kite_STILL, penny_STILL, dive_STILL, sun_STILL
card_still_ln:  .addr badm_still, arch_still, fire_still, kite_still, penny_still, dive_still, sun_still
card_rate:
    .addr badm_rb, badm_rn, badm_rp
    .addr arch_rb, arch_rn, arch_rp
    .addr fire_rb, fire_rn, fire_rp
    .addr kite_rb, kite_rn, kite_rp
    .addr penny_rb, penny_rn, penny_rp
    .addr dive_rb, dive_rn, dive_rp
    .addr sun_rb, sun_rn, sun_rp
card_rate_fail:
    .addr badm_fb, badm_fn, badm_fp
    .addr arch_fb, arch_fn, arch_fp
    .addr fire_fb, fire_fn, fire_fp
    .addr kite_fb, kite_fn, kite_fp
    .addr penny_fb, penny_fn, penny_fp
    .addr dive_fb, dive_fn, dive_fp
    .addr sun_fb, sun_fn, sun_fp
card_stat_labels:
    .addr badm_stat0, badm_stat1, badm_stat2, badm_stat3
    .addr arch_stat0, arch_stat1, arch_stat2, arch_stat3
    .addr fire_stat0, fire_stat1, fire_stat2, fire_stat3
    .addr kite_stat0, kite_stat1, kite_stat2, kite_stat3
    .addr penny_stat0, penny_stat1, penny_stat2, penny_stat3
    .addr dive_stat0, dive_stat1, dive_stat2, dive_stat3
    .addr sun_stat0, sun_stat1, sun_stat2, sun_stat3

; ------------------------------------------------------------------
; event_countdown: a big 3, 2, 1, GO! in the middle of the frozen scene, then
; START may pause until the score card. The glyphs (tools/art_ceremony.py) go
; into spare BG3 font tiles 100-127, each in three sizes: it lands big, gives,
; settles. A glyph's first tiles and its map go up in the same vblank, so no
; frame ever shows the one with the other. The event is live from GO!: the word
; stays up GO_HOLD frames by itself (wait_frame counts go_t down, cd_tick).
CD_TILE = 100
CD_ROW  = 10
CD_SIZE = 5*5*16                ; a number's tiles, one size
GO_SIZE = 7*4*16
GO_HOLD = 34

event_countdown:
    stz txt_bg
    jsr hud_gap
    ldx #$0000
@n:
    stx c_cd
    stz c_cf
    jsr cd_clear
    jsr cd_draw
@size:
    A16
    lda c_cd                    ; its tiles: (c_cd * 3 + c_cf) * CD_SIZE
    asl a
    adc c_cd
    sta tmp0
    lda c_cf
    and #$00FF
    clc
    adc tmp0
    asl a
    tax
    lda f:cd_off,x
    clc
    adc #.loword(cd_big)
    sta ptr0
    ldy #CD_SIZE
    lda c_cd
    cmp #$0003
    bne @len
    ldy #GO_SIZE
@len:
    sty tmp0
    A8
    lda #^cd_big
    sta ptr0+2
    ldx #(VRAM_TXTTILES + CD_TILE*8)
    lda #$80
    jsl dma_queue
    lda c_cf
    bne @hold
    ldx c_cd
    cpx #3
    beq @gosnd
    SFX SFX_READY
    bra @hold
@gosnd:
    SFX SFX_GO
@hold:
    lda c_cf
    TAXB
    lda f:cd_hold,x
    TAXB
    ldy c_cd
    cpy #3
    bne @wait
    ldx #$0002                  ; GO!: quick, the players are waiting
@wait:
    lda c_fast
    bne @imp
    jsl wait_frames
    bra @next
@imp:                           ; (they know how to count by now)
    phx
    jsl wait_frame
    plx
    A16
    lda pad_new
    and #PAD_A
    A8
    beq @not
    ldy c_cd
    cpy #3
    bcs @not
    ldy #$0002                  ; straight on to GO!
    sty c_cd
    tya
    sta c_cf
    bra @next
@not:
    dex
    bne @imp
@next:
    inc c_cf
    lda c_cf
    cmp #$03
    jne @size
    ldx c_cd
    inx
    cpx #4
    jne @n
    lda #GO_HOLD
    sta go_t
    lda #$01
    sta pause_ok
    rtl

; wait_frame calls this while GO! is up: at the end its letters go, and nothing
; else (whatever the event has printed there meanwhile stays)
.export cd_tick
cd_tick:
    .a8
    .i16
    dec go_t
    bne @x
    phx
    ldx #(CD_ROW*64)
@l:
    lda txt_map,x
    cmp #CD_TILE
    bcc @n
    cmp #128
    bcs @n
    stz txt_map,x
    lda #$20
    sta txt_map+1,x
@n:
    inx
    inx
    cpx #((CD_ROW+4)*64)
    bne @l
    lda #$01
    sta txt_dirty
    plx
@x:
    rtl

; blank the countdown area (rows CD_ROW..+4, columns 12..18)
cd_clear:
    ldx #(CD_ROW*32 + 12)
    A16
    lda #$0507
    sta tmp1
    A8
    stz tmp2
    lda #$20
    jsl txt_fill
    rts

; glyph c_cd into the text map, one colour a row (cd_grad)
cd_draw:
    lda c_cd
    TAXB
    lda f:cd_w,x
    sta c_cw
    lda f:cd_h,x
    sta c_ch
    lda f:cd_col,x
    sta c_ccol
    lda #CD_TILE
    sta c_ct
    stz c_cr
@row:
    lda c_cd                    ; the numbers' colours, or GO!'s
    cmp #$03
    lda #$00
    bcc @g
    lda #$05
@g:
    clc
    adc c_cr
    TAXB
    lda f:cd_grad,x
    asl a
    asl a
    ora #$20
    sta c_cattr
    lda c_cr
    clc
    adc #CD_ROW
    A16
    and #$00FF
    asl a
    asl a
    asl a
    asl a
    asl a
    sta tmp1
    lda c_ccol
    and #$00FF
    clc
    adc tmp1
    asl a
    tax
    A8
    lda c_cw
    sta c_ck
@col:
    lda c_ct
    sta txt_map,x
    lda c_cattr
    sta txt_map+1,x
    inc c_ct
    inx
    inx
    dec c_ck
    bne @col
    inc c_cr
    lda c_cr
    cmp c_ch
    bne @row
    lda #$01
    sta txt_dirty
    rts

cd_off:  .repeat 9, I
         .word I * CD_SIZE
         .endrepeat
         .word 9*CD_SIZE, 9*CD_SIZE + GO_SIZE, 9*CD_SIZE + 2*GO_SIZE
cd_hold: .byte 3, 3, 34         ; frames each size is up
cd_w:    .byte 5, 5, 5, 7
cd_h:    .byte 5, 5, 5, 4
cd_col:  .byte 14, 14, 14, 12
cd_grad: .byte TP_YELLOW, TP_YELLOW, TP_ORANGE, TP_ORANGE, TP_RED
         .byte TP_YELLOW, TP_GREEN, TP_GREEN, TP_CYAN
cd_big:  .incbin "cd_big.bin"

; event_popup: ptr0 = message, A = text palette -> centred on row 9
event_popup:
    asl a
    asl a
    ora #$20
    pha
    jsl event_popup_clear
    pla
    ldx #(9*32)
    jsl txt_print_centre
    rtl

; event_popup_clear: blank row 9 (keeps ptr0)
event_popup_clear:
    ldx #(9*32)
    A16
    lda #$0120
    sta tmp1
    A8
    stz tmp2
    lda #$20
    jsl txt_fill
    rtl
