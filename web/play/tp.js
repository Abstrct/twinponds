// Twin Ponds in a web page. The cartridge's own ROM runs inside (core.wasm: snes9x, built by
// tools/web/build_core.sh), so it plays exactly as it does on a SNES. This file is everything around
// it: the picture, the sound, the cabin wall, and controls for keyboards, gamepads and touch screens.
// The controls follow the screen: during an event they say what that event's sign says (game.json,
// from tools/art_cards.py) and nothing the sign leaves out.
(() => {
'use strict';

// retropad ids, as the core reads them
const ID = { B: 0, Y: 1, SELECT: 2, START: 3, UP: 4, DOWN: 5, LEFT: 6, RIGHT: 7, A: 8, X: 9, L: 10, R: 11 };
const BIT = Object.fromEntries(Object.entries(ID).map(([k, v]) => [k, 1 << v]));
const DIRS = BIT.UP | BIT.DOWN | BIT.LEFT | BIT.RIGHT;
const NAMES = ['UP', 'DOWN', 'LEFT', 'RIGHT', 'A', 'B', 'X', 'Y', 'START', 'SELECT', 'L', 'R'];

const params = new URLSearchParams(location.search);
const EMBED = params.has('embed');
const ROM_URL = '../twin_ponds.sfc';
const VER = new URL(document.currentScript.src).search;      // ?v=... once deployed (tools/web/stamp.py): core.wasm and audio.js go with this file
const store = {
  get(k, d) { try { const v = localStorage.getItem('tp:' + k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem('tp:' + k, JSON.stringify(v)); } catch (e) {} },
};
const $ = s => document.querySelector(s);
const el = (tag, cls, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; };
const app = $('#app');
if (EMBED) {
  app.classList.add('embed');
  document.body.style.overscrollBehavior = 'auto';   // the home page still scrolls under the pointer
}

// ---------------------------------------------------------------- settings
const settings = Object.assign({ sound: true, haptics: true, padSize: 1, pad: 'auto' }, store.get('settings', {}));
const saveSettings = () => store.set('settings', settings);

// ---------------------------------------------------------------- keyboard
// Arrows for the d-pad; the face buttons on WASD where they sit on the pad
// (W top X, A left Y, S bottom B, D right A), with Q E for L R.
const DEFAULT_KEYS = {
  UP: ['ArrowUp'], DOWN: ['ArrowDown'], LEFT: ['ArrowLeft'], RIGHT: ['ArrowRight'],
  A: ['d', ' '], B: ['s'], X: ['w'], Y: ['a'], L: ['q'], R: ['e'],
  START: ['Enter'], SELECT: ['Tab', 'Shift'],
};
let keymap = Object.assign({}, DEFAULT_KEYS, store.get('keys', {}));
const keyName = e => (e.key.length === 1 ? e.key.toLowerCase() : e.key);
const keyLabel = k => ({ ' ': 'Space', ArrowUp: '↑', ArrowDown: '↓', ArrowLeft: '←', ArrowRight: '→', Enter: 'Enter',
  Tab: 'Tab', Shift: 'Shift', Backspace: '⌫', Escape: 'Esc', Control: 'Ctrl', Alt: 'Alt', Meta: 'Cmd' }[k] || k.toUpperCase());
let keyBits = 0;
let latch = 0;                  // pressed since the last frame: a tap shorter than a frame still counts
const held = new Set();
let rebinding = null;           // a button name while the keys dialog waits for a key
function keyBitsNow() {
  let b = 0;
  for (const n of NAMES) for (const k of keymap[n] || []) if (held.has(k)) b |= BIT[n];
  return b;
}
function onKey(e, down) {
  if (rebinding && down) { e.preventDefault(); finishRebind(keyName(e)); return; }
  if (e.metaKey || e.ctrlKey || e.altKey) return;          // the browser's shortcuts stay the browser's
  if (e.target.closest && e.target.closest('input, select, textarea, .dialog')) return;
  const k = keyName(e);
  if (ctx.kind === 'name' && typeKey(e, k, down)) return;
  if (down && !e.repeat && k === 'f' && !boundAnywhere('f')) { toggleFullscreen(); return; }
  if (down && !e.repeat && k === 'm' && !boundAnywhere('m')) { setSound(!settings.sound); return; }
  const bound = boundAnywhere(k);
  if (bound || k.startsWith('Arrow') || k === ' ') e.preventDefault();
  if (!bound) return;
  if (down) held.add(k); else held.delete(k);
  const was = keyBits;
  keyBits = keyBitsNow();
  latch |= keyBits & ~was;
  if (down) lastInput('keys');
}
// On the name screen the keyboard types: a letter goes to the grid (the page walks the
// grid's cursor there and presses A, as a player would), Backspace presses B.
function typeKey(e, k, down) {
  const N = game.name_entry, ch = k.length === 1 ? k.toUpperCase() : '';
  const typing = (ch && (N.grid.includes(ch) || ch === ' ')) || k === 'Backspace';
  if (!typing) return false;
  e.preventDefault();
  if (down) {
    if (ch && !e.repeat) typeQ.push(ch);
    if (k === 'Backspace') typeQ.push('DEL');
    lastInput('keys');
  } else if (held.delete(k)) keyBits = keyBitsNow();      // a button held from before
  return true;
}
const boundAnywhere = k => NAMES.some(n => (keymap[n] || []).includes(k));
addEventListener('keydown', e => onKey(e, true));
addEventListener('keyup', e => onKey(e, false));
addEventListener('blur', () => { held.clear(); keyBits = 0; });

// ---------------------------------------------------------------- gamepads
// Standard mapping, SNES positions: bottom B, right A, left Y, top X.
const GP = [[0, 'B'], [1, 'A'], [2, 'Y'], [3, 'X'], [4, 'L'], [5, 'R'], [6, 'L'], [7, 'R'],
  [8, 'SELECT'], [9, 'START'], [12, 'UP'], [13, 'DOWN'], [14, 'LEFT'], [15, 'RIGHT']];
let padBits = 0, pad2Bits = 0;
function readPad(p) {
  let b = 0;
  for (const [i, n] of GP) if (p.buttons[i] && p.buttons[i].pressed) b |= BIT[n];
  const x = p.axes[0] || 0, y = p.axes[1] || 0;
  if (Math.hypot(x, y) > 0.45) b |= dirBits(Math.atan2(y, x) * 180 / Math.PI);      // 0 right, 90 down
  return b;
}
// the first gamepad (with the keyboard and the touch pad) is controller 1; a second one is
// controller 2, which can take a turn, or the far side of the badminton net
function pollPads() {
  const all = navigator.getGamepads ? [...navigator.getGamepads()].filter(p => p && p.connected) : [];
  const b = all[0] ? readPad(all[0]) : 0, b2 = all[1] ? readPad(all[1]) : 0;
  if ((b & ~padBits) || (b2 & ~pad2Bits)) lastInput('pad');
  padBits = b; pad2Bits = b2;
  return b;
}
addEventListener('gamepadconnected', () => { toast('Gamepad connected'); if (!coarse) lastInput('pad'); });    // on a phone the touch pad stays until a button is pressed
addEventListener('gamepaddisconnected', () => toast('Gamepad disconnected'));

// an angle (degrees, 0 = right, 90 = down) -> d-pad bits; diagonals get 40 of the 360
function dirBits(a) {
  a = (a + 360) % 360;
  const DIAG = 20;
  let b = 0;
  if (a < 45 + DIAG || a > 315 - DIAG) b |= BIT.RIGHT;
  if (a > 45 - DIAG && a < 135 + DIAG) b |= BIT.DOWN;
  if (a > 135 - DIAG && a < 225 + DIAG) b |= BIT.LEFT;
  if (a > 225 - DIAG && a < 315 + DIAG) b |= BIT.UP;
  return b;
}

// ---------------------------------------------------------------- which input is in use
let inputMode = 'keys';
const coarse = matchMedia('(pointer: coarse)').matches;
function lastInput(m) {
  if (m === inputMode) return;
  const was = touchShown();
  inputMode = m;
  app.dataset.input = m;
  if (touchShown() !== was) layout();
  if (game) refreshLabels();
}
// the touch pad shows while touch is the last thing used (or always, or never)
function touchShown() {
  if (EMBED) return false;
  if (settings.pad !== 'auto') return settings.pad === 'on';
  return inputMode === 'touch';
}

// ---------------------------------------------------------------- touch pad
let touchBits = 0;
const pointers = new Map();     // pointerId -> { kind, bits }
const pad = el('div', 'pad');
pad.setAttribute('aria-hidden', 'true');
const dpad = el('div', 'dpad', `
  <svg viewBox="0 0 120 120" aria-hidden="true">
    <path class="cross" d="M42 6h36a4 4 0 0 1 4 4v32h32a4 4 0 0 1 4 4v28a4 4 0 0 1-4 4H82v32a4 4 0 0 1-4 4H42a4 4 0 0 1-4-4V78H6a4 4 0 0 1-4-4V46a4 4 0 0 1 4-4h32V10a4 4 0 0 1 4-4z"/>
    <path class="arm up" d="M44 10h32v32H44z"/><path class="arm down" d="M44 78h32v32H44z"/>
    <path class="arm left" d="M6 44h32v32H6z"/><path class="arm right" d="M82 44h32v32H82z"/>
    <path class="tri up" d="M60 18l9 12H51z"/><path class="tri down" d="M60 102l9-12H51z"/>
    <path class="tri left" d="M14 60l12-9v18z"/><path class="tri right" d="M106 60l-12-9v18z"/>
    <circle class="hub" cx="60" cy="60" r="9"/>
  </svg>
  <div class="dword"></div>`);
const face = el('div', 'face');
const faceBtn = {};
for (const n of ['X', 'Y', 'A', 'B']) {
  const b = el('div', 'fb fb-' + n, `<span class="ltr">${n}</span><span class="word"></span>`);
  b.dataset.b = n;
  face.appendChild(b);
  faceBtn[n] = b;
}
const sys = el('div', 'sys');
const sysBtn = {};
for (const n of ['SELECT', 'START']) {
  const b = el('div', 'sb', `<i></i><span>${n === 'START' ? 'Start' : 'Select'}</span>`);
  b.dataset.b = n;
  sys.appendChild(b);
  sysBtn[n] = b;
}
pad.append(dpad, face, sys);
app.appendChild(pad);

let geo = null;                 // cached centres and radii, from layout()
function measure() {
  const r = e => e.getBoundingClientRect();
  const d = r(dpad);
  geo = { dpad: { x: d.left + d.width / 2, y: d.top + d.height / 2, r: d.width / 2 }, face: {}, sys: {} };
  for (const n in faceBtn) { const b = r(faceBtn[n]); geo.face[n] = { x: b.left + b.width / 2, y: b.top + b.height / 2, r: b.width / 2 }; }
  for (const n in sysBtn) { const b = r(sysBtn[n]); geo.sys[n] = { l: b.left - 12, r: b.right + 12, t: b.top - 14, b: b.bottom + 14 }; }
  const f = r(face);
  geo.faceBox = { x: f.left + f.width / 2, y: f.top + f.height / 2, r: f.width / 2 };
}
function classify(x, y) {
  for (const n in geo.sys) { const s = geo.sys[n]; if (x >= s.l && x <= s.r && y >= s.t && y <= s.b) return 'sys:' + n; }
  const dd = Math.hypot(x - geo.dpad.x, y - geo.dpad.y), fd = Math.hypot(x - geo.faceBox.x, y - geo.faceBox.y);
  if (dd < geo.dpad.r * 1.9 && dd / geo.dpad.r < fd / geo.faceBox.r) return 'dpad';
  if (fd < geo.faceBox.r * 1.9) return 'face';
  return null;
}
function bitsFor(p, x, y) {
  if (p.kind === 'dpad') {
    const dx = x - geo.dpad.x, dy = y - geo.dpad.y;
    if (Math.hypot(dx, dy) < geo.dpad.r * 0.16) return 0;       // the hub: nothing
    return dirBits(Math.atan2(dy, dx) * 180 / Math.PI);
  }
  if (p.kind === 'face') {
    // the button under the finger; between two buttons, both (rolling A to B)
    const ds = Object.entries(geo.face).map(([n, c]) => [n, Math.hypot(x - c.x, y - c.y) / c.r]).sort((a, b) => a[1] - b[1]);
    let b = 0;
    if (ds[0][1] < 1.7) b |= BIT[ds[0][0]];
    if (ds[1][1] < 1.2 && ds[1][1] - ds[0][1] < 0.25) b |= BIT[ds[1][0]];
    return b;
  }
  const n = p.kind.slice(4), s = geo.sys[n];
  return x >= s.l && x <= s.r && y >= s.t && y <= s.b ? BIT[n] : 0;
}
function touchUpdate() {
  let b = 0;
  for (const p of pointers.values()) b |= p.bits;
  if (settings.haptics && (b & ~touchBits) && navigator.vibrate && (!navigator.userActivation || navigator.userActivation.hasBeenActive))
    navigator.vibrate(b & DIRS & ~touchBits ? 6 : 10);
  latch |= b & ~touchBits;
  touchBits = b;
  paintPad();
}
pad.addEventListener('pointerdown', e => {
  if (e.pointerType === 'mouse' && e.button !== 0) return;
  e.preventDefault();
  if (!geo) measure();
  const kind = classify(e.clientX, e.clientY);
  if (!kind) return;
  try { pad.setPointerCapture(e.pointerId); } catch (_) {}
  const p = { kind, bits: 0 };
  p.bits = bitsFor(p, e.clientX, e.clientY);
  pointers.set(e.pointerId, p);
  lastInput('touch');
  touchUpdate();
});
pad.addEventListener('pointermove', e => {
  const p = pointers.get(e.pointerId);
  if (!p) return;
  e.preventDefault();
  const b = bitsFor(p, e.clientX, e.clientY);
  if (b !== p.bits) { p.bits = b; touchUpdate(); }
});
const lift = e => { if (pointers.delete(e.pointerId)) touchUpdate(); };
pad.addEventListener('pointerup', lift);
pad.addEventListener('pointercancel', lift);
pad.addEventListener('lostpointercapture', lift);
pad.addEventListener('contextmenu', e => e.preventDefault());

function paintPad() {
  const b = touchBits | keyBits | padBits;
  for (const d of ['up', 'down', 'left', 'right'])
    dpad.classList.toggle('on-' + d, !!(b & BIT[d.toUpperCase()]));
  for (const n in faceBtn) faceBtn[n].classList.toggle('on', !!(b & BIT[n]));
  for (const n in sysBtn) sysBtn[n].classList.toggle('on', !!(b & BIT[n]));
}

// ---------------------------------------------------------------- the screen's state -> labels
let game = null;                // game.json
let ctx = { kind: 'boot' };
function readCtx(ram) {
  const R = game.ram;
  if (ram[R.demo_on] === 1) return { kind: 'demo' };
  if (ram[R.pause_ok]) {
    if (ram[R.mosaic_sh] === game.pause_mosaic) return { kind: 'paused' };
    const i = ram[R.event_idx];
    if (game.events[i]) return { kind: 'event', idx: i };
  }
  if (onRow(ram, game.name_entry)) return { kind: 'name' };
  if (onRow(ram, game.final)) return { kind: 'final' };
  return { kind: 'menu' };
}
// is this text on the text layer (txt_map: tile = character - 32 + a base)? The guest book's
// hint sits on one row; the last table's REMATCH may be on any
function onRow(ram, what) {
  const S = what.text, from = what.row == null ? 0 : what.row, to = what.row == null ? 27 : what.row;
  for (let y = from; y <= to; y++) {
    const row = game.ram.txt_map + y * 64;
    for (let p = 0; p + S.length <= 32; p++) {
      const base = ram[row + 2 * p] - (S.charCodeAt(0) - 32);
      let ok = true;
      for (let i = 1; i < S.length && ok; i++) ok = ram[row + 2 * (p + i)] === ((S.charCodeAt(i) - 32 + base) & 255);
      if (ok) return true;
    }
  }
  return false;
}
const sameCtx = (a, b) => a.kind === b.kind && a.idx === b.idx;
// the signs are in capitals; a page isn't: HOLD+LET GO -> Hold + let go
const words = w => w ? (w[0] + w.slice(1).toLowerCase()).replace('+', ' + ') : '';
function refreshLabels() {
  const ev = ctx.kind === 'event' ? game && game.events[ctx.idx] : null;
  const was = app.dataset.ctx;
  app.dataset.ctx = ctx.kind;
  if (POPS.has(was) !== POPS.has(ctx.kind)) layout();
  if (ctx.kind !== 'name' && app.classList.contains('typing')) { typeIn.blur(); app.classList.remove('typing'); layout(); }
  // the touch pad: lit parts in colour, the rest grey (still live), the card's words
  const lit = ev ? new Set(ev.lit) : null;
  for (const n in faceBtn) {
    faceBtn[n].classList.toggle('grey', !!lit && !lit.has(n));
    faceBtn[n].querySelector('.word').innerHTML = ev ? words(ev.labels[n]) : '';
  }
  for (const d of ['up', 'down', 'left', 'right']) dpad.classList.toggle('grey-' + d, !!lit && !lit.has(d));
  dpad.querySelector('.dword').innerHTML = ev ? words(ev.labels.dpad) : '';
  pad.classList.toggle('event', !!ev);
  if (ev) { pad.classList.remove('flash'); void pad.offsetWidth; pad.classList.add('flash'); }
  renderLegend(ev);
  if (EMBED && parent !== window) parent.postMessage({ tp: 'controls', ctx: ctx.kind, event: ev, keys: legendKeys() }, location.origin);
}

// the bar under the screen (and the home page's list of keys): this screen's buttons, with the keys
const PART_KEYS = { dpad: ['UP', 'LEFT', 'DOWN', 'RIGHT'] };
function legendKeys() {
  const o = {};
  for (const n of NAMES) o[n] = (keymap[n] || []).map(keyLabel);
  return o;
}
function capsFor(n) {
  if (inputMode === 'pad') return `<kbd class="gp gp-${n}">${gpGlyph(n)}</kbd>`;
  if (inputMode === 'touch') return `<kbd>${n}</kbd>`;
  const ks = keymap[n] || [];
  return ks.slice(0, 2).map(k => `<kbd>${keyLabel(k)}</kbd>`).join('') || '<kbd>–</kbd>';
}
function gpGlyph(n) {
  const at = { A: [14, 8], B: [8, 14], X: [8, 2], Y: [2, 8] }[n];
  if (!at) return { START: 'Start', SELECT: 'Select', L: 'L', R: 'R', UP: '↑', DOWN: '↓', LEFT: '←', RIGHT: '→' }[n];
  const dots = [[14, 8], [8, 14], [8, 2], [2, 8]].map(([x, y]) =>
    `<circle cx="${x}" cy="${y}" r="2.6" ${x === at[0] && y === at[1] ? 'class="hit"' : ''}/>`).join('');
  return `<svg viewBox="0 0 16 16" width="16" height="16">${dots}</svg>`;
}
const legend = el('div', 'legend');
function renderLegend(ev) {
  const item = (caps, label, cls) => `<span class="li ${cls || ''}">${caps}<b>${label}</b></span>`;
  const dcaps = () => inputMode === 'keys' ? PART_KEYS.dpad.filter(d => !ev || ev.lit.includes(d.toLowerCase())).map(capsFor).join('') : '<kbd>✚</kbd>';
  let h = '';
  if (ctx.kind === 'name' && inputMode === 'keys') {
    h += item('<kbd>A–Z</kbd><kbd>0–9</kbd>', 'Type your name') + item('<kbd>⌫</kbd>', 'Rub out') + item(capsFor('START'), 'Done');
  } else if (ev) {
    if (ev.labels.dpad) h += item(dcaps(), words(ev.labels.dpad));
    for (const n of ['A', 'B', 'X', 'Y']) if (ev.labels[n]) h += item(capsFor(n), words(ev.labels[n]));
    h += item(capsFor('START'), 'Pause', 'dim');
  } else {
    h += item(dcaps(), 'D-pad') + item(capsFor('A'), 'A') + item(capsFor('B'), 'B') +
      item(capsFor('X'), 'X') + item(capsFor('Y'), 'Y') + item(capsFor('START'), 'Start');
  }
  const was = bar.offsetHeight;
  legend.innerHTML = h;
  if (bar.offsetHeight !== was && was) layout();          // a wrapped bar takes a line off the screen
}

// ---------------------------------------------------------------- picture
const stage = $('#stage');
const canvas = $('#screen');
const g2d = canvas.getContext('2d', { alpha: false });
let img = null, imgPtr = 0, imgBuf = null;
function draw(M) {
  const w = M._tp_width(), h = M._tp_height(), ptr = M._tp_video();
  if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; img = null; }
  if (!img || imgPtr !== ptr || imgBuf !== M.HEAPU8.buffer) {
    imgPtr = ptr; imgBuf = M.HEAPU8.buffer;
    img = new ImageData(new Uint8ClampedArray(imgBuf, ptr, w * h * 4), w, h);
  }
  g2d.putImageData(img, 0, 0);
}

// ---------------------------------------------------------------- sound
let actx = null, node = null, gain = null, inRate = 32040, soundPeak = 0, soundSent = 0;
async function startAudio() {
  if (actx) { if (actx.state !== 'running') actx.resume().catch(() => {}); return; }
  try {
    if (navigator.audioSession) navigator.audioSession.type = 'playback';   // iOS: play with the ringer off
    actx = new (window.AudioContext || window.webkitAudioContext)({ latencyHint: 'interactive' });
    actx.resume().catch(() => {});
    await actx.audioWorklet.addModule('audio.js' + VER);
    node = new AudioWorkletNode(actx, 'tp-audio', { outputChannelCount: [2], processorOptions: { inRate } });
    gain = actx.createGain();
    gain.gain.value = settings.sound ? 1 : 0;
    node.connect(gain).connect(actx.destination);
  } catch (e) { console.warn('no sound', e); }
}
// browsers hold sound until the first tap, click or key
for (const t of ['pointerdown', 'keydown', 'touchend'])
  addEventListener(t, () => { if (running) { startAudio(); keepAwake(); } }, { capture: true });

// a phone playing on the touch pad keeps its screen on (there's no tap during a long hold)
let wake = null;
function keepAwake() {
  if (wake || EMBED || !coarse || !navigator.wakeLock || document.hidden) return;
  wake = 'asking';
  navigator.wakeLock.request('screen').then(w => { wake = w; w.addEventListener('release', () => { wake = null; }); })
    .catch(() => { wake = null; });
}
function pushAudio(M, n) {
  if (!node || actx.state !== 'running' || !n) return;
  const s = new Int16Array(M.HEAP16.buffer, M._tp_audio(), n * 2);
  const f = new Float32Array(n * 2);
  let peak = soundPeak;
  for (let i = 0; i < f.length; i++) { f[i] = s[i] / 32768; const a = f[i] < 0 ? -f[i] : f[i]; if (a > peak) peak = a; }
  soundPeak = peak; soundSent += n;
  node.port.postMessage(f, [f.buffer]);
}
function setSound(on) {
  settings.sound = on; saveSettings();
  if (gain) gain.gain.value = on ? 1 : 0;
  app.classList.toggle('muted', !on);
  toast(on ? 'Sound on' : 'Sound off');
}

// ---------------------------------------------------------------- records (battery SRAM)
const SRAM_KEY = 'sram';
let sramCopy = null;
const b64 = u8 => { let s = ''; for (let i = 0; i < u8.length; i += 0x8000) s += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000)); return btoa(s); };
const unb64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
function loadSram(M) {
  const n = M._tp_sram_size(); if (!n) return;
  const saved = store.get(SRAM_KEY, null);
  if (saved) { const d = unb64(saved); M.HEAPU8.set(d.subarray(0, n), M._tp_sram()); }
  sramCopy = M.HEAPU8.slice(M._tp_sram(), M._tp_sram() + n);
}
function saveSram(M) {
  const n = M._tp_sram_size(); if (!n || !sramCopy) return;
  const cur = M.HEAPU8.subarray(M._tp_sram(), M._tp_sram() + n);
  let same = true;
  for (let i = 0; i < n; i++) if (cur[i] !== sramCopy[i]) { same = false; break; }
  if (same) return;
  sramCopy = cur.slice();
  store.set(SRAM_KEY, b64(sramCopy));
}

// ---------------------------------------------------------------- typing a name
const typeQ = [];               // letters, ' ', 'DEL', 'START' still to put in
let macWait = 0, macSteps = 0;
// this frame's buttons while there's typing to do (-1: none)
function macroBits() {
  if (!typeQ.length) return -1;
  if (ctx.kind !== 'name') { typeQ.length = 0; return -1; }
  if (macWait > 0) { macWait--; return 0; }               // let go between presses
  const N = game.name_entry, ram = M.HEAPU8, w = M._tp_wram();
  const t = typeQ[0], len = ram[w + N.len];
  const press = b => { typeQ.shift(); macSteps = 0; macWait = 2; return b; };
  if (t === 'START') return press(BIT.START);
  if (t === 'DEL') return len ? press(BIT.B) : (typeQ.shift(), 0);   // B on a blank name would back out
  if (len >= N.max) { typeQ.length = 0; return 0; }
  const i = t === ' ' ? -1 : N.grid.indexOf(t);
  const tx = i < 0 ? 0 : i % N.cols, ty = i < 0 ? 3 : (i / N.cols) | 0;
  const cx = ram[w + N.cx], cy = ram[w + N.cy];
  if (cx === tx && cy === ty) return press(BIT.A);
  if (++macSteps > 40) { typeQ.length = 0; macSteps = 0; return 0; }
  macWait = 1;
  if (cy !== ty) return (ty - cy + 4) % 4 <= 2 ? BIT.DOWN : BIT.UP;
  const width = cy === 3 ? 3 : N.cols;
  return (tx - cx + width) % width <= width / 2 ? BIT.RIGHT : BIT.LEFT;
}
function nameNow() {
  const N = game.name_entry, ram = M.HEAPU8, w = M._tp_wram();
  let s = '';
  for (let i = 0; i < ram[w + N.len]; i++) s += String.fromCharCode(ram[w + N.name + i]);
  return s;
}

// phones: the TYPE YOUR NAME button brings up the phone's keyboard on a hidden field
const typeBtn = el('button', 'typebtn', 'Type your name');
typeBtn.type = 'button';
const typeIn = el('input', 'typein');
Object.assign(typeIn, { type: 'text', autocomplete: 'off', spellcheck: false, enterKeyHint: 'done' });
typeIn.setAttribute('autocapitalize', 'characters');
typeIn.setAttribute('autocorrect', 'off');
typeIn.setAttribute('aria-label', 'Your name');
app.append(typeBtn, typeIn);
let typed = '';
typeBtn.addEventListener('click', () => {
  typed = nameNow();
  typeIn.value = typed;
  typeIn.focus();
  app.classList.add('typing');
});
typeIn.addEventListener('input', () => {
  const N = game.name_entry;
  const v = typeIn.value.toUpperCase().split('').filter(c => N.grid.includes(c) || c === ' ').join('').slice(0, N.max);
  let p = 0;
  while (p < typed.length && p < v.length && typed[p] === v[p]) p++;
  for (let i = p; i < typed.length; i++) typeQ.push('DEL');
  for (const c of v.slice(p)) typeQ.push(c);
  typed = v;
  if (typeIn.value !== v) typeIn.value = v;
});
typeIn.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); typeQ.push('START'); typeIn.blur(); } });
typeIn.addEventListener('blur', () => { app.classList.remove('typing'); setTimeout(layout, 300); });

// ---------------------------------------------------------------- the frame loop
let M = null, running = false, away = false, testBits2 = 0, frames = 0, step = 1000 / 60.0988, acc = 0, last = 0;
function frame() {
  const typing = macroBits();
  const bits = typing >= 0 ? typing : keyBits | touchBits | pollPads() | latch;
  latch = 0;
  const two = typing >= 0 ? 0 : pad2Bits | testBits2;
  if (TP.trace) TP.trace.push(bits | two << 16);          // a test can keep every frame's buttons, to play them back elsewhere
  const n = M._tp_run(bits, two);
  pushAudio(M, n);
  frames++;
  if ((frames & 3) === 0) {
    const ram = M.HEAPU8.subarray(M._tp_wram(), M._tp_wram() + 0x2000), c = readCtx(ram);
    if (ram[game.idle + 1] > 1) ram[game.idle + 1] = 0;    // left alone, the title goes on to show the events off: here they stay a surprise
    if (!sameCtx(c, ctx)) { ctx = c; refreshLabels(); }
  }
  if (frames % 120 === 0) saveSram(M);
}
function tick(t) {
  requestAnimationFrame(tick);
  if (!running || away) { last = t; return; }
  let dt = t - last; last = t;
  if (dt > 250) dt = step;                     // back from a stall: don't race to catch up
  acc += dt;
  // a frame per refresh at 60 Hz (2 ms of slack for jittery timers), one every other at 120
  if (acc < step - 2) return;
  let n = 0;
  while (acc >= step - 2 && n < 4) { frame(); acc -= step; n++; }
  if (acc > step * 2) acc = 0;
  if (acc < -step) acc = -step;
  draw(M);
  if (inputMode === 'pad' || inputMode === 'keys') paintPad();
}
document.addEventListener('visibilitychange', () => {
  if (document.hidden) { if (M) saveSram(M); if (actx) actx.suspend().catch(() => {}); }
  else if (actx && running) actx.resume().catch(() => {});
});
addEventListener('pagehide', () => { if (M) saveSram(M); });

async function boot() {
  const status = $('#status');
  try {
    // game.json first (never stale): it names the ROM it was made from
    const gameData = fetch('game.json', { cache: 'no-cache' }).then(r => r.json());
    const [mod, gd, rom] = await Promise.all([
      TPCore({ locateFile: f => f + VER }),
      gameData,
      gameData.then(g => fetch(ROM_URL + '?v=' + g.rom)).then(r => { if (!r.ok) throw new Error('ROM ' + r.status); return r.arrayBuffer(); }),
    ]);
    M = mod; game = gd;
    const bytes = new Uint8Array(rom);
    const p = M._tp_alloc(bytes.length);
    M.HEAPU8.set(bytes, p);
    if (!M._tp_load(p, bytes.length)) throw new Error('the ROM did not load');
    loadSram(M);
    inRate = M._tp_sample_rate();
    step = 1000 / M._tp_fps();
    running = !params.has('hold');     // ?hold: frames only from TP.run (tests)
    status.remove();
    app.classList.add('running');
    refreshLabels();
  } catch (e) {
    status.textContent = 'The game did not start (' + e.message + '). Reload the page to try again.';
    console.error(e);
  }
}

// ---------------------------------------------------------------- the last table, as a picture
// A phone gets its share sheet; a computer saves a PNG.
const shareBtn = el('button', 'sharebtn', coarse && navigator.share ? 'Share the standings' : 'Save the standings');
shareBtn.type = 'button';
app.append(shareBtn);
function picture() {
  const k = 4, w = 1200, h = 896, foot = 84;
  const big = document.createElement('canvas');            // whole pixels first, then 4:3 as a television shows it
  big.width = canvas.width * k; big.height = canvas.height * k;
  const b = big.getContext('2d');
  b.imageSmoothingEnabled = false;
  b.drawImage(canvas, 0, 0, big.width, big.height);
  const c = document.createElement('canvas');
  c.width = w; c.height = h + foot;
  const g = c.getContext('2d');
  g.imageSmoothingQuality = 'high';
  g.drawImage(big, 0, 0, w, h);
  g.fillStyle = '#080818'; g.fillRect(0, h, w, foot);
  g.fillStyle = '#f8d868'; g.font = '700 34px "National Park", system-ui, sans-serif'; g.textBaseline = 'middle';
  g.fillText('The May 2-4 Games', 36, h + foot / 2 + 2);
  g.textAlign = 'right'; g.fillStyle = '#d4d0dc'; g.font = '400 30px "National Park", system-ui, sans-serif';
  g.fillText(new Date().toLocaleDateString('en-CA', { year: 'numeric', month: 'long', day: 'numeric' }), w - 36, h + foot / 2 + 2);
  return new Promise(ok => c.toBlob(ok, 'image/png'));
}
async function sharePicture() {
  const blob = await picture();
  const f = new File([blob], 'twin-ponds-standings.png', { type: 'image/png' });
  if (coarse && navigator.canShare && navigator.canShare({ files: [f] })) {
    try { await navigator.share({ files: [f], title: 'Twin Ponds' }); return; } catch (e) { if (e.name === 'AbortError') return; }
  }
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob); a.download = f.name; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 10000);
  toast('Standings saved');
}
shareBtn.addEventListener('click', () => { shareBtn.blur(); canvas.focus(); sharePicture(); });

// ---------------------------------------------------------------- layout
const bar = $('#bar');
bar.prepend(legend);
// Everything is placed from the size of the page itself. Safari's zoom changes innerWidth and the
// visual viewport, and a page laid out from those ends up small and off in a corner.
const POPS = new Set(['name', 'final']);           // screens with a button of their own: type your name, save the standings
function layout() {
  const W = app.clientWidth, full = app.clientHeight, vv = window.visualViewport;
  const typing = app.classList.contains('typing');
  const H = typing && vv && vv.scale < 1.02 ? Math.min(full, vv.height) : full;      // the phone's keyboard covers the rest
  const touch = touchShown(), upright = full >= W;
  app.classList.toggle('touch', touch);
  app.classList.toggle('landscape', touch && !upright);
  const sa = safeArea();
  let sx, sy, sw, sh;
  const ASPECT = 4 / 3, BAR = 48;                 // BAR: the row of small buttons along the top
  const pop = touch && !typing && POPS.has(app.dataset.ctx);
  const WORD = pop && upright ? 60 : 28, SYS = 46;        // over the pad, the d-pad's word or that button; under it, SELECT and START
  const grow = 0.85 + 0.15 * settings.padSize;
  if (EMBED) {
    sw = W; sh = W / ASPECT;
    if (sh > H) { sh = H; sw = H * ASPECT; }
    sx = (W - sw) / 2; sy = (H - sh) / 2;
  } else if (!touch) {
    const barH = Math.max(bar.offsetHeight, 58), top = $('#top').offsetHeight || 0;
    const aw = W - 32, ah = H - barH - top - 18;
    sw = aw; sh = aw / ASPECT;
    if (sh > ah) { sh = ah; sw = ah * ASPECT; }
    // whole multiples of the SNES's 224 lines look sharpest when they fit
    const k = Math.floor(sh / 224);
    if (k >= 2 && k * 224 >= sh * 0.9) { sh = k * 224; sw = sh * ASPECT; }
    sx = (W - sw) / 2; sy = top + Math.max(8, (ah - sh) / 2 + 4);
  } else if (upright) {
    // held upright: the screen across the top, the pad under it
    sy = sa.t + BAR;
    sh = Math.min(W / ASPECT, typing ? H - sy - 8 : Math.max(full * 0.5, full - sy - sa.b - 420));
    sh = Math.min(sh, typing ? sh : full - sy - sa.b - 200); sw = sh * ASPECT;
    sx = (W - sw) / 2;
    const padTop = sy + sh, padH = full - sa.b - padTop;
    const d = Math.min(W / 2 - 18, padH - WORD - SYS - 8, Math.min(W * 0.42, 230) * grow);
    const cy = padTop + (padH - WORD - d - SYS) * 0.4 + WORD + d / 2, x = Math.max(d / 2 + 12, Math.min(W * 0.25, d / 2 + 48));
    placePad(x, W - x, cy, d);
    sysAt('SELECT', W / 2 - 34, cy + d / 2 + 32); sysAt('START', W / 2 + 34, cy + d / 2 + 32);
  } else {
    // on its side: the screen in the middle and a column each side for the d-pad and the buttons,
    // inside the notch. The picture gives way before anything overlaps it
    const edge = Math.max(sa.l, sa.r), room = H - sa.t - (typing ? 0 : sa.b) - (pop ? 54 : 0), GAP = 10;
    const least = typing ? 0 : Math.max(140, Math.min(Math.max(W * 0.14, 126), 170) * grow + 2 * GAP);   // never thinner than the small buttons over it
    sw = Math.min(room * ASPECT, W - 2 * (edge + least)); sh = sw / ASPECT;
    sx = (W - sw) / 2; sy = sa.t + (room - sh) / 2;
    const col = sx - edge, floor = full - sa.b;
    const d = Math.min(col - 2 * GAP, floor - sa.t - BAR - WORD - SYS, Math.min(Math.max(W * 0.16, 134), 190) * grow);
    const cy = Math.max(sa.t + BAR + WORD + d / 2, Math.min(full * 0.58, floor - SYS - d / 2)), x = edge + col / 2;
    placePad(x, W - x, cy, d);
    const y = Math.min(floor - 20, cy + d / 2 + 34);
    sysAt('SELECT', x, y); sysAt('START', W - x, y);
  }
  // typing a name, and saving the standings: a row under the screen on a phone
  const under = sy + sh + (upright ? 32 : 28);
  typeBtn.style.cssText = `left:${W / 2}px;top:${under}px`;
  shareBtn.style.cssText = `left:${W / 2}px;top:${touch ? under : sa.t + BAR / 2 + 4}px`;
  stage.style.cssText = `left:${sx}px;top:${sy}px;width:${sw}px;height:${sh}px`;
  geo = null;
  requestAnimationFrame(() => { if (touch) measure(); });
}
function placePad(lx, rx, y, d) { place(dpad, lx, y, d * 0.95); place(face, rx, y, d); }
function sysAt(n, x, y) { sysBtn[n].style.cssText = `left:${x}px;top:${y}px`; }
function place(e, x, y, d) { e.style.cssText = `left:${x - d / 2}px;top:${y - d / 2}px;width:${d}px;height:${d}px`; }
const probe = el('div', 'safe-probe'); document.body.appendChild(probe);
function safeArea() {
  const cs = getComputedStyle(probe);
  return { t: parseFloat(cs.paddingTop) || 0, r: parseFloat(cs.paddingRight) || 0, b: parseFloat(cs.paddingBottom) || 0, l: parseFloat(cs.paddingLeft) || 0 };
}
new ResizeObserver(layout).observe(app);
if (window.visualViewport) visualViewport.addEventListener('resize', () => { if (app.classList.contains('typing')) layout(); app.classList.toggle('zoomed', zoomed()); });
addEventListener('orientationchange', () => setTimeout(layout, 120));

// Two thumbs on a pad look like a pinch, and quick taps like a double tap. Safari pays no attention to
// user-scalable=no, so nothing here may start a zoom. A page can't undo one either: if it got in
// anyway, two fingers are left alone until they've pinched it back.
const zoomed = () => !EMBED && !!window.visualViewport && visualViewport.scale > 1.02;
if (!EMBED) {
  for (const n of ['gesturestart', 'gesturechange', 'dblclick']) document.addEventListener(n, e => { if (!zoomed()) e.preventDefault(); }, { passive: false });
  document.addEventListener('touchmove', e => { if (e.touches.length > 1 && !zoomed()) e.preventDefault(); }, { passive: false });
}
// a touch anywhere brings the pad back after keys or a gamepad
addEventListener('pointerdown', e => { if (e.pointerType === 'touch') lastInput('touch'); }, { capture: true });

// ---------------------------------------------------------------- top bar, dialogs, toasts
let toastT = 0;
function toast(msg, ms) {
  const t = $('#toast'); if (!t) return;
  t.textContent = msg; t.classList.add('show');
  clearTimeout(toastT); toastT = setTimeout(() => t.classList.remove('show'), ms || 1600);
}
function toggleFullscreen() {
  const d = document;
  if (d.fullscreenElement || d.webkitFullscreenElement) (d.exitFullscreen || d.webkitExitFullscreen).call(d);
  else {
    const r = (document.documentElement.requestFullscreen || document.documentElement.webkitRequestFullscreen);
    if (r) {
      const pr = r.call(document.documentElement, { navigationUI: 'hide' });
      if (pr && pr.then && screen.orientation && screen.orientation.lock && coarse)
        pr.then(() => screen.orientation.lock('landscape').catch(() => {})).catch(() => {});
    }
  }
}
const canFullscreen = !!(document.documentElement.requestFullscreen || document.documentElement.webkitRequestFullscreen);
document.querySelectorAll('[data-act]').forEach(b => b.addEventListener('click', e => {
  const a = b.dataset.act;
  if (a === 'fullscreen') toggleFullscreen();
  if (a === 'sound') setSound(!settings.sound);
  if (a === 'settings') openSettings();
  if (a === 'close') closeDialog();
  b.blur();
}));
if (!canFullscreen) app.classList.add('no-fs');
app.classList.toggle('muted', !settings.sound);

const dialog = $('#settings');
function openSettings() {
  renderSettings();
  dialog.hidden = false;
  app.classList.add('dialog-open');
}
function closeDialog() { dialog.hidden = true; rebinding = null; app.classList.remove('dialog-open'); refreshLabels(); }
dialog.addEventListener('click', e => { if (e.target === dialog) closeDialog(); });
function renderSettings() {
  const body = $('#settings-body');
  const keysRows = NAMES.map(n => `<button class="krow" data-k="${n}"><span>${{ UP: '▲', DOWN: '▼', LEFT: '◀', RIGHT: '▶', START: 'Start', SELECT: 'Select' }[n] || n}</span>
    <span class="kk">${rebinding === n ? '<em>Press a key</em>' : (keymap[n] || []).map(k => `<kbd>${keyLabel(k)}</kbd>`).join('') || '–'}</span></button>`).join('');
  body.innerHTML = `
    <div class="opt"><span>Sound</span><button data-s="sound">${settings.sound ? 'On' : 'Off'}</button></div>
    <div class="opt"><span>Touch pad</span><button data-s="pad">${{ auto: 'When you touch', on: 'Always', off: 'Never' }[settings.pad]}</button></div>
    <div class="opt"><span>Pad size</span><button data-s="size">${['Small', 'Medium', 'Large'][settings.padSize]}</button></div>
    <div class="opt"><span>Vibrate on tap</span><button data-s="haptics">${settings.haptics ? 'On' : 'Off'}</button></div>
    <h3>Keys</h3><p>Click one, then press the key you want.</p>
    <div class="keys">${keysRows}</div>
    <div class="opt"><button data-s="reset-keys">Put the keys back</button></div>
    <p class="note">Gamepads work too, laid out like the SNES pad: B at the bottom, A on the right. Plug in a second for two players. F is full screen and M is sound.</p>`;
  body.querySelectorAll('[data-s]').forEach(b => b.onclick = () => {
    const s = b.dataset.s;
    if (s === 'sound') setSound(!settings.sound);
    if (s === 'pad') settings.pad = { auto: 'on', on: 'off', off: 'auto' }[settings.pad];
    if (s === 'size') settings.padSize = (settings.padSize + 1) % 3;
    if (s === 'haptics') settings.haptics = !settings.haptics;
    if (s === 'reset-keys') { keymap = Object.assign({}, DEFAULT_KEYS); store.set('keys', {}); }
    saveSettings(); renderSettings(); layout();
  });
  body.querySelectorAll('[data-k]').forEach(b => b.onclick = () => { rebinding = b.dataset.k; renderSettings(); });
}
function finishRebind(k) {
  if (k !== 'Escape') {
    for (const n of NAMES) keymap[n] = (keymap[n] || []).filter(x => x !== k);
    keymap[rebinding] = [k];
    const custom = {};
    for (const n of NAMES) if (JSON.stringify(keymap[n]) !== JSON.stringify(DEFAULT_KEYS[n])) custom[n] = keymap[n];
    store.set('keys', custom);
  }
  rebinding = null;
  held.clear(); keyBits = 0;
  renderSettings();
}

// the home page drives the sheet: focus for the keyboard, and a rest while it's scrolled away
addEventListener('message', e => {
  if (e.origin !== location.origin || !e.data || !e.data.tp) return;
  if (e.data.tp === 'focus') { window.focus(); canvas.focus(); }
  if (e.data.tp === 'hello') refreshLabels();
  if (e.data.tp === 'away') { away = !!e.data.away; if (actx) (away ? actx.suspend() : actx.resume()).catch(() => {}); }
});
if (EMBED) {
  // phones get the full-screen player, with the touch pad
  $('#embed-play').addEventListener('click', () => { window.top.location.href = new URL('./', location.href).href; });
  stage.addEventListener('pointerdown', () => { window.focus(); startAudio(); });
  // on a computer, say when the keys are going to the page instead of the game
  if (!coarse) {
    const f = () => app.classList.toggle('unfocused', !document.hasFocus());
    addEventListener('focus', f); addEventListener('blur', f); setTimeout(f, 300);
  }
}

// for the console (and tests): what the page thinks is on screen
const TP = window.TP = {
  trace: null,
  sharePicture, picture, layout,
  get ctx() { return ctx; }, get frames() { return frames; }, get input() { return inputMode; },
  get sound() { return { state: actx && actx.state, rate: actx && actx.sampleRate, sent: soundSent, peak: soundPeak, worklet: !!node }; },
  // run n frames now, holding these buttons (names), as a test would ('2A': the second controller's A)
  wram() { return M.HEAPU8.slice(M._tp_wram(), M._tp_wram() + 0x20000); },
  run(n, ...btns) { const was = keyBits, two = btns.filter(k => k[0] === '2').map(k => k.slice(1));
    keyBits = btns.filter(k => k[0] !== '2').reduce((b, k) => b | BIT[k], 0); testBits2 = two.reduce((b, k) => b | BIT[k], 0); for (let i = 0; i < n; i++) frame(); keyBits = was; testBits2 = 0; draw(M); return ctx; },
};

app.dataset.input = inputMode = coarse ? 'touch' : 'keys';
layout();
requestAnimationFrame(tick);
boot();
})();
