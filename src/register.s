; Sign-up: roster, name entry on a letter grid, sponsor pick
.p816
.smart -
.include "globals.inc"
.include "screens.inc"
.include "who.inc"
.import sign_hdma0, sign_hdma1
.import book_tiles, book_map, book_pal, book_ink, book_pencil, book_pencil_pal
.import who_pals, who_dim, who_heads, who_cursor, who_frame, who_frame_pal, who_scene_t, who_window_t, who_names, who_tags, who_port_bank
.global roster_stretch_far, menu_setup_far, reg_fade_out_far
.global reg_grid, who_select, sponsor_select    ; (names the test tools know the screens by)

.global roster_resume           ; menu.s: B on the event picker comes back here
.global reg_fade_out_q          ; menu.s: the main menu's way into sign-up

R_QMAX = 12                     ; presses kept for the name grid
R_ALOCK = 30                    ; frames A must be up before a full roster's START! takes it
R_LEAVE_LOCK = 16               ; leave confirm: A ignored this long (like the TITLE confirm)...
R_LEAVE_REL  = 20               ; ...and until every button has been up this many frames
R_QUIET = PAD_A | PAD_B | PAD_X | PAD_Y | PAD_START | PAD_SELECT | PAD_L | PAD_R

.segment "BSS"
r_cx:       .res 1      ; grid cursor
r_cy:       .res 1
r_len:      .res 1      ; name length
r_name:     .res 10
r_ci:       .res 2      ; roster_tick: who's being drawn
r_cp:       .res 1
r_cxp:      .res 1
r_big:      .res 25     ; a line for the big letters
r_sp:       .res 1      ; highlighted sponsor
r_btmr:     .res 1      ; frames since the last delete: B on a blank name
r_pen:      .res 1              ; the pencil's stroke, counting down
r_rub:      .res 1              ; ...and it's rubbing out
pen_n:      .res 1
r_cnt:      .res 1
                        ; only backs out once you've stopped deleting
r_rsel:     .res 1      ; roster cursor, kept between visits
r_keep:     .res 1      ; name_entry: keep the name (back from the sponsors)
r_who:      .res 1      ; ...and who it's about
r_rm:       .res 1      ; remove confirm: 0 NO, 1 YES
r_qn:       .res 1      ; presses queued on the way into the name grid
r_q:        .res R_QMAX
r_alock:    .res 1      ; roster: frames before A on START! counts (a full roster)
r_lk:       .res 1      ; leave confirm: frames before A counts
r_wh:       .res 1      ; who's picked
r_wp:       .res 1      ; the page of heads that's up
r_wn:       .res 1      ; frames until a new page is all in
r_wk:       .res 1
r_wt:       .res 2
r_rq:       .res 1      ; leave confirm: quiet frames still needed before A counts

.segment "SCREENS2"               ; (a bank away from menu.s and cards.s: far calls to them)
.a8
.i16

GRID_ROW0 = 13

; carry set = backed out to the main menu
register_players:
    stz num_players
    stz r_rsel
reg_flow:
@again:
    lda num_players
    bne @roster
    jsr add_player
    bcc @again
    rtl                         ; carry still set
@roster:
    jsr roster_screen           ; A: 0 add, 1 emptied, 2 start, $FF back
    cmp #$FF
    beq @back
    cmp #2
    beq @start
    cmp #1
    beq @remove
    lda num_players
    cmp #MAX_PLAYERS
    bcs @roster
    jsr add_player
    bra @again
@remove:
    bra @again                  ; removed the last one: sign someone up
@start:
    clc
    rtl
@back:
    sec
    rtl

; ------------------------------------------------------------------
add_player:
    stz r_keep
    lda num_players
    jsl player_offset
    lda #$FF
    sta players+PL_WHO,x
@name:
    jsr name_entry
    bcs @cancel
@who:
    jsr who_select
    bcc @sponsor
    lda #$01                    ; B on the faces: the name is still there
    sta r_keep
    bra @name
@sponsor:
    jsr sponsor_select
    bcs @who
@signed:
    inc num_players
    clc
    rts
@cancel:
    sec
    rts

; ------------------------------------------------------------------
; roster: one competitor per 16 px row, the three actions side by side
roster_screen:
    jsl menu_setup_far
    ldx #.loword(-BOARD_DY)      ; the whole screen a little lower: its top board starts on row 0
    stx bg3y
    jsl cast_load
    ldx #(22*32 + 1)
    A16
    lda #$051E                  ; 30 x 5: what to do, and with which buttons
    sta tmp1
    A8
    lda #($20 | (TP_ORANGE << 2))
    jsl txt_box
    PLANKS 2, 24, 28, 1
    jsr draw_roster_list
    jmp roster_live

; the backdrop, and up to eight competitors dancing on the action bar
roster_tick:
    jsl menu_backdrop_tick
    jsl oam_clear
    lda num_players
    cmp #9
    bcs @x
    stz r_ci
    TAXB
    lda f:cast_gap,x
    sta r_cp                    ; pixels between them
    sta WRMPYA
    dex
    txa
    sta WRMPYB
    nop
    nop
    nop
    nop
    lda RDMPYL                  ; the first stands half the row left of the middle
    lsr a
    eor #$FF
    sec
    adc #128
    sta r_cxp
@p:
    lda r_cxp
    sta spr_x
    stz spr_x+1
    ldx #(173 + BOARD_DY)
    stx spr_y
    lda r_ci
    asl a
    ora #$30
    sta tmp5
    stz tmp5+1
    ldx #$00FF
    lda r_ci
    jsl cast_put
    lda r_cxp
    clc
    adc r_cp
    sta r_cxp
    inc r_ci
    lda r_ci
    cmp num_players
    bcc @p
@x:
    rts
cast_gap: .byte 0, 0, 56, 52, 48, 40, 36, 32, 28

; the competitors, one per 16 px row, or 10 px from five up (txt_bg ends 0),
; and their dancers' colours
draw_roster_list:
    ldx #(3*32)                 ; the board fits the field: clear its room first
    A16
    lda #$1320                  ; 32 x 19
    sta tmp1
    A8
    stz tmp2
    lda #$00
    jsl txt_fill
    A16
    lda #$0D1E                  ; 30 x 13, over the dancers
    sta tmp1
    A8
    lda num_players
    cmp #9
    bcc @short
    lda #17
    sta tmp1+1
@short:
    ldx #(3*32 + 1)
    lda #($20 | (TP_ORANGE << 2))
    jsl txt_box
    PLATE 0, str_competitors
    ROPES 0, 3, 28, 3
    ROPES 31, 3, 28, 1             ; (and in the 4 lines above row 0)
    lda num_players
    cmp #9
    bcs @names
    stz r_ci
@pal:
    lda r_ci
    cmp num_players
    bcs @names
    ldy r_ci
    jsl stand_palette
    inc r_ci
    bra @pal
@names:
    lda #TXT_WIN
    sta txt_bg
    stz tmp7
@pl:
    lda tmp7
    cmp num_players
    jcs @listed
    ; row 4 + i*2, single-spaced above four
    lda num_players
    cmp #5                      ; carry = more than four
    A16
    lda tmp7
    and #$00FF
    bcs @single
    asl a
    inc a                       ; (and a row clear of the nameplate)
@single:
    clc
    adc #4
    asl a
    asl a
    asl a
    asl a
    asl a
    sta tmp5                    ; row cell base
    clc
    adc #2
    tax
    lda tmp7
    and #$00FF
    inc a
    sta tmp1
    A8
    ldy #2
    lda #($20 | (TP_CYAN << 2))
    jsl txt_num
    A16
    lda tmp5
    clc
    adc #5
    tax
    A8
    lda #($20 | (TP_WHITE << 2))
    sta tmp6
    lda tmp7
    jsl print_player_name
    lda tmp7
    jsl player_offset
    lda players+PL_SPONSOR,x
    pha                         ; the sponsor, up against the right edge
    A16
    and #$00FF
    asl a
    tax
    lda f:sponsor_names,x
    sta ptr0
    lda tmp5
    clc
    adc #29
    tax
    A8
    lda #^sponsor_names
    sta ptr0+2
    ldy #$0000
@slen:
    lda [ptr0],y
    beq @swide
    dex
    iny
    bra @slen
@swide:
    lda #($20 | (TP_YELLOW << 2))
    sta tmp6
    pla
    jsr print_sponsor_short
    inc tmp7
    jmp @pl
@listed:
    stz txt_bg
    lda num_players
    cmp #5
    bcs @tight
    PLANKS 2, 4, 28, 11
@tight:
    lda #4
    jsl roster_stretch_far
    rts

; carry set = START! is the likelier next thing than another player: just the one is wanted
; (Practice), or the last two signed up under the same name, which is somebody tapping A
roster_enough:
    lda game_mode
    cmp #GM_PRACTICE
    beq @yes
    lda num_players
    cmp #$02
    bcc @no
    dec a
    jsl player_offset
    ldy #$0009
@c:
    lda players+PL_NAME,x
    cmp players+PL_NAME-32,x    ; (32 bytes a player)
    bne @no
    inx
    dey
    bne @c
@yes:
    sec
    rts
@no:
    clc
    rts

roster_live:
    ; the cursor stays where it was, except that a full roster parks it on
    ; START! rather than the dead ROSTER FULL; then A only counts once it
    ; has been let go for R_ALOCK frames, so the A that picked the eighth
    ; sponsor (or a mash after it) can't start the games
    stz r_alock
    lda r_rsel
    sta m_sel
    bne @drawn
    lda num_players
    beq @drawn
    cmp #MAX_PLAYERS
    bcs @park
    jsr roster_enough
    bcc @drawn
@park:
    lda #2
    sta m_sel
    lda #R_ALOCK
    sta r_alock
@drawn:
    jsr draw_roster_menu
    LDPTR0 str_roster_hint
    jsr roster_hint
    ; fade in from inside the loop: the pad is live from the first visible
    ; frame, so no tap is dropped (pad_new is edge-triggered: a button still
    ; held from the last screen does nothing)
    stz inidisp_sh
@loop:
    jsl wait_frame
    jsr fade_step
    jsr roster_tick
    lda r_alock
    beq @live
    A16
    lda pad
    and #PAD_A
    A8
    beq @quiet
    lda #R_ALOCK                ; A still down: the let-go starts again
    sta r_alock
    bra @live
@quiet:
    dec r_alock
    bne @live
    LDPTR0 str_roster_hint      ; (instead of LET GO OF THE BUTTONS)
    jsr roster_hint
@live:
    A16
    lda pad_new
    bit #(PAD_LEFT | PAD_UP)
    bne @prev
    bit #(PAD_RIGHT | PAD_DOWN)
    bne @next
    bit #PAD_B
    jne @back
    bit #PAD_START
    bne @start
    bit #PAD_A
    bne @pick
    A8
    bra @loop
    ; no wrap: LEFT from ADD PLAYER must never land on START!
@prev:
    A8
    lda m_sel
    jeq @loop
    dec a
    bne @moved
    lda num_players             ; (never back onto ROSTER FULL)
    cmp #MAX_PLAYERS
    jcs @loop
    lda #$00
    bra @moved
@next:
    A8
    lda m_sel
    cmp #2
    jcs @loop
    inc a
@moved:
    sta m_sel
    SFX SFX_BLIP
    jsr draw_roster_menu
    jmp @loop
@start:
    A8
    lda #2
    sta m_sel
    bra @pick8
@pick:
    A8
    lda r_alock                 ; parked on START!: not until A is let go
    beq @pick8
    LDPTR0 str_let_go
    lda #($20 | (TP_ORANGE << 2))
    jsr roster_say
    jmp @loop
@pick8:
    lda m_sel
    bne @ok
    lda num_players
    cmp #MAX_PLAYERS
    bcc @ok
    SFX SFX_BACK
    LDPTR0 str_roster_full
    lda #($20 | (TP_RED << 2))
    jsr roster_say
    jmp @loop
@ok:
    lda m_sel
    cmp #1
    beq @remove
    sta r_rsel
    SFX SFX_SELECT
    lda m_sel
    bne @plain_out
    jsr reg_fade_out_q          ; ADD PLAYER: presses carry into the grid
    lda #$00
    rts
@plain_out:
    jsl fade_out
    lda m_sel
    rts
@remove:
    ; REMOVE: "REMOVE 4 JEN?  NO  YES", the cursor on NO, so a second A
    ; from a mash keeps everyone. Done in place: no fade, no dropped tap.
    SFX SFX_SELECT
    jsr remove_confirm
    bcs @gone
    jmp @loop
@gone:
    jsr close_up
    dec num_players
    stz r_rsel                  ; back on ADD PLAYER, never on REMOVE
    lda num_players
    bne @still
    ; nobody left: straight to PLAYER 1's name
    jsl fade_out
    lda #$01
    rts
@still:
    jsr draw_roster_list
    stz m_sel
    jsr roster_bar_clear
    stz txt_bg
    jsr draw_roster_menu
    LDPTR0 str_roster_hint
    jsr roster_hint
    jmp @loop
@back:
    A8
    SFX SFX_BACK
    ; leaving loses everyone signed up: ask first (B, the overshoot key, says no)
    jsr roster_confirm
    bcs @leave
    jmp @loop
@leave:
    jsl fade_out
    lda #$FF
    rts

; "LOSE ALL n PLAYERS?   NO   YES" on the action bar, the cursor on NO, as
; REMOVE does: LEFT / RIGHT (or UP / DOWN) move it, B or START is no. A only
; counts after a short lockout and a let-go (like the TITLE confirm), so a
; stray B and a mash of A can never throw a full sign-up away.
; Carry set = yes, leave; clear = stay (the bar and hint are redrawn).
roster_confirm:
    stz r_rm                    ; NO
    lda #R_LEAVE_LOCK
    sta r_lk
    lda #R_LEAVE_REL
    sta r_rq
    jsr roster_bar_clear
    lda num_players
    cmp #2
    bcs @all
    LDPTR0 str_leave_1          ; "LOSE 1 PLAYER?"
    ldx #(23*32 + 3)
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_print
    bra @asked
@all:
    LDPTR0 str_leave            ; "LOSE ALL "
    ldx #(23*32 + 2)
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_print
    lda num_players
    A16
    and #$00FF
    sta tmp1
    A8
    ldx #(23*32 + 11)
    ldy #2
    lda #($20 | (TP_RED << 2))
    jsl txt_num
    LDPTR0 str_leave_pl         ; " PLAYERS?"
    ldx #(23*32 + 13)
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_print
@asked:
    stz txt_bg
    LDPTR0 str_leave_hint
    jsr roster_hint
    jsr rm_draw
@w:
    jsl wait_frame
    jsr roster_tick
    A16
    lda pad_new
    bit #(PAD_LEFT | PAD_RIGHT | PAD_UP | PAD_DOWN)
    bne @flip
    bit #(PAD_B | PAD_START)
    bne @no
    bit #PAD_A
    beq @quiet
    A8
    lda r_lk                    ; A: only once the lockout and the let-go
    ora r_rq                    ; are both over
    beq @pick
    A16
@quiet:
    lda pad
    and #R_QUIET
    A8
    beq @up
    lda #R_LEAVE_REL            ; something held: the let-go starts again
    sta r_rq
    bra @lock
@up:
    lda r_rq
    beq @lock
    dec r_rq
@lock:
    lda r_lk
    beq @w
    dec r_lk
    bra @w
@flip:
    A8
    lda r_rm
    eor #$01
    sta r_rm
    SFX SFX_BLIP
    jsr rm_draw
    bra @w
@pick:
    lda r_rm
    beq @no8
    SFX SFX_SELECT
    sec
    rts
@no:
    A8
@no8:
    SFX SFX_BLIP
    jsr roster_bar_clear
    stz txt_bg
    jsr draw_roster_menu
    LDPTR0 str_roster_hint
    jsr roster_hint
    clc
    rts

; "REMOVE 4 JEN?   NO   YES" on the action bar, cursor on NO. LEFT / RIGHT
; move it, UP / DOWN go through the names (the last one first), A picks, B or
; START is no.
; Carry set = remove player r_who; clear = keep (bar and hint redrawn).
remove_confirm:
    stz r_rm                    ; 0 = NO, 1 = YES
    lda num_players
    dec a
    sta r_who
    jsr remove_who
    jmp rm_asked

; everybody after r_who moves up one place (names, sponsors and all)
close_up:
    lda r_who
@l:
    inc a
    cmp num_players
    bcs @x
    pha
    jsl player_offset           ; X = the next one's record
    ldy #PL_SIZE
@b:
    lda players,x
    sta players-PL_SIZE,x
    inx
    dey
    bne @b
    pla
    bra @l
@x:
    rts

; who it's about, on the bar
remove_who:
    jsr roster_bar_clear
    LDPTR0 str_remove_q
    ldx #(23*32 + 3)
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_print
    lda r_who
    inc a
    A16
    and #$00FF
    sta tmp1
    A8
    ldx #(23*32 + 9)
    ldy #2
    lda #($20 | (TP_CYAN << 2))
    jsl txt_num
    lda #($20 | (TP_WHITE << 2))
    sta tmp6
    lda r_who
    ldx #(23*32 + 12)
    jsl print_player_name
    ; "?" right after the name
    lda r_who
    jsl player_offset
    ldy #$0000
@len:
    lda players+PL_NAME,x
    beq @got
    inx
    iny
    cpy #8
    bne @len
@got:
    tya
    clc
    adc #12
    A16
    and #$00FF
    clc
    adc #(23*32)
    tax
    A8
    lda #('?' - 32 + TXT_WIN)
    sta tmp2
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_char
    stz txt_bg
    jmp rm_draw

rm_asked:
    LDPTR0 str_remove_hint
    jsr roster_hint
@w:
    jsl wait_frame
    jsr roster_tick
    A16
    lda pad_new
    bit #(PAD_LEFT | PAD_RIGHT)
    bne @flip
    bit #(PAD_UP | PAD_DOWN)
    bne @other
    bit #(PAD_B | PAD_START)
    bne @no
    bit #PAD_A
    bne @pick
    A8
    bra @w
@other:
    .a16
    bit #PAD_DOWN
    A8
    beq @up
    lda r_who
    inc a
    cmp num_players
    bcc @is
    lda #$00
    bra @is
@up:
    lda r_who
    bne @u1
    lda num_players
@u1:
    dec a
@is:
    sta r_who
    stz r_rm                    ; (NO again: it's somebody else now)
    SFX SFX_BLIP
    jsr remove_who
    bra @w
@flip:
    A8
    lda r_rm
    eor #$01
    sta r_rm
    SFX SFX_BLIP
    jsr rm_draw
    bra @w
@pick:
    A8
    lda r_rm
    beq @no8
    SFX SFX_BACK
    sec
    rts
@no:
    A8
@no8:
    SFX SFX_BLIP
    jsr roster_bar_clear
    stz txt_bg
    jsr draw_roster_menu
    LDPTR0 str_roster_hint
    jsr roster_hint
    clc
    rts

; NO / YES with the arrow on r_rm
rm_draw:
    lda #TXT_WIN
    sta txt_bg
    ldx #(23*32 + 22)
    lda #(TXT_SPACE + TXT_WIN)
    sta tmp2
    lda r_rm
    bne @a0
    lda #(TXT_ARROW_R + TXT_WIN)
    sta tmp2
@a0:
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_char
    ldx #(23*32 + 26)
    lda #(TXT_SPACE + TXT_WIN)
    sta tmp2
    lda r_rm
    beq @a1
    lda #(TXT_ARROW_R + TXT_WIN)
    sta tmp2
@a1:
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_char
    LDPTR0 str_rm_no
    ldx #(23*32 + 23)
    lda r_rm
    bne @n0
    lda #($20 | (TP_YELLOW << 2))
    bra @n1
@n0:
    lda #($20 | (TP_WHITE << 2))
@n1:
    jsl txt_print
    LDPTR0 str_rm_yes
    ldx #(23*32 + 27)
    lda r_rm
    beq @y0
    lda #($20 | (TP_YELLOW << 2))
    bra @y1
@y0:
    lda #($20 | (TP_WHITE << 2))
@y1:
    jsl txt_print
    stz txt_bg
    rts

; the bar's other line (row 25): ptr0's string, centred (roster_say: A = attr)
roster_hint:
    lda #($20 | (TP_GREY << 2))
roster_say:
    pha
    ldx #(25*32 + 2)
    A16
    lda #$011C                  ; 28 x 1
    sta tmp1
    A8
    lda #(TXT_SPACE + TXT_WIN)
    sta tmp2
    lda #$20
    jsl txt_fill
    lda #TXT_WIN
    sta txt_bg
    ldx #(25*32)
    pla
    jsl txt_print_centre
    stz txt_bg
    rts

; blank the inside of the action bar (row 21); leaves txt_bg = window
roster_bar_clear:
    lda #TXT_WIN
    sta txt_bg
    ldx #(23*32 + 2)
    A16
    lda #$011C                  ; 28 x 1
    sta tmp1
    A8
    lda #(TXT_SPACE + TXT_WIN)
    sta tmp2
    lda #$20
    jsl txt_fill
    rts

; the three roster actions on row 21; ADD greys out when full
draw_roster_menu:
    lda #TXT_WIN
    sta txt_bg
    stz tmp4
@it:
    lda tmp4
    A16
    and #$00FF
    asl a
    tax
    lda f:roster_items,x
    sta ptr0
    lda f:roster_cells,x
    tax
    A8
    lda #^roster_items
    sta ptr0+2
    ; when full ADD PLAYER reads ROSTER FULL
    lda tmp4
    bne @lbl
    lda num_players
    cmp #MAX_PLAYERS
    bcc @lbl
    A16
    lda #.loword(ri0_full)
    sta ptr0
    A8
@lbl:
    ; arrow cell
    dex
    lda #(TXT_SPACE + TXT_WIN)
    sta tmp2
    lda tmp4
    cmp m_sel
    bne @na
    lda #(TXT_ARROW_R + TXT_WIN)
    sta tmp2
@na:
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_char
    inx
    ; colour: a full roster's ADD stays grey even under the cursor
    lda tmp4
    bne @live
    lda num_players
    cmp #MAX_PLAYERS
    bcc @live
    lda #($20 | (TP_GREY << 2))
    bra @pr
@live:
    lda tmp4
    cmp m_sel
    bne @plain
    lda #($20 | (TP_YELLOW << 2))
    bra @pr
@plain:
@white:
    lda #($20 | (TP_WHITE << 2))
@pr:
    jsl txt_print
    inc tmp4
    lda tmp4
    cmp #3
    bne @it
    stz txt_bg
    rts

; A = sponsor, X = cell, tmp6 = attr
print_sponsor_short:
    jsl print_sponsor_name
    rts

roster_items:
    .addr ri0, ri1, ri2
roster_cells:
    .word (23*32 + 3), (23*32 + 16), (23*32 + 24)
ri0: .byte "ADD PLAYER", 0
ri0_full: .byte "ROSTER FULL", 0
ri1: .byte "REMOVE", 0
ri2: .byte "START!", 0
str_competitors: .byte "COMPETITORS", 0
str_let_go: .byte "LET GO OF THE BUTTONS", 0
str_roster_hint: .byte "A SELECT  START GO  B MENU", 0
str_roster_full: .byte "ROSTER FULL: 12 PLAYERS MAX", 0
str_leave:       .byte "LOSE ALL", 0
str_leave_pl:    .byte " PLAYERS?", 0
str_leave_1:     .byte "LOSE 1 PLAYER?", 0
str_leave_hint:  .byte "TO THE MENU?  A PICK  B NO", 0
str_remove_q:    .byte "REMOVE", 0
str_remove_hint: .byte "UP/DOWN WHO   A PICK   B NO", 0
str_rm_no:       .byte "NO", 0
str_rm_yes:      .byte "YES", 0

; ------------------------------------------------------------------
; name entry: carry set if cancelled
name_entry:
    jsl menu_setup_far
    ldx #.loword(-BOARD_DY)      ; the whole screen a little lower: its top board starts on row 0
    stx bg3y
    jsr q_pad                   ; a tap on ppu_off's frame counts too
    lda r_keep
    bne @kept
    stz r_len
    stz r_cx
    stz r_cy
    ldx #$0000
@clr:
    stz r_name,x
    inx
    cpx #10
    bne @clr
@kept:
    ldx #$0000                  ; "PLAYER n" on a nameplate
@pl:
    lda f:str_default,x
    sta r_big,x
    inx
    cpx #7
    bne @pl
    lda num_players
    inc a
    cmp #10
    bcc @digit
    sbc #10
    pha
    lda #'1'
    sta r_big,x
    inx
    pla
@digit:
    clc
    adc #'0'
    sta r_big,x
    stz r_big+1,x
    LDPTR0 r_big
    ldx #$0000
    jsl txt_plate
    ROPES 0, 4, 27, 11
    ROPES 31, 4, 27, 1             ; (and in the 4 lines above row 0)
    jsr book_open               ; the guest book, open where the name goes
    ldx #(11*32 + 2)
    A16
    lda #$0C1C                  ; 28 x 12
    sta tmp1
    A8
    lda #($20 | (TP_ORANGE << 2))
    jsl txt_box
    jsr draw_grid
    jsr draw_name
    ldx #(23*32 + 2)
    A16
    lda #$031C                  ; the buttons, on a strip of their own
    sta tmp1
    A8
    lda #($20 | (TP_ORANGE << 2))
    jsl txt_box
    jsr name_hint
    stz r_btmr
    ; fade in from inside the loop: the grid takes input from its first
    ; visible frame (pad_new is edge-triggered, so an A still held from the
    ; previous screen types nothing)
    stz inidisp_sh
@loop:
    jsl wait_frame
    jsr q_take                  ; taps from the way in, one per frame
    jsr fade_step
    jsl menu_backdrop_tick
    jsr pencil_draw
    lda r_btmr
    beq @bt0
    dec r_btmr
@bt0:
    A16
    lda pad_new
    bit #PAD_LEFT
    bne @left
    bit #PAD_RIGHT
    bne @right
    bit #PAD_UP
    bne @up
    bit #PAD_DOWN
    bne @down
    bit #PAD_A
    bne @press
    bit #PAD_B
    jne @del
    bit #PAD_START
    beq @none
    jmp @finish
@none:
    A8
    bra @loop
@left:
    A8
    lda r_cx
    bne @l1
    jsr row_width
@l1:
    dec a
    sta r_cx
    jmp @moved
@right:
    A8
    lda r_cx
    inc a
    pha
    jsr row_width
    sta tmp0
    pla
    cmp tmp0
    bcc @r1
    lda #$00
@r1:
    sta r_cx
    jmp @moved
@up:
    A8
    lda r_cy
    bne @u1
    lda #4
@u1:
    dec a
    sta r_cy
    jmp @fixcol
@down:
    A8
    lda r_cy
    inc a
    cmp #4
    bcc @d1
    lda #$00
@d1:
    sta r_cy
@fixcol:
    jsr row_width
    sta tmp0
    lda r_cx
    cmp tmp0
    bcc @moved
    lda tmp0
    dec a
    sta r_cx
@moved:
    SFX SFX_BLIP
    jsr draw_grid
    jmp @loop
@press:
    A8
    lda r_cy
    cmp #3
    beq @special
    ; char = grid_chars[cy*13 + cx]
    sta tmp0
    asl a
    asl a
    asl a
    asl a
    sec
    sbc tmp0
    sbc tmp0
    sbc tmp0                    ; cy * 13
    clc
    adc r_cx
    TAXB
    lda f:grid_chars,x
    jsr name_add
    jmp @loop
@special:
    lda r_cx
    beq @space
    cmp #1
    beq @delcell
    bra @finish8
@space:
    lda #' '
    jsr name_add
    jmp @loop
@delcell:
    ; the DEL cell only ever deletes
    lda r_len
    bne @dodel
    jmp @loop
@del:
    A8
    lda r_len
    bne @dodel
    ; B on a blank name backs out, unless it's the tail of a run of deletes
    lda r_btmr
    beq @cancel
    lda #20
    sta r_btmr
    jmp @loop
@cancel:
    stz r_qn
    SFX SFX_BACK
    jsl fade_out
    sec
    rts
@dodel:
    dec r_len
    lda #PEN_N
    sta r_pen
    sta r_rub
    lda r_len
    TAXB
    stz r_name,x
    lda #20
    sta r_btmr
    SFX SFX_BACK
    jsr draw_name
    jmp @loop
@finish:
    A8
@finish8:
    ; drop trailing spaces; a blank name becomes "PLAYER n"
@trim:
    lda r_len
    beq @blank
    dec a
    TAXB
    lda r_name,x
    cmp #' '
    bne @named
    stz r_name,x
    dec r_len
    bra @trim
@blank:
    ldx #$0000
@def:
    lda f:str_default,x
    sta r_name,x
    inx
    cpx #7
    bne @def
    lda num_players
    clc
    adc #'1'
    cmp #('9' + 1)
    bcc @one
    sbc #10                     ; PLAYER10-12
    pha
    lda #'1'
    sta r_name+6
    pla
@one:
    sta r_name+7
    stz r_name+8
@named:
    lda num_players
    jsl player_offset
    ldy #$0000
@copy:
    lda r_name,y
    sta players+PL_NAME,x
    inx
    iny
    cpy #9
    bne @copy
    ; a blank name went in as PLAYER n: the field itself stays blank, so B
    ; back from the sponsors finds it really empty (typing DAVE over a
    ; hidden PLAYER 1 once gave DAVEER 1)
    lda r_len
    bne @kept_name
    ldx #$0000
@wipe:
    stz r_name,x
    inx
    cpx #10
    bne @wipe
@kept_name:
    stz r_qn
    SFX SFX_SELECT
    jsl fade_out
    clc
    rts

reg_fade_out_far:
    jsr reg_fade_out_q
    rtl

; reg_fade_out_q: fade_out (17 frames) that keeps every press made on the
; way out, in order, for the name grid: a quick hand that types B, C (RIGHT
; A RIGHT A) before the grid is up gets "BC". Only fresh presses count
; (pad_new is edge-triggered), so the A that picked this screen, still held,
; types nothing.
reg_fade_out_q:
    stz r_qn
    lda #$0F
@l:
    sta inidisp_sh
    pha
    jsl wait_frame
    jsr q_pad
    pla
    dec a
    bpl @l
    lda #$80
    sta inidisp_sh
    jsl wait_frame
    jsr q_pad
    rts

; this frame's presses as one queue entry (0 = none):
; bits 0-3 d-pad, $10 START, $40 B, $80 A
reg_grid:
q_entry:
    lda pad_new+1
    and #$1F                    ; START + d-pad
    sta tmp0
    lda pad_new+1
    and #$80                    ; B -> $40
    lsr a
    ora tmp0
    sta tmp0
    lda pad_new
    and #$80                    ; A
    ora tmp0
    rts

; this frame's presses onto the back of the queue (a full queue drops them)
q_pad:
    jsr q_entry
    beq @x
    pha
    lda r_qn
    cmp #R_QMAX
    bcs @full
    TAXB
    pla
    sta r_q,x
    inc r_qn
    rts
@full:
    pla
@x:
    rts

; name grid, each frame. While presses from the way in are still queued,
; this frame's presses join the back of the queue and the oldest entry
; becomes this frame's press, so order is kept: RIGHT A RIGHT A types the
; letters one and two to the right even when they land mid-drain.
q_take:
    lda r_qn
    bne @queued
    rts
@queued:
    jsr q_pad
    ; this frame's press = the oldest entry
    lda r_q
    and #$80
    sta pad_new
    lda r_q
    and #$40
    asl a
    sta tmp0
    lda r_q
    and #$1F
    ora tmp0
    sta pad_new+1
    ldx #$0000
@sh:
    lda r_q+1,x
    sta r_q,x
    inx
    cpx #(R_QMAX - 1)
    bne @sh
    dec r_qn
    rts

; one step of a fade-in run from a screen's own loop
fade_step:
    lda inidisp_sh
    cmp #$0F
    bcs @x
    inc a
    sta inidisp_sh
@x:
    rts

; A = char
name_add:
    pha
    lda r_len
    cmp #8
    bcs @full
    bne @room
    lda 1,s                     ; no leading space
    cmp #' '
    bne @room
@full:
    pla
    SFX SFX_BACK
    rts
@room:
    TAXB
    pla
    sta r_name,x
    inc r_len
    lda #PEN_N
    sta r_pen
    stz r_rub
    SFX SFX_COIN
    jsr draw_name
    lda r_len                   ; that's all that fits: the hand goes to END
    cmp #8
    bne @more
    lda #3
    sta r_cy
    lda #2
    sta r_cx
    jsr draw_grid
@more:
    rts

; A = number of cells in the cursor's row
row_width:
    lda r_cy
    cmp #3
    beq @three
    lda #13
    rts
@three:
    lda #3
    rts

draw_name:
    ; big letters on the line in the book: the name so far. The one the pencil's still
    ; writing isn't there yet; the paper past the end is the book's own, so the pencil shows on it
    lda r_len
    sta r_cnt
    lda r_pen
    cmp #PEN_SHOW
    bcc @all
    lda r_rub
    bne @all
    lda r_len
    beq @all
    dec r_cnt
@all:
    ldx #$0000
@c:
    txa
    cmp r_cnt
    bcs @end
    lda r_name,x
    sta r_big,x
    inx
    cpx #8
    bne @c
@end:
    stz r_big,x
    A16
    ldx #((BOOK_ROW*32 + BOOK_COL)*2)
    lda #$0000
@clr:
    sta txt_map,x
    sta txt_map+64,x
    inx
    inx
    cpx #((BOOK_ROW*32 + BOOK_COL + 8)*2)
    bne @clr
    A8
    lda #$01
    sta txt_dirty
    LDPTR0 r_big
    ldx #(BOOK_ROW*32 + BOOK_COL)
    lda #($20 | (TP_PINK << 2))      ; (that palette is ink here)
    jsl txt_big
    ; what B does depends: with nothing typed it goes back
name_hint:
    lda #TXT_WIN
    sta txt_bg
    lda r_len
    beq @blank
    PRINTC 24, TP_GREY, str_name_hint
    bra @x
@blank:
    PRINTC 24, TP_GREY, str_name_hint2
@x:
    stz txt_bg
    rts

; ---- the guest book (tools/art_book.py)
BOOK_ROW = 7                    ; the name's cell, and the pixel its first letter starts on
BOOK_COL = 17
BOOK_LEFT = 7                   ; whoever has signed already: the last four
BOOK_LINES = 4
PENCIL_TILE = 256
.include "book.inc"
book_open:
    VLOAD (VRAM_BGTILES + BOOK_TILE*16), book_tiles, (BOOK_TILES*32)
    ldx #2048                   ; (no signs)
    stx tmp0
    ldx #$0000
    stx tmp1
    ldx #VRAM_BG1MAP
    jsl vram_fill
    VLOAD VRAM_BG1MAP, book_map, (14*64)
    VLOAD (VRAM_OBJTILES + PENCIL_TILE*16), book_pencil, 2048
    PLOAD 80, book_pal, 32
    PLOAD (TP_PINK*4), book_ink, 8
    PLOAD 144, book_pencil_pal, 32
    lda #$17
    sta tm_sh
    lda #$04                    ; (the boards' light isn't the book's)
    sta cgadsub_sh
    stz r_pen
    stz r_rub
    ; the last few to sign
    stz txt_bg
    lda num_players
    bne @some
    LDPTR0 str_nobody
    ldx #(6*32 + BOOK_LEFT)
    lda #($20 | (TP_PINK << 2))
    jsl txt_print
    rts
@some:
    sec
    sbc #BOOK_LINES
    bcs @from
    lda #$00
@from:
    sta tmp7                    ; who
    stz tmp7+1                  ; which line
@l:
    lda tmp7+1
    clc
    adc #6
    A16
    and #$00FF
    asl a
    asl a
    asl a
    asl a
    asl a
    clc
    adc #BOOK_LEFT
    tax
    A8
    lda #($20 | (TP_PINK << 2))
    sta tmp6
    lda tmp7
    jsl print_player_name
    inc tmp7+1
    inc tmp7
    lda tmp7
    cmp num_players
    bcc @l
    rts

; the pencil: its point where the next letter goes. It writes a stroke for a letter, turns round to rub one out,
; and otherwise waits
pencil_draw:
    jsl oam_clear
    lda r_len
    cmp #8
    bcc @at
    lda #8
@at:
    A16
    and #$00FF
    asl a
    asl a
    asl a
    clc
    adc #(BOOK_COL*8 - 2)       ; its point is at (3, 28)
    sta spr_x
    lda #(BOOK_ROW*8 + BOARD_DY + 14 - 28)
    sta spr_y
    A8
    ldx #PENCIL_TILE
    lda r_pen
    beq @wait
    dec r_pen
    pha
    cmp #PEN_SHOW
    bne @n
    ldx spr_x
    phx
    jsr draw_name
    plx
    stx spr_x
@n:
    pla
    ; a stroke: down, and back up, over the letter it has just done
    and #$0F
    sta pen_n
    asl a
    TAXB
    A16
    lda spr_x
    clc
    adc f:pen_dx,x
    and #$01FF
    sta spr_x
    A8
    lda pen_n
    TAXB
    lda f:pen_dy,x
    clc
    adc spr_y
    sta spr_y
    ldx #PENCIL_TILE
    lda r_rub
    beq @w
    ldx #(PENCIL_TILE + 8)
@w:
    lda r_pen
    and #$04
    beq @draw
    A16
    txa
    clc
    adc #4
    tax
    A8
    bra @draw
@wait:
    lda frame                   ; it hovers
    and #$20
    beq @draw
    dec spr_y
@draw:
    lda #$01
    sta spr_size
    lda #$32                    ; palette 1, in front of everything
    sta spr_attr
    stx spr_tile
    stz tmp0
@q:
    lda tmp0
    TAXB
    lda f:pen_t,x
    A16
    and #$00FF
    clc
    adc spr_tile
    pha
    lda spr_tile
    sta tmp1
    pla
    sta spr_tile
    A8
    jsl oam_put
    ldx tmp1
    stx spr_tile
    lda tmp0
    inc a
    sta tmp0
    cmp #$04
    beq @x
    and #$01                    ; along, or down and back
    beq @down
    A16
    lda spr_x
    clc
    adc #16
    sta spr_x
    A8
    bra @q
@down:
    A16
    lda spr_x
    sec
    sbc #16
    sta spr_x
    lda spr_y
    clc
    adc #16
    sta spr_y
    A8
    bra @q
@x:
    rts
pen_t:  .byte 0, 2, 32, 34
PEN_N = 14                      ; frames a stroke takes (counted down)
PEN_SHOW = 4                    ; ...and when the letter is done
pen_dx: .word 0, 0, .loword(-1), .loword(-2), .loword(-4), .loword(-5), .loword(-4), .loword(-2), .loword(-4), .loword(-6), .loword(-8), .loword(-8), .loword(-6), .loword(-3), 0, 0
pen_dy: .byte 0, 0, <-1, <-1, <-2, <-5, <-9, <-12, <-9, <-5, <-1, 0, <-2, <-3, 0, 0

; letter grid inside the window
draw_grid:
    lda #TXT_WIN
    sta txt_bg
    stz tmp6                    ; row
@row:
    lda tmp6
    cmp #3
    beq @specials
    stz tmp6+1                  ; col
@col:
    ; char
    lda tmp6
    sta tmp0
    asl a
    asl a
    asl a
    asl a
    sec
    sbc tmp0
    sbc tmp0
    sbc tmp0
    clc
    adc tmp6+1
    TAXB
    lda f:grid_chars,x
    sec
    sbc #32
    clc
    adc #TXT_WIN
    sta tmp2
    ; cell = (GRID_ROW0 + row*2)*32 + 4 + col*2
    jsr grid_cell
    lda tmp6
    cmp r_cy
    bne @plain
    lda tmp6+1
    cmp r_cx
    bne @plain
    lda #($20 | (TP_YELLOW << 2))
    bra @draw
@plain:
    lda #($20 | (TP_WHITE << 2))
@draw:
    pha
    jsl txt_char
    ; arrow cell to the left
    dex
    lda #(TXT_SPACE + TXT_WIN)
    sta tmp2
    pla
    cmp #($20 | (TP_YELLOW << 2))
    bne @na
    lda #(TXT_ARROW_R + TXT_WIN)
    sta tmp2
    lda #($20 | (TP_YELLOW << 2))
@na:
    jsr cell_char_x
    inc tmp6+1
    lda tmp6+1
    cmp #13
    bne @col
    inc tmp6
    bra @row
@specials:
    ldx #$0000
@sp:
    phx
    A16
    txa
    asl a
    tax
    lda f:special_labels,x
    sta ptr0
    lda f:special_cells,x
    tax
    A8
    lda #^special_labels
    sta ptr0+2
    lda 1,s
    cmp r_cx
    bne @spplain
    lda r_cy
    cmp #3
    bne @spplain
    lda #($20 | (TP_YELLOW << 2))
    bra @sppr
@spplain:
    lda #($20 | (TP_WHITE << 2))
@sppr:
    pha
    phx
    jsl txt_print
    plx
    pla
    ; arrow / blank before the label
    dex
    pha
    lda #(TXT_SPACE + TXT_WIN)
    sta tmp2
    pla
    cmp #($20 | (TP_YELLOW << 2))
    bne @spna
    lda #(TXT_ARROW_R + TXT_WIN)
    sta tmp2
    lda #($20 | (TP_YELLOW << 2))
@spna:
    jsr cell_char_x
    plx
    inx
    cpx #3
    bne @sp
    stz txt_bg
    rts

; X = grid cell index for (tmp6 row, tmp6+1 col)
grid_cell:
    A16
    lda tmp6
    and #$00FF
    asl a
    clc
    adc #GRID_ROW0
    asl a
    asl a
    asl a
    asl a
    asl a
    sta tmp0
    lda tmp6+1
    and #$00FF
    asl a
    clc
    adc #4
    clc
    adc tmp0
    tax
    A8
    rts

; txt_char at X (keeps X)
cell_char_x:
    phx
    jsl txt_char
    plx
    rts

grid_chars: .byte "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-'"
special_labels: .addr sl0, sl1, sl2
special_cells:  .word (20*32 + 6), (20*32 + 15), (20*32 + 23)
sl0: .byte "SPACE", 0
sl1: .byte "DEL", 0
sl2: .byte "END", 0
str_nobody:     .byte "BE FIRST", 0
str_default:    .byte "PLAYER "     ; + number: matches the "PLAYER n" heading
str_name_hint:  .byte "A ADD  B ERASE  START OK", 0
str_name_hint2: .byte "A ADD  B BACK   START OK", 0

; ------------------------------------------------------------------
; who are you: a big snapshot of whoever's picked, eight small heads a page beside it. Carry set = back to the name
W_HX = 104                      ; the first head, and from one to the next
W_HY = 48
W_DX = 32
W_DY = 32
W_TILE = 256                    ; the page's sprites
W_CURSOR = W_TILE + 128
who_select:
    jsl menu_setup_far
    ldx #.loword(-BOARD_DY)
    stx bg3y
    VLOAD (VRAM_BGTILES + WHO_FRAME_TILE*16), who_frame, WHO_FRAME
    VLOAD (VRAM_OBJTILES + W_CURSOR*16), who_cursor, 32
    PLOAD 64, who_frame_pal, 48
    ldx #1024                   ; (no signs)
    stx tmp0
    ldx #$0000
    stx tmp1
    ldx #VRAM_BG1MAP
    jsl vram_fill
    lda #$17
    sta tm_sh
    lda #$04                    ; (the snapshot has its own light)
    sta cgadsub_sh
    lda #$20                    ; no flannel inside the snapshot: the backdrop, a colour a line
    sta W12SEL
    lda #$02
    sta TMW
    lda #$03
    sta $4350
    lda #$21
    sta $4351
    ldx #.loword(who_scene_t)
    stx $4352
    lda #$01
    sta $4360
    lda #$26
    sta $4361
    ldx #.loword(who_window_t)
    stx $4362
    lda #^who_scene_t
    sta $4354
    sta $4364
    lda #$60
    ora hdma_sh
    sta hdma_sh
    ; whoever they were, or somebody nobody's taken: a different one each
    lda num_players
    sta tmp1
    jsl player_offset
    lda players+PL_WHO,x
    cmp #NUM_WHO
    bcc @kept
    lda num_players
    asl a
    asl a
    adc num_players
    cmp #NUM_WHO
    bcc @kept
@m:
    sbc #(NUM_WHO - 1)
    cmp #NUM_WHO
    bcs @m
@kept:
    jsl who_pick_free
    sta r_wh
    ; "KENJI, WHO ARE YOU?"
    lda num_players
    jsl player_offset
    ldy #$0000
@name:
    lda players+PL_NAME,x
    beq @named
    sta r_big,y
    inx
    iny
    cpy #8
    bne @name
@named:
    ldx #$0000
@rest:
    lda f:str_whoareyou,x
    sta r_big,y
    beq @plate
    inx
    iny
    bra @rest
@plate:
    LDPTR0 r_big
    ldx #$0000
    jsl txt_plate
    ROPES 3, 14, 27, 1
    ROPES 16, 14, 27, 2
    ldx #(4*32 + 12)            ; the heads' board; no priority where they stand
    A16
    lda #$0C12                  ; 18 x 12
    sta tmp1
    A8
    lda #($20 | (TP_ORANGE << 2))
    jsl txt_box
    ldx #(5*32 + 13)
    A16
    lda #$0910                  ; 16 x 9
    sta tmp1
    A8
    lda #(TXT_SPACE + TXT_WIN)
    sta tmp2
    lda #$00
    jsl txt_fill
    ldx #(18*32 + 1)
    A16
    lda #$081E                  ; 30 x 8
    sta tmp1
    A8
    lda #($20 | (TP_ORANGE << 2))
    jsl txt_box
    A16                         ; your name in ink on the snapshot's white strip
    lda #($06 | ($04 << 5) | ($07 << 10))
    sta pal_buf+58
    lda #($1F | ($1F << 5) | ($1D << 10))
    sta pal_buf+60
    A8
    lda num_players
    jsl player_offset
    ldy #$0000
@len:
    lda players+PL_NAME,x
    beq @long
    inx
    iny
    cpy #8
    bne @len
@long:
    tya
    eor #$FF
    sec
    adc #11                     ; centred in ten cells
    lsr a
    A16
    and #$00FF
    clc
    adc #(14*32 + 1)
    tax
    A8
    lda #($20 | (TP_PINK << 2))
    sta tmp6
    lda num_players
    jsl print_player_name
    lda #$FF
    sta r_wp
    stz r_wn
    jsr who_turn
    jsl fade_in
@loop:
    jsl wait_frame
    jsl menu_backdrop_tick
    jsr who_step
    jsr who_draw
    A16
    lda pad_new
    bit #PAD_LEFT
    bne @left
    bit #PAD_RIGHT
    bne @right
    bit #(PAD_UP | PAD_DOWN)
    bne @updown
    bit #PAD_L
    bne @prev
    bit #PAD_R
    bne @next
    bit #(PAD_A | PAD_START)
    jne @choose
    bit #PAD_B
    jne @back
    A8
    bra @loop
@left:                          ; off the end of a row: the same row, a page along
    A8
    lda r_wh
    and #$03
    beq @lpage
    dec r_wh
    bra @set
@lpage:
    lda r_wh
    clc
    adc #3
    sta r_wh
@prev:
    A8
    lda r_wh
    sec
    sbc #WHO_PAGE
    bcs @put
    adc #NUM_WHO
    bra @put
@right:
    A8
    lda r_wh
    and #$03
    cmp #$03
    beq @rpage
    inc r_wh
    bra @set
@rpage:
    lda r_wh
    sec
    sbc #3
    sta r_wh
@next:
    A8
    lda r_wh
    clc
    adc #WHO_PAGE
    cmp #NUM_WHO
    bcc @put
    sbc #NUM_WHO
@put:
    sta r_wh
    bra @set
@updown:
    A8
    lda r_wh
    eor #$04
    sta r_wh
@set:
    SFX SFX_BLIP
    jsr who_turn
    jmp @loop
@choose:
    A8
    lda r_wh
    jsr who_owner
    cmp #$FF
    beq @untaken
    SFX SFX_BACK
    jmp @loop
@untaken:
    lda num_players
    jsl player_offset
    lda r_wh
    sta players+PL_WHO,x
    SFX SFX_CHEER
@settle:                        ; (the page still coming in: let it)
    lda r_wn
    beq @cheer
    jsl wait_frame
    jsr who_step
    jsr who_draw
    bra @settle
@cheer:
    lda #$01
    jsr who_photo
    lda #26
    sta r_wt
@hop:
    jsl wait_frame
    jsl menu_backdrop_tick
    jsr who_draw
    dec r_wt
    bne @hop
    jsl fade_out
    clc
    rts
@back:
    A8
    SFX SFX_BACK
    jsl fade_out
    sec
    rts

; a new face: the page it's on if that's changed, then its snapshot and what the board says
who_turn:
    lda r_wh
    lsr a
    lsr a
    lsr a
    cmp r_wp
    beq @same
    sta r_wp
    lda #3                      ; two frames of heads, then the snapshot
    sta r_wn
    jsr who_info
    rts
@same:
    lda r_wn
    bne @x                      ; (the snapshot's still to come anyway)
    lda #$00
    jsr who_photo
@x:
    jmp who_info

; a frame's worth of a new page
who_step:
    lda r_wn
    beq @x
    dec r_wn
    beq @photo
    ; half the sheet: 4 KB a page
    lda r_wp
    A16
    and #$00FF
    xba
    asl a
    asl a
    asl a
    asl a
    clc
    adc #.loword(who_heads)
    sta ptr0
    lda #2048
    sta tmp0
    ldx #(VRAM_OBJTILES + W_TILE*16)
    A8
    lda r_wn
    cmp #2
    beq @first
    A16
    lda ptr0
    clc
    adc #2048
    sta ptr0
    A8
    ldx #(VRAM_OBJTILES + W_TILE*16 + 1024)
@first:
    lda #^who_heads
    sta ptr0+2
    lda #$80
    jsl dma_queue
@x:
    rts
@photo:
    jsr who_colours
    lda #$00
    ; fall through

; r_wh's snapshot: A = 0 as they are, 1 pleased
who_photo:
    sta tmp5
    lda r_wh
    sta WRDIVL
    stz WRDIVH
    lda #WHO_PER_BANK
    sta WRDIVB
    ldx #$0000
    nop
    nop
    nop
    nop
    lda RDDIVL
    TAXB
    lda f:who_port_bank,x
    sta ptr0+2
    ldx #$8000
    stx ptr0
    lda RDMPYL
    beq @at
    TAXB
    A16
@add:
    lda ptr0
    clc
    adc #WHO_PORT
    sta ptr0
    dex
    bne @add
    A8
@at:
    ldx ptr0
    phx
    lda tmp5
    beq @plain
    A16
    txa
    clc
    adc #WHO_TILES
    sta ptr0
    A8
@plain:
    ldx #WHO_TILES
    stx tmp0
    ldx #(VRAM_BGTILES + WHO_TILE*16)
    lda #$80
    jsl dma_queue
    plx
    lda tmp5
    bne @x
    A16
    txa
    clc
    adc #(WHO_TILES*2)
    sta ptr0
    lda #768
    sta tmp0
    A8
    ldx #(VRAM_BG1MAP + 4*32)
    lda #$80
    jsl dma_queue
    A16
    lda ptr0                    ; the two palettes after it
    clc
    adc #768
    sta ptr0
    ldy #$0000
@pal:
    lda [ptr0],y
    tyx
    sta pal_buf+64,x
    iny
    iny
    cpy #64
    bne @pal
    A8
    lda #$01
    sta pal_dirty
@x:
    rts

; the page's eight palettes: greyed for whoever's taken
who_colours:
    stz r_wt
@h:
    lda r_wp
    asl a
    asl a
    asl a
    ora r_wt
    pha
    jsr who_owner
    cmp #$FF
    beq @free
    pla
    A16
    and #$00FF
    clc
    adc #((who_dim - who_pals) / 32)
    bra @go
@free:
    pla
    A16
    and #$00FF
@go:
    asl a
    asl a
    asl a
    asl a
    asl a
    tax
    lda r_wt
    and #$0007
    asl a
    asl a
    asl a
    asl a
    asl a
    tay
    lda #16
    sta tmp3
@c:
    lda f:who_pals,x
    sta pal_buf+256,y
    inx
    inx
    iny
    iny
    dec tmp3
    bne @c
    A8
    inc r_wt
    lda r_wt
    cmp #WHO_PAGE
    bne @h
    lda #$01
    sta pal_dirty
    rts

; A = who -> A = the player who's them already, or $FF. Clobbers X, Y, tmp0
who_owner:
    sta tmp0
    ldx #$0000
    ldy #$0000
@p:
    tya
    cmp num_players
    bcs @none
    lda players+PL_WHO,x
    cmp tmp0
    beq @found
    A16
    txa
    clc
    adc #PL_SIZE
    tax
    A8
    iny
    bra @p
@found:
    tya
    rts
@none:
    lda #$FF
    rts

who_info:
    lda #TXT_WIN
    sta txt_bg
    ldx #(19*32 + 2)
    A16
    lda #$061C
    sta tmp1
    A8
    lda #(TXT_SPACE + TXT_WIN)
    sta tmp2
    lda #$20
    jsl txt_fill
    lda r_wh
    A16
    and #$00FF
    asl a
    tax
    phx
    lda f:who_names,x
    sta ptr0
    A8
    lda #^who_names
    sta ptr0+2
    ldx #(19*32 + 2)
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_big
    lda r_wh
    jsr who_owner
    cmp #$FF
    bne @taken
    plx
    A16
    lda f:who_tags,x
    sta ptr0
    A8
    lda #^who_tags
    sta ptr0+2
    ldx #(22*32 + 2)
    lda #($20 | (TP_WHITE << 2))
    jsl txt_print
    bra @hint
@taken:
    plx
    pha
    LDPTR0 str_taken
    ldx #(22*32 + 2)
    lda #($20 | (TP_RED << 2))
    jsl txt_print
    lda #($20 | (TP_RED << 2))
    sta tmp6
    pla
    ldx #(22*32 + 11)
    jsl print_player_name
@hint:
    LDPTR0 str_who_hint
    ldx #(24*32 + 2)
    lda #($20 | (TP_GREY << 2))
    jsl txt_print
    ; which page
    LDPTR0 str_who_page
    ldx #(14*32 + 18)
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_print
    lda r_wp
    clc
    adc #('1' - 32 + TXT_WIN)
    sta tmp2
    ldx #(14*32 + 20)
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_char
    stz txt_bg
    rts

; the heads, the picked one bobbing, and corners round it
who_draw:
    jsl oam_clear
    lda r_wn
    beq @go
    rts
@go:
    lda #$01
    sta spr_size
    stz r_wk
@h:
    jsr who_at
    lda r_wh
    and #(WHO_PAGE - 1)
    cmp r_wk
    bne @still
    lda frame
    lsr a
    lsr a
    lsr a
    and #$03
    TAXB
    lda f:who_bob,x
    A16
    and #$00FF
    eor #$FFFF
    sec
    adc spr_y
    sta spr_y
    A8
@still:
    lda r_wk                    ; tile = the page's sheet, two rows of four 32 x 32s
    and #$03
    asl a
    asl a
    sta tmp0
    lda r_wk
    and #$04
    asl a
    asl a
    asl a
    asl a
    ora tmp0
    A16
    and #$00FF
    clc
    adc #W_TILE
    sta spr_tile
    A8
    lda r_wk
    asl a
    ora #$30
    sta spr_attr
    jsl oam_put
    ldx #16
    jsr @right
    lda #2
    jsr @tile
    ldx #.loword(-16)
    jsr @right
    A16
    lda spr_y
    clc
    adc #16
    sta spr_y
    A8
    lda #30
    jsr @tile
    ldx #16
    jsr @right
    lda #2
    jsr @tile
    inc r_wk
    lda r_wk
    cmp #WHO_PAGE
    jne @h
    ; the corners, in the picked head's own black and white
    lda r_wh
    and #(WHO_PAGE - 1)
    sta r_wk
    jsr who_at
    stz spr_size
    ldx #W_CURSOR
    stx spr_tile
    lda frame
    lsr a
    lsr a
    lsr a
    lsr a
    and #$01
    A16
    and #$00FF
    sta tmp2
    lda spr_x
    sec
    sbc #2
    sbc tmp2
    sta spr_x
    lda spr_y
    sec
    sbc #3
    sbc tmp2
    sta spr_y
    lda tmp2
    asl a
    adc #28
    sta tmp2
    A8
    lda r_wk
    asl a
    ora #$30
    sta spr_attr
    jsl oam_put
    ldx tmp2
    jsr @right
    lda spr_attr
    ora #$40
    sta spr_attr
    jsl oam_put
    A16
    lda spr_y
    clc
    adc tmp2
    inc a
    sta spr_y
    A8
    lda spr_attr
    ora #$80
    sta spr_attr
    jsl oam_put
    A16
    lda spr_x
    sec
    sbc tmp2
    sta spr_x
    A8
    lda spr_attr
    and #$BF
    sta spr_attr
    jsl oam_put
    rts
@tile:
    A16
    and #$00FF
    clc
    adc spr_tile
    sta spr_tile
    A8
    jsl oam_put
    rts
@right:
    A16
    txa
    clc
    adc spr_x
    sta spr_x
    A8
    rts
; r_wk's place on the board
who_at:
    lda r_wk
    and #$03
    sta WRMPYA
    lda #W_DX
    sta WRMPYB
    nop
    nop
    nop
    lda #W_HX
    clc
    adc RDMPYL
    sta spr_x
    stz spr_x+1
    lda r_wk
    lsr a
    lsr a
    beq @top
    lda #W_DY
@top:
    clc
    adc #(W_HY - 2)
    sta spr_y
    stz spr_y+1
    rts
who_bob: .byte 0, 1, 2, 1
str_whoareyou: .byte ", WHO ARE YOU?", 0
str_who_hint:  .byte "A THAT'S ME   L R MORE", 0
str_who_page:  .byte TXT_ARROW_L+32, "  /3 ", TXT_ARROW_R+32, 0

; ------------------------------------------------------------------
; sponsor select: carry set = back to the name
sponsor_select:
    jsl menu_setup_far
    ldx #.loword(-BOARD_DY)      ; the whole screen a little lower: its top board starts on row 0
    stx bg3y
    jsl cast_load
    lda #$17
    sta tm_sh                   ; badges on
    ; every sign has 15 colours of its own: HDMA rewrites the palettes the
    ; row above is done with (channels 5 and 6, two bytes each to $2121/$2122)
    lda #$03
    sta $4350
    sta $4360
    lda #$21
    sta $4351
    sta $4361
    ldx #.loword(sign_hdma0)
    stx $4352
    ldx #.loword(sign_hdma1)
    stx $4362
    lda #^sign_hdma0
    sta $4354
    lda #^sign_hdma1
    sta $4364
    lda #$60
    ora hdma_sh
    sta hdma_sh
    lda num_players
    jsl player_offset
    lda players+PL_SPONSOR,x
    cmp #NUM_SPONSORS
    bcc @have
    lda #$00
@have:
    sta r_sp
    lda num_players             ; the tenth to the twelfth share: a different one each
    cmp #NUM_SPONSORS
    bcc @own
    sbc #NUM_SPONSORS
    sta r_sp
@own:
    ; one jersey per sponsor: start on the first one nobody wears
    lda r_sp
    jsr sp_owner
    cmp #$FF
    beq @free
    stz r_sp
@find:
    lda r_sp
    jsr sp_owner
    cmp #$FF
    beq @free
    inc r_sp
    bra @find
@free:
    jsr set_sponsor
    ; "KENJI, PICK A SPONSOR" on a nameplate
    lda num_players
    jsl player_offset
    ldy #$0000
@name:
    lda players+PL_NAME,x
    beq @named
    sta r_big,y
    inx
    iny
    cpy #8
    bne @name
@named:
    ldx #$0000
@rest:
    lda f:str_choose,x
    sta r_big,y
    beq @plate
    inx
    iny
    bra @rest
@plate:
    LDPTR0 r_big
    ldx #$0000
    jsl txt_plate
    ; the info box, with your athlete standing in its right end
    ldx #(19*32 + 1)
    A16
    lda #$081E
    sta tmp1
    A8
    lda #($20 | (TP_ORANGE << 2))
    jsl txt_box
    ; the athlete's cells: window tiles WITHOUT the priority bit, so he
    ; stands in front of them (BG3 priority tiles cover every sprite)
    ldx #(20*32 + SP_ATH_COL)
    A16
    lda #$0604                  ; 4 x 6
    sta tmp1
    A8
    lda #(TXT_SPACE + TXT_WIN)
    sta tmp2
    lda #$00
    jsl txt_fill
    jsr draw_taken_tags
    jsr draw_sponsor_info
    jsl fade_in
@loop:
    jsl wait_frame
    jsl oam_clear
    jsr draw_sponsor_cursor
    jsr draw_athlete
    A16
    lda pad_new
    bit #PAD_LEFT
    bne @left
    bit #PAD_RIGHT
    bne @right
    bit #PAD_UP
    bne @up
    bit #PAD_DOWN
    bne @down
    bit #(PAD_A | PAD_START)
    bne @choose
    bit #PAD_B
    bne @back
    A8
    bra @loop
@left:
    A8
    lda r_sp
    dec a
    bpl @set
    lda #(NUM_SPONSORS - 1)
    bra @set
@right:
    A8
    lda r_sp
    inc a
    cmp #NUM_SPONSORS
    bcc @set
    lda #$00
    bra @set
@up:
    A8
    lda r_sp
    sec
    sbc #3
    bpl @set
    clc
    adc #NUM_SPONSORS
    bra @set
@down:
    A8
    lda r_sp
    clc
    adc #3
    cmp #NUM_SPONSORS
    bcc @set
    sec
    sbc #NUM_SPONSORS
@set:
    sta r_sp
    SFX SFX_BLIP
    jsr set_sponsor
    jsr draw_sponsor_info
    bra @loop
@choose:
    A8
    lda r_sp
    jsr sp_owner
    cmp #$FF
    beq @untaken
    SFX SFX_BACK
    jmp @loop
@untaken:
    SFX SFX_CHEER
    ldx #20
    jsl wait_frames
    jsl fade_out
    clc
    rts
@back:
    A8
    SFX SFX_BACK
    jsl fade_out
    sec
    rts

set_sponsor:
    lda num_players
    jsl player_offset
    lda r_sp
    sta players+PL_SPONSOR,x
    lda num_players
    ldy #$0000
    jsl stand_palette
    rts

draw_sponsor_info:
    lda #TXT_WIN
    sta txt_bg
    ; clear the two lines, short of the athlete's cells
    ldx #(21*32 + 2)
    A16
    lda #($0400 | (SP_ATH_COL - 2))
    sta tmp1
    A8
    lda #(TXT_SPACE + TXT_WIN)
    sta tmp2
    lda #$20
    jsl txt_fill
    lda r_sp
    A16
    and #$00FF
    asl a
    tax
    lda f:sponsor_names,x
    sta ptr0
    A8
    lda #^sponsor_names
    sta ptr0+2
    ldx #(21*32 + 2)
    lda #($20 | (TP_YELLOW << 2))
    jsl txt_big
    lda r_sp
    jsr sp_owner
    cmp #$FF
    bne @taken
    lda r_sp
    A16
    and #$00FF
    asl a
    tax
    lda f:sponsor_tags,x
    sta ptr0
    A8
    lda #^sponsor_tags
    sta ptr0+2
    ldx #(24*32 + 2)
    lda #($20 | (TP_WHITE << 2))
    jsl txt_print
    stz txt_bg
    rts
@taken:
    pha
    LDPTR0 str_taken
    ldx #(24*32 + 2)
    lda #($20 | (TP_RED << 2))
    jsl txt_print
    lda #($20 | (TP_RED << 2))
    sta tmp6
    pla
    ldx #(24*32 + 11)
    jsl print_player_name
    stz txt_bg
    rts

; A = sponsor -> A = the player already wearing it, or $FF
; (only players already signed up count; clobbers X, Y, tmp0). Once every
; sponsor has someone, nothing counts as taken: players 10-12 share.
sp_owner:
    sta tmp0
    lda num_players
    cmp #NUM_SPONSORS
    bcs @none
    ldx #$0000
    ldy #$0000
@p:
    tya
    cmp num_players
    bcs @none
    lda players+PL_SPONSOR,x
    cmp tmp0
    beq @found
    A16
    txa
    clc
    adc #PL_SIZE
    tax
    A8
    iny
    bra @p
@found:
    tya
    rts
@none:
    lda #$FF
    rts

; a name plate over every badge that's already taken
draw_taken_tags:
    lda num_players
    cmp #NUM_SPONSORS
    bcc @some
    rts                         ; all taken: share any of them
@some:
    lda #TXT_WIN
    sta txt_bg
    stz tmp7
@tag:
    lda tmp7
    cmp num_players
    jcs @done
    jsl player_offset
    lda players+PL_SPONSOR,x
    cmp #NUM_SPONSORS
    jcs @skip
    ; cell = (badge_y/8)*32 + badge_x/8
    TAXB
    lda f:sp_row,x
    pha
    lda f:sp_col,x
    TAXB
    lda f:badge_x,x
    lsr a
    lsr a
    lsr a
    sta tmp5
    stz tmp5+1
    pla
    TAXB
    lda f:badge_y,x
    lsr a
    lsr a
    lsr a
    A16
    and #$00FF
    asl a
    asl a
    asl a
    asl a
    asl a
    clc
    adc tmp5
    clc
    adc #32
    sta tmp5                    ; the name row
    tax
    lda #$020A                  ; 10 x 2: a strip of tape across the sign
    sta tmp1
    A8
    lda #(TXT_SPACE + TXT_WIN)
    sta tmp2
    lda #$20
    jsl txt_fill
    ; name, centred in the 10 cells
    lda tmp7
    jsl player_offset
    ldy #$0000
@len:
    lda players+PL_NAME,x
    beq @got
    inx
    iny
    cpy #8
    bne @len
@got:
    tya
    eor #$FF
    sec
    adc #10
    lsr a
    A16
    and #$00FF
    clc
    adc tmp5
    tax
    A8
    lda #($20 | (TP_YELLOW << 2))
    sta tmp6
    lda tmp7
    jsl print_player_name
    A16
    lda tmp5
    clc
    adc #(32 + 2)
    tax
    A8
    LDPTR0 str_taken1
    lda #($20 | (TP_GREY << 2))
    jsl txt_print
@skip:
    inc tmp7
    jmp @tag
@done:
    stz txt_bg
    rts

; corner brackets around the highlighted badge
draw_sponsor_cursor:
    lda r_sp
    TAXB
    lda f:sp_col,x
    pha
    lda f:sp_row,x
    TAXB
    lda f:badge_y,x
    sta tmp1
    stz tmp1+1
    pla
    TAXB
    lda f:badge_x,x
    sta tmp0
    stz tmp0+1
    ; pulse 0/1 px
    lda frame
    lsr a
    lsr a
    lsr a
    lsr a
    and #$01
    sta tmp2
    stz tmp2+1
    stz spr_size
    A16
    stz spr_tile
    ; top-left
    lda tmp0
    sec
    sbc #2
    sbc tmp2
    sta spr_x
    lda tmp1
    sec
    sbc #3
    sbc tmp2
    sta spr_y
    A8
    lda #$32                    ; palette 1, priority 3
    sta spr_attr
    jsl oam_put
    ; top-right
    A16
    lda tmp0
    clc
    adc #74
    adc tmp2
    sta spr_x
    A8
    lda #$72
    sta spr_attr
    jsl oam_put
    ; bottom-right
    A16
    lda tmp1
    clc
    adc #27
    adc tmp2
    sta spr_y
    A8
    lda #$F2
    sta spr_attr
    jsl oam_put
    ; bottom-left
    A16
    lda tmp0
    sec
    sbc #2
    sbc tmp2
    sta spr_x
    A8
    lda #$B2
    sta spr_attr
    jsl oam_put
    rts

; you, in the chosen colours, dancing in the right end of the info box
draw_athlete:
    ldx #((SP_ATH_COL + 2)*8)
    stx spr_x
    ldx #(206 + BOARD_DY)
    stx spr_y
    ldx #$0030
    stx tmp5
    ldx #$00FF
    lda num_players
    jsl cast_put
    rts

sp_col:  .byte 0,1,2, 0,1,2, 0,1,2
sp_row:  .byte 0,0,0, 1,1,1, 2,2,2
badge_x: .byte 8, 88, 168
badge_y: .byte 40, 80, 120
str_choose: .byte ", PICK A SPONSOR", 0
SP_ATH_COL  = 26                ; first of the athlete's four cells in the box
str_taken:  .byte "TAKEN BY", 0
str_taken1: .byte "TAKEN", 0

; ------------------------------------------------------------------
; roster_resume: B on the event picker. The competitors screen again with
; everyone still signed up; returns like register_players. (Kept last in
; the file: pt names screens by the nearest exported label before the PC.)
roster_resume:
    jmp reg_flow
