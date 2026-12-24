// The home page: the game goes on the sheet on a computer (a phone gets the full-screen player, with
// its touch pad), the ground under it says what the keys do right now, and the map picks an event.
(() => {
'use strict';
const $ = s => document.querySelector(s);
const coarse = matchMedia('(pointer: coarse)').matches || innerWidth <= 760;
const still = matchMedia('(prefers-reduced-motion: reduce)');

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

// ---------------------------------------------------------------- the map
const SAY = {
  badm: 'Win rallies without spilling your beer. Whoever is across the net brought a frying pan.',
  arch: 'Nine arrows. Hold until the ring closes, then let go. For the last three, an ATV tows the target.',
  fire: 'Toast marshmallows. The smoke knows where you are. Try saying “I hate white rabbits.”',
  kite: 'Off the dock and up through the clouds, until you can see both ponds. Mind the geese.',
  penny: 'You are Penny. Eat every black fly before they get to the chairs. Leave the wasp alone.',
  dive: 'Run, jump, spin, pull a trick, then find the ladder before the cold finds you.',
  sun: 'Get sunscreen on Colin before the sun gets to Colin. Colin would rather you didn’t.',
};
const list = [...document.querySelectorAll('#list button')], map = $('#map'), spot = $('#spot'), clip = $('#clip'), say = $('#say');
let now = null, seen = false;
function roll() { clip.src = `img/${now.dataset.e}.${seen && !still.matches ? 'webp' : 'png'}`; }
function pick(b) {
  if (b === now) return;
  now = b;
  for (const o of list) o.setAttribute('aria-pressed', o === b);
  spot.style.left = b.dataset.x / 2.56 + '%';
  spot.style.top = b.dataset.y / 1.58 + '%';
  clip.alt = b.textContent + ' being played';
  say.textContent = SAY[b.dataset.e];
  roll();
}
for (const b of list) b.addEventListener('click', () => pick(b));
map.addEventListener('click', e => {                                    // the event nearest the pointer
  const r = map.getBoundingClientRect(), x = (e.clientX - r.left) / r.width * 256, y = (e.clientY - r.top) / r.height * 158;
  const far = b => Math.hypot(b.dataset.x - x, b.dataset.y - y);
  pick(list.reduce((a, b) => (far(b) < far(a) ? b : a)));
});
pick(list[0]);
new IntersectionObserver(([e], me) => { if (e.isIntersecting) { seen = true; roll(); me.disconnect(); } }, { rootMargin: '200px' }).observe(clip);
still.addEventListener('change', roll);

// ---------------------------------------------------------------- the mixtape
const tunes = [...document.querySelectorAll('#tunes a')], tape = $('#cassette'), tplay = $('#tplay'), tnow = $('#tnow'), tseek = $('#tseek');
const deck = new Audio();
let tune = -1, held = false;
const title = i => tunes[i].querySelector('b').textContent;
function start(i) {
  if (i !== tune) {
    if (tune >= 0) tunes[tune].removeAttribute('aria-current');
    tune = i;
    tunes[i].setAttribute('aria-current', 'true');
    tnow.textContent = title(i);
    tseek.value = 0;
    deck.src = tunes[i].href;
    if (navigator.mediaSession) navigator.mediaSession.metadata = new MediaMetadata({ title: title(i), artist: 'Twin Ponds', artwork: [{ src: 'icon.png', type: 'image/png' }] });
  }
  deck.play().catch(e => { if (e.name !== 'AbortError') { tnow.textContent = 'That one wouldn\u2019t play. Try again?'; show(); } });
}
const toggle = () => { if (tune < 0) start(0); else if (deck.paused) start(tune); else deck.pause(); };
function show() {
  tape.classList.toggle('on', !deck.paused);
  tplay.textContent = !deck.paused ? 'Pause' : tune < 0 ? 'Play the tape' : 'Play';
}
tunes.forEach((a, i) => a.addEventListener('click', e => {
  if (e.metaKey || e.ctrlKey || e.shiftKey) return;                      // (a new tab, if that's what they want)
  e.preventDefault();
  if (i === tune) toggle(); else start(i);
}));
tplay.addEventListener('click', toggle);
tape.addEventListener('click', toggle);
for (const n of ['play', 'pause']) deck.addEventListener(n, show);
deck.addEventListener('loadedmetadata', () => { tseek.disabled = false; });
deck.addEventListener('timeupdate', () => { if (!held && deck.duration) tseek.value = deck.currentTime / deck.duration * 1000; });
deck.addEventListener('ended', () => start((tune + 1) % tunes.length));   // round and round, like the one in the truck
tseek.addEventListener('input', () => { held = true; });
tseek.addEventListener('change', () => { held = false; if (deck.duration) deck.currentTime = tseek.value / 1000 * deck.duration; });
if (navigator.mediaSession) for (const [n, d] of [['previoustrack', -1], ['nexttrack', 1]]) navigator.mediaSession.setActionHandler(n, () => start((tune + d + tunes.length) % tunes.length));
// the game has its own music: the tape stops when somebody goes back to play
if (frame) addEventListener('blur', () => setTimeout(() => { if (document.activeElement === frame) deck.pause(); }));
})();
