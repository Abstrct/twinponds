// The home page: the game goes on the sheet on a computer (a phone gets the full-screen player, with
// its touch pad), the ground under it says what the keys do right now, and the tape plays the twelve tunes.
(() => {
'use strict';
const $ = s => document.querySelector(s);
const coarse = matchMedia('(pointer: coarse)').matches || innerWidth <= 760;

// ---------------------------------------------------------------- the sheet
const keys = $('#keys'), big = $('#big'), save = $('#save');
let frame = null;
if (!coarse) {
  frame = document.createElement('iframe');
  frame.src = 'play/?embed';
  frame.title = 'Twin Ponds, on the sheet';
  frame.allow = 'autoplay; gamepad; fullscreen';
  $('#sheet').replaceChildren(frame);
  const tell = m => frame.contentWindow && frame.contentWindow.postMessage(m, location.origin);
  // it rests while the page is scrolled down
  new IntersectionObserver(([e]) => tell({ tp: 'away', away: !e.isIntersecting })).observe(frame);
  frame.addEventListener('load', () => tell({ tp: 'hello' }));
  if (frame.requestFullscreen) big.addEventListener('click', e => {          // the game that's going, filling the screen
    e.preventDefault();
    frame.requestFullscreen().then(() => tell({ tp: 'focus' }), () => { location.href = big.href; });
  });
  save.addEventListener('click', () => { const T = frame.contentWindow.TP; if (T) T.sharePicture(); });
} else {
  big.hidden = true;                                                      // the sheet is the button
}

const words = w => (w[0] + w.slice(1).toLowerCase()).replace('+', ' + ');
function showKeys(m) {
  const caps = (...n) => n.flatMap(k => m.keys[k].slice(0, k === 'A' ? 2 : 1)).map(k => `<kbd>${k}</kbd>`).join('');
  const item = (c, t) => `<span>${c}<b>${t}</b></span>`;
  const DIRS = ['UP', 'LEFT', 'DOWN', 'RIGHT'];
  let h;
  if (m.ctx === 'name') h = item('<kbd>A–Z</kbd>', 'Type your name') + item(caps('START'), 'Done');
  else if (m.ctx === 'event') {
    const L = m.event.labels;
    h = (L.dpad ? item(caps(...DIRS.filter(d => m.event.lit.includes(d.toLowerCase()))), words(L.dpad)) : '') +
      ['A', 'B', 'X', 'Y'].filter(n => L[n]).map(n => item(caps(n), words(L[n]))).join('') + item(caps('START'), 'Pause');
  } else h = item(caps(...DIRS), 'Move') + item(caps('A'), 'A') + item(caps('B'), 'B') + item(caps('START'), 'Start');
  keys.innerHTML = h;
  save.hidden = m.ctx !== 'final';
}
addEventListener('message', e => {
  if (frame && e.source === frame.contentWindow && e.origin === location.origin && e.data && e.data.tp === 'controls') showKeys(e.data);
});

// ---------------------------------------------------------------- the mixtape
// music/01.m4a to 12.m4a, in the game's order
const TUNES = ['Wheat Kin', 'Wagon Heel', 'El Birdio', 'The Arrows Are Dead', 'Wish You Were Smoke-Free', 'High and Not Dry',
  'Hide Yo Flies', 'O-Freeze-Lia', 'Too Pale for Everyone', 'Decent Times', 'The Old A-Frame', 'Brief Chapter'];
const deck = new Audio(), tape = $('.tape'), tplay = $('#tplay');
let tune = -1;
function start(i) {
  if (i !== tune) {
    tune = i;
    deck.src = `music/${String(i + 1).padStart(2, '0')}.m4a`;
    $('#tune').textContent = TUNES[i];
    if (navigator.mediaSession) navigator.mediaSession.metadata = new MediaMetadata({ title: TUNES[i], artist: 'Twin Ponds', artwork: [{ src: 'icon.png', type: 'image/png' }] });
  }
  deck.play().catch(show);
}
const toggle = () => { if (deck.paused) start(Math.max(tune, 0)); else deck.pause(); };
const skip = d => start((Math.max(tune, 0) + d + TUNES.length) % TUNES.length);
function show() {
  tape.classList.toggle('on', !deck.paused);
  tplay.setAttribute('aria-label', deck.paused ? 'Play' : 'Pause');
}
tplay.addEventListener('click', toggle);
$('#cassette').addEventListener('click', toggle);
$('#back').addEventListener('click', () => skip(-1));
$('#next').addEventListener('click', () => skip(1));
for (const n of ['play', 'pause']) deck.addEventListener(n, show);
deck.addEventListener('ended', () => skip(1));                            // round and round, like the one in the truck
if (navigator.mediaSession) for (const [n, d] of [['previoustrack', -1], ['nexttrack', 1]]) navigator.mediaSession.setActionHandler(n, () => skip(d));
// the game has its own music: the tape stops when somebody goes back to play
if (frame) addEventListener('blur', () => setTimeout(() => { if (document.activeElement === frame) deck.pause(); }));
})();
