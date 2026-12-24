#!/usr/bin/env python3
"""Is web/ fit to go online? `make web` runs this here and GitHub Actions runs it before every deploy.

- the game on the site is whole, and game.json was made from that very file
- every file the pages point at is there
- nothing that shouldn't be public is in the folder: photographs' data (EXIF, GPS), other kinds of file, anything huge
Needs nothing but Python."""
import hashlib
import json
import os
import re
import sys

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'web')
KINDS = {'.html', '.css', '.js', '.json', '.wasm', '.sfc', '.png', '.txt', '.webmanifest', '.m4a'}
bad = []


def need(ok, what):
    if not ok:
        bad.append(what)


rom = open(os.path.join(WEB, 'twin_ponds.sfc'), 'rb').read()
need(len(rom) == 4 << 20, 'twin_ponds.sfc is %d bytes, not 4 MB' % len(rom))
head = rom[0x7FC0:0x7FE0]
check, comp = int.from_bytes(head[0x1E:0x20], 'little'), int.from_bytes(head[0x1C:0x1E], 'little')
need(check ^ comp == 0xFFFF, "the game's header is damaged")
need(sum(rom) & 0xFFFF == check, "the game's checksum is wrong")
game = json.load(open(os.path.join(WEB, 'play', 'game.json')))
need(game['rom'] == hashlib.sha1(rom).hexdigest()[:12], 'game.json was made from another build of the game: run `make web`')
need(len(game['events']) == 7, 'game.json has %d events' % len(game['events']))

files = {os.path.relpath(os.path.join(d, f), WEB) for d, _, fs in os.walk(WEB) for f in fs if f != '.DS_Store'}
for f in sorted(files):
    data = open(os.path.join(WEB, f), 'rb').read()
    need(os.path.splitext(f)[1] in KINDS or f == 'CNAME', f + ': not a kind of file the site uses')
    need(len(data) <= 5 << 20, f + ': over 5 MB')
    if f.endswith('.png'):
        need(b'eXIf' not in data[:4096] and b'EXIF' not in data[:4096] and b'GPS' not in data[:4096], f + ': carries camera data')
    if f.endswith(('.html', '.css', '.js', '.webmanifest')) and f != os.path.join('play', 'core.js'):
        text = data.decode()
        refs = re.findall(r'(?:src|href)="([^"$]+)"', text) if f.endswith('.html') else re.findall(r'url\(([^)]+)\)', text) if f.endswith('.css') else \
            re.findall(r'"src": "([^"]+)"', text)
        for r in refs:
            r = r.split('?')[0].split('#')[0]
            if not r or re.match(r'[a-z]+:|//', r):
                continue
            p = os.path.normpath(os.path.join(os.path.dirname(f), r))
            need(p in files or os.path.join(p, 'index.html') in files or (p == '.' and 'index.html' in files), '%s points at %s, which is missing' % (f, r))
# the mixtape is soundtrack/'s twelve recordings, in order
tapes = os.path.join(WEB, '..', 'soundtrack')
names = sorted(f for f in os.listdir(tapes) if f.endswith('.m4a'))
need(len(names) == 12 and files >= {os.path.join('music', n[:2] + '.m4a') for n in names}, 'music/ is missing a tune')
for n in names:
    a, b = os.path.join(WEB, 'music', n[:2] + '.m4a'), os.path.join(tapes, n)
    need(os.path.exists(a) and open(a, 'rb').read() == open(b, 'rb').read(), 'music/%s.m4a is an old recording: run `make web`' % n[:2])

need(re.findall(r"'([^']+)'", re.search(r'const TUNES = \[(.*?)\]', open(os.path.join(WEB, 'site.js')).read(), re.S).group(1)) == [n[3:-4] for n in names],
     "the tape's titles in site.js aren't soundtrack/'s")

# the game is a surprise: the pages don't name an event
for f in ('index.html', 'site.js', 'play/index.html', 'play/tp.js', 'play/manifest.webmanifest'):
    text = open(os.path.join(WEB, f), encoding='utf-8').read().lower()
    for e in game['events']:
        need(e['name'].lower() not in text, '%s gives away %s' % (f, e['name']))

for b in bad:
    print('  ' + b)
print('web/: %d files, %.1f MB, %s' % (len(files), sum(os.path.getsize(os.path.join(WEB, f)) for f in files) / 1e6, 'NOT ready: %d problems' % len(bad) if bad else 'ready'))
sys.exit(bool(bad))
