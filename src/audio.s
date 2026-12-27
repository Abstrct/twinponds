; Sound. The SPC700 runs a tiny driver that only writes DSP registers the
; CPU hands it through the APU ports; the music sequencer and sound effects
; run here on the 65816 once a frame.
;   voices 0-3: music (lead, harmony, bass, drums)   4-6: effects   7: noise effects
; Uses its own zero-page scratch so game code's tmp0-tmp7 survive.
;
; MUSIC (tools/audio.py compiles tools/songs.py into this):
;   song header: bars.w, loop bar.w ($FFFF: no loop, fade out at the end),
;   steps per bar, echo volume, echo feedback, echo voices, 4 instruments,
;   8 tempo pairs (frames per even step, per odd step); then one order row
;   per bar: 4 words, each channel's pattern (offset from music_data).
;   pattern bytes, until the bar's steps are used up:
;     $00 hold a step       $01 key off            $02-$49 note, C2 = 2
;     $4A-$58 hold 2-16     $59 n instrument n     $60+n glide time (2^n frames, 0 = snap)
;     $68+n vibrato depth   $80+n drum n           $A0+n legato note (no new attack; glides)
;     $E8+n tempo pair n    $F0+n volume (n+1)/16
;   Instrument, glide, vibrato, tempo and volume bytes take no time.
; EFFECTS: sfx_table rows + little pitch scripts, at the bottom.
.p816
.smart -
.include "globals.inc"

.import spc_blob, spc_blob_end, pitch_table, music_data, song_table, instruments
.export sfx_result

HDR_LOOP  = 2
HDR_STEPS = 4
HDR_ECHO  = 5               ; volume, feedback, voices
HDR_INST  = 8
HDR_TEMPO = 12
HDR_ORDER = 28

VIB_DELAY = 14              ; frames a note is held before its vibrato starts

.segment "ZEROPAGE"
a0:         .res 2
a1:         .res 2
a2:         .res 2
a3:         .res 2      ; lo = voice, hi = voice*16
a4:         .res 2      ; srcn, adsr1
a5:         .res 2      ; adsr2, volume
a6:         .res 2      ; lo = slot / id
aptr:       .res 3

.segment "BSS"
apu_cnt:    .res 1
apu_ok:     .res 1
non_sh:     .res 1
kon_mask:   .res 1
kof_mask:   .res 1
kof_sh:     .res 1      ; KOF as last written
eon_sh:     .res 1      ; EON as last written
eon_mus:    .res 1      ; the song's own echo voices
evol_sh:    .res 1      ; echo volume (0 until something wants echo)
mus_id:     .res 1      ; song playing (valid while music_on)
mus_song:   .res 2      ; its offset in music_data
pan_v:      .res 2      ; voice_setup: volume / 2, volume
mus_len:    .res 2      ; bars
mus_loop:   .res 2      ; bar to loop to
mus_bar:    .res 2
mus_bsteps: .res 1      ; steps per bar
mus_step:   .res 1      ; step in the bar
mus_tempo:  .res 2      ; frames per even step, per odd step
mus_wait:   .res 1
mus_vph:    .res 1      ; vibrato phase, 0-11
mus_ptr:    .res 8      ; each channel's next pattern byte
mus_pit:    .res 8      ; pitch playing
mus_tgt:    .res 8      ; pitch a glide is heading for
mus_gd:     .res 8      ; glide: pitch per frame
mus_gc:     .res 4      ; glide: frames left
mus_gl:     .res 4      ; glide time setting (2^n frames)
mus_rest:   .res 4      ; steps still to hold
mus_vol:    .res 4      ; volume setting 0-15
mus_vib:    .res 4      ; vibrato depth, 0 = none
mus_age:    .res 4      ; frames since the note started
mus_tune:   .res 4      ; instrument's pitch shift (halvings)
mus_inst:   .res 4      ; each music voice's instrument (put back after a fade)
mus_faded:  .res 1      ; music_stop faded the music voices out (GAIN mode)
mus_mv:     .res 1      ; master volume now (climbs to mus_mvt: the podium swell)
mus_mvt:    .res 1      ; the song's master volume (song_mvol)
sfx_next:   .res 1
sfx_id:     .res 4      ; $FF = free
sfx_t:      .res 4      ; frames left in this script line
sfx_ptr:    .res 8      ; next script line (offset from sfx_scripts)
sfx_pitch:  .res 8
sfx_slide:  .res 8

.segment "CODE"
.a8
.i16

DSP_KON = $4C
DSP_KOF = $5C
DSP_FLG = $6C
DSP_NON = $3D
DSP_EON = $4D

ECHO_OLD   = 16             ; frames: 240 ms and the part of a frame we come in on
ECHO_CLEAR = 6              ; 64 ms, the same way

spc_driver:
    .byte $E4,$F4, $C4,$00                  ; mov a,$F4 / mov $00,a
    .byte $E4,$F4, $64,$00, $F0,$FA         ; loop: mov a,$F4 / cmp a,$00 / beq loop
    .byte $C4,$00                           ; mov $00,a
    .byte $FA,$F5,$F2, $FA,$F6,$F3          ; DSP[port1] = port2
    .byte $C4,$F4, $2F,$EE                  ; echo port0, bra loop
spc_driver_end:

; ------------------------------------------------------------------
audio_init:
    stz apu_ok
    stz music_on
    stz sfx_next
    stz kof_sh
    stz eon_sh
    stz eon_mus
    stz evol_sh
    lda #$FF
    sta sfx_id
    sta sfx_id+1
    sta sfx_id+2
    sta sfx_id+3
    ldy #$0000
@ipl:
    ldx APUIO0
    cpx #$BBAA
    beq @ready
    dey
    bne @ipl
    rtl                     ; no APU answering: stay silent
@ready:
    ldx #$0200
    stx APUIO2
    lda #$01
    sta APUIO1
    lda #$CC
    sta APUIO0
@w0:
    cmp APUIO0
    bne @w0
    A16
    lda #.loword(spc_driver)
    sta aptr
    A8
    lda #^spc_driver
    sta aptr+2
    ldx #(spc_driver_end - spc_driver)
    stx a1
    jsr upload_bytes

    ldx #$3000
    stx APUIO2
    lda #$01
    sta APUIO1
    jsr kick
    A16
    lda #.loword(spc_blob)
    sta aptr
    A8
    lda #^spc_blob
    sta aptr+2
    ldx #.loword(spc_blob_end - spc_blob)
    stx a1
    jsr upload_bytes

    ldx #$0200
    stx APUIO2
    stz APUIO1
    jsr kick
    sta apu_cnt
    lda #$01
    sta apu_ok

    ; A new EDL only counts once the old echo length has run out, and that is
    ; undefined at power-on (Snes9x 1.55, so Delta on iOS, starts at 28 KB): an
    ; echo let loose from $E000 with the old length wraps round and wipes the
    ; samples and the driver. So: muted, no echo writes and every voice keyed off
    ; until the longest there is (30 KB, 240 ms) is over, then once round the new
    ; buffer to clear it, and only then sound.
    ldx #DSP_FLG
    lda #$60
    jsr dsp_write
    ldx #DSP_KOF
    lda #$FF
    jsr dsp_write
    ldx #$6D                ; ESA: echo buffer at $E000
    lda #$E0
    jsr dsp_write
    ldx #$7D                ; EDL: 4 x 2 KB = 8 KB of echo ($E000-$FFFF), 64 ms
    lda #$04
    jsr dsp_write
    ldx #$0D                ; EFB: no feedback yet
    lda #$00
    jsr dsp_write
    ldx #$0F                ; FIR C0-C3: a gentle low-pass, C4-C7 zero
    lda #$58
    jsr dsp_write
    ldx #$1F
    lda #$20
    jsr dsp_write
    ldx #$2F
    lda #$10
    jsr dsp_write
    ldx #$3F
    lda #$08
    jsr dsp_write
    lda #$00
    ldx #$4F
    jsr dsp_write
    ldx #$5F
    jsr dsp_write
    ldx #$6F
    jsr dsp_write
    ldx #$7F
    jsr dsp_write
    ldx #$0C
    lda #$7F                ; master volume full: voice volumes leave mix headroom
    jsr dsp_write
    ldx #$1C
    jsr dsp_write
    lda #$00
    ldx #$2C
    jsr dsp_write
    ldx #$3C
    jsr dsp_write
    ldx #$2D
    jsr dsp_write
    ldx #DSP_NON
    jsr dsp_write
    stz non_sh
    ldx #DSP_EON
    jsr dsp_write
    ldx #$5D
    lda #$30                ; sample directory page $30 -> $3000
    jsr dsp_write
    ldx #ECHO_OLD           ; the old echo length runs out
    jsr wait_vbls
    ldx #DSP_FLG
    lda #$40                ; echo writes on, still muted
    jsr dsp_write
    ldx #ECHO_CLEAR         ; nothing is playing: the buffer fills with silence
    jsr wait_vbls
    ldx #DSP_KOF
    lda #$00
    jsr dsp_write
    ldx #DSP_FLG            ; echo writes on, not muted
    jsr dsp_write
    rtl

; wait_vbls: X = how many vertical blanks to see begin (NMI is still off)
wait_vbls:
@in:
    lda HVBJOY
    bmi @in
@out:
    lda HVBJOY
    bpl @out
    dex
    bne @in
    rts

; a1 = byte count, aptr = source; port counter runs 0,1,2...
upload_bytes:
    ldy #$0000
@l:
    lda [aptr],y
    sta APUIO1
    tya
    sta APUIO0
@w:
    cmp APUIO0
    bne @w
    iny
    cpy a1
    bne @l
    dey
    tya
    sta a2
    rts

; next-block / execute kick: last index + 2, never 0. Returns A = kick value.
kick:
    lda a2
    clc
    adc #$02
    bne @nz
    lda #$01
@nz:
    sta APUIO0
@w:
    cmp APUIO0
    bne @w
    rts

; dsp_write: X low byte = DSP register, A = value. Keeps A, X, Y.
; It waits for the driver to have taken the write before this one, not for
; this one: the SPC works while the CPU gets on with the next.
dsp_write:
    pha
    phy
    lda apu_cnt
    ldy #$0800
@w:
    cmp APUIO0
    beq @ok
    dey
    bne @w
@ok:
    ply
    pla
    pha
    sta APUIO2
    txa
    sta APUIO1
    inc apu_cnt
    lda apu_cnt
    sta APUIO0
    pla
    rts

; voice_pitch: A = voice, a0 = pitch word
voice_pitch:
    asl a
    asl a
    asl a
    asl a
    ora #$02
    tax
    lda a0
    jsr dsp_write
    inx
    lda a0+1
    jsr dsp_write
    rts

; voice_vol: a3 lo = voice, A = volume: the voice's two volume registers.
; Voice 0 (lead) leans left, voice 1 (harmony) right, the rest are centred.
; Leaves a3 hi = voice * 16 and X at VOL R.
voice_vol:
    sta pan_v+1
    lsr a
    sta pan_v                ; pan_v lo = volume / 2
    lda a3
    asl a
    asl a
    asl a
    asl a
    sta a3+1
    tax
    lda a3
    cmp #$01
    beq @right
    lda pan_v+1
    jsr dsp_write           ; vol L
    inx
    lda a3
    bne @centre
    lda pan_v+1             ; voice 0: R = 1/2
    sec
    sbc pan_v
    bra @r
@right:
    lda pan_v+1             ; voice 1: L = 1/2
    sec
    sbc pan_v
    jsr dsp_write
    inx
@centre:
    lda pan_v+1
@r:
    jmp dsp_write           ; vol R

; voice_setup: a3 lo = voice; a4/a5 = srcn adsr1 adsr2 volume
voice_setup:
    lda a5+1
    jsr voice_vol
    lda a3+1
    ora #$04
    tax
    lda a4
    jsr dsp_write           ; srcn
    inx
    lda a4+1
    jsr dsp_write           ; adsr1
    inx
    lda a5
    jmp dsp_write           ; adsr2

; ------------------------------------------------------------------
; music_play: A = song id. Keeps X and Y.
music_play:
    phx
    phy
    pha
    lda apu_ok
    bne @go
    pla
    ply
    plx
    rtl
@go:
    pla
    sta mus_id
    TAXB
    ; per-song master volume: evens out loudness and leaves headroom for effects
    lda f:song_mvol,x
    sta mus_mvt
    lda f:song_swell,x      ; a swell starts lower and climbs a step a frame
    bne @mv
    lda mus_mvt
@mv:
    sta mus_mv
    jsr set_mvol
    lda mus_id
    A16
    and #$00FF
    asl a
    tax
    lda f:song_table,x
    sta mus_song
    tax
    lda f:music_data,x
    sta mus_len
    lda f:music_data+HDR_LOOP,x
    sta mus_loop
    lda f:music_data+HDR_TEMPO,x
    sta mus_tempo
    stz mus_bar
    stz mus_gc
    stz mus_gc+2
    stz mus_gl
    stz mus_gl+2
    stz mus_rest
    stz mus_rest+2
    lda #$0F0F
    sta mus_vol
    sta mus_vol+2
    A8
    stz mus_step
    lda f:music_data+HDR_STEPS,x
    sta mus_bsteps
    lda f:music_data+HDR_ECHO+2,x
    sta eon_mus
    lda f:music_data+HDR_ECHO+1,x
    pha
    lda f:music_data+HDR_ECHO,x
    jsr set_evol
    pla
    ldx #$0D                ; EFB
    jsr dsp_write
    lda eon_sh              ; effects still ringing keep their echo
    and #$F0
    ora eon_mus
    jsr set_eon
    ldx #DSP_KOF
    lda #$0F
    jsr dsp_write
    sta kof_sh
    stz a3
@inst:
    A16
    lda a3
    and #$00FF
    clc
    adc mus_song
    tax
    A8
    lda f:music_data+HDR_INST,x
    jsr load_inst
    inc a3
    lda a3
    cmp #$04
    bne @inst
    stz mus_faded           ; load_inst put every voice back on its ADSR
    lda #$01
    sta mus_wait
    sta music_on
    ply
    plx
    rtl

; set_mvol: master volume L and R = A
set_mvol:
    ldx #$0C                ; MVOL L
    jsr dsp_write
    ldx #$1C                ; MVOL R
    jmp dsp_write

; set_evol: echo volume L and R = A
set_evol:
    sta evol_sh
    ldx #$2C
    jsr dsp_write
    ldx #$3C
    jmp dsp_write

; set_eon: echo voices = A
set_eon:
    sta eon_sh
    ldx #DSP_EON
    jmp dsp_write

; load_inst: A = instrument id, a3 lo = voice (0-3). Rows of 8:
; srcn, ADSR1, ADSR2, volume, pitch halvings, vibrato depth, 0, 0
load_inst:
    pha
    lda a3
    TAXB
    pla
    sta mus_inst,x
    phx
    A16
    and #$00FF
    asl a
    asl a
    asl a
    tax
    lda f:instruments,x
    sta a4
    lda f:instruments+2,x
    sta a5
    lda f:instruments+4,x
    sta a1
    A8
    plx
    lda a1
    sta mus_tune,x
    lda a1+1
    sta mus_vib,x
    lda a5+1
    jsr scale_vol
    sta a5+1
    lda f:voice_bit,x       ; tones: not noise
    eor #$FF
    and non_sh
    cmp non_sh
    beq @x
    jsr set_non
@x:
    jmp voice_setup

; set_non: noise voices = A
set_non:
    sta non_sh
    ldx #DSP_NON
    jmp dsp_write

; scale_vol: A = a volume, X = music voice -> A = scaled by its volume setting
scale_vol:
    sta WRMPYA
    lda mus_vol,x
    inc a
    sta WRMPYB
    nop
    nop
    nop
    nop
    A16
    lda RDMPYL
    lsr a
    lsr a
    lsr a
    lsr a
    A8
    rts

; music_keep: like music_play, but leaves song A running if it already is
music_keep:
    pha
    lda music_on
    beq @play
    pla
    cmp mus_id
    bne @p2
    rtl
@play:
    pla
@p2:
    jml music_play

; music_soft: right after music_play: the song comes up from nothing to about
; half its volume (under a card; the next music_play is at full volume again)
music_soft:
    lda mus_mvt
    lsr a
    sta mus_mvt
    stz mus_mv
    rtl

; music_stop: the music fades out over about 130 ms (a key-off drops in 8 ms,
; which steps on real speakers). Sound effects carry on.
music_stop:
    phx
    stz music_on
    lda apu_ok
    beq @x
    jsr mus_fade
@x:
    plx
    rtl

; mus_fade: voices 0-3 leave their ADSR for GAIN "linear decrease", rate 16
; (-32 every 64 samples: full scale to silence in 128 ms), from wherever each
; envelope is. GAIN goes first so the switch never sees a stale direct gain.
mus_fade:
    lda #$01
    sta mus_faded
    ldx #$0007              ; voice 0 GAIN
@v:
    lda #$90
    jsr dsp_write
    dex
    dex                     ; ADSR1
    lda #$00                ; bit 7 clear: the envelope follows GAIN
    jsr dsp_write
    A16
    txa
    clc
    adc #$0012              ; the next voice's GAIN
    tax
    A8
    cpx #$0047
    bne @v
    rts

; mus_reinst: after a fade, music_on came back on (the pause menu resumes the
; song where it stopped): every music voice gets its instrument, so its ADSR,
; back. (load_inst resets the vibrato depth to the instrument's own.)
mus_reinst:
    stz mus_faded
    stz a3
@l:
    lda a3
    TAXB
    lda mus_inst,x
    jsr load_inst
    inc a3
    lda a3
    cmp #$04
    bne @l
    rts

; ------------------------------------------------------------------
; sfx_result: the result card's jingle, under two seconds, on the music voices
; (it replaces whatever song is on; the card is otherwise silent), then it
; fades out by itself.  A = 0 finished, 1 failed, 2 new record (anything
; else plays the finish). Keeps X and Y.
sfx_result:
    cmp #$03
    bcc @ok
    lda #$00
@ok:
    clc
    adc #SONG_JINGLE_WIN
    jml music_play

; ------------------------------------------------------------------
audio_tick:
    lda apu_ok
    bne @on
    rtl
@on:
    phx
    phy
    stz kon_mask
    stz kof_mask
    lda music_on
    beq @sfx
    lda mus_faded
    beq @swell
    jsr mus_reinst
@swell:
    lda mus_mv
    cmp mus_mvt
    bcs @run
    inc a
    sta mus_mv
    jsr set_mvol
@run:
    jsr mus_bend            ; glides and vibrato, on the voices already playing
    dec mus_wait
    bne @sfx
    jsr music_step
    lda mus_step            ; next step odd = this one was even
    lsr a
    lda mus_tempo
    bcs @wait
    lda mus_tempo+1
@wait:
    sta mus_wait
@sfx:
    jsr sfx_update
    lda kof_mask
    cmp kof_sh
    beq @kon
    sta kof_sh
    ldx #DSP_KOF
    jsr dsp_write           ; also clears last frame's key-offs
@kon:
    lda kon_mask
    beq @done
    ldx #DSP_KON
    jsr dsp_write
@done:
    ply
    plx
    rtl

; ------------------------------------------------------------------
; mus_bend: once a frame, voices 0-2: move a gliding pitch on, add vibrato
; to a note held past VIB_DELAY, and write the pitch if either did anything.
mus_bend:
    lda mus_vph
    inc a
    cmp #$0C
    bcc @ph
    lda #$00
@ph:
    sta mus_vph
    stz a3
@v:
    lda a3
    TAXB
    stz a6                  ; anything to write?
    lda mus_age,x
    inc a
    beq @old
    sta mus_age,x
@old:
    lda mus_gc,x
    beq @noglide
    dec mus_gc,x
    sta a6                  ; frames that were left (1 = this is the last)
    A16
    txa
    asl a
    tay
    lda mus_pit,y
    clc
    adc mus_gd,y
    sta mus_pit,y
    A8
    lda a6
    cmp #$01
    bne @noglide
    A16
    lda mus_tgt,y
    sta mus_pit,y
    A8
@noglide:
    A16
    txa
    asl a
    tay
    lda mus_pit,y
    sta a0
    A8
    lda mus_vib,x
    beq @write
    lda mus_age,x
    cmp #VIB_DELAY
    bcc @write
    inc a6
    lda #$0A                ; unit = pitch >> (10 - depth)
    sec
    sbc mus_vib,x
    TAYB
    A16
    lda a0
@shift:
    lsr a
    dey
    bne @shift
    sta a1                  ; one unit
    A8
    lda mus_vph
    TAXB
    lda f:vib_wave,x
    beq @write
    bmi @down
    TAXB
    A16
    lda a0
@up1:
    clc
    adc a1
    dex
    bne @up1
    sta a0
    A8
    bra @write
@down:
    and #$7F
    TAXB
    A16
    lda a0
@dn1:
    sec
    sbc a1
    dex
    bne @dn1
    sta a0
    A8
@write:
    lda a6
    beq @next
    lda a3
    jsr voice_pitch
@next:
    inc a3
    lda a3
    cmp #$03
    jne @v
    rts

; units up, or $80 + units down, over 12 frames (5 Hz)
vib_wave:
    .byte 0, 1, 2, 2, 2, 1, 0, $81, $82, $82, $82, $81

; ------------------------------------------------------------------
music_step:
    lda mus_step
    bne @steps
    A16                     ; a new bar: point the channels at its patterns
    lda mus_bar
    asl a
    asl a
    asl a
    clc
    adc mus_song
    tax
    lda f:music_data+HDR_ORDER,x
    sta mus_ptr
    lda f:music_data+HDR_ORDER+2,x
    sta mus_ptr+2
    lda f:music_data+HDR_ORDER+4,x
    sta mus_ptr+4
    lda f:music_data+HDR_ORDER+6,x
    sta mus_ptr+6
    A8
@steps:
    stz a3
@ch:
    lda a3
    TAXB
    lda mus_rest,x
    beq @play
    dec mus_rest,x
    bra @next
@play:
    jsr mus_event
@next:
    inc a3
    lda a3
    cmp #$04
    bne @ch
    inc mus_step
    lda mus_step
    cmp mus_bsteps
    bcc @x
    stz mus_step
    A16
    inc mus_bar
    lda mus_bar
    cmp mus_len
    bcc @x16
    lda mus_loop
    cmp #$FFFF
    beq @end                ; a jingle: no loop
    sta mus_bar
@x16:
    A8
@x:
    rts
@end:
    A8
    stz music_on
    jmp mus_fade

; mus_byte: the next pattern byte of channel a3 -> A
mus_byte:
    lda a3
    asl a
    TAXB
    A16
    lda mus_ptr,x
    inc mus_ptr,x
    tax
    A8
    lda f:music_data,x
    rts

; mus_event: play channel a3's pattern bytes up to and including one that
; takes time
mus_event:
    jsr mus_byte
    cmp #$00
    beq @hold
    jmi @high
    cmp #$01
    beq @off
    cmp #$4A
    bcc @note
    cmp #$59
    beq @inst
    bcs @ctrl
    sec                     ; $4A-$58: hold 2-16, this step included
    sbc #$49
    pha
    lda a3
    TAXB
    pla
    sta mus_rest,x
@hold:
    rts
@off:
    lda a3
    TAXB
    lda f:voice_bit,x
    ora kof_mask
    sta kof_mask
    rts
@inst:
    jsr mus_byte
    jsr load_inst
    bra mus_event
@ctrl:                      ; $60+n glide, $68+n vibrato
    pha
    lda a3
    TAXB
    pla
    pha
    and #$07
    sta a2
    pla
    cmp #$68
    lda a2
    bcs @vib
    sta mus_gl,x
    bra mus_event
@vib:
    sta mus_vib,x
    bra mus_event
@note:
    jsr note_pitch          ; a0 = pitch
    A16
    lda a0
    sta mus_pit,y
    A8
    stz mus_gc,x
    stz mus_age,x
    lda a3
    jsr voice_pitch
@kon:
    lda a3
    TAXB
    lda f:voice_bit,x
    ora kon_mask
    sta kon_mask
    rts
@high:
    cmp #$F0
    bcs @vol
    cmp #$E8
    bcs @tempo
    cmp #$A0
    bcs @legato
    jsr drum_hit
    bra @kon
@tempo:
    and #$07
    asl a
    A16
    and #$00FF
    clc
    adc mus_song
    tax
    lda f:music_data+HDR_TEMPO,x
    sta mus_tempo
    A8
    jmp mus_event
@vol:
    and #$0F
    pha
    lda a3
    TAXB
    pla
    sta mus_vol,x
    lda mus_inst,x          ; a held note changes level too
    A16
    and #$00FF
    asl a
    asl a
    asl a
    tay
    A8
    phx
    tyx
    lda f:instruments+3,x
    plx
    jsr scale_vol
    jsr voice_vol
    jmp mus_event
@legato:                    ; a new pitch, no new attack
    sec
    sbc #$9E
    jsr note_pitch
    A16
    lda a0
    sta mus_tgt,y
    A8
    lda mus_gl,x
    beq @snap
    sta a2                  ; delta = (target - pitch) / 2^n, over 2^n frames
    lda #$01
    sta a2+1
    A16
    lda a0
    sec
    sbc mus_pit,y
@half:
    cmp #$8000
    ror a
    A8
    asl a2+1
    dec a2
    A16
    bne @half
    sta mus_gd,y
    A8
    lda a2+1
    sta mus_gc,x
    rts
@snap:
    A16
    lda a0
    sta mus_pit,y
    A8
    stz mus_gc,x
    lda a3
    jmp voice_pitch

; note_pitch: A = note (2 = C2), a3 = voice -> a0 = pitch for its
; instrument, X = voice, Y = voice * 2
note_pitch:
    sec
    sbc #$02
    A16
    and #$00FF
    asl a
    tax
    lda f:pitch_table,x
    sta a0
    lda a3
    and #$00FF
    tax
    asl a
    tay
    A8
    lda mus_tune,x
    beq @x
    sta a2
@l:
    A16
    lsr a0
    A8
    dec a2
    bne @l
@x:
    rts

; A = $80.. drum id, on channel a3 (voice 3): rows of 8 in drum_tab
drum_hit:
    and #$1F
    asl a
    asl a
    asl a
    TAXB
    A16
    lda f:drum_tab,x        ; srcn, clock
    sta a4
    lda f:drum_tab+2,x      ; pitch
    sta a0
    lda f:drum_tab+4,x      ; ADSR
    sta a1
    A8
    lda f:drum_tab+6,x
    pha
    lda a3
    TAXB
    pla
    jsr scale_vol
    pha
    lda a4
    cmp #$FF
    beq @noise
    lda f:voice_bit,x
    eor #$FF
    and non_sh
    jsr set_non
    lda a3
    jsr voice_pitch
    bra @env
@noise:
    lda f:voice_bit,x
    ora non_sh
    jsr set_non
    lda a4+1
    ldx #DSP_FLG            ; noise clock only: keep echo writes on (bit 5 clear)
    jsr dsp_write
@env:
    pla
    jsr voice_vol
    lda a3+1
    ora #$04
    tax
    lda a4
    cmp #$FF
    beq @adsr
    jsr dsp_write           ; drum sample
@adsr:
    inx
    lda a1
    jsr dsp_write
    inx
    lda a1+1
    jmp dsp_write           ; adsr2 sets the decay

voice_bit:
    .byte $01,$02,$04,$08,$10,$20,$40,$80

; ------------------------------------------------------------------
; sfx_play: A = effect id. Keeps X, Y and the game's tmp registers.
sfx_play:
    phx
    phy
    pha
    lda apu_ok
    bne @go
    pla
    ply
    plx
    rtl
@go:
    pla
@layer:
    sta a6
    A16
    and #$00FF
    asl a
    asl a
    asl a
    tax
    lda f:sfx_table,x
    sta a4
    lda f:sfx_table+2,x
    sta a5
    lda f:sfx_table+4,x
    sta a2                  ; flags, the layer that plays with it
    lda f:sfx_table+6,x
    sta a1                  ; script
    A8
    lda a2
    bpl @tonal
    lda #$03                ; noise has one voice
    bra @have
@tonal:                     ; the next free slot, or the next one round
    jsr next_slot
    lda sfx_id,x
    cmp #$FF
    beq @free
    jsr next_slot
    lda sfx_id,x
    cmp #$FF
    beq @free
    jsr next_slot
@free:
    lda sfx_next
@have:
    sta a6+1                ; slot 0-3
    TAXB
    lda a6
    sta sfx_id,x
    lda a6+1
    clc
    adc #$04
    sta a3                  ; voice
    lda f:voice_bit,x       ; bit << 4 = the voice's
    asl a
    asl a
    asl a
    asl a
    sta a0                  ; voice bit
    lda kof_sh              ; a key-off still held would silence the strike
    and a0
    beq @nokof
    lda kof_sh
    eor a0
    sta kof_sh
    ldx #DSP_KOF
    jsr dsp_write
@nokof:
    lda a2                  ; echo wanted?
    and #$40
    beq @dry
    lda evol_sh
    bne @wet
    lda #$28                ; no song has set the echo up yet
    jsr set_evol
    ldx #$0D
    lda #$40
    jsr dsp_write
@wet:
    lda eon_sh
    ora a0
    bra @eon
@dry:
    lda a0
    eor #$FF
    and eon_sh
@eon:
    cmp eon_sh
    beq @eok
    jsr set_eon
@eok:
    lda a2
    bpl @nn
    lda non_sh
    ora a0
    jsr set_non
@nn:
    lda a0
    pha
    jsr voice_setup
    lda a6+1                ; first script line
    asl a
    TAYB
    A16
    lda a1
    sta sfx_ptr,y
    A8
    jsr sfx_line
    pla
    ldx #DSP_KON
    jsr dsp_write
    lda a2+1                ; another layer?
    jne @layer
    ply
    plx
    rtl

; next_slot: sfx_next steps round 0-2; X = it
next_slot:
    lda sfx_next
    inc a
    cmp #$03
    bcc @ok
    lda #$00
@ok:
    sta sfx_next
    TAXB
    rts

; sfx_line: start slot a6+1's next script line (a6+1 = slot, Y = slot * 2).
; Carry clear: the script is over. Carry set: A = its length byte
; (bit 7: strike again).
sfx_line:
    A16
    lda sfx_ptr,y
    tax
    clc
    adc #6
    sta sfx_ptr,y
    lda f:sfx_scripts+4,x
    sta sfx_slide,y
    lda f:sfx_scripts+2,x
    beq @keep
    sta sfx_pitch,y
@keep:
    A8
    lda f:sfx_scripts,x
    bne @go
    clc
    rts
@go:
    pha
    lda f:sfx_scripts+1,x
    pha
    lda a6+1
    TAXB
    lda 2,s
    and #$7F
    sta sfx_t,x
    pla
    beq @novol
    pha
    lda a6+1
    clc
    adc #$04
    sta a3
    pla
    phy
    jsr voice_vol
    ply
@novol:
    jsr sfx_tone
    pla
    sec
    rts

; sfx_tone: write slot a6+1's pitch, or for the noise slot its clock (the
; high byte). Y = slot * 2; keeps Y.
sfx_tone:
    A16
    lda sfx_pitch,y
    sta a0
    A8
    lda a6+1
    cmp #$03
    beq @noise
    clc
    adc #$04
    jmp voice_pitch
@noise:
    lda a0+1
    and #$1F                ; echo writes stay on
    ldx #DSP_FLG
    jmp dsp_write

sfx_update:
    stz a6+1
@slot:
    lda a6+1
    TAXB
    lda sfx_id,x
    cmp #$FF
    beq @next
    A16
    txa
    asl a
    tay
    A8
    dec sfx_t,x
    beq @line
    A16
    lda sfx_pitch,y
    clc
    adc sfx_slide,y
    sta sfx_pitch,y
    lda sfx_slide,y
    A8
    bne @tone               ; (Z from the 16-bit load: A8 keeps it)
    lda a6+1                ; a flat tone needs no write; noise shares its
    cmp #$03                ; clock with the drums, so it always does
    bne @next
@tone:
    jsr sfx_tone
    bra @next
@line:
    jsr sfx_line
    bcc @over
    bpl @next
    lda a6+1
    TAXB
    lda f:voice_bit+4,x
    ora kon_mask
    sta kon_mask
    bra @next
@over:
    lda a6+1
    TAXB
    lda #$FF
    sta sfx_id,x
    lda f:voice_bit+4,x
    ora kof_mask
    sta kof_mask
@next:
    inc a6+1
    lda a6+1
    cmp #$04
    bne @slot
    rts

; ------------------------------------------------------------------
; Tables made by tools/audio.py (its SFX, DRUMS and songs.py's settings), far
; data in the AUDIO bank:
;   sfx_table, rows of 8: source, ADSR1, ADSR2, volume, flags ($80 noise on
;     voice 7, $40 echo), id of another layer to play with it (0 = none),
;     script.w (offset from sfx_scripts)
;   sfx_scripts, lines of 6: frames (bit 7: strike again), volume (0 = as it
;     is), pitch.w (0 = carry on), slide per frame.w; frames 0 ends it. For
;     noise the high byte of the pitch is the clock.
;   drum_tab, rows of 8: source ($FF = noise), noise clock, pitch.w, ADSR1,
;     ADSR2, volume, 0
;   song_mvol: master volume per song; $7F is full scale, the event songs sit
;     lower so stacked effects don't clip. song_swell: where it climbs from.
.include "audio_tables.inc"
