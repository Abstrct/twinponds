; Game director: title -> menu -> sign-up -> events -> ceremony.
; Also shared helpers for screens and events (all jsl/rtl, A8 XY16).
.p816
.smart -
.include "globals.inc"
.include "screens.inc"

.define RGB(r,g,b) ((((b)>>3)<<10)|(((g)>>3)<<5)|((r)>>3))



.export rank_place, g_choice, par_calc, par_g, par_s, par_b
.import records_board, pick_one, demo_start
.import p_try                   ; cards.s: goes at the same event in Practice
.import d_trick                 ; boot.s: WATCH THAT MOVE! frames
.export demo_abort, practice_back

.segment "BSS"
rank_order: .res MAX_PLAYERS
rank_medal: .res MAX_PLAYERS     ; 0 gold 1 silver 2 bronze 3+ none
rank_place: .res MAX_PLAYERS     ; 0-based place, shared by equal scores
g_choice:   .res 1               ; practice results: 0 retry, 1 other event, 2 menu
par_g:      .res 2               ; solo medal lines for event_idx (par_calc)
par_s:      .res 2
par_b:      .res 2
g_sp:       .res 2               ; run_event: the stack to unwind to (practice_back)
g_plate:    .res 1               ; Practice: the event whose title picture was up last ($FF none)
g_back:     .res 1               ; 1 = B on a Practice intro card: back to the event list

.segment "SCREENS"
.a8
.i16

game_main:
    phk
    plb
    jsl records_load
@title:
    jsl title_screen            ; A = $FF: the attract cycle wants a demo
    cmp #$FF
    beq @demo
    lda demo_force              ; harness hook: 1 play a demo, 2 record one
    beq @menu
@demo:
    jsl demo_play
    bra @title
@menu:
    jsl main_menu               ; A = 0 all, 1 some, 2 practice, 3 records, 4 album
    cmp #4
    bne @nalbum
    lda #$00                    ; just looking
    jsl photo_album
    bra @menu
@nalbum:
    cmp #3
    bne @play
    jsl records_board
    bra @menu
@play:
    sta game_mode
    stz p_try
    lda #$FF
    sta g_plate
    jsl register_players        ; carry set = backed out
    bcs @menu
    lda game_mode
    cmp #GM_ALL
    bne @choose
    ldx #$0000
    lda #$01
@all:
    sta event_on,x
    inx
    cpx #NUM_EVENTS
    bne @all
    bra @map
@choose:
    jsl pick_events             ; carry set = backed out
    bcs @menu
    lda game_mode
    cmp #GM_PRACTICE
    beq @go
@map:
    lda #NUM_EVENTS             ; where everything is: the A-frame, a pond either side of it
    jsl event_plate
@go:
    A16                         ; tonight's wind, gusts and pranks
    lda frame
    eor rng
    ora #$0001
    sta night
    A8
    jsl clear_scores
    stz event_idx
    stz g_skip
    stz g_short
@ev_loop:
    lda event_idx
    TAXB
    lda event_on,x
    beq @next_ev
    jsr run_event
    lda g_back
    beq @next_ev
    ; B on the intro card (Practice): the event list, on this event
    stz pause_ok
    stz ev_giveup
    jsl music_stop
    jsl fade_out
    jsl hdma_off
    lda event_idx
    bra @oe
@next_ev:
    lda g_short
    jne @ceremony
    inc event_idx
    lda event_idx
    cmp #NUM_EVENTS
    bne @ev_loop
    lda game_mode
    cmp #GM_PRACTICE
    bne @ceremony
    lda g_choice                ; practice results: 0 retry, 1 other event, 2 menu
    bne @nretry
    jsl clear_scores
    lda num_players             ; one more go: straight to the count, no card
    cmp #$01
    bne @again
    sta g_skip
@again:
    stz event_idx
    bra @ev_loop
@nretry:
    stz p_try
    cmp #$01
    jne @menu
    ; same crew, another event (cursor starts on the next one)
    jsr played_event
    inc a
    cmp #NUM_EVENTS
    bcc @oe
    lda #$00
@oe:
    ldx #.loword(str_other_ev)
    jsl pick_one
    jcs @menu
    jsr only_event
    jmp @go
@ceremony:
    jsl ceremony                ; A = 0 rematch, 1 one more event, 2 new game
                                ; (the photo album plays between podium and table)
@chose:
    cmp #$00
    jeq @go
    cmp #$01
    jne @title
    ; one more event with the same crew: a one-event competition
    jsr played_event
    ldx #.loword(str_one_more)
    jsl pick_one
    bcc @one
    lda #$01                    ; changed their mind: back to the final table,
    jsl final_table             ; the cursor where they left it
    bra @chose
@one:
    jsr only_event
    lda #GM_SOME
    sta game_mode
    jmp @go

str_other_ev: .byte "PICK AN EVENT", 0
str_one_more: .byte "ONE MORE EVENT!", 0

; A = the first event in this competition
played_event:
    ldx #$0000
@f:
    lda event_on,x
    bne @x
    inx
    cpx #NUM_EVENTS
    bne @f
    ldx #$0000
@x:
    txa
    rts

; A = event -> event_on holds just that one
only_event:
    ldx #$0000
@c:
    stz event_on,x
    inx
    cpx #NUM_EVENTS
    bne @c
    TAXB
    lda #$01
    sta event_on,x
    rts

; every player takes a turn at event_idx, then medals + standings
; (g_back = 1: the first player backed out of a Practice intro card)
run_event:
    jsl turn_order
    jsr last_call
    stz turn_i
    lda turn_ord
    sta cur_player
    stz g_back
    ; its title picture; in Practice not again for every retry
    lda game_mode
    cmp #GM_PRACTICE
    bne @plate
    lda event_idx
    cmp g_plate
    beq turn_go
@plate:
    lda event_idx
    sta g_plate
    jsl event_plate
turn_go:
    jsr turn_reset
    tsx
    stx g_sp
    jsl call_event
turn_done:
    jsr store_score
    inc turn_i
    lda turn_i
    cmp num_players
    beq @all
    TAXB
    lda turn_ord,x
    sta cur_player
    bra turn_go
@all:
    jsl award_medals
    jsl event_standings
    rts

; turn_order (jsl): who goes when on the next event -> turn_ord. The first time it's
; the order they signed up in; after that last place opens and the leader goes last,
; with everybody's score to chase (points, then total score; level: as they signed up)
turn_order:
    .a8
    .i16
    ldx #$0000
@id:
    txa
    sta turn_ord,x
    inx
    cpx #MAX_PLAYERS
    bne @id
    lda game_mode
    cmp #GM_PRACTICE
    beq @x
    stz tmp6                    ; i
@i:
    inc tmp6
    lda tmp6
    cmp num_players
    bcs @x
    TAXB
    lda turn_ord,x
    sta tmp7                    ; the one being placed
    jsl player_offset
    A16
    lda players+PL_POINTS,x
    sta tmp4
    lda players+PL_TOTAL,x
    sta tmp5
    A8
    lda tmp6
    TAXB
@j:
    phx
    lda turn_ord-1,x            ; does the one before belong after?
    jsl player_offset
    A16
    lda players+PL_POINTS,x
    cmp tmp4
    bne @d
    lda players+PL_TOTAL,x
    cmp tmp5
@d:
    A8
    beq @keep                   ; (plx would lose the answer)
    bcc @keep
    plx
    lda turn_ord-1,x
    sta turn_ord,x
    dex
    bne @j
    bra @in
@keep:
    plx
@in:
    lda tmp7
    sta turn_ord,x
    bra @i
@x:
    rtl

; ev_last = 1 when event_idx closes a match of three events or more
last_call:
    stz ev_last
    lda num_players
    cmp #$02
    bcc @x
    lda game_mode
    cmp #GM_PRACTICE
    beq @x
    ldx #$0000
    stz tmp0
@l:
    lda event_on,x
    beq @n
    txa
    cmp event_idx
    beq @c
    bcs @x                      ; one still to come
@c:
    inc tmp0
@n:
    inx
    cpx #NUM_EVENTS
    bne @l
    lda tmp0
    cmp #$03
    bcc @x
    inc ev_last
@x:
    rts

; practice_retry (jml from boot.s pause_game, TRY AGAIN): the event is dropped
; wherever it was, as a demo is, and the same player goes again from the count.
.export practice_retry
practice_retry:
    rep #$10
    sep #$20
    .a8
    .i16
    phk
    plb
    ldx g_sp
    txs
    stz pause_ok
    stz go_t
    jsl music_stop
    jsl fade_out
    jsl hdma_off
    lda #$01
    sta g_skip
    jsr turn_reset
    jsl call_event
    jmp turn_done

; a clean slate for the turn: no give-up, no score, no stats, no arithmetic
; (nothing carries over from the last player or the last event). An event
; that never fills ev_break gets a card with SCORE alone under its stats.
turn_reset:
    stz ev_giveup
    stz ev_guest
    stz go_t
    stz ev_fail
    A16
    stz ev_score
    stz ev_stat
    stz ev_stat+2
    stz ev_stat+4
    stz ev_stat+6
    stz ev_break
    stz ev_break+2
    stz ev_break+4
    ldx #$0000
@sty:
    stz ev_style,x              ; no style sources (cards.s ITEMISED STYLE)
    inx
    inx
    cpx #10
    bne @sty
    A8
    rts

; call_event: jump into the event_idx entry point (it returns to our caller)
call_event:
    lda event_idx
    A16
    and #$00FF
    asl a
    asl a
    tax
    lda f:ev_entry,x
    sta ptr2
    lda f:ev_entry+1,x
    sta ptr2+1
    A8
    jml [ptr2]

; ------------------------------------------------------------------
; demo_play: the attract demo. The next event in rotation in Practice with
; one default player, driven by a recorded joypad stream: while demo_on is
; set, wait_frame (boot.s demo_pads) swaps the stream in for pad. A real
; button press, or the end of the stream, unwinds the stack to demo_sp and
; lands in demo_abort; either way we go back to the title.
; Events are deterministic from their first frame given rng and frame, so
; both are fixed here. demo_force = 2 records instead (tools/pt/demo_export.py).
DEMO_SEED = $5EED
demo_play:
    ldy #NUM_EVENTS             ; events without a recorded stream are skipped
@pick:
    lda demo_ev
    cmp #NUM_EVENTS
    bcc @ok
    lda #$00
@ok:
    sta event_idx
    inc a
    cmp #NUM_EVENTS
    bcc @nx
    lda #$00
@nx:
    sta demo_ev
    lda event_idx
    A16
    and #$00FF
    asl a
    tax
    lda f:demo_start,x
    cmp #$FFFF
    A8
    bne @have
    lda demo_force              ; recording needs no stream
    cmp #$02
    beq @have
    dey
    bne @pick
    rtl                         ; nothing recorded at all
@have:
    lda #$00
    sta f:d_trick               ; no caption left over from the last demo
    lda #$01
    sta num_players
    stz cur_player
    lda #GM_PRACTICE
    sta game_mode
    ldx #$0000
@nm:
    lda f:demo_name,x
    sta players+PL_NAME,x
    inx
    cpx #9
    bne @nm
    stz players+PL_SPONSOR
    lda event_idx               ; somebody else every time
    asl a
    adc event_idx
    adc #$01
    sta players+PL_WHO
    jsl clear_scores
    lda event_idx
    jsr only_event
    lda event_idx
    A16
    and #$00FF
    asl a
    tax
    lda f:demo_start,x
    sta demo_off
    stz demo_left
    stz demo_mask
    lda #$2417                  ; (always the same night in a demo)
    sta night
    lda pad
    sta demo_real
    lda #DEMO_SEED
    sta rng
    stz frame
    A8
    lda demo_force
    cmp #$02
    beq @mode
    lda #$01
@mode:
    sta demo_on
    stz demo_force
    cmp #$02
    bne @go
    ldx #$0000
    stx demo_off                ; recording: the log starts at $7F:0000
@go:
    jsr turn_reset
    stz pause_ok
    tsx
    stx demo_sp
    jsl call_event
demo_end:
    stz demo_on
    stz go_t
    stz pause_ok
    stz ev_giveup
    jsl music_stop
    jsl fade_out
    jsl hdma_off
    rtl

; boot.s demo_pads jumps here with the stack back at demo_sp
demo_abort:
    rep #$10
    sep #$20
    .a8
    .i16
    phk
    plb
    bra demo_end

demo_name: .byte "PLAYER 1", 0

; practice_back (jml from cards.s event_card): B on the first player's intro
; card in Practice. The event has only loaded its scene, so, as with a demo
; abort, its state can simply be dropped: back into run_event with the stack
; it had before call_event, and out to the event list.
practice_back:
    rep #$10
    sep #$20
    .a8
    .i16
    phk
    plb
    ldx g_sp
    txs
    lda #$01
    sta g_back
    rts                         ; from run_event, to game_main (which tidies up)

ev_entry:
    .faraddr ev_badm
    .byte 0
    .faraddr ev_arch
    .byte 0
    .faraddr ev_fire
    .byte 0
    .faraddr ev_kite
    .byte 0
    .faraddr ev_penny
    .byte 0
    .faraddr ev_dive
    .byte 0
    .faraddr ev_sun
    .byte 0

store_score:
    lda cur_player
    jsl player_offset
    stx tmp0
    A16
    lda event_idx
    and #$00FF
    asl a
    clc
    adc tmp0
    tax
    lda ev_score
    sta players+PL_SCORES,x
    ldx tmp0
    lda players+PL_TOTAL,x
    clc
    adc ev_score
    sta players+PL_TOTAL,x
    A8
    lda num_players             ; going solo: tonight's best on this event
    cmp #$01
    bne @x
    lda event_idx
    asl a
    TAXB
    A16
    lda ev_score
    cmp my_best,x
    bcc @nb
    sta my_best,x
@nb:
    A8
@x:
    rts

; ------------------------------------------------------------------
; player_offset: A = player -> X = player * 32
player_offset:
    A16
    and #$00FF
    asl a
    asl a
    asl a
    asl a
    asl a
    tax
    A8
    rtl

clear_scores:
    ldx #$0000
@p:
    phx
    ldy #(PL_TOTAL + 2 - PL_SCORES)
@b:
    cpy #(PL_TOTAL + 2 - PL_WHO) ; (who they are isn't a score)
    beq @keep
    stz players+PL_SCORES,x
@keep:
    inx
    dey
    bne @b
    plx
    A16
    txa
    clc
    adc #PL_SIZE
    tax
    A8
    cpx #(PL_SIZE*MAX_PLAYERS)
    bne @p
    rtl

; award_medals: rank players on event_idx, fill rank_order / rank_place /
; rank_medal, add medals and points (5 / 3 / 2, then 1; five or more
; players: crowd_points by place).
; Equal scores share a place (and its medal; the next place is skipped, as at
; the Olympics). A score of 0 never wins a medal. A solo player has nobody to
; beat, so they race the pond record instead (par_calc): gold for matching
; it, silver for 2/3 of it, bronze for 1/3.
award_medals:
    jsl par_calc
    ldx #$0000
@init:
    txa
    sta rank_order,x
    inx
    txa
    cmp num_players
    bcc @init
    ; selection sort, highest score first (equal scores keep player order)
    stz tmp2                    ; i
    stz tmp2+1
@outer:
    ldx tmp2
    stx tmp3                    ; best so far...
    jsr score_of
    ldx tmp0
    stx tmp4                    ; ...and its score
    ldx tmp2
@inner:
    inx
    txa
    cmp num_players
    bcs @swap
    jsr score_of
    A16
    lda tmp0
    cmp tmp4
    A8
    bcc @inner
    beq @inner
    stx tmp3
    A16
    lda tmp0
    sta tmp4
    A8
    bra @inner
@swap:
    ; move the best to slot i, shifting the rest down (keeps ties in order)
    ldx tmp3
    lda rank_order,x
    sta tmp5
@shift:
    cpx tmp2
    beq @put
    lda rank_order-1,x
    sta rank_order,x
    dex
    bra @shift
@put:
    lda tmp5
    sta rank_order,x
    ldx tmp2
    inx
    stx tmp2
    txa
    cmp num_players
    bcc @outer
    ; places and medals
    ldx #$0000
@medal:
    jsr score_of                ; (keeps X)
    cpx #$0000
    beq @newplace
    A16
    lda tmp0
    cmp tmp4
    A8
    beq @same
@newplace:
    stx tmp6                    ; place = index of the first of equal scores
@same:
    A16
    lda tmp0
    sta tmp4
    A8
    lda tmp6
    sta rank_place,x
    lda #$03
    sta rank_medal,x
    A16
    lda tmp0
    A8
    bne @scored
    lda num_players             ; nothing scored, nothing won: a point for showing up
    cmp #$02
    bcc @no_medal
@point:
    phx
    lda rank_order,x
    jsl player_offset
    lda #$01
    jsr pay
    plx
    bra @no_medal
@scored:
    lda num_players
    cmp #$01
    beq @solo
    lda num_players
    cmp #CROWD
    bcc @few
    lda tmp6                    ; a crowd: everybody who scored earns points
    phx
    jsr pay_crowd
    plx
@few:
    lda tmp6
    cmp #$03
    bcc @give
    lda num_players             ; off the podium, but you turned up and tried: a point (a crowd's been paid)
    cmp #CROWD
    bcs @no_medal
    bra @point
@solo:
    jsr par_medal
    cmp #$03
    bcs @no_medal
@give:
    sta rank_medal,x
    phx
    sta tmp7                    ; medal 0..2
    stz tmp7+1
    lda rank_order,x
    jsl player_offset
    stx tmp5
    A16
    txa
    clc
    adc tmp7
    tay
    lda num_players
    and #$00FF
    cmp #CROWD                  ; a crowd has been paid by place already
    lda #$0000
    bcs @paid
    ldx tmp7
    lda f:medal_points,x
    and #$00FF
@paid:
    ldx tmp5
    A8
    jsr pay
    lda players+PL_GOLD,y
    inc a
    sta players+PL_GOLD,y
    plx
@no_medal:
    inx
    txa
    cmp num_players
    bcs @ranked
    jmp @medal
@ranked:
    rtl

medal_points:
    .byte 5, 3, 2                                   ; (and 1 for everybody else)

; five or more players: every place of every event scores, so a big group
; isn't eleven people tied on nothing
CROWD = 5
crowd_points:
    .byte 12, 9, 7, 5, 4, 3, 2, 1                   ; up to eight players
    .byte 16, 13, 11, 9, 8, 7, 6, 5, 4, 3, 2, 1     ; nine to twelve

; A = place 0..11, X = its slot in rank_order: pay it
pay_crowd:
    pha
    lda rank_order,x
    jsl player_offset
    stx tmp5
    lda num_players             ; more than eight: the longer list
    cmp #9
    pla
    bcc @few
    adc #(8 - 1)
@few:
    TAXB
    lda f:crowd_points,x
    ldx tmp5
; A = points for the player at offset X (twice that in the last event). Keeps X, Y.
pay:
    A16
    and #$00FF
    pha
    lda ev_last
    and #$00FF
    beq @one
    pla
    asl a
    bra @add
@one:
    pla
@add:
    clc
    adc players+PL_POINTS,x
    sta players+PL_POINTS,x
    A8
    rts

; tmp0 = score -> A = solo medal against par (0 gold .. 3 none); keeps X
par_medal:
    ldy #$0000
    A16
    lda tmp0
    cmp par_g
    bcs @d
    iny
    cmp par_s
    bcs @d
    iny
    cmp par_b
    bcs @d
    iny
@d:
    A8
    tya
    rts

; par_calc: solo medal lines for event_idx. Gold is the ghost at the top of the
; board as it shipped (never tonight's record: the marks don't climb as you do);
; silver and bronze are the third and the last of those ghosts, so all three are
; on the event's own scale
.a8
.i16
par_calc:
    lda event_idx
    sta WRMPYA
    lda #(16*5)                 ; default_records: five of 16 bytes an event
    sta WRMPYB
    nop
    nop
    nop
    nop
    A16
    ldx RDMPYL
    lda f:default_records,x
    sta par_g
    lda f:default_records + 2*16,x
    sta par_s
    lda f:default_records + 4*16,x
    sta par_b
    A8
    rtl

; X = rank slot -> tmp0 = the score of the player in it on event_idx. Keeps X.
score_of:
    phx
    lda rank_order,x
    jsl player_offset
    stx tmp0
    A16
    lda event_idx
    and #$00FF
    asl a
    clc
    adc tmp0
    tax
    lda players+PL_SCORES,x
    sta tmp0
    A8
    plx
    rts

; ------------------------------------------------------------------
load_text_gfx:
    VLOAD VRAM_TXTTILES, txt_tiles, 4096
    VLOAD (VRAM_BG3MAP + $400), big_tiles, 2048
    PLOAD 0, txt_pal, 32
    rtl

load_menu_gfx:
    VLOAD VRAM_BGTILES, menu_tiles, (menu_bg2 - menu_tiles)
    VLOAD VRAM_BG2MAP, menu_bg2, 2048
    VLOAD VRAM_BG1MAP, badges_bg1, 2048
    PLOAD 32, menu_pal, 96
    VLOAD VRAM_OBJTILES, spr_menu, (spr_menu_pal - spr_menu)
    PLOAD 128, spr_menu_pal, 32
    jsl load_text_gfx
    A16
    lda #RGB($10, $28, $20)
    sta pal_buf
    A8
    rtl

menu_backdrop_tick:
    lda frame
    and #$01
    bne @x
    A16
    inc bg2x
    inc bg2y
    A8
@x:
    rtl

; wait for A/START (A = 0) or B (A = 1)
wait_button:
@w:
    jsl wait_frame
    A16
    lda pad_new
    bit #(PAD_A | PAD_START)
    bne @a
    bit #PAD_B
    bne @b
    A8
    bra @w
@a:
    A8
    lda #$00
    rtl
@b:
    A8
    lda #$01
    rtl

; ------------------------------------------------------------------
; print_player_name: A = player, X = cell, tmp6 low = attr
print_player_name:
    phx
    jsl player_offset
    A16
    txa
    clc
    adc #.loword(players)
    sta ptr0
    A8
    stz ptr0+2
    plx
    lda tmp6
    jsl txt_print
    rtl

; print_sponsor_name: A = sponsor, X = cell, tmp6 low = attr
print_sponsor_name:
    phx
    A16
    and #$00FF
    asl a
    tax
    lda f:sponsor_names,x
    sta ptr0
    A8
    lda #^sponsor_names
    sta ptr0+2
    plx
    lda tmp6
    jsl txt_print
    rtl

.global who_body
; player_palette: A = player, Y = sprite palette slot -> athlete colours in
; that player's sponsor jersey and their own skin / hair
player_palette:
    sta tmp4
    sty tmp5
    A16
    lda tmp5
    and #$0007
    asl a
    asl a
    asl a
    asl a
    asl a
    clc
    adc #256
    sta tmp3
    ldx #$0000
    ldy tmp3
@c:
    lda f:spr_menu_pal,x
    sta pal_buf,y
    inx
    inx
    iny
    iny
    cpx #32
    bne @c
    A8
    lda tmp4
    bmi @house
    jsl player_offset
    lda players+PL_SPONSOR,x
    bra @jersey
@house:                         ; A = $80 + n: one of the gang, in sponsor n's jersey
    and #$7F
@jersey:
    A16
    and #$00FF
    sta tmp0
    asl a
    adc tmp0
    asl a
    tax
    ldy tmp3
    lda f:jerseys,x
    sta pal_buf+10,y
    lda f:jerseys+2,x
    sta pal_buf+12,y
    lda f:jerseys+4,x
    sta pal_buf+14,y
    A8
    lda tmp4                    ; whoever they are: their skin, and their hair
    jsl player_who
    A16
    and #$00FF
    asl a
    asl a
    asl a
    asl a
    tax
    ldy tmp3
    lda f:who_body+2,x
    sta pal_buf+4,y
    lda f:who_body+4,x
    sta pal_buf+6,y
    lda f:who_body+10,x
    sta pal_buf+8,y
    A8
    lda #$01
    sta pal_dirty
    rtl

; ------------------------------------------------------------------
; Records live in battery SRAM at $70:0000: the signature (REC_SIG), then the board:
; 5 ranks x NUM_EVENTS events x 16 bytes (score word, name 9, pad 5), rank-major, so
; records + event*16 is still each event's #1 and records + rank*16*NUM_EVENTS + event*16
; its rank-th. Each event's five stay sorted, highest first.
REC_BYTES = 16 * NUM_EVENTS * 5
; bump the last character whenever default_records changes: carts with the
; old signature are re-seeded (and lose their saved board) on the next boot
.define REC_SIG "TP03"
records_load:
    ldx #$0000
@sig:
    lda f:$700000,x
    cmp f:rec_sig,x
    bne @fresh
    inx
    cpx #4
    bne @sig
    jsr rec_sum                 ; a save the battery let go of half way: start again
    cmp f:$700004+REC_BYTES
    A8
    beq @copy
@fresh:
    ; default_records is event-major (five per event); the board is rank-major
    ldx #$0000                  ; source
    ldy #$0000                  ; destination: rank 0 of event 0
@def:
    phy
    lda #16
    sta tmp0
@b:
    lda f:default_records,x
    sta records,y
    inx
    iny
    dec tmp0
    bne @b
    ply
    A16
    tya
    clc
    adc #(16 * NUM_EVENTS)      ; next rank, same event
    cmp #REC_BYTES
    bcc @nr
    sbc #(REC_BYTES - 16)       ; past #5: next event's #1
@nr:
    tay
    A8
    cpx #REC_BYTES
    bne @def
    jsl records_save
    rtl
@copy:
    ldx #$0000
@c:
    lda f:$700004,x
    sta records,x
    inx
    cpx #REC_BYTES
    bne @c
    rtl

records_save:
    lda demo_on                 ; a demo never touches the cart's battery
    bne @x
    ldx #$0000
@sig:
    lda f:rec_sig,x
    sta f:$700000,x
    inx
    cpx #4
    bne @sig
    ldx #$0000
@c:
    lda records,x
    sta f:$700004,x
    inx
    cpx #REC_BYTES
    bne @c
    jsr rec_sum
    sta f:$700004+REC_BYTES
    A8
@x:
    rtl

; A (16 bits: the caller goes back to 8) = the saved board's check word
rec_sum:
    A16
    lda #$5A17
    ldx #$0000
@s:
    asl a                       ; turn it round one bit, losing none (so order counts, and
    adc #$0000                  ; any one word that's wrong always shows)
    clc
    adc f:$700004,x
    inx
    inx
    cpx #REC_BYTES
    bne @s
    rts

rec_sig: .byte REC_SIG

; ==================================================================
; DEFAULT RECORDS: the ghost rivals seeded into SRAM the first time
; the cart boots (or whenever the REC_SIG signature is missing). Five per
; event, highest first, events in event order (records_load deals them out
; into the rank-major board). #1 is the bar a good player should clear and a
; solo player's medal lines (gold = #1, silver 2/3, bronze 1/3).
; A cart that already has saved records keeps them; bump REC_SIG to force a
; re-seed. Names: 8 characters max.
; Seeding: every event aims at the same scale (a skilled finish 2500-4500,
; an average finish 1200-2500, no-skill input under 400, any finish above any
; failed run), so #5 sits where an average finish lands, out of reach of a
; failed or abandoned run. #1 also sets the solo medal lines.
; A new event adds five lines here (the .assert checks the count).
; (each event's five are in its src/card_*.inc; cards.s lays them out)
.import default_records
; ==================================================================

; ------------------------------------------------------------------
sponsor_names:
    .addr sn0, sn1, sn2, sn3, sn4, sn5, sn6, sn7, sn8
sponsor_tags:
    .addr st0, st1, st2, st3, st4, st5, st6, st7, st8
sn0:  .byte "OFF!", 0
sn1:  .byte "STEAM WHISTLE", 0
sn2:  .byte "FIREBALL", 0
sn3:  .byte "BELMONTS", 0
sn4:  .byte "MARTIN & CO", 0
sn5:  .byte "KABOOM", 0
sn6:  .byte "REYNOLDS", 0
sn7:  .byte "NUTS.COM", 0
sn8:  .byte "RED BULL", 0
st0:  .byte "REPELS ALMOST NOTHING", 0
st1:  .byte "THE GOOD BEER FRIDGE", 0
st2:  .byte "WHOSE IDEA WAS THIS", 0
st3:  .byte "CAN I BUM ONE?", 0
st4:  .byte "PLAY WHEAT KINGS AGAIN", 0
st5:  .byte "SMELLS LIKE MAY 2-4", 0
st6:  .byte "POTATOES, MEET COALS", 0
st7:  .byte "DINNER, IF IT RAINS", 0
st8:  .byte "UP AT THE CRACK OF NOON", 0

; ev_names / ev_places: cards.s (from src/card_*.inc)
