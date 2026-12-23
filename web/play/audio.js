// The SNES's sound, from the core's 32 kHz stereo frames to the sound card's
// rate. tp.js posts each SNES frame's samples (interleaved Float32); a small
// rate nudge keeps the queue near its target so it never runs dry or piles up.
class TPAudio extends AudioWorkletProcessor {
  constructor(opts) {
    super();
    this.inRate = opts.processorOptions.inRate;
    this.buf = new Float32Array(1 << 15);     // stereo ring, 16k frames
    this.mask = this.buf.length - 1;
    this.r = 0;                               // read position, fractional frames * 2
    this.w = 0;                               // write position (samples)
    this.pos = 0;                             // fractional read frame
    this.target = Math.round(this.inRate * 0.07);   // ~70 ms queued
    this.primed = false;
    this.port.onmessage = e => {
      const d = e.data;
      if (d === 'flush') { this.w = this.r = 0; this.pos = 0; this.primed = false; return; }
      for (let i = 0; i < d.length; i++) this.buf[(this.w + i) & this.mask] = d[i];
      this.w += d.length;
      // too far behind (a stall): drop the backlog down to the target
      const queued = (this.w - this.r) >> 1;
      if (queued > this.target * 4) { this.r = this.w - this.target * 2; this.pos = 0; }
    };
  }
  process(inputs, outputs) {
    const out = outputs[0], L = out[0], R = out[1] || out[0], n = L.length;
    let queued = (this.w - this.r) >> 1;
    if (!this.primed) {
      if (queued < this.target) { L.fill(0); R.fill(0); return true; }
      this.primed = true;
    }
    const nudge = 1 + Math.max(-0.005, Math.min(0.005, (queued - this.target) / this.target * 0.005));
    const step = this.inRate / sampleRate * nudge;
    const buf = this.buf, mask = this.mask;
    for (let i = 0; i < n; i++) {
      if (((this.w - this.r) >> 1) < 2) {       // ran dry: silence until it refills
        this.primed = false;
        for (; i < n; i++) { L[i] = 0; R[i] = 0; }
        break;
      }
      const a = this.r & mask, b = (this.r + 2) & mask, f = this.pos;
      L[i] = buf[a] + (buf[b] - buf[a]) * f;
      R[i] = buf[a + 1] + (buf[b + 1] - buf[a + 1]) * f;
      this.pos += step;
      const whole = this.pos | 0;
      this.pos -= whole;
      this.r += whole * 2;
    }
    return true;
  }
}
registerProcessor('tp-audio', TPAudio);
