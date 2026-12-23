; POLAR DIVE: the rules. (ev_dive.s has the map of states and variables.)

; ------------------------------------------------------------------ a frame
update:
    A16
    inc turnt
    A8
    jsr pills
    A16
    lda gauge
    beq @ngg
    dec gauge
@ngg:
    lda kickt
    beq @nkk
    dec kickt
@nkk:
    lda lostt
    beq @nlo
    dec lostt
    bne @nlo
    A8
    ldx #(LOST_ROW*32)
    jsl txt_strip_off           ; (its edges too)
    A16
@nlo:
    lda flash
    beq @nf
    dec flash
@nf:
    lda cheer
    beq @nch
    dec cheer
@nch:
    lda honk
    beq @nh
    dec honk
@nh:
    lda cardt
    beq @ncd
    inc cardt
    cmp #104                    ; long enough: cards down
    bne @ncd
    lda cardd
    bne @ncd
    inc cardd
@ncd:
    lda cardd
    beq @ndn
    inc cardd
@ndn:
    lda ringt
    beq @nrg
    inc ringt
    cmp #50
    bcc @nrg
    stz ringt
@nrg:
    lda flingt
    beq @nfl
    dec flingt
@nfl:
    lda shake
    beq @ns
    dec shake
@ns:
    lda st                      ; the close-up's done: off the way it came, faster and faster
    cmp #ST_SWIM
    bcc @nfo
    lda acw+AC_FX
    cmp #FR_FACE0
    bcc @nfo
    cmp #FR_ICEHD
    bcs @nfo
    lda facex
    sec
    sbc facev
    sta facex
    lda facev
    clc
    adc #6
    sta facev
    lda facex
    bpl @nfo
    cmp #.loword(-33)
    bcs @nfo
    lda #FR_SPL0
    sta acw+AC_FX
@nfo:
    lda hitstop                 ; the world holds its breath
    beq @go
    dec hitstop
    A8
    rts
@go:
    inc s_t
    A8
    jsr parts_move
    jsr splash_step
    lda st
    asl a
    TAXB
    jmp (.loword(st_tab),x)
st_tab:
    .addr do_ground, do_crouch, do_air, do_splash, do_gasp, do_swim, do_climb, do_out, do_ice, do_bow, do_done
do_done:
    rts

LOST_ROW = 17
FRONT_UP = 34                   ; from the middle of front0 to the ground
; A = state
set_st:
    A16
    and #$00FF
    sta st
    stz s_t
    A8
    rts

; ready for the next dive, on the raft
new_dive:
    lda #ST_GROUND
    jsr set_st
    A16
    lda #(START_X*64)
    sta hx
    lda #(DECK_Y*64)
    sta hy
    lda #1
    sta heroq
    stz vx
    stz vy
    stz power
    stz moonw
    stz moon
    stz beer
    stz hop
    stz hopv
    stz face
    stz idle
    stz shove
    stz twist
    stz twists
    stz pk_t
    stz st_t
    stz ph_t
    stz tk_t
    stz mods
    stz photo
    stz netrot
    stz netrot+2
    stz shown
    stz ang
    stz spin
    stz omega
    stz cardt
    stz cardd
    stz soak
    stz snub
    stz repeat
    stz tapgap
    stz slips
    stz strokes
    stz thrash
    stz relq
    stz posep
    stz latch
    stz gauge
    stz nudge
    stz reacted
    stz enter
    lda #FR_RAFT0
    sta acw+AC_RAFT
    lda #FR_STAND0
    sta acw+AC_HERO
    A8
    rts

; ------------------------------------------------------------------ the raft
do_ground:
    A16
    lda enter                   ; back from the bank, the long way round
    beq @here
    lda hx
    clc
    adc #110
    sta hx
    bmi @in
    cmp #(START_X*64)
    bcs @inn
    lda pad_new
    and #PAD_A
    beq @in
@inn:
    lda #(START_X*64)
    sta hx
    stz enter
    stz s_t
@in:
    lda acs+AC_HERO
    cmp #FR_ICE
    beq @nyet
    lda #1
    sta heroq
@nyet:
    lda hx
    jsr asr6
    lsr a
    lsr a
    and #7
    clc
    adc #FR_RUN0
    sta acw+AC_HERO
    A8
    rts
@here:
    .a16
    lda turnt
    cmp #TURN_MAX
    bcc @light
    A8
    lda #2                      ; the sun went down
    ldx #.loword(tx_dusk)
    jmp walk_off
@light:
    .a16
    lda pad
    and #$FFF0
    bne @busy
    inc idle
    lda idle
    cmp #IDLE_MAX
    bcc @b2
    A8
    lda #4
    ldx #.loword(tx_idle)
    jmp walk_off
@busy:
    .a16
    stz idle
@b2:
    inc tapgap
    lda s_t
    cmp #WAIT_MAX
    bne @nsh
    lda #1
    sta shove                   ; right, that's it
    lda #40
    sta honk
    A8
    SFX SFX_GOOSE
    ldx #.loword(tx_goose)
    lda #TP_ORANGE
    ldy #50
    jsr say_now
    A16
@nsh:
    ; a bunny hop (A a mile from the edge): forward, always forward
    lda hopv
    ora hop
    beq @nohop
    lda hop
    clc
    adc hopv
    sta hop
    lda hopv
    sec
    sbc #16
    sta hopv
    lda hop
    beq @land
    bpl @hopon
@land:
    stz hop
    stz hopv
    A8
    SFX SFX_STEP
    A16
    bra @nohop
@hopon:
    lda hx
    clc
    adc #38
    sta hx
@nohop:
    ; the cooler: X
    lda pad_new
    and #PAD_X
    beq @nobeer
    lda beer
    bne @nobeer
    lda hx
    cmp #(56*64)
    bcs @nobeer
    lda #1
    sta beer
    A8
    SFX SFX_CAN
    ldx #.loword(tx_beer)
    lda #TP_YELLOW
    ldy #50
    jsr say_now
    jsl trick_seen
    A16
@nobeer:
    stz face
    lda shove
    bne @right
    lda pad
    and #PAD_RIGHT
    bne @right
    lda pad
    and #PAD_LEFT
    beq @coast
    ; strolling back to the cooler
    lda #HF
    sta face
    stz power
    stz moonw
    lda hx
    sec
    sbc #40
    cmp #(38*64)
    bcs @lx
    lda #(38*64)
@lx:
    sta hx
    jmp @walked
@coast:
    ldx #1                      ; between taps the stride carries; stop tapping and it doesn't.
    lda tapgap                  ; (five a second fills the bar, three keeps it where holding does)
    cmp #16
    bcc @c1
    ldx #3
@c1:
    stx tmp0
    lda power
    sec
    sbc tmp0
    bcs @c2
    lda #0
@c2:
    sta power
    jeq @stand
    bra @move
@right:
    lda pad_new
    and #PAD_RIGHT
    beq @held
    lda tapgap
    cmp #4
    bcc @held
    stz tapgap
    inc taps
    lda taps
    cmp #5
    bne @tpd
    A8
    lda #1
    jsr hint_done
    A16
@tpd:
    lda power                   ; every fresh tap is a longer stride
    clc
    adc #13
    cmp #96
    bcc @p1
    lda #96
@p1:
    sta power
    bra @move
@held:
    lda power
    cmp #48
    bcs @fade
    inc power
    bra @move
@fade:
    lda s_t
    lsr a
    bcc @move
    dec power
@move:
    ; 0.5 px/frame and up
    lda power
    asl a
    clc
    adc power
    lsr a
    lsr a
    clc
    adc #30
    sta vx
    lda pad
    and #PAD_Y                  ; the moonwalk: backwards, slower, worth it
    beq @fwd
    lda hop
    bne @fwd
    lda #HF
    sta face
    inc moonw
    lda moonw
    cmp #24
    bne @mm
    A8
    ldx #.loword(tx_moon)
    lda #TP_PINK
    ldy #40
    jsr say_now
    jsl trick_seen
    A16
    lda #1
    sta moon
@mm:
    lda vx
    lsr a
    lsr a
    eor #$FFFF
    sec
    adc vx
    sta vx
@fwd:
    lda hx
    clc
    adc vx
    sta hx
@walked:
    ; legs: a frame every 5 px, a footfall every half cycle
    lda hx
    ldx #0
@sd:
    sec
    sbc #(5*64)
    bcc @sg
    inx
    bra @sd
@sg:
    txa
    and #7
    sta tmp0
    lda moonw
    beq @nrv
    lda pad
    and #PAD_Y
    beq @nrv
    lda #7                      ; (backwards)
    sec
    sbc tmp0
    sta tmp0
@nrv:
    lda tmp0
    clc
    adc #FR_RUN0
    sta acw+AC_HERO
    lda tmp0
    cmp stepk
    beq @ns
    sta stepk
    cmp #0
    beq @foot
    cmp #4
    bne @ns
@foot:
    lda hop
    bne @ns
    A8
    SFX SFX_STEP
    jsr spray_feet
    A16
@ns:
    bra @edge
@stand:
    lda flingt                  ; the towel's just gone: arms out, about turn
    beq @idle
    ldx #FR_DOFF0
    cmp #FLING_N-3
    bcs @turn
    ldx #FR_FRONT0
    cmp #FLING_N-6
    bcs @turn
@idle:
    lda frame
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    and #1
    clc
    adc #FR_STAND0
    tax
@turn:
    stx acw+AC_HERO
@edge:
    lda hop
    beq @nohf
    lda #FR_SPRING
    sta acw+AC_HERO
@nohf:
    lda flingt
    cmp #FLING_N+1
    bcc @noto
    lda #FR_TROT1
    sta acw+AC_HERO
@noto:
    lda #(DECK_Y*64)
    sec
    sbc hop
    ldx acw+AC_HERO             ; (that one's held by the middle)
    cpx #FR_FRONT0
    bne @hy
    sbc #(FRONT_UP*64)          ; (carry's set)
@hy:
    sta hy
    lda pad_new
    and #PAD_A
    beq @noa
    lda shove
    bne @noa
    lda hop
    bne @noa
    lda hx
    cmp #((EDGE_X-30)*64)
    bcc @dohop
    A8
    jmp launch
@dohop:
    .a16
    lda #150
    sta hopv
    lda #1
    sta hop
    A8
    SFX SFX_BLIP
    A16
@noa:
    lda hx
    cmp #(FALL_X*64)
    bcc @on
    A8
    jmp topple
@on:
    .a16
    ; the raft leans under a runner
    ldx #FR_RAFT0
    cmp #(88*64)
    bcc @lv
    ldx #FR_RAFT1
@lv:
    stx acw+AC_RAFT
    A8
    ; what to do next, for beginners. Most of the way along it's always A; before
    ; that, A for whoever ran off the end last time, the green for whoever landed
    ; flat, and the run itself
    ldy #2
    lda fell
    bne @coach
    lda lesson
    beq @nles
    ldx hx
    cpx #(TELL_X*64)
    bcc @green
    lda hintd
    and #2
    beq @coach
@green:
    ldy #4
    bra @coach
@nles:
    ldx hx
    cpx #(TELL_X*64)
    bcs @coach
    lda hintd
    lsr a
    bcs @coach
    dey
@coach:
    tya
    cmp #2                      ; still only holding RIGHT: he hasn't got the hang of it
    bne @cs
    ldx taps
    cpx #5
    bcs @cs
    ldx hx
    cpx #(TELL_X*64)
    bcs @tell
@cs:
    jmp coach_set
@tell:
    jmp coach_go

; A at the edge: how close was it?
launch:
    A16
    stz fell
    lda #0
    ldx hx
    cpx #((EDGE_X-14)*64)
    bcc @q
    inc a
    cpx #((EDGE_X-6)*64)
    bcc @q
    inc a
@q:
    sta edgeq
    tax
    beq @nlearn
    phx
    A8
    lda #1                      ; (whoever got here can run)
    jsr hint_done
    lda #2
    jsr hint_done
    A16
    plx
@nlearn:
    lda hx
    cmp #(EDGE_X*64)
    bcc @nx
    lda #(EDGE_X*64)
    sta hx
@nx:
    lda #FR_CROUCH
    sta acw+AC_HERO
    lda #FR_RAFT1
    cpx #0
    beq @r
    lda #FR_RAFT2
@r:
    sta acw+AC_RAFT
    stz face
    A8
    SFX SFX_THUNK
    lda #ST_CROUCH
    jmp set_st

; ran out of raft
topple:
    A16
    lda #3
    sta edgeq
    lda #.loword(-70)
    sta vy
    lda #34
    sta vx
    lda #760
    sta spin
    lda #FR_RAFT1
    sta acw+AC_RAFT
    lda #((DECK_Y-26)*64)
    sta hy
    lda #1                      ; next time the sign says it from the start,
    sta fell                    ; whatever he knew before
    lda hintd
    and #.loword(~2)
    sta hintd
    A8
    SFX SFX_YELP
    ldx #.loword(tx_topple)
    lda #TP_RED
    ldy #40
    jsr say_now
    jmp to_air

; the raft tips, takes it all, and gives it back
do_crouch:
    A16
    lda #(DECK_Y*64 + 6*64)
    sta hy
    lda s_t
    cmp #8
    bcs @up
    A8
    rts
@up:
    .a16
    ; up: 214 + stride x 0.9 + timing
    lda power
    asl a
    asl a
    asl a
    sec
    sbc power
    lsr a
    lsr a
    lsr a
    clc
    adc #214
    ldx edgeq
    beq @e0
    clc
    adc #30
    cpx #1
    beq @e0
    clc
    adc #28
@e0:
    eor #$FFFF
    inc a
    sta vy
    lda #32
    sta vx
    lda #430                    ; a roll forward to start with: a tuck alone goes round
    sta spin
    lda #((DECK_Y-26)*64)
    sta hy
    lda #6
    sta shake
    A8
    SFX SFX_JUMP
    jsr spray_edge
    lda edgeq
    cmp #2
    bne @np
    ldx #.loword(tx_edge)
    lda #TP_GREEN
    ldy #24
    jsr say_now
    SFX SFX_CHEER
    A16
    lda #40
    sta cheer
    A8
@np:

to_air:
    A16                         ; he leaves the wood stretched, facing out
    stz heroa
    ldx #FR_LAY0
    lda edgeq
    cmp #3
    bne @tp
    ldx #FR_TOPPLE0
@tp:
    stx acw+AC_HERO
    A8
    A16
    stz power
    lda #16
    sta inert
    ; how long until the water? (the hint line and the bots want to know)
    ldx #0
    lda hy
    sta tmp0
    lda vy
    sta tmp1
@fly:
    inx
    lda tmp0
    clc
    adc tmp1
    sta tmp0
    lda tmp1
    clc
    adc #7
    sta tmp1
    lda tmp0
    bmi @fly
    cmp #(ENTRY_Y*64)
    bcc @fly
    stx tleft
    A8
    lda #0
    jsr coach_set
    lda #ST_AIR
    jmp set_st

; ------------------------------------------------------------------ the air
do_air:
    A16
    lda s_t                     ; the raft rings like a ruler on a desk
    cmp #36
    bcs @rq
    ldx #FR_RAFT0
    ldy tleft                   ; (a short hop: it's still by the time he's in)
    cpy #62
    bcc @rr
    and #$0004
    beq @rr
    ldx #FR_RAFT1
@rr:
    stx acw+AC_RAFT
@rq:
    lda hx
    clc
    adc vx
    sta hx
    lda hy
    clc
    adc vy
    sta hy
    lda vy
    clc
    adc #7
    sta vy
    lda tleft
    beq @tl
    dec tleft
@tl:
    ; --- pose ---
    lda resumed                 ; back from a pause: he's still holding on
    and #$00FF
    beq @nrs
    ldx posep
    cpx #PO_LAY
    beq @nrs
    lda pose_pad,x
    and #$00FF
    xba
    cpx #PO_TUCK                ; (A and X are in the low byte)
    beq @rlow
    cpx #PO_STAR
    bne @rlat
@rlow:
    xba
@rlat:
    sta latch
@nrs:
    lda latch
    beq @nla
    bit pad                     ; till it's pressed again
    beq @nla
    stz latch
@nla:
    ldx #PO_LAY
    lda twist
    bne @posed                  ; busy
    lda pad_new
    and #PAD_B
    beq @nt
    lda #$0400                  ; a full twist, four quarters
    sta twist
    A8
    SFX SFX_WHOOSH
    A16
    ldx #PO_LAY
    bra @posed
@nt:
    lda pad
    ora latch
    bit #PAD_A
    beq @n1
    ldx #PO_TUCK
    bra @posed
@n1:
    bit #PAD_Y
    beq @n2
    ldx #PO_PIKE
    bra @posed
@n2:
    bit #PAD_X
    beq @n3
    ldx #PO_STAR
    bra @posed
@n3:
    bit #PAD_UP
    beq @posed
    ldx #PO_FRONT
@posed:
    stx pose
    jsr release
    ldx pose
    ; --- how fast that turns: snaps in four frames or so ---
    txa
    asl a
    tax
    lda inert
    cmp pose_rate,x
    beq @rset
    bcs @rdn
    clc
    adc #7
    cmp pose_rate,x
    bcc @rst
    bra @rfix
@rdn:
    sec
    sbc #7
    bmi @rfix
    cmp pose_rate,x
    bcs @rst
@rfix:
    lda pose_rate,x
@rst:
    sta inert
@rset:
    ; --- push it round ---
    ldy #56                     ; tucked: a proper heave
    lda pose
    bne @str
    ldy #20                     ; stretched out: a nudge, for lining up
    lda relq                    ; (let go in the green: it's only a lean)
    beq @str
    jsr lean
    jmp @drift
@str:
    sty tmp3
    lda pad
    bit #PAD_RIGHT
    beq @nr
    lda spin
    clc
    adc tmp3
    bmi @sset
    cmp #1100
    bcc @sset
    lda #1100
    bra @sset
@nr:
    bit #PAD_LEFT
    beq @drift
    lda spin
    sec
    sbc tmp3
    bpl @sset
    cmp #.loword(-1100)
    bcs @sset
    lda #.loword(-1100)
    bra @sset
@drift:
    lda pose                    ; stretched out and hands off: it settles
    bne @sdone
    lda twist
    bne @sdone
    lda spin
    jsr asr5
    sta tmp0
    lda spin
    sec
    sbc tmp0
@sset:
    sta spin
@sdone:
    ; omega = spin x rate / 16
    lda inert
    sta tmp2
    lda spin
    bpl @ps
    eor #$FFFF
    inc a
@ps:
    sta tmp0
    jsr mul16x8
    lsr a
    lsr a
    lsr a
    lsr a
    ldx spin
    bpl @po
    eor #$FFFF
    inc a
@po:
    clc
    adc nudge
    sta omega
    ; --- a kind hand near the water: nearly straight becomes straighter ---
    lda pose
    bne @noassist
    lda relq
    bne @noassist
    lda tleft
    cmp #22
    bcs @noassist
    jsr err_now                 ; A = signed error of ang, 16-bit angle units
    sta tmp0
    clc
    adc #$1400
    cmp #$2800
    bcs @noassist
    lda tmp0
    jsr asr5
    sta tmp0
    lda ang
    sec
    sbc tmp0
    sta ang
@noassist:
    lda ang
    clc
    adc omega
    sta ang
    ; net rotation, signed 16.16
    ldx #0
    lda omega
    bpl @np
    dex
@np:
    clc
    adc netrot
    sta netrot
    txa
    adc netrot+2
    sta netrot+2
    ; --- the twist ---
    lda twist
    beq @notw
    sec
    sbc #44                     ; 23 frames to go round
    bcs @tw
    lda #0
@tw:
    sta twist
    bne @notw
    inc twists
    lda mods
    ora #4
    sta mods
    A8
    jsr trick_ping
    A16
@notw:
    ; --- poses held long enough to count ---
    lda pose
    cmp #PO_TUCK
    bne @h1
    inc tk_t
    ldx tk_t
    cpx #14
    bne @h1
    A8
    lda #3
    jsr hint_done
    A16
    lda pose
@h1:
    cmp #PO_PIKE
    bne @h2
    inc pk_t
    ldx pk_t
    cpx #12
    bne @h2
    lda mods
    ora #1
    sta mods
    A8
    jsr trick_ping
    A16
    lda pose
@h2:
    cmp #PO_STAR
    bne @h3
    inc st_t
    ldx st_t
    cpx #12
    bne @h3
    lda mods
    ora #2
    sta mods
    A8
    jsr trick_ping
    A16
    lda pose
@h3:
    cmp #PO_FRONT
    bne @h4
    inc ph_t
    ldx ph_t
    cpx #22
    bne @h4
    lda #1
    sta photo
    lda #10
    sta flash
    A8
    SFX SFX_TICK
    ldx #.loword(tx_photo)
    lda #TP_PINK
    ldy #24
    jsr say_now
    jsl trick_seen
    A16
@h4:
    ; --- somersaults, called as they come round ---
    jsr abs_turns               ; A = whole turns
    cmp shown
    beq @nsp
    bcc @nsp
    sta shown
    A8
    jsr trick_ping
    A16
@nsp:
    lda tleft                   ; here comes the green
    cmp #GREEN_1
    bne @ngr
    lda pose
    beq @ngr
    cmp #PO_STAR
    bcs @ngr
    A8
    SFX SFX_BLIP
    A16
@ngr:
    jsr predict
    jsr open_out
    ; --- the diver's frame ---
    jsr air_frame
    ; --- beginner's notes ---
    ldx #0
    lda edgeq
    cmp #3
    beq @co
    ldx #3                      ; tuck...
    lda hintd
    and #4
    beq @co
    inx                         ; ...and let go
    lda hintd
    and #8
    beq @co
    ldx #8                      ; and once he can do both: there are three more buttons
@co:
    txa
    A8
    jsr coach_set
    A16
    ; --- the water ---
    lda vy
    bmi @up
    lda hy
    bmi @up
    cmp #(ENTRY_Y*64)
    bcc @up
    A8
    jmp enter_water
@up:
    A8
    rts

pose_rate: .word 16, 44, 30, 9, 4, 16
pose_pad:  .byte 0, PAD_A, >PAD_Y, PAD_X, >PAD_UP, 0

; out of a tuck: was the needle in the green? A16
.a16
release:
    lda pose
    inc poset
    cmp posep
    beq @x
    stz poset
    ldx posep
    sta posep
    cmp #PO_LAY
    beq @open
    stz relq                    ; curled up again
    stz nudge
    stz gauge
@x:
    rts
@open:
    cpx #PO_TUCK
    beq @was
    cpx #PO_PIKE
    bne @x
@was:
    lda tleft
    cmp #90                     ; (the bar wasn't up yet)
    bcs @x
    jsr needle
    sta gaugex
    lda #15
    sta gauge
    stz relq
    lda tleft
    cmp #GREEN_0
    bcc @miss
    cmp #GREEN_1
    bcs @miss
    inc relq
    stz reloff
    cmp #GOLD_0
    bcc @late
    cmp #GOLD_1
    bcs @early
    inc relq
    A8
    ldx #.loword(tx_gold)
    lda #TP_YELLOW
    ldy #24
    jsr say_now
    SFX SFX_CHEER
    bra @lrn
@late:
    .a16
    sbc #GOLD_0 - 1             ; (carry clear: -1 to -8)
    bra @off
@early:
    .a16
    sbc #GOLD_1 - 1
@off:
    sta reloff
    A8
    ldx #.loword(tx_green)
    lda #TP_GREEN
    ldy #24
    jsr say_now
    SFX SFX_COIN
@lrn:
    lda #3
    jsr hint_done
    lda #4
    jsr hint_done
    A16
    rts
@miss:
    A8
    SFX SFX_TICK
    A16
    rts

; -> A = where along the bar the needle is, 0-47 (72 frames of it)
needle:
    lda tleft
    cmp #71
    bcc @n
    lda #71
@n:
    asl a
    sta tmp0
    lda #143
    sec
    sbc tmp0
    ; x 1/3
    sta tmp0
    lsr a
    lsr a
    clc
    adc tmp0
    lsr a
    lsr a
    clc
    adc tmp0
    lsr a
    lsr a
    rts

; opening out in the green, LEFT and RIGHT lean him a hair: reloff, two frames a step
lean:
    lda frame
    lsr a
    bcs @x
    lda pad
    bit #PAD_RIGHT
    beq @nr
    lda reloff
    cmp #30
    beq @x
    inc reloff
    rts
@nr:
    bit #PAD_LEFT
    beq @x
    lda reloff
    cmp #.loword(-30)
    beq @x
    dec reloff
@x:
    rts

; let go in the green: whatever it takes, over the frames left, to go in
; reloff off straight. -> nudge
open_out:
    stz nudge
    lda relq
    beq @x
    lda pose
    bne @x
    lda tleft
    beq @x
    lda reloff
    sec
    sbc perr
    php
    bpl @p
    eor #$FFFF
    inc a
@p:
    xba
    and #$FF00
    sta tmp0
    A8
    lda tleft
    inc a
    jsl div16
    A16
    lda tmp0
    plp
    bpl @s
    eor #$FFFF
    inc a
@s:
    sta nudge
@x:
    rts
.a8

; a trick landed on the list: say the whole name again, louder
trick_ping:
    SFX SFX_COIN
    jsr build_name
    lda coach                   ; (being told what to do: the name can wait for the splash)
    bne @x
    ldx #.loword(rowbuf)
    lda #TP_YELLOW
    ldy #14
    jsr say_now
    ldx #1
    stx pill_n
    jsr name_key
    stx pkey
@x:
    rts

; -> X = which name this is
name_key:
    A16
    lda shown
    asl a
    asl a
    asl a
    asl a
    ora mods
    tax
    A8
    rts

; A16. arithmetic shifts
.a16
asr5:
    cmp #$8000
    ror a
    cmp #$8000
    ror a
asr3:
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    cmp #$8000
    ror a
    rts

; tmp0 x tmp2 (8 bits) -> A, the low 16 bits (so signed tmp0 is fine). Not
; the PPU's multiplier: HDMA is writing scroll registers that share its latch
mul16x8:
    A8
    lda tmp0
    sta WRMPYA
    lda tmp2
    sta WRMPYB
    nop
    nop
    nop
    nop
    ldx RDMPYL
    stx tmp1
    lda tmp0+1
    sta WRMPYA
    lda tmp2
    sta WRMPYB
    nop
    nop
    nop
    nop
    lda RDMPYL
    xba
    lda #0
    A16
    clc
    adc tmp1
    rts

; signed distance of ang from the nearest vertical (0 or $8000), +-$4000
err_now:
    lda ang
norm_err:
    clc
    adc #$4000
    and #$7FFF
    sec
    sbc #$4000
    rts

; whole turns so far, either way
abs_turns:
    lda netrot+2
    bpl @p
    lda netrot
    eor #$FFFF
    clc
    adc #1
    lda netrot+2
    eor #$FFFF
    adc #0
@p:
    rts

; where will this turn put you at the water? -> perr, 256ths of a turn
predict:
    lda tleft
    ldx pose
    cpx #PO_STAR                ; a star or a stiff pose is held to the end:
    bcs @held                   ; where does this turn leave it?
    lsr a                       ; stretched, or tucked and about to be: where
    lsr a                       ; would you end up, letting go now?
    and #$001F
    tax
    lda bleed,x
    ldx pose
    beq @let
    clc
    adc #3                      ; (opening up takes a moment)
@let:
    and #$00FF
    sta tmp2
    lda spin
    bra @go
@held:
    cmp #128
    bcc @m
    lda #127
@m:
    sta tmp2
    lda omega
@go:
    sta tmp0
    jsr mul16x8
    clc
    adc ang
    jsr norm_err
    xba
    and #$00FF
    cmp #$0080
    bcc @s
    ora #$FF00
@s:
    sta perr
    rts
; frames of turn left in a bleeding spin, by tleft / 4 (1/32 a frame)
bleed: .byte 1, 5, 8, 11, 14, 16, 18, 19, 21, 22, 23, 25, 25, 26, 27, 28
       .byte 28, 29, 29, 30, 30, 30, 31, 31, 31, 31, 31, 32, 32, 32, 32, 32

; pose, twist and angle -> hero frame and flips
air_frame:
    ldx pose
    lda edgeq
    cmp #3
    bne @real
    cpx #PO_LAY
    bne @real
    lda s_t                     ; toppling: windmills
    lsr a
    lsr a
    lsr a
    and #1
    tax
    lda ang
    cmp #$1C00
    bcs @spill
    txa
    clc
    adc #FR_TOPPLE0
    sta acw+AC_HERO
    stz heroa
    rts
@spill:
    ldx #PO_STAR
@real:
    ldy #0                      ; Y = 1: seen from the other side
    lda twist
    beq @go
    ; quarters: 3 front, 2 other side, 1 back, 0 side
    xba
    and #$00FF
    beq @go
    ldx #PO_FRONT
    cmp #3
    bcs @go
    ldx #PO_LAY
    ldy #1
    cmp #2
    beq @go
    ldx #PO_BACK
    ldy #0
@go:
    lda ang
    xba
    and #$00FF
    cpy #0
    beq @nm
    eor #$00FF                  ; mirrored: the angle runs the other way
    inc a
    and #$00FF
@nm:
    sta tmp0
    A8
    lda tmp0
    sta WRMPYA
    lda pose_n,x
    sta WRMPYB
    sta tmp1
    A16
    txa
    asl a
    tax
    lda RDMPYL
    clc
    adc #$0080
    xba
    and #$00FF
    sta tmp0
    lda tmp1
    and #$00FF
    cmp tmp0
    bne @nw
    stz tmp0
@nw:
    sta tmp1
    lda #0
    cpy #0
    beq @nh
    lda #HF
@nh:
    sta heroa
    cpx #(PO_STAR*2)
    bcc @whole
    lda tmp1                    ; square on: past half way round is a mirror image
    lsr a
    cmp tmp0
    bcs @whole
    lda tmp1
    sec
    sbc tmp0
    sta tmp0
    lda heroa
    eor #HF
    sta heroa
@whole:
    lda tmp0
    clc
    adc pose_f,x
    sta acw+AC_HERO
    cpx #0                      ; stretched out, dead flat, and the pond right there
    bne @w
    lda tleft
    cmp #8
    bcs @w
    lda ang                     ; $2C00-$5400 on his front, $AC00-$D400 on his back
    sec
    sbc #$2C00
    and #$7FFF
    cmp #$2800
    bcs @w
    lda #FR_SPLAT
    sta acw+AC_HERO
    lda #0
    ldx ang
    bpl @r
    lda #HF
@r:
    sta heroa
@w:
    rts
.a8
pose_n: .byte 24, 12, 12, 12, 12, 12
pose_f: .word FR_LAY0, FR_TUCK0, FR_PIKE0, FR_STAR0, FR_FRONT0, FR_BACK0

; ------------------------------------------------------------------ the pond
enter_water:
    lda #0
    jsr coach_set
    A16
    stz twist
    lda hx
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    sta splx
    ; where he'll come up, and how fast to get there
    lda splx
    clc
    adc #8
    cmp #SURF_X
    bcs @sfa
    lda #SURF_X
@sfa:
    cmp #SURF_X1
    bcc @sfb
    lda #SURF_X1
@sfb:
    sta surfx
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a
    sec
    sbc hx
    php
    bcs @sfc
    eor #$FFFF
    inc a
@sfc:
    sta tmp0
    A8
    lda #SPL_END-4
    jsl div16
    A16
    lda tmp0
    plp
    bcs @sfe
    eor #$FFFF
    inc a
@sfe:
    sta uvx
    lda ang                     ; the stretched frame nearest what he went in like
    xba
    and #$00FF
    sta tmp0
    asl a
    clc
    adc tmp0
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    cmp #24
    bcc @sfd
    lda #0
@sfd:
    sta uang
    lda dive                    ; (the meter's full till he comes up)
    asl a
    tax
    lda cold_tab,x
    sta cold
    A8
    lda #1
    sta pal_dirty
    jsr judge
    lda #ST_SPLASH
    jsr set_st
    ; how big a hole did that make?
    A16
    lda wet
    cmp #9
    bcs @big
    cmp #4
    bcs @mid
    lda #4
    sta hitstop
    lda #5
    sta shake
    A8
    SFX SFX_WHOOSH
    lda #2
    jsr burst
    ldx #.loword(seq_rip)
    bra @seq
@mid:
    .a16
    lda #6
    sta hitstop
    lda #12
    sta shake
    A8
    SFX SFX_SPLASH
    lda #3
    jsr burst
    ldx #.loword(seq_mid)
    bra @seq
@big:
    .a16
    lda #11
    sta hitstop
    lda #34
    sta shake
    lda #1
    sta wavet
    lda splx
    sta wavx
    A8
    SFX SFX_SPLASH
    SFX SFX_CRASH
    lda #4
    jsr burst
    ldx #.loword(seq_big)
@seq:
    jsr seq_go
    A16
    lda beer
    cmp #1
    bne @nb
    lda feet
    beq @nb
    lda entry
    cmp #EN_MESSY
    bcs @nb
    lda #2                      ; the can never touched the pond
    sta beer
    lda styl+8
    clc
    adc #200
    sta styl+8
@nb:
    A8
    rts

; X = one of these: off it goes
seq_go:
    stx splseq
    lda a:0,x                   ; (its first picture's there while the world holds still)
    A16
    and #$00FF
    sta acw+AC_FX
    A8
    ldx #1
    stx splt
    rts

; splash pictures: frame, frames shown; 0 = over
seq_rip: .byte FR_RIP0, 4, FR_RIP1, 5, FR_RIP2, 5, 0
seq_mid: .byte FR_SPL0, 3, FR_SPL1, 5, FR_SPL5, 4, FR_SPL6, 5, 0
seq_big: .byte FR_SPL0, 3, FR_SPL1, 4, FR_SPL2, 5, FR_SPL3, 5, FR_SPL4, 5, FR_SPL5, 5, FR_SPL6, 5, 0

splash_step:
    ldx splseq
    beq @w
    A16
    dec splt
    bne @w16
    A8
    lda a:0,x
    beq @off
    A16
    and #$00FF
    sta acw+AC_FX
    ldy #5                      ; the ring starts under the last of it
    cmp #FR_RIP1
    beq @ring
    cmp #FR_SPL6
    bne @nr
    ldy #27
@ring:
    sty ringr
    ldy #1
    sty ringt
    ldy splx
    sty ringx
@nr:
    A8
    lda a:1,x
    A16
    and #$00FF
    sta splt
    inx
    inx
    stx splseq
@w16:
    A8
@w:
    A16
    lda wavet
    beq @x
    inc wavet
    cmp #46
    bcc @x
    stz wavet
@x:
    A8
    rts
@off:
    A16
    stz splseq
    A8
    rts

; under the water, levelling out, gliding along to where he'll come up; on the
; bank, three opinions
do_splash:
    A16
    ldx s_t
    cpx #5
    bcs @glide
    lda hy                      ; on down, the way he went in
    clc
    adc #6*64
    sta hy
    jmp @under
@glide:
    lda hx
    clc
    adc uvx
    sta hx
    lda #(WATER_Y+30)*64        ; deep, then nearly up
    cpx #22
    bcc @dy
    ldy uang                    ; (still head down: he needs the room)
    cpy #21
    bcs @dy2
    cpy #9
    bcs @dy
@dy2:
    lda #(WATER_Y+17)*64
@dy:
    sec
    sbc hy
    jsr asr3
    clc
    adc hy
    sta hy
    ; round to level: a step (15 degrees) every 3 frames, by the bottom if he went
    ; in backwards (over the top, his arms come out again)
    lda s_t
@m3:
    sec
    sbc #3
    beq @step
    bcs @m3
    bra @lay
@step:
    lda uang
    sec
    sbc #6
    beq @lay
    bcc @more
    cmp #16
    bcc @less
@more:
    lda uang
    inc a
    cmp #24
    bcc @us
    lda #0
    bra @us
@less:
    lda uang
    dec a
@us:
    sta uang
@lay:
    lda uang
    clc
    adc #FR_LAY0
    sta acw+AC_HERO
    stz heroa
@under:
    lda s_t
    cmp #6                      ; and a string of bubbles off him
    bcc @nb
    and #7
    bne @nb
    A8
    jsr bubble
    A16
@nb:
    lda s_t
    cmp #18
    bne @c0
    lda #1
    sta cardt
@c0:
    lda cardt
    cmp #2
    jeq @pop
    cmp #10
    jeq @pop
    cmp #18
    jeq @pop
    cmp #28
    bne @nc
    jsr react
@nc:
    lda seen_sp                 ; seen it: on with it
    beq @ns
    lda pad_new
    and #PAD_A
    beq @ns
    lda s_t
    cmp #12
    bcc @ns
    cmp #SPL_END-3
    bcs @ns
    lda #SPL_END-3
    sta s_t
    lda surfx
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a
    sta hx
    lda #28
    cmp cardt
    bcc @ns
    sta cardt                   ; (all three up, now)
    jsr react
@ns:
    lda s_t
    cmp #SPL_END-2              ; the close-up's on its way
    bcc @x
    ldx #FR_FACE0
    stx acw+AC_FX
    stz splseq
    cmp #SPL_END
    bcc @x
    A8
    lda #ST_GASP
    jsr set_st
    A16
    lda surfx
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a
    sta hx
    lda #((WATER_Y+20)*64)       ; (gasp_y takes him up from here)
    sta hy
    lda #1
    sta heroq
    stz heroa
    lda #.loword(-40)
    sta facex
    lda #FR_FACE0
    sta acw+AC_FX
    lda #FR_GASP0
    sta acw+AC_HERO
    lda #10
    sta shake
    A8
    lda #4
    jsr burst_surf
    SFX SFX_YELP
@x:
    A8
    rts
@pop:
    A8
    SFX SFX_POP
    A16
    jmp @nc

; the verdict's been read: once a dive
.a16
react:
    lda reacted
    bne @x
    inc reacted
    A8
    jsr verdict_react
    A16
@x:
    rts
.a8

; the close-up: eyes like saucers, breath gone
do_gasp:
    A16
    lda facex
    cmp #44
    bpl @in
    lda #44
    sec
    sbc facex
    lsr a
    lsr a
    inc a
    clc
    adc facex
    sta facex
@in:
    lda s_t
    lsr a
    lsr a
    lsr a
    and #1
    clc
    adc #FR_GASP0
    sta acw+AC_HERO
    ldx s_t                     ; up like a cork, and settle
    cpx #GASP_UP
    bcs @upd
    lda gasp_y,x
    and #$00FF
    clc
    adc #WATER_Y-4
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a
    sta hy
@upd:
    lda s_t
    cmp #6
    bne @n1
    A8                          ; (it has the board to itself till he swims)
    lda dive
    asl a
    TAXB
    ldy tx_gasps,x
    tyx
    lda #TP_CYAN
    ldy #400
    jsr show_
    SFX SFX_SIZZLE
    A16
@n1:
    lda s_t
    cmp #14
    jcc @x
    bne @n3
    lda #FR_FACE1
    sta acw+AC_FX
@n3:
    lda s_t                     ; (and one eye's had enough)
    cmp #30
    bne @n4
    lda #FR_FACE2
    sta acw+AC_FX
@n4:
    lda s_t                     ; teeth
    and #7
    bne @nt
    A8
    SFX SFX_TICK
    A16
@nt:
    lda seen_sp                 ; (A, once that's been seen)
    beq @ns
    lda pad_new
    and #(PAD_A | PAD_LEFT | PAD_RIGHT)
    bne @go
@ns:
    lda s_t
    cmp #GASP_END
    bcc @x
@go:
    stz pill_m
    lda pill_a                  ; (whoever's waiting goes next; nobody is: it's soon gone)
    cmp #PILL_MAX-12
    bcs @old
    lda #PILL_MAX-12
    sta pill_a
@old:
    lda #1
    sta seen_sp
    lda #4                      ; (update has it from here)
    sta facev
    lda dive
    asl a
    tax
    lda cold_tab,x
    sta cold
    sta coldmax
    lda #1
    sta swnext
    stz gap
    stz rung
    stz vx
    stz heroa
    A8
    lda #5
    jsr coach_set
    lda #ST_SWIM
    jmp set_st
@x:
    A8
    rts
GASP_UP = 12
gasp_y: .byte 21, 17, 12, 7, 3, 0, 0, 0, 1, 2, 3, 4
cold_tab: .word 576, 512, 448   ; every one 32 steps of the meter

; one frame colder. Carry set = POPSICLE
chill:
    A16
    inc pondt
    lda cold
    beq @ice
    dec cold
    bmi @ice
    A8
    clc
    rts
@ice:
    stz cold
    A8
    lda #ST_ICE
    jsr set_st
    jsr ice_start
    sec
    rts

; LEFT, RIGHT, LEFT: with the lights, not against them
do_swim:
    jsr chill
    bcc @ok
    rts
@ok:
    A16
    inc gap
    ; which arm?
    lda pad_new
    and #(PAD_LEFT | PAD_RIGHT)
    jeq @none
    ldx #0
    bit #PAD_LEFT
    bne @arm
    ldx #2
@arm:
    lda swnext
    cmp #1
    beq @right                  ; the first stroke is anybody's
    cpx swnext
    beq @right
    bra @none                   ; the same arm twice goes nowhere
@right:
    txa
    eor #2
    sta swnext
    lda gap
    sta lastgap
    stz gap
    inc strokes
    cmp #SWIM_GAP-4
    bcs @good
    lda strokes
    cmp #2
    bcc @good
    ; thrashing: lots of splash, no pond behind you
    inc thrash
    lda vx
    clc
    adc #8
    sta vx
    lda cold
    sec
    sbc #2
    bcs @tc
    lda #0
@tc:
    sta cold
    A8
    SFX SFX_STEP
    bra @arms
@good:
    .a16
    stz thrash
    lda strokes
    cmp #4
    bne @nl
    A8
    lda #5
    jsr hint_done
    A16
@nl:
    lda vx
    clc
    adc #23
    sta vx
    A8
    SFX SFX_SPLASH
@arms:
    lda #2
    jsr burst_surf
    A16
@none:
    ; A: a kick. It's something
    lda pad_new
    and #PAD_A
    beq @nokick
    lda kickt
    bne @nokick
    lda #12
    sta kickt
    lda vx
    clc
    adc #14
    sta vx
    A8
    SFX SFX_STEP
    lda #1
    jsr burst_surf
    A16
@nokick:
    ; glide
    lda vx
    lsr a
    lsr a
    lsr a
    lsr a
    sta tmp0
    lda vx
    sec
    sbc tmp0
    beq @vz
    dec a
@vz:
    sta vx
    lda hx
    sec
    sbc vx
    sta hx
    ; arms and legs, all of them
    lda gap
    cmp #26                     ; nobody's pressing anything: he treads water
    bcc @tr
    lda frame
    lsr a
    and #15
@tr:
    cmp #7
    lda #FR_FLAIL1
    bcc @f1
    lda #FR_FLAIL0
@f1:
    ldx swnext
    beq @f2
    clc
    adc #2
@f2:
    sta acw+AC_HERO
    lda frame
    lsr a
    lsr a
    lsr a
    and #1
    clc
    adc #WATER_Y
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a
    sta hy
    lda hx
    cmp #(GRAB_X*64)
    bcc @ladder
    A8
    lda #5
    ldx thrash
    cpx #3
    bcc @cs
    lda #7
@cs:
    jmp coach_set
@ladder:
    A16
    lda #(116*64)
    sta hx
    lda #6
    sta gap
    stz rung
    stz slipt
    A8
    SFX SFX_THUNK
    lda #ST_CLIMB
    jmp set_st

; A, and again when your hands have caught up
do_climb:
    jsr chill
    bcc @ok
    rts
@ok:
    A16
    lda slipt
    beq @grip
    dec slipt
    lda #FR_SLIP
    sta acw+AC_HERO
    lda slipt
    lsr a
    lsr a
    and #3
    tax
    lda slip_y,x
    and #$00FF
    sta tmp0
    jmp @y
@grip:
    inc gap
    stz tmp0
    lda pad_new
    and #PAD_A
    beq @pose
    lda gap
    cmp #GRIP_GAP-4
    bcs @rung
    ; too keen: chrome, water, bare feet
    lda #26
    sta slipt
    lda #GRIP_GAP               ; (and a hand still on it: the next grab holds)
    sta gap
    inc slips
    lda cold
    sec
    sbc #10
    bcs @cc
    lda #0
@cc:
    sta cold
    A8
    SFX SFX_YELP
    lda #4
    jsr burst_surf
    A16
    stz tmp0                    ; (the drops used it)
    lda #FR_SLIP
    sta acw+AC_HERO
    bra @y
@rung:
    stz gap
    inc rung
    A8
    SFX SFX_THUNK
    A16
    stz tmp0
    lda rung
    cmp #2
    bne @nl
    A8
    lda #6
    jsr hint_done
    A16
    lda rung
@nl:
    cmp #RUNGS
    bcs @outj
@pose:
    lda rung                    ; heave, then hang on
    asl a
    ldx gap
    cpx #7
    bcc @hv
    inc a
@hv:
    tax
    lda climb_f,x
    and #$00FF
    sta acw+AC_HERO
@y:
    ; feet: on the rungs of the ladder (tools/art_dive.py climb)
    ldx rung
    lda rung_y,x
    and #$00FF
    ldy gap                     ; (the heave: there in three frames)
    cpy #3
    bcs @at
    cpx #0
    beq @at
    sta tmp1
    lda heave_y,y
    and #$00FF
    clc
    adc tmp1
@at:
    clc
    adc tmp0
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a
    sta hy
    stz heroa
    A8
    lda #6
    jmp coach_set
@outj:
    .a16
@out:
    A16
    lda #(98*64)
    sta hx
    lda #(DECK_Y*64 + 128)
    sta hy
    lda #FR_CLIMB5
    sta acw+AC_HERO
    stz heroa
    A8
    jsr warm_pay
    SFX SFX_GROAN
    lda #0
    jsr coach_set
    lda #ST_OUT
    jmp set_st
slip_y:    .byte 0, 3, 6, 3
rung_y:    .byte 198, 189, 180, 171
heave_y:   .byte 4, 2, 1
climb_f:   .byte FR_CLIMB0, FR_CLIMB0, FR_CLIMB1, FR_CLIMB2, FR_CLIMB3, FR_CLIMB0, FR_CLIMB1, FR_CLIMB4     ; each rung: heaving, there
cold_step: .byte 18, 16, 14

; a seal on a rock; then a towel; then nothing happened, all very normal
do_out:
    A16
    lda seen_sp                 ; seen that too
    cmp #2
    bcc @w
    lda pad_new
    and #PAD_A
    beq @w
    lda s_t
    cmp #10
    bcc @w
    cmp #SEAL_END+1
    bcs @sk
    jsr @best
@sk:
    lda dive
    cmp #2
    jcs @last
    lda #FLING_N+COVER          ; there at once; he keeps the towel on till he's pink under it
    jmp @off
@w:
    lda s_t
    cmp #SEAL_END
    bcs @towel
    pha
    jsr warm_text
    pla
    lsr a
    lsr a
    lsr a
    and #1
    clc
    adc #FR_SEAL0
    ldx s_t                     ; (up, palms first)
    cpx #PALMS
    bcs @fl
    lda #FR_CLIMB5
@fl:
    sta acw+AC_HERO
    lda s_t
    and #7
    cmp #4
    bcs @nx
    lda hx
    sec
    sbc #72
    sta hx
@nx:
    A8
    rts
.a16
@best:
    lda bestd
    cmp dpts
    bcs @nb
    lda dpts
    sta bestd
@nb:
    rts
@towel:
    .a16
    bne @t1
    jsr @best
    A8
    SFX SFX_BRR
    A16
@t1:
    lda #(DECK_Y*64)
    sta hy
    lda s_t
    cmp #OUT_END
    bcs @done
    lsr a
    lsr a
    and #1
    clc
    adc #FR_SHIVER0
    sta acw+AC_HERO
    A8
    rts
@done:
    .a16
    lda #2
    sta seen_sp
    lda dive
    cmp #2
    bcs @last
    ; back to the start, the towel round him, dignity to follow
    stz cardt
    stz heroa
    lda hx
    sec
    sbc #110
    sta hx
    cmp #(START_X*64)
    bcc @next
    lsr a                       ; a foot every 8 px
    xba
    and #$0001
    clc
    adc #FR_TROT0
    sta acw+AC_HERO
    A8
    rts
@next:
    .a16
    lda #FLING_N
@off:
    sta flingt
    inc dive
    A8
    jsr clear_calls
    jsr new_dive
    ldx #FR_DOFF0               ; off with the towel (do_ground turns him round)
    lda flingt
    cmp #FLING_N+1
    bcc @of1
    ldx #FR_TROT1
@of1:
    stx acw+AC_HERO
    rts
@last:
    .a16
    lda #1
    sta over
    stz ang
    lda #200
    sta cheer
    A8
    ldx #.loword(tx_alive)
    lda #TP_GREEN
    ldy #50
    jsr say
    SFX SFX_CHEER
    lda #ST_BOW
    jmp set_st
SFX_BRR = SFX_SIZZLE

; it ends on the raft, dry: A = ev_fail, X = why
walk_off:
    sta failc
    stx tmp3
    lda #1
    sta over
    lda #0
    jsr coach_set
    ldx tmp3
    lda #TP_ORANGE
    ldy #50
    jsr say_now
    SFX SFX_LOON
    lda #ST_BOW
    jmp set_st

; the finish, in the scene, for a beat
do_bow:
    lda failc
    beq @proud
    A16                         ; ...or not
    lda #FR_STAND0
    sta acw+AC_HERO
    lda s_t
    cmp #36
    bcc @a
    ldx #HF
    stx heroa
    bra @a
@proud:
    A16
    stz heroa
    lda s_t                     ; the towel's off and he's in the air, star-shaped
    and #31
    cmp #6
    bcc @low
    cmp #26
    bcs @low
    sbc #5                      ; (carry's clear: 0-19)
    tax
    lda hoor_y,x
    and #$00FF
    eor #$FFFF
    sec
    adc #DECK_Y-28
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a
    sta hy
    lda #FR_STAR0
    bra @pr
@low:
    lda #(DECK_Y*64)
    sta hy
    lda #FR_CROUCH
@pr:
    sta acw+AC_HERO
    lda s_t
    cmp #30
    bne @a
    A8
    SFX SFX_BARK
    A16
@a:
    lda s_t
    cmp #60
    bne @b
    A8
    SFX SFX_GOOSE
    A16
    lda #30
    sta honk
@b:
    lda s_t
    cmp #96
    bcs @e
    cmp #40                     ; (or A, once he's been up and down)
    bcc @x
    lda pad_new
    and #PAD_A
    beq @x
@e:
    A8
    lda #ST_DONE
    jmp set_st
@x:
    A8
    rts
hoor_y: .byte 2, 6, 9, 12, 14, 16, 17, 18, 18, 18, 18, 17, 16, 15, 13, 11, 8, 5, 2, 0, 0

; ------------------------------------------------------------------ popsicle
; That dive's points go. The next dive comes all the same
ice_start:
    A16
    lda #WATER_Y*64 + 4*64
    sta hy
    lda #FR_ICE
    sta acw+AC_HERO
    lda #FR_ICEHD
    sta acw+AC_FX
    stz heroa
    stz splseq
    lda cardt                   ; (any cards still up come down)
    beq @nc
    lda cardd
    bne @nc
    inc cardd
@nc:
    lda #20
    sta shake
    lda #6
    sta hitstop
    A8
    lda #0
    jsr coach_set
    jsr clear_calls
    ldx #.loword(tx_pops)
    lda #TP_CYAN
    ldy #40
    jsr say_now
    SFX SFX_CRASH
    SFX SFX_POP
    rts

; the friend has a rope. Of course the friend has a rope. The dog's on it too
ICE_X0 = 120                    ; where they take it from...
ICE_X1 = 138                    ; ...and where it touches the bank
do_ice:
    A16
    lda s_t
    lsr a
    lsr a
    lsr a
    lsr a
    and #1
    clc
    adc #WATER_Y + 4
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a
    sta hy
    lda s_t
    cmp #40
    bcs @rope
    lda hx                      ; an ice cube drifts where it likes
    cmp #(ICE_X0*64)
    beq @dr
    bcc @dl
    sbc #64
    cmp #(ICE_X0*64)
    bcs @ds
    bra @di
@dl:
    adc #64
    cmp #(ICE_X0*64)
    bcc @ds
@di:
    lda #(ICE_X0*64)
@ds:
    sta hx
@dr:
    lda s_t
    cmp #18
    bne @nlose
    ; off they come, here and in the total
    lda dpts
    clc
    adc lost
    sta lost
    lda #80
    sta lostt
    A8
    jsr lost_text
    SFX SFX_GROAN
    A16
@nlose:
    lda s_t
    cmp #36
    bcc @x
    ldx #FR_HAUL1               ; up they get (actors_load has the rest)
    stx acw+AC_RAFT
    cmp #38
    bne @x
    ldx #FR_TUG1
    stx acw+AC_FRND
    ldx #1
    stx juryq
    bra @x
@rope:
    bne @pull
    A8
    SFX SFX_WHOOSH
    ldx #.loword(tx_haul)
    lda #TP_WHITE
    ldy #50
    jsr say
    A16
@pull:
    lda s_t
    sec
    sbc #44
    bcc @x
    and #31                     ; heave
    cmp #18
    bcs @slack
    pha
    ldx #FR_HAUL0
    stx acw+AC_RAFT
    ldx #FR_TUG0
    stx acw+AC_FRND
    lda hx
    cmp #(ICE_X1*64)
    bcs @p
    adc #24
    sta hx
@p:
    pla
    bne @x
    A8
    SFX SFX_THUNK
    A16
    bra @x
@slack:
    ldx #FR_HAUL1
    stx acw+AC_RAFT
    ldx #FR_TUG1
    stx acw+AC_FRND
@x:
    lda s_t
    cmp #ICE_BANG
    bne @nbang
    stz heroq                   ; it hits the bank, and that's that for the ice
    lda hx
    jsr asr6
    sta splx
    sta tmp4
    lda #WATER_Y+2
    sta tmp5
    lda #200
    sta tmp6
    lda #14
    sta shake
    A8
    SFX SFX_CRASH
    SFX SFX_SPLASH
    lda #9
    jsr burst_
    ldx #.loword(seq_mid)
    jsr seq_go
    A16
@nbang:
    lda s_t
    cmp #ICE_END
    bcs @end
    cmp #60                     ; (seen it: A)
    bcc @y
    lda froze
    beq @y
    lda pad_new
    and #PAD_A
    beq @y
@end:
    lda #1
    sta froze
    lda dive
    cmp #2
    bcs @last
    ; the next one, then. He walks back on from the car
    inc dive
    A8
    jsr clear_calls
    jsr new_dive
    A16
    lda #2
    sta juryq
    lda #1
    sta enter
    lda #.loword(-10*64)
    sta hx
    stz heroq                   ; (till his frame's in: do_ground)
    lda #FR_RUN0
    sta acw+AC_HERO
    lda #FR_FRIEND0
    sta acw+AC_FRND
    lda #FR_DOG0
    sta acw+AC_DOG
@y:
    A8
    rts
@last:
    .a16
    lda #1
    sta failc
    sta over
    A8
    lda #ST_DONE
    jmp set_st

; what the cold took, by the block, on a red tab: "-1234"
lost_text:
    A16
    lda dpts
    sta tmp0
    jsr digits_
    A8
    lda #'-'
    sta rowbuf
    ldx #.loword(rowbuf)
    stx ptr0
    phk
    pla
    sta ptr0+2
    ldx #(LOST_ROW*32)
    lda #($20 | (TP_RED << 2))
    jsl txt_strip
    rts
