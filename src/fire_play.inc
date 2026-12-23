; SMOKE FOLLOWS YOU: you and your marshmallow. (Friends: fire_gang.inc.)

.macro DOWN1 v                  ; A16: count a word down to 0
    .local @z
    lda v
    beq @z
    dec v
@z:
.endmacro

f_update:
    lda txt_dirty
    sta txt_was
    jsr beat_tick
    A16
    lda g_state
    cmp #ST_END
    beq @clock
    lda g_time
    beq @out
    dec g_time
    bne @clock
@out:
    A8                          ; the fire's out
    lda #FAIL_NONE
    jsr finish
    A16
@clock:
    DOWN1 shake
    DOWN1 smr_t
    DOWN1 spl_t
    DOWN1 sing_t
    DOWN1 clap_t
    lda pf_t
    beq @s1
    dec pf_t
    lda pf_x
    clc
    adc pf_v
    sta pf_x
@s1:
    A8
    jsr idle_watch
    lda g_state
    asl a
    TAXB
    jsr (.loword(state_tab),x)
    jsr p_place
    jsr hand_place
    jsr mallow_follow
    jsr cough_tick
    jsr friends_tick
    jsr rabbit_tick
    jsr sparks_tick
    jsr fire_tick
    jsr say_tick
    jmp coach_tick

state_tab: .addr st_play, st_eat, st_fit, st_shout, st_blow, st_end, st_smore

; nobody's touched the pad for a while: somebody asks. Anything at all counts as an answer
; (either pad, any button, a pause); nothing does not, and you're asleep by the fire
idle_watch:
    lda g_state
    cmp #ST_END
    beq @x
    lda resumed
    A16
    and #$00FF
    ora pad
    ora pad_new
    beq @none
    stz p_idle
    A8
    lda p_wake
    beq @x
    stz p_wake
    SAY str_awake, TP_GREEN, 70
@x:
    rts
@none:
    .a16
    inc p_idle
    lda p_idle
    cmp #OKAY_AT
    beq @ask
    cmp #NAP_AT
    A8
    bcc @x
    lda #FAIL_OWN2
    jmp finish
@ask:
    A8
    lda #1
    sta p_wake
    SFX SFX_BLIP
    SAY str_okay, TP_CYAN, (NAP_AT-OKAY_AT)
    rts

; A = ev_fail: the turn is over, let it be seen
finish:
    sta g_quit
    lda #ST_END
    sta g_state
    ldx #$0000
    stx p_vel
    stx p_anim
    ldx #170
    stx g_timer
    lda g_quit
    beq @fin
    cmp #FAIL_OWN2
    beq @nap
    SAY str_out, TP_RED, 240
    SFX SFX_GROAN
    rts
@nap:
    SAY str_nap, TP_CYAN, 240
    rts
@fin:
    lda #1
    sta f_low
    SFX SFX_CHEER
    SAY str_fin, TP_YELLOW, 240
    ldy #170
    jmp all_happy

; ------------------------------------------------------------------
; walking. A press picks the way round that goes where the d-pad points; holding it
; keeps going that way, right round the ring.
walk_input:
    A16
    lda pad
    and #(PAD_LEFT|PAD_RIGHT|PAD_UP|PAD_DOWN)
    cmp p_dpad
    beq @same
    sta p_dpad
    jsr pick_way
@same:
    .a16
    lda p_dir
    beq @slow
    bmi @back
    lda p_vel
    clc
    adc #RUN_ACC
    bmi @tn
    cmp #RUN_MAX
    bcc @v
    lda #RUN_MAX
    bra @v
@tn:
    clc
    adc #RUN_DEC                ; turning on a heel
    bra @v
@back:
    lda p_vel
    sec
    sbc #RUN_ACC
    bpl @tp
    cmp #$10000-RUN_MAX
    bcs @v
    lda #$10000-RUN_MAX
    bra @v
@tp:
    sec
    sbc #RUN_DEC
    bra @v
@slow:
    lda p_vel
    beq @v
    bmi @sn
    sec
    sbc #RUN_DEC
    bpl @v
    lda #$0000
    bra @v
@sn:
    clc
    adc #RUN_DEC
    bmi @v
    lda #$0000
@v:
    sta p_vel
    clc
    adc p_ang
    sta p_ang
    lda p_vel
    bne @mv
    inc p_still
    A8
    rts
@mv:
    .a16
    stz p_still
    bpl @ab
    eor #$FFFF
    inc a
@ab:
    clc
    adc p_anim
    sta p_anim
    A8
    lda p_vel+1
    beq @x                      ; (not yet at a proper walk)
    lda frame                   ; footsteps
    and #$0F
    bne @x
    SFX SFX_STEP
@x:
    rts

; A16 = d-pad bits -> p_dir. Angle going up heads (-sin, cos) on screen: right at the
; back, down on the right, left at the front, up on the left.
pick_way:
    .a16
    tay
    beq @none
    lda p_ang
    xba
    and #$00FF
    sta tmp0
    tya
    and #(PAD_LEFT|PAD_RIGHT)
    beq @vert
    and #PAD_RIGHT
    beq @left
    lda tmp0
    cmp #$0080
    bcs @up
    bra @down
@left:
    lda tmp0
    cmp #$0080
    bcs @down
    bra @up
@vert:
    lda tmp0
    clc
    adc #$0040
    and #$00FF
    sta tmp0                    ; 0-127: the right half
    tya
    and #PAD_DOWN
    beq @north
    lda tmp0
    cmp #$0080
    bcc @up
    bra @down
@north:
    lda tmp0
    cmp #$0080
    bcc @down
@up:
    lda #$0001
    sta p_dir
    rts
@down:
    lda #$FFFF
    sta p_dir
    rts
@none:
    stz p_dir
    rts
    .a8

; feet, size and the way you face from p_ang
p_place:
    A16
    lda p_ang
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    tax
    lda a:geo_x,x
    and #$00FF
    sta p_x
    lda a:geo_y,x
    and #$00FF
    sta p_y
    ldy #$0000                  ; a little smaller further off
    cmp #175
    bcs @sz
    iny
    cmp #148
    bcs @sz
    iny
@sz:
    sty p_size
    lda p_vel
    beq @fire
    ldx p_ang                   ; walking: the way you're going
    cpx #$8000
    bcs @bk
    eor #$FFFF
@bk:
    asl a
    lda #$0000
    bcc @f
    lda #$0040
    bra @f
@fire:
    lda g_state
    cmp #ST_FIT
    beq @k
    lda p_x                     ; standing: the fire
    cmp #PIT_X+3
    bcs @lf
    cmp #PIT_X-3
    bcs @k                      ; (dead centre: as you were)
    lda #$0000
    bra @f
@lf:
    lda #$0040
@f:
    sta p_face
@k:
    A8
    rts

; the hand of the pose you're in
hand_place:
    lda p_size
    asl a
    TAXB
    lda p_pose
    cmp #F_NAP
    beq @nap
    clc
    adc a:me_base,x
@nap:
    TAXB
    A16
    lda a:hand_x,x
    and #$00FF
    ldy p_face
    beq @r
    eor #$FFFF
    inc a
@r:
    clc
    adc p_x
    sta h_x
    lda a:hand_y,x
    ora #$FF00
    clc
    adc p_y
    sta h_y
    A8
    rts

; the marshmallow swings after where it should be: over the rim while you roast, up off
; the stick's end the rest of the time
mallow_follow:
    A16
    lda m_stage                 ; on fire: up over your head with it
    and #$00FF
    cmp #$0004
    bcc @cool
    lda g_state
    bne @cool
    lda p_face
    beq @hr
    lda #$FFF4
    bra @hx
@hr:
    lda #$000C
@hx:
    clc
    adc p_x
    sta tmp0
    lda p_y
    sec
    sbc #60
    sta tmp1
    bra @go
@cool:
    lda m_hold
    cmp #$0004
    bcc @up
    lda p_vel
    bne @up
    lda g_state
    bne @up
    jsr roast_spot
    bra @go
@up:
    lda p_face
    beq @r
    lda h_x
    sec
    sbc #17
    bra @x
@r:
    lda h_x
    clc
    adc #17
@x:
    sta tmp0
    lda h_y
    sec
    sbc #13
    sta tmp1
@go:
    lda tmp0
    jsr x64
    sta tmp2
    lda tmp1
    jsr x64
    sta tmp3
    ; turned round: the hands bring it across, low, in front of you (never through your face)
    lda p_face
    cmp m_face
    beq @same
    sta m_face
    lda m_x
    sec
    sbc tmp2
    jsr quarter
    cmp #$8000
    ror a
    sta m_off
    lda #TURN_N
    sta m_turn
@same:
    lda m_turn
    beq @ease
    dec a
    sta m_turn
    asl a
    tax
    lda tmp2
    ldy a:turn_at,x
    beq @there
    clc
@part:
    adc m_off
    clc
    dey
    bne @part
@there:
    sta m_x
    lda m_stage                 ; (on fire it goes over the top)
    and #$00FF
    cmp #$0004
    beq @high
    lda a:turn_dip,x
@low:
    clc
    adc tmp3
    sta m_y
    A8
    rts
@high:
    .a16
    lda #$0000
    bra @low
@ease:
    .a16
    lda tmp2
    sec
    sbc m_x
    bpl @far
    eor #$FFFF
    inc a
@far:
    cmp #(72*64)                ; (the first frame of all)
    bcc @near
    lda tmp2
    sta m_x
    lda tmp3
    sta m_y
@near:
    lda tmp2
    sec
    sbc m_x
    jsr quarter
    adc m_x
    sta m_x
    lda tmp3
    sec
    sbc m_y
    jsr quarter
    adc m_y
    sta m_y
    A8
    rts
; a turn, by the frames left of it: how much of the way is still to go, in eighths, and how
; low it swings (10.6)
TURN_N = 6
turn_at:  .word 0, 1, 2, 4, 6, 7
turn_dip: .word 3*64, 8*64, 13*64, 15*64, 11*64, 5*64

; where it hangs for roasting -> tmp0, tmp1 (A16)
roast_spot:
    .a16
    lda p_ang
    xba
    and #$00FF
    tax
    lda a:geo_mn,x
    and #$00FF
    ldy p_face
    beq @r
    eor #$FFFF
    inc a
@r:
    sta tmp0
    lda a:geo_mx,x
    and #$00FF
    clc
    adc tmp0
    sta tmp0
    lda a:geo_my,x
    and #$00FF
    sta tmp1
    rts
x64:
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a
    rts
quarter:
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    clc
    rts
    .a8

; ------------------------------------------------------------------
st_play:
    jsr walk_input
    lda pad_new+1               ; B: the charm
    and #>PAD_B
    beq @nb
    jsr do_shout
    lda g_state
    beq @nb
    rts
@nb:
    lda pad_new                 ; X or Y: breath
    and #<PAD_X
    bne @bx
    lda pad_new+1
    and #>PAD_Y
    beq @nx
@bx:
    jsr do_blow
    lda g_state
    beq @nx
    rts
@nx:
    ldx m_none                  ; the next one on the stick
    beq @have
    dex
    stx m_none
    bne @pose
    SFX SFX_POP
    ldx #$0000
    stx m_t
    stx m_tf
    stx m_burn
    stx m_hold
    stz m_stage
    bra @pose
@have:
    lda pad
    and #<PAD_A
    beq @up
    stz m_keep
    ldx #$0000
    stx m_rel
    ldx m_hold
    inx
    beq @roast
    stx m_hold
@roast:
    jsr roast
    bra @pose
@up:
    lda resumed                 ; (a pause let go of it, not you: it waits for A again)
    beq @really
    lda m_hold
    ora m_hold+1
    beq @really
    lda #1
    sta m_keep
@really:
    ldx #$0000                  ; A is up: whatever has any colour on it gets eaten
    stx m_hold
    stz m_hot
    lda m_stage
    beq @pose
    cmp #4
    bne @let
    ldx m_rel                   ; (on fire: a moment to blow it out first)
    inx
    stx m_rel
    cpx #26
    bcs @eat
    jsr burn
    bra @pose
@let:
    lda m_keep
    bne @pose
@eat:
    jmp eat
@pose:
    ldx p_vel
    beq @stand
    lda p_anim+1
    lsr a
    lsr a
    and #$03
    sta p_pose
    rts
@stand:
    ldx clap_t
    beq @nc
    lda #F_YUM
    sta p_pose
    rts
@nc:
    lda frame
    lsr a
    lsr a
    lsr a
    lsr a
    ldx m_hold
    cpx #$0004
    bcc @idle
    and #$01
    clc
    adc #F_ROAST0
    sta p_pose
    rts
@idle:
    lsr a
    and #$01
    clc
    adc #F_IDLE0
    sta p_pose
    rts

; ---- roasting ----
; one frame over the fire: m_t climbs (the hot coals half as fast again)
roast:
    ldx p_vel
    bne @out
    ldx m_hold
    cpx #$0009                  ; the stick has to get there
    bcs @on
@out:
    stz m_hot
    lda m_stage
    cmp #4
    jeq burn
    rts
@on:
    lda p_ang+1
    sec
    sbc hot_ang+1
    bpl @a
    eor #$FF
    inc a
@a:
    ldx #$0000
    cmp #21
    bcs @h
    inx
@h:
    stx m_hot
    A16
    lda #ROAST
    cpx #$0000
    beq @r
    lda #ROAST_HOT
@r:
    clc
    adc m_tf
    sta m_tf
    A8
@step:
    lda m_tf+1
    beq @fx
    dec m_tf+1
    ldx m_t
    inx
    stx m_t
    jsr stage_check
    bra @step
@fx:
    lda m_stage
    cmp #4
    beq burn
    cmp #5
    beq @x
    cmp #2
    beq @x                      ; (golden has its own sound)
    lda frame                   ; it sizzles
    and #$1F
    bne @x
    SFX SFX_SIZZLE
@x:
    rts

; on fire: it won't last
burn:
    ldx m_burn
    inx
    stx m_burn
    cpx #(T_ASH-T_FLAME)
    bcc @x
    jsr drop
    SAY str_ash, TP_ORANGE, 70
@x:
    rts

; m_t just moved on: the stages, each with its sound
stage_check:
    ldx m_t
    cpx #T_TAN
    beq @tan
    cpx #T_GOLD
    beq @gold
    cpx #(T_GOLD+T_TICK)
    beq @count
    cpx #(T_GOLD+T_TICK*2)
    beq @count
    cpx #T_PERF
    beq @perf
    cpx #T_BROWN
    beq @brown
    cpx #T_FLAME
    beq @flame
@x:
    rts
@tan:
    lda #1
    sta m_stage
    KNOWS TIP_HOLD
@count:
    SFX SFX_TICK
    rts
@gold:
    lda #2
    sta m_stage
    SFX SFX_BLIP
    rts
@perf:
    SFX SFX_BELL
    rts
@brown:
    lda #3
    sta m_stage
    SFX SFX_BACK
    rts
@flame:
    lda m_stage
    cmp #5                      ; (blown out: it can't catch twice)
    beq @x
    lda #4
    sta m_stage
    ldx #$0000
    stx m_burn
    SFX SFX_WHOOSH
    ldx n_fire
    inx
    stx n_fire
    ldx #8
    stx shake
    SAY str_onfire, TP_RED, 60
    jmp burst

; it's in the dirt (or in ashes)
drop:
    A16
    stz m_hold
    stz m_hot
    stz chain
    lda #60
    sta m_none
    lda #150
    sta spl_t
    lda p_x
    clc
    adc #14
    ldx p_face
    beq @r
    sec
    sbc #28
@r:
    sta spl_x
    lda p_y
    sta spl_y
    lda #1
    sta hud_d
    A8
    stz m_stage
    SFX SFX_THUNK
    rts

; ---- eating ----
eat:
    ldx n_eaten
    inx
    stx n_eaten
    ; a golden one next to the crackers, when there's a cracker to be had
    lda m_stage
    cmp #2
    bne @plain
    ldx c_cd
    bne @plain
    lda fr_st+FR_C
    cmp #FS_COUGH
    beq @plain
    lda #234
    jsr near
    cmp #20
    bcs @plain
    jmp smore
@plain:
    lda m_stage
    cmp #1
    beq @tan
    cmp #2
    jeq @gold
    cmp #3
    beq @brown
    cmp #4
    beq @flame
    ldx #P_SAVED                ; blown out: a crust, and goo
    jsr base_pop
    SAY str_saved, TP_ORANGE, 70
    bra @nochain
@tan:
    ldx #P_TAN
    jsr base_pop
    SAY str_tan, TP_WHITE, 60
    bra @nochain
@brown:
    ldx #P_BROWN
    jsr base_pop
    SAY str_brown, TP_ORANGE, 60
    bra @nochain
@flame:
    ldx #P_FLAME
    jsr base_pop
    SAY str_crispy, TP_RED, 70
    SFX SFX_YELP
    jsr burst
@nochain:
    ldx #$0000
    stx chain
    bra @chew
@gold:
    jsr gold_worth
    jsr base_pop
@chew:
    ldx #ST_EAT
    stx g_state
    ldx #30
    stx g_timer
    lda #1
    sta hud_d
    SFX SFX_CHOMP
    rts

; a golden one: chain and PERFECT into the style; X = all of it, for the pop
gold_worth:
    ldx l_ang                   ; the same spot as the last one?
    beq @new
    ldy l_n
    iny
    lda p_ang+1
    sec
    sbc l_ang
    bpl :+
    eor #$FF
    inc a
:
    cmp #SPOT
    bcc @spot
@new:
    ldy #$0000
    lda p_ang+1
    sta l_ang
    lda #1
    sta l_ang+1
@spot:
    sty l_n
    A16
    lda #$0000                  ; (no streak for sitting tight)
    cpy #$0000
    bne @c
    lda chain
    cmp #4
    bcc @c
    lda #4
@c:
    asl a                       ; x P_CHAIN (40 = 32 + 8)
    asl a
    asl a
    sta tmp1
    asl a
    asl a
    adc tmp1
    pha
    clc
    adc st_sty+STY_CHAIN
    sta st_sty+STY_CHAIN
    inc chain
    lda m_t
    cmp #T_PERF
    bcc @g
    cmp #T_PERFE
    bcs @g
    inc n_perf
    lda #P_PERF                 ; half of it, a quarter, an eighth ...
    ldy l_n
    beq @full
@half:
    lsr a
    dey
    bne @half
@full:
    pha
    clc
    adc st_sty+STY_PERF
    sta st_sty+STY_PERF
    pla
    clc
    adc #P_GOLD
    adc $01,s
    sta $01,s
    A8
    KNOWS TIP_GOLD|TIP_PERF
    ldx #.loword(str_perfect)
    ldy l_n
    beq :+
    ldx #.loword(str_spot)
:
    stx ptr0
    ldx #70
    ldy #TP_YELLOW
    jsr say_gold
    SFX SFX_COIN
    jsr burst
    plx
    rts
@g:
    .a16
    pla
    clc
    adc #P_GOLD
    pha
    lda chain                   ; (1 and up)
    cmp #5
    bcc :+
    lda #5
:
    asl a
    tax
    lda a:goldens-2,x
    ldy l_n
    beq :+
    lda #.loword(str_spotg)
:
    sta ptr0
    A8
    KNOWS TIP_GOLD
    ldx #60
    ldy #TP_YELLOW
    jsr say_gold
    SFX SFX_SELECT
    plx
    rts

goldens: .addr str_golden, str_golden2, str_golden3, str_golden4, str_golden5

; X = points popped over your head; the base gets the marshmallow's own worth
base_pop:
    phx
    jsr pop_me
    plx
    lda m_stage
    cmp #2
    bne @o
    ldx #P_GOLD
@o:
    A16
    txa
    clc
    adc g_base
    sta g_base
    A8
    rts

; (a s'more has a word of its own, and one a frame is plenty)
say_gold:
    lda smr_t
    bne :+
    jmp say
:
    rts

smore:
    ldx #48
    stx smr_t
    jsr gold_worth
    A16
    lda st_sty+STY_CAMP
    clc
    adc #P_SMORE
    sta st_sty+STY_CAMP
    txa
    clc
    adc #P_SMORE
    tax
    A8
    jsr base_pop
    SAY str_smore, TP_PINK, 100
    jsl trick_seen
    SFX SFX_CHEER
    ldx #ST_SMORE
    stx g_state
    ldx #48
    stx g_timer
    ldx #840                    ; it takes a while to find the next cracker
    stx c_cd
    ldx #FS_HAPPY
    stx fr_st+FR_C
    ldx #90
    stx fr_t+FR_C
    ldx #T_HEART
    stx fr_bub+FR_C
    ldx #80
    stx fr_bt+FR_C
    lda #1
    sta hud_d
    rts

st_eat:
    A16
    stz p_vel
    lda pad
    and #(PAD_LEFT|PAD_RIGHT|PAD_UP|PAD_DOWN)
    beq @s
    lda g_timer                 ; you can chew and walk
    cmp #20
    bcs @s
    lda #1
    sta g_timer
@s:
    dec g_timer
    bne @p
    jsr back_to_play
    lda #14
    sta m_none
    A8
    rts
@p:
    .a16
    lda g_timer
    ldx #F_EAT0
    cmp #20
    bcs @s1
    and #$0004
    bne @s1
    inx
@s1:
    stx p_pose
    A8
    rts

st_smore:
    A16
    stz p_vel
    lda #F_YUM
    sta p_pose
    dec g_timer
    bne @x
    jsr back_to_play
    lda #14
    sta m_none
@x:
    A8
    rts

back_to_play:
    .a16
    stz g_state
    stz m_hold
    stz p_dpad                  ; a d-pad still held counts as a new press
    stz p_dir
    rts
    .a8

; ---- I HATE WHITE RABBITS! ----
do_shout:
    ldx p_shouts
    bne @go
    SAY str_hoarse, TP_GREY, 60
    SFX SFX_BACK
    rts
@go:
    dex
    stx p_shouts
    lda tips                    ; the first time: and now they can say what it does
    and #TIP_RAB
    bne @told
    lda #2
    sta co_rab
@told:
    KNOWS TIP_RAB
    jsr rab_show
    ldx #ST_SHOUT
    stx g_state
    ldx #34
    stx g_timer
    ldx #$0000
    stx p_vel
    stx m_hold
    lda p_shouts
    beq @third
    SAY str_rabbits, TP_WHITE, 110
    bra @s
@third:
    SAY str_rabbits3, TP_PINK, 110
@s:
    SFX SFX_WHISTLE
    ; was it right on you? that's the way to use it
    A16
    lda s_ang
    sec
    sbc p_ang
    bpl @a
    eor #$FFFF
    inc a
@a:
    cmp #$1400
    bcs @far
    lda st_sty+STY_RABBIT
    clc
    adc #P_RABBIT
    sta st_sty+STY_RABBIT
    ldx #P_RABBIT
    A8
    jsr pop_me
    A16
@far:
    lda #210
    sta s_timer
    lda #60
    sta s_shove
    lda #8
    sta shake
    lda #1
    sta rab_t
    lda #PIT_X
    sta rab_x
    A8
    jsr smoke_off
    ldy #60
    jmp all_happy

; the smoke leaves you alone: straight across the fire
smoke_off:
    A16
    lda p_ang
    clc
    adc #$8000
    sta s_goal
    lda #SM_AWAY
    sta s_mode
    stz s_vel
    A8
    rts

st_shout:
    A16
    stz p_vel
    ldx #F_SHOUT0
    lda g_timer
    cmp #26
    bcs @p
    inx
@p:
    stx p_pose
    dec g_timer
    bne @x
    jsr back_to_play
@x:
    A8
    rts

; ---- X: blow, or clap with the guitar ----
do_blow:
    lda m_stage
    cmp #4
    bne @nf
    ldx m_none
    bne @nf
    lda #5                      ; saved!
    sta m_stage
    A16
    lda st_sty+STY_CAMP
    clc
    adc #P_BLOWN
    sta st_sty+STY_CAMP
    A8
    SAY str_blown, TP_CYAN, 70
    jsl trick_seen
    bra @puff
@nf:
    lda #150
    jsr near
    cmp #20
    bcc clap
@puff:
    ldx #ST_BLOW
    stx g_state
    ldx #16
    stx g_timer
    SFX SFX_WHOOSH
    jmp breath

st_blow:
    A16
    stz p_vel
    lda #F_BLOW
    sta p_pose
    dec g_timer
    bne @x
    stz g_state
@x:
    A8
    rts

; on the beat, four in a row: everybody knows this one
clap:
    ldx sing_t
    bne @x
    ldx clap_t                  ; one a beat
    bne @x
    ldx #12
    stx clap_t
    ldx bt_age
    cpx #7
    bcc @on
    A16
    lda bt_len
    sec
    sbc bt_age
    cmp #7
    A8
    bcc @on
    ldx #$0000
    stx clap_n
    SFX SFX_BACK
@x:
    rts
@on:
    SFX SFX_THWACK
    ldx clap_n
    inx
    stx clap_n
    cpx #4
    bcc @x
    ldx #$0000
    stx clap_n
    ldx #1200
    stx sing_t
    A16
    lda st_sty+STY_CAMP
    clc
    adc #P_SING
    sta st_sty+STY_CAMP
    lsr p_cough                 ; singing clears the pipes
    ldx #P_SING
    A8
    jsr pop_me
    SAY str_sing, TP_PINK, 110
    jsl trick_seen
    SFX SFX_CHEER
    ldx #$0000
@f:
    A16
    lda #T_NOTE
    sta fr_bub,x
    lda #140
    sta fr_bt,x
    A8
    inx
    inx
    cpx #8
    bne @f
    ldy #150
    jmp all_happy

; a puff of breath out of your face, wherever that is in the pose you're in
breath:
    A16
    lda #16
    sta pf_t
    lda sl_want
    asl a
    tax
    lda a:me_pin,x
    ldy p_face
    beq :+
    lda a:me_nip,x
:
    pha
    xba
    ora #$FF00
    clc
    adc p_y
    sec
    sbc #11
    sta pf_y
    pla
    and #$00FF                  ; how far forward your neck is, -8 to 8 (mirrored if you are)
    eor #$0080
    clc
    adc p_x
    ldx #$FFFF
    cpy #$0000
    bne @l
    ldx #$0001
    clc
    adc #28
@l:
    sec
    sbc #(128+22)
    sta pf_x
    stx pf_v
    A8
    rts

; ---- the end of the night ----
st_end:
    A16
    stz p_vel
    stz m_hold
    A8
    ldx #F_NAP
    lda g_quit
    beq @fin
    cmp #FAIL_OWN2
    beq @nap
    ldy g_timer                 ; coughed out: doubled up, then down
    cpy #100
    bcc @sit
    ldx #F_COUGH1
    lda frame
    and #$08
    beq @set
    ldx #F_COUGH0
    bra @set
@sit:
    lda frame
    and #$1F
    bne @set
    phx
    jsr tear
    plx
    bra @set
@nap:
    lda #FS_HAPPY
    sta fr_st+FR_L
    lda #40
    sta fr_t+FR_L
    bra @set
@fin:
    ldx #F_YUM
    ldy g_timer
    cpy #110
    bcs @set
    ldx #F_IDLE0
@set:
    stx p_pose
    lda pad_new                 ; seen enough? (the smoke still gets its second to clear)
    and #<PAD_A
    beq @on
    ldx g_timer
    cpx #(170-50)
    bcs @on
    cpx #(SMOKE_GONE+2)
    bcc @on
    ldx #(SMOKE_GONE+1)
    stx g_timer
@on:
    ldx g_timer
    dex
    stx g_timer
    bne @x
    lda #1
    sta g_done
@x:
    rts

; ------------------------------------------------------------------
; smoke in the face
COUGH_IN  = $01B0               ; 8.8 a frame, of 255
COUGH_BAD = $0290
cough_tick:
    lda g_state
    cmp #ST_END
    beq @x
    cmp #ST_FIT
    beq @x
    cmp #ST_SHOUT               ; (a good shout clears the lungs)
    beq @clear
    lda p_smoke
    cmp #SMK_IN
    bcc @clear
    A16
    lda #COUGH_IN
    ldx p_smoke
    cpx #SMK_BAD
    bcc @add
    lda #COUGH_BAD
@add:
    ldx g_time                  ; the first fourteen seconds are for finding out: half as fast
    cpx #(TIME_LIMIT - 14*60)
    bcs @half
    ldx p_hearts                ; and you get used to it: three quarters with two hearts left,
    cpx #HEARTS                 ; half with one, so the last one's worth hanging on to
    bcs @rate
    cpx #2
    bcc @half
    sta tmp0
    lsr a
    lsr a
    eor #$FFFF
    sec
    adc tmp0
    bra @rate
@half:
    lsr a
@rate:
    clc
    adc p_cough
    bcs @full
    cmp #$FF00
    bcs @full
    sta p_cough
    A8
    lda frame                   ; eyes and throat
    and #$1F
    bne @x
    jsr tear
    lda p_cough+1
    cmp #90
    bcc @x
    SFX SFX_COUGH
    jmp breath
@x:
    rts
@clear:
    A16
    lda p_cough
    sec
    sbc #$00B8
    bcs @s
    lda #$0000
@s:
    sta p_cough
    A8
    rts
@full:
    .a16
    lda #$FF00
    sta p_cough
    inc n_fits
    lda #FIT_LEN
    sta g_timer
    lda #8
    sta shake
    lda #200                    ; the smoke, having had its fun, drifts off
    sta s_timer
    lda #40
    sta s_shove
    lda #$0050
    ldx rng
    bpl @d
    lda #$FFB0
@d:
    sta p_drift
    lda #ST_FIT
    sta g_state
    lda #1
    sta hud_d
    A8
    jsr smoke_off
    ldx m_none
    bne @nm
    jsr drop
@nm:
    ldx #$0000
    stx m_hold
    stx chain
    jsr fit_cost
    SFX SFX_COUGH
    ldx p_hearts
    dex
    stx p_hearts
    bne @say
    lda #FAIL_OWN
    jmp finish
@say:
    SAY str_fit, TP_RED, 100
    ldy #90                     ; they're laughing with you
    jmp all_happy

; the n-th fit takes its FITS out of the style there is
fit_cost:
    A16
    lda g_pen
    eor #$FFFF
    inc a
    ldx #$0008
@s:
    clc
    adc st_sty,x
    dex
    dex
    bpl @s
    sta tmp0
    lda n_fits
    asl a
    tax
    lda a:fits-2,x
    cmp tmp0
    bcc @ok
    lda tmp0
@ok:
    tax
    beq @x
    clc
    adc g_pen
    sta g_pen
    A8
    lda #1
    sta pop_neg
    jmp pop_me
@x:
    A8
    rts
fits: .word FITS

; the fit: bent double, staggering, eyes streaming. Any button, over and over, gets it out
; of you sooner
FIT_PUMP = 6
st_fit:
    A16
    lda pad_new
    and #$FFFF^PAD_START
    beq @sit
    lda g_timer
    cmp #(FIT_PUMP+2)
    bcc @sit
    sec
    sbc #FIT_PUMP
    sta g_timer
    lda p_cough
    sec
    sbc #(FIT_PUMP*$01A0)
    sta p_cough
@sit:
    lda g_timer
    and #$0010
    beq @go
    lda p_drift
    clc
    adc p_ang
    sta p_ang
@go:
    stz p_vel
    lda g_timer
    lsr a
    lsr a
    lsr a
    and #$0003
    tax
    lda a:fit_pose,x
    and #$00FF
    sta p_pose
    lda p_cough                 ; the meter runs back down as you hack it up
    sec
    sbc #$01A0
    sta p_cough
    dec g_timer
    bne @fx
    jsr back_to_play
    lda #10
    sta m_none
    A8
    rts
@fx:
    A8
    lda g_timer
    and #$07
    bne @x
    jsr tear
    lda g_timer
    and #$1F
    bne @x
    SFX SFX_COUGH
    jmp breath
@x:
    rts
fit_pose: .byte F_COUGH0, F_COUGH1, F_COUGH2, F_COUGH1

; ------------------------------------------------------------------
; the result
f_score:
    A16
    stz tmp0
    ldx #$0008
@s:
    lda st_sty,x
    sta ev_style,x
    clc
    adc tmp0
    sta tmp0
    dex
    dex
    bpl @s
    lda g_base
    sta ev_break
    lda tmp0
    sta ev_break+2
    lda g_pen
    sta ev_break+4
    lda g_base
    clc
    adc tmp0
    sec
    sbc g_pen
    bcs @ok
    lda #$0000
@ok:
    cmp #10000
    bcc @ok2
    lda #9999
@ok2:
    sta ev_score
    lda n_eaten
    sta ev_stat
    lda n_perf
    sta ev_stat+2
    lda n_fits
    sta ev_stat+4
    lda n_fire
    sta ev_stat+6
    A8
    lda g_quit
    sta ev_fail
    rts

str_tan:      .byte "LUKEWARM. FINE.", 0
str_golden:   .byte "GOLDEN!", 0
str_golden2:  .byte "GOLDEN! TWO IN A ROW", 0
str_golden3:  .byte "GOLDEN! THREE IN A ROW", 0
str_golden4:  .byte "GOLDEN! FOUR IN A ROW", 0
str_golden5:  .byte "GOLDEN! THEY KEEP COMING", 0
str_perfect:  .byte "PERFECT!", 0
str_brown:    .byte "A BIT WELL DONE", 0
str_crispy:   .byte "EXTRA CRISPY", 0
str_saved:    .byte "CRUST OUTSIDE, GOO INSIDE", 0
str_onfire:   .byte "IT'S ON FIRE!", 0
str_ash:      .byte "ASHES TO ASHES", 0
str_blown:    .byte "PHEW! SAVED IT", 0
str_smore:    .byte "S'MORE!", 0
str_spot:     .byte "PERFECT! NEW SPOT PAYS MORE", 0
str_spotg:    .byte "GOLDEN! NEW SPOT PAYS MORE", 0
str_sing:     .byte "EVERYBODY KNOWS THIS ONE!", 0
str_smoked:   .byte "SMOKED A FRIEND!", 0
str_can:      .byte "A COLD ONE. AHHH.", 0
str_fit:      .byte "COUGHING FIT! MASH A BUTTON", 0
str_out:      .byte "THAT'S ENOUGH SMOKE", 0
str_nap:      .byte "ZZZ...", 0
str_fin:      .byte "THE FIRE'S OUT!", 0
str_rabbits:  .byte "I HATE WHITE RABBITS!", 0
str_rabbits3: .byte "WHITE RABBITS HATE ME TOO!", 0
str_hoarse:   .byte "TOO HOARSE TO SHOUT", 0
str_okay:     .byte "YOU OKAY, BUD?", 0
str_awake:    .byte "JUST RESTING MY EYES", 0
tip_hold:     .byte "STAND STILL, HOLD A TO ROAST", 0
tip_gold:     .byte "LET GO WHEN IT'S GOLDEN", 0
tip_smoke:    .byte "SMOKE! WALK ROUND THE FIRE", 0
tip_back:     .byte "IT FOLLOWED YOU! DOUBLE BACK", 0
tip_rab1:     .byte "PRESS B: SAY WHITE RABBITS", 0
tip_rab2:     .byte "AND THE SMOKE LEAVES. WHY?", 0
tip_rab3:     .byte "NOBODY KNOWS. IT'S SCIENCE.", 0
tip_hot:      .byte "HOT COALS ROAST FASTER!", 0
tip_perf:     .byte "LET GO AS THE SPARKS MEET", 0
