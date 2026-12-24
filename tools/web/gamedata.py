#!/usr/bin/env python3
"""The web player's game.json: what its controls need to know about the ROM.

  python3 tools/web/gamedata.py ROM OUT.json      (make web runs it)

- where the screen state lives in work RAM (build/map.txt): pause_ok is 1 during
  event play, event_idx names the event, demo_on is the attract demo, and
  mosaic_sh is $33 while the pause box is up;
- the guest book's letter grid, so a keyboard or a phone can type the name;
- the line that says the last table is up, for the SHARE button;
- the ROM's hash, which the page puts on the ROM's URL;
- for each event, the buttons on its sign and what they do (tools/art_cards.py KEYS),
  so the page says what the sign says and nothing more.
"""
import ast
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
src = lambda p: open(os.path.join(ROOT, p), encoding='latin1').read()
rom, dest = sys.argv[1:3]
reg, mapfile = src('src/register.s'), src('build/map.txt')


def addr(sym):
    m = re.search(rf'(?:^|\s){sym}\s+([0-9A-F]{{6}})\s', mapfile, re.M)
    return int(m.group(1), 16) & 0x1FFFF


# the signs' buttons: read from the source, so this needs neither Pillow nor numpy
cards = {t.id: n.value for n in ast.parse(src('tools/art_cards.py')).body if isinstance(n, ast.Assign)
         for t in n.targets if isinstance(t, ast.Name) and t.id in ('EVENTS', 'NAME', 'KEYS')}
order = ast.literal_eval(cards['EVENTS'])
name, keys = ({k.arg: ast.literal_eval(k.value) for k in cards[c].keywords} for c in ('NAME', 'KEYS'))
ARMS = dict(U='up', D='down', L='left', R='right')
events = []
for e in order:
    lit, labels = [], {}
    for parts, words in keys[e].items():
        if set(parts) <= set(ARMS):
            lit += [ARMS[p] for p in parts]
            labels['dpad'] = words
        else:
            lit += list(parts)
            labels.update({p: words for p in parts})
    events.append({'id': e, 'name': name[e], 'lit': lit, 'labels': labels})

# the guest book (src/register.s): its cursor and length are the first bytes of the module's BSS
bss = re.search(r'^\.segment "BSS"\n(.*?)^\.segment', reg, re.M | re.S).group(1)
off, var = 0, {}
for n, size in re.findall(r'^(\w+):\s*\.res\s+(\w+)', bss, re.M):
    var[n] = off
    off += int(size) if size.isdigit() else int(re.search(rf'^{size}\s*=\s*(\d+)', reg, re.M).group(1))
base = int(re.search(r'^BSS\s+([0-9A-F]{6})\s', mapfile, re.M).group(1), 16)
base += int(re.search(r'^register\.o:\n(?:\s+\w+\s+Offs=.*\n)*?\s+BSS\s+Offs=([0-9A-F]+)', mapfile, re.M).group(1), 16)
hints = re.findall(r'^str_name_hint2?:\s*\.byte\s+"([^"]*)"', reg, re.M)
hint = os.path.commonprefix(hints)
assert len(hints) == 2 and len(hint) >= 6, hints
grid = re.search(r'^grid_chars: \.byte "([^"]*)"', reg, re.M).group(1)

data = {
    # the page fetches the ROM as ?v=<this>, so a cached ROM never meets another ROM's addresses
    'rom': hashlib.sha1(open(rom, 'rb').read()).hexdigest()[:12],
    'ram': {s: addr(s) for s in ('pause_ok', 'event_idx', 'demo_on', 'mosaic_sh', 'txt_map')},
    'pause_mosaic': 0x33,
    'name_entry': {
        'cx': base + var['r_cx'], 'cy': base + var['r_cy'], 'len': base + var['r_len'], 'name': base + var['r_name'],
        'grid': grid, 'cols': 13,
        'max': int(re.search(r'^name_add:\n\s+pha\n\s+lda r_len\n\s+cmp #(\d+)', reg, re.M).group(1)),
        'row': int(re.search(r'PRINTC (\d+), TP_GREY, str_name_hint\n', reg).group(1)), 'text': hint,
    },
    'final': {'text': 'REMATCH'},
    'events': events,
}
with open(dest, 'w') as f:
    json.dump(data, f, indent=1)
    f.write('\n')
print('wrote', os.path.relpath(dest, ROOT), data['rom'])
